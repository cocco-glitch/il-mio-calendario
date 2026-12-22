"use strict";
const AdattaPiano = (() => {
    const voci = (p) => p.giorni.flatMap(g => g.voci.map(v => ({ v, g })));
    const base = (k) => k.replace(/\.r\d+$/, '');
    function minutiPerVoce() {
        const m = new Map(), timer = new Set();
        for (const s of Stato.tutti('sessione'))
            if (!s.deleted && s.k) {
                m.set(s.k, (m.get(s.k) || 0) + (+s.minuti || 0));
                timer.add(base(s.k) + '|' + s.data);
            }
        if (typeof Uso !== 'undefined')
            Uso.perVoce(timer).forEach((x, k) => m.set(k, (m.get(k) || 0) + x));
        return m;
    }
    const usoPronto = () => caricaChunk('uso.js', () => typeof Uso !== 'undefined').catch(() => undefined);
    const dataFatta = (k, d) => { return Studio.prog('step-' + k)?.data || d; };
    function stato(p, reali = minutiPerVoce()) {
        let prev = 0, real = 0;
        const fatti = {}, tutte = voci(p).filter(x => !x.v.speciale && !x.v.isRipassoFSRS && x.v.uid && x.v.min), finita = (v) => Studio.stepFatto(v.k, p), intera = (v) => (v.intero || [v.min])[0];
        const di = new Map(), min = new Map();
        for (const { v } of tutte) {
            const b = '=' + base(v.k), o = di.get(b);
            di.set(v.k, v);
            if (!o || finita(o))
                di.set(b, v);
        }
        reali.forEach((x, k) => { const v = di.get(k) || di.get('=' + base(k)) || base(k); min.set(v, (min.get(v) || 0) + x); });
        for (const { v } of tutte) {
            const r = min.get(v);
            if (r && finita(v)) {
                prev += intera(v);
                real += r;
            }
        }
        const ritmo = prev >= 60 ? Math.round(Math.min(1.6, Math.max(0.6, real / prev)) * 100) / 100 : 1;
        const grup = new Map();
        for (const { v, g } of voci(p))
            if (v.isRipassoFSRS && finita(v))
                fatti[v.k.split('~').slice(2).join('~')] = { data: dataFatta(v.k, g.data), quota: 1 };
        for (const { v, g } of tutte) {
            const fatta = finita(v);
            const c = v.uid + '~L' + (v.livelloCognitivo || 1), x = grup.get(c) || { tot: 0, fatto: 0, data: '' }, m = intera(v);
            if (v.intero)
                x.tot = (x.m = m) * v.intero[1];
            else
                x.tot += m;
            if (!fatta)
                x.apre = true;
            x.fatto += fatta ? m : Math.min(0.9 * m, (min.get(v) || 0) / ritmo);
            if (fatta) {
                const d = dataFatta(v.k, g.data);
                if (d > x.data)
                    x.data = d;
            }
            grup.set(c, x);
        }
        min.forEach((r, k) => {
            const [, pid, u, l] = String(k).split('~'), x = l && 'ai-' + pid === p.id && grup.get(u + '~' + l.replace(/-\d+$/, ''));
            if (x && x.m)
                x.fatto += Math.min(0.9 * x.m, r / ritmo);
        });
        grup.forEach((x, c) => { if (x.fatto > 0)
            fatti[c] = { data: x.data || ymd(new Date()), quota: x.apre ? Math.round(x.fatto / x.tot * 100) / 100 : 1 }; });
        return { fatti, ritmo, misurati: prev };
    }
    async function ricalcola(p, v0, dl) {
        await Promise.all([Studio.pronto(), usoPronto()]);
        const oggiV = ymd(new Date()), dlo = dl && p.deload, oggi = dlo ? dlo.fino : oggiV, s = stato(p), rev = (p.rev || 0) + 1, vb = v0 || p.vincoliAI;
        if (dlo)
            for (const { v, g } of voci(p))
                if (v.isRipassoFSRS && g.data >= oggiV && g.data < oggi)
                    s.fatti[v.k.split('~').slice(2).join('~')] = { data: g.data, quota: 1 };
        const v = PianiAI.gruppoVivo(vb.livelloIntensita ? { ...vb, profiloBio: PianiAI.profiloSalvato() || vb.profiloBio, livelloIntensita: v0 ? vb.livelloIntensita : Pianificatore.livelloEffettivo(p, oggi) } : vb, p.id);
        const tutte = (p.unita || []).concat(p.unitaFuori || []), unita = tutte.map(u => ({ ...u, minutiBase: Math.round(u.minutiBase * s.ritmo) }));
        const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita, pid: p.id, titolo: PianiAI.titoloPerData(p.titolo, p.vincoliAI?.dataTarget || '', vb?.dataTarget || '') }), fatti: s.fatti, rev, ...(dlo ? { oggi, adesso: undefined } : {}) });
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
        n.vincoliAI = { ...vb, profiloBio: v.profiloBio, quota: v.quota, gruppo: v.gruppo, taglio: n.vincoliAI.taglio };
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
        PianiAI.salvaPiano(n, !!dl);
        avviso(dlo ? '🛌 ' + dlo.motivo + '. Per 48 h livello ' + dlo.livelloRidotto + ': ripassi leggeri e riposo a occhi chiusi; il resto riparte dal ' + gm + '.' : '↻ Piano ricalcolato da oggi' + (s.ritmo !== 1 ? ' · ritmo ×' + s.ritmo + ' (' + s.misurati + ' min misurati)' : '') + ' (' + n.statoFattibilita + ').', 7000);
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
        const ord = PianiAI.ordine(p);
        const sh = foglio({ titolo: '↻ Ricalcola', etichettaSalva: 'Ricalcola',
            corpo: h('div.modulo', null, h('div.gruppo', null, ord.el, riga('Ore max/giorno', ore), nota), h('div.gruppo', null, riga('Giorni', h('span', null, ...giorni.map((c, i) => h('label', { style: { marginRight: '6px' } }, c, maiuscola(GIORNI_BREVI[i]))))), riga('Dalle', da), riga('Alle', a), sera.el, riga('Data obiettivo', data)), h('details.pai-indice', null, h('summary', null, 'Avanzate · intensità e profilo'), riga('Intensità', liv), rigaProf)),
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
                const giorniFinale = data.value === v0.dataTarget ? v0.giorniFinale : Pianificatore.giorniFinaleDi(ymd(new Date()), data.value);
                const v = { ...v0, maxOreGiorno: Math.min(oreN, cap), livelloIntensita: gr.livello, personalizzata: ps || undefined, dataTarget: data.value, giorniFinale,
                    finestreSettimanali: g.map(c => ({ giornoSettimana: +c.value, oraInizio: da.value || '15:00', oraFine: a.value || '19:00' })), limiteSera: sera.limite(), logica: ord.s.value };
                inCorso = true;
                void ord.prima()
                    .then(() => ricalcola(p, v)).then(ok => { if (ok)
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
            else
                disegna();
        };
        const sh = foglio({ titolo: 'Fine sessione', corpo: h('div.modulo', null, h('p', null, v.t), h('div.tenue.piccolo', null, 'Previsti ' + v.min + ' min. ' + (lez ? 'Sotto, i minuti attivi di oggi nella lezione. ' : '') + 'Correggi i minuti se non tornano.'), riga('Minuti studiati', campo), h('div.bottoni', null, h('button.btn', { onclick: () => chiudiCon(true) }, '✓ Finita'), h('button.btn.neutro', { onclick: () => chiudiCon(false) }, 'Non ancora'))) });
    }
    const elimina = (p) => MazziPiani.eliminaPiano(p, disegna);
    return { stato, minuti: () => usoPronto().then(minutiPerVoce), ricalcola, modifica, dopoTimer, elimina, configPer, guardia, conAvvisi, PERS_VOCE };
})();
