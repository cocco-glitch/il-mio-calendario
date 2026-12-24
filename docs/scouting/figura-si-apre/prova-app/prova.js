// Pagina iniziale della prova, dati finti e tempi misurati. Caricato dopo l'app; PAGINE_PROVA lo scrive prepara.mjs.
(async () => {
  const L = 'prova-sinapsi', q = (d, g, s) => ({ q: d, giusta: g, spieg: s, opts: undefined });
  const dom = (d, g, altre, s, posto) => { const opts = [...altre]; opts.splice(posto, 0, g); return { ...q(d, g, s), opts }; };
  const SCH = [
    { concetto: 'Il neurone', pagine: [1], testo: 'Un neurone fa due cose: ascolta e avvisa. Ascolta con i dendriti, che raccolgono i segnali delle altre cellule [p. 1].\n\nIl corpo cellulare mette insieme tutto quello che arriva. Molti segnali sono deboli: da soli non bastano, sommati sì. Se la somma è abbastanza forte, il neurone risponde con un impulso [p. 1].\n\nL’impulso non torna indietro: parte vicino al corpo cellulare e corre verso l’altra estremità. La risposta è tutto o niente. Uno stimolo più forte non dà un impulso più grande, ne dà di più in un secondo [p. 1].\n\nOgni parte ha il suo compito, e conviene guardarle insieme. La Figura 1.1 mostra il percorso del segnale: entra dai dendriti, passa dal corpo cellulare ed esce lungo l’assone. In fondo ci sono i terminali, dove il messaggio passa a un’altra cellula [p. 1].\n\nLa guaina mielinica copre l’assone a tratti. Grazie a questi tratti l’impulso viaggia più veloce [p. 1].',
      domande: [dom('Quale parte porta il segnale lontano dal corpo cellulare?', 'L’assone', ['Il dendrite', 'Il nucleo', 'Il recettore'], 'L’assone conduce l’impulso fino ai terminali [p. 1].', 2)] },
    { concetto: 'La sinapsi chimica', pagine: [2, 3], testo: 'Due neuroni vicini, in una sinapsi chimica, non si toccano: fra loro resta uno spazio piccolissimo, la fessura sinaptica [p. 2].\n\nLo spazio è sottile, ma basta a fermare il segnale elettrico. Per passare dall’altra parte il messaggio cambia forma: da elettrico diventa chimico [p. 2].\n\nLa sostanza che lo porta si chiama neurotrasmettitore. È già pronta prima che arrivi l’impulso, raccolta in piccole vescicole dentro il terminale. Così il neurone non deve prepararla ogni volta [p. 2].\n\nLa cellula dopo non assorbe il messaggio a caso. Lo riconosce, perché sulla sua membrana ci sono i recettori, adatti proprio a quella sostanza [p. 2].\n\nPer capire come passa il messaggio serve vedere i due lati. Nella Figura 1.2 il terminale sta sopra, con le vescicole piene di neurotrasmettitore. Sotto c’è la cellula dopo, con i recettori già pronti [p. 2].\n\nQuando arriva l’impulso, il segnale elettrico diventa chimico. La Figura 1.3 divide il rilascio in tre passaggi: entra il calcio, la vescicola si fonde con la membrana, il neurotrasmettitore raggiunge i recettori. Molti farmaci usati in psichiatria agiscono proprio qui, sulla sinapsi [p. 3].',
      domande: [dom('Quale ione, entrando nel terminale, fa partire il rilascio?', 'Il calcio', ['Il cloro', 'Il magnesio', 'Il ferro'], 'Il calcio entra e le vescicole si fondono con la membrana [p. 3].', 1)] },
    { concetto: 'Il potenziale d’azione', pagine: [4], testo: 'A riposo l’interno del neurone è negativo rispetto all’esterno, circa −70 mV [p. 4].\n\nQuesta differenza di carica è una riserva: il neurone la tiene pronta e la usa quando serve. Finché non succede niente, il valore resta quasi fermo [p. 4].\n\nUno stimolo piccolo sposta il potenziale di poco, e poi tutto torna come prima. Conta un valore preciso, la soglia. Sotto la soglia l’impulso non parte, sopra parte sempre [p. 4].\n\nPassata la soglia, si aprono in fretta i canali del sodio. Il sodio entra e porta cariche positive: l’interno, che era negativo, per un attimo diventa positivo [p. 4].\n\nPoi tocca al potassio, che esce e riporta il potenziale verso il basso. Il ritorno è un po’ più lento della salita [p. 4].\n\nSe lo stimolo supera la soglia, tutto cambia in pochi millesimi di secondo. La Figura 1.4 segue il potenziale nel tempo: sale quando entra il sodio e scende quando esce il potassio. Prima di tornare a riposo va per un attimo sotto il valore di partenza [p. 4].',
      domande: [dom('Che cosa fa salire il potenziale dopo la soglia?', 'L’ingresso di sodio', ['L’uscita di potassio', 'L’ingresso di cloro', 'L’uscita di calcio'], 'Superata la soglia entra sodio e il potenziale sale [p. 4].', 3)] },
  ].map(s => ({ ...s, livello: 'media', altri: {}, domande: s.domande }));
  const fino = async f => { while (!f()) await new Promise(r => setTimeout(r, 100)); };
  await fino(() => typeof Stato !== 'undefined' && document.querySelector('.tabbar'));
  const tempi = [], t0 = performance.now(), nota = x => { tempi.push(((performance.now() - t0) / 1000).toFixed(2) + ' s  ' + x); };
  // che cosa manca, detto dal registro e non dedotto: CSP, errori, PDF, miniature, voce di Claude, tocchi
  const err = e => String(e?.name || '') + ' ' + String(e?.message || e).slice(0, 120);
  nota('schermo ' + innerWidth + '×' + innerHeight + ', archivio delle copie del browser: ' + (window.CacheStorage ? 'c’è' : 'manca') + ', Claude: ' + (window.__isola?.claude || '?'));
  addEventListener('securitypolicyviolation', e => nota('BLOCCATO dalla CSP: ' + e.violatedDirective + ' ' + e.blockedURI.slice(0, 80)));
  addEventListener('error', e => e.message && nota('errore: ' + e.message.slice(0, 120))); addEventListener('unhandledrejection', e => nota('errore: ' + err(e.reason)));
  const apriPdf = TestoPdf.apri; TestoPdf.apri = async (...a) => { nota('PDF: si apre'); try { const d = await apriPdf(...a); nota('PDF: aperto, ' + d.numPages + ' pagine'); return d; } catch (e) { nota('PDF: ERRORE ' + err(e)); throw e; } };
  document.addEventListener('click', e => { const b = e.target.closest?.('button'); if (b && !b.closest('.foglio-prova')) nota('tocco: ' + (b.getAttribute('aria-label') || b.textContent).trim().slice(0, 40)); }, true);
  let mini = '';
  new MutationObserver(() => { const f = [...document.querySelectorAll('.lz-fig')], x = f.length ? f.length + ' figure, ' + f.filter(e => e.querySelector('img')).length + ' con il disegno, ' + document.querySelectorAll('.lz-rim').length + ' nomi toccabili' : ''; if (x !== mini) { mini = x; nota('miniature: ' + (x || 'tolte')); } }).observe(document.body, { childList: true, subtree: true });
  async function voce() {
    await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); if (!claudeRuntime()) { nota('voce di Claude: Claude non c’è'); return false; }
    await VoceStudio.pronta; const t = await VoceStudio.claude(); nota('voce di Claude: ' + (t ? 'pronta' : 'NON disponibile (tts nullo)')); return !!t;
  }
  async function semina() {
    await caricaFontiStudio();
    const pdf = new Uint8Array(await (await fetch('prova-sinapsi.pdf')).arrayBuffer());
    await PdfCache.conserva('locale-' + L, pdf, 'v1'); await TestoPdf.inCache('bib:locale-' + L, 'eol', PAGINE_PROVA);
    await Stato.salva({ id: L, type: 'libro', updatedAt: 0, nome: 'Prova: la sinapsi', materia: 'Neuroscienze', fonte: 'auto', pdf: [{ nome: 'prova-sinapsi.pdf', id: 'locale-' + L, versione: 'v1', pagine: 4 }] });
    await Stato.salva({ id: 'lz-' + L, type: 'lezione', v: 1, updatedAt: 0, fileId: L, pagine: [1, 2, 3, 4], titolo: 'La sinapsi (prova)', materia: 'Neuroscienze', livello: 'media', schermate: SCH, pos: 0 });
    await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
  }
  // tempi: quando la figura si apre o rientra e quando ogni voce comincia e finisce. Restano sul dispositivo finché non li copia lui
  function misura() {
    if (typeof FiguraVoce === 'undefined' || FiguraVoce.misurata) return; FiguraVoce.misurata = true;
    new MutationObserver(l => l.forEach(m => { for (const n of m.addedNodes) if (n.classList?.contains('lz-apre')) nota('figura aperta: ' + n.querySelector('.lz-dida').textContent.slice(0, 11)); for (const n of m.removedNodes) if (n.classList?.contains('lz-apre')) nota('figura tolta'); })).observe(document.body, { childList: true, subtree: true });
    if ('speechSynthesis' in window) { const s = speechSynthesis, v = s.speak.bind(s); s.speak = u => { const x = u.text.slice(0, 24); u.addEventListener('start', () => nota('voce del dispositivo, comincia: ' + x)); u.addEventListener('end', () => nota('voce del dispositivo, finisce')); u.addEventListener('error', e => nota('voce del dispositivo, errore: ' + e.error)); v(u); }; }
  }
  const pag = h('div.foglio-prova', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Prova delle figure', style: { position: 'fixed', inset: '0', zIndex: 60, overflow: 'auto', background: 'var(--fondo, var(--sup))', color: 'var(--testo)', padding: '20px 16px 40px' } });
  const dice = h('p', { role: 'status', style: { margin: '0' } }, 'Voce di Claude: la cerco…');
  const corpo = h('div', { style: { maxWidth: '640px', margin: '0 auto', display: 'grid', gap: '14px' } }), elenco = h('pre', { style: { whiteSpace: 'pre-wrap', margin: '0', fontSize: '13px' } }), apri = h('button.btn', { type: 'button', disabled: true }, 'Preparo la lezione…');
  corpo.append(h('h1', { style: { fontSize: '24px', margin: '0' } }, 'Prova delle figure'),
    h('p', null, h('b', null, 'È una copia vuota dell’app: non vede e non tocca i tuoi dati.'), ' Dentro c’è solo una lezione di prova sulla sinapsi, con disegni fatti apposta.'),
    h('ol', { style: { display: 'grid', gap: '12px', paddingLeft: '22px', margin: '0' } }, ...[
      ['Tieni l’iPad in orizzontale, apri la lezione e tocca l’altoparlante (se compare «Accendi l’audio», tocca l’icona accanto)', 'Wind legge e la frase letta si evidenzia. Nessuna prima parola mangiata.'],
      ['Aspetta «La Figura 1.1»', 'La voce tace circa un secondo e la figura si allarga sotto la frase, che resta leggibile. Se la figura era già tutta sullo schermo si accende solo il bordo. Quando Wind smette di parlarne, rientra.'],
      ['Alla Figura 1.2, toccala mentre è aperta', 'Si apre grande, a tutto schermo. La voce continua. Chiudila: sei allo stesso punto.'],
      ['Alla Figura 1.3, trascina il dito sulla figura', 'La figura si toglie subito e la voce continua.'],
      ['Alla Figura 1.4, gira l’iPad', 'La figura si toglie, il testo prende la nuova larghezza e niente resta fuori posto.'],
    ].map(([fai, vedi]) => h('li', null, h('b', null, fai), h('br'), 'Che cosa succede: ' + vedi))),
    h('p', { style: { margin: '0' } }, 'Se un passo va diversamente, scrivi in chat il suo numero e cosa hai visto.'),
    dice, apri, h('details', null, h('summary', null, 'Tempi misurati'), h('p.tenue.piccolo', null, 'Restano su questo dispositivo. Servono a capire se la voce si taglia: copiali e incollali in chat.'), h('button.btn.neutro', { type: 'button', onclick: async e => { const b = e.currentTarget; try { await navigator.clipboard.writeText(elenco.textContent); b.textContent = 'Copiati'; } catch { getSelection().selectAllChildren(elenco); b.textContent = 'Selezionati: copiali a mano'; } } }, 'Copia'), elenco));
  pag.append(corpo); document.body.append(pag); const scrivi = () => { elenco.textContent = tempi.join('\n'); }; elenco.parentElement.addEventListener('toggle', scrivi);
  void voce().catch(e => { nota('voce di Claude: ERRORE ' + err(e)); }).then(si => { dice.textContent = si ? 'Voce di Claude: pronta.' : 'Voce di Claude non disponibile: legge la voce del dispositivo. La prova vale lo stesso.'; });
  try { await semina(); apri.disabled = false; apri.textContent = 'Apri la lezione'; } catch (e) { apri.textContent = 'La lezione non si prepara: ' + (e?.message || e); }
  apri.onclick = async () => { pag.style.display = 'none'; document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove());
    await caricaChunk('lezione-voce.js', () => typeof LezioneVoce !== 'undefined'); await caricaChunk('figura-voce.js', () => typeof FiguraVoce !== 'undefined').catch(() => undefined); misura();
    await Lezione.apri(L, [1, 2, 3, 4], { id: 'lz-' + L, inizio: true, alChiudi: () => { elenco.textContent = tempi.join('\n') || 'Ancora niente.'; pag.style.display = ''; } }); };
})();
