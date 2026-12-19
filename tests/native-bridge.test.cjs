const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('native/bridge.js','utf8').replace(/^import .*;\n/gm,'');
function setup(options={}){
  const store=new Map(),calls={exchange:[],opened:[],closed:0,notices:[],navigated:[],deleted:[],written:[],shared:[]},events={};
  const client={auth:{getSession:async()=>({data:{session:options.owner?{user:{id:options.owner}}:null}}),exchangeCodeForSession:async code=>{calls.exchange.push(code);if(options.exchange) return options.exchange();return {data:{session:{user:{id:'signed-in'}}}};}}};
  const window={alert:message=>calls.notices.push(message),location:{replace:path=>calls.navigated.push(path)}};
  const context={window,localStorage:{getItem:key=>store.get(key)||null,setItem:(key,value)=>store.set(key,value),removeItem:key=>store.delete(key)},URL,Date,Set,Promise,crypto:{randomUUID:()=> 'abc-123'},Capacitor:{isNativePlatform:()=>options.native!==false},Directory:{Cache:'CACHE'},
    App:{addListener:async(name,fn)=>{events[name]=fn},getLaunchUrl:async()=>options.launch?{url:options.launch}:undefined},Browser:{open:async value=>calls.opened.push(value),close:async()=>calls.closed++},
    Share:{canShare:async()=>({value:true}),share:async value=>{calls.shared.push(value);if(options.shareError)throw options.shareError;return {activityType:'target'}}},
    Filesystem:{readdir:async()=>({files:options.files||[]}),writeFile:async value=>{calls.written.push(value);return {uri:'file:///cache/card.png'}},deleteFile:async value=>calls.deleted.push(value.path)},
    FileReader:class {readAsDataURL(){this.result='data:image/png;base64,cG5n';this.onload()}}
  };
  vm.runInNewContext(source,context);
  return {bridge:window.NativeBridge,client,calls,events,store,pending(owner=options.owner||null){store.set('momsbooks.nativeOAuth',JSON.stringify({started:Date.now(),owner}))},async callback(url){events.appUrlOpen({url});await new Promise(resolve=>setImmediate(resolve))}};
}
const callback='io.github.namkicheol.momsbooks://auth/callback?code=sample-code';
test('web bridge never registers native listeners or shares files',async()=>{const s=setup({native:false});await s.bridge.initAuth(s.client);assert.equal(Object.keys(s.events).length,0);assert.equal((await s.bridge.shareImage({type:'image/png'})).success,false);assert.equal(s.calls.written.length,0)});
test('native auth opens HTTPS browser and consumes one exact PKCE callback',async()=>{const s=setup();await s.bridge.initAuth(s.client);await s.bridge.openOAuth('https://auth.example/authorize');await s.callback(callback);await s.callback(callback);assert.deepEqual(s.calls.exchange,['sample-code']);assert.equal(s.calls.closed,1);assert.deepEqual(s.calls.navigated,['index.html']);assert.equal(s.store.size,0)});
test('cold-start callback is handled with persisted pending login',async()=>{const s=setup({launch:callback});s.pending();await s.bridge.initAuth(s.client);assert.equal(s.calls.exchange.length,1)});
test('foreign scheme host path and unsolicited callback cannot authenticate',async()=>{const s=setup();await s.bridge.initAuth(s.client);await s.callback(callback);s.pending();for(const url of [callback.replace('momsbooks:','other:'),callback.replace('//auth/','//evil/'),callback.replace('/callback?','/wrong?')])await s.callback(url);assert.equal(s.calls.exchange.length,0);assert.equal(s.calls.notices.length,0)});
test('token fragment or duplicate code rejected without reflecting sensitive input',async()=>{for(const suffix of ['#access_token=secret','&code=second','&access_token=secret']){const s=setup();await s.bridge.initAuth(s.client);s.pending();await s.callback(callback+suffix);assert.equal(s.calls.exchange.length,0);assert.equal(s.calls.notices.length,1);assert.ok(!s.calls.notices[0].includes('secret'))}});
test('changed account cannot accept an old login callback',async()=>{const s=setup({owner:'B'});await s.bridge.initAuth(s.client);s.pending('A');await s.callback(callback);assert.equal(s.calls.exchange.length,0);assert.equal(s.calls.notices.length,1)});
test('expired callback is ignored',async()=>{const s=setup();await s.bridge.initAuth(s.client);s.store.set('momsbooks.nativeOAuth',JSON.stringify({started:Date.now()-3600000,owner:null}));await s.callback(callback);assert.equal(s.calls.exchange.length,0)});
test('native PNG shares a cache file and keeps it for recipient reads',async()=>{const s=setup();const result=await s.bridge.shareImage({type:'image/png'},{title:'책'});assert.equal(result.success,true);assert.equal(s.calls.written[0].directory,'CACHE');assert.equal(s.calls.written[0].data,'cG5n');assert.match(s.calls.written[0].path,/^momsbooks-share\/card-/);assert.equal(s.calls.shared[0].files[0],'file:///cache/card.png');assert.equal(s.calls.deleted.length,0)});
test('cancel deletes temp file and returns cancellation without throwing',async()=>{const s=setup({shareError:new Error('Share canceled')});const result=await s.bridge.shareImage({type:'image/png'});assert.equal(result.cancelled,true);assert.equal(s.calls.deleted.length,1)});
test('native failure cleans temp file and exposes no plugin detail',async()=>{const s=setup({shareError:new Error('private filesystem detail')});await assert.rejects(s.bridge.shareImage({type:'image/png'}),error=>!error.message.includes('private'));assert.equal(s.calls.deleted.length,1)});
test('cleanup deletes only expired owned PNG files',async()=>{const old=Date.now()-90000000,s=setup({files:[{name:'card-123-abc.png',type:'file',mtime:old},{name:'card-456-def.png',type:'file',mtime:Date.now()},{name:'other.png',type:'file',mtime:old}]});await s.bridge.shareImage({type:'image/png'});assert.deepEqual(s.calls.deleted,['momsbooks-share/card-123-abc.png'])});
test('signout waits for an in-flight exchange and clears pending login',async()=>{
  let release;const s=setup({exchange:()=>new Promise(resolve=>{release=resolve})});await s.bridge.initAuth(s.client);s.pending();await s.callback(callback);assert.equal(s.bridge.isAuthBusy,true);
  let finished=false;const leaving=s.bridge.beforeSignOut().then(()=>{finished=true});await Promise.resolve();assert.equal(finished,false);release({data:{session:{user:{id:'new'}}}});await leaving;assert.equal(s.bridge.isAuthBusy,false);assert.equal(s.store.size,0);assert.equal(s.calls.navigated.length,0);
});
test('sync scopes native owner immediately but leaves navigation to auth bridge',()=>{
  const full=fs.readFileSync('js/sync.js','utf8'),source=full.slice(full.indexOf('  function authStateChanged('),full.indexOf('  if (window.SB && window.SB.enabled && typeof window.SB.onAuthChange'));
  for(const nativeBusy of [true,false]){let owner, reloads=0;const window={NativeBridge:{isNative:true,isAuthBusy:nativeBusy},location:{reload(){reloads++}}};const env={window,console,activateOwner:id=>{owner=id;return true}};vm.runInNewContext(source+'\nthis.changed=authStateChanged',env);env.changed('SIGNED_IN',{user:{id:'B'}});assert.equal(owner,'B');assert.equal(reloads,nativeBusy?0:1)}
});
test('failed PKCE exchange releases busy state and permits a new login',async()=>{
 const s=setup({exchange:async()=>({error:new Error('token details')})});await s.bridge.initAuth(s.client);s.pending();await s.callback(callback);assert.equal(s.bridge.isAuthBusy,false);assert.equal(s.calls.notices.length,1);assert.equal(s.calls.navigated.length,0);await s.bridge.openOAuth('https://auth.example/authorize');assert.equal(s.calls.opened.length,1);assert.ok(s.store.has('momsbooks.nativeOAuth'));
});
