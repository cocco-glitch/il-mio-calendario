// 07-doppioni.ts — C-3 (22/12/2026, caccia ai difetti): su Drive c'è UN dati.json, lo stesso per tutti i dispositivi: il più vecchio fuori dal cestino.
// Prima, se il file spariva o due dispositivi entravano insieme la prima volta, ognuno creava il suo e restavano separati per sempre, tutti
// «Sincronizzato». Chunk fonti-drive.js (già caricato dopo ogni sync per il ponte); lo chiama Drive.sincronizza alla prima sync di ogni apertura e
// quando il file non c'è più. Non elimina mai niente. Test: riparo_drive_doppi.py.
type FileDati = { id: string; mio: boolean };
const Doppioni = (() => {
  /** Le cartelle dell'app e i dati.json che contengono, dal più vecchio. */
  async function trova(): Promise<{ app: string[]; dati: string[] }> {
    const app = await Drive.omonimi(CARTELLA_APP, 'root', true), dati: string[] = [];
    for (const a of app) for (const d of await Drive.omonimi('dati', a, true)) dati.push(...await Drive.omonimi('dati.json', d));
    return { app, dati };
  }
  /** I record dei doppioni (`mio` = si può rinominare; il file finito nel cestino no) uniti ai dati di qui. Ritorna quanti file e quelli da rinominare. */
  async function unisci(l: FileDati[], email: string): Promise<{ n: number; dopo: [string, string][] }> {
    const dopo: [string, string][] = []; let n = 0;
    for (const f of l) {
      const m = f.mio && await Drive.firmaDati(f.id).catch(() => ''), j = await Drive.scaricaTesto(f.id).then(t => JSON.parse(t), () => null), r: Rec[] = Array.isArray(j) ? j : j?.records;
      if (!Array.isArray(r) || Number(j.schemaVersion) > SCHEMA_DATI) continue;
      Stato.unisci(r.filter(x => !(x as RecAcc).acc || (x as RecAcc).acc === email.toLowerCase()), 'unisci', true); n++; if (m) dopo.push([f.id, m]);
    }
    return { n, dopo };
  }
  /** A unione spedita: il file in più cambia nome. Se intanto è cambiato resta com'è e si riunisce alla prossima apertura. */
  async function rinomina(l: [string, string][]): Promise<void> {
    for (const [id, m] of l) if (await Drive.firmaDati(id).catch(() => '') === m)
      await Drive.api('files/' + id, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: 'dati-unito-' + ymd(new Date()) + '-' + hm(new Date()).replace(':', '') + '.json' }), query: { fields: 'id' } }).catch(e => console.warn('Drive: doppione non rinominato', e));
    avviso('Su Drive i dati erano in più file: li ho uniti in uno. Niente è stato eliminato.', 8000);
  }
  /** La copia del giorno su Drive (la chiama Drive.backupSeServe), se un altro dispositivo non l'ha già fatta. Restano le ultime 30: le più vecchie vanno in _cestino app, mai eliminate. */
  async function copiaDelGiorno(testo: string): Promise<void> {
    const nome = 'dati-' + ymd(new Date()) + '.json', dir = Drive.idCartella('backup');
    if (await Drive.trovaFile(nome, dir)) return;
    await Drive.carica(nome, dir, testo, 'application/json');
    const tutti = (await Drive.elenca(dir, " and name contains 'dati-'")).sort((a, b) => a.name < b.name ? 1 : -1);
    for (const f of tutti.slice(30)) await Drive.api('files/' + f.id, { method: 'PATCH', query: { addParents: Drive.idCartella('_cestino app'), removeParents: dir, fields: 'id' } });
  }
  return { trova, unisci, rinomina, copiaDelGiorno };
})();
