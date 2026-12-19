import {cp, mkdir, readFile, readdir, rm, writeFile} from 'node:fs/promises';
import {resolve, join, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const output=join(root,'www');
// Only this generated directory is replaced; source/config files stay untouched.
await rm(output,{recursive:true,force:true});
await mkdir(output,{recursive:true});
for(const name of ['css','js','img','icons']) {
  await cp(join(root,name),join(output,name),{recursive:true,filter:source=>!source.endsWith('config.example.js')});
}
await cp(join(root,'manifest.json'),join(output,'manifest.json'));
await mkdir(join(output,'js/vendor'),{recursive:true});
await cp(join(root,'node_modules/html5-qrcode/html5-qrcode.min.js'),join(output,'js/vendor/html5-qrcode.min.js'));
await build({stdin:{contents:"export {createClient} from '@supabase/supabase-js';",resolveDir:root},bundle:true,format:'iife',globalName:'supabase',platform:'browser',target:['safari15','chrome90'],minify:true,outfile:join(output,'js/vendor/supabase.js')});
await build({entryPoints:[join(root,'native/bridge.js')],bundle:true,format:'iife',platform:'browser',target:['safari15','chrome90'],minify:true,outfile:join(output,'js/native-bridge.js')});
for(const name of await readdir(root)) {
  if(!name.endsWith('.html'))continue;
  let html=await readFile(join(root,name),'utf8');
  html=html.replace(/<script>if\('serviceWorker' in navigator\)\{[\s\S]*?<\/script>/g,'');
  html=html.replace('https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2','js/vendor/supabase.js');
  html=html.replace('https://unpkg.com/html5-qrcode@2.3.8/html5-qrcode.min.js','js/vendor/html5-qrcode.min.js');
  html=html.replace('</head>','<script src="js/native-bridge.js"></script>\n</head>');
  await writeFile(join(output,name),html);
}
console.log('Native assets prepared in www (public web assets only; no SQL, tests, scripts or server secrets).');
