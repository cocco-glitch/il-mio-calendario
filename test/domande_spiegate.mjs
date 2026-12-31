// N79 (31/12, voce dell'utente): le domande di verifica della lezione riguardano solo ciò che è già stato spiegato (07-scrividomande.ts, 07-domandelezione.ts). A 0 token, modello finto.
// - il prompt porta la spiegazione e i titoli prima e dopo; una domanda resta se la sua «prova» è nella spiegazione di qui o di prima, anche con sinonimi;
// - senza prova si guardano le parole: quella del concetto dopo passa a lui (se non è ancora spiegato aspetta, non si vede e non conta), quella di nessuno cade;
// - con meno di 2 a scelta UNA richiesta in più, mai due; - lezioni già fatte: non conta, e domande, risposte e record restano identici. Più materie.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
const SRC = join(dirname(fileURLToPath(import.meta.url)), '..', 'src'), leggi = f => readFileSync(join(SRC, f), 'utf8');
const js = ['01-json.ts', '07-calcolo.ts', '07-rimandi.ts', '07-locale.ts', 'su-richiesta/07-numeri.ts', 'su-richiesta/07-indicepagine.ts', 'su-richiesta/07-testowind.ts', 'su-richiesta/07-domandelezione.ts', 'su-richiesta/07-scrividomande.ts', 'su-richiesta/07-mappapagine.ts', 'su-richiesta/07-ripresi.ts'].map(leggi).join('\n');
const m3 = leggi('03-modello.ts'), i3 = m3.indexOf('const UnioneLz = {'), UNI = m3.slice(i3, m3.indexOf('\n};', i3) + 3);
const richieste = []; let risposte = [];
const IA = { chiedi: async m => { if (!m[0].content.includes('domande di verifica')) return { j: null };   // la riparazione delle opzioni lunghe è un'altra chiamata (lezione_domande.py)
  richieste.push(m[0].content); const j = risposte.shift(); if (j instanceof Error) throw j; return { j }; } };
const ARCH = [], ST = { tutti: () => ARCH, prendi: id => ARCH.find(z => z.id === id) };   // per «Ripresi»: le lezioni salvate
const D = new Function('Stato', 'Domande', 'trovaScheda', 'nomeMateria', 'gruppoDomanda', 'ymd', 'localStorage', 'impronta', 'IA', 'carattereWind', 'avviso', 'Registro', 'IN_ARTEFATTO', 'console', ts.transpile(js + '\n' + UNI, { target: ts.ScriptTarget.ES2022 }) + '\nreturn { ...DomandeLezione, ...ScriviDomande, UnioneLz, Ripresi };')(ST, { aperte: () => [], tutte: () => [] }, () => null, m => m, x => x.materia, d => d.toISOString().slice(0, 10), { getItem: () => null, setItem() {} }, x => createHash('sha1').update(x).digest('hex'), IA, () => 'CARATTERE', () => 0, { errore() {} }, true, { ...console, warn() {} });
let ok = 0, ko = 0; const t = (c, m) => { c ? ok++ : ko++; console.log((c ? '  ok  ' : ' FAIL ') + m); };
const sch = (concetto, testo, domande = []) => ({ concetto, pagine: [1], livello: 'media', testo, domande });
const dom = (q, giusta, altre, prova, spieg = 'Lo dice il libro [p. 1].') => ({ q, opts: [giusta, ...altre], giusta, spieg, ...(prova === undefined ? {} : { prova }) });
const LEZIONI = {
  fisiologia: [sch('Potenziale di riposo', 'A riposo la membrana del neurone è polarizzata: l’interno è negativo rispetto all’esterno [p. 77]. La pompa sodio-potassio porta fuori tre ioni sodio e dentro due ioni potassio, e consuma energia [p. 77].'),
    sch('Potenziale d’azione', 'Quando lo stimolo supera la soglia si aprono i canali del sodio e la membrana si depolarizza [p. 78]. Poi escono gli ioni potassio e la cellula si ripolarizza; segue un periodo refrattario [p. 78].')],
  economia: [sch('Prodotto interno lordo', 'Il prodotto interno lordo è il valore dei beni e servizi finali prodotti in un paese in un anno [p. 4]. I beni intermedi non si contano, altrimenti lo stesso valore entrerebbe due volte [p. 4].'),
    sch('Bilancia commerciale', 'La bilancia commerciale è la differenza tra esportazioni e importazioni [p. 6]. Se le importazioni superano le esportazioni il paese è in disavanzo [p. 6].')],
  diritto: [sch('Capacità giuridica', 'La capacità giuridica si acquista con la nascita: chiunque può essere titolare di diritti e doveri [p. 10].'),
    sch('Capacità di agire', 'La capacità di agire si acquista a diciotto anni e permette di compiere da soli atti validi, come firmare un contratto [p. 11].')],
};
const lez = k => ({ id: 'lz-1', schermate: structuredClone(LEZIONI[k]) }), O = { pagine: k => 'PAG' + k, manda: async f => f(''), livello: 'default', opzioni: 'quick' };
const fai = async (lz, i, ...r) => { richieste.length = 0; risposte = r; await D.scrivi(lz, i, O); return lz.schermate[i].domande.map(d => d.q); };

const F1 = dom('Una cellula ferma nel tempo mantiene lo squilibrio di cariche perché…', 'spende energia per spostare ioni', ['non ha ioni', 'è impermeabile', 'è morta'], 'La pompa sodio-potassio porta fuori tre ioni sodio e dentro due ioni potassio'),
  F2 = dom('Come sono le cariche dentro la cellula a riposo?', 'negative rispetto a fuori', ['positive', 'uguali', 'assenti'], 'l’interno è negativo rispetto all’esterno'),
  F3 = dom('Che cosa segue la ripolarizzazione?', 'un periodo refrattario', ['una nuova soglia', 'la morte', 'niente'], 'segue un periodo refrattario dopo la ripolarizzazione'),
  F4 = dom('Quale molecola lega l’ossigeno nel sangue?', 'l’emoglobina', ['la mielina', 'il collagene', 'l’insulina'], 'L’emoglobina lega l’ossigeno nel sangue');
{ let lz = lez('fisiologia'), q = await fai(lz, 0, { domande: [F1, F2, F3, F4], perche: { q: 'Perché la pompa consuma energia?', attesa: 'Perché sposta ioni contro corrente [p. 77].', prova: 'porta fuori tre ioni sodio e dentro due ioni potassio, e consuma energia [p. 77]' } });
  t(q.length === 3 && q[0] === F1.q && q[1] === F2.q, 'fisiologia: restano le due provate, anche con parole diverse, e il «Perché…?» (' + q.length + ')');
  t(lz.schermate[1].attesa?.map(d => d.q).join() === F3.q, 'quella del concetto dopo aspetta lì, senza vedersi'); t(!JSON.stringify(lz).includes('emoglobina'), 'quella che nessuno regge cade'); t(richieste.length === 1, 'una sola richiesta');
  const p = richieste[0]; t(p.includes('SPIEGAZIONE\nA riposo la membrana') && p.includes('PAGINE\nPAG0') && /vengono dopo: Potenziale d’azione\./.test(p) && !/prima ha già studiato/.test(p), 'il prompt porta la spiegazione, le pagine e il titolo dopo');
  q = await fai(lz, 1, { domande: [dom('Che cosa apre i canali del sodio?', 'lo stimolo oltre la soglia', ['il riposo', 'la pompa', 'il glucosio'], 'Quando lo stimolo supera la soglia si aprono i canali del sodio'), dom('Che cosa esce mentre la cellula si ripolarizza?', 'gli ioni potassio', ['il sodio', 'l’acqua', 'il calcio'], 'Poi escono gli ioni potassio e la cellula si ripolarizza')] });
  t(q.length === 3 && q.includes(F3.q) && !lz.schermate[1].attesa, 'spiegato il concetto dopo, la domanda in attesa entra (' + q.length + ')'); t(/prima ha già studiato: Potenziale di riposo\./.test(richieste[0]), 'e il prompt dice i concetti prima'); }
{ const lz = lez('economia'), B = dom('Quando un paese è in disavanzo commerciale?', 'quando le importazioni superano le esportazioni', ['quando esporta di più', 'mai', 'a fine anno']), A = dom('Che cosa si somma nel prodotto interno lordo?', 'il valore dei beni e servizi finali', ['i beni intermedi', 'i debiti', 'i salari']),
    A2 = dom('Perché un fornaio e il suo mugnaio non si sommano entrambi?', 'lo stesso valore entrerebbe due volte', ['il pane è gratis', 'la farina è estera', 'non lavorano'], 'altrimenti lo stesso valore entrerebbe due volte');
  let q = await fai(lz, 0, { domande: [A, B] }, { domande: [A2, B] });
  t(richieste.length === 2 && q.join() === [A.q, A2.q].join(), 'economia: senza prova decidono le parole; con una sola buona si richiede una volta (' + richieste.length + ', ' + q.join(' | ') + ')'); t(/Queste non andavano[^\n]*disavanzo[^\n]*Scrivine altre, diverse anche da «Che cosa si somma/.test(richieste[1]), 'la seconda richiesta dice quali non vanno e quali ci sono già');
  t(lz.schermate[1].attesa.length === 1, 'la stessa domanda scartata due volte aspetta una volta sola');
  const l2 = lez('economia'); q = await fai(l2, 0, { domande: [A, B] }, { domande: [B] }, { domande: [A2] }); t(richieste.length === 2 && q.length === 1, 'mai una terza richiesta: si tiene ciò che c’è');
  const l3 = lez('economia'); q = await fai(l3, 0, { domande: [A, B] }, Error('rete')); t(q.length === 1, 'se la richiesta in più cade restano le buone');
  const l4 = lez('economia'); let e = ''; await fai(l4, 0, { domande: [B] }, { domande: [B] }).catch(x => { e = x.message; }); t(/nessuna domanda valida/.test(e) && !l4.schermate[0].domande.length, 'nessuna buona: lo dice, come prima');
  const l5 = lez('economia'); l5.schermate[1].testo = ''; await fai(l5, 0, { domande: [A, A2, B] }).catch(() => 0); t(!l5.schermate[0].domande.some(d => d.q === B.q), 'economia: il concetto dopo non è ancora scritto: la domanda non resta qui'); }
{ const lz = lez('diritto'), v = [dom('Quando si acquista la capacità giuridica?', 'con la nascita', ['a diciotto anni', 'col matrimonio', 'col voto']), dom('Che cosa permette la capacità di agire?', 'compiere da soli atti validi, come un contratto', ['nascere', 'ereditare soltanto', 'niente']), { q: 'Perché un neonato può ereditare?', giusta: 'Perché è già titolare di diritti e doveri [p. 10].', perche: true }];
  v[0].esiti = [1]; v[1].esiti = [0]; v[1].scelta = 'nascere'; v[1].inviati = 0; lz.schermate[0].domande = v; const prima = JSON.stringify(lz);
  t(D.conta(lz, v[0]) && !D.conta(lz, v[1]) && D.conta(lz, v[2]), 'diritto, lezione già fatta: non conta solo quella del concetto dopo'); t(/non te l'ho ancora spiegato/.test(D.nota(lz, v[1])) && D.nota(lz, v[0]) === '', 'e lo dice'); t(JSON.stringify(lz) === prima, 'domande, risposte e record identici');
  v[0].nonConta = true; t(/lunghezza/.test(D.nota(lz, v[0])) && !D.conta(lz, v[0]), 'la nota della lunghezza resta com’era');
  const n = dom('Che cosa si acquista a diciotto anni?', 'la capacità di agire', ['la nascita', 'un nome', 'un voto'], ''); lz.schermate[0].domande.push(n); t(D.conta(lz, n), 'una domanda nuova non si rigiudica'); }
{ const lz = lez('fisiologia'), s = lz.schermate[0]; s.altri = { breve: { testo: 'Dentro la cellula ci sono più cariche negative che fuori [p. 77].' } }; t(D._.posto(lz, 0, dom('Che cariche prevalgono dentro?', 'le negative', ['a', 'b', 'c'], 'Dentro la cellula ci sono più cariche negative che fuori')) === 'qui', 'vale anche la prova di un altro livello già scritto');
  t(D._.posto(lz, 1, F1) === 'qui', 'ciò che è stato spiegato prima è a posto'); t(!D._.provata({ prova: 'ioni sodio' }, s.testo) && !D._.provata({ prova: '' }, s.testo), 'una prova di 2 parole non prova niente'); }
const riapri = lz => JSON.parse(JSON.stringify(lz));   // chiusa e riaperta: resta solo ciò che è nel record
{ let prima = 0, perse = 0, doppie = 0; const mat = ['fisiologia', 'economia'];   // D, condizione 3: 10 giri, 0 mostrate prima, 0 perse dopo
  for (let g = 0; g < 10; g++) { let lz = lez(mat[(g >> 1) % 2]); const [a, b] = lz.schermate, w = (x, da, n) => x.testo.replace(/ \[p\. \d+\]/g, '').split(/[.:]\s/)[da].split(' ').slice(0, n).join(' '), fr = (x, k) => w(x, k, 30);
    const qui = [dom('Prima domanda di qui ' + g + '?', w(a, 0, 5), ['x', 'y', 'z'], fr(a, 0)), dom('Altra cosa letta poco fa?', w(a, 1, 6), ['x', 'y', 'z'], fr(a, 1))], poi = dom('Giro ' + g + ', riguarda il seguito?', fr(b, 0), ['x', 'y', 'z'], g % 2 ? fr(b, 0) : undefined);
    const testo2 = b.testo; if (g % 2) b.testo = '';   // metà dei giri: il concetto dopo non è ancora scritto (c'è solo la sua pagina)
    const o = { ...O, pagine: k => (k ? testo2 : a.testo) }; richieste.length = 0; risposte = [{ domande: [...qui, poi] }]; await D.scrivi(lz, 0, o); lz = riapri(lz);
    if (lz.schermate.some(x => x.domande.some(d => d.q === poi.q))) prima++;
    const vecchia = riapri(lz); delete vecchia.schermate[1].attesa; lz = riapri(D.UnioneLz.unisci({ ...vecchia, type: 'lezione' }, { ...lz, type: 'lezione' }) || vecchia);   // vince una copia più nuova che non ce l'ha
    lz.schermate[1].testo = testo2; risposte = [{ domande: [dom('Seconda schermata, giro ' + g + '?', w(lz.schermate[1], 1, 6), ['x', 'y', 'z'], fr(lz.schermate[1], 1)), dom('Una terza cosa ancora?', w(lz.schermate[1], 0, 4), ['x', 'y', 'z'], fr(lz.schermate[1], 0))] }]; await D.scrivi(lz, 1, o); lz = riapri(lz);
    const n = lz.schermate[1].domande.filter(d => d.giusta === poi.giusta || d.q === poi.q).length; if (!n) perse++; if (lz.schermate[1].attesa) doppie++; }
  t(!prima && !perse && !doppie, 'domande in attesa, 10 giri con chiusura, riapertura e sync: mostrate prima ' + prima + ', perse ' + perse + ', rimaste in attesa ' + doppie); }
for (const k of ['fisiologia', 'economia']) {   // D, 31/12: due dispositivi scollegati, attese diverse sullo stesso concetto: si tengono tutte
  const U = D.UnioneLz, con = (t, ...q) => { const z = { ...lez(k), type: 'lezione', updatedAt: t }; z.schermate[1].attesa = q.map(x => dom(x, 'giusta di ' + x, ['x', 'y', 'z'], '')); return z; }, qq = z => z.schermate[1].attesa.map(d => d.q).join();
  const x = con(1, 'Prima?', 'Comune?'), y = con(2, 'Comune?', 'Seconda?'), u = U.unisci(y, x), w = U.unisci(x, y);
  t(!!u && !!w && qq(u) === 'Comune?,Seconda?,Prima?' && qq(w) === 'Prima?,Comune?,Seconda?', k + ', due attese diverse: restano tutte, la comune una volta (' + (u ? qq(u) : 'persa') + ')');
  const g = con(3, 'Prima?'); g.schermate[1].attesa = 'guasto'; let e = ''; try { U.unisci(x, g); e = qq(U.unisci(g, x)); } catch (z) { e = 'errore ' + z.message; } t(e === 'Prima?,Comune?', k + ': un campo guasto non ferma l’unione (' + e + ')');
  t(!!u && !U.unisci(u, x) && !U.unisci(u, y) && !U.unisci(u, u), k + ': riunire le stesse copie non cambia più niente'); }
{ // il limite resta quello di prima: da due elenchi pieni (5 + 5) lo studente ne vede al più 5 a scelta, e sono le stesse da qualunque dispositivo si parta
  const U = D.UnioneLz, P = ['nascita', 'contratto', 'eredità', 'matrimonio', 'voto', 'patente', 'lavoro', 'residenza', 'tutela', 'impresa'], con = (t, l) => { const z = { ...lez('diritto'), type: 'lezione', updatedAt: t }; z.schermate[1].attesa = l.map(x => dom(x + '?', x + ' ' + x, ['x', 'y', 'z'], 'permette di compiere da soli atti validi, come firmare')); return z; };
  const x = con(1, P.slice(0, 5)), y = con(2, P.slice(5)), u = U.unisci(y, x), v = U.unisci(riapri(y), riapri(x)); t(u.schermate[1].attesa.length === 10 && JSON.stringify(u) === JSON.stringify(v), 'due elenchi pieni: nessuna persa, stesso risultato sui due dispositivi');
  const q = await fai(u, 1, { domande: [dom('Che cosa si acquista a diciotto anni?', 'la capacità di agire', ['x', 'y', 'z'], 'La capacità di agire si acquista a diciotto anni')] }); t(q.length === 5 && !u.schermate[1].attesa, 'e a schermo restano al più 5 (' + q.length + ')'); }
{ let diverse = 0, tolte = 0;   // 79-5: lezioni già fatte, 10 giri di apertura, giudizio e sync con una copia più vecchia: niente cambia, campo per campo
  for (let g = 0; g < 10; g++) { let lz = { ...lez('diritto'), type: 'lezione', updatedAt: 5 + g }; lz.schermate[0].domande = [{ ...dom('Quando si acquista la capacità giuridica?', 'con la nascita', ['mai', 'tardi', 'boh']), esiti: [1, 0], inviati: g % 3, scelta: 'mai' }, { ...dom('Che cosa permette la capacità di agire?', 'compiere da soli atti validi, come un contratto', ['nascere', 'ereditare', 'niente']), esiti: [0], scelta: 'nascere' }];
    const era = JSON.stringify(lz), copia = riapri(lz); copia.updatedAt = 1; copia.schermate[0].domande[0].esiti = [1];
    for (let k = 0; k < 3; k++) { lz.schermate.forEach(x => x.domande.forEach(d => { D.conta(lz, d); D.nota(lz, d); })); lz = riapri(D.UnioneLz.unisci(lz, copia) || lz); if (!D.conta(lz, lz.schermate[0].domande[1])) tolte++; } if (JSON.stringify(lz) !== era) diverse++; }
  t(!diverse && tolte === 30, 'lezioni già fatte, 10 giri con riaperture e sync: record cambiati ' + diverse + ', fuori posto riconosciute ' + tolte + '/30'); }
for (const [k, buona, dopo] of [['diritto', dom('Quando si acquista la capacità giuridica?', 'con la nascita', ['mai', 'tardi', 'boh']), dom('Che cosa permette la capacità di agire?', 'compiere da soli atti validi, come un contratto', ['nascere', 'ereditare', 'niente'])],
  ['economia', dom('Che cosa si somma nel prodotto interno lordo?', 'il valore dei beni e servizi finali', ['i debiti', 'i salari', 'niente']), dom('Quando un paese è in disavanzo?', 'quando le importazioni superano le esportazioni', ['mai', 'a fine anno', 'sempre'])]]) {
  const z = { ...lez(k), type: 'lezione', titolo: k, updatedAt: 0 }, di = x => (ARCH.splice(0, 9, x), D.Ripresi._.validi(D.Ripresi._.errori({ ...lez('fisiologia'), id: 'altra' }), 99).map(y => y.q).join('|')); for (const d of [buona, dopo]) d.esiti = [0]; z.schermate[0].domande = [buona, dopo];
  t(di(z) === buona.q, '«Ripresi», ' + k + ': torna l’errore vero, non la domanda di prima fuori posto (' + di(z) + ')'); }
for (const k of ['fisiologia', 'economia', 'diritto']) {   // D, 31/12: «Ripresi» e la nota della lezione dicono la stessa cosa; una spiegazione che non c'è ancora non toglie niente
  const [a, b] = LEZIONI[k], fr = x => x.testo.replace(/ \[p\. \d+\]/g, '').split(/[.:;]\s/)[0], z = { ...lez(k), type: 'lezione', titolo: k, updatedAt: 0 }, tutte = () => z.schermate.flatMap(s => s.domande);
  z.schermate[0].domande = [dom('Domanda di qui?', fr(a), ['x', 'y', 'w']), dom('Domanda del seguito?', fr(b), ['x', 'y', 'w'])]; z.schermate[1].domande = [dom('Domanda della seconda?', fr(b), ['x', 'y', 'w']), dom('Domanda di prima?', fr(a), ['x', 'y', 'w'])]; for (const d of tutte()) d.esiti = [1, 0];
  const di = x => (ARCH.splice(0, 9, x), D.Ripresi._.validi(D.Ripresi._.errori({ ...lez('fisiologia'), id: 'altra' }), 99).map(y => y.q).sort().join('|')), era = JSON.stringify(z), senza = x => tutte().filter(d => !D.nota(z, d)).map(d => d.q).sort().join('|');
  t(di(z) === senza() && tutte().length - di(z).split('|').length === 1, k + ': spariscono solo quelle con la nota (' + (tutte().length - di(z).split('|').length) + ' su ' + tutte().length + ')'); t(JSON.stringify(z) === era, k + ': risposte e storico intatti');
  const prima = di(z).split('|'); for (const [n, m] of [[[0], 'la prima'], [[1], 'la seconda'], [[0, 1], 'tutte']]) { const y = riapri(z); for (const i of n) y.schermate[i].testo = ''; const v = di(y).split('|');   // vuota la seconda, quella di dopo resta fuori: la spiegazione della sua schermata c'è e non ne parla
    t(prima.every(q => v.includes(q)) && (!n.includes(0) || v.length === 4), k + ', spiegazione vuota (' + m + '): nessuna a posto sparisce (' + v.length + ' su 4)'); } }
{ // 31/12: «Ripresi» giudica solo gli errori che servono (tutti insieme, 50 lezioni: 5,7 s di pagina ferma a CPU 4×). Si contano le lezioni lette, non i millisecondi
  const lette = new Set(), l = Array.from({ length: 60 }, (_, n) => { const z = { ...lez(n % 2 ? 'economia' : 'diritto'), id: 'lz-v' + n, type: 'lezione', titolo: 'T' + n, updatedAt: 0 }, s = z.schermate[0], testo = s.testo; Object.defineProperty(s, 'testo', { enumerable: true, get() { lette.add(n); return testo; } });
    s.domande = [{ ...dom('Domanda ' + n + '?', testo.split(' [')[0], ['x', 'y', 'w']), esiti: [0] }]; return z; }), q = { ...lez('economia'), id: 'altra' };
  ARCH.splice(0, 99, ...l); const c = D.Ripresi._.candidati(q, D.Ripresi._.errori(q)); t(c.length === 12 && lette.size <= 18, '«Ripresi», 60 lezioni con errori: ' + c.length + ' candidate, lezioni lette ' + lette.size); }
console.log(ko ? ko + ' FALLITI' : 'TUTTO OK (' + ok + ')'); process.exit(ko ? 1 : 0);
