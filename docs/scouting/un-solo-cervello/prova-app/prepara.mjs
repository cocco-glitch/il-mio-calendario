// N59: il layout nuovo da provare sul dispositivo. È l'app vera (dist-artefatto) con dati finti, separata dal calendario dell'utente. Non pubblica niente.
// Uso, dalla radice del ramo che ha il layout: node build.mjs && node build-artefatto.mjs && node docs/scouting/un-solo-cervello/prova-app/prepara.mjs
// Esce in dist-prova-layout/. L'interruttore del layout si accende da accendi.json: "impostazioni" = campi del record Impostazioni, "memoria" = voci di localStorage.
// La separazione è quella della prova delle figure (isola.js, un file solo per tutte e due) con tre differenze: di Claude niente, neanche la voce; niente finestre né link
// verso fuori; archivi nuovi a ogni apertura. Prima di ogni pubblicazione: python3 docs/scouting/un-solo-cervello/prova-app/controlla.py
import { cpSync, existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
const QUI = 'docs/scouting/un-solo-cervello/prova-app/', F = 'dist-prova-layout/', leggi = f => readFileSync(f, 'utf8');
const cambia = (t, da, a, volte = 1) => { const n = t.split(da).length - 1; if (n !== volte) throw Error(`isola.js è cambiato: «${da}» c'è ${n} volte, non ${volte}. Rileggere prima di pubblicare.`); return t.split(da).join(a); };
rmSync(F, { recursive: true, force: true }); cpSync(process.env.IMC_ARTEFATTO_QUI || 'dist-artefatto', F, { recursive: true });
rmSync(F + 'studio', { recursive: true, force: true });   // i quiz e i piani del sito qui non devono comparire

let isola = leggi('docs/scouting/figura-si-apre/prova-app/isola.js');
isola = cambia(isola, "(() => { try {\n", `(() => { try {
  const P = 'prova-layout:', ID = P + Date.now().toString(36) + Math.random().toString(36).slice(2, 8) + ':', LP = window.LockManager?.prototype, N = { elenca: IDBFactory.prototype.databases, chiedi: LP?.request, vivi: LP?.query };\n`);
isola = cambia(isola, "'prova-figure:' + x", 'ID + x');
isola = cambia(isola, "x === 'tts' ? c.use(x) : null", 'null');
isola = cambia(isola, "x === 'tts' ? usa(x) : null", 'null');
isola = cambia(isola, '} catch (e) {   // isolamento a metà', `  // niente finestre, link o collegamenti diretti verso fuori: la CSP ferma le richieste, non un indirizzo aperto in un'altra scheda
  const fuori = u => { try { return !['blob:', 'data:'].includes(new URL(u, location.href).protocol) && new URL(u, location.href).origin !== location.origin; } catch { return true; } }, dillo = () => { if (typeof avviso === 'function') avviso('Nella prova i collegamenti verso fuori sono spenti.'); };
  // chi ospita la pagina può averli già chiusi (27/12, sul dispositivo dell'utente la prova non partiva): non toccano i dati, quindi si va avanti e resta scritto quali
  const aperti = [], chiudi = (k, v) => { try { metti(window, k, v); } catch { if (window[k] !== undefined) aperti.push(k); } }; window.__isola.aperti = aperti;
  chiudi('open', () => { dillo(); return null; }); for (const k of ['RTCPeerConnection', 'webkitRTCPeerConnection', 'WebTransport']) chiudi(k, undefined);
  for (const t of ['click', 'auxclick']) addEventListener(t, e => { const a = e.target?.closest?.('a[href]'); if (a && fuori(a.href)) { e.preventDefault(); e.stopImmediatePropagation(); dillo(); } }, true);
  const tocca = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (fuori(this.href)) dillo(); else tocca.call(this); };
  // archivi nuovi a ogni apertura; quelli delle aperture di prima si cancellano, se nessuna scheda li sta usando. Si guardano solo i nomi che cominciano con «prova-layout:»
  void (async () => { const L = navigator.locks; if (!L || !N.elenca) return; void N.chiedi.call(L, ID + 'viva', () => new Promise(() => {}));
    const vive = (await N.vivi.call(L)).held.map(l => l.name).filter(x => x.startsWith(P) && x.endsWith(':viva')).map(x => x.slice(0, -4));
    for (const { name } of await N.elenca.call(indexedDB)) if (name.startsWith(P) && !name.startsWith(ID) && !vive.some(v => name.startsWith(v))) togli.call(indexedDB, name); })().catch(() => undefined);
  for (const [k, v] of Object.entries(${JSON.stringify(JSON.parse(leggi(QUI + 'accendi.json')).memoria || {})})) localStorage.setItem(k, v);
} catch (e) {   // isolamento a metà`);
if (/tts|prova-figure/.test(isola.replace(/\/\/.*$/gm, ''))) throw Error('isola.js: resta un pezzo della prova delle figure');
writeFileSync(F + 'isola.js', isola);
writeFileSync(F + 'prova.js', 'const ACCENDI = ' + JSON.stringify(JSON.parse(leggi(QUI + 'accendi.json')).impostazioni || {}) + ';\n' + leggi(QUI + 'dati.js') + '\n' + leggi(QUI + 'prova.js'));

// la rete solo verso la cartella della prova
let html = leggi(F + 'index.html').replace(/(http-equiv="Content-Security-Policy" content=")([^"]*)/, (_, a, c) => a + c.replace(/ (https?|wss?):[^ ;]*/g, '')).replace(/<title>[^<]*<\/title>/, '<title>Prova del layout nuovo</title>').replace(/<script/, '<script src="isola.js"></script>\n<script');
if (!(html.indexOf('src="isola.js') > 0 && html.indexOf('src="isola.js') < html.indexOf('src="app.js'))) throw Error('isola.js deve venire prima di app.js');
if (!/Content-Security-Policy" content="default-src 'self'/.test(html) || /Content-Security-Policy" content="[^"]*(https?|wss?):/.test(html)) throw Error('CSP: la rete della prova non è chiusa');
if (existsSync(F + 'sw.js') || /rel="?manifest/.test(html)) throw Error('sw.js o manifest nella prova: il processo di fondo non deve poter partire');
html = cambia(html, '</body>', '<script src="prova.js" defer></script>\n</body>'); writeFileSync(F + 'index.html', html); console.log('OK: ' + F + ' pronta');
