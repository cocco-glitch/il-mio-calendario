// 07-ponte.ts — Ponte PWA ⇄ artefatto, parte 1 (15/12, docs/scouting/2026-12-15-ponte-pwa-artefatto.md): i dati della PWA arrivano
// nell'artefatto di Claude con gli stessi id. La PWA scrive in «Calendario personale/ponte» dati.p1.json … dati.pN.json, divisi in parti
// ≤ 9 MB con lo stesso divisore del testo dei libri (il connettore Drive di Claude scarica al massimo 10 MB per file e non riscrive),
// solo se i record sono cambiati e al massimo ogni 10 minuti. L'artefatto le legge all'apertura e con «Aggiorna dalla PWA» e le unisce
// con Stato.unisci: vince l'updatedAt più alto, quindi niente doppioni e le lapidi restano lapidi. Chunk fonti-drive.js (dopo FontiStudioDrive).
// Parte 3 (16/12, scelta a della scheda; prova 0a: create_file dall'artefatto riuscito il 15/12): il ritorno. L'artefatto scrive nella stessa
// cartella claude.<serie>.pN.json con i soli record cambiati in Claude (updatedAt dopo i dati della PWA letti e dopo l'ultimo invio); la PWA
// li unisce alla sync (stesso riepilogo a 4 numeri) e li sposta in «_cestino app» (mai eliminare). Prima parte scritta per ultima, come sopra.
const Ponte = (() => {
  const FORMATO = 'imc-ponte-1', OGNI = 6e5, KS = 'imc-ponte', KL = 'imc-ponte-letto';
  type Parte = { formato: string; schemaVersion: number; serie: string; salvatoIl: string; parte: number; parti: number; da: number; records: Rec[] };
  type File = { id: string; name: string; modifiedTime?: string; parents?: string[] };
  const nome = (i: number): string => 'dati.p' + (i + 1) + '.json';
  const delPonte = (f: File): boolean => /^dati\.p\d+\.json$/.test(f.name);
  const leggi = (k: string): Record<string, unknown> => { try { return JSON.parse(localStorage.getItem(k) || '{}') || {}; } catch (_) { return {}; } };
  const ricorda = (k: string, v: object): void => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) { /* memoria piena: si rifà al prossimo giro */ } };
  async function impronta(t: string): Promise<string> {
    const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t));
    return Array.from(new Uint8Array(d)).map(x => x.toString(16).padStart(2, '0')).join('');
  }

  // ---------- PWA: scrittura ----------
  let inCorso = false, timer = 0;
  /** I2: la riga «Dati per Claude aggiornati alle…» della scheda Google Drive, se è aperta (chunk drive-pwa.js). */
  const riga = (): void => { if (typeof DrivePwa !== 'undefined') DrivePwa.aggiornaRiga(); };
  /** Dopo ogni sync riuscita della PWA collegata (06-drive.ts). Scrive le parti se i record sono cambiati dall'ultima scrittura, al massimo
   *  ogni 10 minuti; se è presto, riprova da sola allo scadere (finché l'app resta aperta). Ritorna cosa ha fatto (per i test); un guasto
   *  di Drive non esce di qui («errore» e console): riprova alla prossima sync. `subito` (I1, «Sincronizza ora»): senza i 10 minuti. */
  async function forse(ora = Date.now(), subito = false): Promise<'spento' | 'attesa' | 'uguale' | 'scritto' | 'errore'> {
    if (IN_ARTEFATTO || !Drive.collegato) return 'spento';
    if (ora - giaC > 12e4 || subito) { giaC = ora; await daClaude().catch(e => console.warn('[Ponte] dati di Claude non letti', e)); }
    const s = leggi(KS), resto = subito ? 0 : (Number(s.t) || 0) + OGNI - ora;
    if (resto > 0 || inCorso) {
      if (!timer) timer = setTimeout(() => { timer = 0; void forse(); }, Math.max(resto, 6e4)) as unknown as number;
      return 'attesa';
    }
    inCorso = true;
    try {
      const records = Stato.esporta(), firma = await impronta(JSON.stringify(records));
      if (firma === s.firma) { ricorda(KS, { ...s, t: ora }); riga(); return 'uguale'; }
      const cart = await Drive.sottocartella('ponte'), esistenti: File[] = await Drive.elencaTutti(cart);
      const parti = FontiStudioDrive.dividi(records), serie = firma.slice(0, 12) + '-' + ora.toString(36), quando = new Date(ora).toISOString();
      // prima dalla seconda parte in poi, la prima per ultima: chi legge una prima parte nuova trova le altre già scritte
      for (const i of [...parti.keys()].slice(1).concat(0)) {
        const corpo: Parte = { formato: FORMATO, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci };
        const f = esistenti.find(x => x.name === nome(i));
        await Drive.carica(nome(i), cart, JSON.stringify(corpo), 'application/json', f && f.id);
      }
      // le parti in più di una scrittura precedente più grande restano (Drive: mai eliminare); chi legge si ferma a `parti`
      ricorda(KS, { t: ora, firma, parti: parti.length }); riga();
      return 'scritto';
    } catch (e) { console.warn('[Ponte] dati non scritti su Drive', e); return 'errore'; } finally { inCorso = false; }
  }

  // ---------- Artefatto: lettura ----------
  type Esito = { stato: 'assente' | 'uguale' | 'letto'; cambiati: number; totale: number; salvatoIl: string; conto?: ContoUnione };
  /** Le parti della stessa scrittura, controllate (formato, serie, numero, posizione); null se una parte è di un'altra scrittura. */
  async function parti(fs: File[], p1: File): Promise<{ records: Rec[]; prima: Parte } | null> {
    const prima = JSON.parse(await Drive.scaricaTesto(p1.id)) as Parte, records: Rec[] = [];
    if (prima.formato !== FORMATO || prima.parte !== 0 || !(prima.parti >= 1)) throw Error('Il file dei dati della PWA su Drive non è leggibile (formato diverso).');
    for (let i = 0; i < prima.parti; i++) {
      const f = i ? fs.find(x => x.name === nome(i)) : p1;
      if (!f) return null;
      const p = i ? JSON.parse(await Drive.scaricaTesto(f.id)) as Parte : prima;
      if (p.formato !== FORMATO || p.serie !== prima.serie || p.parte !== i || p.da !== records.length || !Array.isArray(p.records)) return null;
      records.push(...p.records);
    }
    return { records, prima };
  }
  /** Legge i dati scritti dalla PWA e li unisce. Senza `forza` non riscarica una prima parte già letta (stesso file, stessa versione). */
  async function aggiorna(forza = false): Promise<Esito> {
    for (let giro = 0; ; giro++) {
      const fs = (await Drive.cerca('dati.p') as File[]).filter(delPonte), p1 = fs.find(f => f.name === nome(0));   // più recenti prima
      if (!p1) return { stato: 'assente', cambiati: 0, totale: 0, salvatoIl: '' };
      const l = leggi(KL); cartella = p1.parents?.[0] || cartella;
      if (!forza && l.id === p1.id && l.m === p1.modifiedTime && versioni()) return { stato: 'uguale', cambiati: 0, totale: 0, salvatoIl: String(l.quando || '') };
      const x = await parti(fs, p1);
      if (!x) { if (giro < 1) continue; throw Error('La PWA sta aggiornando i dati su Drive: riprova tra un minuto.'); }
      const validi = x.records.filter(r => !!r && typeof r.id === 'string' && typeof r.type === 'string');
      await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined');   // I3: gli stessi 4 numeri di «Importa backup»
      const conto = Riepilogo.conta(validi), cambiati = Stato.unisci(validi);
      ricorda(KL, { id: p1.id, m: p1.modifiedTime, quando: x.prima.salvatoIl });
      vers = {}; for (const r of x.records) if (r && r.id) vers[r.id] = r.updatedAt || 0;
      ricorda(KV, vers);
      if (cambiati) Drive.programma();   // nell'artefatto: copia nella Nuvola di Claude
      return { stato: 'letto', cambiati, totale: x.records.length, salvatoIl: x.prima.salvatoIl, conto };
    }
  }
  // ---------- Parte 3: artefatto → PWA ----------
  const FC = 'imc-ponte-claude-1', KU = 'imc-ponte-uscito', DI_C = /^claude\.([\w-]+)\.p(\d+)\.json$/;
  const nomeC = (serie: string, i: number): string => 'claude.' + serie + '.p' + (i + 1) + '.json';
  // 17/12 (segnalazione dell'utente: piani e quiz fatti in Claude non arrivavano): prima valeva un solo istante, l'ultima scrittura della PWA
  // letta, e ciò che era nato in Claude PRIMA di una scrittura più nuova non partiva più. Ora la versione di ogni record nei dati della PWA.
  const KV = 'imc-ponte-versioni', KC = 'imc-ponte-claude-uniti';
  let vers: Record<string, number> | null = null, cartella = '', giaC = -1e9;
  const versioni = (): Record<string, number> | null => vers || (vers = Object.keys(leggi(KV)).length ? leggi(KV) as Record<string, number> : null);
  /** Artefatto: i record più nuovi della loro versione nei dati della PWA (o che la PWA non ha) e cambiati dopo l'ultimo invio riuscito, in
   *  parti ≤ 9 MB nella cartella del ponte (la stessa di dati.p1.json). Ritorna quanti record ha scritto; senza dati della PWA: errore detto. */
  async function versoPwa(ora = Date.now()): Promise<number> {
    const v = versioni() || {}, da = Number(leggi(KU).t) || 0, u = (r: Rec) => r.updatedAt || 0;
    const recs = Stato.esporta().filter(r => u(r) > da && u(r) <= ora && u(r) > (v[r.id] ?? -1));
    if (!recs.length) return 0;
    if (!cartella || !versioni()) throw Error('Nessun dato della PWA su Drive: apri l’app dal sito e collega Drive, poi riprova.');
    const parti = FontiStudioDrive.dividi(recs), serie = ora.toString(36) + '-' + Math.random().toString(36).slice(2, 6), quando = new Date(ora).toISOString();
    for (const i of [...parti.keys()].slice(1).concat(0)) {
      const corpo: Parte = { formato: FC, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci };
      await Artefatto.strumento('create_file', { title: nomeC(serie, i), parentId: cartella, textContent: JSON.stringify(corpo), contentMimeType: 'application/json', disableConversionToGoogleType: true });
    }
    ricorda(KU, { t: ora });
    return recs.length;
  }
  /** PWA: unisce le serie complete scritte da Claude, dalla più vecchia, e ne sposta i file in «_cestino app». Una serie a metà (Claude sta
   *  ancora scrivendo, o si è interrotto) resta dov'è. Ritorna i record cambiati. */
  async function daClaude(): Promise<number> {
    const cart = await Drive.sottocartella('ponte'), fs: File[] = (await Drive.elencaTutti(cart)).filter(f => DI_C.test(f.name)), serie = new Map<string, File[]>();
    for (const f of fs) { const k = DI_C.exec(f.name)![1]; serie.set(k, (serie.get(k) || []).concat(f)); }
    let n = 0; const uniti = (leggi(KC).s || []) as string[];
    for (const k of [...serie.keys()].sort()) {
      const gruppo = serie.get(k)!, p1 = gruppo.find(f => f.name === nomeC(k, 0));
      if (!p1 || uniti.includes(k)) continue;
      const prima = JSON.parse(await Drive.scaricaTesto(p1.id)) as Parte, recs: Rec[] = [];
      if (prima.formato !== FC || prima.serie !== k) continue;
      for (let i = 0; i < prima.parti; i++) {
        const f = gruppo.find(x => x.name === nomeC(k, i)), p = !f ? null : i ? JSON.parse(await Drive.scaricaTesto(f.id)) as Parte : prima;
        if (!p || p.serie !== k || p.parte !== i || p.da !== recs.length || !Array.isArray(p.records)) { recs.length = 0; break; }
        recs.push(...p.records);
      }
      if (!recs.length) continue;
      await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined');
      const v = recs.filter(r => !!r && typeof r.id === 'string' && typeof r.type === 'string'), c = Riepilogo.conta(v);
      n += Stato.unisci(v);
      if (c.nuovi + c.aggiornati + c.saltati) avviso('Da Claude' + data(prima.salvatoIl) + ': ' + Riepilogo.frase(c) + '.', 8000);   // anche i saltati: mai in silenzio
      uniti.push(k); ricorda(KC, { s: uniti.slice(-500) });
      // 17/12: la PWA (drive.file) non può spostare i file creati dal connettore di Claude: si prova, e se Drive rifiuta restano lì, già uniti
      const cestino = Drive.idCartella('_cestino app');
      for (const f of gruppo) await Drive.api('files/' + f.id, { method: 'PATCH', query: { addParents: cestino, removeParents: cart, fields: 'id' } }).catch(() => 0);
    }
    return n;
  }
  const data = (iso: string): string => { const d = new Date(iso); return isNaN(+d) ? '' : ' (salvati il ' + d.toLocaleString('it-IT', { day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' }) + ')'; };
  /** «Aggiorna dalla PWA» e apertura dell'artefatto: l'esito a parole; all'apertura solo se è arrivato qualcosa o se c'è un guasto vero. */
  async function daPwa(tocco: boolean): Promise<void> {
    try {
      const e = await aggiorna(tocco);
      if (e.stato === 'assente') { if (tocco) avviso('Nessun dato della PWA su Drive: apri l’app dal sito, collega Drive e aspetta la sincronizzazione.', 8000); return; }
      if (e.stato === 'uguale') { if (tocco) avviso('Già aggiornato con la PWA' + data(e.salvatoIl) + '.'); return; }
      if (tocco || e.cambiati) avviso('Dalla PWA' + data(e.salvatoIl) + ': ' + (e.conto ? Riepilogo.frase(e.conto) : e.cambiati + ' cambiati') + '.', 8000);
      verso(tocco);
    } catch (err) { if (tocco) avviso(String((err as Error)?.message || err).slice(0, 200), 8000); else console.warn('[Ponte] dati della PWA non letti', err); }
  }

  /** Artefatto: invio alla PWA dopo la lettura, poi ogni 10 minuti e quando la pagina va in secondo piano (solo se c'è qualcosa di nuovo). */
  let ogni = 0;
  function verso(tocco: boolean): void {
    void versoPwa().then(n => { if (tocco) avviso(n ? 'Mandati alla PWA ' + n + (n === 1 ? ' elemento cambiato' : ' elementi cambiati') + ' in Claude: li unisce alla prossima sincronizzazione.' : 'Niente di nuovo da mandare alla PWA.', 8000); },
      e => { if (tocco) avviso(String((e as Error)?.message || e).slice(0, 200), 8000); else console.warn('[Ponte] dati non mandati alla PWA', e); });
    if (!ogni) { ogni = setInterval(() => verso(false), OGNI) as unknown as number; addEventListener('visibilitychange', () => { if (document.hidden) verso(false); }); }
  }

  return { forse, aggiorna, daPwa, versoPwa, daClaude, nome, nomeC, FORMATO, FC, OGNI };
})();
