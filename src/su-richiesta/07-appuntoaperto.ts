// 07-appuntoaperto.ts — C-4 (22/12/2026, caccia ai difetti): l'appunto può cambiare su un altro dispositivo mentre qui è aperto. Prima l'editor
// riscriveva il testo intero della sua casella, vecchio, e ciò che era stato scritto altrove spariva ovunque. `base` = i campi com'erano all'ultimo
// scambio con Stato: ciò che qui non è cambiato si prende da lì; se lo stesso campo è cambiato di qua e di là resta questo e l'altra versione
// diventa un appunto a parte. Chunk appunti-pilota.js (app.js è pieno); lo usa apriAppunto (07-appunti.ts), che senza di lui tiene le due versioni.
// Test: riparo_appunto_aperto.py.
const AppuntoAperto = (() => {
  type Campi = { titolo: string; testo: string; riassunto: string; mano: string };
  type Foglio = { dati(): Mano };
  type Aperto = { ap: Appunto; era: Appunto; caselle: [HTMLInputElement, HTMLTextAreaElement, HTMLTextAreaElement]; pagina(): Foglio | null; apriPagina(): void; sospeso(): boolean; dopo(): void; zona: HTMLElement; segnale: AbortSignal };
  const firma = (m?: Mano) => manoVuota(m) ? '' : JSON.stringify(m, (k, v) => k === 's' && typeof v === 'string' && v.startsWith('data:') ? Allegati.rifDi(v) : v);
  const campi = (x: Appunto): Campi => ({ titolo: x.titolo, testo: x.testo, riassunto: x.riassunto || '', mano: firma(x.mano) });
  /** C4-2: dove va il cursore quando il testo cambia da `v` a `t`: resta tra le stesse lettere (inizio o fine in comune, se no le lettere vicine). */
  const segue = (v: string, t: string, i: number): number => {
    const n = Math.min(v.length, t.length); let a = 0, z = 0; while (a < n && v[a] === t[a]) a++; while (z < n - a && v[v.length - 1 - z] === t[t.length - 1 - z]) z++;
    if (i <= a) return i; if (i >= v.length - z) return i + t.length - v.length;
    for (const k of [80, 30, 12, 5]) { const s = Math.min(k, i), j = t.indexOf(v.slice(i - s, i + k)); if (j >= 0) return j + s; }
    return Math.min(i, t.length - z);
  };
  /** L'altra versione in un appunto a parte. C4-1: una copia si riscrive solo se la versione nuova la contiene tutta (l'altro dispositivo sta ancora
   *  scrivendo); se no una copia in più. */
  function aParte(x: Appunto): void {
    const l = campi(x), nome = 'ap-alt-' + Carte.hash(x.id + ymd(new Date()) + Privacy.idDispositivo()), copie = Stato.tutti<Appunto>('appunto').filter(c => c.id.startsWith(nome));
    const dentro = (c: Appunto) => x.testo.includes(c.testo.trim()) && (!c.riassunto || c.riassunto === x.riassunto) && (manoVuota(c.mano) || firma(c.mano) === l.mano);
    const id = copie.find(dentro)?.id || nome + (copie.length ? '-' + Carte.hash(l.testo + l.riassunto + l.mano) : '');
    void Stato.salva({ ...x, id, titolo: x.titolo + ' (altra versione, ' + dataBreve(new Date()) + ')', drive: undefined, fonte: undefined } as Appunto, true);
    avviso('Questo appunto è cambiato anche su un altro dispositivo. Qui resta il tuo; l’altra versione è negli Appunti: «' + x.titolo.slice(0, 40) + ' (altra versione…)».', 12000);
  }
  function segui(o: Aperto) {
    const { ap } = o, p0 = o.pagina(); let base = campi(o.era), vista = o.era.updatedAt, foglio = p0 ? base.mano : '', penna = 0;
    // C4-4: con la penna giù non si ricarica il foglio (il tratto in corso andrebbe perso); al più 15 s, se il «su» non arriva
    const giu = () => Date.now() - penna < 15e3;
    /** Porta in `ap` e nelle caselle ciò che è cambiato altrove. */
    function riprendi(): void {
      const x = Stato.prendi<Appunto>(ap.id); if (!x || x.updatedAt === vista) return;
      const l = campi(x), qui = campi(ap), sue: Partial<Appunto> = {}; let due = false;
      for (const k of ['titolo', 'testo', 'riassunto', 'mano'] as const) {
        const mio = qui[k] !== base[k] && l[k] !== qui[k];
        (sue as Rec)[k] = (mio ? ap : x)[k]; if (mio && l[k] !== base[k]) due = true;
      }
      if (due) aParte(x);
      const step = ap.sub !== x.sub && o.sospeso() ? { sub: ap.sub, micro: ap.micro, subMano: ap.subMano } : {}, ricarica = o.pagina() && sue.mano === x.mano && l.mano !== base.mano;
      Object.assign(ap, x, sue, step); vista = x.updatedAt; base = l; if (ricarica) o.apriPagina();
      o.caselle.forEach((c, k) => {
        const t = [ap.titolo, ap.testo, ap.riassunto || ''][k], v = c.value; if (v.trim() === t.trim()) return;
        const i = segue(v, t, c.selectionStart || 0), f = segue(v, t, c.selectionEnd || 0); c.value = t; if (document.activeElement === c) c.setSelectionRange(i, f);
      });
    }
    const arriva = () => { if (!o.sospeso() && !giu()) { riprendi(); o.dopo(); } };   // niente in sospeso qui: si vede subito ciò che arriva
    o.zona.addEventListener('pointerdown', () => { penna = Date.now(); }, true);
    for (const e of ['pointerup', 'pointercancel']) addEventListener(e, () => { if (penna) { penna = 0; setTimeout(arriva); } }, { capture: true, signal: o.segnale });
    o.segnale.addEventListener('abort', Stato.ascolta(arriva)); setTimeout(arriva);
    return {
      riprendi,
      /** Un tratto in corso e una versione arrivata: si salva a penna alzata. */
      aspetta: () => giu() && (Stato.prendi(ap.id)?.updatedAt ?? vista) !== vista,
      /** Il foglio disegnato qui è cambiato rispetto a quello caricato? */
      mano: (d: Mano) => firma(d) !== foglio,
      foglio: (d: Mano) => { foglio = firma(d); },
      salvato(d?: Mano) { base = campi(ap); vista = ap.updatedAt; if (d) foglio = firma(d); },
    };
  }
  return { segui };
})();
