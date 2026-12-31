// Prova delle figure sul dispositivo (4.2): l'app vera (dist-artefatto) più una pagina iniziale, un PDF disegnato qui e una lezione già scritta.
// Uso, dalla radice del repo: node build.mjs && node build-artefatto.mjs && node docs/scouting/figura-si-apre/prova-app/prepara.mjs
// Esce in dist-prova-figure/. Non pubblica niente. Nessuna AI, nessun dato dell'utente, nessun testo di libri.
import { cpSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
const QUI = 'docs/scouting/figura-si-apre/prova-app/', F = 'dist-prova-figure/';
rmSync(F, { recursive: true, force: true }); cpSync(process.env.IMC_ARTEFATTO_QUI || 'dist-artefatto', F, { recursive: true });
rmSync(F + 'studio/pacchetti', { recursive: true, force: true });   // i quiz del sito qui non servono

// ---------- PDF: 4 pagine 420×595, testo Helvetica, disegni vettoriali ----------
const esc = t => t.replace(/\u2019/g, '\u0092').replace(/[\\()]/g, '\\$&').replace(/[^\x20-\x7e]/g, c => '\\' + c.charCodeAt(0).toString(8).padStart(3, '0'));
const T = (x, y, t, s = 10, f = 'F1') => `0 g BT /${f} ${s} Tf ${x} ${y} Td (${esc(t)}) Tj ET`;
const col = c => c.map(v => v.toFixed(2)).join(' '), ROSA = [.93, .55, .55], BLU = [.35, .5, .8], VERDE = [.35, .65, .5], GIALLO = [.95, .78, .35], GRIGIO = [.35, .35, .4];
const cerchio = (x, y, r, c, ry = r) => { const k = .5523; return `${col(c)} rg .3 G 1 w ${x + r} ${y} m ${x + r} ${y + ry * k} ${x + r * k} ${y + ry} ${x} ${y + ry} c ${x - r * k} ${y + ry} ${x - r} ${y + ry * k} ${x - r} ${y} c ${x - r} ${y - ry * k} ${x - r * k} ${y - ry} ${x} ${y - ry} c ${x + r * k} ${y - ry} ${x + r} ${y - ry * k} ${x + r} ${y} c b`; };
const linea = (pp, c = GRIGIO, w = 2) => `${col(c)} RG ${w} w ${pp.map(([x, y], i) => x + ' ' + y + (i ? ' l' : ' m')).join(' ')} S`;
const rett = (x, y, w, h, c) => `${col(c)} rg .3 G 1 w ${x} ${y} ${w} ${h} re b`;
const freccia = (x, y, z, w) => { const a = Math.atan2(w - y, z - x), p = d => [+(z - 8 * Math.cos(a + d)).toFixed(1), +(w - 8 * Math.sin(a + d)).toFixed(1)]; return linea([[x, y], [z, w]]) + '\n' + linea([p(.5), [z, w], p(-.5)]); };
const righe = (y, rr) => rr.map((r, i) => T(40, y - i * 14, r)).join('\n');
const PAG = [
  { titolo: 'Il neurone', testo: ['Il neurone riceve i segnali con i dendriti e con il corpo cellulare,', 'e li manda lontano con l\u2019assone. La guaina mielinica avvolge', 'l\u2019assone a tratti e rende la conduzione pi\u00f9 veloce.'], dida: 'Figura 1.1 Le parti di un neurone',
    dis: [...[[60, 390], [50, 340], [62, 290], [105, 402], [108, 276]].map(p => linea([p, [105, 340]], ROSA, 4)), linea([[125, 340], [340, 340]], ROSA, 5), cerchio(105, 340, 28, ROSA), cerchio(105, 340, 10, BLU), ...[165, 215, 265].map(x => rett(x, 332, 38, 16, GIALLO)), ...[[365, 365], [370, 340], [365, 315]].flatMap(p => [linea([[340, 340], p], ROSA, 3), cerchio(...p, 5, VERDE)]), T(20, 397, 'dendriti', 9), T(82, 250, 'corpo cellulare', 9), T(205, 312, 'guaina mielinica', 9), T(330, 292, 'terminali', 9)] },
  { titolo: 'La sinapsi chimica', testo: ['Fra il terminale e la cellula dopo c\u2019\u00e8 uno spazio, la fessura', 'sinaptica. Il messaggio la attraversa in forma chimica: il', 'neurotrasmettitore sta in vescicole dentro il terminale.'], dida: 'Figura 1.2 Il terminale, la fessura e la cellula dopo',
    dis: [rett(120, 330, 180, 75, ROSA), rett(100, 235, 220, 45, BLU), ...[[150, 375], [185, 385], [225, 372], [262, 384], [170, 348], [245, 346]].map(([x, y]) => cerchio(x, y, 10, GIALLO)), ...[140, 190, 240, 285].map(x => rett(x, 276, 14, 12, VERDE)), T(306, 372, 'terminale', 9), T(306, 302, 'fessura', 9), T(180, 252, 'cellula dopo', 9), T(42, 372, 'vescicole', 9), T(42, 280, 'recettori', 9)] },
  { titolo: 'Dal segnale elettrico a quello chimico', testo: ['L\u2019impulso apre i canali del calcio. Il calcio entra e le vescicole', 'si fondono con la membrana. Il neurotrasmettitore esce, attraversa', 'la fessura e si lega ai recettori.'], dida: 'Figura 1.3 Il rilascio in tre passaggi',
    dis: [rett(110, 325, 200, 80, ROSA), rett(110, 235, 200, 38, BLU), freccia(85, 380, 130, 360), cerchio(72, 384, 9, VERDE), cerchio(210, 335, 13, GIALLO), freccia(210, 392, 210, 352), ...[[190, 308], [205, 300], [220, 310], [232, 296], [200, 288]].map(([x, y]) => cerchio(x, y, 3, GIALLO)), freccia(250, 318, 250, 280), ...[185, 215, 245].map(x => rett(x, 270, 14, 12, VERDE)), T(44, 402, '1 entra il calcio', 9), T(220, 380, '2 la vescicola si fonde', 9), T(262, 298, '3 il messaggio arriva', 9)] },
  { titolo: 'Il potenziale d\u2019azione', testo: ['A riposo l\u2019interno del neurone \u00e8 negativo, circa -70 mV. Superata', 'la soglia, entra sodio e il potenziale sale; poi esce potassio', 'e il potenziale scende.'], dida: 'Figura 1.4 Il potenziale d\u2019azione nel tempo',
    dis: [linea([[80, 240], [80, 405]], GRIGIO, 1.5), linea([[80, 240], [350, 240]], GRIGIO, 1.5), linea([[80, 288], [350, 288]], GIALLO, 1), linea([[80, 268], [150, 268], [170, 288], [188, 390], [206, 330], [222, 256], [250, 262], [285, 268], [345, 268]], ROSA, 3), ...[[150, 268], [170, 288], [188, 390], [222, 256]].map(p => cerchio(...p, 3, BLU)), T(36, 264, '-70 mV', 9), T(300, 293, 'soglia', 9), T(200, 388, 'entra sodio', 9), T(228, 325, 'esce potassio', 9), T(310, 225, 'tempo', 9)] },
  // larga e bassa: il riquadro non deve prenderla per «senza posto»
  { titolo: 'La conduzione a salti', testo: ['Negli assoni con la mielina l\u2019impulso si rigenera solo nei nodi', 'di Ranvier, gli spazi scoperti fra un tratto e l\u2019altro. Per', 'questo viaggia pi\u00f9 veloce.'], dida: 'Figura 1.5 L\u2019impulso salta da un nodo all\u2019altro',
    dis: [linea([[40, 235], [380, 235]], ROSA, 5), ...[52, 120, 188, 256, 324].map(x => rett(x, 227, 54, 16, GIALLO)), ...[113, 181, 249, 317].map(x => cerchio(x, 235, 4, BLU)), ...[113, 181, 249].map(x => freccia(x, 256, x + 62, 256)), T(92, 264, 'nodo', 9), T(330, 252, 'guaina', 9)] },
  { titolo: 'Fibre veloci e fibre lente', testo: ['Un nervo contiene fibre di spessore diverso. Quelle spesse e con', 'la mielina sono le pi\u00f9 veloci; quelle sottili, senza mielina,', 'sono le pi\u00f9 lente e portano una parte del dolore e del caldo.'], dida: 'Figura 1.6 Tre fibre tagliate di traverso',
    dis: [cerchio(110, 320, 52, GIALLO), cerchio(110, 320, 34, ROSA), cerchio(230, 320, 32, GIALLO), cerchio(230, 320, 22, ROSA), cerchio(330, 320, 10, ROSA), T(70, 250, 'spessa, veloce', 9), T(205, 270, 'media', 9), T(290, 292, 'sottile, lenta', 9)] },
  // N85 (31/12): una alta e una quadrata, nello stesso paragrafo
  { titolo: 'Il riflesso', testo: ['Un riflesso parte da uno stimolo e arriva al muscolo passando', 'dal midollo spinale, senza aspettare il cervello.'], dida: 'Figura 1.7 La strada di un riflesso, dallo stimolo al muscolo',
    dis: ['stimolo', 'recettore', 'neurone sensitivo', 'midollo spinale', 'muscolo'].flatMap((t, i) => [rett(150, 422 - i * 50, 120, 28, [GIALLO, ROSA, BLU, VERDE, ROSA][i]), T(162, 432 - i * 50, t, 9), ...(i < 4 ? [freccia(210, 420 - i * 50, 210, 402 - i * 50)] : [])]) },
  { titolo: 'La forza della risposta', testo: ['Se lo stimolo cresce, cresce anche la risposta del muscolo,', 'ma solo fino a un massimo.'], dida: 'Figura 1.8 Stimolo e risposta',
    dis: [linea([[110, 230], [110, 440]], GRIGIO, 1.5), linea([[110, 230], [320, 230]], GRIGIO, 1.5), linea([[110, 234], [150, 240], [180, 262], [205, 320], [230, 382], [260, 412], [315, 420]], ROSA, 4), ...[[150, 240], [205, 320], [260, 412]].map(p => cerchio(...p, 4, BLU)), T(120, 432, 'risposta', 9), T(270, 236, 'stimolo', 9), T(268, 398, 'massimo', 9)] },
];
const ogg = ['<< /Type /Catalog /Pages 2 0 R >>', `<< /Type /Pages /Kids [${PAG.map((_, i) => 5 + 2 * i + ' 0 R').join(' ')}] /Count ${PAG.length} >>`,
  '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>'];
const win = t => t.replace(/\u2019/g, '\u0092');
for (const [i, p] of PAG.entries()) { const s = win([T(40, 545, p.titolo, 16, 'F2'), righe(515, p.testo), 'q', ...p.dis, 'Q', T(40, 200, p.dida, 10, 'F2'), T(200, 30, String(i + 1), 9)].join('\n'));
  ogg.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 420 595] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${6 + 2 * i} 0 R >>`, `<< /Length ${s.length} >>\nstream\n${s}\nendstream`); }
let pdf = '%PDF-1.4\n'; const pos = ogg.map((o, i) => { const q = pdf.length; pdf += `${i + 1} 0 obj\n${o}\nendobj\n`; return q; }), x = pdf.length;
pdf += `xref\n0 ${ogg.length + 1}\n0000000000 65535 f \n${pos.map(q => String(q).padStart(10, '0') + ' 00000 n \n').join('')}trailer\n<< /Size ${ogg.length + 1} /Root 1 0 R >>\nstartxref\n${x}\n%%EOF\n`;
if (/[^\x00-\xff]/.test(pdf)) throw Error('carattere fuori da WinAnsi');
writeFileSync(F + 'prova-sinapsi.pdf', Buffer.from(pdf, 'latin1'));
const pagine = PAG.map((p, i) => [p.titolo, ...p.testo, p.dida, String(i + 1)].join('\n'));
writeFileSync(F + 'prova.js', 'const PAGINE_PROVA = ' + JSON.stringify(pagine) + ';\n' + readFileSync(QUI + 'prova.js', 'utf8'));
cpSync(QUI + 'isola.js', F + 'isola.js');
// CSP senza host esterni: la rete solo verso la cartella della prova
let html = readFileSync(F + 'index.html', 'utf8').replace(/(http-equiv="Content-Security-Policy" content=")([^"]*)/, (_, a, c) => a + c.replace(/ (https?|wss?):[^ ;]*/g, '')).replace(/<title>[^<]*<\/title>/, '<title>Prova figure</title>')
  .replace(/(<meta name="claude:search" content=")[^"]*/, '$1Pagina di prova: una lezione finta sui segnali nervosi, letta ad alta voce, con le figure che si aprono grandi mentre vengono nominate. Copia vuota dell’app, senza dati personali.').replace(/<script/, '<script src="isola.js"></script>\n<script'); const n = html.length;
if (!(html.indexOf('src="isola.js') > 0 && html.indexOf('src="isola.js') < html.indexOf('src="app.js'))) throw Error('isola.js deve venire prima di app.js');
if (!/Content-Security-Policy" content="default-src 'self'/.test(html) || /Content-Security-Policy" content="[^"]*(https?|wss?):/.test(html)) throw Error('CSP: la rete della prova non è chiusa');
html = html.replace('</body>', '<script src="prova.js" defer></script>\n</body>'); if (html.length === n) throw Error('index.html: </body> non trovato');
writeFileSync(F + 'index.html', html); console.log('OK: ' + F + ' pronta');
