"use strict";
const Materiali = (() => {
    const TIPI = ['lez', 'quiz', 'carte', 'app'];
    const NOMI = { lez: ['Lezione', 'da creare'], quiz: ['quiz', 'da creare'], carte: ['carte', 'da creare'], app: ['appunti', 'nessuno'] };
    const di = (pid, uid) => pid.replace(/^ai-/, '') + '~' + (uid || '');
    let memo = null;
    const daRifare = (id, g = ymd(new Date())) => { const s = Stato.prendi('sq-' + id); return !!s && !s.deleted && !!s.n && (s.neuro?.due ? s.neuro.due <= g : !s.esito); };
    function unita() {
        const m = new Map();
        for (const p of Studio.pkPiani()) {
            for (const x of p.unita || [])
                m.set(di(p.id, x.uid), { u: di(p.id, x.uid), p, x });
            for (const g of p.giorni)
                for (const v of g.voci) {
                    const z = v.uid && !v.isRipassoFSRS && !v.speciale ? m.get(di(p.id, v.uid)) : undefined;
                    if (z && !z.v)
                        z.v = v;
                }
        }
        return m;
    }
    function calcola(g) {
        const U = unita(), l = [], interi = [], viva = (k) => { const u = unitaVoce(k).split('~').slice(1).join('~'); return U.has(u) ? u : ''; };
        for (const r of CreaQuiz.tutti()) {
            const n = r.domande.length, u = r.pianoId ? di(r.pianoId, ArchivioQuiz.uidDi(r)) : '', q = r.domande.map(d => Stato.prendi('sq-' + d.id)).filter(s => s && !s.deleted && s.n);
            const ok = q.filter(s => s.esito).length, rifare = r.domande.filter(d => daRifare(d.id, g)).length;
            l.push({ t: 'quiz', id: r.id, u: U.has(u) ? u : '', tit: r.titolo || 'Quiz', quando: Date.parse(r.creato) || r.updatedAt, n: rifare, mai: n - q.length, st: !n ? 0 : ok < n || rifare ? 1 : 2,
                sotto: !n ? 'in preparazione' : plurale(n, 'domanda', 'domande') + ' · ' + (q.length ? plurale(ok, 'giusta', 'giuste') + (q.length < n ? ' su ' + q.length : '') : 'da fare') });
        }
        const mz = new Map(), per = new Map();
        U.forEach(z => mz.set(mazzoPiano(z.p.id, z.x.uid), z.u));
        for (const v of Carte.voci()) {
            const m = Carte.mem(v), c = per.get(v.c.mazzo) || { tot: 0, ora: 0, mai: 0 };
            c.tot++;
            if (!m)
                c.mai++;
            else if (m.due <= g && m.ultimo !== g)
                c.ora++;
            per.set(v.c.mazzo, c);
        }
        const conto = (id) => per.get(id) || { tot: 0, ora: 0, mai: 0 }, conFigli = (id) => Carte.figli(id).map(f => conFigli(f.id)).reduce((a, b) => ({ tot: a.tot + b.tot, ora: a.ora + b.ora, mai: a.mai + b.mai }), conto(id));
        const mazzo = (m, c) => {
            const n = c.ora + c.mai;
            return { t: 'carte', id: m.id, u: mz.get(m.id) || '', tit: m.nome, quando: m.updatedAt, n, st: !c.tot ? 0 : n ? 1 : 2,
                sotto: !c.tot ? 'ancora vuoto' : plurale(c.tot, 'carta', 'carte') + (c.ora ? ' · ' + c.ora + ' da ripassare' : '') + (c.mai ? ' · ' + plurale(c.mai, 'nuova', 'nuove') : '') + (n ? '' : ' · a posto') };
        };
        for (const m of Carte.mazzi()) {
            const c = conto(m.id), figli = Carte.figli(m.id).length;
            if (c.tot || !figli && !/^mz-pg-/.test(m.id))
                l.push(mazzo(m, c));
            if (figli && !m.padre) {
                const t = conFigli(m.id);
                if (t.tot)
                    interi.push(mazzo(m, t));
            }
        }
        const lez = Stato.tutti('lezione').filter(z => !z.deleted && z.schermate?.length), pag = new Map();
        if (lez.some(z => !viva(z.piano)))
            U.forEach(z => { const f = fonteUnita(z.p, z.x); if (f) {
                const k = f.l.id + ':' + (f.base + f.da) + '-' + (f.base + f.a);
                pag.set(k, pag.has(k) ? '' : z.u);
            } });
        for (const z of lez) {
            const n = z.schermate.length, i = Math.min(Math.max(z.pos || 0, 0), n - 1), manca = z.schermate.some(s => !s.testo), fine = i === n - 1 && !manca;
            l.push({ t: 'lez', id: z.id, u: viva(z.piano) || pag.get(z.fileId + ':' + z.pagine[0] + '-' + z.pagine[z.pagine.length - 1]) || '', tit: z.titolo || 'Lezione', quando: z.updatedAt, n: n - 1 - i, st: fine ? 2 : 1,
                sotto: manca ? 'da completare in Claude' : fine ? plurale(n, 'parte vista', 'parti viste') : 'parte ' + (i + 1) + ' di ' + n });
        }
        const ap = new Map(), ma = new Map(), app = Appunti.tutti(), mappe = Stato.tutti('mappa').filter(m => !m.deleted);
        const vecchi = app.filter(a => !viva(a.sub) && (!a.sub && !a.subMano || !!unitaVoce(a.sub))), vecchie = mappe.some(m => !viva((m.unita || '') + '~'));
        U.forEach(z => { if (!z.v)
            return; for (const a of Appunti.diVoce(z.p, z.v, vecchi))
            ap.set(a.id, z.u); if (vecchie) {
            const m = mappaUnita(z.p, z.v).m;
            if (m)
                ma.set(m.id, z.u);
        } });
        for (const a of app)
            l.push({ t: 'app', id: a.id, u: viva(a.sub) || ap.get(a.id) || '', tit: a.titolo || '(senza titolo)', quando: a.updatedAt, n: 0, st: 2, sotto: 'appunto' + (a.mano ? ' a mano' : '') + (a.sub && !unitaVoce(a.sub) ? ' · ' + Studio.etichetta(a.sub) : '') });
        for (const m of mappe)
            l.push({ t: 'app', id: m.id, u: viva((m.unita || '') + '~') || ma.get(m.id) || '', tit: m.titolo || 'Mappa senza titolo', quando: m.updatedAt, n: 0, st: 2, mappa: true, sotto: 'mappa' });
        return { l: l.sort((a, b) => b.quando - a.quando), interi, u: U };
    }
    function tutto() { const g = ymd(new Date()), v = Stato.ver; if (!memo || memo.v !== v || memo.g !== g)
        memo = { v, g, ...calcola(g) }; return memo; }
    const dellUnita = (u) => tutto().l.filter(m => m.u === u);
    function stato(u) {
        const l = dellUnita(u);
        return Object.fromEntries(TIPI.map(t => { const x = l.filter(m => m.t === t && (t !== 'quiz' || m.st)); return [t, x.length ? Math.min(...x.map(m => m.st)) : 0]; }));
    }
    const aParole = (s) => TIPI.map(t => NOMI[t][0] + ' ' + (s[t] === 2 ? 'a posto' : s[t] ? 'da riprendere' : NOMI[t][1])).join(', ');
    return { TIPI, di, tutto, dellUnita, stato, aParole, daRifare };
})();

const StudioNuovo = (() => {
    const arriva = (file, c, testo) => { caricaChunk(file, c).then(disegnaDaDati, (e) => console.warn(file, e)); return scheletro(testo); };
    const segmenti = (nome, voci, ora, f) => h('div.segmenti', { role: 'tablist', 'aria-label': nome }, voci.map(([v, t]) => h('button' + (v === ora ? '.attivo' : ''), { type: 'button', role: 'tab', 'aria-selected': String(v === ora), onclick: () => f(v) }, t)));
    const riga = (tit, sotto, f, segno, destra) => h('button.voce-lista', { type: 'button', onclick: f }, segno || null, h('span.voce-corpo', null, h('span.voce-titolo', null, tit), h('span.voce-sotto', null, sotto)), destra ? h('span.tenue.piccolo', null, destra) : null, icona('dx', 18));
    const punto = (r) => h('i.sn-punto', { 'aria-hidden': 'true', style: { background: r == null ? 'var(--linea)' : coloreRicordo(r) } });
    const NOMI_TIPO = { Sbarramento: 'Domande di sbarramento', Applicativo: 'Domande applicative', Trabocchetto: 'Domande trabocchetto', Problema: 'Problemi', Completamento: 'Completamenti' };
    const nomeTipo = (t) => NOMI_TIPO[t] || t;
    async function allenati(m, tipo) {
        if (typeof materiaQuiz === 'undefined')
            return;
        const l = ArchivioQuiz.locali().filter(x => x.d.lv === tipo && stessaMateria(materiaQuiz(x.sk), m)).map(x => x.d), immagini = {};
        for (const p of Stato.tutti('progresso')) {
            const sk = p.id.slice(5), t = l.length < 40 && (p.deboli || []).some(x => x[0] === tipo && x[2]) && stessaMateria(materiaQuiz(sk), m) && !ArchivioQuiz.scheda(sk) ? trovaScheda(sk) : null;
            if (!t)
                continue;
            try {
                const b = await Banca.scheda(t.pk, t.m, t.micro, t.s);
                l.push(...b.domande.filter(d => d.lv === tipo));
                Object.assign(immagini, b.immagini);
            }
            catch (e) {
                console.warn('Allenati: scheda', sk, e);
            }
        }
        const peso = (d) => { const s = Stato.prendi('sq-' + d.id); return !s || s.deleted || !s.n ? '1' : s.esito ? '2' + s.ultima : '0' + s.ultima; };
        const lista = [...new Map(l.map(d => [d.id, d])).values()].map(d => [peso(d), d]).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0).slice(0, QuizRifare.MAX).map(x => x[1]);
        if (!lista.length) {
            avviso('Queste domande non sono su questo dispositivo: crea un quiz nuovo da Studio.', 6000);
            return;
        }
        QuizRifare.apriLista({ domande: lista, immagini, materia: m }, nomeTipo(tipo), nomeMateria(m) + ' · ' + plurale(lista.length, 'domanda', 'domande') + ', prima quelle sbagliate');
    }
    function puntoDebole(l, quiz) {
        const d = l[0];
        if (!d)
            return h('section.card.sn-debole', null, h('h2.card-titolo', null, 'Il punto più debole'), h('p.tenue', null, quiz ? 'Nessun tipo di domanda è sotto l’85% con certezza.' : 'Compare quando hai fatto qualche quiz: servono almeno ' + MIN_RISPOSTE + ' risposte dello stesso tipo.'));
        const [ao, at] = d.altri;
        return h('section.card.sn-debole', null, h('h2.card-titolo', null, 'Il punto più debole'), h('p.sn-grande', null, nomeTipo(d.tipo)), h('p.tenue', null, nomeMateria(d.m) + ': ne hai sbagliate ' + (d.tot - d.ok) + ' su ' + d.tot + (at >= MIN_RISPOSTE ? ', contro ' + (at - ao) + ' su ' + at + ' degli altri tipi.' : '.')), h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => void allenati(d.m, d.tipo) }, 'Allenati su queste')));
    }
    const conConcetti = () => Stato.tutti('memoria').some(m => String(m.er || '').startsWith('con:'));
    function concettiDeboli(m) {
        if (typeof Concetti === 'undefined')
            return [];
        return Concetti.riepilogo(Stato.tutti('memoria'), ymd(oggi())).filter(r => stessaMateria(trovaScheda(r.sk)?.m || PianiAI.materiaDiSk(r.sk) || '', m))
            .flatMap(r => r.concetti.filter(c => c.p.stato === 'da_studiare' || c.p.stato === 'da_consolidare').map(c => ({ sk: r.sk, et: c.etichetta, motivo: c.p.motivo, r: c.p.ultimaAcc })))
            .sort((a, b) => (a.r ?? 1) - (b.r ?? 1));
    }
    function materia(m, tipi) {
        const g = ymd(oggi()), ric = Ripassi.ricordoMateria(m, g), passi = Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(x => x.voci.filter(v => !v.speciale && materiaDi(v.k) === m).map(v => Studio.stepFatto(v.k, p))));
        const mie = tutteLeSchede().filter(x => x.mat.m === m), fatte = mie.filter(x => Studio.fatta(x.s.id)).length;
        const es = esamiNoti().filter(e => e.data >= g && (e.materie || []).some(x => stessaMateria(x, m))).sort((a, b) => a.data < b.data ? -1 : 1)[0], gg = es ? giorniA(es.data) : 0;
        const con = concettiDeboli(m), miei = tipi.filter(d => stessaMateria(d.m, m)), n = con.length || miei.length;
        return h('section.card', null, h('div.card-testa', null, h('h2.card-titolo', { style: { '--c': coloreMateria(m) } }, nomeMateria(m)), es ? h('span.tenue.piccolo', null, gg ? 'esame tra ' + plurale(gg, 'giorno', 'giorni') : 'esame oggi') : null), h('div.numeri', null, numeroRicordo(ric), passi.length ? numero(Math.round(passi.filter(Boolean).length * 100 / passi.length) + '%', 'del piano') : null, mie.length ? numero(fatte + '/' + mie.length, 'schede') : null, numero(String(n), n === 1 ? 'punto debole' : 'punti deboli')), con.length ? con.slice(0, 3).map(c => riga(c.et, c.motivo, () => void caricaMotoreStudio().then(() => VerificaConcetti.avvia(c.sk, [c.et])), punto(c.r)))
            : miei.slice(0, 3).map(d => riga(nomeTipo(d.tipo), d.ok + ' giuste su ' + d.tot, () => void allenati(d.m, d.tipo), punto(d.ok / d.tot))), rigaRicordo(m, ric, g), argomentiMateria(m));
    }
    function ora() {
        if (typeof puntiDeboli === 'undefined' || typeof sezionePuntiDeboli === 'undefined')
            return [h('section.card', null, arriva('progressi.js', () => typeof puntiDeboli !== 'undefined', 'Carico i progressi'))];
        if (typeof Concetti === 'undefined' && conConcetti())
            void caricaMotoreStudio().then(disegnaDaDati, () => undefined);
        const quiz = puntiDeboli().quiz, tipi = tipiDeboli(), codici = [];
        for (const m of [...Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => !v.speciale).map(v => materiaDi(v.k)))), ...Studio.pkStep().flatMap(p => p.materie.map(x => x.m)), ...Ripassi.materieConRicordo()])
            if (m && !codici.some(c => c === m || stessaMateria(c, m)))
                codici.push(m);
        const schede = codici.map(m => materia(m, tipi));
        schede[0]?.setAttribute('data-sez', 'schede');
        return [puntoDebole(tipi, quiz), ...schede,
            quiz ? h('details.og-piega', { 'data-chiave': 'sn-tipi' }, h('summary', null, h('span', null, 'Tutti i tipi di domanda'), icona('dx', 18)), sezionePuntiDeboli()) : null,
            vistaErrori()];
    }
    let tuttiArg = false;
    function ricordo() {
        const card = (...x) => h('section.card', null, h('h2.card-titolo', null, 'Ricordo per argomento'), ...x);
        if (typeof Esito === 'undefined')
            return card(arriva('esito.js', () => typeof Esito !== 'undefined', 'Carico il ricordo'));
        const g = ymd(oggi()), base = { chiave: '', chiavi: [], data: g, nome: '' }, piani = Studio.pianiAttivi().filter(p => PianiAI.eAI(p));
        const l = [...piani.flatMap(p => Esito.argomenti({ ...base, materie: [], pianoId: p.id }).map(a => ({ a, u: Materiali.di(p.id, a[0]), pid: p.id }))),
            ...Esito.argomenti({ ...base, materie: Studio.pkStep().flatMap(k => k.materie.map(m => m.m)) }).map(a => ({ a, u: '', pid: '' }))].filter(x => x.a[2] != null).sort((x, y) => x.a[2] - y.a[2]);
        if (!l.length)
            return card(h('p.tenue', null, 'Compare dopo il primo ripasso di flashcard o domande di un argomento.'));
        const MAX = 6, viste = tuttiArg ? l : l.slice(0, MAX);
        return card(...viste.map(({ a, u, pid }) => {
            const z = u ? mazzoPiano(pid, a[0]) : '', n = z ? Carte.coda([z], undefined, true).length : 0;
            return riga(a[1], Fsrs.parola(a[2]) + (n ? ' · ' + plurale(n, 'carta', 'carte') + ' per oggi' : ''), () => n ? void avviaCarte([z], a[1], { richiesta: true }) : u ? apriUnita(u) : vaiStudio('piano', { sub: a[0] }), punto(a[2]));
        }), l.length > MAX && !tuttiArg ? h('button.btn-testo', { type: 'button', onclick: () => { tuttiArg = true; disegna(); } }, 'Mostra tutti · ' + l.length) : null, h('p.tenue.piccolo', null, 'Stima a fasce con i pesi medi, non ancora tarata su di te.'));
    }
    const STRUMENTI = [['Lezioni', /^(lezione|ascolto|aula|riascolto)$/], ['Quiz', /^(quiz|simulazione|pretest|verifica)$/], ['Flashcard', /^carte$/], ['Libro', /^lettore$/], ['Appunti e mappe', /^(mappe|penna)$/], ['Ripassi', /^ripasso$/]];
    function tempo() {
        const card = (...x) => h('section.card', null, h('h2.card-titolo', null, 'Tempo di studio, ultimi 7 giorni'), ...x);
        if (typeof Uso === 'undefined')
            return card(arriva('uso.js', () => typeof Uso !== 'undefined', 'Carico il tempo'));
        const g = oggi(), ev = Uso.leggi(ymd(piuGiorni(g, -6)), ymd(g)), t = STRUMENTI.map(([n, re]) => [n, Math.round(ev.filter(e => re.test(e.s)).reduce((s, e) => s + e.sec, 0) / 60)]).filter(x => x[1]).sort((a, b) => b[1] - a[1]);
        const max = t.length ? t[0][1] : 1;
        return card(t.length ? t.map(([n, m]) => h('div.debole-riga', null, h('span.debole-tipo', null, n), h('span.debole-barra', { 'aria-hidden': 'true' }, h('span', { style: { width: m * 100 / max + '%', background: 'var(--accento)' } })), h('span.debole-n', null, durata(m))))
            : h('p.tenue', null, 'Ancora niente negli ultimi 7 giorni.'), h('p.tenue.piccolo', null, 'Lo misura l’app mentre usi gli strumenti. Il timer è una misura a parte: può comprendere gli stessi minuti.'));
    }
    function memoria() {
        return [ricordo(), conConcetti() ? sezionePadronanza() : null, tempo(), sezioneTempo('Tempo con il timer'), sezioneSonno()];
    }
    const ICONE = { lez: 'libro', quiz: 'quiz', carte: 'carte', app: 'appunti' };
    const FILTRI = [['', 'Tutto'], ['quiz', 'Quiz'], ['carte', 'Carte'], ['lez', 'Lezioni'], ['app', 'Appunti']];
    const lezione = (id, o = {}) => {
        const z = Stato.prendi(id);
        void caricaFontiStudio().then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'))
            .then(() => Lezione.apri(z.fileId, z.pagine, { titolo: z.titolo, voce: z.voce, piano: z.piano, alChiudi: disegna, ...o })).catch((e) => avviso('Non riesco ad aprire la lezione: ' + e.message));
    };
    function apri(m) {
        if (m.t === 'quiz')
            CreaQuiz.apri(CreaQuiz.tutti().find(r => r.id === m.id), disegna);
        else if (m.t === 'carte') {
            UI.mazzoAperto = m.id;
            vaiStudio('materiali');
        }
        else if (m.t === 'lez')
            lezione(m.id);
        else if (m.mappa)
            apriMappa(m.id);
        else
            apriAppunto(Stato.prendi(m.id));
    }
    function menu(m) {
        if (m.t === 'app')
            return m.mappa ? menuMappa(Stato.prendi(m.id)) : menuAppunto(Stato.prendi(m.id));
        if (m.t === 'lez')
            return [{ t: 'Riprendi', ic: 'play', f: () => lezione(m.id) }, { t: 'Dall’inizio', ic: 'ripeti', f: () => lezione(m.id, { inizio: true }) }, { t: 'Ascolta', ic: 'altoparlante', f: () => lezione(m.id, { ascolta: true }) }];
        if (m.t === 'carte')
            return [{ t: 'Ripassa', ic: 'play', f: () => void avviaCarte([m.id], m.tit, { richiesta: true }) }, { t: 'Apri il mazzo', ic: 'carte', f: () => apri(m) }, { t: 'Altre azioni', sotto: 'Rinomina, esporta, elimina', ic: 'ingranaggio', f: () => opzioniMazzo(Stato.prendi(m.id)) }];
        return [{ t: 'Apri', ic: 'quiz', f: () => apri(m) }, ...(typeof Crea === 'undefined' ? [] : Crea.menuQuiz(CreaQuiz.tutti().find(r => r.id === m.id), disegna))];
    }
    const rigaMat = (m, chiudi, tit = m.tit) => lungo(riga(tit, UI.matTipo && m.u && !chiudi ? m.sotto + ' · ' + dove(m) : m.sotto, () => { chiudi?.(); apri(m); }, icona(m.mappa ? 'mappa' : ICONE[m.t], 20), chiudi ? '' : dataRelativa(new Date(m.quando)).toLowerCase()), () => menu(m), m.tit);
    const dove = (m) => { const z = Materiali.tutto().u.get(m.u); return z.x.titolo === m.tit ? z.p.titolo : z.x.titolo; };
    function trovati() {
        const { l, u } = Materiali.tutto(), q = norm(UI.matCerca).trim();
        return l.filter(m => (!UI.matTipo || m.t === UI.matTipo) && (!q || norm(m.tit + ' ' + (u.get(m.u)?.x.titolo || '')).includes(q)
            || m.t === 'app' && (m.mappa ? norm(Stato.prendi(m.id).nodi.map(n => n.t).join(' ')).includes(q) : normRec('mat:' + m.id, Stato.prendi(m.id).testo || '').includes(q))));
    }
    function elencoMat() {
        const l = trovati(), { u } = Materiali.tutto(), piu = Studio.pkPiani().length > 1, gruppi = new Map();
        for (const m of l) {
            const k = UI.matTipo ? '*' : m.u, g = gruppi.get(k);
            if (g)
                g.push(m);
            else
                gruppi.set(k, [m]);
        }
        const voci = [...gruppi].sort((a, b) => +!a[0] - +!b[0]);
        const q = norm(UI.matCerca).trim(), interi = UI.matTipo === 'carte' ? Materiali.tutto().interi.filter(m => norm(m.tit).includes(q)) : [];
        return h('div.sn-elenco', { 'aria-live': 'polite' }, interi.length ? h('section.card', { 'data-mazzi-interi': '' }, h('h2.card-titolo', null, 'Mazzi interi'), interi.map(m => rigaMat(m))) : null, l.length ? aBlocchi('materiali', UI.matTipo + '|' + UI.matCerca, voci.map(([k, x]) => ({ voci: x, sezione: () => {
                const z = u.get(k), s = h('section.card', null, k === '*' ? null : h('div.card-testa', null, h('h2.card-titolo', null, z ? z.x.titolo : 'Senza argomento'), h('span.tenue.piccolo', null, z && piu ? [h('span', null, z.p.titolo), ' · '] : null, String(x.length))));
                return [s, s];
            } })), m => rigaMat(m))
            : h('section.card', null, UI.matCerca ? vuoto('Prova con altre parole.', 'Niente con questo nome', ['Cancella la ricerca', () => { UI.matCerca = ''; disegna(); }])
                : vuoto('Un quiz, un mazzo, un appunto o una mappa: tutto quello che crei arriva qui.', 'Ancora niente', ['Crea', () => apriCrea(UI.matTipo === 'app' ? 'appunti' : UI.matTipo === 'carte' ? 'carte' : UI.matTipo === 'quiz' ? 'quiz' : undefined)])));
    }
    const altroMat = () => tendina('⋯', () => [
        { testo: 'I miei quiz', azione: () => CreaQuiz.elenco(), gruppo: 'Gestisci' },
        { testo: 'Ripasso su misura', azione: () => void caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.apri()), gruppo: 'Gestisci' },
        { testo: 'Seleziona appunti', azione: () => void caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.appunti()), gruppo: 'Gestisci' },
        { testo: 'Flashcard', azione: () => void importaCarte(), gruppo: 'Importa' }, { testo: 'Appunti', azione: () => void importaAppunti(), gruppo: 'Importa' }, { testo: 'Sposta quiz importati', azione: () => ImportaDrive.gestisci(), gruppo: 'Importa' },
        { testo: 'Nuovo mazzo', azione: () => void chiedi('Nome del mazzo', [{ testo: 'Crea', valore: '' }], '', '').then(n => { if (n)
                editorCarta(Carte.nuovoMazzo(n).id); }), gruppo: 'Crea' },
        { testo: 'Nuovo corso a schede', azione: () => editorCorso(), gruppo: 'Crea' }, { testo: 'Centro di creazione (avanzato)', azione: () => conCrea(() => Crea.avanzati()), gruppo: 'Crea' }
    ], 'Gestisci, importa e crea');
    function materiali() {
        const mz = UI.mazzoAperto, aperto = mz && Stato.prendi(mz);
        if (aperto && !aperto.deleted)
            return [vistaMazzo(aperto)];
        if (typeof Crea === 'undefined')
            void caricaChunk('crea.js', () => typeof Crea !== 'undefined').catch(() => undefined);
        let el = elencoMat(), attesa = 0;
        const t = UI.matTipo, n = AIGen.proposte().length, carte = t === 'carte' ? Carte.conta() : null, ora = carte ? carte.nuove + carte.ripasso : 0;
        const cerca = h('input.campo', { type: 'search', placeholder: 'Cerca tra i materiali', 'aria-label': 'Cerca tra i materiali', value: UI.matCerca,
            oninput: () => { UI.matCerca = cerca.value; clearTimeout(attesa); attesa = setTimeout(() => { const x = elencoMat(); el.replaceWith(x); el = x; }, 150); } });
        return [h('div.sn-cerca', null, cerca, altroMat()),
            h('div.sn-filtri', { role: 'group', 'aria-label': 'Tipo di materiale' }, FILTRI.map(([v, nome]) => h('button.chip' + (v === t ? '.attivo' : ''), { type: 'button', 'aria-pressed': String(v === t), onclick: () => { UI.matTipo = v; disegna(); } }, nome))),
            t === 'quiz' && AIGen.piuDebole() ? AIGen.sezione() : n && (!t || t === 'quiz') ? h('section.card', null, riga(n === 1 ? '1 domanda da approvare' : n + ' domande da approvare', 'Scritte dall’AI, non ancora usate', () => AIGen.coda(), icona('ai', 20))) : null,
            t === 'carte' ? MazziPiani.sezione(disegna) : null,
            ora ? h('button.btn', { type: 'button', onclick: () => void avviaCarte(undefined, 'Tutti i mazzi') }, icona('play', 18), ' Ripassa ' + plurale(ora, 'carta', 'carte')) : null, el];
    }
    const FORMA = ['', '.meta', '.piena'], largo = () => matchMedia('(min-width: 900px)').matches;
    let ascolta = true;
    const segno = (u) => { const s = Materiali.stato(u); return h('span.sn-pal', { role: 'img', 'aria-label': Materiali.aParole(s) }, Materiali.TIPI.map(t => h('i' + FORMA[s[t]]))); };
    function voce(v, p, g) {
        const m = /^[^·]+· (L\d[^·]*) · (.+)$/.exec(Studio.nomeVoce(v)), u = Materiali.di(p.id, v.uid);
        return { tit: m ? m[2] : Studio.nomeVoce(v), liv: m ? m[1] : '', segno: segno(u), scelta: largo() && v.k === UI.pianoVoce,
            apri: () => { UI.pianoVoce = v.k; if (largo())
                return disegna(); const f = foglio({ titolo: m ? m[1] : 'Voce del piano', corpo: contenuto(v, p, g, () => f.chiudi()) }); } };
    }
    function apriUnita(u) { const z = Materiali.tutto().u.get(u); if (!z)
        return; vaiStudio('piano', { piano: z.p.id }); const g = z.p.giorni.find(x => x.voci.includes(z.v)); if (g)
        voce(z.v, z.p, g).apri(); }
    function prossimo(v, p, g, l) {
        const qz = l.filter(m => m.t === 'quiz'), ds = qz.filter(m => m.n).flatMap(m => ArchivioQuiz.quiz(m.id)?.domande || []).filter(d => Materiali.daRifare(d.id));
        const carte = l.filter(m => m.t === 'carte' && m.n).map(m => m.id), n = carte.length && Carte.coda(carte, undefined, true).length, lz = l.find(m => m.t === 'lez' && m.st === 1), nuovo = qz.find(m => m.st && m.mai), tit = Materiali.tutto().u.get(Materiali.di(p.id, v.uid))?.x.titolo || v.t;
        if (ds.length)
            return [ds.length === 1 ? 'Rifai 1 domanda' : 'Rifai ' + ds.length + ' domande', 'Sbagliate o in scadenza: rispondere di nuovo rende più che rileggere.', 'Inizia', () => QuizRifare.apriLista({ domande: ds.slice(0, QuizRifare.MAX), immagini: {}, materia: p.vincoliAI.materiaCodice }, 'Da rifare', tit)];
        if (n)
            return ['Ripassa ' + plurale(n, 'carta', 'carte'), 'Nuove o in scadenza oggi.', 'Inizia', () => void avviaCarte(carte, tit, { richiesta: true })];
        if (lz)
            return ['Riprendi la lezione', maiuscola(lz.sotto), 'Riprendi', () => apri(lz)];
        if (nuovo)
            return ['Fai il quiz', nuovo.sotto, 'Inizia', () => apri(nuovo)];
        if (Studio.stepFatto(v.k, p))
            return null;
        const x = MenuLungo.voce(v, p, g).find(y => !(/^Lezione/.test(y.t) && l.some(m => m.t === 'lez')) && !/^(Flashcard|Sposta|Avvia timer|Appunto|Nuovo appunto)/.test(y.t) && !(y.t === 'Quiz' && qz.length && (v.livelloCognitivo || 0) < 3));
        return x ? [x.t, maiuscola(x.sotto || ''), 'Inizia', x.f] : ['Segna il passo come fatto', 'I materiali di questo argomento sono a posto.', 'Segna fatto', () => void Studio.segnaStepAMano(v.k, p, true)];
    }
    function contenuto(v, p, g, chiudi) {
        const u = Materiali.di(p.id, v.uid), l = Materiali.dellUnita(u), z = Materiali.tutto().u.get(u), v1 = z?.v || v, fatto = Studio.stepFatto(v.k, p), f = fonteUnita(p, v1.sorgenteRef), pag = v1.sorgenteRef?.pagine, via = (fn) => () => { chiudi(); fn(); };
        const n = prossimo(v, p, g, l), manca = {
            lez: ['Lezione', 'da creare dalle pagine del libro', v1.sorgenteRef && (IA.unaChiave || !IN_ARTEFATTO) ? () => conLezione('dalPiano', p, v1) : null], quiz: ['Quiz', 'da creare', () => CreaQuiz.dalPiano(p, v)],
            carte: ['Flashcard', 'da creare', () => scriviCarte(p.id, v.uid, z?.x.titolo || v.t)], app: ['Appunti', 'nessuno', () => apriAppunto(undefined, { titolo: z?.x.titolo || v.t, sub: v.k, subMano: 1 })]
        };
        return h('div.sn.sn-foglio', null, h('h2.sn-grande', null, z?.x.titolo || v.t), h('p.tenue', null, [pag?.length ? pagTesto(pag[0], pag[pag.length - 1]) : '', dataRelativa(daYmd(Studio.dataVoce(v, g, p.id))).toLowerCase(), fatto ? 'fatto' : 'da fare'].filter(Boolean).join(' · ')), h('section.card', null, h('h3.card-titolo', null, 'Prossimo passo'), h('p.sn-grande', null, n ? n[0] : 'Tutto a posto'), h('p.tenue', null, n ? n[1] : 'I ripassi arrivano da soli in Oggi.'), n ? h('div.bottoni', null, h('button.btn', { type: 'button', onclick: via(n[3]) }, icona('play', 18), n[2])) : null), h('section.card', null, Materiali.TIPI.map(t => { const x = l.filter(m => m.t === t), [nome, sotto, fn] = manca[t]; return x.length ? x.map(m => rigaMat(m, chiudi, x.length > 1 || t === 'app' ? m.tit : nome)) : fn ? riga(nome, sotto, via(fn), icona(ICONE[t], 20)) : null; }), f ? riga('Libro', f.l.nome, via(() => void caricaChunk('lettore.js', () => typeof Lettore !== 'undefined').then(() => Lettore.apri(f.l, f.f, f.da)).catch(() => avviso('Lettore non disponibile: controlla la connessione.'))), icona('libri', 20)) : null), h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: via(() => void Studio.segnaStepAMano(v.k, p, !fatto)) }, fatto ? 'Segna da fare' : 'Segna fatto'), tendina('Altre azioni', () => MenuLungo.voce(v, p, g).map(x => ({ testo: x.t, azione: via(x.f) })), 'Altre azioni: ' + v.t)));
    }
    function colonna() {
        const p = pianoScelto();
        if (!p || !PianiAI.eAI(p))
            return null;
        const l = p.giorni.flatMap(g => g.voci.filter(v => v.uid && !v.speciale).map(v => ({ v, g }))), x = l.find(y => y.v.k === UI.pianoVoce) || l.find(y => y.g.data >= ymd(oggi()) && !Studio.stepFatto(y.v.k, p)) || l[l.length - 1];
        if (!x)
            return null;
        UI.pianoVoce = x.v.k;
        return h('aside.sn-voce', { 'aria-label': 'Voce del piano' }, contenuto(x.v, p, x.g, () => undefined));
    }
    function piano() {
        if (ascolta) {
            ascolta = false;
            matchMedia('(min-width: 900px)').addEventListener('change', () => { if (UI.scheda === 'studio')
                disegna(); });
        }
        if (!pianoScelto() && Studio.pkStep().length)
            return corsiSenzaPiano();
        const c = largo() ? colonna() : null, corpo = h('div.sn-piano', null, corpoPiano(), PianiAI.eAI(pianoScelto() || undefined) ? h('p.tenue.piccolo.sn-legenda', null, 'I pallini: lezione, quiz, carte, appunti. Pieno a posto, metà da riprendere, vuoto manca.') : null);
        return c ? [h('div.sn-due', null, corpo, c)] : [corpo];
    }
    function studio() {
        if (UI.studioSub) {
            const t = Studio.trovaSotto(UI.studioSub);
            if (t)
                return vistaSottostep(t.pk, t.mat, t.sub);
            UI.studioSub = null;
        }
        const mat = UI.studioVista === 'materiali' || UI.studioVista === 'carte';
        return h('div.pagina.sn', null, segmenti('Piano e Materiali', [['piano', 'Piano'], ['materiali', 'Materiali']], mat ? 'materiali' : 'piano', v => { UI.studioVista = v; UI.mazzoAperto = undefined; UI.pianoScorso = false; disegna(); }), ...(mat ? materiali() : piano()));
    }
    function progressi() {
        if (UI.studioSub) {
            const t = Studio.trovaSotto(UI.studioSub);
            if (t)
                return vistaSottostep(t.pk, t.mat, t.sub);
            UI.studioSub = null;
        }
        const v = UI.progVista, el = h('div.pagina.sn', null, segmenti('Pagine di Progressi', [['ora', 'Ora'], ['memoria', 'Memoria'], ['esami', 'Esami']], v, x => { UI.progVista = x; UI.studioScorri = ''; disegna(); document.querySelector('main').scrollTop = 0; }), ...(v === 'esami' ? [vistaEsami()] : v === 'memoria' ? memoria() : ora()));
        const sez = UI.studioScorri, dove = sez && el.querySelector('[data-sez="' + sez + '"]');
        if (dove) {
            UI.studioScorri = '';
            requestAnimationFrame(() => dove.scrollIntoView({ block: 'start' }));
        }
        return el;
    }
    return { progressi, studio, voce, allenati };
})();
