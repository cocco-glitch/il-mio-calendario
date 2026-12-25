// =====================================================================
// 01-registro.ts — Accorgimento 6 (06/12): registro locale dei problemi tecnici. Nessuna telemetria: resta su questo dispositivo.
// Nasce dal registro del 04/12 (blocco su iPad, in 09-main.ts). Caricato dopo 01-json.ts (solo funzioni pure) e prima di tutto il resto: coglie gli errori dei moduli dopo.
// Due anelli in localStorage (funziona anche con IndexedDB rotto): «imc-errori» (100 voci, ripetizioni contate) e
// «imc-registro» (ultime 30 azioni: solo schermata ed elemento toccato, MAI testo dell'utente — decisione utente 1a).
// Redazione alla scrittura: chiavi AI, token, «?key=», email, stringhe lunghe tipo chiave. Scheda: docs/scouting/2026-12-06-registro-errori.md
// =====================================================================
interface VoceErrore { t: string; u: string; n: number; c: string; l: string; m: string; s: string; v: string; sch: string; }
const Registro = (() => {
  const KA = 'imc-registro', KE = 'imc-errori';
  const leggi = <T>(k: string): T[] => { try { const x = JSON.parse(localStorage[k] || '[]'); return Array.isArray(x) ? x : []; } catch (_) { return []; } };
  const metti = (k: string, x: unknown[]) => { try { localStorage[k] = JSON.stringify(x); } catch (_) { /* pieno */ } };
  const prova = (f: () => string) => { try { return f(); } catch (_) { return ''; } };   // VERSIONE/UI non ancora definite all'avvio
  /** Oscura ciò che non deve uscire dal dispositivo. */
  const oscura = (t: unknown) => String(t).replace(/, (?:\.\.\.)?".*(?= is not valid JSON)/g, ', [testo]').replace(
    /AIza[\w-]{8,}|\b(?:gsk|sk|xk|co|rq|ya29)[_.-][\w.-]{8,}|Bearer\s+[\w.~+/=-]+|([?&](?:key|token|access_token|api_key|auth|code)=)[^&\s"']+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[\w-]{32,}/gi,
    (_m, p: string | undefined) => (p || '') + '[oscurato]');
  const pila = (e: unknown) => String((e as Error | null)?.stack || '').split('\n')
    .map(r => (r.match(/([\w.-]+\.js)(?:\?[^:\s]*)?:(\d+):(\d+)/) || []).slice(1).join(':')).filter(Boolean).slice(0, 3).join(' ← ');
  const testoDi = (x: unknown): string => x instanceof Error || (x && typeof x === 'object' && 'message' in (x as object)) ? (x as Error).name + ': ' + (x as Error).message
    : typeof x === 'object' && x !== null ? '[dato]' : String(x);
  let dentro = false;
  /** Registra un problema (confine: avvio, vista, archivio, salvataggio, import, modulo, ai, sync, calendario, console, globale). */
  function errore(confine: string, x: unknown, livello: 'errore' | 'avviso' = 'errore', extra?: unknown[]): void {
    if (dentro) return; dentro = true;
    try {
      const m = oscura([x, ...(extra || [])].map(testoDi).join(' ')).slice(0, 240), ora = new Date().toISOString();
      const L = leggi<VoceErrore>(KE), uguale = L.find(v => v.c === confine && v.m === m);
      if (uguale) { uguale.n++; uguale.u = ora; L.splice(L.indexOf(uguale), 1); L.push(uguale); }
      else L.push({ t: ora, u: ora, n: 1, c: confine, l: livello, m, s: oscura(pila([x, ...(extra || [])].find(y => y instanceof Error) || x)),
        v: prova(() => VERSIONE), sch: prova(() => UI.scheda + (UI.scheda === 'altro' && UI.altroSez ? '/' + UI.altroSez : '')) });
      let R = L.slice(-100); while (R.length > 1 && JSON.stringify(R).length > 60000) R = R.slice(1);
      metti(KE, R);
    } catch (_) { /* il registro non deve mai rompere l'app */ } finally { dentro = false; }
  }
  /** Azione: solo ora, schermata, elemento (tag.classe) e fogli aperti. Mai il testo. */
  function azione(el: Element): void {
    const a = leggi<string>(KA), aperti = Array.from(document.querySelectorAll('.visore, .foglio-sfondo, dialog[open], .lungo-sfondo, .tendina-menu'), x => x.classList[0] || 'dialog');
    a.push(new Date().toTimeString().slice(0, 8) + ' ' + prova(() => UI.scheda) + ' ' + el.tagName.toLowerCase() + (el.classList[0] ? '.' + el.classList[0] : '') + (aperti.length ? ' [' + aperti.join(' ') + ']' : ''));
    metti(KA, a.slice(-30));
  }
  document.addEventListener('click', e => { const b = (e.target as Element).closest && (e.target as Element).closest('button, a, summary, label'); if (b) azione(b); }, true);
  addEventListener('error', e => { if (/already been declared|duplicate variable/.test(e.message) && Object.keys(scaduti).some(f => e.filename.includes(f))) return;   // N60: seconda copia dello stesso pezzo dopo «Riprova» (scaricaChunk)
    if (e.error || e.message) errore('globale', e.error || e.message, 'errore', e.filename ? [String(e.filename).replace(/^.*\//, '').replace(/\?.*$/, '') + ':' + e.lineno] : []); });
  addEventListener('unhandledrejection', e => { errore('globale', e.reason);
    if (e.reason?.modulo) avviso('Questa funzione non si è caricata. Controlla la connessione e tocca di nuovo.', 8000); });   // caricaChunk: `mancante`
  // 2a: console.error/warn entrano nel registro (100 punti in 44 file), con le ripetizioni contate
  for (const [k, l] of [['error', 'errore'], ['warn', 'avviso']] as const) {
    const orig = console[k].bind(console);
    console[k] = (...a: unknown[]) => { orig(...a); errore('console', a[0], l, a.slice(1)); };
  }
  const errori = () => leggi<VoceErrore>(KE), azioni = () => leggi<string>(KA);
  /** Testo esportabile (anche dalla schermata di avvio fallito, senza chunk). */
  function testo(extra = ''): string {
    const E = errori();
    return 'Il mio calendario · v' + prova(() => VERSIONE) + ' · ' + navigator.userAgent + '\nEsportato: ' + new Date().toISOString() + (extra ? '\n' + extra : '') +
      '\n\n== Problemi (' + E.length + ') ==\n' + (E.map(v => v.u.slice(0, 19).replace('T', ' ') + (v.n > 1 ? ' ×' + v.n + ' (dal ' + v.t.slice(0, 19).replace('T', ' ') + ')' : '') +
        ' [' + v.c + (v.l === 'avviso' ? '·avviso' : '') + '] ' + v.sch + ' v' + v.v + ' · ' + v.m + (v.s ? '\n    ' + v.s : '')).join('\n') || 'nessuno') +
      '\n\n== Ultime azioni (' + azioni().length + ') ==\n' + azioni().join('\n');
  }
  return { errore, errori, azioni, testo, oscura, svuota: () => { metti(KE, []); metti(KA, []); } };
})();
