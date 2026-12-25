// =====================================================================
// 07-ics.ts — 08/12 (peso di app.js, U-013): esportazione e importazione dei file .ics, chunk ics.js caricato al primo uso
// (Impostazioni › Google Calendar e file .ics). Prima stava in 06-gcal.ts dentro app.js.
// =====================================================================
function icsEsc(s: string): string { return s.replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;'); }
// U-146 parte M: fuori dal fuso di Roma l'ora del dispositivo va in UTC («…Z»): ogni lettore la riporta all'ora giusta
function icsData(s: string, tutto: boolean): string { return tutto ? ';VALUE=DATE:' + s.slice(0, 10).replace(/-/g, '') : Intl.DateTimeFormat().resolvedOptions().timeZone === 'Europe/Rome'
  ? ';TZID=Europe/Rome:' + s.replace(/-/g, '').replace(':', '') + '00' : ':' + new Date(s).toISOString().slice(0, 16).replace(/[-:]/g, '') + '00Z'; }
function esportaIcs(): string {
  const L = icsTesta();
  const ora = new Date().toISOString().replace(/[-:]/g, '').slice(0, 15) + 'Z';
  for (const e of Stato.tutti<Evento>('evento')) {
    const fine = e.tuttoIlGiorno ? ymd(piuGiorni(daYmd(e.fine), 1)) : e.fine;
    L.push('BEGIN:VEVENT', 'UID:' + e.id + '@il-mio-calendario', 'DTSTAMP:' + ora, 'DTSTART' + icsData(e.inizio, e.tuttoIlGiorno), 'DTEND' + icsData(fine, e.tuttoIlGiorno), 'SUMMARY:' + icsEsc(e.titolo));
    if (e.luogo) L.push('LOCATION:' + icsEsc(e.luogo));
    if (e.note) L.push('DESCRIPTION:' + icsEsc(e.note));
    if (e.rrule) { const r = e.rrule; L.push('RRULE:FREQ=' + { D: 'DAILY', W: 'WEEKLY', M: 'MONTHLY', Y: 'YEARLY' }[r.freq] + ';INTERVAL=' + (r.interval || 1) + (r.byday && r.byday.length ? ';BYDAY=' + r.byday.map(g => ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'][g]).join(',') : '') + (r.until ? ';UNTIL=' + r.until.replace(/-/g, '') + 'T225959Z' : '') + (r.count ? ';COUNT=' + r.count : '')); }
    for (const x of e.exdate || []) L.push('EXDATE' + icsData(e.tuttoIlGiorno ? x : x + 'T' + e.inizio.slice(11), e.tuttoIlGiorno));
    for (const m of e.promemoria || []) L.push('BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + icsEsc(e.titolo), 'TRIGGER:-PT' + m + 'M', 'END:VALARM');
    L.push('END:VEVENT');
  }
  return icsPiega(L);
}
function icsTesta(): string[] {
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Il mio calendario//IT', 'CALSCALE:GREGORIAN', 'X-WR-CALNAME:Il mio calendario', 'X-WR-TIMEZONE:Europe/Rome',
    // U-146: RFC 5545 §3.6.5, ogni TZID va definito (regole UE: ora legale dall'ultima domenica di marzo a quella di ottobre)
    'BEGIN:VTIMEZONE', 'TZID:Europe/Rome', 'BEGIN:DAYLIGHT', 'TZOFFSETFROM:+0100', 'TZOFFSETTO:+0200', 'TZNAME:CEST', 'DTSTART:19700329T020000', 'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU', 'END:DAYLIGHT',
    'BEGIN:STANDARD', 'TZOFFSETFROM:+0200', 'TZOFFSETTO:+0100', 'TZNAME:CET', 'DTSTART:19701025T030000', 'RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU', 'END:STANDARD', 'END:VTIMEZONE'];
}
function icsPiega(L: string[]): string {
  L.push('END:VCALENDAR');
  return L.map(r => { const out: string[] = []; while (r.length > 74) { out.push(r.slice(0, 74)); r = ' ' + r.slice(74); } out.push(r); return out.join('\r\n'); }).join('\r\n') + '\r\n';
}
/** 25/12: i nomi di fuso di Windows (Outlook, Exchange), i 16 più usati; un nome sconosciuto resta l'ora scritta nel file. */
const WINDOWS: Record<string, string> = { 'W. EUROPE': 'Europe/Berlin', ROMANCE: 'Europe/Paris', 'CENTRAL EUROPE': 'Europe/Budapest', 'CENTRAL EUROPEAN': 'Europe/Warsaw', GMT: 'Europe/London', 'E. EUROPE': 'Europe/Chisinau', FLE: 'Europe/Kiev', GTB: 'Europe/Bucharest',
  EASTERN: 'America/New_York', CENTRAL: 'America/Chicago', MOUNTAIN: 'America/Denver', PACIFIC: 'America/Los_Angeles', TOKYO: 'Asia/Tokyo', CHINA: 'Asia/Shanghai', INDIA: 'Asia/Calcutta', 'AUS EASTERN': 'Australia/Sydney' };
/** U-013: ora «a muro» nel fuso `tz` → istante (l'app mostra le ore locali, Europe/Rome). null se il fuso non è riconosciuto. */
function daFuso(tz: string, y: number, mo: number, d: number, h: number, mi: number): Date | null {
  const w = tz.toUpperCase().split(' STANDARD TIME');   // col suffisso: «GMT» da solo non ha l'ora legale, «GMT Standard Time» è Londra
  try {
    const f = new Intl.DateTimeFormat('en-US', { timeZone: w[1] === '' && WINDOWS[w[0]] || tz, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' });
    const scarto = (t: number) => { const p: Record<string, number> = {}; for (const x of f.formatToParts(new Date(t))) p[x.type] = +x.value; return Date.UTC(p.year, p.month - 1, p.day, p.hour % 24, p.minute, p.second) - t; };
    const muro = Date.UTC(y, mo - 1, d, h, mi); let t = muro - scarto(muro); t = muro - scarto(t);
    return new Date(t);
  } catch { return null; }
}
interface VoceIcs { todo: boolean; alarms: number[]; uid?: string; titolo?: string; luogo?: string; note?: string; stato?: string; priorita?: number; inizio?: string; tutto?: boolean; fine?: string; dura?: string; allarme: string[]; avviso?: string;
  due?: { s: string; tutto: boolean }; recid?: string; exdate?: string[]; rrule?: Ricorrenza; }
interface EsitoIcs { nuovi: number; aggiornati: number; invariati: number; conservati: number; eccezioni: number; attivita: number; }
/** Importa VEVENT e VTODO da un file .ics. U-013 (R14): lo stesso UID aggiorna l'evento solo se qui non è stato modificato dopo l'ultimo
 *  import (impronta `ics`); un RECURRENCE-ID diventa un'eccezione della serie (Serie.stacca) invece di sovrascriverla; TZID convertito;
 *  i VTODO diventano attività. */
function importaIcs(testo: string, categoriaId?: string): EsitoIcs {
  const righe = testo.replace(/\r\n[ \t]/g, '').replace(/\n[ \t]/g, '').split(/\r?\n/);
  const de = (s: string) => s.replace(/\\n/gi, '\n').replace(/\\([,;\\])/g, '$1');
  const leggiData = (chiave: string, val: string): { s: string; tutto: boolean } => {
    if (/VALUE=DATE/.test(chiave) || /^\d{8}$/.test(val)) return { s: val.slice(0, 4) + '-' + val.slice(4, 6) + '-' + val.slice(6, 8), tutto: true };
    const m = val.match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?(Z?)$/);
    if (!m) return { s: '', tutto: false };
    if (m[7]) return { s: dtStr(new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]))), tutto: false };
    const tz = (/TZID="?([^";:]+)/.exec(chiave) || [])[1], d = tz && tz !== 'Europe/Rome' ? daFuso(tz, +m[1], +m[2], +m[3], +m[4], +m[5]) : null;
    return { s: d ? dtStr(d) : m[1] + '-' + m[2] + '-' + m[3] + 'T' + m[4] + ':' + m[5], tutto: false };
  };
  const voci: VoceIcs[] = []; let ev: VoceIcs | null = null, allarme = false;
  for (const riga of righe) {
    if (riga === 'BEGIN:VEVENT' || riga === 'BEGIN:VTODO') { ev = { todo: riga === 'BEGIN:VTODO', alarms: [] as number[], allarme: [] }; allarme = false; continue; }
    if (!ev) continue;
    if (riga === 'END:VEVENT' || riga === 'END:VTODO') { ev.uid ||= uid(); voci.push(ev); ev = null; continue; }
    if (riga === 'BEGIN:VALARM' || riga === 'END:VALARM') { allarme = riga[0] === 'B'; continue; }
    const i = riga.indexOf(':'); if (i < 0) continue;
    const chiave = riga.slice(0, i).toUpperCase(), val = riga.slice(i + 1), nome = chiave.split(';')[0];
    // 25/12: di un allarme conta solo TRIGGER. La sua DESCRIPTION prendeva il posto delle note, il suo UID quello dell'evento: con lo stesso UID d'allarme, di due eventi ne restava uno
    if (allarme && nome !== 'TRIGGER') { if (nome === 'UID') ev.allarme.push(val); else if (nome === 'SUMMARY') ev.avviso = de(val); continue; }
    if (nome === 'UID') ev.uid = val;
    else if (nome === 'SUMMARY') ev.titolo = de(val);
    else if (nome === 'LOCATION') ev.luogo = de(val) || undefined;
    else if (nome === 'DESCRIPTION') ev.note = de(val);
    else if (nome === 'STATUS') ev.stato = val.toUpperCase();
    else if (nome === 'PRIORITY') ev.priorita = +val;
    else if (nome === 'DTSTART') { const d = leggiData(chiave, val); ev.inizio = d.s; ev.tutto = d.tutto; }
    else if (nome === 'DTEND') ev.fine = leggiData(chiave, val).s;
    else if (nome === 'DURATION') ev.dura = val;
    else if (nome === 'DUE') ev.due = leggiData(chiave, val);
    else if (nome === 'RECURRENCE-ID') ev.recid = leggiData(chiave, val).s.slice(0, 10);
    // 26/12: «-P1W» valeva 0 e un avviso dopo l'inizio («PT15M») diventava 15 minuti prima. Dopo l'inizio l'app non avvisa: suona all'inizio. Al più 4 settimane, il massimo di Google Calendar
    else if (nome === 'TRIGGER') { if (/^[+-]?P/.test(val)) { const n = (u: string) => +(val.match('(\\d+)' + u) || [])[1] || 0, m = val[0] === '-' ? Math.min(40320, n('W') * 10080 + n('D') * 1440 + n('H') * 60 + n('M') + Math.round(n('S') / 60)) : 0; if (!ev.alarms.includes(m)) ev.alarms.push(m); } }
    else if (nome === 'EXDATE') ev.exdate = (ev.exdate || []).concat(val.split(',').map(x => leggiData(chiave, x).s.slice(0, 10)));
    else if (nome === 'RRULE') {
      const p: Record<string, string> = {}; val.split(';').forEach(x => { const [k, v] = x.split('='); p[k] = v; });
      const f = ({ DAILY: 'D', WEEKLY: 'W', MONTHLY: 'M', YEARLY: 'Y' } as any)[p.FREQ];
      if (f) {
        const rr: Ricorrenza = ev.rrule = { freq: f, interval: +(p.INTERVAL || 1) };
        if (p.BYDAY && f === 'W') rr.byday = p.BYDAY.split(',').map((d: string) => ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'].indexOf(d.slice(-2))).filter((x: number) => x >= 0);
        if (p.UNTIL) rr.until = p.UNTIL.slice(0, 4) + '-' + p.UNTIL.slice(4, 6) + '-' + p.UNTIL.slice(6, 8);
        if (p.COUNT) rr.count = +p.COUNT;
      }
    }
  }
  const esito: EsitoIcs = { nuovi: 0, aggiornati: 0, invariati: 0, conservati: 0, eccezioni: 0, attivita: 0 };
  // un .ics esportato da questa app torna sullo stesso evento (niente doppioni)
  // 25/12: prima l'id erano i primi 60 caratteri dell'UID senza i segni (`prima25`): UID lunghi di Outlook uguali all'inizio, o diversi solo per un segno, finivano in un evento solo
  const pulito = (u: string) => u.replace(/[^a-zA-Z0-9-]/g, ''), prima25 = (u: string) => 'ics-' + pulito(u).slice(0, 60);
  const idDi = (u: string) => { const p = u.match(/^([0-9a-f-]{36}|ics-[A-Za-z0-9-]+)@il-mio-calendario$/); return p ? p[1] : 'ics-' + pulito(u).slice(-40) + '-' + impronta(u); };
  const campi = (e: Evento) => JSON.stringify([e.titolo, e.inizio, e.fine, e.tuttoIlGiorno, e.luogo || '', e.note || '', e.rrule || null, e.promemoria || []]);
  const scrivi = (e: Evento, nuovo: 'nuovi' | 'eccezioni' = 'nuovi') => {
    const prima = Stato.prendi<Evento>(e.id), imp = impronta(campi(e));
    if (!prima) { Stato.salva({ ...e, ics: imp }, true); esito[nuovo]++; }
    else if (prima.ics === imp || campi(prima) === campi(e)) esito.invariati++;
    else if (!prima.ics || impronta(campi(prima)) !== prima.ics) esito.conservati++;   // cambiato qui dopo l'import (o evento dell'app): resta com'è
    else { Stato.salva({ ...prima, ...e, exdate: [...new Set([...(prima.exdate || []), ...(e.exdate || [])])], categoriaId: categoriaId || prima.categoriaId, checklist: prima.checklist, ics: imp }, true); esito.aggiornati++; }
  };
  /** L'id di una voce. Chi ha importato prima del 25/12 può averla sotto l'id di allora, o sotto quello di un suo allarme: si riusa, una volta sola, se inizio e titolo tornano
   *  (basta uno dei due se quell'id viene da un UID intero e in questo file è di uno solo); nel dubbio nasce una voce nuova. */
  const dati = new Map<string, string>(), usati = new Set<string>(), solo = (u: string) => pulito(u).length < 61 && !voci.some(x => x.uid !== u && prima25(x.uid!) === prima25(u));
  const idVoce = (v: VoceIcs, quando = '', coda = ''): string => {
    const u = v.uid!, k = idDi(u) + coda; let id = dati.get(u + coda);
    const torna = (a: string, uno: boolean) => {
      const p = usati.has(a) ? undefined : Stato.prendi<Rec & { titolo?: string; inizio?: string; scadenza?: string }>(a); if (!p) return false;
      const q = (p.inizio || p.scadenza || '') === quando, t = [v.titolo || '(senza titolo)', v.avviso].includes(p.titolo); return uno ? q || t : q && t;
    };
    if (!id) { id = Stato.prendi(k) ? k : torna(prima25(u) + coda, solo(u)) ? prima25(u) + coda : v.allarme.map(a => prima25(a) + coda).find(a => torna(a, false)) || k; dati.set(u + coda, id); usati.add(id); }
    return id;
  };
  const evento = (v: VoceIcs, id: string): Evento => {
    // 25/12: una fine prima dell'inizio vale come una fine che manca. Si confronta nell'ora di qui, a fusi già convertiti: un volo Tokyo 17:00 – Los Angeles 10:00 è giusto
    const ini = v.inizio || '', n = v.tutto ? 10 : 16, [, w, g, o, m, s] = (/^\+?P(?:(\d{1,4})W)?(?:(\d{1,4})D)?(?:T(?:(\d{1,6})H)?(?:(\d{1,6})M)?(?:(\d{1,6})S)?)?$/.exec(v.dura || '') || []).map(x => +x || 0);
    // DURATION, se DTEND manca o non vale: i giorni sono di calendario, le ore vere. Zero, negativa o illeggibile = manca anche lei
    let f = (v.fine || '').slice(0, n); if (f < ini) { f = w + g + o + m + s ? dtStr(piuMinuti(piuGiorni(daDt(ini), w * 7 + g), o * 60 + m + s / 60)).slice(0, n) : ''; if (f === ini) f = ''; }
    const dopo = f > ini;
    const fine = v.tutto ? ymd(piuGiorni(daYmd(dopo ? f : ini), dopo ? -1 : 0)) + 'T23:59' : f >= ini ? f : dtStr(piuMinuti(daDt(ini), 60));
    return { id, type: 'evento', updatedAt: 0, titolo: v.titolo || '(senza titolo)', inizio: v.tutto ? ini + 'T00:00' : ini, fine, tuttoIlGiorno: !!v.tutto,
      luogo: v.luogo, note: v.note, categoriaId, rrule: v.rrule, exdate: v.exdate, promemoria: v.alarms, checklist: [] };
  };
  for (const v of voci.filter(x => !x.todo && x.inizio && !x.recid)) { const e = evento(v, ''); e.id = idVoce(v, e.inizio); scrivi(e); }
  for (const v of voci.filter(x => !x.todo && x.recid)) {   // occorrenze modificate o annullate di una serie (dopo le serie)
    const u = v.uid!, s = Stato.prendi<Evento>(dati.get(u) || idDi(u)) || (solo(u) ? Stato.prendi<Evento>(prima25(u)) : undefined), annullata = v.stato === 'CANCELLED' || !v.inizio;   // conta una volta sola: al reimport è «già uguale»
    if (s && s.rrule) { if (annullata && !(s.exdate || []).includes(v.recid!)) esito.eccezioni++; Serie.escludi(s, v.recid!); }
    if (!annullata) { const e = evento(v, ''); scrivi({ ...e, id: idVoce(v, e.inizio, '-' + v.recid!.replace(/-/g, '')), rrule: undefined, exdate: undefined, serieId: s ? s.id : undefined }, 'eccezioni'); }
  }
  for (const v of voci.filter(x => x.todo && x.titolo)) {
    const p = v.priorita || 0, sc = v.due || (v.inizio ? { s: v.inizio, tutto: v.tutto } : null);
    const id = idVoce(v, sc?.s); if (Stato.prendi(id)) continue;   // attività già importata: le modifiche fatte qui restano
    Stato.salva({ id, type: 'task', updatedAt: 0, titolo: v.titolo!, scadenza: sc && sc.s || undefined, priorita: p === 0 ? 0 : p <= 4 ? 3 : p === 5 ? 2 : 1,
      fatto: v.stato === 'COMPLETED', note: v.note, categoriaId } as Task, true);
    esito.attivita++;
  }
  if (esito.nuovi + esito.aggiornati + esito.eccezioni + esito.attivita) Stato.notifica();
  return esito;
}
