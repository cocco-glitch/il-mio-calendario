// 07-ponte.ts — Ponte PWA ⇄ artefatto, parte 1 (15/12, docs/scouting/2026-12-15-ponte-pwa-artefatto.md): i dati della PWA arrivano
// nell'artefatto di Claude con gli stessi id. La PWA scrive in «Calendario personale/ponte» dati.p1.json … dati.pN.json, divisi in parti
// ≤ 9 MB con lo stesso divisore del testo dei libri (il connettore Drive di Claude scarica al massimo 10 MB per file e non riscrive),
// solo se i record sono cambiati e al massimo ogni 10 minuti. L'artefatto le legge all'apertura e con «Aggiorna dalla PWA» e le unisce
// con Stato.unisci: vince l'updatedAt più alto, quindi niente doppioni e le lapidi restano lapidi. Chunk fonti-drive.js (dopo FontiStudioDrive).
const Ponte = (() => {
  const FORMATO = 'imc-ponte-1', OGNI = 6e5, KS = 'imc-ponte', KL = 'imc-ponte-letto';
  type Parte = { formato: string; schemaVersion: number; serie: string; salvatoIl: string; parte: number; parti: number; da: number; records: Rec[] };
  type File = { id: string; name: string; modifiedTime?: string };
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
      const l = leggi(KL);
      if (!forza && l.id === p1.id && l.m === p1.modifiedTime) return { stato: 'uguale', cambiati: 0, totale: 0, salvatoIl: String(l.quando || '') };
      const x = await parti(fs, p1);
      if (!x) { if (giro < 1) continue; throw Error('La PWA sta aggiornando i dati su Drive: riprova tra un minuto.'); }
      const validi = x.records.filter(r => !!r && typeof r.id === 'string' && typeof r.type === 'string');
      await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined');   // I3: gli stessi 4 numeri di «Importa backup»
      const conto = Riepilogo.conta(validi), cambiati = Stato.unisci(validi);
      ricorda(KL, { id: p1.id, m: p1.modifiedTime, quando: x.prima.salvatoIl });
      if (cambiati) Drive.programma();   // nell'artefatto: copia nella Nuvola di Claude
      return { stato: 'letto', cambiati, totale: x.records.length, salvatoIl: x.prima.salvatoIl, conto };
    }
  }
  const data = (iso: string): string => { const d = new Date(iso); return isNaN(+d) ? '' : ' (salvati il ' + d.toLocaleString('it-IT', { day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' }) + ')'; };
  /** «Aggiorna dalla PWA» e apertura dell'artefatto: l'esito a parole; all'apertura solo se è arrivato qualcosa o se c'è un guasto vero. */
  async function daPwa(tocco: boolean): Promise<void> {
    try {
      const e = await aggiorna(tocco);
      if (e.stato === 'assente') { if (tocco) avviso('Nessun dato della PWA su Drive: apri l’app dal sito, collega Drive e aspetta la sincronizzazione.', 8000); return; }
      if (e.stato === 'uguale') { if (tocco) avviso('Già aggiornato con la PWA' + data(e.salvatoIl) + '.'); return; }
      if (tocco || e.cambiati) avviso('Dalla PWA' + data(e.salvatoIl) + ': ' + (e.conto ? Riepilogo.frase(e.conto) : e.cambiati + ' cambiati') + '.', 8000);
    } catch (err) { if (tocco) avviso(String((err as Error)?.message || err).slice(0, 200), 8000); else console.warn('[Ponte] dati della PWA non letti', err); }
  }

  return { forse, aggiorna, daPwa, nome, FORMATO, OGNI };
})();
