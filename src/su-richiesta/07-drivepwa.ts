// 07-drivepwa.ts — 15/12 (allineamento del ponte, interventi I1–I2): corpo della scheda «Google Drive» della PWA collegata, uscito da
// 08-viste.ts per fare spazio in app.js (dentro Claude la scheda la disegna Artefatto.schedaDrive). Chunk drive-pwa.js, caricato
// all'apertura di Altro › I miei dati con Drive collegato. Testi, pulsanti e uscita sono quelli di prima; in più la riga del ponte.
const DrivePwa = (() => {
  /** I2: quando i dati sono andati a Claude (07-ponte.ts scrive «imc-ponte».t a ogni scrittura o controllo senza cambi). */
  function rigaPonte(): string {
    let t = 0, g = '', m = '';
    try { const s = JSON.parse(localStorage.getItem('imc-ponte') || '{}'); t = Number(s.t) || 0; m = String(s.m || ''); g = String(JSON.parse(localStorage.getItem('imc-ponte-cq') || '{}').m || ''); } catch (_) { /* illeggibile: come mai mandati */ }
    if (g) return 'Dati da Claude non uniti: ' + g.replace(/\.?$/, '.') + ' Riprovo alla prossima sincronizzazione; «Sincronizza ora» riprova subito.';   // 20/12 (ponte iii)
    if (m) return m;   // 21/12 (proposta 5): due dispositivi scrivono insieme
    if (!t) return 'Dati per Claude: partono con la prossima sincronizzazione.';
    const d = new Date(t), quando = ymd(d) === ymd(new Date()) ? 'alle ' + hm(d) : 'il ' + d.getDate() + '/' + (d.getMonth() + 1) + ' alle ' + hm(d);
    return 'Dati per Claude aggiornati ' + quando + '. Partono al massimo ogni 10 minuti; «Sincronizza ora» li manda subito.';
  }
  function scheda(box: HTMLElement): void {
    box.replaceChildren(
      h('div.tenue.piccolo', null, 'Account: ' + Drive.stato.email + '. Dati in "Calendario personale/dati", backup giornaliero in "backup" (ultimi 30). L\'app non elimina mai file: al massimo li sposta in "_cestino app".'),
      h('div.tenue.piccolo', { 'data-ponte': '' }, rigaPonte()),
      ...(Drive.lettura ? [] : [h('div.bottoni', null, h('button.btn.neutro', { onclick: () => void Drive.ampliaPermessi().then(s => { if (s) Drive.syncOra(); }) }, 'Concedi lettura di Drive'))]),   // 20/12 (ponte v-b)
      h('div.bottoni', null,
        h('button.btn', { onclick: () => Drive.syncOra() }, 'Sincronizza ora'),   // U-116: prima con lo stato diverso da «ok» (es. modifiche in attesa) apriva l'accesso a Google
        // U-168: un solo comando d'uscita (prima anche in «Dispositivi riconosciuti»)
        h('button.btn.neutro', { 'aria-label': 'Esci da questo dispositivo', onclick: () => chiedi('Uscire dall\'account su questo dispositivo?', [{ testo: 'Esci e cancella i dati da qui', valore: 'via', pericolo: true }, { testo: 'Esci soltanto', valore: 'esci' }], 'Prima l\'app invia a Drive le ultime modifiche; se non ci riesce, non cancella nulla.').then(s => { if (s) Privacy.esci(s === 'via'); }) }, 'Esci')),   // 🟡 1 del ponte: «Esci» sta sulla riga di «Sincronizza ora» a 360 px; il nome completo resta per i lettori di schermo
      Privacy.sezione());
  }
  /** Dopo una scrittura del ponte: la riga si aggiorna anche con la scheda già aperta. */
  function aggiornaRiga(): void { document.querySelectorAll('[data-ponte]').forEach(e => { e.textContent = rigaPonte(); }); }
  return { scheda, rigaPonte, aggiornaRiga };
})();

function selettoreFileDrive(opz: { mime?: string; multi?: boolean; titolo?: string } = {}): Promise<{ id: string; name: string; mimeType: string; url: string }[]> {
  return new Promise(ok => {
    const scelti = new Map<string, { id: string; name: string; mimeType: string; url: string }>();
    const lista = h('div.lista-file');
    const campo = h('input.rapido', { type: 'search', placeholder: 'Cerca per nome…', oninput: () => { clearTimeout(timer); timer = window.setTimeout(carica, 350); } }) as HTMLInputElement;
    let timer = 0, giro = 0, finito = false;
    const fine = (v: { id: string; name: string; mimeType: string; url: string }[]) => { if (finito) return; finito = true; ok(v); };
    async function carica(): Promise<void> {
      const mio = ++giro; svuota(lista); lista.appendChild(h('div.vuoto', null, 'Cerco…'));
      try {
        const f = await Drive.cerca(campo.value, opz.mime); if (mio !== giro) return;
        svuota(lista);
        if (!f.length) lista.appendChild(h('div.vuoto', null, 'Nessun file trovato.'));
        for (const x of f) {
          const v = { id: x.id, name: x.name, mimeType: x.mimeType, url: x.webViewLink || 'https://drive.google.com/file/d/' + x.id + '/view' };
          const el = h('button.voce-lista' + (scelti.has(x.id) ? '.scelto' : ''), { onclick: () => {
            if (!opz.multi) { fs.chiudi(); fine([v]); return; }
            if (scelti.has(x.id)) scelti.delete(x.id); else scelti.set(x.id, v);
            el.classList.toggle('scelto', scelti.has(x.id));
          } }, h('span.voce-corpo', null, h('span.voce-titolo', null, x.name), h('span.voce-sotto', null, fmt(new Date(x.modifiedTime), { day: 'numeric', month: 'short', year: 'numeric' }))));
          lista.appendChild(el);
        }
      } catch (e: any) { svuota(lista); lista.appendChild(h('div.vuoto', null, Drive.leggibile(e))); }
    }
    const fs = foglio({ titolo: opz.titolo || 'Scegli dal Drive', corpo: h('div.modulo', null, campo, lista),
      etichettaSalva: opz.multi ? 'Aggiungi' : undefined, senzaBozza: true,
      salva: opz.multi ? () => { fine(Array.from(scelti.values())); } : undefined });
    // chiusura con Annulla / tocco fuori: risolvo con vuoto
    const oss = new MutationObserver(() => { if (!document.body.contains(lista)) { oss.disconnect(); fine([]); } });
    oss.observe(document.body, { childList: true });
    carica(); setTimeout(() => campo.focus(), 50);
  });
}
