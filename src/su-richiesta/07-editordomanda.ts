// 07-editordomanda.ts — editor di una domanda («Modifica», «Aggiungi una domanda», «Scrivila tu»). 24/12: fuori da app.js, al primo uso, con studio-verifica.js.
// Si apre sempre da Editor (07-quizapp.ts).
const EditorDomanda = (() => {
  const LIV = ['Sbarramento', 'Applicativo', 'Trabocchetto', 'Problema', 'Completamento'];
  const area = (v: string, righe = 2, ph = '') => h('textarea', { rows: righe, value: v, placeholder: ph }) as HTMLTextAreaElement;

  /** focus: lista dei concetti della scheda (banca). Blocco 7: con ≥ 2 concetti l'editor offre «Concetto», che prevale sull'assegnazione automatica. */
  function apri(d0: DomB | null, sk: string, fatto: (d: DomB | null) => void, inBozza = false, focus = ''): void {
    const nuova = !d0;
    const d: DomB = d0 ? JSON.parse(JSON.stringify(d0)) : { id: 'q-u-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), sk, t: 'mcq', lv: 'Applicativo', q: '', o: ['', '', '', '', ''], ew: ['', '', '', ''], e: '' };
    const recId = 'mq-' + d.id, r0 = Stato.prendi<ModQ>(recId);
    // riaperta dopo un conflitto: il confronto resta con la domanda di allora, non con questa, che ha già dentro ciò che è scritto qui
    const { campi0, base } = (d0 && BASE.get(d0) as unknown as { campi0?: string; base: Partial<DomB> }) || { campi0: JSON.stringify(r0?.campi), base: Banca.pulisci(d) };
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
      const base: ModQ = (d0 && Banca.modDi(d0)) || { id: recId, type: 'modq', updatedAt: 0, qid: d.id, sk };
      if (!base.originale && d0 && !d0.nuova) base.originale = Banca.pulisci(d0);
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
        let n = leggi(); if (!n) return false;
        if (inBozza) { fatto(n); return; }
        const r = Stato.prendi<ModQ>(recId), righe = (c: Partial<DomB>) => ({ ...c, e: [c.e || ''].flat().join('\n') }), unisci = (x: ReturnType<typeof righe>) => { const e = x.e.split('\n'); return { ...x, e: e.length > 1 ? e : e[0], id: d.id, sk: d.sk } as DomB; };
        const riapri = (n: DomB, b: object, no?: PropertyKey[], v?: Record<string, unknown>) => { const y = { ...n, mod: true, ...(d0?.nuova ? { nuova: true } : {}) }; BASE.set(y, b as Rec); ricontrolla(testoPiano(n.q).slice(0, 60), () => apri(y, sk, fatto, inBozza, focus), no, v); };
        if (rimetto) { riapri(unisci({ ...righe(Banca.pulisci(n)), ...rimetto }), { campi0, base }); return; }
        if (JSON.stringify(r?.campi) !== campi0) {   // 25/12: cambiata su un altro dispositivo mentre il foglio era aperto
          if (!r && r0?.nuova) return nonCe('domanda', true);
          const prima = r?.campi || r0?.originale || base, ora = righe(copiaDi(prima)), mio = righe(Banca.pulisci(n)), no = riportaCampi(righe(base), mio, ora); n = unisci(ora);
          if (no.length) { riapri(n, { campi0: JSON.stringify(r?.campi), base: prima }, no, scrittoQui(mio, no)); return; }
        }
        if (nuova || (d0 && d0.nuova)) salvaRec({ nuova: true, campi: Banca.pulisci(n), nascosta: false });
        else salvaRec({ campi: Banca.pulisci(n), nascosta: false });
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
  // ---------- «Era giusta» (07-quizapp.ts): la risposta si può ricordare? Mai se c'è un valore, se no un valore diverso sarebbe giusto per sempre ----------
  /** C'è un valore: una cifra ovunque (CO2, x², ½), un numero a parole in italiano o in inglese, anche ordinale o frazione, oppure un romano di I, V e X (XII). «un» e «una» sono articoli. */
  const UNITA_IT = 'un[oa]?|due|tre|quattro?|cinque?|sei|sette?|otto?|nove?', PAROLE = RegExp('^un[oa]$|(?<!\\p{L})(?!un[oa]?(?!\\p{L}))(?:(?:zero|dieci|(?:un|do|tre|quattor|quin|se)dici?|dici(?:as|an)?|(?:vent|(?:tr|quar|cinqu|sess|sett|ott|nov)ant|trent)[ia]?|cento?|mille?|mila|' + UNITA_IT + ')+(?:esim[oaie])?'
    + '|(?:prim|second|terz|quart|quint|sest|settim|ottav|non|decim|mezz|(?:tri|quadru|quintu|sestu|decu|centu)pl)[oaie]|metà'
    + '|doppi[oae]?|pai[oa]|(?:dozz|dec|quindic|vent|trent|quarant|cinquant)in[ae]|(?:mili(?:on|ard)|biliard|bilion)[ei]|(?:centina|miglia)i[oa]?|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?:-?fold)?|(?:(?:thir|four|fif|six|seven|eigh|nine)teen|twent|thirt|fort|fift|sixt|sevent|eight|ninet)(?:y|th|ieth)?'
    + '|(?:hundred|thousand|[mbtr]+illion|dozen)(?:s|ths?)?|first|third|(?:four|fif|six|seven|eigh|nin|ten|eleven|twelf)ths?|hal(?:f|ves)|quarters?|twice|double|(?:tri|quadru|quintu|sextu)ple|pairs?)(?!\\p{L})', 'iu');
  /** Potrebbe essere un romano, ma anche altro (vitamina C, cromosoma X, «vi»): vale come numero solo se ce n'è uno sia nella chiave sia nella risposta. «I ribosomi» e «i geni» sono articoli. */
  const FORSE = /(?<!\p{L})(?!I \p{Ll})[IVXLCDM]+(?![\p{L}'’])|(?<!\p{L})(?!i \p{L})[ivx]+(?![\p{L}'’])|^[ivxlcdm]+$/u;
  /** Due parole uguali a parte un prefisso di quantità, di verso o di contrario, italiano o inglese: bivalente e tetravalente, ipokaliemia e iperkaliemia, corpo e anticorpo. Nello stesso gruppo i prefissi che dicono la stessa cosa (biossido = diossido).
   *  Davanti a vocale il prefisso perde la sua (monossido, oliguria); la consonante che raddoppia vale una (sovrapproduzione). */
  const PREFISSI = ('mono uni|bi di|tri|tetra quadri|penta|esa hexa|epta hepta|octa otta|poli poly multi pluri|oligo|emi hemi semi|iper hyper|ipo hypo|intra intro endo|extra extro estro eso exo ecto|inter|pre ante antero|post postero retro|anti contro counter|pro|a an in il im ir un non|dis dys|ad af|ab ef e es ex|ana|cata|para|omo homo omeo homeo iso|etero hetero aniso|macro mega|micro|'
    + 'sopra sovra super supra|sotto sub infra|auto|allo xeno|eu|de').split('|').map(g => g.split(' '));
  const resto = (x: string) => x.replace(/[aeious]$/, '').replace(/^([^aeiou])\1/, '$1');
  const parti = (t: string) => (t.normalize('NFD').replace(/[\u0300-\u036f-]/g, '').toLowerCase().match(/\p{L}+/gu) || [])
    .map(w => [[-1, w] as [number, string], ...PREFISSI.flatMap((g, i) => g.flatMap(p => [p, ...p.length > 3 ? [p.replace(/[aeiou]$/, '(?=[aeiou])')] : []]).map(p => RegExp('^' + p).exec(w)?.[0]).filter(Boolean).map(p => [i, w.slice(p!.length)] as [number, string]))].map(([i, x]) => [i, resto(x)] as [number, string]).filter(x => x[1].length > 2)).filter(p => p.length);
  const soloPrefisso = (x: string, y: string) => { const b = parti(y); return parti(x).some(p => b.some(q => p[0][1] !== q[0][1] && !p.some(([i, r]) => q.some(([k, z]) => i > -1 && i === k && r === z)) && p.some(([i, r]) => q.some(([k, z]) => i !== k && r === z)))); };
  /** Parole di una serie chiusa (tempo, mesi, giorni, quantificatori), con i loro sinonimi IT ed EN: due diverse della stessa serie non si scambiano («decade» e «secolo», «both» e «neither»). */
  const SERIE = ['minut|or[ae](?!\\p{L}) hour|giorn[oi](?!\\p{L}) day|settiman week|mes[ei](?!\\p{L}) month|trimestr|semestr|ann[oi](?!\\p{L}) year|lustr|decad decenn|secol[oi](?!\\p{L}) centur|millenn',
    'gennaio january|febbraio february|marzo march|aprile april|maggio may|giugno june|luglio july|agosto august|settembre september|ottobre october|novembre november|dicembre december',
    'luned monday|marted tuesday|mercoled wednesday|gioved thursday|venerd friday|sabat[oi] saturday|domenic[ah] sunday', 'entramb ambedue both|nessun neither none(?!\\p{L})|tutt[oaie](?!\\p{L}) all(?!\\p{L}) every(?!\\p{L})|either']
    .map(s => s.split('|').map(g => RegExp('(?<!\\p{L})(?:' + g.replace(/ /g, '|') + ')\\p{L}{0,3}(?!\\p{L})', 'iu')));
  const altraSerie = (x: string, y: string) => SERIE.some(s => { const [a, b] = [x, y].map(t => s.map((g, i) => g.test(t) ? i : '').join('')); return !!a && !!b && a !== b; });
  /** «π» ovunque, «pi greco» da solo: un valore («e» contro «π» compreso). */
  const COSTANTE = /π|^\s*(?:pi|pi greco)\s*$/iu;
  const valore = (val: string, d: Pick<DomB, 'a'>): boolean => { const a = d.a || []; return [val, ...a].some(s => /\p{N}|(?<!\p{L})[IVX]{2,}(?!\p{L})/u.test(s) || PAROLE.test(s.normalize('NFC')) || /tré(?!\p{L})/iu.test(s) || COSTANTE.test(s)) || FORSE.test(val.trim()) && a.some(s => FORSE.test(s.trim())) || a.some(s => soloPrefisso(val, s) || altraSerie(val, s)); };
  return { apri, ripristina, valore };
})();
