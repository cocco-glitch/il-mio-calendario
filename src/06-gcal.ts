// ============================================================
// 06-gcal.ts — Specchio su Google Calendar + import/export .ics.
//
// SPECCHIO (Livello 2 delle notifiche): gli eventi (e i promemoria con ora)
// delle categorie scelte vengono copiati in un calendario Google DEDICATO,
// "Il mio calendario – app", creato dall'app. Così le notifiche arrivano
// native dall'app Google Calendar / Calendario di iOS.
// - Scope: calendar.app.created → l'app vede e modifica SOLO i calendari che
//   ha creato lei, non gli altri tuoi calendari.
// - Id evento Google = UUID del record senza trattini (deterministico): niente
//   doppioni anche se lo specchio gira da due dispositivi.
// - Si invia solo ciò che è cambiato (mappa id → updatedAt in localStorage).
// ============================================================

/** v0.55 (BP4): sola lettura degli eventi, usata SOLO su `primary` dal pianificatore (opt-in imp().gcalLeggiPrimary). */
const GCAL_SCOPE_LETTURA = 'https://www.googleapis.com/auth/calendar.events.readonly';
const GCAL_NOME = 'Il mio calendario – app';

const GCal = (() => {
  let timer = 0;
  const LSK = 'imc-gcal-inviati';
  const inviati = (): Record<string, number> => { try { return JSON.parse(localStorage.getItem(LSK) || '{}'); } catch (_) { return {}; } };
  const salvaInviati = (m: Record<string, number>) => { try { localStorage.setItem(LSK, JSON.stringify(m)); } catch (_) { /* niente */ } };
  const attivo = () => !IN_ARTEFATTO && !!imp().gcal;   // voce 98: dentro Claude lo specchio non scrive

  async function chiamaCon(percorso: string, opz: RequestInit = {}, D = Drive): Promise<any> {
    // R6 (U-042): firmata dentro Drive (solo verso www.googleapis.com); NOLOGIN se manca l'accesso, come prima
    const r = await D.firma('https://www.googleapis.com/calendar/v3/' + percorso, { ...opz, headers: { 'Content-Type': 'application/json', ...(opz.headers || {}) as Record<string, string> } });
    if (r.status === 204) return null;
    if (!r.ok) { const e: any = new Error('Calendar ' + r.status + ': ' + (await r.text()).slice(0, 200)); e.status = r.status; throw e; }
    return r.json();
  }

  /** Trova o crea il calendario dedicato; l'id è salvato nelle impostazioni (condiviso tra dispositivi). */
  async function calendario(chiama: (p: string, o?: RequestInit) => Promise<any>): Promise<string> {
    const i = imp();
    if (i.gcalId) { try { await chiama('calendars/' + encodeURIComponent(i.gcalId)); return i.gcalId; } catch (e: any) { if (e.status !== 404) throw e; } }
    const c = await chiama('calendars', { method: 'POST', body: JSON.stringify({ summary: GCAL_NOME, timeZone: 'Europe/Rome', description: 'Creato dall\'app "Il mio calendario". Si aggiorna da solo: le modifiche vanno fatte nell\'app.' }) });
    i.gcalId = c.id; Stato.salva(i);
    return c.id;
  }

  /** Id evento valido per Google (esadecimale, 32 caratteri) ricavato da una stringa. */
  function hashHex(s: string): string {
    let out = '';
    for (let k = 0; k < 4; k++) { let h = 0x811c9dc5 ^ k; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } out += h.toString(16).padStart(8, '0'); }
    return out;
  }
  // U-018: tenere solo le cifre esadecimali faceva collidere «ev-1x2» e «ev-12»; gli UUID restano com'erano (32 cifre), gli altri id usano l'hash
  const idVecchio = (id: string) => id.replace(/[^0-9a-f]/gi, '').toLowerCase().padEnd(5, '0');
  function idGoogle(id: string): string { const x = idVecchio(id); return /^[0-9a-f]{32}$/.test(x) && id.length === 36 ? x : hashHex(id); }
  const dtG = (s: string) => s.length > 10 ? s + ':00' : s;
  function rruleIcs(rr: Ricorrenza): string {
    let r = 'RRULE:FREQ=' + { D: 'DAILY', W: 'WEEKLY', M: 'MONTHLY', Y: 'YEARLY' }[rr.freq] + ';INTERVAL=' + (rr.interval || 1);
    if (rr.byday && rr.byday.length) r += ';BYDAY=' + rr.byday.map(g => ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'][g]).join(',');
    if (rr.until) r += ';UNTIL=' + rr.until.replace(/-/g, '') + 'T225959Z';
    if (rr.count) r += ';COUNT=' + rr.count;
    return r;
  }
  /** Converte un record nella risorsa evento Google (null = non va nello specchio). */
  function risorsa(r: Rec): any | null {
    const cats: string[] = imp().gcalCategorie || [];
    if (r.deleted || (cats.length && !cats.includes(r.categoriaId || ''))) return null;
    if (r.type === 'evento') {
      const e = r as Evento;
      const corpo: any = { id: idGoogle(e.id), summary: e.titolo, location: e.luogo || undefined, description: (e.note || '') + '\n\n(da Il mio calendario)',
        reminders: { useDefault: false, overrides: [...new Set(minutiAvvisi(e).filter(m => m >= 0).map(m => Math.min(40320, m)))].slice(0, 5).map(m => ({ method: 'popup', minutes: m })) } };   // Google accetta da 0 a 40320 minuti (4 settimane): fuori di lì può rifiutare l'evento intero
      if (e.tuttoIlGiorno) { corpo.start = { date: e.inizio.slice(0, 10) }; corpo.end = { date: ymd(piuGiorni(daYmd(e.fine), 1)) }; }
      else { corpo.start = { dateTime: dtG(e.inizio), timeZone: 'Europe/Rome' }; corpo.end = { dateTime: dtG(e.fine), timeZone: 'Europe/Rome' }; }
      const rec: string[] = [];
      if (e.rrule) rec.push(rruleIcs(e.rrule));
      if (e.rrule && e.exdate && e.exdate.length) rec.push(e.tuttoIlGiorno ? 'EXDATE;VALUE=DATE:' + e.exdate.map(d => d.replace(/-/g, '')).join(',') : 'EXDATE;TZID=Europe/Rome:' + e.exdate.map(d => d.replace(/-/g, '') + 'T' + e.inizio.slice(11).replace(':', '') + '00').join(','));
      if (rec.length) corpo.recurrence = rec;
      return corpo;
    }
    if (r.type === 'task') {
      const t = r as Task;
      if (t.fatto || !t.scadenza || t.scadenza.length <= 10) return null;   // solo promemoria con ora
      const fine = dtStr(piuMinuti(daDt(t.scadenza), 15));
      return { id: idGoogle(t.id), summary: '☑ ' + t.titolo, description: (t.note || '') + '\n\n(promemoria da Il mio calendario)',
        start: { dateTime: dtG(t.scadenza), timeZone: 'Europe/Rome' }, end: { dateTime: dtG(fine), timeZone: 'Europe/Rome' },
        reminders: { useDefault: false, overrides: [{ method: 'popup', minutes: 0 }] }, ...(t.rrule ? { recurrence: [rruleIcs(t.rrule)] } : {}) };
    }
    return null;
  }

  /** Intervento 2 (06/12): errori del calendario nel registro; «non collegato», rete assente e 401/403 sono stati, non guasti. */
  function annota(e: any, dove = ''): void {
    const m = String(e && e.message || e);
    if (m === 'NOLOGIN' || /Failed to fetch/.test(m) || scaduta(e) || e?.status === 401 || e?.status === 403) return;
    Registro.errore('calendario', e, 'avviso', dove ? [dove] : []);
  }
  let corrente: Promise<number> | null = null;
  /** Se un allineamento è già in corso, aspetta che finisca e poi ne fa un altro (così nulla va perso). */
  async function allinea(tutto = false): Promise<number> {
    while (corrente) { try { await corrente; } catch (_) { /* niente */ } }
    corrente = allineaOra(tutto);
    try { return await corrente; } finally { corrente = null; }
  }
  async function allineaOra(tutto: boolean): Promise<number> {
    if (!attivo() || !navigator.onLine) return 0;
    const D = Drive.per(), chiama = (p: string, o?: RequestInit) => chiamaCon(p, o, D);   // tutto l'allineamento con l'account con cui è cominciato
    try {
      // U-018: «Ricopia tutto» rimanda tutto ma parte dalla mappa vera (prima ripartiva vuota: i blocchi del piano spenti restavano orfani su Google).
      // Il valore è −updatedAt−1 per un record fuori dallo specchio: cambiare categoria manda solo le differenze (prima una chiamata per evento)
      const cal = encodeURIComponent(await calendario(chiama)), vecchi = inviati(), giaInviati = tutto ? {} : vecchi, nuovi: Record<string, number> = { ...vecchi, '~v2': 1 };
      const del = (g: string) => chiama('calendars/' + cal + '/events/' + g, { method: 'DELETE' }).catch((e: any) => { if (e.status !== 404 && e.status !== 410) throw e; });
      // 28/12: il registro si aggiorna a ogni evento, non alla fine: con l'app chiusa a metà, un evento già copiato e poi eliminato restava per sempre su Google. Si segna PRIMA di mandare
      // (.5 = forse c'è: si rimanda, e se il record sparisce si toglie). Una riga alla volta sul registro di adesso, che può avere scritto un'altra finestra. Test: test/gcal_interrotto.py
      const riga = (k: string, v: any) => { D.per(); const m = inviati(); m[k] = v; salvaInviati(m); };
      let n = 0;
      for (const r of Stato.esporta()) {
        if (r.type !== 'evento' && r.type !== 'task') continue;
        const corpo = risorsa(r), gid = idGoogle(r.id), f = corpo ? r.updatedAt : -r.updatedAt - 1;
        const migra = !vecchi['~v2'] && vecchi[r.id] !== undefined && idVecchio(r.id) !== gid;
        if (giaInviati[r.id] === f && !migra || !corpo && giaInviati[r.id] === undefined && !tutto) continue;
        try {
          if (migra) await del(idVecchio(r.id));
          if (!corpo) { if (vecchi[r.id] !== undefined || tutto) await del(gid); }
          else {
            if (vecchi[r.id] === undefined) riga(r.id, .5);
            try { await chiama('calendars/' + cal + '/events/' + gid, { method: 'PUT', body: JSON.stringify(corpo) }); }
            catch (e: any) { if (e.status === 404) await chiama('calendars/' + cal + '/events', { method: 'POST', body: JSON.stringify(corpo) }); else throw e; }
            n++;
          }
          nuovi[r.id] = f; riga(r.id, f);
        } catch (e: any) { if (e.status === 401 || e.status === 403 || scaduta(e)) throw e; annota(e, 'evento non copiato'); }
      }
      // Blocchi del piano di studio (un evento per voce, id derivato da piano+step: stabile).
      const vivi = new Set<string>();
      if (imp().gcalStudio) for (const p of [...Studio.pianiAttivi(), ...Studio.pianiVirtuali()]) for (const g of p.giorni) for (const v of g.voci) {
        const data = Studio.dataVoce(v, g, p.id), chiave = 'piano:' + p.id + ':' + v.k, gid = hashHex(chiave);
        vivi.add(chiave);
        // allineamento 2 (08/12): le sessioni con orario (piani AI) vanno al loro orario e con la loro durata (prima: ora fissa
        // dell'avviso e 60 min per tutte); le voci senza orario restano come prima, firma compresa (niente reinvii)
        const vo: VocePianoAI = v, ora = Studio.oraVoce(vo, p.id) || imp().gcalStudioOra || '', dur = vo.ora && vo.min || 60;
        const firma = data + '|' + ora + '|' + v.t + (vo.ora ? '|' + dur : '');
        if (giaInviati[chiave] !== undefined && (nuovi as any)['f:' + chiave] === firma) continue;
        const titolo = (p.modo === 'raffinamento' && !v.speciale ? 'Raffina ' : '📚 ') + Studio.nomeVoce(v);
        if (vecchi[chiave] === undefined) riga(chiave, 1);   // senza firma: si rimanda finché non è arrivato
        const corpo: any = { id: gid, summary: titolo, description: (v.d || g.nota || '') + '\n\n(dal ' + p.titolo + ' — Il mio calendario)' };
        if (ora) { const i = data + 'T' + ora; corpo.start = { dateTime: i + ':00', timeZone: 'Europe/Rome' }; corpo.end = { dateTime: dtStr(piuMinuti(daDt(i), dur)) + ':00', timeZone: 'Europe/Rome' }; corpo.reminders = { useDefault: false, overrides: [{ method: 'popup', minutes: 0 }] }; }
        else { corpo.start = { date: data }; corpo.end = { date: ymd(piuGiorni(daYmd(data), 1)) }; corpo.reminders = { useDefault: false, overrides: [{ method: 'popup', minutes: 0 }] }; }
        try {
          try { await chiama('calendars/' + cal + '/events/' + gid, { method: 'PUT', body: JSON.stringify(corpo) }); }
          catch (e: any) { if (e.status === 404) await chiama('calendars/' + cal + '/events', { method: 'POST', body: JSON.stringify(corpo) }); else throw e; }
          nuovi[chiave] = 1; (nuovi as any)['f:' + chiave] = firma; riga('f:' + chiave, firma); n++;
        } catch (e: any) { if (e.status === 401 || e.status === 403 || scaduta(e)) throw e; annota(e, 'blocco del piano non copiato'); }
      }
      // Studio disattivato (o voce sparita): tolgo i blocchi copiati prima
      const tolti: string[] = [];
      for (const chiave of Object.keys(nuovi)) if (chiave.startsWith('piano:') && !vivi.has(chiave)) {
        await del(hashHex(chiave));
        tolti.push(chiave, 'f:' + chiave);
      }
      const m = { ...inviati(), ...nuovi }; for (const k of tolti) delete m[k]; salvaInviati(m);
      return n;
    } finally { /* niente */ }
  }
  /** Id del calendario specchio (nei blueprint: gcalMirrorCalendarId). Le scritture vanno solo lì. */
  const gcalMirrorCalendarId = (): string => imp().gcalId || '';
  /** v0.55 (BP4): impegni di `primary` tra due date (SOLA LETTURA, metodo GET). Gli eventi dello specchio sono esclusi
   *  (anti-loop) da Pianificatore.occupatoDaEventi. Senza consenso o senza accesso → nessun impegno. */
  async function occupatoPrimary(da: string, a: string): Promise<IntervalloOcc[]> {
    if (!imp().gcalLeggiPrimary) return [];
    const q = 'calendars/primary/events?singleEvents=true&orderBy=startTime&maxResults=500&timeMin=' + encodeURIComponent(new Date(da + 'T00:00:00').toISOString()) + '&timeMax=' + encodeURIComponent(new Date(a + 'T23:59:59').toISOString());
    try { const j = await chiamaCon(q); return Pianificatore.occupatoDaEventi((j && j.items) || [], gcalMirrorCalendarId()); }
    catch (e) { annota(e, 'impegni di primary non letti'); return []; }
  }
  function programma(): void { if (!attivo()) return; clearTimeout(timer); timer = window.setTimeout(() => allinea().catch(e => annota(e, 'ritento al prossimo giro')), 5000); }

  return { allinea, programma, attivo, annota, GCAL_NOME, gcalMirrorCalendarId, occupatoPrimary };
})();

