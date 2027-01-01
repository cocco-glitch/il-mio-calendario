// Pagina iniziale della prova, dati finti e tempi misurati. Caricato dopo l'app; PAGINE_PROVA lo scrive prepara.mjs.
(async () => {
  const L = 'prova-sinapsi', q = (d, g, s) => ({ q: d, giusta: g, spieg: s, opts: undefined });
  const dom = (d, g, altre, s, posto) => { const opts = [...altre]; opts.splice(posto, 0, g); return { ...q(d, g, s), opts }; };
  // N85 (31/12): poche frasi prima di ogni figura. Larga (1.5), alta e quadrata nello stesso paragrafo (1.7 e 1.8), una frase molto lunga (1.6)
  const SCH = [
    { concetto: 'La conduzione a salti', pagine: [5], testo: 'La guaina mielinica non copre l’assone per intero: fra un tratto e l’altro resta uno spazio scoperto, il nodo di Ranvier [p. 5].\n\nL’impulso si rigenera solo in quei punti, e così sembra saltare. La Figura 1.5 mostra il percorso da un nodo all’altro. Ogni freccia è un salto: sotto la guaina la corrente passa senza che la membrana si riaccenda. Per questo un assone con la mielina è più veloce di uno senza, a parità di spessore [p. 5].\n\nQuando la mielina si danneggia, il segnale rallenta o si ferma [p. 5].',
      domande: [dom('Dove si rigenera l’impulso in un assone con la mielina?', 'Nei nodi di Ranvier', ['Sotto la guaina', 'Nel nucleo', 'Nei dendriti'], 'Nei tratti scoperti fra una guaina e l’altra [p. 5].', 0)] },
    { concetto: 'Il riflesso', pagine: [7, 8], testo: 'Un riflesso è una risposta che non aspetta il cervello [p. 7].\n\nConviene seguire la strada dall’inizio alla fine. La Figura 1.7 la mostra dall’alto in basso, in cinque passaggi. Lo stimolo accende il recettore, il neurone sensitivo porta il segnale al midollo spinale, e da lì parte l’ordine per il muscolo [p. 7]. La Figura 1.8 dice invece quanto è forte la risposta. All’inizio cresce poco, poi in fretta, e alla fine si ferma a un massimo [p. 8].\n\nIl cervello viene avvisato dopo, quando il muscolo si è già mosso [p. 7].',
      domande: [dom('Da dove parte l’ordine per il muscolo in un riflesso?', 'Dal midollo spinale', ['Dal cervello', 'Dal recettore', 'Dalla pelle'], 'Il segnale arriva al midollo spinale e da lì parte la risposta [p. 7].', 2)] },
    { concetto: 'Fibre veloci e fibre lente', pagine: [6], testo: 'Le fibre di un nervo non sono tutte uguali [p. 6].\n\nLo spessore e la mielina cambiano la velocità. La Figura 1.6 mette a confronto tre fibre tagliate di traverso. A sinistra c’è la più spessa, con uno strato di mielina largo che riduce le perdite lungo la strada, al centro una fibra media, che porta il segnale un po’ più piano ma ancora in fretta, e a destra quella sottile e senza mielina, la più lenta di tutte, che porta una parte del dolore e del caldo e spiega perché, quando si urta un piede, si sente prima il colpo e solo dopo, a distanza di circa un secondo, un dolore sordo che dura a lungo [p. 6].\n\nLo stesso nervo, insomma, è un fascio di strade con velocità diverse [p. 6].',
      domande: [dom('Quale fibra è la più lenta?', 'Quella sottile senza mielina', ['Quella spessa', 'Quella media', 'Quella con più mielina'], 'Le fibre sottili e senza mielina sono le più lente [p. 6].', 1)] },
  ].map(s => ({ ...s, livello: 'media', altri: {}, domande: s.domande }));
  const fino = async f => { while (!f()) await new Promise(r => setTimeout(r, 100)); };
  await fino(() => typeof Stato !== 'undefined' && document.querySelector('.tabbar'));
  const tempi = [], t0 = performance.now(), nota = x => { tempi.push(((performance.now() - t0) / 1000).toFixed(2) + ' s  ' + x); };
  // che cosa manca, detto dal registro e non dedotto: CSP, errori, PDF, ritagli, voce di Claude, tocchi
  const err = e => String(e?.name || '') + ' ' + String(e?.message || e).slice(0, 120);
  nota('build ' + BUILD + ', schermo ' + innerWidth + '×' + innerHeight + ', archivio delle copie del browser: ' + (window.CacheStorage ? 'c’è' : 'manca') + ', Claude: ' + (window.__isola?.claude || '?'));
  addEventListener('securitypolicyviolation', e => nota('BLOCCATO dalla CSP: ' + e.violatedDirective + ' ' + e.blockedURI.slice(0, 80)));
  addEventListener('error', e => e.message && nota('errore: ' + e.message.slice(0, 120))); addEventListener('unhandledrejection', e => nota('errore: ' + err(e.reason)));
  const apriPdf = TestoPdf.apri; TestoPdf.apri = async (...a) => { nota('PDF: si apre'); try { const d = await apriPdf(...a); nota('PDF: aperto, ' + d.numPages + ' pagine'); return d; } catch (e) { nota('PDF: ERRORE ' + err(e)); throw e; } };
  document.addEventListener('click', e => { const b = e.target.closest?.('button'); if (b && !b.closest('.foglio-prova')) nota('tocco: ' + (b.getAttribute('aria-label') || b.textContent).trim().slice(0, 40)); }, true);
  let mini = '';
  new MutationObserver(() => { const f = [...document.querySelectorAll('.lz-testo .lz-rim')], x = f.length ? 'figure pronte, nomi toccabili: ' + f.map(e => e.textContent + (e.fig?.i ? '' : ' (senza disegno)')).join(', ') : ''; if (x !== mini) { mini = x; if (x) nota(x); } }).observe(document.body, { childList: true, subtree: true });
  async function voce() {
    await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); if (!claudeRuntime()) { nota('voce di Claude: Claude non c’è'); return false; }
    await VoceStudio.pronta; const t = await VoceStudio.claude(); nota('voce di Claude: ' + (t ? 'pronta' : 'NON disponibile (tts nullo)'));
    let riga = ''; t?.onLine?.(e => { const o = performance.now(); nota('voce di Claude, comincia ' + e.id + (window.__finita && riga ? ', silenzio di circa ' + Math.round(o - __finita) + ' ms' : '')); riga = e.id; }); t?.onPosition?.(() => { window.__finita = performance.now(); }); return !!t;
  }
  async function semina() {
    await caricaFontiStudio();
    const pdf = new Uint8Array(await (await fetch('prova-sinapsi.pdf')).arrayBuffer());
    await PdfCache.conserva('locale-' + L, pdf, 'v1'); await TestoPdf.inCache('bib:locale-' + L, 'eol', PAGINE_PROVA);
    await Stato.salva({ id: L, type: 'libro', updatedAt: 0, nome: 'Prova: i segnali nervosi', materia: 'Neuroscienze', fonte: 'auto', pdf: [{ nome: 'prova-sinapsi.pdf', id: 'locale-' + L, versione: 'v1', pagine: 8 }] });
    await Stato.salva({ id: 'lz-' + L, type: 'lezione', v: 1, updatedAt: 0, fileId: L, pagine: [1, 2, 3, 4, 5, 6, 7, 8], titolo: 'I segnali nervosi (prova)', materia: 'Neuroscienze', livello: 'media', schermate: SCH, pos: 0 });
    await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
  }
  // tempi: quando la figura si apre o rientra e quando ogni voce comincia e finisce. Restano sul dispositivo finché non li copia lui
  function misura() {
    if (typeof FiguraVoce === 'undefined' || FiguraVoce.misurata) return; FiguraVoce.misurata = true;
    new MutationObserver(l => l.forEach(m => { for (const n of m.addedNodes) if (n.isConnected && n.classList?.contains('lz-apre')) nota('figura aperta: ' + n.querySelector('.lz-dida').textContent.slice(0, 11)); for (const n of m.removedNodes) if (n.classList?.contains('lz-apre')) nota('figura tolta'); })).observe(document.body, { childList: true, subtree: true });
    // ogni apertura e ogni cambio di frase: quanto dopo l'ultima parola, quanto è grande la figura, quanto ci mette lo schermo
    const apre = FiguraVoce.apri, chiude = FiguraVoce.chiudi;
    // un tocco sul nome o fuori: la voce continua? Lo dice il registro, 2 secondi dopo
    const stato = x => { const s = window.speechSynthesis, legge = () => typeof LezioneVoce !== 'undefined' && LezioneVoce.parla; if (!legge()) return nota('figura ' + x + ', voce ferma'); const n = tempi.length;
      nota('figura ' + x + ' mentre la voce legge'); setTimeout(() => { const e = tempi.slice(n).filter(t => /errore|INTERRUZIONE|FINE FALSA/.test(t)).length; nota('2 s dopo: Wind legge ' + (legge() ? 'sì' : 'NO') + ', voce del dispositivo ' + (s?.speaking ? 'parla' : 'tace') + ', interruzioni o errori ' + e); }, 2000); };
    // quanto costa disegnare: tempo del codice, primo fotogramma dopo, e il buco più lungo fra due fotogrammi nei 700 ms seguenti (lì si vede se la sfocatura pesa)
    const disegno = async (che, t) => { const c = performance.now() - t; let u = performance.now(), primo = 0, buco = 0; do { await new Promise(requestAnimationFrame); const o = performance.now(); primo ||= o - t; buco = Math.max(buco, o - u); u = o; } while (u - t < 700); nota(che + ': codice ' + Math.round(c) + ' ms, a schermo dopo ' + Math.round(primo) + ' ms, fotogramma più lento ' + Math.round(buco) + ' ms'); };
    FiguraVoce.apri = (rim, frasi, calma, mia) => { const ultimo = () => [...document.querySelectorAll('.lz-apre')].at(-1), era = ultimo(), t = performance.now(), stessa = FiguraVoce.aperta === rim, dal = window.__finita ? ', ' + Math.round(t - __finita) + ' ms dopo l’ultima parola' : '';
      const si = apre(rim, frasi, calma, mia), el = ultimo(),   // l'altra può essere ancora lì, mentre rientra
        i = el?.querySelector('img'), sl = el?.querySelector('.lz-dice');
      if (stessa && el === era) { nota('frase nuova' + dal + (calma ? ' (nel silenzio)' : ' (la voce parla già)') + ': «' + frasi[0].toString().slice(0, 24) + '…»' + (sl?.matches('.scorre') ? ', scorre' : '')); void disegno('cambio frase', t); return si; }
      nota((mia ? 'apro col tocco ' : 'apro ') + rim.textContent + dal + (calma ? ' (nel silenzio)' : ' (la voce parla già)') + ' → ' + (el ? 'figura ' + i.clientWidth + '×' + i.clientHeight + ', frase in ' + sl.clientHeight + ' px' + (sl.matches('.scorre') ? ', scorre' : '') + ', sfocatura ' + (getComputedStyle(document.querySelector('.lz-velo')).webkitBackdropFilter || getComputedStyle(document.querySelector('.lz-velo')).backdropFilter || 'no') : document.querySelector('.lz-accesa') ? 'solo il nome acceso' : 'niente') + ', finestra ' + innerWidth + '×' + innerHeight);
      if (el) void disegno('apertura', t); if (mia) stato('aperta col tocco'); return si; };
    const via = FiguraVoce.via; FiguraVoce.via = () => { const a = !!FiguraVoce.aperta; via(); if (a) stato('chiusa col tocco'); };
    FiguraVoce.chiudi = calma => { if (document.querySelector('.lz-apre, .lz-accesa')) nota('la voce la toglie' + (calma ? ' (nel silenzio)' : '')); chiude(calma); };
    let fermo = 0; document.addEventListener('scroll', e => { const t = e.target, n = t.scrollTop ?? scrollY; clearTimeout(fermo); fermo = setTimeout(() => { nota('scorrimento di ' + (t.className || t.nodeName).toString().slice(0, 14) + ' fino a ' + Math.round(n)); }, 120); }, true);
    addEventListener('resize', () => nota('finestra ' + innerWidth + '×' + innerHeight)); let trascina = false; document.addEventListener('touchmove', () => { if (!trascina) nota('dito trascinato'); trascina = true; }, { passive: true, capture: true }); document.addEventListener('touchend', () => { trascina = false; }, true);
    if (CSS.highlights) { const H = CSS.highlights, metti = H.set.bind(H); let prima = '-'; H.set = (k, h) => { const t = [...h].map(r => r.toString()).join(''), segue = prima && t.startsWith(prima); prima = t.slice(0, 2); if (!segue && document.querySelector('.lz.ascolto')) nota('evidenzio: ' + (t ? '«' + t.slice(0, 20) + '…» ' + t.length + ' lettere' : 'VUOTO')); return metti(k, h); }; } else nota('questo browser non ha l’evidenziatore a parole');
    // ogni interruzione: quanto dopo comincia o finisce qualcosa, e che cosa segna lo schermo. Una fine subito dopo l'interruzione è quella della frase vecchia (07-voce.ts)
    if ('speechSynthesis' in window) { const s = speechSynthesis, v = s.speak.bind(s), via = s.cancel.bind(s); let t0 = 0; const dopo = () => { const ms = Math.round(performance.now() - t0), n = document.querySelector('.lz-voce-n')?.textContent; return (t0 && ms < 3000 ? ', ' + ms + ' ms dopo l’interruzione' : '') + (n ? ', schermo «' + n + '»' : ''); };
      s.cancel = () => { if (s.speaking) { t0 = performance.now(); nota('INTERRUZIONE' + dopo().replace(', 0 ms dopo l’interruzione', '')); } via(); };
      s.speak = u => { if (u.misura) return v(u); if (u.text === ' ') { nota('FINE FALSA: la frase si ridice' + dopo()); return v(u); } const x = u.text.slice(0, 24); u.addEventListener('start', () => nota('voce del dispositivo, comincia: ' + x + (window.__finita ? ', silenzio di ' + Math.round(performance.now() - __finita) + ' ms' : '') + dopo())); u.addEventListener('end', () => { window.__finita = performance.now(); nota('voce del dispositivo, finisce' + dopo()); }); u.addEventListener('error', e => nota('voce del dispositivo, errore: ' + e.error + dopo())); v(u); }; }
  }
  // quanto tarda, su questo dispositivo, la fine di una frase interrotta: se ne fa partire subito un'altra, che la riceve al posto suo. Senza la frase nuova WebKit la scarta e non si vede
  async function misuraVoce(b) {
    const s = window.speechSynthesis, pausa = ms => new Promise(r => setTimeout(r, ms)); if (!s) { nota('misura: questo browser non ha la voce'); return; }
    const voce = s.getVoices().find(x => /^it/i.test(x.lang)), dico = (t, su) => { const u = new SpeechSynthesisUtterance(t); u.lang = 'it-IT'; if (voce) u.voice = voce; for (const k of ['start', 'end', 'error']) u['on' + k] = e => su(k + (e?.error ? ' ' + e.error : '')); s.speak(u); };
    b.disabled = true;
    for (const [n, attesa] of [0, 0, 0, 250, 250, 250].entries()) {
      b.textContent = 'Misuro… ' + (n + 1) + ' di 6'; let t0 = 0; const ev = [], ms = () => Math.round(performance.now() - t0) + ' ms';
      const partita = new Promise(ok => dico('Questa frase serve solo a misurare la voce, e si ferma prima di arrivare in fondo.', k => { if (t0) ev.push('vecchia ' + k + ' ' + ms()); else if (k === 'start') ok(true); }));
      if (!await Promise.race([partita, pausa(3000)])) ev.push('la prima frase non ha mandato start'); await pausa(700);
      t0 = performance.now(); s.cancel(); if (attesa) await pausa(attesa); const da = ms(); dico('Seconda frase di misura, lunga quanto basta per durare qualche secondo senza finire subito.', k => ev.push('nuova ' + k + ' ' + ms()));
      await pausa(2300); nota('misura ' + (n + 1) + ', nuova frase detta dopo ' + da + ': ' + (ev.join(', ') || 'nessun evento') + ', parla: ' + (s.speaking ? 'sì' : 'no')); s.speak(Object.assign(new SpeechSynthesisUtterance(' '), { misura: true })); s.cancel(); await pausa(1200);   // dopo una fine falsa cancel() da solo non ferma la voce: serve una frase in coda
    }
    b.disabled = false; b.textContent = 'Voce misurata: ora copia i tempi'; scrivi(); elenco.parentElement.open = true;
  }
  let tra = 500;
  const pag = h('div.foglio-prova', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Prova delle figure', style: { position: 'fixed', inset: '0', zIndex: 60, overflow: 'auto', background: 'var(--fondo, var(--sup))', color: 'var(--testo)', padding: '20px 16px 40px' } });
  const dice = h('p', { role: 'status', style: { margin: '0' } }, 'Voce di Claude: la cerco…');
  const corpo = h('div', { style: { maxWidth: '640px', margin: '0 auto', display: 'grid', gap: '14px' } }), elenco = h('pre', { style: { whiteSpace: 'pre-wrap', margin: '0', fontSize: '13px' } }), apri = h('button.btn', { type: 'button', disabled: true }, 'Preparo la lezione…');
  corpo.append(h('h1', { style: { fontSize: '24px', margin: '0' } }, 'Prova delle figure'),
    h('p', null, h('b', null, 'È una copia vuota dell’app: non vede e non tocca i tuoi dati.'), ' Dentro c’è solo una lezione di prova sui segnali nervosi, con disegni fatti apposta.'),
    h('ol', { style: { display: 'grid', gap: '12px', paddingLeft: '22px', margin: '0' } }, ...[
      ['iPad in orizzontale: apri la lezione e tocca l’altoparlante', 'Alla «Figura 1.5» si apre la figura grande, con la lezione sfocata dietro e sotto la frase che senti. Guarda se la voce si ferma, salta o mangia una parola.'],
      ['Chiudi, scegli la pausa «più breve (0,3 s)» e riascolta', 'Dimmi quale delle due senti più naturale.'],
      ['Chiudi, apri «Tempi misurati» in fondo, tocca «Copia» e incolla in chat', 'Aggiungi se la voce si è fermata e quale pausa preferisci.'],
    ].map(([fai, vedi]) => h('li', null, h('b', null, fai), h('br'), vedi))),
    h('details', null, h('summary', null, 'Se vuoi provare altro'), h('ol', { style: { display: 'grid', gap: '12px', paddingLeft: '22px', margin: '12px 0 0' } }, ...[
      ['Con la figura aperta, tocca «Didascalia», poi «Pausa» e «Riprendi» nella barra di Wind', 'Al posto della frase compare la didascalia. La barra resta nitida e risponde.'],
      ['Tocca «Avanti»: Il riflesso', 'La Figura 1.7 è alta. Nello stesso paragrafo arriva la 1.8, quadrata: la prima si chiude e si apre l’altra, mai due insieme.'],
      ['Tocca «Avanti»: Fibre veloci e fibre lente', 'Dopo la prima frase ne arriva una molto lunga. Se non ci sta tutta sfuma in basso e si scorre col dito.'],
      ['Riaprila toccando il nome «Figura 1.6», poi tocca la figura', 'Si apre a tutto schermo e si ingrandisce con due dita. «Apri nel libro» è a sinistra, accanto a «p. 6».'],
      ['Gira l’iPad in verticale e ripeti il primo concetto', 'La figura prende tutta la larghezza.'],
    ].map(([fai, vedi]) => h('li', null, h('b', null, fai), h('br'), 'Che cosa succede: ' + vedi)))),
    h('p', { style: { margin: '0' } }, 'Se un passo va diversamente, scrivi in chat il suo numero e cosa hai visto.'),
    h('div', { role: 'radiogroup', 'aria-label': 'Pausa fra due frasi', style: { display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center' } }, h('b', null, 'Pausa fra due frasi:'), ...[500, 300].map(x => h('button.btn.neutro.pausa-prova', { type: 'button', role: 'radio', 'aria-checked': String(x === tra), onclick: e => { tra = x; nota('pausa scelta: ' + x + ' ms'); document.querySelectorAll('.pausa-prova').forEach(b => { b.setAttribute('aria-checked', String(b === e.currentTarget)); b.textContent = b.textContent.replace('✓ ', ''); }); e.currentTarget.prepend('✓ '); } }, (x === tra ? '✓ ' : '') + (x === 500 ? 'mezzo secondo' : 'più breve (0,3 s)')))),
    dice, apri, h('p', { style: { margin: '0' } }, 'Dopo la lezione, un’ultima cosa: tocca «Misura la voce» e aspetta 25 secondi. Sentirai frasi che si interrompono: è giusto così. Poi copia i tempi e incollali in chat.'), h('button.btn.neutro', { type: 'button', onclick: e => void misuraVoce(e.currentTarget) }, 'Misura la voce'), h('details', null, h('summary', null, 'Tempi misurati'), h('p.tenue.piccolo', null, 'Restano su questo dispositivo. Servono a capire se la voce si taglia: copiali e incollali in chat.'), h('button.btn.neutro', { type: 'button', onclick: async e => { const b = e.currentTarget; try { await navigator.clipboard.writeText(elenco.textContent); b.textContent = 'Copiati'; } catch { getSelection().selectAllChildren(elenco); b.textContent = 'Selezionati: copiali a mano'; } } }, 'Copia'), elenco));
  pag.append(corpo); document.body.append(pag); const scrivi = () => { elenco.textContent = tempi.join('\n'); }; elenco.parentElement.addEventListener('toggle', scrivi);
  void voce().catch(e => { nota('voce di Claude: ERRORE ' + err(e)); }).then(si => { dice.textContent = si ? 'Voce di Claude: pronta.' : 'Voce di Claude non disponibile: legge la voce del dispositivo. La prova vale lo stesso.'; });
  try { await semina(); apri.disabled = false; apri.textContent = 'Apri la lezione'; } catch (e) { apri.textContent = 'La lezione non si prepara: ' + (e?.message || e); }
  apri.onclick = async () => { pag.style.display = 'none'; document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove());
    await caricaChunk('lezione-voce.js', () => typeof LezioneVoce !== 'undefined'); await caricaChunk('figura-voce.js', () => typeof FiguraVoce !== 'undefined').catch(() => undefined); misura(); FiguraVoce.tra = tra; nota('lezione aperta con pausa di ' + tra + ' ms');
    await Lezione.apri(L, [1, 2, 3, 4, 5, 6, 7, 8], { id: 'lz-' + L, inizio: true, alChiudi: () => { elenco.textContent = tempi.join('\n') || 'Ancora niente.'; pag.style.display = ''; } }); };
})();
