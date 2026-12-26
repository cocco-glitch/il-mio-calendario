// Presentazione del risultato, nel chunk già caricato all'apertura del quiz.
function disegnaRisultatoQuiz(app: HTMLElement, prove: VoceQuiz[], esame: boolean, gen: boolean, nuoviNumeri: boolean, nascosti: number,
  fmt: (s: string | undefined) => string, esc: (s: string) => string, passi: (e: DomB['e']) => string, sessione: SessioneQuizRec) {
  const livelli = ['Sbarramento', 'Applicativo', 'Trabocchetto', 'Problema', 'Completamento'];
  const tot = prove.length, ok = prove.filter(x => x.ok).length, pct = Math.round(ok * 100 / tot);
  const liv = livelli.map(lv => {
    const gruppo = prove.filter(x => x.d.lv === lv);
    return [lv, gruppo.filter(x => x.ok).length, gruppo.length] as [string, number, number];
  }).filter(z => z[2]);
  let deb: [string, number, number] | null = null;
  for (const z of liv) { const err = z[2] - z[1]; if (err && (!deb || err / z[2] > (deb[2] - deb[1]) / deb[2])) deb = z; }
  const sb = prove.filter(x => !x.ok);
  let html = '<section class="qz-carta"><div class="qz-punti">' + ok + '<small> / ' + tot + '</small></div><div class="tenue">' + pct + '% di risposte corrette</div>'
    + '<div class="qz-livelli">' + liv.map(z => '<div class="qz-lvriga"><span>' + z[0] + '</span><span class="qz-barra"><span style="width:' + Math.round(z[1] * 100 / z[2]) + '%"></span></span><span>' + z[1] + '/' + z[2] + '</span></div>').join('') + '</div>'
    + (deb ? '<p><b>Punto debole:</b> ' + deb[0] + '</p>' : '<p><b>Nessun punto debole.</b></p>');
  const ill = prove.filter(x => x.caso === 'illusione_competenza'), fort = prove.filter(x => x.caso === 'lucky_guess').length;
  if (ill.length) html += '<div class="qz-neuro ko"><b>⚠️ Illusioni di competenza: ' + ill.length + '</b> — eri certo ma era sbagliato. Tornano già oggi in cima al ripasso.<ul>' + ill.map(x => '<li>' + fmt(testoPiano(x.d.q).slice(0, 140)) + '</li>').join('') + '</ul></div>';
  if (fort) html += '<p class="tenue piccolo">🍀 ' + fort + (fort === 1 ? ' risposta fortunata' : ' risposte fortunate') + ': da consolidare entro domani.</p>';
  if (sb.length) html += '<h3>Da rivedere (' + sb.length + ')</h3>' + sb.map(x => '<details class="qz-altre"><summary>' + (x.annullata ? 'Annullata · ' : '') + fmt(x.d.q) + '</summary>'
    + '<p><b>Risposta corretta:</b> ' + fmt(x.d.t === 'mcq' ? x.d.o![0] : x.d.show) + '</p>' + passi(x.d.e)
    + (x.d.r ? '<p class="tenue piccolo">Ripassa: ' + esc(x.d.r) + '</p>' : '') + '</details>').join('');
  html += '<div class="chips qz-export"><span class="tenue piccolo">Esporta:</span>'
    + '<button type="button" class="chip" data-exp="errori">Errori</button><button type="button" class="chip" data-exp="illusione">Illusioni</button>'
    + '<button type="button" class="chip" data-exp="bloom3">Bloom ≥ 3</button></div>';
  html += '<div class="qz-nav">' + (sb.length ? '<button type="button" class="btn" data-az="errori">Rifai solo gli errori</button>' : '') + '<button type="button" class="btn neutro" data-az="tutto">' + (nuoviNumeri ? '🎲 Numeri nuovi' : 'Rifai tutto') + '</button></div>'
    + (gen ? '' : '<div class="chips"><button type="button" class="chip" data-az="nuova">➕ Aggiungi una domanda</button>' + (nascosti ? '<button type="button" class="chip" data-az="ripristina">↩︎ Ripristina le domande nascoste (' + nascosti + ')</button>' : '') + '</div>') + '</section>';
  app.innerHTML = html;
  if (esame) {
    const argomenti = new Map<string, { giuste: number; errate: number; omesse: number }>();
    for (const x of prove) {
      const t = trovaScheda(x.d.sk), titolo = t ? Studio.etichetta(t.k) : ArchivioQuiz.quiz(x.d.sk)?.titolo || x.d.sk;
      const conta = argomenti.get(titolo) || { giuste: 0, errate: 0, omesse: 0 };
      if (x.picked === null) conta.omesse++;
      else if (x.ok) conta.giuste++;
      else conta.errate++;
      argomenti.set(titolo, conta);
    }
    const misto = sessione.info?.misto, penalita = misto?.penalita;
    const penalitaValida = penalita! > 0 && penalita! <= 1 ? penalita! : 0;
    const errate = sb.filter(x => x.picked !== null).length;
    const numero = new Intl.NumberFormat('it-IT', { maximumFractionDigits: 2 });
    const riepilogo = h('section.qz-esito-esame', { 'aria-label': 'Risultato per argomento' }, h('h3', null, 'Risultato per argomento'),
      h('p', { 'data-qz-punteggio-esame': '' }, 'Punteggio: ' + numero.format(ok - penalitaValida * errate) + ' di ' + tot
        + ' · +1 giusta · −' + numero.format(penalitaValida) + ' errata · 0 omessa'),
      h('ul', null, [...argomenti].map(([titolo, r]) => h('li', null, h('strong', null, titolo), ' · ' + r.giuste + ' giuste · ' + r.errate + ' errate · ' + r.omesse + ' omesse'))));
    app.querySelector('.qz-livelli')?.before(riepilogo);
    if (misto?.combinazione) {
      const opzioni = { ...misto, ...misto.combinazione, strumenti: sessione.strumenti };
      const ids = new Set(sessione.dati.domande.map(d => d.id));
      const nuova = h('button.btn.neutro', { type: 'button', onclick: () => {
        nuova.disabled = true;
        void ComponiQuiz.avvia(opzioni, ids).catch(e => { console.warn('Nuova combinazione', e); avviso('Impossibile preparare la nuova combinazione.'); })
          .finally(() => { nuova.disabled = false; });
      } }, 'Nuova combinazione') as HTMLButtonElement;
      app.querySelector('.qz-nav')?.appendChild(nuova);
    }
  }
  return { tot, ok, pct, liv, deb, sb };
}
