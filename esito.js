"use strict";
const Esito = (() => {
    const ORE = 36e5, dev = () => Privacy.idDispositivo();
    function argomenti(e) {
        const mem = new Map(), quiz = new Map();
        for (const m of Stato.tutti('memoria'))
            mem.set(String(m.er || ''), String(m.er).startsWith('carta:') ? { s: Carte.forza(m.s), ultimo: m.ultimo } : m);
        for (const q of Stato.tutti('statq')) {
            const l = quiz.get(q.sk);
            if (l)
                l.push(q);
            else
                quiz.set(q.sk, [q]);
        }
        const riga = (id, titolo, el, sks, cap) => {
            let ok = 0, n = 0;
            for (const k of sks)
                for (const q of quiz.get(k) || []) {
                    ok += q.ok;
                    n += q.n;
                    if (q.neuro?.s)
                        el.push({ s: q.neuro.s, ultimo: q.neuro.ultimo });
                }
            const r = Fsrs.ricordoMedio(el, e.data);
            return [id, titolo, r ? +r.r.toFixed(3) : null, r ? r.n : 0, ok, n, ...(cap ? [cap] : [])];
        };
        const carte = (l) => l.flatMap(c => ['carta:' + c.id, 'carta:' + c.id + ':r'].flatMap(k => mem.get(k) || []));
        const p = e.pianoId ? Studio.pkPiani().find(x => x.id === e.pianoId) : undefined;
        if (p && PianiAI.eAI(p)) {
            const di = materialiPiano(p);
            return p.unita.map(u => riga(u.uid, u.titolo, carte(di.get(u.uid).mazzi.flatMap(Carte.carteDi)), di.get(u.uid).quiz.map(r => r.id), u.sezione || (u.num?.includes('.') ? 'Capitolo ' + u.num.split('.')[0] : undefined)));
        }
        const tutte = Carte.carte();
        return Studio.pkStep().flatMap(k => k.materie).filter(m => traMaterie(e.materie, m.m)).flatMap(m => m.sottostep.map(s => {
            const f = mem.get('sub:' + s.k);
            return riga(s.k, s.titolo, [...(f ? [f] : []), ...carte(tutte.filter(c => CodaRipasso.subCarta(c).k === s.k))], Studio.schedeDi(s).map(x => x.id), e.materie.length > 1 ? nomeMateria(m.m) : undefined);
        }));
    }
    function fotoDi(e) {
        const t = inizioEsame(e), l = Stato.tutti('fotoesame').filter(f => stessoEsame(e, f)), prima = l.filter(f => !f.tardiva && f.presa < (f.data === e.data ? Math.max(t, f.inizio) : t) && t - f.presa <= 96 * ORE);
        return prima.sort((a, b) => b.presa - a.presa || b.arg.length - a.arg.length)[0] || l.find(f => f.tardiva && f.data === e.data);
    }
    function scatta() {
        const ora = Date.now();
        for (const e of esamiTutti()) {
            const g = giorniA(e.data);
            if (g > 3 || g < -30)
                continue;
            const coda = '-' + e.data + '-' + dev(), mia = Stato.tutti('fotoesame').find(f => f.id.endsWith(coda) && stessoEsame(e, f)), prima = ora < inizioEsame(e);
            if (prima ? mia && ora - mia.presa < 4 * ORE : !!fotoDi(e))
                continue;
            const arg = argomenti(e);
            if (!arg.length)
                continue;
            void Stato.salva({ id: mia?.id || 'fe-' + e.chiave + coda, type: 'fotoesame', updatedAt: 0, chiave: e.chiave, chiavi: e.chiavi, data: e.data, nome: e.nome, materie: e.materie, presa: ora, inizio: inizioEsame(e), ...(prima ? {} : { tardiva: true }), arg }, true);
        }
    }
    const nuovo = (e) => ({ ...(esitoDi(e) || { id: 'ee-' + e.chiave + '-' + e.data, type: 'esitoesame', updatedAt: 0, chiave: e.chiave, chiavi: e.chiavi, data: e.data, nome: e.nome, materie: e.materie, stato: 'rimandato' }) });
    function rimanda(e, voto = false) {
        const x = nuovo(e);
        x.finoA = ymd(piuGiorni(oggi(), voto ? 7 : 1));
        void Stato.salva(x);
        avviso(voto ? 'Te lo richiedo fra una settimana. Lo aggiungi quando vuoi da Progressi › Esami passati.' : 'Te lo richiedo domani.');
    }
    const DIFF = ['Non l’avevo studiato', 'Lo sapevo ma non mi è venuto', 'Ho confuso due cose simili', 'Non ho capito la domanda', 'Poco tempo', 'Agitazione', 'Niente di particolare'];
    function apri(e, soloVoto = false) {
        scatta();
        const x = nuovo(e), arg = fotoDi(e)?.arg || argomenti(e), usciti = new Map((x.usciti || []).map(u => [u[0], u])), diff = new Set(x.difficolta || []), v0 = x.voto;
        let scala = !v0 ? '' : v0 === 'no' ? 'no' : v0.scala === 30 ? '30' : '10', lode = !!v0 && v0 !== 'no' && !!v0.lode, num = v0 && v0 !== 'no' ? String(v0.n) : '';
        const chip = (testo, si, f) => {
            const b = h('button.chip', { type: 'button', onclick: () => { f(); corpo.querySelectorAll('.chip').forEach(c => c.dispatchEvent(new Event('agg'))); corpo.dispatchEvent(new Event('change', { bubbles: true })); } }, testo);
            const agg = () => { b.classList.toggle('attivo', si()); b.setAttribute('aria-pressed', String(si())); };
            b.addEventListener('agg', agg);
            agg();
            return b;
        };
        const gruppo = (t, ...c) => h('div.esito-g', { role: 'group', 'aria-label': t }, h('h3', null, t), ...c);
        const come = h('div'), voto = h('div.esito-voto');
        const disegnaCome = () => {
            svuota(come);
            if (usciti.size)
                come.append(gruppo('Come sono andati?', ...[...usciti.values()].map(u => h('div.esito-arg', { role: 'group', 'aria-label': u[1] }, h('span', null, u[1]), h('div.chips', null, [['Bene', 'bene'], ['Così così', 'cosi'], ['Male', 'male']].map(([t, k]) => chip(t, () => u[2] === k, () => { u[2] = k; })))))));
        };
        const disegnaVoto = () => {
            svuota(voto);
            if (scala !== '30' && scala !== '10')
                return;
            const i = h('input', { type: 'number', inputMode: 'decimal', min: scala === '30' ? 18 : 0, max: +scala, step: scala === '30' ? 1 : .5, value: num, 'aria-label': 'Voto su ' + scala, oninput: () => { num = i.value; if (num !== '30')
                    lode = false; l.hidden = num !== '30'; l.dispatchEvent(new Event('agg')); } });
            const l = chip('e lode', () => lode, () => { lode = !lode; });
            l.hidden = scala !== '30' || num !== '30';
            voto.append(i, h('span', null, '/' + scala), l);
        };
        const tocca = (a) => chip(a[1], () => usciti.has(a[0]), () => { usciti.has(a[0]) ? usciti.delete(a[0]) : usciti.set(a[0], [a[0], a[1], '']); delete x.nonRicordo; disegnaCome(); });
        const cap = new Map();
        for (const a of arg) {
            const k = a[6] || '';
            cap.set(k, [...(cap.get(k) || []), a]);
        }
        const elenco = arg.length > 12 && cap.size > 1 ? [...cap].map(([k, l]) => h('details.esito-cap', null, h('summary', null, (k || 'Altri argomenti') + ' · ' + l.length, icona('giu', 16)), h('div.chips', null, l.map(tocca)))) : [h('div.chips', null, arg.map(tocca))];
        const corpo = h('div.modulo.esito', null, h('p.tenue', null, maiuscola(nomeEsame(e)) + ', ' + fmt(daYmd(e.data), { day: 'numeric', month: 'long' }) + (soloVoto ? '.' : '. 2 minuti: meglio adesso, prima di sapere il voto.')), soloVoto ? null : [
            gruppo('Quanto ti sentivi pronto, prima di entrare?', h('div.chips', null, ['Per niente', 'Poco', 'Abbastanza', 'Molto'].map((t, i) => chip(t, () => x.pronto === i + 1, () => { x.pronto = i + 1; })))),
            gruppo('Quali argomenti sono usciti?', ...elenco, h('div.chips', null, chip('Anche altro, fuori dal piano', () => !!x.fuori, () => { if (x.fuori)
                delete x.fuori;
            else
                x.fuori = true; }), chip('Non ricordo', () => !!x.nonRicordo, () => { if (x.nonRicordo)
                delete x.nonRicordo;
            else {
                x.nonRicordo = true;
                usciti.clear();
                disegnaCome();
            } }))),
            come,
            gruppo('Che cosa ti ha messo in difficoltà?', h('div.chips', null, DIFF.map((t, i) => chip(t, () => diff.has(t), () => { if (diff.has(t))
                diff.delete(t);
            else {
                if (i === 6)
                    diff.clear();
                else
                    diff.delete(DIFF[6]);
                diff.add(t);
            } }))))
        ], gruppo('Che voto hai preso?', h('div.chips', null, [['Non lo so ancora', ''], ['In trentesimi', '30'], ['In decimi', '10'], ['Non superato', 'no']].map(([t, k]) => chip(t, () => scala === k, () => { if (scala !== k) {
            scala = k;
            num = '';
            lode = false;
        } disegnaVoto(); }))), voto), soloVoto ? null : h('div.bottoni', null, h('button.btn-testo', { type: 'button', onclick: () => { f.chiudi(); rimanda(e); } }, 'Più tardi'), h('button.btn-testo', { type: 'button', onclick: () => { x.stato = 'saltato'; delete x.finoA; void Stato.salva(x); f.chiudi(); avviso('Saltato. Lo riapri da Progressi › Esami passati.'); } }, 'Salta questo esame')));
        disegnaCome();
        disegnaVoto();
        const no = (t) => { avviso(errore = t); return false; };
        let errore = '';
        const f = foglio({ titolo: soloVoto ? 'Voto' : 'Com’è andato?', corpo, salva: () => {
                const n = Number(num.replace(',', '.'));
                if (scala === '30' && !(Number.isInteger(n) && n >= 18 && n <= 30))
                    return no('In trentesimi il voto va da 18 a 30. Sotto il 18 scegli «Non superato».');
                if (scala === '10' && !(num !== '' && n >= 0 && n <= 10))
                    return no('In decimi il voto va da 0 a 10.');
                if (scala === '')
                    delete x.voto;
                else
                    x.voto = scala === 'no' ? 'no' : { scala: +scala, n, ...(lode ? { lode: true } : {}) };
                if (!soloVoto) {
                    x.usciti = [...usciti.values()];
                    x.difficolta = [...diff];
                    x.stato = 'fatto';
                }
                chiudiAvviso(errore);
                delete x.finoA;
                void Stato.salva(x);
                avviso(testoVoto(x) ? 'Salvato: ' + testoVoto(x) + '.' : 'Salvato. Il voto lo aggiungi quando lo sai.');
                if (!soloVoto)
                    setTimeout(() => void proponi(e, [...usciti.values()].filter(u => u[2] === 'male')), 0);
            } });
    }
    async function proponi(e, male) {
        const ids = new Set(male.map(u => u[0]));
        if (!ids.size)
            return;
        const mazzi = new Set(e.pianoId ? [...ids].flatMap(u => Carte.albero(mazzoPiano(e.pianoId, u))) : []);
        const coda = Carte.voci().filter(v => mazzi.has(v.c.mazzo) || ids.has(CodaRipasso.subCarta(v.c).k || ''));
        if (!coda.length) {
            avviso('Su questi argomenti non hai flashcard: le crei da «Crea».');
            return;
        }
        if (await chiedi('Vuoi riprendere ' + (ids.size === 1 ? 'l’argomento andato male' : 'i ' + ids.size + ' argomenti andati male') + '?', [{ testo: 'Ripassa adesso', valore: 'si' }], plurale(coda.length, 'flashcard', 'flashcard') + '. Il piano non cambia.') === 'si') {
            const k = (v) => v.c.id + v.rev, oggiS = new Set(Carte.coda().map(k));
            avviaCarte(undefined, 'Argomenti andati male', { coda, libere: new Set(coda.filter(v => !oggiS.has(k(v)))) });
        }
    }
    return { apri, rimanda, scatta, fotoDi, argomenti };
})();
