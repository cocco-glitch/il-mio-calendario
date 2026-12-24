// 07-editordomanda.ts — editor di una domanda («Modifica», «Aggiungi una domanda», «Scrivila tu»). 24/12: fuori da app.js, al primo uso, con studio-verifica.js.
// Si apre sempre da Editor (07-quizapp.ts).
const EditorDomanda = (() => {
  const LIV = ['Sbarramento', 'Applicativo', 'Trabocchetto', 'Problema', 'Completamento'];
  const area = (v: string, righe = 2, ph = '') => h('textarea', { rows: righe, value: v, placeholder: ph }) as HTMLTextAreaElement;
  const pulisci = (d: DomB): Partial<DomB> => { const c: any = { ...d }; delete c.id; delete c.sk; delete c.mod; delete c.nuova; return c; };

  /** focus: lista dei concetti della scheda (banca). Blocco 7: con ≥ 2 concetti l'editor offre «Concetto», che prevale sull'assegnazione automatica. */
  function apri(d0: DomB | null, sk: string, fatto: (d: DomB | null) => void, inBozza = false, focus = ''): void {
    const nuova = !d0;
    const d: DomB = d0 ? JSON.parse(JSON.stringify(d0)) : { id: 'q-u-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), sk, t: 'mcq', lv: 'Applicativo', q: '', o: ['', '', '', '', ''], ew: ['', '', '', ''], e: '' };
    const recId = 'mq-' + d.id, r0 = Stato.prendi<ModQ>(recId);
    const tipo = h('select', null, [['mcq', 'Risposta multipla'], ['fill', 'Completamento']].map(([v, n]) => h('option', { value: v, selected: d.t === v }, n))) as HTMLSelectElement;
    tipo.disabled = !nuova;
    const liv = h('select', null, LIV.map(l => h('option', { value: l, selected: d.lv === l }, l))) as HTMLSelectElement;
    const testo = area(d.q, 3, 'Testo della domanda (per il completamento usa …… dove va la risposta)');
    // U-075: tante caselle quante opzioni ha la domanda (4 nel Centro e nei quiz da Drive, 5 da Crea quiz); una domanda nuova parte da 5
    const nOpz = d.t === 'mcq' && Array.isArray(d.o) && d.o.length >= 2 && d.o.length <= 5 ? d.o.length : 5;
    const o = (d.o || []).concat(['', '', '', '', '']).slice(0, nOpz);
    const ew = (d.ew || []).concat(['', '', '', '']).slice(0, nOpz - 1);
    const opz = o.map((v, k) => h('input', { type: 'text', value: v, placeholder: k ? 'Distrattore ' + k : 'Risposta corretta' }) as HTMLInputElement);
    const perche = ew.map((v, k) => area(v, 2, 'Perché il distrattore ' + (k + 1) + ' è sbagliato'));
    const acc = h('input', { type: 'text', value: (d.a || []).join(' | '), placeholder: 'Risposte accettate, separate da |' }) as HTMLInputElement;
    const mostra = h('input', { type: 'text', value: d.show || '', placeholder: 'Risposta da mostrare' }) as HTMLInputElement;
    const ewFill = area(d.t === 'fill' ? (d.ew || [''])[0] : '', 2, 'Errore più probabile e perché');
    const passi = area((Array.isArray(d.e) ? d.e : [d.e]).join('\n'), 4, 'Correzione: un passaggio per riga (es. «Formula: …»)');
    const nota = h('div.tenue.piccolo');
    const blocco = h('div');
    // Blocco 7: correzione manuale del concetto (record 'modq' già sincronizzato; Concetti.assegna usa `concetto` per primo)
    const conc = h('select', { 'aria-label': 'Concetto della domanda' }, h('option', { value: '' }, 'Automatico (lo sceglie l\'app)')) as HTMLSelectElement;
    const gConc = h('div.gruppo', { hidden: true }, h('div.gruppo-titolo', null, 'Concetto'), conc, h('div.tenue.piccolo', null, 'Conta per la padronanza di questo concetto nei prossimi quiz.'));
    if (focus) caricaMotoreStudio().then(() => {
      const et = Concetti.etichette(focus); if (et.length < 2) return;
      const att = d.concetto && !et.some(e => Concetti.slug(e) === Concetti.slug(d.concetto!)) ? [d.concetto] : [];
      for (const e of att.concat(et)) conc.appendChild(h('option', { value: e, selected: !!d.concetto && Concetti.slug(e) === Concetti.slug(d.concetto) }, e));
      gConc.hidden = false;
    }, (e: Error) => console.warn('Editor: concetti non disponibili', e && e.message));
    const controlla = () => {
      if (tipo.value !== 'mcq') { nota.textContent = ''; return; }
      const doppie = Neuro.formaMultipla(opz.map(x => x.value).filter(v => v.trim())).errore === 'Due opzioni sono uguali.';
      nota.textContent = doppie ? '⚠️ Due opzioni sono uguali.' : Locale.correttaLunga(opz.map(x => x.value.trim())) === 2 ? '⚠️ La risposta corretta è molto più lunga dei distrattori: si riconosce a colpo d\'occhio.' : '';   // L4-a: la regola unica di Locale
    };
    opz.forEach(x => x.addEventListener('input', controlla));
    const disegnaTipo = () => {
      svuota(blocco);
      if (tipo.value === 'mcq') blocco.appendChild(h('div.gruppo', null, h('div.gruppo-titolo', null, 'Opzioni (la prima è la corretta)'),
        opz.map((x, k) => h(k ? 'div.ed-opz' : 'div.ed-opz.ed-giusta', null, x, k ? perche[k - 1] : null)), nota));
      else blocco.appendChild(h('div.gruppo', null, h('div.gruppo-titolo', null, 'Risposta'), acc, mostra, ewFill));
      controlla();
    };
    tipo.onchange = disegnaTipo; disegnaTipo();
    const leggi = (): DomB | null => {
      const n: DomB = { ...d, t: tipo.value as any, lv: liv.value, q: testo.value.trim() };
      if (!gConc.hidden) { if (conc.value) n.concetto = conc.value; else delete n.concetto; }
      const righe = passi.value.split('\n').map(x => x.trim()).filter(Boolean);
      n.e = righe.length > 1 ? righe : (righe[0] || '');
      if (!n.q) { avviso('Scrivi il testo della domanda.'); return null; }
      if (n.t === 'mcq') {
        n.o = opz.map(x => x.value.trim()); n.ew = perche.map(x => x.value.trim()); delete n.a; delete n.show;
        if (n.o.some(x => !x)) { avviso('Servono la risposta corretta e ' + (nOpz - 1) + ' distrattori.'); return null; }
        const forma = Neuro.formaMultipla(n.o); if (forma.errore) { avviso(forma.errore); return null; }   // U-075: lo stesso controllo dell'import
      } else {
        n.a = acc.value.split('|').map(x => x.trim()).filter(Boolean); n.show = mostra.value.trim() || n.a[0]; n.ew = ewFill.value.trim() ? [ewFill.value.trim()] : []; delete n.o;
        if (!n.a.length) { avviso('Scrivi almeno una risposta accettata.'); return null; }
        if (!/…|\.\.\.\./.test(n.q)) { avviso('Nel completamento metti …… dove va la risposta.'); return null; }
      }
      return n;
    };
    const salvaRec = (r: Partial<ModQ>) => {
      const base: ModQ = r0 && !r0.deleted ? r0 : { id: recId, type: 'modq', updatedAt: 0, qid: d.id, sk };
      if (!base.originale && d0 && !d0.nuova) base.originale = pulisci(d0);
      Stato.salva(Object.assign(base, r), true);
    };
    const f = foglio({
      titolo: nuova ? 'Nuova domanda' : 'Modifica domanda',
      corpo: h('div.modulo', null,
        h('div.gruppo', null, riga('Tipo', tipo), riga('Livello', liv)),
        h('div.gruppo', null, h('div.gruppo-titolo', null, 'Domanda'), testo),
        blocco,
        h('div.gruppo', null, h('div.gruppo-titolo', null, 'Correzione passo-passo'), passi),
        gConc,
        h('div.tenue.piccolo', null, 'Le modifiche si salvano con i tuoi dati su Drive; l\'originale resta e puoi ripristinarlo. Statistiche e spiegazioni AI della domanda restano collegate.'),
        nuova || inBozza ? null : h('div.bottoni', null,
          d0 && d0.mod && !d0.nuova ? h('button.btn.neutro', { onclick: () => { const orig = r0 && r0.originale; if (r0) Stato.elimina(recId); f.chiudi(); fatto({ ...(orig || {}), id: d.id, sk } as DomB); avviso('Ripristinato l\'originale.'); } }, '↩︎ Ripristina originale') : null,
          h('button.btn.pericolo', { onclick: async () => {
            const x = await chiedi('Nascondere questa domanda?', [{ testo: 'Nascondi', valore: 'si', pericolo: true }, { testo: 'Annulla', valore: 'no' }], 'Non comparirà più nel quiz. Puoi ripristinarla dalla schermata del risultato.');
            if (x !== 'si') return;
            salvaRec({ nascosta: true }); f.chiudi(); fatto(null); avviso('Domanda nascosta.');
          } }, d0 && d0.nuova ? 'Elimina domanda' : 'Nascondi domanda'))),
      etichettaSalva: 'Salva',
      salva: () => {
        const n = leggi(); if (!n) return false;
        if (inBozza) { fatto(n); return; }
        if (nuova || (d0 && d0.nuova)) salvaRec({ nuova: true, campi: pulisci(n), nascosta: false });
        else salvaRec({ campi: pulisci(n), nascosta: false });
        fatto({ ...n, mod: true, nuova: nuova || !!(d0 && d0.nuova) });
        avviso(nuova ? 'Domanda creata.' : 'Modifica salvata.');
      },
    });
  }
  /** Rende di nuovo visibili le domande nascoste di una scheda. */
  function ripristina(sk: string, fatto: () => void): void {
    for (const r of Banca.nascoste(sk)) { if (r.campi || r.nuova) Stato.salva(Object.assign(r, { nascosta: false }), true); else Stato.elimina(r.id); }
    fatto();
  }
  return { apri, ripristina };
})();
