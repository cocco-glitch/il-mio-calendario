// Copertina della prova: si vede mentre i dati finti si preparano. Caricata dopo l'app.
(async () => {
  while (!(typeof Stato !== 'undefined' && document.querySelector('.tabbar'))) await new Promise(r => setTimeout(r, 50));
  const apri = h('button.btn', { type: 'button', disabled: true }, 'Preparo i tre piani…'), altri = [['Comincia con oggi a metà', .5], ['Comincia con oggi finito', 1]].map(([t, n]) => h('button.btn.neutro', { type: 'button', disabled: true, onclick: () => via(n) }, t)), piena = h('button.btn.neutro', { type: 'button', disabled: true, onclick: async () => { piena.textContent = 'Preparo la giornata…'; try { await giornataPiena(); via(0); vai('studio'); } catch (e) { piena.textContent = 'La giornata non si prepara: ' + (e?.message || e); console.error(e); } } }, 'Comincia da Studio con 33 attività'), corpo = h('div', { style: { maxWidth: '560px', margin: '0 auto', display: 'grid', gap: '14px' } },
    h('h1', { style: { fontSize: '24px', margin: '0' } }, 'Prova del layout nuovo'),
    h('p', { style: { margin: '0' } }, h('b', null, 'È una copia dell’app con dati inventati: non vede e non tocca i tuoi.')),
    h('p', { style: { margin: '0' } }, 'Dentro ci sono tre piani: Biologia con quattro giorni saltati, Storia in pari, English fatto a metà.'),
    h('p', { style: { margin: '0' } }, 'Puoi toccare tutto. Ogni volta che riapri o ricarichi la pagina si riparte da capo: quello che hai segnato sparisce, ed è giusto così. Google Drive, AI e voce di Claude sono spenti.'),
    h('p', { style: { margin: '0' } }, 'Le impostazioni sono nell’ingranaggio in alto a destra. Lì, in fondo, «Layout» riporta a quello di prima, per confrontare. Per riaccendere il nuovo: Altro › Aspetto › Barra e vista iniziale.'), h('p', { style: { margin: '0' } }, h('b', null, 'Nuovo: tocca un argomento.'), ' Si apre la sua schermata, da L1 a L4. Con l’iPad in orizzontale sta accanto alla giornata; prova anche a girarlo e a toccare un’attività in fondo.'), piena, apri, ...altri);
  const pag = h('div.foglio-prova', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Prova del layout nuovo', style: { position: 'fixed', inset: '0', zIndex: 60, overflow: 'auto', background: 'var(--fondo, var(--sup))', color: 'var(--testo)', padding: '24px 16px 40px' } }, corpo); document.body.append(pag);
  try { await semina(); applicaTema(); vai('oggi'); for (const b of [piena, apri, ...altri]) b.disabled = false; apri.textContent = 'Comincia'; } catch (e) { apri.textContent = 'I dati non si preparano: ' + (e?.message || e); console.error(e); }
  apri.onclick = () => via(0);
  function via(quanto) { segnaOggi(quanto); vai('oggi'); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); pag.remove(); }
})();
