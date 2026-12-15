"use strict";
function icsEsc(s) { return s.replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;'); }
function icsData(s, tutto) {
    return tutto ? ';VALUE=DATE:' + s.slice(0, 10).replace(/-/g, '') : Intl.DateTimeFormat().resolvedOptions().timeZone === 'Europe/Rome'
        ? ';TZID=Europe/Rome:' + s.replace(/-/g, '').replace(':', '') + '00' : ':' + new Date(s).toISOString().slice(0, 16).replace(/[-:]/g, '') + '00Z';
}
function esportaIcs() {
    const L = icsTesta();
    const ora = new Date().toISOString().replace(/[-:]/g, '').slice(0, 15) + 'Z';
    for (const e of Stato.tutti('evento')) {
        const fine = e.tuttoIlGiorno ? ymd(piuGiorni(daYmd(e.fine), 1)) : e.fine;
        L.push('BEGIN:VEVENT', 'UID:' + e.id + '@il-mio-calendario', 'DTSTAMP:' + ora, 'DTSTART' + icsData(e.inizio, e.tuttoIlGiorno), 'DTEND' + icsData(fine, e.tuttoIlGiorno), 'SUMMARY:' + icsEsc(e.titolo));
        if (e.luogo)
            L.push('LOCATION:' + icsEsc(e.luogo));
        if (e.note)
            L.push('DESCRIPTION:' + icsEsc(e.note));
        if (e.rrule) {
            const r = e.rrule;
            L.push('RRULE:FREQ=' + { D: 'DAILY', W: 'WEEKLY', M: 'MONTHLY', Y: 'YEARLY' }[r.freq] + ';INTERVAL=' + (r.interval || 1) + (r.byday && r.byday.length ? ';BYDAY=' + r.byday.map(g => ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'][g]).join(',') : '') + (r.until ? ';UNTIL=' + r.until.replace(/-/g, '') + 'T225959Z' : '') + (r.count ? ';COUNT=' + r.count : ''));
        }
        for (const x of e.exdate || [])
            L.push('EXDATE' + icsData(e.tuttoIlGiorno ? x : x + 'T' + e.inizio.slice(11), e.tuttoIlGiorno));
        for (const m of e.promemoria || [])
            L.push('BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + icsEsc(e.titolo), 'TRIGGER:-PT' + m + 'M', 'END:VALARM');
        L.push('END:VEVENT');
    }
    return icsPiega(L);
}
function icsTesta() {
    return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Il mio calendario//IT', 'CALSCALE:GREGORIAN', 'X-WR-CALNAME:Il mio calendario', 'X-WR-TIMEZONE:Europe/Rome',
        'BEGIN:VTIMEZONE', 'TZID:Europe/Rome', 'BEGIN:DAYLIGHT', 'TZOFFSETFROM:+0100', 'TZOFFSETTO:+0200', 'TZNAME:CEST', 'DTSTART:19700329T020000', 'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU', 'END:DAYLIGHT',
        'BEGIN:STANDARD', 'TZOFFSETFROM:+0200', 'TZOFFSETTO:+0100', 'TZNAME:CET', 'DTSTART:19701025T030000', 'RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU', 'END:STANDARD', 'END:VTIMEZONE'];
}
function icsPiega(L) {
    L.push('END:VCALENDAR');
    return L.map(r => { const out = []; while (r.length > 74) {
        out.push(r.slice(0, 74));
        r = ' ' + r.slice(74);
    } out.push(r); return out.join('\r\n'); }).join('\r\n') + '\r\n';
}
function daFuso(tz, y, mo, d, h, mi) {
    try {
        const f = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' });
        const scarto = (t) => { const p = {}; for (const x of f.formatToParts(new Date(t)))
            p[x.type] = +x.value; return Date.UTC(p.year, p.month - 1, p.day, p.hour % 24, p.minute, p.second) - t; };
        const muro = Date.UTC(y, mo - 1, d, h, mi);
        let t = muro - scarto(muro);
        t = muro - scarto(t);
        return new Date(t);
    }
    catch {
        return null;
    }
}
function importaIcs(testo, categoriaId) {
    const righe = testo.replace(/\r\n[ \t]/g, '').replace(/\n[ \t]/g, '').split(/\r?\n/);
    const de = (s) => s.replace(/\\n/gi, '\n').replace(/\\([,;\\])/g, '$1');
    const leggiData = (chiave, val) => {
        if (/VALUE=DATE/.test(chiave) || /^\d{8}$/.test(val))
            return { s: val.slice(0, 4) + '-' + val.slice(4, 6) + '-' + val.slice(6, 8), tutto: true };
        const m = val.match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?(Z?)$/);
        if (!m)
            return { s: '', tutto: false };
        if (m[7])
            return { s: dtStr(new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]))), tutto: false };
        const tz = (/TZID="?([^";:]+)/.exec(chiave) || [])[1], d = tz && tz !== 'Europe/Rome' ? daFuso(tz, +m[1], +m[2], +m[3], +m[4], +m[5]) : null;
        return { s: d ? dtStr(d) : m[1] + '-' + m[2] + '-' + m[3] + 'T' + m[4] + ':' + m[5], tutto: false };
    };
    const voci = [];
    let ev = null;
    for (const riga of righe) {
        if (riga === 'BEGIN:VEVENT' || riga === 'BEGIN:VTODO') {
            ev = { todo: riga === 'BEGIN:VTODO', alarms: [] };
            continue;
        }
        if (!ev)
            continue;
        if (riga === 'END:VEVENT' || riga === 'END:VTODO') {
            voci.push(ev);
            ev = null;
            continue;
        }
        if (riga === 'BEGIN:VALARM' || riga === 'END:VALARM')
            continue;
        const i = riga.indexOf(':');
        if (i < 0)
            continue;
        const chiave = riga.slice(0, i).toUpperCase(), val = riga.slice(i + 1), nome = chiave.split(';')[0];
        if (nome === 'UID')
            ev.uid = val;
        else if (nome === 'SUMMARY')
            ev.titolo = de(val);
        else if (nome === 'LOCATION')
            ev.luogo = de(val) || undefined;
        else if (nome === 'DESCRIPTION')
            ev.note = de(val);
        else if (nome === 'STATUS')
            ev.stato = val.toUpperCase();
        else if (nome === 'PRIORITY')
            ev.priorita = +val;
        else if (nome === 'DTSTART') {
            const d = leggiData(chiave, val);
            ev.inizio = d.s;
            ev.tutto = d.tutto;
        }
        else if (nome === 'DTEND')
            ev.fine = leggiData(chiave, val).s;
        else if (nome === 'DUE')
            ev.due = leggiData(chiave, val);
        else if (nome === 'RECURRENCE-ID')
            ev.recid = leggiData(chiave, val).s.slice(0, 10);
        else if (nome === 'TRIGGER') {
            const m = val.match(/-?P(T(\d+)H)?(T?(\d+)M)?(\d+)?D?/);
            const ore = val.match(/(\d+)H/), min = val.match(/(\d+)M/), gg = val.match(/(\d+)D/);
            if (m)
                ev.alarms.push((gg ? +gg[1] * 1440 : 0) + (ore ? +ore[1] * 60 : 0) + (min ? +min[1] : 0));
        }
        else if (nome === 'EXDATE')
            ev.exdate = (ev.exdate || []).concat(val.split(',').map(x => leggiData(chiave, x).s.slice(0, 10)));
        else if (nome === 'RRULE') {
            const p = {};
            val.split(';').forEach(x => { const [k, v] = x.split('='); p[k] = v; });
            const f = { DAILY: 'D', WEEKLY: 'W', MONTHLY: 'M', YEARLY: 'Y' }[p.FREQ];
            if (f) {
                const rr = ev.rrule = { freq: f, interval: +(p.INTERVAL || 1) };
                if (p.BYDAY && f === 'W')
                    rr.byday = p.BYDAY.split(',').map((d) => ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'].indexOf(d.slice(-2))).filter((x) => x >= 0);
                if (p.UNTIL)
                    rr.until = p.UNTIL.slice(0, 4) + '-' + p.UNTIL.slice(4, 6) + '-' + p.UNTIL.slice(6, 8);
                if (p.COUNT)
                    rr.count = +p.COUNT;
            }
        }
    }
    const esito = { nuovi: 0, aggiornati: 0, invariati: 0, conservati: 0, eccezioni: 0, attivita: 0 };
    const idDi = (u) => { const p = String(u || '').match(/^([0-9a-f-]{36}|ics-[A-Za-z0-9-]+)@il-mio-calendario$/); return p ? p[1] : 'ics-' + String(u || uid()).replace(/[^a-zA-Z0-9-]/g, '').slice(0, 60); };
    const campi = (e) => JSON.stringify([e.titolo, e.inizio, e.fine, e.tuttoIlGiorno, e.luogo || '', e.note || '', e.rrule || null, e.promemoria || []]);
    const scrivi = (e, nuovo = 'nuovi') => {
        const prima = Stato.prendi(e.id), imp = impronta(campi(e));
        if (!prima) {
            Stato.salva({ ...e, ics: imp }, true);
            esito[nuovo]++;
        }
        else if (prima.ics === imp || campi(prima) === campi(e))
            esito.invariati++;
        else if (!prima.ics || impronta(campi(prima)) !== prima.ics)
            esito.conservati++;
        else {
            Stato.salva({ ...prima, ...e, exdate: [...new Set([...(prima.exdate || []), ...(e.exdate || [])])], categoriaId: categoriaId || prima.categoriaId, checklist: prima.checklist, ics: imp }, true);
            esito.aggiornati++;
        }
    };
    const evento = (v, id) => {
        const ini = v.inizio || '';
        let fine = v.fine || ini;
        if (v.tutto)
            fine = ymd(piuGiorni(daYmd(fine), v.fine && v.fine > ini ? -1 : 0)) + 'T23:59';
        else if (!v.fine)
            fine = dtStr(piuMinuti(daDt(ini), 60));
        return { id, type: 'evento', updatedAt: 0, titolo: v.titolo || '(senza titolo)', inizio: v.tutto ? ini + 'T00:00' : ini, fine, tuttoIlGiorno: !!v.tutto,
            luogo: v.luogo, note: v.note, categoriaId, rrule: v.rrule, exdate: v.exdate, promemoria: v.alarms, checklist: [] };
    };
    for (const v of voci.filter(x => !x.todo && x.inizio && !x.recid))
        scrivi(evento(v, idDi(v.uid)));
    for (const v of voci.filter(x => !x.todo && x.recid)) {
        const serie = Stato.prendi(idDi(v.uid)), annullata = v.stato === 'CANCELLED' || !v.inizio;
        if (serie && serie.rrule) {
            if (annullata && !(serie.exdate || []).includes(v.recid))
                esito.eccezioni++;
            Serie.escludi(serie, v.recid);
        }
        if (!annullata)
            scrivi({ ...evento(v, idDi(v.uid) + '-' + v.recid.replace(/-/g, '')), rrule: undefined, exdate: undefined, serieId: serie ? serie.id : undefined }, 'eccezioni');
    }
    for (const v of voci.filter(x => x.todo && x.titolo)) {
        const id = idDi(v.uid);
        if (Stato.prendi(id))
            continue;
        const p = v.priorita || 0, sc = v.due || (v.inizio ? { s: v.inizio, tutto: v.tutto } : null);
        Stato.salva({ id, type: 'task', updatedAt: 0, titolo: v.titolo, scadenza: sc && sc.s || undefined, priorita: p === 0 ? 0 : p <= 4 ? 3 : p === 5 ? 2 : 1,
            fatto: v.stato === 'COMPLETED', note: v.note, categoriaId }, true);
        esito.attivita++;
    }
    if (esito.nuovi + esito.aggiornati + esito.eccezioni + esito.attivita)
        Stato.notifica();
    return esito;
}
