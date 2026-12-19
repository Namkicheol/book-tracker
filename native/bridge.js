import { Capacitor } from '@capacitor/core';
import { App } from '@capacitor/app';
import { Browser } from '@capacitor/browser';
import { Share } from '@capacitor/share';
import { Filesystem, Directory } from '@capacitor/filesystem';

const isNative = Capacitor.isNativePlatform();
const redirectTo = 'io.github.namkicheol.momsbooks://auth/callback';
const pendingKey = 'momsbooks.nativeOAuth';
const cacheFolder = 'momsbooks-share';
let authClient, initialized, exchanging = false, sharing = false, signingOut = false;
let exchangePromise = Promise.resolve();
const handledCodes = new Set();

function clearPending() { localStorage.removeItem(pendingKey); }
function readPending() {
  try { return JSON.parse(localStorage.getItem(pendingKey) || 'null'); } catch (_) { return null; }
}
function authNotice() { window.alert('로그인을 완료하지 못했어요. 앱에서 다시 로그인해 주세요.'); }
async function closeBrowser() { try { await Browser.close(); } catch (_) { /* Android may already have closed its tab. */ } }

async function receiveAuth(raw) {
  if (!isNative || !authClient || exchanging) return;
  let url;
  try { url = new URL(raw); } catch (_) { return; }
  if (url.protocol !== 'io.github.namkicheol.momsbooks:' || url.host !== 'auth' || url.pathname !== '/callback' || url.username || url.password) return;
  const pending = readPending();
  if (!pending || Date.now() - pending.started > 15 * 60 * 1000) return;
  const codes = url.searchParams.getAll('code');
  if (url.hash || codes.length !== 1 || !codes[0] || [...url.searchParams.keys()].some(key => key !== 'code')) {
    clearPending(); await closeBrowser(); authNotice(); return;
  }
  const code = codes[0];
  if (handledCodes.has(code)) return;
  handledCodes.add(code);
  exchanging = true;
  exchangePromise = (async () => {
    try {
      const { data, error } = await authClient.auth.getSession();
      if (error || (data?.session?.user?.id || null) !== pending.owner || readPending()?.started !== pending.started) throw new Error('account changed');
      const result = await authClient.auth.exchangeCodeForSession(code);
      if (result.error || !result.data?.session) throw new Error('login failed');
      clearPending();
      await closeBrowser();
      if (!signingOut) window.location.replace('index.html');
    } catch (_) { clearPending(); await closeBrowser(); authNotice(); }
    finally { exchanging = false; }
  })();
  await exchangePromise;
}

async function initAuth(client) {
  if (!isNative) return;
  if (initialized) return initialized;
  authClient = client;
  initialized = (async () => {
    await App.addListener('appUrlOpen', event => { void receiveAuth(event.url); });
    const launch = await App.getLaunchUrl();
    if (launch?.url) await receiveAuth(launch.url);
    void cleanCache();
  })().catch(error => { initialized = null; throw error; });
  return initialized;
}
async function openOAuth(raw) {
  if (!isNative || !authClient || exchanging) throw new Error('Login unavailable');
  signingOut = false;
  const url = new URL(raw);
  if (url.protocol !== 'https:' || url.username || url.password) throw new Error('Invalid login URL');
  const { data, error } = await authClient.auth.getSession();
  if (error) throw new Error('Login unavailable');
  localStorage.setItem(pendingKey, JSON.stringify({ started: Date.now(), owner: data?.session?.user?.id || null }));
  try { await Browser.open({ url: url.href }); }
  catch (error) { clearPending(); throw error; }
}
async function beforeSignOut() {
  signingOut = true;
  clearPending();
  await exchangePromise;
}
async function cleanCache() {
  try {
    const { files } = await Filesystem.readdir({ path: cacheFolder, directory: Directory.Cache });
    await Promise.all(files.filter(file => file.type === 'file' && /^card-\d+-[a-z0-9-]+\.png$/.test(file.name) && Number(file.mtime) < Date.now() - 86400000)
      .map(file => Filesystem.deleteFile({ path: `${cacheFolder}/${file.name}`, directory: Directory.Cache }).catch(() => {})));
  } catch (_) { /* The cache directory does not exist until the first share. */ }
}
function toBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error('Image unavailable'));
    reader.onload = () => resolve(String(reader.result).split(',')[1]);
    reader.readAsDataURL(blob);
  });
}
async function shareImage(blob, options = {}) {
  if (!isNative) return { success: false };
  if (sharing) return { success: false, cancelled: true };
  sharing = true;
  let path;
  try {
    if (!(await Share.canShare()).value) throw new Error('Sharing unavailable');
    if (!blob || blob.type !== 'image/png') throw new Error('Image unavailable');
    await cleanCache();
    path = `${cacheFolder}/card-${Date.now()}-${crypto.randomUUID()}.png`;
    const file = await Filesystem.writeFile({ path, directory: Directory.Cache, data: await toBase64(blob), recursive: true });
    await Share.share({ files: [file.uri], title: options.title || '맘스북스 독서 기록', text: options.text, dialogTitle: '독서 카드 저장·공유' });
    // Keep the file until the next day's cleanup: recipients may still read it after the sheet closes.
    return { success: true };
  } catch (error) {
    if (path) { try { await Filesystem.deleteFile({ path, directory: Directory.Cache }); } catch (_) {} }
    if (error?.name === 'AbortError' || error?.message === 'Share canceled') return { success: false, cancelled: true };
    throw new Error('이미지를 공유하지 못했어요. 잠시 후 다시 시도해 주세요.');
  } finally { sharing = false; }
}

window.NativeBridge = { isNative, redirectTo, initAuth, openOAuth, beforeSignOut, shareImage, get isAuthBusy() { return exchanging; } };
