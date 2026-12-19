const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const worker = import('data:text/javascript;base64,' + Buffer.from(
  fs.readFileSync('worker/aladin-proxy.js', 'utf8')
).toString('base64')).then(module => module.default);

async function response(origin, method = 'OPTIONS') {
  return (await worker).fetch(new Request('https://proxy.example/not-a-route', {
    method, headers: { Origin: origin }
  }), {}, {});
}

test('both exact native origins receive CORS on preflight and actual responses', async () => {
  for (const origin of ['capacitor://localhost', 'https://localhost']) {
    for (const method of ['OPTIONS', 'GET']) {
      const result = await response(origin, method);
      assert.equal(result.headers.get('Access-Control-Allow-Origin'), origin);
      assert.equal(result.headers.get('Vary'), 'Origin');
      assert.equal(result.status, method === 'OPTIONS' ? 204 : 404);
    }
  }
});

test('native allowance does not include alternate hosts, schemes or ports', async () => {
  for (const origin of [
    'capacitor://localhost:8080', 'capacitor://evil.example',
    'https://localhost:8081', 'https://127.0.0.1', 'http://localhost',
    'https://localhost.evil.example', 'null', 'https://evil.example'
  ]) {
    const result = await response(origin);
    assert.notEqual(result.headers.get('Access-Control-Allow-Origin'), origin);
    assert.notEqual(result.headers.get('Access-Control-Allow-Origin'), '*');
  }
});

test('existing production, preview and development allowances remain intact', async () => {
  for (const origin of [
    'https://namkicheol.github.io',
    'https://book-tracker-git-main-namkicheols-projects.vercel.app',
    'https://existing-preview.vercel.app', 'http://localhost:8080',
    'http://127.0.0.1:8080', 'http://localhost:5173'
  ]) {
    assert.equal((await response(origin)).headers.get('Access-Control-Allow-Origin'), origin);
  }
});
