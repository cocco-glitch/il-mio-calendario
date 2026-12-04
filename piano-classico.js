"use strict";
const PianoClassico = (() => {
    function estraiCapitoli(testo) {
        const out = [];
        for (const r0 of String(testo || '').split(/\r?\n/)) {
            const r = r0.replace(/\s+/g, ' ').trim();
            if (r.length < 3 || r.length > 160)
                continue;
            if (/^(indice|sommario|contents|index)$/i.test(r))
                continue;
            const m = /^(?:(?:cap(?:itolo)?|chapter|unit[àa]|modulo|lezione|parte)\.?\s*)?(\d{1,2}(?:\.\d{1,2}){0,2}|[IVXLC]{1,6})[.)]?\s*[-–—:]?\s+(.+?)(?:\s*\.{2,}\s*|\s+)?(\d{1,4})?$/i.exec(r);
            if (m && m[2] && /[a-zà-ü]/i.test(m[2])) {
                out.push({ num: m[1], titolo: m[2].replace(/[\s.·…_-]+$/, '').trim(), pagina: m[3] ? parseInt(m[3], 10) : undefined, ore: 0 });
                continue;
            }
            const p = /^([A-Za-zÀ-ÿ][^\d]{2,}?)(?:\s*\.{2,}\s*|\s+)(\d{1,4})$/.exec(r);
            if (p)
                out.push({ num: String(out.length + 1), titolo: p[1].replace(/[\s.·…_-]+$/, '').trim(), pagina: parseInt(p[2], 10), ore: 0 });
        }
        const foglie = out.filter((c, i) => !(out[i + 1] && out[i + 1].num.startsWith(c.num + '.')));
        foglie.forEach((c, i) => {
            const succ = foglie.slice(i + 1).find(x => x.pagina != null), pp = c.pagina != null && succ && succ.pagina > c.pagina ? succ.pagina - c.pagina : 0;
            c.ore = pp ? Math.max(0.5, Math.min(6, Math.round(pp / 8 * 2) / 2)) : 1.5;
        });
        return foglie;
    }
    function distribuisci(cap, inizio, esame, oreGiorno, maxArg = 4) {
        const avvisi = [];
        const g0 = daYmd(inizio), gE = daYmd(esame);
        const giorni = Math.round((gE.getTime() - g0.getTime()) / 864e5);
        if (giorni < 1)
            return { capitoli: cap, avvisi: ['La data dell\'esame deve essere dopo oggi.'] };
        const ripasso = giorni >= 7 ? Math.max(1, Math.floor(giorni * 0.15)) : 0, utili = Math.max(1, giorni - ripasso);
        const tot = cap.reduce((s, c) => s + c.ore, 0), capienza = utili * oreGiorno;
        const fatt = tot > capienza ? capienza / tot : 1;
        if (fatt < 1)
            avvisi.push('Il programma (' + Math.round(tot) + ' h) supera il tempo disponibile (' + Math.round(capienza) + ' h): ritmo compresso, valuta più ore al giorno.');
        let g = 0, usate = 0, n = 0;
        for (const c of cap) {
            const o = c.ore * fatt;
            if (n && (usate + o > oreGiorno + 1e-9 || n >= maxArg) && g < utili - 1) {
                g++;
                usate = 0;
                n = 0;
            }
            c.data = ymd(piuGiorni(g0, g));
            usate += o;
            n++;
            if (usate >= oreGiorno - 1e-9 && g < utili - 1) {
                g++;
                usate = 0;
                n = 0;
            }
        }
        if (ripasso)
            avvisi.push('Ultimi ' + ripasso + (ripasso === 1 ? ' giorno lasciato' : ' giorni lasciati') + ' al ripasso.');
        return { capitoli: cap, avvisi };
    }
    function creaPiano(o) {
        const cap = estraiCapitoli(o.testo);
        if (!cap.length)
            throw new Error('Non trovo capitoli nell\'indice: una riga per capitolo, es. «1.2 Titolo .... 34».');
        const d = distribuisci(cap, o.inizio || ymd(new Date()), o.esame, Math.max(0.5, o.oreGiorno || 2));
        const nome = o.nome.trim() || 'Nuova materia';
        const esiste = Studio.pkStep().find(p => p.proprio && p.titolo.trim().toLowerCase() === nome.toLowerCase() && p.materie.length === 1);
        const codice = esiste ? esiste.materie[0].m : nuovoCodice(nome);
        const arch = o.archetipo || Dominio.indovinaArchetipo(nome) || 'scienze_sperimentali';
        Stato.salva({ id: 'mat-' + codice, type: 'materia', updatedAt: 0, codice, nome, colore: coloreMateria(codice), archetipo: arch }, true);
        const mat = { m: codice, nome, libro: '', sottostep: d.capitoli.map((c, i) => {
                const n = '1.' + (i + 1);
                return { k: codice + n, n, titolo: c.titolo, posizione: c.pagina != null ? 'p. ' + c.pagina : '', data: c.data, microstep: [{ n: n + '.1', schede: [] }] };
            }) };
        const pk = { tipo: 'step', id: esiste ? esiste.id : 'corso-' + uid().slice(0, 8), step: esiste ? esiste.step : 1000 + Studio.pkStep().filter(p => p.proprio).length, titolo: nome, aggiornato: ymd(new Date()), proprio: true,
            descrizione: 'Piano creato dall\'indice del libro (' + d.capitoli.length + ' argomenti, esame il ' + o.esame + ').', risorse: { libri: {}, quiz: {} }, materie: [mat] };
        pk.imc = { archetipo: arch };
        salvaPacchetto(pk);
        const esameVecchio = Stato.tutti('esame').find(e => e.nome === 'Esame di ' + nome);
        if (esameVecchio) {
            esameVecchio.data = o.esame;
            Stato.salva(esameVecchio);
        }
        else
            Stato.salva({ id: 'esame-' + uid().slice(0, 8), type: 'esame', updatedAt: 0, nome: 'Esame di ' + nome, data: o.esame });
        return { pk, capitoli: d.capitoli, avvisi: d.avvisi };
    }
    return { estraiCapitoli, distribuisci, creaPiano };
})();
