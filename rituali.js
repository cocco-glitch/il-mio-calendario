"use strict";
const Rituali = (() => {
    const LUOGHI = [['casa', 'Casa', 'a casa'], ['biblioteca', 'Biblioteca', 'in biblioteca'], ['universita', 'Università', 'all’università'], ['altro', 'Altro', '']];
    const chipDi = (on, t, f, ridisegna) => h('button.chip' + (on ? '.attivo' : ''), { type: 'button', 'aria-pressed': String(on), onclick: () => { f(); ridisegna(); } }, t);
    const ore = (v) => (v === 5 ? '≤5' : v === 9 ? '9+' : String(v)) + ' h';
    const virgola = (x) => x.toFixed(1).replace('.', ',');
    const media = (l) => l.reduce((a, b) => a + b, 0) / l.length;
    function intenzione(ora, dove) {
        const d = (LUOGHI.find(l => l[0] === dove) || ['', '', ''])[2];
        return ora || d ? 'Oggi ' + [ora ? 'alle ' + ora : '', d].filter(Boolean).join(', ') + '.' : '';
    }
    function serie() {
        const attivi = new Set();
        for (const m of Stato.tutti('memoria', true))
            for (const l of m.log || [])
                if (l && l[0])
                    attivi.add(String(l[0]));
        for (const s of Stato.tutti('sessioneora', true))
            if (s.voci.some(v => v.fatto && !v.esclusa && v.tipo !== 'pausa'))
                attivi.add(ymd(new Date(s.inizio)));
        let d = new Date(), n = 0, attesa = [];
        if (!attivi.has(ymd(d)))
            d = piuGiorni(d, -1);
        const usati = new Map();
        for (let i = 0; i < 730; i++, d = piuGiorni(d, -1)) {
            const k = ymd(d), mese = k.slice(0, 7);
            if (attivi.has(k)) {
                n++;
                for (const m of attesa)
                    usati.set(m, (usati.get(m) || 0) + 1);
                attesa = [];
                continue;
            }
            if ((usati.get(mese) || 0) + attesa.filter(m => m === mese).length >= 2)
                break;
            attesa.push(mese);
        }
        return { n, salvati: usati.get(ymd(new Date()).slice(0, 7)) || 0 };
    }
    function rigaSerie() {
        const s = serie();
        return s.n < 2 ? null : h('div.tenue.piccolo.serie-gentile', null, 'Serie: ' + s.n + ' giorni con almeno un ripasso' + (s.salvati ? ' · ' + s.salvati + (s.salvati === 1 ? ' giorno salvato' : ' giorni salvati') + ' questo mese (massimo 2)' : ''));
    }
    const votate = () => Stato.tutti('sessioneora').filter(s => s.chiusa && s.focus);
    function durataConsigliata() {
        const v = votate();
        if (v.length < 20)
            return v.length ? 'Concentrazione votata in ' + v.length + ' sessioni su 20: poi ti dico quale durata ti rende di più.' : '';
        const r = [['25 min', 0, 35], ['50 min', 36, 70], ['90 min', 71, 999]]
            .map(([n, a, b]) => { const l = v.filter(s => s.minuti >= a && s.minuti <= b).map(s => s.focus); return { n, m: l.length >= 3 ? media(l) : -1, c: l.length }; })
            .filter(x => x.m >= 0).sort((a, b) => b.m - a.m);
        return r.length ? 'Ti concentri di più in sessioni da ' + r[0].n + ' (' + virgola(r[0].m) + '/5 su ' + r[0].c + ')' + (r[1] ? ', contro ' + virgola(r[1].m) + ' da ' + r[1].n : '') + '.' : '';
    }
    function consiglioFasce() {
        const v = votate();
        if (new Set(v.map(s => ymd(new Date(s.inizio)))).size < 14)
            return '';
        const r = [['la mattina (6–12)', 6, 12], ['il pomeriggio (12–18)', 12, 18], ['la sera (18–24)', 18, 24]]
            .map(([n, a, b]) => { const l = v.filter(s => { const o = new Date(s.inizio).getHours(); return o >= a && o < b; }).map(s => s.focus); return { n, m: l.length >= 3 ? media(l) : -1 }; })
            .filter(x => x.m >= 0).sort((a, b) => b.m - a.m);
        return r.length > 1 && r[0].m - r[r.length - 1].m >= 0.5 ? 'Dai tuoi dati ti concentri meglio ' + r[0].n + ': ' + virgola(r[0].m) + '/5 contro ' + virgola(r[r.length - 1].m) + ' ' + r[r.length - 1].n.replace(/ \(.*/, '') + '. Mettici il materiale nuovo.' : '';
    }
    function chiediFocus(id) {
        const s = Stato.prendi(id);
        if (!s || s.focus)
            return;
        const f = foglio({ titolo: 'Concentrazione', corpo: h('div.modulo', null, h('p.piccolo', null, 'Quanto eri concentrato in questa sessione? Dopo 20 sessioni votate ti dico quale durata ti rende di più.'), h('div.chips', null, [1, 2, 3, 4, 5].map(v => h('button.chip', { type: 'button', 'aria-label': 'Concentrazione ' + v + ' su 5', onclick: () => {
                    const r = Stato.prendi(id);
                    if (r)
                        Stato.salva({ ...r, focus: v }, true);
                    f.chiudi();
                } }, String(v))))) });
    }
    function fasciaSonno() {
        const l = Stato.tutti('giorno').filter(g => g.sonno && g.data >= ymd(piuGiorni(new Date(), -6))).map(g => g.sonno);
        if (l.length < 5 || typeof PianiAI === 'undefined')
            return null;
        const m = media(l), fascia = m < 6 ? '<6' : m < 7 ? '6-7' : m <= 9 ? '7-9' : '>9', p = PianiAI.profiloSalvato();
        return p && p.oreSonnoMedie !== fascia ? { media: m, fascia } : null;
    }
    function proponiProfilo() {
        const x = fasciaSonno();
        if (!x)
            return;
        const p = PianiAI.profiloSalvato(), t = x.fascia.replace('-', '–').replace('<', 'meno di ').replace('>', 'più di ');
        void chiedi('Negli ultimi 7 giorni hai dormito in media ' + virgola(x.media) + ' h. Aggiorno il profilo del piano a «' + t + ' h»?', [{ testo: 'Aggiorna', valore: 's' }], 'Il piano usa il sonno per decidere quanto è intenso. Puoi cambiarlo quando vuoi dal profilo di studio.').then(r => { if (r) {
            PianiAI.salvaProfilo({ ...p, oreSonnoMedie: x.fascia });
            avviso('Profilo del piano aggiornato.');
        } });
    }
    function apriMattino() {
        const g = Giornata.rec(), domani = ymd(new Date(Date.now() + 864e5)), prossima = new Date();
        let sonno = g.sonno || 0, energia = g.energia || 0, dove = g.dove || '', sposta = '';
        prossima.setMinutes(prossima.getMinutes() < 30 ? 30 : 60, 0, 0);
        const ora = h('input.campo', { type: 'time', value: g.ora || String(prossima.getHours()).padStart(2, '0') + ':' + String(prossima.getMinutes()).padStart(2, '0'), 'aria-label': 'Quando inizi a studiare' });
        const voci = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale && x.p.modo !== 'raffinamento' && !Studio.stepFatto(x.v.k, x.p));
        const corpo = h('div.modulo');
        const disegna = () => {
            svuota(corpo);
            const fasce = consiglioFasce(), ultima = voci[voci.length - 1];
            [rigaSerie(),
                h('div.gruppo-titolo', null, 'Ore di sonno stanotte'),
                h('div.chips', null, [5, 6, 7, 8, 9].map(v => chipDi(v === sonno, ore(v), () => { sonno = v; }, disegna))),
                sonno && sonno < 7 ? h('div.tenue.piccolo', null, 'Sotto le 7 ore la memoria di lavoro rende meno: oggi prima ripassi e quiz brevi, il materiale nuovo nelle ore migliori.') : null,
                h('div.gruppo-titolo', null, 'Energia adesso, da 1 a 5'),
                h('div.chips', null, [1, 2, 3, 4, 5].map(v => chipDi(v === energia, String(v), () => { energia = v; }, disegna))),
                h('div.gruppo-titolo', null, 'Quando e dove studi'),
                h('label.riga-campo-in', null, 'Inizio', ora),
                h('div.chips', null, LUOGHI.map(([k, n]) => chipDi(k === dove, n, () => { dove = dove === k ? '' : k; }, disegna))),
                h('div.tenue.piccolo', null, 'Decidere prima quando e dove rende più probabile cominciare davvero.'),
                fasce ? h('div.tenue.piccolo', null, fasce) : null,
                h('div.gruppo-titolo', null, 'Dal piano oggi'),
                voci.length ? h('div.gruppo', null, voci.map(x => h('div.widget-riga', null, h('span.nome', null, Studio.sigla(x.v.k), h('div.tenue.piccolo', null, x.v.t)), voci.length > 3 && x === ultima ? chipDi(sposta === x.v.k, sposta === x.v.k ? '→ domani' : 'Sposta a domani', () => { sposta = sposta === x.v.k ? '' : x.v.k; }, disegna) : null)))
                    : h('div.tenue.piccolo', null, 'Niente di nuovo dal piano: giornata da ripassi e consolidamento.'),
                voci.length > 3 ? h('div.tenue.piccolo', null, voci.length + ' step in un giorno sono tanti: se l’energia è bassa, sposta l’ultimo a domani.') : null,
            ].forEach(el => { if (el)
                corpo.appendChild(el); });
        };
        disegna();
        foglio({ titolo: 'Inizia la giornata', corpo, etichettaSalva: 'Fatto', salva: () => {
                const x = voci.find(v => v.v.k === sposta);
                if (x)
                    Studio.sposta(x.v.k, domani, x.p.id);
                const frase = intenzione(ora.value, dove);
                Stato.salva(Object.assign(Giornata.rec(), { mattino: true, sonno: sonno || undefined, energia: energia || undefined, ora: ora.value || undefined, dove: dove || undefined, intenzione: frase || undefined }));
                avviso(frase ? frase + ' Buono studio.' : 'Buono studio.', 5000);
                setTimeout(proponiProfilo, 600);
            } });
    }
    function studiateOggi() {
        const g = ymd(Giornata.daChiudere()), ids = new Set();
        for (const s of Stato.tutti('sessioneora'))
            if (ymd(new Date(s.inizio)) === g)
                for (const v of s.voci)
                    if (v.fatto && v.id && trovaScheda(v.id))
                        ids.add(v.id);
        for (const p of Stato.tutti('progresso'))
            if (p.fatta && p.data === g && trovaScheda(p.id.slice(5)))
                ids.add(p.id.slice(5));
        return [...ids].slice(0, 5);
    }
    function segnaSerale() { const g = Giornata.rec(ymd(Giornata.daChiudere())); if (!g.ripassoSerale)
        Stato.salva(Object.assign(g, { ripassoSerale: true })); }
    const idMem = (sk) => 'mem-pag-' + sk;
    function valuta(sk, g) {
        const oggiK = ymd(new Date()), m = Stato.prendi(idMem(sk));
        const t = m && m.ultimo ? Math.max(0, Math.round((daDt(oggiK).getTime() - daDt(m.ultimo).getTime()) / 864e5)) : 0;
        const st = Ripassi.passo(m && m.ultimo ? { d: m.d, s: m.s } : null, g, t), iv = g === 1 ? 1 : Ripassi.intervallo(st.s, Ripassi.ritenzione(oggiK)), d = daDt(oggiK);
        d.setDate(d.getDate() + iv);
        Stato.salva({ id: idMem(sk), type: 'memoria', updatedAt: 0, er: 'pag:' + sk, d: st.d, s: st.s, due: ymd(d), ultimo: oggiK,
            n: (m ? m.n : 0) + 1, lapsi: (m ? m.lapsi : 0) + (m && g === 1 ? 1 : 0), log: ((m && m.log) || []).concat([[oggiK, g]]).slice(-50) }, true);
        return iv;
    }
    function memoria(sk, fatto) {
        const t = trovaScheda(sk);
        if (!t) {
            avviso('Scheda non trovata.');
            return;
        }
        const pp = pagTesto(Studio.intervalli(Studio.pagineSet(t.s.pagine)));
        const campo = h('textarea.campo', { rows: 9, 'aria-label': 'Cosa ricordi delle pagine', placeholder: 'Concetti, legami, formule, esempi: tutto quello che ricordi, anche in disordine.' });
        const passo = h('p.piccolo', { role: 'status' }, 'Libro chiuso. In 3 minuti scrivi tutto ciò che ricordi di ' + pp + '. Il testo non si salva: conta lo sforzo di ricordare.');
        const voti = h('div.bottoni', { hidden: true }, ['Poco', 'Metà', 'Molto', 'Tutto'].map((n, i) => h('button.btn' + (i < 2 ? '.neutro' : ''), { type: 'button', onclick: () => {
                const iv = valuta(sk, i + 1);
                f.chiudi();
                fatto?.();
                avviso('Pagine ' + pp + ': di nuovo ' + (iv <= 1 ? 'domani' : 'tra ' + iv + ' giorni') + '.', 5000);
            } }, n)));
        const confronta = h('button.btn', { type: 'button', onclick: () => {
                if (!campo.value.trim()) {
                    avviso('Scrivi prima quello che ricordi: anche poco va bene.');
                    return;
                }
                confronta.hidden = true;
                passo.textContent = 'Ora riapri ' + pp + ' e confronta: quanto avevi ricordato?';
                voti.hidden = false;
            } }, 'Ho finito: confronta');
        const f = foglio({ titolo: 'A memoria · ' + Studio.etichetta(t.k), corpo: h('div.modulo', null, h('p', null, t.s.titolo + ' · ' + pp), passo, campo, confronta, voti) });
        setTimeout(() => campo.focus(), 50);
    }
    function apriSerale(dopo) {
        const ids = studiateOggi(), fatti = new Set(), corpo = h('div.modulo');
        const t = h('textarea.campo', { rows: 6, 'aria-label': 'Cosa ricordi di oggi', placeholder: 'I punti chiave di oggi, a memoria' });
        const disegna = () => {
            svuota(corpo);
            corpo.append(h('p.piccolo', null, 'A libro chiuso, poco prima di dormire: richiama ciò che hai studiato oggi e il sonno lo consolida. 2–3 minuti a scheda.'));
            if (!ids.length) {
                corpo.append(h('p.tenue.piccolo', null, 'Oggi non risultano schede studiate nell’app: scrivi a memoria i punti chiave, poi controlla sui tuoi materiali.'), t);
                return;
            }
            corpo.append(h('div.gruppo', null, ids.map(id => {
                const x = trovaScheda(id), ok = fatti.has(id);
                return h('button.voce-lista', { type: 'button', disabled: ok, 'aria-label': (ok ? 'Fatto: ' : 'A memoria: ') + x.s.titolo, onclick: () => memoria(id, () => { fatti.add(id); segnaSerale(); disegna(); }) }, h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, (ok ? '✓ ' : '') + x.s.titolo), h('span.voce-sotto', null, x.m)), icona(ok ? 'spunta' : 'matita', 18));
            })));
            if (fatti.size)
                corpo.append(h('div.tenue.piccolo', null, fatti.size + ' di ' + ids.length + ' fatte. Basta anche una sola: conta lo sforzo di ricordare.'));
            const r = rigaSerie();
            if (r)
                corpo.append(r);
        };
        disegna();
        foglio({ titolo: 'Richiamo serale', etichettaSalva: 'Fatto', corpo, salva: () => {
                if (ids.length ? !fatti.size : !t.value.trim()) {
                    avviso(ids.length ? 'Fai almeno una scheda a memoria: basta una.' : 'Scrivi prima qualcosa, anche poco: conta lo sforzo di ricordare.');
                    return false;
                }
                if (!ids.length)
                    segnaSerale();
                avviso('Richiamo serale fatto.', 4000);
                if (dopo)
                    setTimeout(dopo, 0);
            } });
    }
    function chiusura() {
        const gg = Giornata.daChiudere(), k = ymd(gg), g = Giornata.rec(k), domani = ymd(piuGiorni(gg, 1)), ieri = domani === ymd(oggi()), quale = ieri ? 'ieri' : 'oggi', dopo = ieri ? 'oggi' : 'domani';
        const voci = Studio.vociDelGiorno(gg).concat(Studio.vociDelGiorno(daDt(domani)).filter(x => (g.spostati || []).includes(x.v.k)))
            .filter(x => !x.v.speciale && x.p.modo !== 'raffinamento');
        const sposta = new Set(g.spostati || []);
        let focus = g.focus || 0, sonno = g.sonno || 0, serale = !!g.ripassoSerale, fg;
        const corpo = h('div.modulo');
        const chip = (val, att, testo, set) => h('button.chip' + (val === att ? '.attivo' : ''), { onclick: () => { set(val); disegnaC(); } }, testo);
        const disegnaC = () => {
            svuota(corpo);
            const righe = voci.map(x => {
                const fatto = Studio.stepFatto(x.v.k, x.p), n = Studio.trovaSotto(x.v.k) ? Studio.numeri(Studio.schedeDi(Studio.trovaSotto(x.v.k).sub)) : null;
                return h('div.widget-riga', null, h('span.nome', null, (fatto ? '✓ ' : '') + Studio.sigla(x.v.k), h('div.tenue.piccolo', null, n ? n.Pf + '/' + n.P + ' prioritarie' : x.v.t)), fatto ? h('span.tenue.piccolo', null, 'fatto') : h('button.chip' + (sposta.has(x.v.k) ? '.attivo' : ''), { onclick: () => { sposta.has(x.v.k) ? sposta.delete(x.v.k) : sposta.add(x.v.k); disegnaC(); } }, sposta.has(x.v.k) ? '→ ' + dopo : 'Sposta a ' + dopo));
            });
            [
                h('div.gruppo-titolo', null, 'Step di ' + quale),
                voci.length ? h('div.gruppo', null, righe) : h('div.tenue.piccolo', null, 'Nessuno step del piano ' + quale + '.'),
                voci.some(x => !Studio.stepFatto(x.v.k, x.p)) ? h('div.tenue.piccolo', null, voci.some(x => !Studio.stepFatto(x.v.k, x.p) && Ripianifica.giorniUtili(domani, x.p).length)
                    ? 'Se non lo sposti resta «in ritardo» e potrai ripianificarlo dopo.'
                    : 'Se non lo sposti resta «in ritardo»: prima della chiusura del piano non restano giorni liberi per ripianificarlo.') : null,
                h('div.gruppo-titolo', null, 'Ripasso prima di dormire'),
                h('div.widget-riga', null, h('span.nome', null, '10–15 min di richiamo a memoria di ciò che hai studiato ' + quale, h('div.tenue.piccolo', null, 'Senza libro: scrivi o ripeti a voce i punti chiave, poi controlla. Il sonno fissa ciò che hai appena richiamato.')), h('label.interruttore', null, h('input', { type: 'checkbox', 'aria-label': 'Ripasso prima di dormire', checked: serale, onchange: (e) => { serale = e.target.checked; } }), h('span'))),
                serale ? null : h('div.bottoni', null, h('button.btn-testo', { type: 'button', onclick: () => apriSerale(() => { serale = true; if (corpo.isConnected)
                        disegnaC(); }) }, 'Fallo adesso a libro chiuso')),
                h('div.gruppo-titolo', null, 'Concentrazione di ' + quale),
                h('div.chips', null, [1, 2, 3, 4, 5].map(v => chip(v, focus, ['😵', '😕', '😐', '🙂', '🔥'][v - 1] + ' ' + v, x => { focus = x; }))),
                h('div.gruppo-titolo', null, 'Ore di sonno la notte ' + (ieri ? 'prima' : 'scorsa')),
                h('div.chips', null, [5, 6, 7, 8, 9].map(v => chip(v, sonno, ore(v), x => { sonno = x; }))),
                g.mattino && g.sonno ? h('div.tenue.piccolo', null, 'Già segnato stamattina: cambialo solo se serve.') : null,
                rigaSerie(),
            ].forEach(el => { if (el)
                corpo.appendChild(el); });
        };
        disegnaC();
        fg = foglio({ titolo: new Date().getHours() < 5 ? 'Chiudi ' + fmt(gg, { weekday: 'long', day: 'numeric' }) : 'Chiudi la giornata', corpo, etichettaSalva: 'Fatto', salva: () => {
                for (const x of voci) {
                    const pid = x.p.id;
                    if (sposta.has(x.v.k) && !Studio.stepFatto(x.v.k, x.p))
                        Studio.sposta(x.v.k, domani, pid);
                    else if ((g.spostati || []).includes(x.v.k) && !sposta.has(x.v.k))
                        Studio.sposta(x.v.k, null, pid);
                }
                Stato.salva(Object.assign(Giornata.rec(k), { chiuso: true, focus: focus || undefined, sonno: sonno || undefined, ripassoSerale: serale, spostati: Array.from(sposta) }));
                const dom = Studio.vociDelGiorno(daDt(domani)).map(x => x.v.speciale ? x.v.t : Studio.etichetta(x.v.k));
                avviso('Buonanotte. ' + maiuscola(dopo) + ': ' + (dom.length ? dom.join(' + ') : 'niente dal piano') + '.', 7000);
                setTimeout(proponiProfilo, 600);
            } });
        void fg;
    }
    return { intenzione, serie, rigaSerie, durataConsigliata, consiglioFasce, chiediFocus, fasciaSonno, apriMattino, studiateOggi, apriSerale, chiusura, memoria, valuta };
})();
