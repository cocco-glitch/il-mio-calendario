// Dati inventati della prova. I piani li crea il motore dell'app, come se fossero nati `nato` giorni fa: così le date sono giuste in qualunque giorno si apra.
// `fatto(g, i)`: g = giorni fa, i = posto della voce nel giorno. `minuti` per argomento: scelti misurando, perché oggi ogni piano abbia voci nuove e nessuno sia finito.
// Per l'anello: ieri è tutto fatto in tutti i piani, l'altro ieri circa metà, dieci giorni fa niente (c'era solo Biologia).
const PIANI_PROVA = [
  { cod: 'BIO', nome: 'Biologia', id: 'ai-prova-bio', nato: 12, esame: 13, ore: 2, minuti: 220, storia: 'quattro giorni saltati, tre di fila, poi ripreso',
    unita: ['La cellula e i suoi confini', 'Membrane e trasporto', 'Enzimi e metabolismo', 'Respirazione cellulare', 'Il DNA e la sua duplicazione', 'Dalla trascrizione alla proteina', 'Mitosi e meiosi', 'Leggi di Mendel ed eccezioni'],
    fatto: (g, i) => ![4, 5, 6, 10].includes(g) && (g !== 2 || i === 0) },
  { cod: 'STO', nome: 'Storia contemporanea', id: 'ai-prova-sto', nato: 9, esame: 30, ore: 1.5, minuti: 220, storia: 'in pari',
    unita: ['L’Europa dopo il 1815', 'Le rivoluzioni del 1848', 'L’unità d’Italia', 'La seconda rivoluzione industriale e la società di massa', 'La Grande guerra', 'Il primo dopoguerra', 'La crisi del 1929', 'La Seconda guerra mondiale'],
    fatto: () => true },
  { cod: 'ENG', nome: 'English literature', id: 'ai-prova-eng', nato: 7, esame: 44, ore: 1, minuti: 180, storia: 'a giorni alterni, e a metà; ieri tutto',
    unita: ['The rise of the novel', 'Romantic poetry', 'The Victorian novel', 'Modernism and the stream of consciousness', 'Theatre after 1945', 'Postcolonial voices'],
    fatto: (g, i) => g === 1 || g % 2 === 1 && i === 0 },
];
const q4 = (q, giusta, altre, e) => ({ q, o: [giusta, ...altre], a: 0, e });
// un quiz per materia: [piano, unità, domande, giuste nell'ultimo tentativo]
const QUIZ_PROVA = [
  ['ai-prova-bio', 0, 2, [
    q4('Che cosa separa la cellula dall’ambiente?', 'La membrana plasmatica', ['Il nucleo', 'Il citoscheletro', 'Il ribosoma'], 'La membrana plasmatica regola ciò che entra e ciò che esce.'),
    q4('Dove si trova il DNA in una cellula eucariote?', 'Soprattutto nel nucleo', ['Solo nei ribosomi', 'Nella membrana', 'Nell’apparato di Golgi'], 'Una piccola parte sta anche nei mitocondri.'),
    q4('Quale organello produce la maggior parte dell’ATP?', 'Il mitocondrio', ['Il lisosoma', 'Il nucleolo', 'Il vacuolo'], 'La respirazione cellulare finisce nel mitocondrio.'),
    q4('Che cosa fanno i ribosomi?', 'Costruiscono le proteine', ['Digeriscono i rifiuti', 'Duplicano il DNA', 'Producono lipidi'], 'Leggono l’mRNA e uniscono gli amminoacidi.')]],
  ['ai-prova-sto', 0, 4, [
    q4('In quale città si tenne il congresso che ridisegnò l’Europa dopo Napoleone?', 'Vienna', ['Parigi', 'Berlino', 'Londra'], 'Il Congresso di Vienna si chiuse nel giugno 1815.'),
    q4('Quale principio rimetteva sul trono le dinastie di prima?', 'Il principio di legittimità', ['Il principio di nazionalità', 'Il suffragio universale', 'Il libero scambio'], 'Era il principio difeso da Talleyrand.'),
    q4('Quali tre potenze firmarono la Santa Alleanza?', 'Russia, Austria e Prussia', ['Francia, Spagna e Portogallo', 'Gran Bretagna, Austria e Francia', 'Russia, Francia e Svezia'], 'Fu firmata nel settembre 1815.'),
    q4('Che cosa era la Carboneria?', 'Una società segreta', ['Un partito legale', 'Un sindacato', 'Un ordine religioso'], 'Agiva di nascosto contro i governi assoluti.')]],
  ['ai-prova-eng', 0, 1, [
    q4('Who wrote “Robinson Crusoe”?', 'Daniel Defoe', ['Jonathan Swift', 'Henry Fielding', 'Laurence Sterne'], 'It was published in 1719.'),
    q4('What is an epistolary novel?', 'A novel told through letters', ['A novel in verse', 'A novel about travel', 'A novel without dialogue'], 'Richardson’s “Pamela” is a famous example.'),
    q4('Which group of readers grew quickly in the eighteenth century?', 'The middle class', ['The clergy only', 'The army', 'The royal court only'], 'More people could read and buy books.')]],
];
const CARTE_PROVA = [
  ['ai-prova-bio', 0, [['Osmosi', 'Passaggio di acqua attraverso una membrana semipermeabile.'], ['Trasporto attivo', 'Va contro gradiente e consuma energia.'], ['Citoscheletro', 'Rete di filamenti che dà forma alla cellula.'], ['Lisosoma', 'Organello che digerisce i materiali.'], ['Nucleolo', 'Zona del nucleo dove nascono i ribosomi.']]],
  ['ai-prova-sto', 0, [['1815', 'Congresso di Vienna.'], ['1830', 'Moti in Francia, Belgio e Polonia.'], ['Restaurazione', 'Ritorno delle dinastie di prima della Rivoluzione.']]],
];
// impegni: [giorni da oggi, dalle, alle, titolo]
const IMPEGNI_PROVA = [[0, '09:00', '11:00', 'Lezione di Biologia'], [0, '18:30', '19:30', 'Palestra'], [1, '11:00', '12:30', 'Ricevimento'], [2, '09:00', '11:00', 'Lezione di Storia'], [4, '16:00', '17:00', 'Dentista'], [-1, '09:00', '11:00', 'Lezione di Biologia'], [3, '15:00', '16:00', 'Presentazione interdisciplinare con il gruppo di laboratorio e discussione dei risultati']];
// promemoria: [giorni da oggi, o null senza data; titolo; già fatto]
const PROMEMORIA_PROVA = [[-3, 'Restituire il libro in biblioteca'], [-1, 'Rispondere alla segreteria'], [0, 'Stampare gli appunti'], [2, 'Comprare i quaderni'], [9, 'Controllare il regolamento dell’appello straordinario e i documenti da portare'], [null, 'Sistemare la scrivania'], [-2, 'Pagare la mensa', true]];

// libri: [id, materia, cartella dove sta se non è quella della materia, titolo, argomenti, altro]. Titoli lunghi, volumi dallo stesso inizio e un nome di file senza spazi: sono i casi che rompono i riquadri.
const LIBRI_PROVA = [
  ['cel', 'Biologia', '', 'Biologia della cellula', ['La cellula e i suoi confini', 'Membrane e trasporto', 'Enzimi e metabolismo'], { preferito: true }],
  ['gen', 'Biologia', '', 'Genetica', []],
  ['pri', 'Biologia', '', 'Principles of Cell Biology and Laboratory Practice, International Edition', ['Membranes and transport', 'Enzymes and metabolism']],
  ['app', 'Biologia', '', 'Appunti_del_corso_lezioni_01-12_compresso_OCR', []],
  ['mic', 'Biologia', 'lab', 'Guida al microscopio ottico', ['Le parti del microscopio', 'Preparare un vetrino']],
  ['sic', 'Biologia', 'sicurezza', 'Regole di sicurezza', []],
  ...['Manuale di storia contemporanea, volume primo', 'Manuale di storia contemporanea, volume secondo', 'L’Ottocento in Europa', 'Le rivoluzioni del 1848', 'L’unità d’Italia nei documenti', 'La società di massa e la seconda rivoluzione industriale in Europa e negli Stati Uniti', 'La Grande guerra', 'Il primo dopoguerra', 'La crisi del 1929', 'Atlante storico'].map((t, i) => ['st' + i, 'Storia contemporanea', '', t, i ? [] : ['L’Europa dopo il 1815', 'Le rivoluzioni del 1848']]),
  ['en1', 'English literature', '', 'A Short History of English Literature, volume 1', ['The rise of the novel', 'Romantic poetry']],
  ['en2', 'English literature', '', 'A Short History of English Literature, volume 2', []],
  ['sta', 'Statistica', '', 'Statistica descrittiva', []], ['neu', 'Neuropsicofarmacologia', '', 'Introduzione alla neuropsicofarmacologia', []], ['dis', 'Dispense del corso integrato di scienze umane', '', 'Dispensa di metodologia', []],
  ['spa', '', '', 'Dispensa senza cartella', []],
];
// cartelle fatte a mano: [id, nome, dentro quale]
const CARTELLE_PROVA = [['lab', 'Laboratorio', 'Biologia'], ['sicurezza', 'Sicurezza e strumenti', 'lab'], ['vuota', 'Da riordinare', '']];
/** Un PDF vero, una pagina per testo: titolo e righe. Così «Leggi» apre qualcosa. */
function pdfProva(pagine) {
  const L = x => x.replace(/[’‘]/g, "'").replace(/[“”«»]/g, '"').replace(/[^\x20-\xff]/g, '-').replace(/[\\()]/g, '\\$&'), o = [], n = pagine.length;
  o.push('<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Count ' + n + ' /Kids [' + pagine.map((_, i) => 4 + i * 2 + ' 0 R').join(' ') + '] >>', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>');
  pagine.forEach(([t, ...righe], i) => { const s = 'BT /F1 16 Tf 56 760 Td (' + L(t) + ') Tj /F1 12 Tf 0 -34 Td 18 TL ' + righe.map(r => '(' + L(r) + ') Tj T*').join(' ') + ' ET';
    o.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents ' + (5 + i * 2) + ' 0 R >>', '<< /Length ' + s.length + ' >>\nstream\n' + s + '\nendstream'); });
  let f = '%PDF-1.4\n'; const dove = o.map((x, i) => { const d = f.length; f += (i + 1) + ' 0 obj\n' + x + '\nendobj\n'; return d; }), x = f.length;
  f += 'xref\n0 ' + (o.length + 1) + '\n0000000000 65535 f \n' + dove.map(d => String(d).padStart(10, '0') + ' 00000 n \n').join('') + 'trailer << /Size ' + (o.length + 1) + ' /Root 1 0 R >>\nstartxref\n' + x + '\n%%EOF';
  return Uint8Array.from(f, c => c.charCodeAt(0));
}
/** I libri coi loro PDF, come se fossero stati scelti da questo dispositivo, e le cartelle. Torna l'id del PDF di ogni libro. */
async function seminaLibri(s) {
  await caricaBibliotecaUI(); const pdf = {}, dove = {}, qui = x => dove[x] || (Cartelle.tutte().find(c => c.nome === x) || {}).id || '';
  const metti = async (nome, pagine) => { const b = pdfProva(pagine), h = [...new Uint8Array(await crypto.subtle.digest('SHA-256', b))].map(x => x.toString(16).padStart(2, '0')).join(''); if (!await PdfCache.conserva('locale-' + h, b, h)) throw Error('i PDF di prova non si salvano'); return { id: 'locale-' + h, nome: nome + '.pdf', versione: h, pagine: pagine.length }; };
  for (const [id, materia, , nome, indice, altro] of LIBRI_PROVA) {
    const p = await metti(nome, [[nome, 'Libro inventato per la prova.'], ...(indice.length ? indice : ['Prima parte', 'Seconda parte']).map(t => [t, 'Qui ci sarebbe il testo del capitolo.', 'Questa pagina serve solo a provare la lettura.'])]); pdf[id] = p.id;
    s({ id: 'lb-prova-' + id, type: 'libro', nome, materia, fonte: 'auto', mappa: null, pdf: [p], ...(indice.length ? { indice: indice.map((capitolo, i) => ({ capitolo, pagina: i + 2 })) } : {}), ...altro });
  }
  const via = await metti('Vecchia dispensa', [['Vecchia dispensa', 'Questo file sta nel cestino.']]); s({ id: 'lb-prova-via', type: 'libro', nome: 'Vecchia dispensa', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [], pdfCestino: [{ ...via, via: Date.now() - 864e5 }] });
  for (const [id, nome, padre] of CARTELLE_PROVA) { dove[id] = 'ct-prova-' + id; s({ id: dove[id], type: 'cartella', nome }); if (padre) { const p = qui(padre); if (!p) throw Error('manca la cartella ' + padre); s({ id: 'posto-' + dove[id], type: 'posto', dove: p }); } }
  LIBRI_PROVA.filter(l => l[2]).forEach(l => s({ id: 'posto-lb-prova-' + l[0], type: 'posto', dove: dove[l[2]] }));
  return pdf;
}

/** «Oggi» come lo si vuole vedere: 0 da fare, 0.5 a metà, 1 finito. Si segnano le voci in ordine d'orario, dei tre piani insieme. */
function segnaOggi(quanto) {
  const o = ymd(oggi()), l = Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => v.min && !v.isBuffer && Studio.dataVoce(v, g, p.id) === o))).sort((a, b) => (a.ora || '99') < (b.ora || '99') ? -1 : 1);
  l.slice(0, Math.round(l.length * quanto)).forEach(v => Studio.segna('step-' + v.k, { fatta: true, data: o }));
}
// 31/12 (N92): la giornata piena. Trenta argomenti di Chimica da L1 a L4 in una voce, più tre a livello singolo, per provare la scala accanto alla giornata. Solo se la si sceglie in copertina.
const TANTI_PROVA = ['Glicolisi', 'Ciclo di Krebs', 'Principi di energetica', 'Termodinamica ed energia libera: entalpia, entropia e spontaneità delle reazioni chimiche in soluzione acquosa', 'Struttura dell’atomo', 'Tavola periodica', 'Legame ionico', 'Legame covalente', 'Forze intermolecolari', 'Stato gassoso', 'Soluzioni e concentrazione', 'Proprietà colligative', 'Velocità di reazione', 'Catalizzatori', 'Equilibrio chimico', 'Acidi e basi', 'Il pH', 'Soluzioni tampone', 'Idrolisi salina', 'Prodotto di solubilità', 'Ossidoriduzioni', 'Pile', 'Elettrolisi', 'Alcani e alcheni', 'Alcoli', 'Aldeidi e chetoni', 'Acidi carbossilici', 'Ammine', 'Carboidrati', 'Lipidi', 'Amminoacidi', 'Proteine', 'Acidi nucleici'];
async function giornataPiena() {
  Object.defineProperty(IA, 'unaChiave', { get: () => true });   // le righe come le vede chi ha l'AI: qui però non parte niente, la rete è chiusa
  const s = r => Stato.salva({ updatedAt: Date.now(), ...r }, true), g = n => ymd(piuGiorni(oggi(), n)), N = ['', 'Comprensione', 'Elaborazione', 'Applicazione', 'Transfer'], p = JSON.parse(JSON.stringify(Studio.pkPiani().find(x => x.id === 'ai-prova-bio'))), pid = 'prova-chi';
  for (const q of Studio.pkPiani()) for (const y of q.giorni) for (const v of y.voci) if (!v.speciale && Studio.dataVoce(v, y, q.id) <= g(0) && !Studio.stepFatto(v.k, q)) Studio.segna('step-' + v.k, { fatta: true, data: Studio.dataVoce(v, y, q.id) });
  s({ id: 'mat-CHI', type: 'materia', codice: 'CHI', nome: 'Chimica', colore: '#e0b020' }); s({ id: 'es-prova-CHI', type: 'esame', nome: 'Esame di Chimica', data: g(13), materie: ['CHI'] });
  const voce = (i, a, b, giorno) => { const h = 8 * 60 + (giorno ? 0 : i * 24); return { k: 'CHI~' + pid + '~U' + (i + 1) + '~L' + a, uid: 'U' + (i + 1), t: TANTI_PROVA[i] + ' · L' + a + (b > a ? '–L' + b : '') + ' ' + N[a] + (b > a ? ' → ' + N[b] : ''), livelloCognitivo: a, ...(b > a ? { livelloFino: b } : {}), min: 24, ora: String(Math.floor(h / 60)).padStart(2, '0') + ':' + String(h % 60).padStart(2, '0'), sorgenteRef: { fileId: Stato.prendi('lb-prova-cel').pdf[0].id, nomeFile: 'x.pdf', pagine: [2, 3, 4] } }; };
  p.id = 'ai-' + pid; p.titolo = 'Chimica'; p.vincoliAI = { ...p.vincoliAI, materiaCodice: 'CHI', livelloObiettivo: 4 }; p.unita = TANTI_PROVA.map((titolo, i) => ({ ...p.unita[0], uid: 'U' + (i + 1), titolo, prereq: [] }));
  p.giorni = [-1, 0, 2, 5].map(n => ({ ...p.giorni[0], data: g(n), voci: n === 0 ? TANTI_PROVA.map((_, i) => i > 3 && i < 7 ? voce(i, 2, 2) : voce(i, 1, 4)) : [4, 5, 6].map(i => { const a = n < 0 ? 1 : n === 2 ? 3 : 4; return voce(i, a, a, 1); }) })); PianiAI.salvaPiano(p);
  // stadi diversi: 1 niente, 2 lezione vista, 3 fino all'appunto e alle flashcard, 4 col quiz da fare, 8 tutto
  const K = i => 'CHI~' + pid + '~U' + (i + 1) + '~L1', uid = i => 'U' + (i + 1), pag = [1, 2, 3, 4];
  const lez = (i, pos) => s({ id: 'lz-pc' + i, type: 'lezione', v: 1, fileId: 'x', pagine: [2, 3, 4], titolo: TANTI_PROVA[i], materia: 'Chimica', livello: 'media', pos, piano: K(i), schermate: pag.map(n => ({ concetto: 'Parte ' + n, pagine: [2], livello: 'media', testo: 'Testo inventato della parte ' + n + '. Serve solo a provare la lettura.', domande: [] })) });
  const app = i => s({ id: 'ap-pc' + i, type: 'appunto', titolo: TANTI_PROVA[i], testo: 'Quello che ricordo, a libro chiuso.', sub: K(i), subMano: 1, creato: g(0) });
  const carte = i => { const m = creaMazzoPiano('ai-' + pid, uid(i), TANTI_PROVA[i]); for (let n = 0; n < 6; n++) { const id = 'ca-pc' + i + '-' + n; s({ id, type: 'carta', mazzo: m, f: 'Domanda ' + (n + 1), r: 'Risposta ' + (n + 1), tipo: 'base' }); s({ id: 'mem-cr-' + id, type: 'memoria', er: 'carta:' + id, d: 5, s: 9, due: g(6), ultimo: g(0), n: 1, log: [] }); } };
  const quiz = async (i, fatte) => { const id = 'qc-pc' + i; await ArchivioQuiz.salvaQuiz({ id, type: 'qcreato', updatedAt: 0, titolo: TANTI_PROVA[i], argomento: TANTI_PROVA[i], materia: 'Chimica', cosa: 'prova', pianoId: 'ai-' + pid, voceId: K(i), uid: uid(i), fonti: [], creato: g(-1) + 'T10:00:00', domande: Array.from({ length: 14 }, (_, k) => ({ id: id + '-' + k, sk: id, t: 'mcq', c: TANTI_PROVA[i], d: 'Domanda inventata ' + (k + 1) + ' su ' + TANTI_PROVA[i] + '?', o: ['La risposta giusta', 'Una sbagliata', 'Un’altra sbagliata', 'Ancora sbagliata'], r: 0, e: 'Spiegazione inventata.', bloomLevel: k < 8 ? 3 : 4 })) });
    for (let k = 0; k < fatte; k++) s({ id: 'sq-' + id + '-' + k, type: 'statq', sk: id, n: 1, ok: 1, esito: true, ultima: g(0) }); };
  lez(1, 3); lez(2, 3); app(2); carte(2); lez(3, 3); app(3); carte(3); await quiz(3, 0); lez(7, 3); app(7); carte(7); await quiz(7, 14); await Stato.scritto();
}
/** Riempie l'app: materie, piani con i giorni fatti e saltati, esami, quiz, carte, una lezione a metà, un appunto, gli impegni, i libri. */
async function semina() {
  await Studio.pronto(); await caricaMotoreStudio(); await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); await ArchivioQuiz.pronto();
  const s = r => Stato.salva({ updatedAt: 0, ...r }, true), giorno = n => ymd(piuGiorni(oggi(), n)), V = window.Date, UN = 864e5;
  // gli aiuti di oggi indicano pulsanti che nel layout nuovo possono non esserci più
  Stato.salva({ ...imp(), onboardingSaltato: true, aiutiVisti: Aiuti.ELENCO.map(a => a.id), ...ACCENDI });
  // prima gli impegni: i piani devono girarci intorno
  IMPEGNI_PROVA.forEach(([n, da, a, titolo], k) => s({ id: 'ev-prova-' + k, type: 'evento', titolo, inizio: giorno(n) + 'T' + da, fine: giorno(n) + 'T' + a, tuttoIlGiorno: false }));
  PROMEMORIA_PROVA.forEach(([n, titolo, fatto], k) => s({ id: 'ta-prova-' + k, type: 'task', titolo, ...(n === null ? {} : { scadenza: giorno(n) }), priorita: 0, fatto: !!fatto, ...(fatto ? { fattoIl: giorno(n) } : {}) }));
  const colori = { BIO: '#a78bfa', STO: '#e9a23b', ENG: '#6c8cff' };
  for (const p of PIANI_PROVA) {
    s({ id: 'mat-' + p.cod, type: 'materia', codice: p.cod, nome: p.nome, colore: colori[p.cod] });
    const data = giorno(p.esame), U = p.unita.map((titolo, i) => ({ uid: 'U' + (i + 1), titolo, prereq: [], densita: 3, minutiBase: p.minuti, concettiChiave: [] }));
    // l'orologio torna indietro solo mentre nasce il piano
    const salto = p.nato * UN; window.Date = class extends V { constructor(...a) { if (a.length) super(...a); else super(V.now() - salto); } static now() { return V.now() - salto; } };
    let x; try {
      x = await Pianificatore.creaPiano({ materiaCodice: p.cod, archetipo: p.cod === 'BIO' ? 'scienze_sperimentali' : 'umanistico', sorgentiDriveIds: [], dataTarget: data, livelloPartenza: 'intermedio', livelloObiettivo: 3, giorniFinale: Pianificatore.giorniFinaleDi(ymd(oggi()), data),
        finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: p.ore, livelloIntensita: 2, profiloBio: { cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 50 } },
      PianiAI.dipendenze({ usaAI: false, unita: U, pid: p.id, titolo: p.nome }));
      if (!x.piano) throw Error('il piano di ' + p.nome + ' non nasce: ' + x.fatt?.stato); PianiAI.salvaPiano(x.piano);
    } finally { window.Date = V; }
    for (const g of x.piano.giorni) { const fa = Math.round((daYmd(ymd(oggi())) - daYmd(g.data)) / UN); if (fa <= 0) continue;
      g.voci.filter(v => v.min && !v.isBuffer).forEach((v, i) => { if (!p.fatto(fa, i)) return; Studio.segna('step-' + v.k, { fatta: true, data: g.data });
        s({ id: 'ses-prova-' + p.cod + '-' + g.data + '-' + i, type: 'sessione', data: g.data, inizio: g.data + 'T' + (v.ora || '16:00'), minuti: v.min, m: p.cod, k: v.k, titolo: v.t }); }); }
    s({ id: 'es-prova-' + p.cod, type: 'esame', nome: 'Esame di ' + p.nome, data, materie: [p.cod] });
  }
  for (const [pid, i, giuste, dd] of QUIZ_PROVA) { const p = PIANI_PROVA.find(x => x.id === pid), id = 'qc-prova-' + p.cod;
    await ArchivioQuiz.salvaQuiz({ id, type: 'qcreato', updatedAt: 0, titolo: p.unita[i], argomento: p.unita[i], materia: p.nome, cosa: 'prova', pianoId: pid, uid: 'U' + (i + 1), fonti: [], domande: dd.map((d, k) => ({ id: id + '-' + k, sk: id, t: 'mcq', lv: 'Base', ...d })), daRivedere: [], creato: new Date(Date.now() - 3 * UN).toISOString(), modelli: [], scartate: 0 });
    dd.forEach((_, k) => s({ id: 'sq-' + id + '-' + k, type: 'statq', sk: id, n: 1, ok: k < giuste ? 1 : 0, esito: k < giuste, ultima: giorno(-2) })); Studio.segna(id, { fatta: true, data: giorno(-2), punteggio: Math.round(100 * giuste / dd.length) }, false); }
  for (const [pid, i, cc] of CARTE_PROVA) { const m = creaMazzoPiano(pid, 'U' + (i + 1), PIANI_PROVA.find(x => x.id === pid).unita[i]);
    cc.forEach(([f, r], k) => { const id = 'ca-' + pid + '-' + k; s({ id, type: 'carta', mazzo: m, f, r, tipo: 'base' }); if (k < 3) s({ id: 'mem-cr-' + id, type: 'memoria', er: 'carta:' + id, d: 5, s: 3, due: giorno(k - 1), ultimo: giorno(k - 4), log: [] }); }); }
  const pdf = await seminaLibri(s);
  const bio = Studio.pkPiani().find(p => p.id === 'ai-prova-bio'), prima = bio.giorni.flatMap(g => g.voci).find(v => v.uid === 'U3' && v.livelloCognitivo === 1);
  s({ id: 'lz-prova', type: 'lezione', v: 1, fileId: pdf.cel, pagine: [2, 3, 4], titolo: 'Enzimi e metabolismo', materia: 'Biologia', livello: 'media', pos: 1, piano: prima?.k, schermate: [
    ['Che cosa fa un enzima', 'Un enzima abbassa l’energia che serve a far partire una reazione.\n\nNon si consuma: finita una reazione, ne comincia un’altra.'], ['Il sito attivo', 'La molecola su cui l’enzima lavora si lega in un punto preciso, il sito attivo.\n\nLa forma conta: se cambia, l’enzima lavora meno.'], ['Che cosa lo rallenta', 'Temperatura e pH troppo lontani dal valore adatto cambiano la forma dell’enzima.']].map(([concetto, testo], k) => ({ concetto, pagine: [k + 2], testo, livello: 'media', altri: {}, domande: [] })) });
  s({ id: 'ap-prova', type: 'appunto', titolo: 'Dubbi da chiedere a lezione', testo: 'Perché la meiosi ha due divisioni?\n\nRivedere: differenza fra osmosi e diffusione.', creato: giorno(-3) });
  await Stato.scritto();
}
