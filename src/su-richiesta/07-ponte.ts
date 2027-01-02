// 07-ponte.ts — Ponte PWA ⇄ artefatto, parte 1 (15/12, docs/scouting/2026-12-15-ponte-pwa-artefatto.md): i dati della PWA arrivano
// nell'artefatto di Claude con gli stessi id. La PWA scrive in «Calendario personale/ponte» dati.p1.json … dati.pN.json, divisi in parti
// ≤ 9 MB con lo stesso divisore del testo dei libri (il connettore Drive di Claude scarica al massimo 10 MB per file e non riscrive),
// solo se i record sono cambiati e al massimo ogni 10 minuti. L'artefatto le legge all'apertura e con «Aggiorna dalla PWA» e le unisce
// con Stato.unisci: vince l'updatedAt più alto, quindi niente doppioni e le lapidi restano lapidi. Chunk fonti-drive.js (dopo FontiStudioDrive).
// Parte 3 (16/12, scelta a della scheda; prova 0a: create_file dall'artefatto riuscito il 15/12): il ritorno. L'artefatto scrive nella stessa
// cartella claude.<serie>.pN.json con i soli record cambiati in Claude (updatedAt dopo i dati della PWA letti e dopo l'ultimo invio); la PWA
// li unisce alla sync (stesso riepilogo a 4 numeri). Prima parte scritta per ultima, come sopra.
// 18/12 (segnalazione dell'utente: 24 avvisi in fila e cartella che cresce): la PWA unisce tutte le serie nuove in una volta, con UN avviso,
// e scrive nella prima parte del ponte quali serie ha unito (`uniti`). La PWA (drive.file) non può spostare i file del connettore: li sposta
// in «_cestino app» l'artefatto (update_file), quando legge quella lista. Mai eliminare.
const Ponte = (() => {
  // 20/12 (ponte vi): formato 2 a doppio buffer. I record vanno in due posizioni fisse, dati.a.pN.json e dati.b.pN.json, riscritte sul posto:
  // si scrive sempre in quella su cui l'indice NON punta, poi l'indice (dati.p1.json: pos, serie, parti, uniti) PER ULTIMO. Una scrittura che si
  // interrompe lascia intatta la posizione in vigore; nessun file nuovo, niente che cresce su Drive. L'artefatto legge anche il formato 1.
  // Due dispositivi nella stessa posizione inattiva: le parti hanno serie diverse dall'indice, chi legge riprova («La PWA sta aggiornando…»).
  const FORMATO = 'imc-ponte-1', F2 = 'imc-ponte-2', OGNI = 6e5, KS = 'imc-ponte', KL = 'imc-ponte-letto';
  const nomeS = (pos: string, i: number): string => 'dati.' + pos + '.p' + (i + 1) + '.json';
  type Parte = { formato: string; schemaVersion: number; serie: string; salvatoIl: string; parte: number; parti: number; da: number; records: Rec[]; uniti?: string[] };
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
  /** L'indice del ponte (dati.p1.json) nell'elenco `es`, o null se manca o è illeggibile. */
  const indice = async (es: File[]): Promise<(Parte & { pos?: string }) | null> => { const f = es.find(x => x.name === nome(0));
    return f ? Drive.scaricaTesto(f.id).then(t => JSON.parse(t) as Parte & { pos?: string }, () => null) : null; };
  /** I2: la riga «Dati per Claude aggiornati alle…» della scheda Google Drive, se è aperta (chunk drive-pwa.js). */
  const riga = (): void => { if (typeof DrivePwa !== 'undefined') DrivePwa.aggiornaRiga(); };
  /** Dopo ogni sync riuscita della PWA collegata (06-drive.ts). Scrive le parti se i record sono cambiati dall'ultima scrittura, al massimo
   *  ogni 10 minuti; se è presto, riprova da sola allo scadere (finché l'app resta aperta). Ritorna cosa ha fatto (per i test); un guasto
   *  di Drive non esce di qui («errore» e console): riprova alla prossima sync. `subito` (I1, «Sincronizza ora»): senza i 10 minuti. */
  async function forse(ora = Date.now(), subito = false): Promise<'spento' | 'attesa' | 'uguale' | 'scritto' | 'errore'> {
    if (IN_ARTEFATTO || !Drive.collegato) return 'spento';
    const D = Drive.per();   // i record sono di chi è collegato adesso
    if (!Drive.lettura) esitoC('per riceverli concedi la lettura di Drive (pulsante qui sotto).');
    else if (ora - giaC > 12e4 || subito) { giaC = ora; await daClaude().then(() => esitoC(''), e => { guasto(false, e); esitoC(String((e as Error)?.message || e).slice(0, 160)); }); }
    const s = leggi(KS), resto = subito ? 0 : (Number(s.t) || 0) + OGNI - ora;
    if (resto > 0 || inCorso) {
      if (!timer) timer = setTimeout(() => { timer = 0; void forse(); }, Math.max(resto, 6e4)) as unknown as number;
      return 'attesa';
    }
    inCorso = true;
    try {
      // la lista delle serie di Claude unite entra nella firma: unite senza cambi (tutte «già presenti») vanno dette lo stesso all'artefatto
      const records = Stato.esporta().map(intero), uniti = (leggi(KC).s || []) as string[], firma = await impronta(JSON.stringify(records) + '|' + uniti.join(','));
      if (firma === s.firma) {
        if (!Scambio.quando('m')) Scambio.segna('m', records.length, Number(s.t) || ora);   // collegata da prima della riga unica: l'invio c'era già
        ricorda(KS, { ...s, t: ora }); riga(); return 'uguale';
      }
      const cart = await D.sottocartella('ponte'), parti = FontiStudioDrive.dividi(records), serie = firma.slice(0, 12) + '-' + ora.toString(36), quando = new Date(ora).toISOString();
      let es: File[] = await D.elencaTutti(cart), prima = await indice(es), pos = 'a';
      const id = (n: string) => es.find(x => x.name === n)?.id;
      // 21/12 (proposta 5, due dispositivi): scritte le parti si rilegge l'indice; se un altro dispositivo l'ha scritto nel frattempo, le
      // nostre parti possono essere state sovrascritte (o aver sovrascritto le sue): si riscrive nella posizione libera, al più 3 giri.
      for (let giro = 1; ; giro++) {
        pos = prima && prima.formato === F2 && prima.pos === 'a' ? 'b' : 'a';
        for (const i of parti.keys()) await D.carica(nomeS(pos, i), cart, JSON.stringify({ formato: F2, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci }), 'application/json', id(nomeS(pos, i)));
        es = await D.elencaTutti(cart);
        const dopo = await indice(es);
        if ((dopo?.serie || '') === (prima?.serie || '') && dopo?.pos === prima?.pos) break;
        if (giro >= 3) { ricorda(KS, { t: ora, m: 'Dati per Claude non scritti: un altro dispositivo li sta scrivendo insieme a questo. Riprovo alla prossima sincronizzazione.' }); riga(); return 'errore'; }
        prima = dopo;
      }
      await D.carica(nome(0), cart, JSON.stringify({ formato: F2, schemaVersion: SCHEMA_DATI, serie, pos, salvatoIl: quando, parte: -1, parti: parti.length, da: 0, records: [], uniti }), 'application/json', id(nome(0)));   // l'indice per ultimo
      ricorda(KS, { t: ora, firma, parti: parti.length }); Scambio.segna('m', records.length, ora); riga();   // trasferimento sicuro (21/12): la riga unica
      return 'scritto';
    } catch (e) { guasto(false, e); return 'errore'; } finally { inCorso = false; }
  }

  /** 20/12 (ponte, punto iii): nella PWA un guasto dell'unione delle serie di Claude non resta solo in console. Resta scritto («imc-ponte-cq»),
   *  la riga del ponte nella scheda Google Drive lo mostra (07-drivepwa.ts) e si dice una volta per sessione; un'unione riuscita lo toglie. */
  function esitoC(m: string): void {
    ricorda('imc-ponte-cq', { m }); riga();
    if (m && !detto) { detto = true; avviso('Dati da Claude non uniti: ' + m, 8000); }
  }

  // ---------- Artefatto: lettura ----------
  type Esito = { stato: 'assente' | 'uguale' | 'letto'; cambiati: number; totale: number; salvatoIl: string; conto?: ContoUnione };
  /** Le parti della stessa scrittura, controllate (formato, serie, numero, posizione); null se una parte è di un'altra scrittura. */
  async function parti(fs: File[], p1: File, fmt = FORMATO, nm = nome, letta?: Parte): Promise<{ records: Rec[]; prima: Parte } | null> {
    const prima = letta || JSON.parse(await Drive.scaricaTesto(p1.id)) as Parte, records: Rec[] = [];
    if (prima.formato !== fmt || prima.parte !== 0 || !(prima.parti >= 1)) throw Error('Il file della PWA su Drive non è leggibile.');
    for (let i = 0; i < prima.parti; i++) {
      const f = i ? fs.find(x => x.name === nm(i)) : p1;
      if (!f) return null;
      const p = i ? JSON.parse(await Drive.scaricaTesto(f.id)) as Parte : prima;
      if (p.formato !== fmt || p.serie !== prima.serie || p.parte !== i || p.da !== records.length || !Array.isArray(p.records)) return null;
      records.push(...p.records);
    }
    return { records, prima };
  }
  /** Legge i dati scritti dalla PWA e li unisce. Senza `forza` non riscarica una prima parte già letta (stesso file, stessa versione). */
  async function aggiorna(forza = false): Promise<Esito> {
    for (let giro = 0; ; giro++) {
      const fs = (await Drive.cerca('dati.p', '', true) as File[]).filter(delPonte), p1 = fs.find(f => f.name === nome(0));   // più recenti prima
      if (!p1) return { stato: 'assente', cambiati: 0, totale: 0, salvatoIl: '' };
      const l = leggi(KL); cartella = p1.parents?.[0] || cartella;
      if (!forza && l.id === p1.id && l.m === p1.modifiedTime && versioni()) return { stato: 'uguale', cambiati: 0, totale: 0, salvatoIl: String(l.quando || '') };
      const i0 = JSON.parse(await Drive.scaricaTesto(p1.id)) as Parte;
      // 21/12 (proposta 5, due PWA): l'indice può essere di un dispositivo e le parti dell'altro (scritte insieme). Parti coerenti fra loro
      // (stessa serie, numero e ordine) sono comunque dati interi di una PWA: si leggono. Mescolate: si legge l'altra posizione, se è intera.
      // Gli `uniti` sono sempre quelli dell'indice (serie di Claude già unite dalla PWA che l'ha scritto: spostarle è sicuro).
      const p0 = (i0 as { pos?: string }).pos === 'b' ? 'b' : 'a';
      const x = i0.formato === F2 ? await (async () => { for (const pos of [p0, p0 === 'a' ? 'b' : 'a']) {
        const fs2 = (await Drive.cerca('dati.' + pos + '.p', '', true) as File[]), d0 = fs2.find(f => f.name === nomeS(pos, 0));
        const y = d0 && await parti(fs2, d0, F2, i => nomeS(pos, i)).catch(() => null);
        if (y) return { records: y.records, prima: { ...y.prima, uniti: i0.uniti } }; } return null; })() : await parti(fs, p1, FORMATO, nome, i0);
      if (!x) { if (giro < 1) continue; throw Error('La PWA sta aggiornando i dati su Drive: riprova tra un minuto.'); }
      const { c: conto, n: cambiati } = await unisci(x.records);
      ricorda(KL, { id: p1.id, m: p1.modifiedTime, quando: x.prima.salvatoIl }); ricorda(KP, { s: x.prima.uniti || [] }); void pulisci().catch(() => 0);
      vers = {}; for (const r of x.records) if (r && r.id) vers[r.id] = r.updatedAt || 0;
      ricorda(KV, vers); ricevuta(vers, Date.parse(x.prima.salvatoIl) || 0);
      Scambio.segna('r', x.records.length);   // trasferimento sicuro (21/12): la riga unica
      return { stato: 'letto', cambiati, totale: x.records.length, salvatoIl: x.prima.salvatoIl, conto };
    }
  }
  // ---------- Parte 3: artefatto → PWA ----------
  const FC = 'imc-ponte-claude-1', KU = 'imc-ponte-uscito', DI_C = /^claude\.([\w-]+)\.p(\d+)\.json$/;
  const nomeC = (serie: string, i: number): string => 'claude.' + serie + '.p' + (i + 1) + '.json';
  // 17/12 (segnalazione dell'utente: piani e quiz fatti in Claude non arrivavano): prima valeva un solo istante, l'ultima scrittura della PWA
  // letta, e ciò che era nato in Claude PRIMA di una scrittura più nuova non partiva più. Ora la versione di ogni record nei dati della PWA.
  const KV = 'imc-ponte-v', KC = 'imc-ponte-c', KE = 'imc-ponte-e', KB = 'imc-ponte-l', KP = 'imc-ponte-pulisci', KM = 'imc-ponte-mandati', KN = 'imc-ponte-rimandati', KO = 'imc-ponte-orfani';
  const TRASPORTO = /large|risposto|no reply|request failed|time|network|fetch/i;   // errori del connettore da ritentare più piccoli
  let vers: Record<string, number> | null = null, cartella = '', giaC = -1e9;
  const versioni = (): Record<string, number> | null => { const x = vers || leggi(KV) as Record<string, number>; return Object.keys(x).length ? vers = x : null; };
  /** C-14 (22/12): la ricevuta. «Mandato» non vuol dire arrivato: un file rovinato, o tolto da Drive prima che la PWA lo leggesse, perdeva i suoi record
   *  finché qualcuno non li cambiava. Se i dati che la PWA ha salvato dopo l'invio (5 minuti di margine per orologi e letture) non li hanno, si
   *  rimandano: al più 3 volte per versione (una PWA senza il permesso di leggere i file di Claude non li avrà mai). */
  function ricevuta(v: Record<string, number>, salvato: number): void {
    const m = leggi(KM) as Record<string, number>, volte = leggi(KN) as Record<string, [number, number]>; let cambi = false;
    for (const id in volte) if (!(id in m) || (v[id] ?? -1) >= volte[id][0]) { delete volte[id]; cambi = true; }
    if (salvato > (Number(leggi(KU).t) || 0) + 3e5) for (const id in m) {
      const n = volte[id]?.[0] === m[id] ? volte[id][1] : 0;
      if ((v[id] ?? -1) < m[id] && n < 3) { volte[id] = [m[id], n + 1]; delete m[id]; cambi = true; }
    }
    if (cambi) { ricorda(KM, m); ricorda(KN, volte); }
  }
  /** Artefatto: i record più nuovi della loro versione nei dati della PWA (o che la PWA non ha) e cambiati dopo l'ultimo invio riuscito, in
   *  parti piccole quanto il connettore accetta nella cartella del ponte (la stessa di dati.p1.json). Ritorna quanti record ha scritto; senza dati della PWA: errore detto. */
  async function versoPwa(ora = Date.now()): Promise<number> {
    // 20/12 (sintomo b dell'iPad): prima si mandava solo ciò che era cambiato dopo l'ultimo invio (`updatedAt > ora dell'invio`). Un record
    // arrivato qui dopo, ma con una data più vecchia (fatto in Claude su un altro dispositivo, arrivato dalla nuvola), non partiva mai e
    // l'esito diceva «Niente di nuovo». Ora si ricorda la versione mandata di ogni record (KM) finché la PWA non la ha (v).
    const v = versioni(), m = leggi(KM) as Record<string, number>, u = (r: Rec) => r.updatedAt || 0;
    if (!cartella || !v) throw Error(NESSUNO);
    const recs = Stato.esporta().map(intero).filter(r => u(r) <= ora && u(r) > (v[r.id] ?? -1) && u(r) > (m[r.id] ?? -1));
    if (!recs.length) return 0;
    const n = { ...m }; for (const r of recs) n[r.id] = u(r);   // 25/12: adesso, non a invio finito: i record sono vivi, e ciò che si scriveva intanto risultava già mandato
    // 17/12 (iPad): il connettore rifiuta un input troppo grande («tool input is too large») ben sotto i 10 MB dei file. Misura ignota:
    // si parte da 1 MB, a ogni rifiuto si rifà la serie con parti grandi la metà di quella rifiutata, e la misura buona si ricorda.
    // Una serie interrotta resta senza p1 (scritta per ultima): la PWA la ignora.
    // 20/12 (iPad, ~17 MB): il connettore risponde anche «no reply from shell», «request failed» o va in timeout con input grandi. Sono errori
    // di trasporto, non definitivi: si trattano come «too large» (parti grandi la metà), al più 10 tentativi. Un permesso negato resta definitivo.
    let lim = Number(leggi(KB).b) || 1 << 20, tentativi = 0;
    for (;;) {
      const parti = FontiStudioDrive.dividi(recs, lim), serie = ora.toString(36) + '-' + Math.random().toString(36).slice(2, 6), quando = new Date(ora).toISOString();
      let s = lim;
      try {
        for (const i of [...parti.keys()].slice(1).concat(0)) {
          const testo = JSON.stringify({ formato: FC, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci } as Parte);
          s = testo.length;
          await Artefatto.strumento('create_file', { title: nomeC(serie, i), parentId: cartella, textContent: testo, contentMimeType: 'application/json', disableConversionToGoogleType: true });
        }
        break;
      } catch (e) {
        ricorda(KO, { s: ((leggi(KO).s || []) as string[]).concat(serie).slice(-50) });   // 23/12: serie interrotta, la PWA la ignora: i suoi file si spostano nel cestino
        if (!TRASPORTO.test(String((e as Error)?.message || e)) || lim < 1024 || ++tentativi >= 10) throw e; lim = Math.min(lim, s) >> 1; }
    }
    for (const id in n) if ((v[id] ?? -1) >= n[id]) delete n[id];   // la PWA le ha già: la lista resta corta
    ricorda(KB, { b: lim }); ricorda(KU, { t: ora }); ricorda(KM, n); Scambio.segna('m', recs.length, ora);
    return recs.length;
  }
  /** PWA: unisce in una volta le serie complete scritte da Claude e non ancora unite (per id vince l'updatedAt più alto), con un solo avviso.
   *  Una serie a metà (Claude sta ancora scrivendo, o si è interrotto) resta dov'è. Ricorda solo le serie ancora nella cartella: quelle che
   *  l'artefatto ha spostato in «_cestino app» escono dalla lista. Ritorna i record cambiati. */
  let unendo: Promise<number> | null = null;
  function daClaude(): Promise<number> { return unendo || (unendo = unisciClaude().finally(() => { unendo = null; })); }   // una unione alla volta: due sync vicine non dicono due volte la stessa cosa
  async function unisciClaude(): Promise<number> {
    const D = Drive.per(), cart = await D.sottocartella('ponte'), fs: File[] = (await D.elencaTutti(cart)).filter(f => DI_C.test(f.name)), serie = new Map<string, File[]>();
    for (const f of fs) { const k = DI_C.exec(f.name)![1]; serie.set(k, (serie.get(k) || []).concat(f)); }
    const prima = (leggi(KC).s || []) as string[], uniti = prima.filter(k => serie.has(k)), nuove: string[] = [], tutti = new Map<string, Rec>();
    let da = '', a = '';
    const saltate: string[] = [];
    for (const k of [...serie.keys()].sort()) {
      const gruppo = serie.get(k)!, p1 = gruppo.find(f => f.name === nomeC(k, 0));
      if (!p1 || uniti.includes(k)) continue;
      // 20/12 (ponte v-a): una serie con la prima parte ma illeggibile non si salta più in silenzio: motivo nella riga del ponte
      let motivo = 'una parte manca';
      const x = await parti(gruppo, p1, FC, i => nomeC(k, i)).catch(e => { motivo = String((e as Error)?.message || e).slice(0, 80); return null; });
      if (!x || x.prima.serie !== k) { saltate.push(k + ': ' + motivo); continue; }
      if (!x.records.length) continue;
      for (const r of x.records) { const m = r && tutti.get(r.id); let u: Rec | null = null;   // 22/12: due invii con ripassi o modifiche a un libro diversi
        try { u = r && fondiRec(m, r); } catch (_) { tutti.set(r.id + '#' + k, r); continue; }   // 02/01: non si uniscono: passano tutti e due a Stato.unisci, che tiene l'ultimo, mette l'altro nel cestino e lo scrive nel Registro
        if (u) tutti.set(r.id, u); else if (r && (!m || (r.updatedAt || 0) >= (m.updatedAt || 0))) tutti.set(r.id, r); }
      nuove.push(k); da = da || x.prima.salvatoIl; a = x.prima.salvatoIl;
    }
    let n = 0; D.idCartella('app');   // uscito a metà lettura: i record di prima non entrano nei dati di adesso
    if (nuove.length) {
      // C-8 (22/12): come la sync di Drive, niente record di un altro account (un backup di un altro importato in Claude)
      const io = Privacy.accLocale(), presi = [...tutti.values()].filter(r => !io || !(r as RecAcc).acc || (r as RecAcc).acc === io), altrui = tutti.size - presi.length;
      const { c, n: m } = await unisci(presi); n = m;
      Scambio.segna('r', tutti.size);
      const quando = nuove.length < 2 ? data(da) : ' (' + nuove.length + ' invii' + (giorno(da) && giorno(a) ? ', dal ' + giorno(da) + ' al ' + giorno(a) : '') + ')';
      if (c.nuovi + c.aggiornati + c.saltati + altrui) avviso('Da Claude' + quando + ': ' + Riepilogo.frase(c) + (altrui ? ' · ' + altrui + ' di un altro account, non presi' : '') + '.', 8000);   // anche i saltati: mai in silenzio
    }
    if (nuove.length || uniti.length !== prima.length) ricorda(KC, { s: uniti.concat(nuove).slice(-500) });
    if (saltate.length) throw Error((nuove.length + saltate.length) + ' invii trovati, ' + nuove.length + ' uniti, ' + saltate.length + ' illeggibili (' + saltate[0] + ').');
    return n;
  }
  /** Artefatto: sposta in «_cestino app» i file delle serie che la PWA dice di aver unito (prima parte del ponte, `uniti`). Una pulizia
   *  alla volta; senza il permesso (update_file non concesso) smette fino alla prossima apertura e lascia i file dove sono. Ritorna i file spostati. */
  let pulendo: Promise<number> | null = null, sposta = true;
  function pulisci(): Promise<number> {
    return pulendo || (pulendo = (async () => {
      const s = ((leggi(KP).s || []) as string[]).concat((leggi(KO).s || []) as string[]);
      if (!IN_ARTEFATTO || !sposta || !cartella || !s.length) return 0;
      const fs = (await Drive.elencaTutti(cartella)).filter(f => { const m = DI_C.exec(f.name); return !!m && s.includes(m[1]); });
      if (!fs.length) { ricorda(KO, {}); return 0; }
      const cestino = (await Drive.cercaCartelle('_cestino app', true)).find(c => c.name === '_cestino app');
      if (!cestino) return 0;
      let n = 0;
      for (const f of fs) {
        try { await Artefatto.strumento('update_file', { fileId: f.id, parentId: cestino.id }); n++; }
        catch (e) { if ((e as { codice?: string })?.codice === 'not_granted') sposta = false; console.warn('[Ponte] pulizia', e); break; }
      }
      return n;
    })().finally(() => { pulendo = null; }));
  }
  /** I3: gli stessi 4 numeri di «Importa backup»; solo record con id e tipo. */
  async function unisci(rs: Rec[]): Promise<{ c: ContoUnione; n: number }> {
    await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined');
    const v = rs.filter(r => !!r && typeof r.id === 'string' && typeof r.type === 'string');
    const c = Riepilogo.conta(v, 'unisci', true), n = Stato.unisci(v, 'unisci', true);
    if (n) Drive.programma();   // C-13 (22/12): se no restavano su questo dispositivo fino alla modifica dopo; nell'artefatto: copia nella Nuvola di Claude
    // 26/12: chi chiama segna i dati come letti e non li rilegge più, quindi si aspetta che siano sul disco. Prima, chiudendo l'app in quel momento, oltre i 5 MB della
    // copia d'emergenza si perdevano (300 appunti su 300) e la serie restava segnata come presa. Disco che rifiuta: non si segna, si rileggono al giro dopo.
    // Si riaspetta: in attesa può essere un'eliminazione fatta qui nel frattempo, che non è un guasto. Se il disco rifiuta non c'è niente da aspettare
    const manca = () => v.some(r => Stato.inAttesa(r.id)); await Stato.scritto(); for (let i = 3; i-- && manca();) await Stato.scritto();
    if (manca()) throw Error('Dati ricevuti, ma non ancora salvati su questo dispositivo.');
    return { c, n };
  }
  const NESSUNO = 'Nessun dato della PWA su Drive: apri l’app dal sito e collega Drive, poi riprova.';
  const guasto = (tocco: boolean, e: unknown): void => { if (tocco) avviso(String((e as Error)?.message || e).slice(0, 200), 8000); else console.warn('[Ponte]', e); };
  const giorno = (iso: string): string => { const d = new Date(iso); return isNaN(+d) ? '' : d.toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' }); };
  const data = (iso: string): string => giorno(iso) ? ' (salvati il ' + giorno(iso) + ')' : '';
  /** «Aggiorna dalla PWA» e apertura dell'artefatto: l'esito a parole; all'apertura solo se è arrivato qualcosa o se c'è un guasto vero. */
  async function daPwa(tocco: boolean): Promise<void> {
    try {
      const e = await aggiorna(tocco);
      ricorda(KR, {});
      if (e.stato === 'assente') { if (tocco) avviso(NESSUNO, 8000); return; }
      // 17/12: anche con i dati della PWA già letti (prima l'invio verso la PWA partiva solo se la PWA aveva scritto qualcosa di nuovo)
      if (e.stato === 'uguale') { if (tocco) avviso('Già aggiornato con la PWA' + data(e.salvatoIl) + '.'); }
      else if (tocco || e.cambiati) avviso('Dalla PWA' + data(e.salvatoIl) + ': ' + (e.conto ? Riepilogo.frase(e.conto) : e.cambiati + ' cambiati') + '.', 8000);
      verso(tocco);
    } catch (err) { ricorda(KR, { m: String((err as Error)?.message || err).slice(0, 160) }); guasto(tocco, err); } finally { mostra(); }   // 21/12 (proposta 5): non solo in console
  }

  /** Artefatto: invio alla PWA dopo la lettura, poi ogni 10 minuti e quando la pagina va in secondo piano (solo se c'è qualcosa di nuovo). */
  // 17/12 (allineamento 6): un invio fallito non resta solo nella console. La scheda Google Drive di Claude dice l'ultimo esito
  // (.ponte-esito) e un guasto senza tocco si dice una volta per sessione: prima il permesso mancante è passato inosservato per giorni.
  const KR = 'imc-ponte-r', esito = (): string => { const e = leggi(KE), t = Number(leggi(KU).t) || 0, r = String(leggi(KR).m || '');
    return (r ? 'Dati dalla PWA non letti: ' + r + ' ' : '') + (Number(e.t) > t ? 'Ultimo invio alla PWA non riuscito: ' + e.m : Scambio.riga()); };   // trasferimento sicuro (21/12): la riga unica
  const mostra = (): void => document.querySelectorAll('.ponte-esito').forEach(x => { x.textContent = esito(); });
  let ogni = 0, detto = false;
  function verso(tocco: boolean): void {
    void versoPwa().then(n => { ricorda(KE, {}); mostra(); if (tocco) avviso(n ? 'Mandati alla PWA: ' + n + ' elementi. Li unisce alla prossima sincronizzazione.' : 'Niente di nuovo da mandare alla PWA.', 8000); },
      e => { const m = String((e as Error)?.message || e).slice(0, 200); ricorda(KE, { t: Date.now(), m }); mostra(); if (tocco || !detto) avviso('Invio alla PWA non riuscito: ' + m, 8000); detto = true; });
    if (!ogni) { ogni = setInterval(() => verso(false), OGNI) as unknown as number; addEventListener('visibilitychange', () => { if (document.hidden) verso(false); }); }
  }

  return { forse, aggiorna, daPwa, versoPwa, daClaude, pulisci, esito };
})();
