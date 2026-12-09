// 07-adattapiano.ts — 03/12: il piano intelligente si adatta (chunk piano-adatta.js, caricato al primo uso).
// 1) «⚙ Ore e livello»: ore al giorno, fasce, giorni, intensità e data si cambiano anche dopo la creazione.
// 2) Timer → piano: a fine sessione su una voce del piano i minuti reali (correggibili) danno il ritmo personale
//    e la parte non finita; «Ricalcola» ripianifica da oggi solo il lavoro che manca, con le durate al tuo ritmo.
// Tutto a 0 token: nessuna chiamata AI.

const AdattaPiano = (() => {
  const GIORNI = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'];
  type Fatti = Record<string, { data: string; quota: number }>;
  const voci = (p: PkPianoAI) => p.giorni.flatMap(g => g.voci.map(v => ({ v, g })));
  /** Minuti registrati dal timer per chiave di voce. */
  function minutiPerVoce(): Map<string, number> {
    const m = new Map<string, number>();
    for (const s of Stato.tutti<Sessione>('sessione')) if (!s.deleted && s.k) m.set(s.k, (m.get(s.k) || 0) + (+s.minuti || 0));
    return m;
  }
  const dataFatta = (k: string, d: string) => { const x = Studio.prog('step-' + k); return x && x.data || d; };

  /** Ritmo (minuti reali ÷ previsti sulle voci finite col timer, da 60 min misurati) e lavoro fatto per «uid~Ll» / «uid~Rn». */
  function stato(p: PkPianoAI, reali = minutiPerVoce()): { fatti: Fatti; ritmo: number; misurati: number } {
    let prev = 0, real = 0;
    const tutte = voci(p).filter(x => !x.v.speciale && x.v.uid && x.v.min);
    for (const { v } of tutte) {
      const r = reali.get(v.k) || 0;
      if (r && !v.isRipassoFSRS && Studio.stepFatto(v.k, p)) { prev += v.min!; real += r; }
    }
    const ritmo = prev >= 60 ? Math.round(Math.min(1.6, Math.max(0.6, real / prev)) * 100) / 100 : 1;
    const grup = new Map<string, { tot: number; fatto: number; data: string }>(), fatti: Fatti = {};
    for (const { v, g } of tutte) {
      const fatta = Studio.stepFatto(v.k, p);
      if (v.isRipassoFSRS) { const n = /~R(\d+)$/.exec(v.k); if (n && fatta) fatti[v.uid + '~R' + n[1]] = { data: dataFatta(v.k, g.data), quota: 1 }; continue; }
      const c = v.uid + '~L' + (v.livelloCognitivo || 1), x = grup.get(c) || { tot: 0, fatto: 0, data: '' };
      x.tot += v.min!;
      // parte finita = tutti i suoi minuti; parte iniziata = minuti reali al tuo ritmo, mai oltre il 90%
      x.fatto += fatta ? v.min! : Math.min(0.9 * v.min!, (reali.get(v.k) || 0) / ritmo);
      if (fatta) { const d = dataFatta(v.k, g.data); if (d > x.data) x.data = d; }
      grup.set(c, x);
    }
    grup.forEach((x, c) => { if (x.fatto > 0) fatti[c] = { data: x.data || ymd(new Date()), quota: Math.round(x.fatto / x.tot * 100) / 100 }; });
    return { fatti, ritmo, misurati: prev };
  }

  /** Ricalcola da oggi: solo il lavoro che manca, durate al ritmo misurato; le voci fatte (fino a oggi) restano dove sono.
   *  U-187 (08/12): `dl` = de-load appena attivato su `p` (attivaDeload). Si ripianifica dalla fine del de-load: i giorni del
   *  de-load restano interi (ripasso leggero, Wakeful Rest) e i loro ripassi contano come già messi, così non si raddoppiano.
   *  Prima attivaDeload incollava i capitoli 2 giorni dopo con il loro orario: giorni oltre le ore, sovrapposizioni, L1 dopo L3.
   *  Se dalla fine del de-load il piano non regge, il de-load non si applica (si dice perché); `vivo` false = annullato nel frattempo. */
  async function ricalcola(p: PkPianoAI, v0?: VincoliPianoAI, dl?: { vivo: () => boolean }): Promise<boolean> {
    await Studio.pronto();   // 09/12: come la creazione, a pacchetti del sito caricati (contano nei minuti già occupati)
    const oggiV = ymd(new Date()), dlo = dl && p.deload!, oggi = dlo ? dlo.fino : oggiV, s = stato(p), rev = (p.rev || 0) + 1, vb = v0 || p.vincoliAI;
    if (dlo) for (const { v, g } of voci(p)) if (v.isRipassoFSRS && g.data >= oggiV && g.data < oggi) s.fatti[v.uid + '~' + (/R\d+$/.exec(v.k) || [''])[0]] = { data: g.data, quota: 1 };
    // D19 (allineamento A): il ricalcolo usa il profilo di studio attuale, non quello salvato nel piano alla creazione
    const v = vb.livelloIntensita ? { ...vb, profiloBio: PianiAI.profiloSalvato() || vb.profiloBio, livelloIntensita: v0 ? vb.livelloIntensita : Pianificatore.livelloEffettivo(p, oggi) } : vb;
    const unita = (p.unita || []).map(u => ({ ...u, minutiBase: Math.round(u.minutiBase * s.ritmo) }));
    const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita, pid: p.id, titolo: p.titolo }), fatti: s.fatti, rev, ...(dlo ? { oggi, adesso: undefined } : {}) });
    if (dl && !dl.vivo()) return false;
    const gm = oggi.slice(8, 10) + '/' + oggi.slice(5, 7);
    if (!r.piano) { avviso((dlo ? '🛌 Servirebbe un de-load di 48 h, ma dal ' + gm + ' il piano non regge: niente de-load. ' : '⛔ Da oggi il piano è critico: ') + r.fatt.rimedi.map(x => x.testo).join(' · '), 12000, undefined, v0 ? undefined : [{ testo: '⚙ Ore e livello', fn: () => modifica(p) }]); return false; }   // allineamento U-186: i rimedi si applicano lì (dal foglio stesso no: resta aperto)
    const n = r.piano;
    n.unita = p.unita; n.rev = rev; n.vincoliAI = v === vb ? vb : { ...vb, profiloBio: v.profiloBio }; if (s.ritmo !== 1) n.ritmo = s.ritmo;
    if (p.deload && !v0) n.deload = p.deload;
    if (p.avvisiCopertura) n.avvisiCopertura = p.avvisiCopertura;
    if (p.programma) n.programma = p.programma;
    for (const g of p.giorni) {
      if (dlo && g.data >= oggiV && g.data < oggi) { n.giorni.push(g); continue; }   // U-187: i giorni del de-load restano interi
      if (g.data > oggiV) continue;
      const fatte = g.voci.filter(x => !x.speciale && Studio.stepFatto(x.k, p)); if (!fatte.length) continue;
      const d = n.giorni.find(x => x.data === g.data);
      if (d) d.voci = fatte.concat(d.voci.filter(x => !fatte.some(y => y.k === x.k))); else n.giorni.push({ data: g.data, voci: fatte });
    }
    n.giorni.sort((a, b) => a.data < b.data ? -1 : 1);
    n.giorniTeoria = n.giorni.length;
    PianiAI.salvaPiano(n);
    avviso(dlo ? '🛌 Circuit breaker: ' + dlo.motivo + '. Per 48 h livello ' + dlo.livelloRidotto + ': solo ripasso FSRS leggero + Wakeful Rest; il resto ripianificato dal ' + gm + '.' : '↻ Piano ricalcolato da oggi' + (s.ritmo !== 1 ? ' · ritmo ×' + s.ritmo + ' (' + s.misurati + ' min misurati)' : '') + ' (' + n.statoFattibilita + ', 0 token).', 7000);
    if (typeof disegna === 'function') disegna();
    return true;
  }

  /** Livello minimo che regge le ore chieste (mai sotto quello scelto). */
  function livelloPerOre(liv: number, ore: number): number {
    while (liv < 3 && ore > Pianificatore.configLivello(liv).oreRealiMax) liv++;
    return liv;
  }

  /** «⚙ Ore e livello» su un piano già creato. */
  function modifica(p: PkPianoAI): void {
    const v0 = p.vincoliAI, f0 = v0.finestreSettimanali[0] || { giornoSettimana: 1, oraInizio: '15:00', oraFine: '19:00' };
    const ore = h('input', { type: 'number', min: '0.5', max: '10', step: '0.5', value: String(v0.maxOreGiorno), inputMode: 'decimal', 'aria-label': 'Ore massime al giorno' }) as HTMLInputElement;
    const liv = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (fino a ' + c.oreRealiMax + ' h)'] as [string, string]), String(p.livelloIntensita || v0.livelloIntensita || 2));
    liv.setAttribute('aria-label', 'Intensità');
    const nota = h('div.tenue.piccolo');
    const allinea = () => { const l = livelloPerOre(+liv.value, parseFloat(ore.value) || 0); if (l !== +liv.value) { liv.value = String(l); nota.textContent = 'Per ' + ore.value + ' h al giorno serve il livello ' + l + '.'; } else nota.textContent = ''; };
    ore.oninput = allinea;
    liv.onchange = () => { const c = Pianificatore.configLivello(+liv.value).oreRealiMax; if ((parseFloat(ore.value) || 0) > c) ore.value = String(c); nota.textContent = ''; };
    const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => { const c = h('input', { type: 'checkbox', checked: v0.finestreSettimanali.some(f => f.giornoSettimana === g) }) as HTMLInputElement; (c as any)._g = g; return c; });
    const da = h('input', { type: 'time', value: f0.oraInizio, 'aria-label': 'Dalle' }) as HTMLInputElement, a = h('input', { type: 'time', value: f0.oraFine, 'aria-label': 'Alle' }) as HTMLInputElement;
    const data = h('input', { type: 'date', value: v0.dataTarget, min: ymd(new Date()), 'aria-label': 'Data obiettivo' }) as HTMLInputElement;
    const sera = PianiAI.sceltaSera(a, !!v0.limiteSera);   // U-186: stessa scelta della creazione
    let inCorso = false;
    const rigaProf = h('div.prof-riga'), prof = () => PianiAI.profiloSalvato() || v0.profiloBio;
    const disegnaProf = () => { svuota(rigaProf); rigaProf.append(h('span.prof-riga-testo', null, h('b', null, 'Profilo: '), Pianificatore.descriviProfilo(Pianificatore.normalizzaProfilo(prof()))),
      h('button.btn-testo', { type: 'button', onclick: () => void PianiAI.chiediProfilo().then(disegnaProf) }, 'Modifica')); };
    disegnaProf();
    const sh = foglio({ titolo: '⚙ Ore e livello', etichettaSalva: 'Ricalcola',
      corpo: h('div.modulo', null,
        h('div.gruppo', null, riga('Ore max/giorno', ore), riga('Intensità', liv), nota, rigaProf),
        h('div.gruppo', null, riga('Giorni', h('span', null, ...giorni.map(c => h('label', { style: { marginRight: '6px' } }, c, GIORNI[(c as any)._g])))), riga('Dalle', da), riga('Alle', a), sera.el, riga('Data obiettivo', data)),
        h('div.tenue.piccolo', null, 'Si ripianifica da oggi solo ciò che manca; le voci già fatte restano dove sono.')),
      salva: () => {
        if (inCorso) return false;
        const g = giorni.filter(c => c.checked); if (!g.length || !data.value) { avviso('Scegli almeno un giorno e la data.'); return false; }
        const oreN = Math.min(10, Math.max(0.5, parseFloat(ore.value) || v0.maxOreGiorno));
        const gr = Pianificatore.applicaGuardRailBiologici(livelloPerOre(+liv.value, oreN), prof()), cap = Pianificatore.configLivello(gr.livello).oreRealiMax;
        if (oreN > cap) avviso('🛡 Ore ridotte a ' + cap + ' h: tetto del livello ' + gr.livello + '. ' + gr.avvisi.join(' '), 8000);
        const v: VincoliPianoAI = { ...v0, maxOreGiorno: Math.min(oreN, cap), livelloIntensita: gr.livello, dataTarget: data.value,
          finestreSettimanali: g.map(c => ({ giornoSettimana: (c as any)._g, oraInizio: da.value || '15:00', oraFine: a.value || '19:00' })), limiteSera: sera.limite() };
        inCorso = true;
        void ricalcola(p, v).then(ok => { if (ok) sh.chiudi(); }).finally(() => { inCorso = false; });
        return false;
      } });
  }

  /** Fine del timer su una voce di un piano intelligente: minuti correggibili, finita o no, poi proposta di ricalcolo. */
  function dopoTimer(k: string, minuti: number): void {
    const p = Studio.pkPiani().find(x => PianiAI.eAI(x) && x.giorni.some(g => g.voci.some(v => v.k === k))) as PkPianoAI | undefined;
    const v = p && voci(p).map(x => x.v).find(x => x.k === k);
    if (!p || !v || v.speciale) return;
    const campo = h('input', { type: 'number', min: '1', max: '600', value: String(minuti), inputMode: 'numeric', 'aria-label': 'Minuti studiati' }) as HTMLInputElement;
    const chiudiCon = (finita: boolean) => {
      const m = Math.round(parseFloat(campo.value) || 0);
      const s = Stato.tutti<Sessione>('sessione').filter(x => !x.deleted && x.k === k).sort((x, y) => x.inizio < y.inizio ? 1 : -1)[0];
      if (s && m > 0 && m !== s.minuti) { s.minuti = m; Stato.salva(s); }
      if (finita) Studio.segnaStepAMano(k, p, true);
      sh.chiudi();
      const prima = p.ritmo || 1, st = stato(p), cambia = Math.abs(st.ritmo - prima) >= 0.1;
      if (!finita || cambia) void chiedi('Ripianificare le prossime sessioni?', [{ testo: '↻ Ricalcola', valore: 'si' }],
        (finita ? '' : 'Il resto di «' + v.t + '» passa alle prossime sessioni. ') + (cambia ? 'Il tuo ritmo è ×' + st.ritmo + ' rispetto alle stime: le prossime durate si adattano.' : ''))
        .then(r => { if (r === 'si') void ricalcola(p); });
      else if (typeof disegna === 'function') disegna();
    };
    const sh = foglio({ titolo: 'Fine sessione', corpo: h('div.modulo', null,
      h('p', null, v.t), h('div.tenue.piccolo', null, 'Previsti ' + v.min + ' min. Correggi i minuti se il timer non torna.'),
      riga('Minuti studiati', campo),
      h('div.bottoni', null,
        h('button.btn', { onclick: () => chiudiCon(true) }, '✓ Finita'),
        h('button.btn.neutro', { onclick: () => chiudiCon(false) }, 'Non ancora'))) });
  }

  /** Avvisi di copertura e programma d'esame del piano (spostati qui da PianiAI.bottoni). */
  const copertura = (p: PkPianoAI) => { void chiedi('Copertura del piano', [{ testo: 'Ho capito', valore: 'ok' }], (p.avvisiCopertura || []).join('\n')); };
  function programma(p: PkPianoAI): void {
    const g = p.programma; if (!g) return;
    void chiedi('Programma d’esame', [{ testo: 'Ho capito', valore: 'ok' }], 'In programma: ' + g.tenute.length + ' unità.'
      + (g.escluse.length ? '\nFuori programma (non pianificate): ' + g.escluse.join(' · ') : '')
      + (g.nonTrovati.length ? '\nArgomenti senza voce nell’indice (da studiare a parte): ' + g.nonTrovati.join(' · ') : ''));
  }

  /** B3 (dati da MappaPiano.letture, testo qui per il tetto di piano-mappa.js): «📖 Libro.pdf: indice a pag. 5–7 del PDF, scarto +12, 24 voci; il contenuto finisce a pag. 301 (Bibliografia)». */
  function descriviLetture(letture: ReturnType<typeof MappaPiano.letture>): string {
    const rng = (p: number[]) => p.length > 1 ? p[0] + '–' + p[p.length - 1] : String(p[0]);
    return letture.map(l => '📖 ' + l.nome + ': ' + (l.ocr ? '[OCR ita+eng] ' : '') + (l.esito === 'scansione' ? 'PDF senza testo (scansione' + (l.ocr ? ', nulla di leggibile con l’OCR' : ', OCR non riuscito: serve la connessione la prima volta') + '): incolla l’indice in «Avanzate» per dividerlo in capitoli'
      : l.esito === 'bib' ? 'indice della Biblioteca, ' + l.voci + ' argomenti' + (l.scarto != null ? ', pagine del PDF = pagine del libro ' + (l.scarto >= 0 ? '+' : '') + l.scarto : '')
      : l.esito === 'assente' ? 'indice non trovato, piano sull’intero file: incolla l’indice in «Avanzate» per dividerlo in capitoli'
      : 'indice ' + (l.esito === 'fine' ? 'in fondo, ' : '') + 'a pag. ' + rng(l.pagine!) + ' del PDF, ' + (l.scarto == null ? 'scarto non stimabile (pagine stampate)' : 'scarto ' + (l.scarto >= 0 ? '+' : '') + l.scarto)
        + ', ' + l.voci + ' voci' + (l.fine ? '; il contenuto finisce a pag. ' + l.fine + ' (' + (l.apparato === 'indice' ? 'poi l’indice' : l.apparato) + ')' : ''))).join(' · ');
  }
  /** Esito della creazione dal wizard (spostato da PianiAI.apri per il tetto di app.js). */
  function annuncia(r: Awaited<ReturnType<typeof Pianificatore.creaPiano>>): void {
    if (!r.piano) return;
    const pg = r.piano.programma;
    // B3: come è stato letto ogni PDF (pagine dell'indice, scarto, fine del contenuto, o perché non si è trovato)
    const lett = typeof MappaPiano !== 'undefined' ? descriviLetture(MappaPiano.letture()) : '';
    const testoProg = (pg ? ' · 📋 ' + (pg.applicato ? pg.escluse.length + ' unità fuori programma' : pg.motivo) : '') + (lett ? ' · ' + lett : '');
    avviso('🧠 Piano creato (' + r.piano.statoFattibilita + (r.piano.nota ? ' · ⚠ ' + r.piano.nota.slice(0, 200) : '') + ', fonte ' + (r.fonte === 'ai' ? 'AI · ' + r.chiamate + (r.chiamate > 1 ? ' chiamate' : ' chiamata') : 'indice locale · 0 token') + ')' + (r.segnali.attiva ? ' · +20% per le ipercorrezioni' : '') + (r.errore ? ' · AI non usata (' + IA.leggibile(r.errore) + '): piano dall\'indice locale' : '')
      + ' · L' + (r.piano.livelloIntensita || '?') + (r.piano.avvisiBio ? ' · 🛡 ' + r.piano.avvisiBio.join(' ') : '') + testoProg, lett ? 14000 : 9000);
  }

  async function elimina(p: PkPianoAI): Promise<void> {
    if (await chiedi('Eliminare «' + p.titolo + '»?', [{ testo: 'Elimina il piano', valore: 'si', pericolo: true }], 'Le schede fatte e i punteggi restano: sparisce solo questo piano intelligente.') === 'si') { Stato.elimina('pk-' + p.id); disegna(); }
  }

  return { stato, ricalcola, modifica, dopoTimer, livelloPerOre, copertura, programma, elimina, annuncia };
})();
