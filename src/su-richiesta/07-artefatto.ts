// 07-artefatto.ts — 14/12 fusione F1 (docs/scouting/2026-12-14-fusione-artefatti.md, A2): funzioni del visore di claude.ai.
// Chunk artefatto.js, caricato da 09-main.ts solo se IN_ARTEFATTO (build-artefatto.mjs): nella PWA non parte mai.

/** Capacità `downloads` del contratto degli artefatti: salva un file sul dispositivo passando dal visore. */
interface ScaricatoreClaude { save(o: { filename: string; data: Blob }): Promise<unknown> }

const Artefatto = (() => {
  let scaricatore: Promise<ScaricatoreClaude | null> | null = null;
  /** La capacità si chiede una volta sola; se il visore non risponde in 15 s si considera assente. */
  function prendiScaricatore(): Promise<ScaricatoreClaude | null> {
    const c = claudeRuntime();
    if (!c) return Promise.resolve(null);
    return scaricatore || (scaricatore = Promise.race([
      c.use('downloads').then(d => (d && typeof (d as ScaricatoreClaude).save === 'function' ? d as ScaricatoreClaude : null)),
      new Promise<null>(ok => setTimeout(() => ok(null), 15000)),
    ]).catch(() => null));
  }
  /** Un rifiuto dell'utente nella finestra del visore non è un errore da mostrare. */
  const rifiutato = (e: unknown): boolean => /declin|cancel|abort|denied/i.test(String((e as { code?: string; message?: string } | null)?.code
    || (e as { message?: string } | null)?.message || e));

  /** Tutti i download dell'app sono <a download href="blob:|data:"> + click(): nell'iframe dell'artefatto il browser li ignora,
   *  quindi il click di quei link passa dal visore. Gli altri link (e i download senza blob/data) restano come sono. */
  // I test Node caricano tutti i moduli di su-richiesta in una sandbox senza DOM: lì non si installa nulla.
  if (typeof HTMLAnchorElement === 'undefined') return { prendiScaricatore };
  const clickOriginale = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function (this: HTMLAnchorElement): void {
    const nome = this.getAttribute('download'), href = this.href || '';
    if (nome === null || !/^(blob|data):/.test(href) || !claudeRuntime()) { clickOriginale.call(this); return; }
    const dati = fetch(href).then(r => r.blob());
    void (async () => {
      const d = await prendiScaricatore();
      if (!d) { avviso('Qui non si possono scaricare file: apri l’app dal sito per salvarlo.', 6000); return; }
      await d.save({ filename: nome || 'file', data: await dati });
    })().catch(e => { if (!rifiutato(e)) avviso('Download non riuscito: ' + String((e as Error)?.message || e).slice(0, 120), 6000); });
  };

  return { prendiScaricatore };
})();
