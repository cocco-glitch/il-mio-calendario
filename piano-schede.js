"use strict";
const PianoSchede = (() => {
    const dopo = (k, n = 1) => ymd(piuGiorni(daDt(k), n));
    function monta(c, gen) {
        const oggiK = ymd(new Date()), esami = Stato.tutti('esame').filter(e => e.data > oggiK).sort((a, b) => a.data < b.data ? -1 : 1);
        const cat = Generatore.catalogo(), due = esami.length >= 2;
        const o = {
            titolo: '', esame: due ? esami[1].data : esami.length ? esami[0].data : dopo(oggiK, 30), inizio: dopo(due ? esami[0].data : oggiK),
            modo: due ? 'raffinamento' : 'teoria', argomenti: cat.map(x => x.k), deboliPrima: true, giorniSett: [0, 1, 2, 3, 4, 5, 6], ore: 6, minArg: due ? 100 : 120,
            riservaOgni: 7, simulazioni: due ? 3 : 2, finale: 7, riposo: true, secondoGiro: true, ...(gen?.base || {})
        };
        const nomeAuto = () => { const e = esami.find(x => x.data === o.esame); return e ? (o.modo === 'raffinamento' ? 'Raffinamento verso ' : 'Piano per ') + e.nome : 'Nuovo piano'; };
        let nomeMio = !!o.titolo, attiva = false, timer = 0;
        const leggi = () => [c.data.value, c.ore.value, c.giorni.map(g => g.checked)], uguali = (a, b) => JSON.stringify(a) === JSON.stringify(b);
        const metti = ([d, n, g]) => { c.data.value = d; c.ore.value = n; c.giorni.forEach((x, i) => { x.checked = g[i]; }); c.data.dispatchEvent(new Event('input')); };
        let miei = [o.esame, String(o.ore), c.giorni.map(x => o.giorniSett.includes(+x.dataset.g))], altri = leggi();
        const raccogli = () => {
            const g = c.giorni.filter(x => x.checked).map(x => +x.dataset.g);
            o.esame = c.data.value;
            o.ore = parseFloat(c.ore.value) || o.ore;
            if (!uguali([...g].sort(), [...o.giorniSett].sort()))
                o.giorniSett = g.sort();
            if (!nomeMio)
                nome.value = o.titolo = nomeAuto();
        };
        const nome = h('input', { type: 'text', value: o.titolo, oninput: () => { nomeMio = !!nome.value.trim(); o.titolo = nome.value; } });
        const minArg = h('input', { type: 'number', min: 30, max: 300, step: 10, value: String(o.minArg), inputMode: 'numeric', oninput: () => { o.minArg = +minArg.value || 0; } });
        const inizio = h('input', { type: 'date', value: o.inizio, onchange: () => { o.inizio = inizio.value; } });
        const si = (k, eti, nota) => { const x = h('input', { type: 'checkbox', checked: o[k], onchange: () => { o[k] = x.checked; } }); return h('label.widget-riga', null, h('span.nome', null, eti, h('div.tenue.piccolo', null, nota)), h('span.interruttore', null, x, h('span'))); };
        const quanti = (k, eti, val, dic = (n) => String(n)) => riga(eti, selettore((val.includes(o[k]) ? val : val.concat(o[k])).map(n => [String(n), dic(n)]), String(o[k]), function () { o[k] = +this.value; }));
        const deboli = si('deboliPrima', 'Prima i più deboli', 'Dentro ogni materia; le materie si alternano ogni giorno.');
        const tipo = selettore([['teoria', 'Prima passata'], ['raffinamento', 'Raffinamento']], o.modo, () => {
            o.modo = tipo.value;
            if (o.modo === 'raffinamento') {
                o.deboliPrima = deboli.querySelector('input').checked = true;
                o.minArg = Math.min(o.minArg, 100);
                minArg.value = String(o.minArg);
            }
        });
        const piega = (el, ...x) => h('details.pai-piega', null, el, ...x);
        const sArg = h('summary'), sSim = h('summary'), sAnt = h('summary'), notaTipo = h('div.tenue.piccolo'), resa = h('div.gen-resa'), avvisi = h('div'), anteprima = h('section.card.gen-anteprima');
        const testi = Object.entries(o.testi || {}).map(([k, t]) => ({ k, t, m: '', w: 0, dati: false }));
        const spunte = new Map(), scegli = (l) => { const s = new Set(l); o.argomenti = o.argomenti.filter(k => s.has(k)).concat(l.filter(k => !o.argomenti.includes(k))); spunte.forEach((x, k) => { x.checked = s.has(k); }); aggiorna(); };
        const voce = (x) => {
            const s = h('input', { type: 'checkbox', checked: o.argomenti.includes(x.k), onchange: () => { o.argomenti = s.checked ? o.argomenti.concat(x.k) : o.argomenti.filter(y => y !== x.k); } });
            spunte.set(x.k, s);
            return h('label.gen-arg', null, s, h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, (x.m ? Studio.etichetta(x.k) + ' · ' : '') + x.t), x.m ? h('span.gen-debole', null, h('i', { style: { width: Math.round(x.w * 100) + '%', background: coloreRicordo(1 - x.w) } })) : null), x.dati ? h('b.piccolo', { style: { color: coloreRicordo(1 - x.w) } }, Math.round(x.w * 100) + '%') : x.m ? h('span.tenue.piccolo', { title: 'Nessun punteggio ancora: stima neutra' }, 'n.d.') : null);
        };
        const tasto = (t, f) => h('button.btn.neutro', { type: 'button', onclick: () => scegli(f()) }, t), tutti = testi.concat(cat);
        const argomenti = piega(sArg, h('div.bottoni.pai-quali', null, tasto('Tutti', () => tutti.map(x => x.k)), tasto('Nessuno', () => []), tasto('Deboli e nuovi', () => tutti.filter(x => !x.dati || x.w >= .4).map(x => x.k))), deboli, h('div.tenue.piccolo', null, 'La barra stima la debolezza. Il secondo giro richiede verifiche precedenti.'), testi.length ? h('section.card', null, h('h2.card-titolo', null, 'Argomenti incollati'), testi.map(voce)) : null, Array.from(new Set(cat.map(x => x.m))).map(m => h('section.card', null, h('h2.card-titolo', { style: { '--c': coloreMateria(m) } }, formaMateria(m) + ' ' + nomeMateria(m)), cat.filter(x => x.m === m).map(voce))));
        const pieAnt = piega(sAnt, anteprima);
        pieAnt.addEventListener('toggle', () => aggiorna());
        const sopra = esami.length ? h('div.chips', null, esami.map(e => h('button.chip', { type: 'button', 'data-esame': e.data, onclick: () => { c.data.value = e.data; c.data.dispatchEvent(new Event('input', { bubbles: true })); } }, icona('studio', 16), ' ' + e.nome + ' · ' + giornoBreve(e.data)))) : null;
        const sotto = h('div.pai-schede', null, h('div.gruppo', null, riga('Tipo', tipo), notaTipo, resa), argomenti, piega(sSim, h('div.gruppo', null, quanti('simulazioni', 'Simulazioni a tempo', [0, 1, 2, 3, 4]), quanti('riservaOgni', 'Una riserva ogni', [0, 5, 6, 7], n => n ? n + ' giorni' : 'mai'), quanti('finale', 'Settimana finale', [0, 3, 7], n => n ? n + ' giorni' + (n === 3 ? ' (emergenza)' : '') : 'no')), si('riposo', 'Vigilia di riposo', 'Il sonno prima dell’esame consolida più di un’ultima nottata.'), si('secondoGiro', 'Secondo giro sui deboli', 'Gli argomenti deboli tornano almeno 7 giorni dopo: ripetizione distanziata.')), piega(h('summary', null, 'Avanzate (facoltative)'), h('div.gruppo', null, riga('Nome', nome), riga('Inizio', inizio), riga('Minuti per argomento', minArg))), avvisi, pieAnt);
        const genera = () => { raccogli(); const r = Generatore.genera({ ...o }); if (typeof SessioneStudioUI !== 'undefined')
            SessioneStudioUI.metodiPiano(r.piano); return r; };
        function aggiorna() {
            if (!attiva || !c.data.value || !o.inizio)
                return;
            const r = genera(), p = r.piano, nArg = p.giorni.reduce((a, g) => a + g.voci.filter(x => !x.speciale || /^TXT-/.test(x.k)).length, 0), n = Generatore.capienza(o);
            sopra?.querySelectorAll('button').forEach(x => { const s = x.dataset.esame === o.esame; x.classList.toggle('attivo', s); x.setAttribute('aria-pressed', String(s)); });
            notaTipo.textContent = o.modo === 'raffinamento' ? 'Uno step è completo quando hai rifatto le sbagliate e fatto le schede di raffinamento.' : 'Uno step è completo quando hai fatto tutte le prioritarie.';
            resa.textContent = plurale(n, 'argomento', 'argomenti') + ' al giorno (' + String(o.ore).replace('.', ',') + ' h ÷ ' + o.minArg + ' min)';
            sArg.textContent = 'Argomenti · ' + o.argomenti.length + ' di ' + tutti.length;
            sSim.textContent = 'Simulazioni e riserve · ' + (o.simulazioni ? plurale(o.simulazioni, 'simulazione', 'simulazioni') : 'nessuna simulazione');
            sAnt.textContent = 'Anteprima · ' + plurale(p.giorni.length, 'giorno', 'giorni') + ', ' + plurale(nArg, 'argomento', 'argomenti');
            avvisi.className = r.avvisi.length ? 'gen-avvisi' : '';
            avvisi.replaceChildren(...r.avvisi.map(a => h('div', null, a)));
            anteprima.replaceChildren(...(pieAnt.open ? p.giorni.map(g => h('div.gen-giorno-riga', null, h('span.gen-data', null, giornoBreve(g.data)), h('span.gen-voci', null, g.voci.map(x => h('span.gen-voce' + (x.speciale ? '.speciale' : ''), { style: x.speciale ? {} : { '--c': coloreChiave(x.k) } }, x.speciale ? x.t : formaChiave(x.k) + ' ' + Studio.etichetta(x.k), x.metodi?.length ? ' · ' + x.d : ''))))) : []));
        }
        const presto = () => { clearTimeout(timer); timer = window.setTimeout(aggiorna, 120); };
        c.corpo.addEventListener('input', presto);
        c.corpo.addEventListener('change', presto);
        const base = c.corpo.querySelector('.pai-base'), tieni = [c.data, c.ore, c.giorni[0]], maxOre = c.ore.max;
        const delLibro = [...base.children, ...c.corpo.children].filter(x => !tieni.some(y => x.contains(y))).concat(c.corpo.querySelector('.pai-nota-ore'));
        const bottoni = [['Libro o indice', false], ['Schede dei corsi', true]].map(([t, s]) => h('button', { type: 'button', onclick: () => passa(s) }, t));
        const parti = h('div.segmenti.pai-parti', { role: 'group', 'aria-label': 'Parti da', hidden: !!gen }, bottoni);
        function passa(s) {
            if (s !== attiva) {
                const ora = leggi(), [da, a] = attiva ? [miei, altri] : [altri, miei], n = a.map((v, i) => uguali(ora[i], da[i]) ? v : ora[i]);
                attiva = s;
                [miei, altri] = s ? [n, ora] : [ora, n];
                c.ore.max = s ? '12' : maxOre;
                metti(n);
            }
            delLibro.forEach(x => { x.hidden = s; });
            if (sopra)
                sopra.hidden = !s;
            sotto.hidden = !s;
            bottoni.forEach((b, i) => { const q = !!i === s; b.classList.toggle('attivo', q); b.setAttribute('aria-pressed', String(q)); });
            aggiorna();
        }
        c.corpo.prepend(parti, ...(sopra ? [sopra] : []));
        base.after(sotto);
        passa(!!gen);
        if (!gen && (!navigator.webdriver || window.__aiutiAuto))
            setTimeout(() => conAiuti(() => Aiuti.uno('paischede'), true), 600);
        function crea(sh) {
            if (!c.data.value || !o.inizio) {
                avviso('Scegli la data dell’esame e l’inizio del piano.');
                return;
            }
            const r = genera(), p = r.piano, vecchioId = gen?.sostituisci;
            if (!o.argomenti.length) {
                avviso('Scegli almeno un argomento.');
                return;
            }
            if (!(o.inizio < o.esame)) {
                avviso('L’inizio deve essere prima dell’esame.');
                return;
            }
            if (!o.giorniSett.length) {
                avviso('Scegli almeno un giorno di studio.');
                return;
            }
            if (vecchioId) {
                const vecchio = Studio.pkPiani().find(x => x.id === vecchioId);
                p.id = vecchioId;
                if (vecchio) {
                    p.giorni = vecchio.giorni.filter(g => g.data < oggiK).concat(p.giorni.filter(g => g.data >= oggiK));
                    p.giorni.forEach((g, i) => g.n = i + 1);
                }
            }
            Generatore.salva(p);
            sh.chiudi();
            const ini = p.giorni.length ? p.giorni[0].data : '', fin = p.giorni.length ? p.giorni[p.giorni.length - 1].data : '';
            const sovr = Studio.pianiAttivi().filter(x => x.id !== p.id && (x.modo || '') === (p.modo || '') && x.giorni.some(g => g.data >= ini && g.data <= fin));
            if (sovr.length)
                setTimeout(() => chiedi('Nascondere ' + sovr.map(x => '«' + x.titolo + '»').join(', ') + '?', [{ testo: 'Sì, nascondi', valore: 'si' }], 'Copre gli stessi giorni del nuovo piano: in Oggi vedresti gli argomenti due volte. Non viene cancellato: lo rimostri da Studio → Piano.').then(s => { if (s) {
                    sovr.forEach(x => Studio.nascondiPiano(x.id, true));
                    disegna();
                } }), 400);
            vaiStudio('piano', { piano: p.id });
            avviso((vecchioId ? 'Piano rigenerato: ' : 'Piano creato: ') + plurale(p.giorni.length, 'giorno', 'giorni') + '. Lo trovi in Studio → Piano, in Oggi e nel calendario.', 6000);
        }
        return { attiva: () => attiva, crea };
    }
    return { monta };
})();
