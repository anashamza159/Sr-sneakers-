// Local test site for the end-to-end run. No external service is involved.
// HTTP on 8099, plus a small STUN responder on UDP 3478 that always answers 203.0.113.7.
import http from 'node:http';
import https from 'node:https';
import fs from 'node:fs';
import dgram from 'node:dgram';

const reports = {};
const cached = { count: 0 };

const LIB = `
const idb = (mode, f) => new Promise((res, rej) => { const o = indexedDB.open('t', 1);
  o.onupgradeneeded = () => o.result.createObjectStore('s'); o.onerror = () => rej(o.error);
  o.onsuccess = () => { const r = f(o.result.transaction('s', mode).objectStore('s')); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }; });
const report = async (kind, data) => { await fetch('/report/' + kind, { method: 'POST', body: JSON.stringify(data) });
  document.title = kind + ' done'; document.body.textContent = JSON.stringify(data, null, 1); };`;

const LOGIN = `<h1>Logging in</h1><script>${LIB}
(async () => { const user = new URLSearchParams(location.search).get('user');
  document.cookie = 'user=' + user + ';max-age=9999999;path=/'; localStorage.user = user; sessionStorage.user = user;
  await idb('readwrite', s => s.put(user, 'user'));
  await (await caches.open('c')).put('/x', new Response(user));
  await navigator.serviceWorker.register('/sw.js'); await navigator.serviceWorker.ready;
  const cache = await (await fetch('/cached')).text();
  await report('login', { user, cache }); })();</script>`;

const STATE = `<h1>Reading</h1><script>${LIB}
(async () => { const hit = await caches.match('/x');
  await report('state', { cookie: document.cookie, httpCookie: await (await fetch('/cookie')).text(), localStorage: localStorage.user || '',
    sessionStorage: sessionStorage.user || '', indexedDB: await idb('readonly', s => s.get('user')) || '', cacheStorage: hit ? await hit.text() : '',
    serviceWorkers: (await navigator.serviceWorker.getRegistrations()).length, httpCache: await (await fetch('/cached')).text() }); })();</script>`;

const FP = `<h1>Inspecting</h1><script>${LIB}
const J = () => { const o = Intl.DateTimeFormat().resolvedOptions(); return { userAgent: navigator.userAgent, platform: navigator.platform, appVersion: navigator.appVersion,
  hardwareConcurrency: navigator.hardwareConcurrency, languages: navigator.languages.join(','), timezone: o.timeZone, offset: new Date(2026, 0, 1).getTimezoneOffset() }; };
const first = J(); // read by the page's very first script
const canvas = () => { const c = document.createElement('canvas'); c.width = 200; c.height = 60; const x = c.getContext('2d'); x.font = '20px serif'; x.fillStyle = '#c52';
  for (let i = 0; i < 40; i++) { x.fillStyle = 'hsl(' + i * 9 + ',70%,50%)'; x.fillRect(i * 5, i, 9, 20); } x.fillText('Fingerprint', 10, 40); return c.toDataURL(); };
const hash = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].slice(0, 6).map(b => b.toString(16).padStart(2, '0')).join('');
const ice = async servers => { if (typeof RTCPeerConnection === 'undefined') return 'unavailable'; const out = [], pc = new RTCPeerConnection({ iceServers: servers }); pc.createDataChannel('x');
  const done = new Promise(r => { pc.onicecandidate = e => e.candidate ? e.candidate.candidate && out.push(e.candidate.candidate) : r(); setTimeout(r, 8000); });
  await pc.setLocalDescription(await pc.createOffer()); await done; return out.map(c => c.split(' ').slice(4, 8).join(' ')); };
(async () => { const g = document.createElement('canvas').getContext('webgl'), e = g && g.getExtension('WEBGL_debug_renderer_info');
  const w = new Worker(URL.createObjectURL(new Blob(['postMessage((' + J + ')())'])));
  const worker = await new Promise(r => w.onmessage = m => r(m.data));
  await report('fp', { ...first, oscpu: navigator.oscpu, worker, headers: await (await fetch('/headers')).json(), screen: [screen.width, screen.height, devicePixelRatio].join('x'),
    window: [innerWidth, innerHeight].join('x'), touch: navigator.maxTouchPoints, touchEvents: 'ontouchstart' in window, fine: matchMedia('(pointer:fine)').matches,
    coarse: matchMedia('(pointer:coarse)').matches, hover: matchMedia('(hover:hover)').matches, orientation: screen.orientation.type, deviceMemory: String(navigator.deviceMemory),
    webgl: e ? [g.getParameter(37445), g.getParameter(37446), g.getParameter(g.RENDERER)] : null, canvas: await hash(canvas()), canvasAgain: await hash(canvas()), canvasLength: canvas().length,
    motion: 'ondevicemotion' in window, gpc: navigator.globalPrivacyControl, date: new Date(0).toString(), iceLocal: await ice([]), iceStun: await ice([{ urls: 'stun:10.0.2.2:3478' }]) }); })();</script>`;

const PROMPTS = `<h1>Prompts</h1><p id=o>none</p><button onclick="o.textContent='confirm '+confirm('Proceed?')">ask</button>
<button onclick="window.open('/plain?popup')">popup</button><a href="/file" >file</a> <a href="mailto:a@b.c">mail</a>
<button onclick="navigator.geolocation.getCurrentPosition(p=>o.textContent='geo ok',e=>o.textContent='geo denied '+e.code)">locate</button>
<select aria-label=pick onchange="o.textContent='picked '+value"><option>one</option><option>two</option></select><noscript>scripts are off</noscript>`;

// Repeats, because the browser's message can vanish before a slow emulator has read the screen.
const POPUP = `<h1>Pop-ups</h1><script>const t = setInterval(() => { if (window.open('/plain?auto')) clearInterval(t); }, 7000)</script>`;

const page = body => `<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>loading</title><body>${body}`;

const site = (q, r) => {
  const path = q.url.split('?')[0];
  const send = (type, body, extra = {}) => { r.writeHead(200, { 'content-type': type, 'cache-control': 'no-store', ...extra }); r.end(body); };
  if (q.method === 'POST' && path.startsWith('/report/')) {
    let b = ''; q.on('data', d => b += d).on('end', () => { reports[path.slice(8)] = { n: (reports[path.slice(8)]?.n || 0) + 1, data: JSON.parse(b) }; r.end('ok'); });
  } else if (path === '/reports') send('application/json', JSON.stringify(reports));
  else if (path === '/login') send('text/html', page(LOGIN));
  else if (path === '/state') send('text/html', page(STATE));
  else if (path === '/fp') send('text/html', page(FP));
  else if (path === '/prompts') send('text/html', page(PROMPTS).replace('loading', 'Prompt page'));
  else if (path === '/popup') send('text/html', page(POPUP));
  else if (path === '/plain') send('text/html', page('<h1>Plain page</h1>').replace('loading', 'Plain ' + (q.url.split('?')[1] || '')));
  else if (path === '/cookie') send('text/plain', q.headers.cookie || '');
  else if (path === '/headers') send('application/json', JSON.stringify({ userAgent: q.headers['user-agent'], acceptLanguage: q.headers['accept-language'], gpc: q.headers['sec-gpc'] }));
  else if (path === '/cached') send('text/plain', 'copy ' + ++cached.count, { 'cache-control': 'max-age=99999' });
  else if (path === '/sw.js') send('text/javascript', 'self.oninstall=()=>skipWaiting();self.onactivate=e=>e.waitUntil(clients.claim())');
  else if (path === '/file') send('application/octet-stream', Buffer.alloc(300000, 7), { 'content-disposition': 'attachment; filename="../../test file.bin"', 'content-length': '300000' });
  else { r.writeHead(404); r.end(); }
};
http.createServer(site).listen(Number(process.env.PORT || 8099));
// Optional, for the certificate warning: TLS_KEY and TLS_CERT name a self-signed pair.
if (process.env.TLS_KEY) https.createServer({ key: fs.readFileSync(process.env.TLS_KEY), cert: fs.readFileSync(process.env.TLS_CERT) }, site).listen(8443);

// A second copy for a second device sets PORT and shares the first one's STUN responder.
if (!process.env.PORT) dgram.createSocket('udp4').on('message', function (m, from) {
  if (m.length < 20 || m.readUInt16BE(0) !== 1) return;
  const out = Buffer.alloc(32); out.writeUInt16BE(0x0101, 0); out.writeUInt16BE(12, 2); m.copy(out, 4, 4, 20);
  out.writeUInt16BE(0x0020, 20); out.writeUInt16BE(8, 22); out[25] = 1; out.writeUInt16BE(from.port ^ 0x2112, 26);
  [203, 0, 113, 7].forEach((b, i) => { out[28 + i] = b ^ m[4 + i]; });
  this.send(out, from.port, from.address);
}).bind(3478);
