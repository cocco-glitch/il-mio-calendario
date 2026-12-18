"use strict";
const AdattaPiano = (() => {
    const GIORNI = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'];
    const voci = (p) => p.giorni.flatMap(g => g.voci.map(v => ({ v, g })));
    function minutiPerVoce() {
        const m = new Map(), timer = new Set();
        for (const s of Stato.tutti('sessione'))
            if (!s.deleted && s.k) {
                m.set(s.k, (m.get(s.k) || 0) + (+s.minuti || 0));
                timer.add(s.k + '|' + s.data);
            }
        if (typeof Uso !== 'undefined')
            Uso.perVoce(timer).forEach((x, k) => m.set(k, (m.get(k) || 0) + x));
        return m;
    }
    const usoPronto = () => caricaChunk('uso.js', () => typeof Uso !== 'undefined').catch(() => undefined);
    const dataFatta = (k, d) => { const x = Studio.prog('step-' + k); return x && x.data || d; };
    function stato(p, reali = minutiPerVoce()) {
        let prev = 0, real = 0;
        const tutte = voci(p).filter(x => !x.v.speciale && x.v.uid && x.v.min);
        for (const { v } of tutte) {
            const r = reali.get(v.k) || 0;
            if (r && !v.isRipassoFSRS && Studio.stepFatto(v.k, p)) {
                prev += v.min;
                real += r;
            }
        }
        const ritmo = prev >= 60 ? Math.round(Math.min(1.6, Math.max(0.6, real / prev)) * 100) / 100 : 1;
        const grup = new Map(), fatti = {};
        for (const { v, g } of tutte) {
            const fatta = Studio.stepFatto(v.k, p);
            if (v.isRipassoFSRS) {
                const n = /~R(\d+)$/.exec(v.k);
                if (n && fatta)
                    fatti[v.uid + '~R' + n[1]] = { data: dataFatta(v.k, g.data), quota: 1 };
                continue;
            }
            const c = v.uid + '~L' + (v.livelloCognitivo || 1), x = grup.get(c) || { tot: 0, fatto: 0, data: '' };
            x.tot += v.min;
            x.fatto += fatta ? v.min : Math.min(0.9 * v.min, (reali.get(v.k) || 0) / ritmo);
            if (fatta) {
                const d = dataFatta(v.k, g.data);
                if (d > x.data)
                    x.data = d;
            }
            grup.set(c, x);
        }
        grup.forEach((x, c) => { if (x.fatto > 0)
            fatti[c] = { data: x.data || ymd(new Date()), quota: Math.round(x.fatto / x.tot * 100) / 100 }; });
        return { fatti, ritmo, misurati: prev };
    }
    async function ricalcola(p, v0, dl) {
        await Promise.all([Studio.pronto(), usoPronto()]);
        const oggiV = ymd(new Date()), dlo = dl && p.deload, oggi = dlo ? dlo.fino : oggiV, s = stato(p), rev = (p.rev || 0) + 1, vb = v0 || p.vincoliAI;
        if (dlo)
            for (const { v, g } of voci(p))
                if (v.isRipassoFSRS && g.data >= oggiV && g.data < oggi)
                    s.fatti[v.uid + '~' + (/R\d+$/.exec(v.k) || [''])[0]] = { data: g.data, quota: 1 };
        const v = vb.livelloIntensita ? { ...vb, profiloBio: PianiAI.profiloSalvato() || vb.profiloBio, livelloIntensita: v0 ? vb.livelloIntensita : Pianificatore.livelloEffettivo(p, oggi) } : vb;
        const tutte = (p.unita || []).concat(p.unitaFuori || []), unita = tutte.map(u => ({ ...u, minutiBase: Math.round(u.minutiBase * s.ritmo) }));
        const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita, pid: p.id, titolo: p.titolo }), fatti: s.fatti, rev, ...(dlo ? { oggi, adesso: undefined } : {}) });
        if (dl && !dl.vivo())
            return false;
        const gm = oggi.slice(8, 10) + '/' + oggi.slice(5, 7);
        if (!r.piano)
            return caricaChunk('piano-crea.js', () => typeof PianoCrea !== 'undefined').then(() => PianoCrea.critico(r, dlo ? gm : '', g => { vb.gradino = g; return ricalcola(p, v0); }, v0 ? undefined : () => modifica(p)));
        const n = r.piano;
        n.unita = n.gradino ? tutte.filter(u => n.unita.some(x => x.uid === u.uid)) : p.unita;
        n.rev = rev;
        if (n.unitaFuori)
            n.unitaFuori = tutte.filter(u => !n.unita.includes(u));
        n.vincoliAI = { ...vb, profiloBio: v.profiloBio, taglio: n.vincoliAI.taglio };
        if (s.ritmo !== 1)
            n.ritmo = s.ritmo;
        conAvvisi(n);
        if (p.deload && !v0)
            n.deload = p.deload;
        if (p.avvisiCopertura)
            n.avvisiCopertura = p.avvisiCopertura;
        if (p.programma)
            n.programma = p.programma;
        for (const g of p.giorni) {
            if (dlo && g.data >= oggiV && g.data < oggi) {
                n.giorni.push(g);
                continue;
            }
            if (g.data > oggiV)
                continue;
            const fatte = g.voci.filter(x => !x.speciale && Studio.stepFatto(x.k, p));
            if (!fatte.length)
                continue;
            const d = n.giorni.find(x => x.data === g.data);
            if (d)
                d.voci = fatte.concat(d.voci.filter(x => !fatte.some(y => y.k === x.k)));
            else
                n.giorni.push({ data: g.data, voci: fatte });
        }
        n.giorni.sort((a, b) => a.data < b.data ? -1 : 1);
        n.giorniTeoria = n.giorni.length;
        PianiAI.salvaPiano(n);
        avviso(dlo ? '🛌 Circuit breaker: ' + dlo.motivo + '. Per 48 h livello ' + dlo.livelloRidotto + ': solo ripasso FSRS leggero + Wakeful Rest; il resto ripianificato dal ' + gm + '.' : '↻ Piano ricalcolato da oggi' + (s.ritmo !== 1 ? ' · ritmo ×' + s.ritmo + ' (' + s.misurati + ' min misurati)' : '') + ' (' + n.statoFattibilita + ', 0 token).', 7000);
        if (typeof disegna === 'function')
            disegna();
        return true;
    }
    const PERS = 4, PERS_VOCE = ['4', '4 · Personalizzata'];
    function configPer(livello, ore) {
        if (+livello !== PERS)
            return Pianificatore.configLivello(livello);
        const o = Math.min(14, Math.max(0.5, Math.round((+ore || 3) * 2) / 2)), M = Pianificatore.MATRICE_LIVELLI;
        return { ...(M.find(c => o <= c.oreRealiMax) || M[2]), nome: 'Personalizzata', oreRealiMin: o, oreRealiMax: o };
    }
    function guardia(livello, ore, profilo) {
        if (+livello !== PERS)
            return Pianificatore.applicaGuardRailBiologici(livello, profilo);
        const c = configPer(PERS, ore), g = Pianificatore.applicaGuardRailBiologici(c.livello, profilo, true);
        if (Pianificatore.normalizzaProfilo(profilo).oreSonnoMedie === '<6')
            g.avvisi.push('Sotto le 6 ore di sonno la memoria per le cose nuove peggiora: il consiglio è dormirne almeno 7. Hai scelto tu: il piano usa le tue ore.');
        if (c.oreRealiMax > 7)
            g.avvisi.push('Oltre 7 ore al giorno le prove dicono che la resa per ora cala: il piano usa comunque le tue ore.');
        return g;
    }
    function conAvvisi(n) {
        const v = n.vincoliAI;
        if (!v.personalizzata)
            return;
        const a = guardia(PERS, v.maxOreGiorno, v.profiloBio).avvisi;
        n.avvisiBio = a.length ? a : undefined;
    }
    function livelloPerOre(liv, ore) {
        while (liv < 3 && ore > Pianificatore.configLivello(liv).oreRealiMax)
            liv++;
        return liv;
    }
    function modifica(p) {
        const v0 = p.vincoliAI, f0 = v0.finestreSettimanali[0] || { giornoSettimana: 1, oraInizio: '15:00', oraFine: '19:00' };
        const ore = h('input', { type: 'number', min: '0.5', max: v0.personalizzata ? '14' : '10', step: '0.5', value: String(v0.maxOreGiorno), inputMode: 'decimal', 'aria-label': 'Ore massime al giorno' });
        const liv = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (fino a ' + c.oreRealiMax + ' h)']).concat([PERS_VOCE]), v0.personalizzata ? '4' : String(Pianificatore.configLivello(p.livelloIntensita || v0.livelloIntensita || 2).livello));
        liv.setAttribute('aria-label', 'Intensità');
        const nota = h('div.tenue.piccolo'), pers = () => +liv.value === PERS;
        const allinea = () => {
            if (pers()) {
                nota.textContent = guardia(PERS, parseFloat(ore.value), prof()).avvisi.join(' ');
                return;
            }
            const l = livelloPerOre(+liv.value, parseFloat(ore.value) || 0);
            if (l !== +liv.value) {
                liv.value = String(l);
                nota.textContent = 'Per ' + ore.value + ' h al giorno serve il livello ' + l + '.';
            }
            else
                nota.textContent = '';
        };
        ore.oninput = allinea;
        liv.onchange = () => { ore.max = pers() ? '14' : '10'; const c = configPer(+liv.value, parseFloat(ore.value)).oreRealiMax; if ((parseFloat(ore.value) || 0) > c)
            ore.value = String(c); nota.textContent = ''; allinea(); };
        const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => h('input', { type: 'checkbox', value: g, checked: v0.finestreSettimanali.some(f => f.giornoSettimana === g) }));
        const da = h('input', { type: 'time', value: f0.oraInizio, 'aria-label': 'Dalle' }), a = h('input', { type: 'time', value: f0.oraFine, 'aria-label': 'Alle' });
        const data = h('input', { type: 'date', value: v0.dataTarget, min: ymd(new Date()), 'aria-label': 'Data obiettivo' });
        const sera = PianiAI.sceltaSera(a, !!v0.limiteSera);
        let inCorso = false;
        const rigaProf = h('div.prof-riga'), prof = () => PianiAI.profiloSalvato() || v0.profiloBio;
        const disegnaProf = () => {
            svuota(rigaProf);
            rigaProf.append(h('span.prof-riga-testo', null, h('b', null, 'Profilo: '), Pianificatore.descriviProfilo(Pianificatore.normalizzaProfilo(prof()))), h('button.btn-testo', { type: 'button', onclick: () => void PianiAI.chiediProfilo().then(disegnaProf) }, 'Modifica'));
        };
        disegnaProf();
        allinea();
        const sh = foglio({ titolo: '⚙ Ore e livello', etichettaSalva: 'Ricalcola',
            corpo: h('div.modulo', null, h('div.gruppo', null, riga('Ore max/giorno', ore), riga('Intensità', liv), nota, rigaProf), h('div.gruppo', null, riga('Giorni', h('span', null, ...giorni.map(c => h('label', { style: { marginRight: '6px' } }, c, GIORNI[+c.value])))), riga('Dalle', da), riga('Alle', a), sera.el, riga('Data obiettivo', data)), h('div.tenue.piccolo', null, 'Si ripianifica da oggi solo ciò che manca; le voci già fatte restano dove sono.')),
            salva: () => {
                if (inCorso)
                    return false;
                const g = giorni.filter(c => c.checked);
                if (!g.length || !data.value) {
                    avviso('Scegli almeno un giorno e la data.');
                    return false;
                }
                const ps = pers(), oreN = ps ? configPer(PERS, parseFloat(ore.value) || v0.maxOreGiorno).oreRealiMax : Math.min(10, Math.max(0.5, parseFloat(ore.value) || v0.maxOreGiorno));
                const gr = guardia(ps ? PERS : livelloPerOre(+liv.value, oreN), oreN, prof()), cap = configPer(ps ? PERS : gr.livello, oreN).oreRealiMax;
                if (oreN > cap)
                    avviso('🛡 Ore ridotte a ' + cap + ' h: tetto del livello ' + gr.livello + '. Per tenerle scegli «4 · Personalizzata». ' + gr.avvisi.join(' '), 8000);
                const v = { ...v0, maxOreGiorno: Math.min(oreN, cap), livelloIntensita: gr.livello, personalizzata: ps || undefined, dataTarget: data.value,
                    finestreSettimanali: g.map(c => ({ giornoSettimana: +c.value, oraInizio: da.value || '15:00', oraFine: a.value || '19:00' })), limiteSera: sera.limite() };
                inCorso = true;
                void ricalcola(p, v).then(ok => { if (ok)
                    sh.chiudi(); }).finally(() => { inCorso = false; });
                return false;
            } });
    }
    async function dopoTimer(k, minuti, lez) {
        await usoPronto();
        const p = Studio.pkPiani().find(x => PianiAI.eAI(x) && x.giorni.some(g => g.voci.some(v => v.k === k)));
        const v = p && voci(p).map(x => x.v).find(x => x.k === k);
        if (!p || !v || v.speciale)
            return;
        const campo = h('input', { type: 'number', min: '1', max: '600', value: String(minuti), inputMode: 'numeric', 'aria-label': 'Minuti studiati' });
        const chiudiCon = (finita) => {
            const m = Math.round(parseFloat(campo.value) || 0);
            const s = Stato.tutti('sessione').filter(x => !x.deleted && x.k === k).sort((x, y) => x.inizio < y.inizio ? 1 : -1)[0];
            if (lez) {
                if (m > 0 && m !== minuti) {
                    const d = new Date();
                    Stato.salva({ id: 'ses-' + uid(), type: 'sessione', updatedAt: 0, data: ymd(d), inizio: dtStr(d), minuti: m, k, titolo: v.t });
                }
            }
            else if (s && m > 0 && m !== s.minuti) {
                s.minuti = m;
                Stato.salva(s);
            }
            if (finita)
                Studio.segnaStepAMano(k, p, true);
            sh.chiudi();
            const prima = p.ritmo || 1, st = stato(p), cambia = Math.abs(st.ritmo - prima) >= 0.1;
            if (!finita || cambia)
                void chiedi('Ripianificare le prossime sessioni?', [{ testo: '↻ Ricalcola', valore: 'si' }], (finita ? '' : 'Il resto di «' + v.t + '» passa alle prossime sessioni. ') + (cambia ? 'Il tuo ritmo è ×' + st.ritmo + ' rispetto alle stime: le prossime durate si adattano.' : ''))
                    .then(r => { if (r === 'si')
                    void ricalcola(p); });
            else if (typeof disegna === 'function')
                disegna();
        };
        const sh = foglio({ titolo: 'Fine sessione', corpo: h('div.modulo', null, h('p', null, v.t), h('div.tenue.piccolo', null, 'Previsti ' + v.min + ' min. ' + (lez ? 'Minuti attivi di oggi nella lezione: correggili se non tornano.' : 'Correggi i minuti se il timer non torna.')), riga('Minuti studiati', campo), h('div.bottoni', null, h('button.btn', { onclick: () => chiudiCon(true) }, '✓ Finita'), h('button.btn.neutro', { onclick: () => chiudiCon(false) }, 'Non ancora'))) });
    }
    const copertura = (p) => { void chiedi('Copertura del piano', [{ testo: 'Ho capito', valore: 'ok' }], (p.avvisiCopertura || []).join('\n')); };
    function programma(p) {
        const g = p.programma;
        if (!g)
            return;
        void chiedi('Programma d’esame', [{ testo: 'Ho capito', valore: 'ok' }], 'In programma: ' + g.tenute.length + ' unità.'
            + (g.escluse.length ? '\nFuori programma (non pianificate): ' + g.escluse.join(' · ') : '')
            + (g.nonTrovati.length ? '\nArgomenti senza voce nell’indice (da studiare a parte): ' + g.nonTrovati.join(' · ') : ''));
    }
    async function elimina(p) {
        if (await chiedi('Eliminare «' + p.titolo + '»?', [{ testo: 'Elimina il piano', valore: 'si', pericolo: true }], 'Le schede fatte e i punteggi restano: sparisce solo questo piano intelligente.') === 'si') {
            Stato.elimina('pk-' + p.id);
            disegna();
        }
    }
    return { stato, minuti: () => usoPronto().then(minutiPerVoce), ricalcola, modifica, dopoTimer, livelloPerOre, copertura, programma, elimina, configPer, guardia, conAvvisi, PERS_VOCE };
})();
