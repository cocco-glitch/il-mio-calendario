// Fase D1 (03/12/2026) — SOLO ANTEPRIMA, non entra in app.js.
// Ridispone il DOM reale del Quiz e di Oggi nella struttura bersaglio dell'audit §4,
// così le 3 direzioni (a.css, b.css, c.css) si confrontano sulla stessa disposizione.
// Uso (Playwright): page.evaluate(<questo file>, {dir:'a', fase:'domanda'|'risposta'|'menu'|'oggi'})
(({ dir, fase }) => {
  const R = document.documentElement;
  R.dataset.d1 = dir;
  for (const p of ['--accento', '--su-accento', '--accento-testo', '--bg', '--raggio']) R.style.removeProperty(p);
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

  if (fase === 'oggi') {
    const t = document.querySelector('.oggi-testa');
    if (t && !t.querySelector('.d1-serie')) {
      const r = el('div', 'd1-oggi-riga');
      const s = el('span', 'd1-serie'); s.append(el('span', 'd1-fiamma'), el('b', null, '6'), el('span', null, ' giorni di fila'));
      const g = el('span', 'd1-meta'); g.append(el('span', 'd1-meta-barra'), el('span', null, '2 di 3 sessioni'));
      r.append(s, g); t.after(r);
    }
    // l'azione primaria resta sola: «Altra durata» e «Preparazione» scendono a link secondari in una riga
    const ad = document.querySelector('.adesso');
    if (ad && !ad.querySelector('.d1-sec')) {
      const sec = el('div', 'd1-sec');
      ad.querySelectorAll(':scope .bottoni .btn-testo, :scope > .btn-testo').forEach(b => sec.append(b));
      ad.querySelector('.bottoni').after(sec);
    }
    document.querySelector('main')?.classList.add('d1-spazio-tabbar');
    return 'oggi ok';
  }

  const V = document.querySelector('.visore');
  if (!V) return 'niente visore';
  V.classList.add('d1-quiz');
  // ── Testata compatta: Chiudi · progresso · 1/12 · serie · Calcolo · Note · ⋯
  const testa = V.querySelector('.visore-testa');
  if (!testa.querySelector('.d1-prog')) {
    const chiudi = testa.querySelector('.btn-testo'); chiudi.textContent = ''; chiudi.setAttribute('aria-label', 'Chiudi il quiz'); chiudi.classList.add('d1-x');
    chiudi.append(el('span', 'd1-x-ico', '✕'));
    const prog = el('div', 'd1-prog'); const riemp = el('span', 'd1-prog-riemp'); prog.append(riemp);
    const n = el('span', 'd1-n', '1/12');
    const serie = el('span', 'd1-serie'); serie.append(el('span', 'd1-fiamma'), el('b', null, '6'));
    const fisse = [...testa.querySelectorAll('.qz-icona')];
    const altro = el('button', 'd1-altro'); altro.setAttribute('aria-label', 'Strumenti del quiz'); altro.append(el('span', null, '⋯'));
    const riga = el('div', 'd1-testa-riga'); riga.append(chiudi, prog, n, serie, ...fisse, altro);
    testa.prepend(riga);
    testa.querySelector('.visore-titolo')?.classList.add('d1-via');
    testa.querySelector('.visore-strumenti')?.classList.add('d1-via');
  }
  // l'app ridisegna gli strumenti dopo ogni risposta: Calcolo e Note tornano sempre accanto al «⋯»
  const rigaT = testa.querySelector('.d1-testa-riga'), alt = rigaT.querySelector('.d1-altro');
  rigaT.querySelectorAll('.qz-icona').forEach(e => { if (!e.isConnected || !rigaT.contains(e)) e.remove(); });
  const nuove = [...testa.querySelectorAll('.visore-strumenti .qz-icona')];
  if (nuove.length) { rigaT.querySelectorAll('.qz-icona').forEach(e => e.remove()); nuove.forEach(e => rigaT.insertBefore(e, alt)); }
  V.querySelectorAll('.qz-testa, .qz-metro, .qz-stat').forEach(e => e.classList.add('d1-via'));
  // ── Aiuti: Suggerimento e Spiegazione con etichetta; Modifica (strumento da autore) va nel ⋯
  const carta = V.querySelector('.qz-carta');
  const aiuti = carta.querySelector(':scope > .chips');
  if (aiuti && !aiuti.classList.contains('d1-aiuti')) {
    aiuti.classList.add('d1-aiuti');
    const b = [...aiuti.querySelectorAll('button')];
    b[2]?.classList.add('d1-via');
    const sug = b[0]?.lastChild; if (sug && sug.nodeType === 3) sug.textContent = sug.textContent.replace(/\s*\(\d+\)/, '');
  }
  // ── Certezza: una riga a 3 segmenti subito sopra le risposte
  const cert = carta.querySelector('.qz-cert');
  if (cert && !cert.classList.contains('d1-cert')) {
    cert.classList.add('d1-cert');
    cert.querySelector('span.tenue').textContent = 'Quanto sei sicuro?';
    [['1', 'Tiro'], ['2', 'Abbastanza'], ['3', 'Certo']].forEach(([k, t], i) => {
      const c = cert.querySelectorAll('.chips button')[i]; if (!c) return;
      c.textContent = ''; c.append(el('span', 'd1-k', k), el('span', null, t));
    });
    cert.querySelector('.chips').classList.add('d1-seg');
  }
  if (fase === 'domanda') cert?.querySelectorAll('.chips button')[2]?.classList.add('d1-scelto');

  if (fase === 'menu') {
    const m = el('div', 'd1-menu'); m.setAttribute('role', 'menu');
    const voci = [['Tempo', '0:42'], ['Domande', '2 da fare'], ['Segna la domanda', ''], ['Schermo pulito', ''], ['Lettura ad alta voce', ''],
      ['Rivedi i dubbi', '0'], ['Evidenzia', ''], ['Libro e pagina citata', ''], ['Modifica la domanda', ''], ['Segnala un problema', ''], ['Cambia modalità', '']];
    for (const [t, d] of voci) { const v = el('button', 'd1-voce'); v.append(el('span', null, t)); if (d) v.append(el('span', 'd1-voce-d', d)); m.append(v); }
    const f = el('div', 'd1-fumetto');
    f.append(el('b', null, 'Gli strumenti sono qui'), el('p', null, 'Tempo, lettura, evidenziatore e gli altri strumenti stanno in questo menu. Calcolatrice e note restano sempre in alto.'), el('button', 'd1-ok', 'Ho capito'));
    V.append(m, f);
  }

  if (fase === 'risposta') {
    // il verdetto della risposta resta nella carta; padronanza e «Avanti» salgono nella carta-ricompensa
    V.querySelectorAll('.qz-neuro, .qz-nav').forEach(e => e.classList.add('d1-via'));
    document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove());
    V.querySelector('.visore-corpo')?.scrollTo(0, 0); V.scrollTo?.(0, 0);
    const pr = V.querySelector('.d1-prog-riemp'); if (pr) pr.style.width = (100 / 12) + '%';
    if (!V.querySelector('.d1-premio')) {
      const p = el('div', 'd1-premio'); p.setAttribute('role', 'status');
      const sx = el('div', 'd1-premio-testo');
      sx.append(el('b', 'd1-premio-tit', 'Giusta!'), el('span', 'd1-premio-sotto', 'La ripassi tra 9 giorni invece di 3'));
      const badge = el('span', 'd1-premio-giorni'); badge.append(el('b', null, '+6'), el('span', null, 'giorni'));
      const riga = el('div', 'd1-premio-riga'); riga.append(sx, badge);
      const serie = el('div', 'd1-premio-serie'); serie.append(el('span', 'd1-fiamma'), el('span', null, 'Serie: 7 risposte giuste di fila'));
      const av = el('button', 'd1-avanti', 'Avanti');
      const annulla = el('button', 'd1-annulla', 'Annulla la risposta');
      p.append(riga, serie, av, annulla);
      V.append(p);
    }
  }
  return 'quiz ok ' + fase;
})
