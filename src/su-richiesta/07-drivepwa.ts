// 07-drivepwa.ts — 15/12 (allineamento del ponte, interventi I1–I2): corpo della scheda «Google Drive» della PWA collegata, uscito da
// 08-viste.ts per fare spazio in app.js (dentro Claude la scheda la disegna Artefatto.schedaDrive). Chunk drive-pwa.js, caricato
// all'apertura di Altro › I miei dati con Drive collegato. Testi, pulsanti e uscita sono quelli di prima; in più la riga del ponte.
const DrivePwa = (() => {
  /** I2: la riga del ponte. Guasti prima (unione dei dati di Claude, due dispositivi), poi la riga unica dello scambio (07-scambio.ts). */
  function rigaPonte(): string {
    let g = '', m = '';
    try { m = String(JSON.parse(localStorage.getItem('imc-ponte') || '{}').m || ''); g = String(JSON.parse(localStorage.getItem('imc-ponte-cq') || '{}').m || ''); } catch (_) { /* illeggibile: come mai mandati */ }
    if (g) return 'Dati da Claude non uniti: ' + g.replace(/\.?$/, '.') + ' Riprovo alla prossima sincronizzazione; «Sincronizza ora» riprova subito.';   // 20/12 (ponte iii)
    if (m) return m;   // 21/12 (proposta 5): due dispositivi scrivono insieme
    return Scambio.riga();   // trasferimento sicuro (21/12): la stessa riga dell'artefatto, per ponte e file
  }
  function scheda(box: HTMLElement): void {
    const disp = h('div');   // «Dispositivi riconosciuti» (Altrui), appena arriva
    box.replaceChildren(
      h('div.tenue.piccolo', null, 'Account: ' + Drive.stato.email + '. Dati in "Calendario personale/dati", backup giornaliero in "backup" (ultimi 30). L\'app non elimina mai file: al massimo li sposta in "_cestino app".'),
      h('div.tenue.piccolo', { 'data-ponte': '' }, rigaPonte()),
      ...(Drive.lettura ? [] : [h('div.bottoni', null, h('button.btn.neutro', { onclick: () => void Drive.ampliaPermessi().then(s => { if (s) Drive.syncOra(); }) }, 'Concedi lettura di Drive'))]),   // 20/12 (ponte v-b)
      h('div.bottoni', null,
        h('button.btn', { onclick: () => Drive.syncOra() }, 'Sincronizza ora'),   // U-116: prima con lo stato diverso da «ok» (es. modifiche in attesa) apriva l'accesso a Google
        // U-168: un solo comando d'uscita (prima anche in «Dispositivi riconosciuti»)
        h('button.btn.neutro', { 'aria-label': 'Esci da questo dispositivo', onclick: () => chiedi('Uscire dall\'account su questo dispositivo?', [{ testo: 'Esci e cancella i dati da qui', valore: 'via', pericolo: true }, { testo: 'Esci soltanto', valore: 'esci' }], 'Prima l\'app invia a Drive le ultime modifiche; se non ci riesce, non cancella nulla.').then(s => { if (s) Privacy.esci(s === 'via'); }) }, 'Esci')),   // 🟡 1 del ponte: «Esci» sta sulla riga di «Sincronizza ora» a 360 px; il nome completo resta per i lettori di schermo
      disp);
    void Privacy.conAltrui().then(() => disp.replaceWith(Altrui.dispositivi()), () => undefined);
  }
  /** Dopo una scrittura del ponte: la riga si aggiorna anche con la scheda già aperta. */
  function aggiornaRiga(): void { document.querySelectorAll('[data-ponte]').forEach(e => { e.textContent = rigaPonte(); }); }
  return { scheda, rigaPonte, aggiornaRiga };
})();

/** Selettore dei file di Drive. 24/12 (N36, chiesto dall'utente: ~20 PDF di lezioni coi nomi strani, si trovavano solo cercando per nome): «Recenti» e «Cartelle»
 *  col percorso, «Seleziona tutti», caselle, data e grandezza. La scelta vive fuori dall'elenco: resta cambiando cartella, scheda, ricerca o dopo un errore.
 *  Con mime = cartella (mazzi, appunti) c'è solo l'elenco con la ricerca: lì le cartelle si scelgono, non si aprono. */
function selettoreFileDrive(opz: { mime?: string; multi?: boolean; titolo?: string } = {}): Promise<{ id: string; name: string; mimeType: string; url: string }[]> {
  type Voce = { id: string; name: string; mimeType: string; modifiedTime?: string; size?: string; webViewLink?: string; shortcutDetails?: { targetId: string; targetMimeType: string }; /** collegamento che non si può usare, e perché */ manca?: string };
  const CART = 'application/vnd.google-apps.folder', K = 'imc-drive-cartella', soloCart = opz.mime === CART;
  return new Promise(ok => {
    const scelti = new Map<string, Voce>(), righe = new Map<string, Voce>();
    let dove = [{ id: 'root', name: 'Il mio Drive' }], inCart = false, ricordo = true, scaduto = false, ascolto = false, seguito = '', giro = 0, timer = 0;
    try { const m = JSON.parse(localStorage.getItem(K)!); if (m.e === Drive.stato.email && m.p[0].id === 'root') dove = m.p; } catch (_) { /* mai aperta: si parte da Il mio Drive */ }
    const fine = (l: Voce[]) => ok(l.map(x => ({ id: x.id, name: x.name, mimeType: x.mimeType, url: x.webViewLink || 'https://drive.google.com/file/d/' + x.id + '/view' })));
    const testa = h('div.modulo'), lista = h('div.lista-file'), piede = h('button.btn', { type: 'button', onclick: () => { fine([...scelti.values()]); fs.chiudi(); } }) as HTMLButtonElement;
    const campo = h('input.rapido', { type: 'search', oninput: () => { if (inCart) return mostra(); clearTimeout(timer); timer = window.setTimeout(carica, 350); } }) as HTMLInputElement;
    const tutti = h('button.btn-testo', { type: 'button', style: { marginLeft: '-6px' }, onclick: () => { const l = visti(), via = l.every(x => scelti.has(x.id)); for (const x of l) if (via) scelti.delete(x.id); else scelti.set(x.id, x); mostra(); } });
    const cartella = (x: Voce) => x.mimeType === CART && !soloCart;
    const filtrate = () => [...righe.values()].filter(x => !inCart || norm(x.name).includes(norm(campo.value.trim())));
    const visti = () => filtrate().filter(x => !cartella(x) && !x.manca);
    function conta(): void {
      const n = scelti.size, l = visti(); piede.disabled = !n; piede.textContent = 'Aggiungi' + (n ? ' ' + (soloCart ? plurale(n, 'cartella', 'cartelle') : n + ' file') : '');
      tutti.hidden = !inCart || !opz.multi || !l.length; tutti.textContent = (l.every(x => scelti.has(x.id)) ? 'Togli' : 'Seleziona') + ' tutti (' + l.length + ')';
    }
    function apri(p: typeof dove): void { dove = p; ricordo = false; campo.value = ''; void carica(); }
    function riga(x: Voce): HTMLElement {
      const d = x.modifiedTime && fmt(new Date(x.modifiedTime), { day: 'numeric', month: 'short', year: 'numeric' }), mb = Number(x.size) / 1e6;
      const corpo = h('span.voce-corpo', null, h('span.voce-titolo', null, x.name), cartella(x) && !x.manca ? null : h('span.voce-sotto', null, x.manca || [d, mb ? Math.max(.1, mb).toLocaleString('it-IT', { maximumFractionDigits: 1 }) + ' MB' : ''].filter(Boolean).join(' · ')));
      if (x.manca) return h('div.voce-lista', null, corpo);
      if (cartella(x)) return h('button.voce-lista', { type: 'button', onclick: () => apri([...dove, { id: x.id, name: x.name }]) }, corpo, icona('dx', 18));
      if (!opz.multi) return h('button.voce-lista', { type: 'button', onclick: () => { fine([x]); fs.chiudi(); } }, corpo);
      return h('label.voce-lista', null, h('input', { type: 'checkbox', checked: scelti.has(x.id), onchange: (e: Event) => { if ((e.target as HTMLInputElement).checked) scelti.set(x.id, x); else scelti.delete(x.id); conta(); } }), corpo);
    }
    /** `nota` = attesa; `e` = errore, con «Riprova» (e «Accedi» se l'accesso è scaduto): le righe già arrivate e la scelta restano. */
    function mostra(nota = '', e?: unknown, altri = false): void {
      scaduto = false; const l = filtrate(), t = e ? Drive.leggibile(e) : nota || (l.length ? '' : 'Nessun file trovato.');
      campo.placeholder = inCart ? 'Cerca in questa cartella…' : 'Cerca per nome…';
      testa.replaceChildren(...(soloCart ? [] : [h('div.segmenti', { role: 'tablist', 'aria-label': 'Dove cercare' }, ['Recenti', 'Cartelle'].map((n, k) =>
        h('button' + (inCart === !!k ? '.attivo' : ''), { type: 'button', role: 'tab', 'aria-selected': String(inCart === !!k), onclick: () => { inCart = !!k; campo.value = ''; void carica(); } }, n)))]),
        ...(inCart ? [h('nav.bc-perc', { 'aria-label': 'Percorso' }, dove.flatMap((p, k) => [k ? icona('dx', 14) : null, k < dove.length - 1 ? h('button.btn-testo', { type: 'button', onclick: () => apri(dove.slice(0, k + 1)) }, p.name) : h('b', { style: { padding: '0 8px' } }, p.name)]))] : []));
      lista.replaceChildren(...l.map(riga), ...(t ? [h('div.vuoto', { role: 'status' }, t)] : []),
        ...(e ? [h('div.bottoni', { style: { marginBottom: '14px' } }, /^Accedi/.test(t) ? h('button.btn', { type: 'button', onclick: rientra }, 'Accedi') : null, h('button.btn.neutro', { type: 'button', onclick: () => void carica(altri) }, 'Riprova'))]
          : seguito && !nota ? [h('button.btn-testo', { type: 'button', onclick: () => void carica(true) }, 'Mostra altri')] : []));
      conta();
    }
    /** dopo l'accesso l'elenco riparte da solo, con la scelta di prima */
    function rientra(): void {
      scaduto = true; if (!ascolto) { ascolto = true; Drive.ascolta(() => { if (scaduto && Drive.pronto) void carica(!!righe.size); }); }
      Drive.login();
    }
    async function carica(altri = false): Promise<void> {
      const mio = ++giro; let t = altri ? seguito : ''; if (!altri) { righe.clear(); seguito = ''; } mostra('Cerco…');
      const q = 'trashed = false' + (inCart ? " and '" + dove[dove.length - 1].id + "' in parents" : ' and mimeType ' + (opz.mime ? "= '" + opz.mime : "!= '" + CART) + "'" + (campo.value.trim() ? " and name contains '" + campo.value.trim().replace(/\\/g, '').replace(/'/g, "\\'") + "'" : ''));
      try {
        do {
          const r = await Drive.api('files', { query: { q, fields: 'nextPageToken,files(id,name,mimeType,size,modifiedTime,webViewLink,shortcutDetails)', pageSize: inCart ? '1000' : '40', ...(inCart ? {} : { orderBy: 'modifiedTime desc' }), ...(t ? { pageToken: t } : {}) } });
          // un collegamento vale il file (o la cartella) a cui porta, se c'è ancora
          const l = await Promise.all(((r.files || []) as Voce[]).map(async (f): Promise<Voce> => {
            const s = f.shortcutDetails; if (!s) return /\.shortcut$/.test(f.mimeType) ? { ...f, mimeType: opz.mime || f.mimeType, manca: 'Collegamento: scegli il file dalla sua cartella.' } : f;
            const o = await Drive.api('files/' + s.targetId, { query: { fields: 'size,trashed' } }).catch(e => ({ trashed: /^Drive 404/.test(String(e?.message)) }));
            return { id: s.targetId, name: f.name, mimeType: s.targetMimeType, modifiedTime: f.modifiedTime, size: o.size, manca: o.trashed && 'L’originale non c’è più, o non hai il permesso.' };
          }));
          if (mio !== giro) return;
          for (const x of l) {
            if (!opz.mime || x.mimeType === opz.mime || inCart && x.mimeType === CART) righe.set(x.id, x);
          }
          t = r.nextPageToken || '';
        } while (t && inCart);   // una cartella si legge tutta: «Seleziona tutti» non ne lascia fuori
        seguito = t;
        if (inCart) {
          const l = [...righe].sort(([, a], [, b]) => +cartella(b) - +cartella(a) || a.name.localeCompare(b.name, 'it', { numeric: true })); righe.clear(); l.forEach(([k, x]) => righe.set(k, x));
          try { localStorage.setItem(K, JSON.stringify({ e: Drive.stato.email, p: dove })); } catch (_) { /* memoria piena: la prossima volta si parte da Il mio Drive */ }
        }
        mostra();
      } catch (e) {
        if (mio !== giro) return;
        if (inCart) { righe.clear(); if (ricordo && dove[1] && /^Drive 404/.test(String((e as Error)?.message))) return apri(dove.slice(0, 1)); }   // la cartella ricordata non c'è più
        mostra('', e, altri);
      }
    }
    const fs = foglio({ titolo: opz.titolo || 'Scegli dal Drive', corpo: h('div.modulo', null, testa, campo, h('div', null, tutti, lista)), senzaBozza: true, allaChiusura: () => { giro++; scaduto = false; clearTimeout(timer); fine([]); } });
    if (opz.multi) lista.closest('.foglio')!.append(h('div.foglio-piede', null, piede));
    void carica(); setTimeout(() => campo.focus(), 50);
  });
}
