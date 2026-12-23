"use strict";
const QuizPiano = (() => {
    const MAX_PAGINE = 40, misure = new WeakMap();
    const nq = (s) => norm(s).replace(/\s+/g, ' ').trim();
    const libriDi = (m) => { const t = libriScelta({ materia: m }), s = t.filter(l => stessaMateria(l.materia, m)); return s.length ? s : t; };
    function tratti(l, da, a) {
        let fine = 0;
        const seg = l.pdf.filter(f => f.id).map(f => { const base = f.segmentoDa ? f.segmentoDa - 1 : fine; fine = base + (f.pagine || 1e4); return { f, base, fine }; });
        return seg.flatMap(({ f, base, fine: ultima }, i) => {
            const d = Math.max(da, base + 1), b = Math.min(a, seg[i + 1] ? seg[i + 1].base : ultima);
            return d <= b ? [{ id: f.id, nome: f.nome, da: d - base, a: b - base }] : [];
        });
    }
    function daVoceIndice(l, i) {
        const r = FontiStudio.daIndice(l, i), q = MappaPagine.dallIndice(l.indice, l.mappa, l.indice[i].capitolo);
        let t = r.intervalli.map(x => ({ id: (l.pdf.find(f => f.nome === x.file) || {}).id, nome: x.file, da: x.da, a: x.a })).filter(x => x.id);
        if (!t.length && q && q.pdfDa)
            t = tratti(l, q.pdfDa, q.pdfDa + 19);
        return t.length ? { titolo: l.indice[i].capitolo, tratti: t } : null;
    }
    async function conMappa(l, i) {
        await caricaFontiStudio();
        l = Stato.prendi(l.id) || l;
        const f = daVoceIndice(l, i);
        if (f)
            return f;
        await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
        return daVoceIndice(await Biblioteca.assicuraMappa(l, undefined, i), i);
    }
    function automatica(p, v, mat, tit = v ? v.t : '') {
        const u = p && v && (p.unita || []).find(x => x.uid === v.uid);
        if (u && u.fileId && u.pagine)
            return { titolo: u.titolo, tratti: [trattoUnita(p, u)] };
        const t = nq(tit);
        for (const l of libriDi(mat)) {
            const i = (l.indice || []).findIndex(x => t.length > 3 && nq(x.capitolo.replace(/^\s*[\d.]+\s*/, '')) === t);
            const f = i >= 0 ? daVoceIndice(l, i) : null;
            if (f)
                return f;
        }
        return null;
    }
    async function testo(t, passo) {
        await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
        const out = [];
        let n = 0;
        for (const x of t) {
            if (n >= MAX_PAGINE)
                break;
            passo('Scarico «' + x.nome + '»…');
            const b = await pdfOTesto(Biblioteca.file(x.id).then(r => r.blob), Biblioteca.pdfDi(x.id) || x, passo);
            for (const [i, s] of await pagineDi(b, x.da, Math.min(x.a, x.da + MAX_PAGINE - n - 1), passo)) {
                out.push('[p. ' + i + '] ' + s);
                n++;
            }
        }
        return out.join('\n');
    }
    const st = (d) => { const x = Stato.prendi('sq-' + d.id); return x && !x.deleted && x.n ? x : null; };
    function daRifare(r) {
        const viste = r.domande.filter(st).length, mai = r.domande.filter(d => !st(d)), errate = r.domande.filter(d => st(d) && !st(d).esito);
        return { domande: [...mai, ...errate], viste };
    }
    const BLOOM = ['', 'richiamo', 'comprensione', 'applicazione', 'analisi'];
    function perLivello(dom, L, n = 20, F = L) {
        const r = F > L, a = r || L < 4 ? L : 4, b = r ? F : L < 4 ? L + 1 : 3, c = r ? (a + b) / 2 : L < 4 ? L + .5 : 3.75, nl = [];
        const x = dom.map((d, i) => { const v = Neuro.bloom(d), s = st(d); return { d, i, v, k: Math.abs(v - c), f: (v - a) * (v - b) <= 0, s: s ? s.esito ? 2 : 1 : 0, u: s ? s.ultima : '' }; });
        const ord = (p, q) => p.s - q.s || (p.u < q.u ? -1 : p.u > q.u ? 1 : 0) || p.i - q.i;
        if (r)
            x.filter(z => z.f).sort(ord).map(y => y.k = (nl[y.v] = -~nl[y.v]) * 9 + y.v);
        const A = x.filter(y => y.f).sort((p, q) => p.s - q.s || p.k - q.k || ord(p, q)), B = x.filter(y => !y.f).sort((p, q) => p.k - q.k || p.v - q.v || ord(p, q));
        const nf = Math.min(A.length, Math.max(Math.ceil(n * .7), n - B.length)), nb = Math.min(B.length, n - nf), t = nf + nb, out = [];
        for (let j = 0, ia = 0, ib = 0; j < t; j++)
            out.push(ib < nb && Math.floor((j + 1) * nb / t) > ib ? B[ib++].d : A[ia++].d);
        return { domande: out, fascia: nf, stimate: A.slice(0, nf).filter(y => y.v !== Number(y.d.bloomLevel)).length, a, b };
    }
    const voce = (titolo, sotto, via, eti) => h('button.voce-lista', { type: 'button', onclick: via, 'aria-label': eti || null }, h('span.voce-corpo', null, h('span.voce-titolo', null, titolo), h('span.voce-sotto', null, sotto)));
    const apri = (p, v) => con({ t: v.t, mat: p.vincoliAI?.materiaCodice || materiaDi(v.k), p, v });
    const daLibro = (l, t) => con({ t: t || l.nome, mat: l.materia, libro: l.id, generico: !t });
    const daVoce = (l, i) => con({ t: l.indice[i].capitolo, mat: l.materia, libro: l.id, voce: i });
    const perArgomento = (t, nome) => con({ t, mat: '', nome });
    function con(c) {
        const { p, v, mat } = c, corpo = h('div.modulo.crea.qp');
        const stato = h('div.tenue.piccolo', { role: 'status', 'aria-live': 'polite' });
        const letti = new Set();
        const prova = (f) => Promise.resolve().then(f).catch((e) => { stato.textContent = '⚠️ ' + (e && e.message || e); });
        const vai = (f) => () => { fg.chiudi(); f(); };
        const indietro = () => h('button.btn-testo.crea-indietro', { type: 'button', onclick: inizio }, '‹ Tutti i modi');
        const diLibro = (f) => { const l = f && Stato.tutti('libro').find(x => !x.deleted && (x.pdf || []).some(d => d.id && f.tratti.some(t => t.id === d.id))); return l ? nomeMateria(l.materia) || l.materia || l.nome : ''; };
        const base = (f) => ({ ...(p && v ? { pianoId: p.id, voceId: v.k } : {}), materia: c.nome || nomeMateria(mat) || diLibro(f) });
        const primo = (ls) => (ls.find(l => l.id === c.libro) || ls[0]).id;
        const pagine = (f) => f.tratti.map(x => x.nome + ' ' + pagTesto(x.da, x.a)).join(' + ');
        function inizio() {
            svuota(corpo);
            stato.textContent = '';
            const sessioni = p && v ? CreaQuiz.sessioniDalPiano(p, v).filter(x => x.domande.length) : [];
            const fatti = p && v ? quizUnita(p, v) : [], au = c.libro ? null : automatica(p, v, mat, c.t);
            const L = v && !v.isRipassoFSRS && Number(v.livelloCognitivo) || 0, LF = L && Math.max(L, Number(v.livelloFino) || L), LT = 'L' + L + (LF > L ? '–L' + LF : '');
            corpo.append(h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, c.t), ...(sessioni.length || fatti.length ? [h('div.tenue.piccolo', null, 'Pronti'), h('div.gruppo', null, sessioni.map(x => voce('▶ ' + x.microstep, x.domande.length + '/' + x.richieste + ' pronte · banca ' + x.disponibili, vai(() => CreaQuiz.sessione(p, v, x)), 'Avvia sessione ' + x.microstep + ' con ' + x.domande.length + ' di ' + x.richieste + ' domande pronte; banca ' + x.disponibili)), fatti.flatMap(r => {
                    const x = daRifare(r), y = L > 0 && L < 5 ? perLivello(r.domande, L, 20, LF) : null, f = y && y.fascia, n = y && y.domande.length, torna = () => { };
                    const rr = ([y && n < r.domande.length ? ['Livello ' + LT, ' · ' + LT, n + ' domande: ' + f + ' di ' + BLOOM[y.a] + (LF > L ? '–' : ' o ') + BLOOM[y.b] + (f < n ? ', ' + (n - f) + ' di altri livelli' : '')
                                + (y.stimate ? ' · ' + y.stimate + ' a livello stimato' : ''), vai(() => CreaQuiz.tentativo(r, y.domande, 'neuro', torna))]
                            : x.viste && x.domande.length ? ['Nuove o sbagliate', ' · nuove o sbagliate', x.domande.length + ' di ' + r.domande.length + ': prima le mai viste, poi le sbagliate', vai(() => CreaQuiz.tentativo(r, x.domande, 'neuro', torna))] : null,
                        ['Tutto il quiz', '', 'Domande: ' + r.domande.length, vai(() => CreaQuiz.apri(r, torna))]].filter(Boolean));
                    const m = () => [...rr.map(([t, , , g]) => ({ t, f: g })),
                        { t: 'Esporta quiz', ic: 'carica', f: () => QuizApp.esporta(r.domande, 'tutti', r.titolo, Dominio.archetipoMateria(r.materia)) },
                        { t: 'Elimina…', ic: 'cestino', pericolo: true, f: () => void chiedi('Eliminare «' + r.titolo + '»?', [{ testo: 'Elimina', valore: '1', pericolo: true }]).then(z => { if (z) {
                                Stato.elimina(r.id);
                                void ArchivioQuiz.migra();
                                inizio();
                            } }) }];
                    return rr.map(([, e, s, g]) => lungo(voce('▶ ' + r.titolo + e, s, g), m, r.titolo));
                }))] : []), h('div.tenue.piccolo', null, 'Crea nuove domande'), h('div.gruppo', null, c.libro || (!au && !libriDi(mat).length) ? null : voce('Automatica', au ? pagine(au) : libriDi(mat).some(l => (l.indice || []).length) ? 'Cerco «' + c.t + '» nell’indice dei tuoi libri' : 'Scegli le pagine del libro: il resto lo faccio io', au ? () => conferma(au) : libriDi(mat).some(l => (l.indice || []).length) ? () => indice(c.t) : () => manuale()), voce('Dall’indice del libro', 'Scegli il capitolo: le pagine le trovo io', () => indice()), voce('Scelgo io le pagine', 'Un libro della Biblioteca, da pagina a pagina', () => manuale()), voce('Aggiungi PDF', 'Da Drive o dal dispositivo, anche più file', aggiungi), p ? voce('Da un appunto', 'Il testo di un tuo appunto, quiz legato a questa voce', () => appunti()) : null), stato);
            if (fatti.length && (!navigator.webdriver || window.__aiutiAuto))
                setTimeout(() => conAiuti(() => Aiuti.uno('lungoquizvoce'), true), 700);
        }
        function appunti() {
            const corto = (t) => { const x = t.replace(/^[\s#>*-]+/gm, '').replace(/\s+/g, ' ').trim(); return x.length > 60 ? x.slice(0, 59) + '…' : x; };
            const aps = Appunti.tutti().filter(a => (a.testo || '').trim());
            if (!aps.length) {
                stato.textContent = 'Nessun appunto con del testo: scrivilo in Appunti, poi torna qui.';
                return;
            }
            const k = v?.k, vu = v && v.uid, sua = (a) => !!k && !!a.sub && (a.sub === k || !!vu && a.sub.split('~')[2] === vu);
            const ord = [...aps.filter(sua), ...aps.filter(a => !sua(a))].slice(0, 40);
            svuota(corpo);
            stato.textContent = '';
            corpo.append(indietro(), h('div.gruppo', null, ord.map(a => voce(a.titolo || 'Appunto senza titolo', (sua(a) ? 'Di questa voce · ' : '') + corto(a.testo), vai(() => {
                const b = base();
                if (IA.unaChiave && !Dominio.senzaAI())
                    CreaQuiz.daTesto({ ...b, materia: b.materia || 'Generale', argomento: a.titolo || c.t, testoIncollato: a.testo });
                else
                    CreaQuiz.leggero({ ...b, titolo: a.titolo || c.t, appunto: a.id });
            })))), stato);
        }
        function indice(argomento = '') {
            const ls = libriDi(mat).filter(l => (l.indice || []).length), senza = libriDi(mat).filter(l => !(l.indice || []).length && l.pdf.some(f => f.id) && !letti.has(l.id));
            const daLeggere = senza.filter(l => l.id === c.libro).concat(ls.length ? [] : senza.filter(l => l.id !== c.libro)).slice(0, 3);
            if (daLeggere.length) {
                void prova(async () => {
                    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
                    for (const l of daLeggere) {
                        letti.add(l.id);
                        stato.textContent = 'Leggo l’indice di «' + l.nome + '»…';
                        await Biblioteca.estraiIndice(l).catch(() => []);
                    }
                    stato.textContent = libriDi(mat).some(l => (l.indice || []).length) ? '' : 'Non trovo l’indice nel PDF: scegli tu le pagine.';
                    if (!stato.textContent)
                        indice(argomento);
                });
                return;
            }
            if (!ls.length) {
                stato.textContent = 'Nessun libro con l’indice letto: aprilo nella Biblioteca, oppure scegli tu le pagine.';
                return;
            }
            if (typeof IndiceArgomenti === 'undefined') {
                void prova(() => caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined').then(() => indice(argomento)));
                return;
            }
            svuota(corpo);
            const lista = h('div.gruppo.qp-indice'), nota = h('div.tenue.piccolo', { role: 'status' });
            const sel = selettore(ls.map(l => [l.id, l.nome]), primo(ls), () => { nota.textContent = ''; disegna(); });
            const cerca = h('input', { type: 'search', placeholder: 'Cerca un capitolo', 'aria-label': 'Cerca nell’indice del libro', oninput: () => { nota.textContent = ''; disegna(); } });
            const parole = nq(argomento).split(/[^a-z0-9]+/).filter(w => w.length >= 4);
            if (parole.length) {
                const l0 = ls.find(x => x.id === sel.value), punti = (t) => parole.filter(w => nq(t).includes(w)).length;
                const best = l0.indice.reduce((b, x, i) => punti(x.capitolo) > b.p ? { p: punti(x.capitolo), i } : b, { p: 0, i: -1 });
                if (best.i >= 0)
                    cerca.value = l0.indice[best.i].capitolo.replace(/^\s*[\d.]+\s*/, '');
                else
                    nota.textContent = 'Nessun capitolo di questo libro parla di «' + argomento + '»: scegli dall’indice o cerca un’altra parola.';
            }
            function disegna() {
                const l = ls.find(x => x.id === sel.value), q = nq(cerca.value);
                svuota(lista);
                if (indiceVecchio(l))
                    lista.append(h('div.tenue.piccolo', { role: 'status', style: { padding: '10px 14px' } }, AVVISO_VERSIONE));
                lista.append(...l.indice.map((x, i) => ({ x, i })).filter(({ x }) => !q || nq(x.capitolo).includes(q)).slice(0, 30)
                    .map(({ x, i }) => voce(x.capitolo, pagineArgomento(l.indice, i, IndiceArgomenti.fine(l.indice, i), l), () => prova(async () => {
                    stato.textContent = '';
                    const f = await conMappa(l, i);
                    if (f)
                        conferma(f);
                    else {
                        manuale(l.id);
                        stato.textContent = 'Non trovo nel PDF le pagine di «' + x.capitolo + '»: scrivi da quale a quale pagina.';
                    }
                }))));
                if (!lista.querySelector('.voce-lista'))
                    lista.append(h('div.tenue.piccolo', { style: { padding: '10px 14px' } }, 'Nessun capitolo con queste parole.'));
            }
            corpo.append(indietro(), h('div.gruppo', null, riga('Libro', sel)), nota, cerca, lista, stato);
            disegna();
        }
        function manuale(scelto) {
            const ls = libriDi(mat);
            if (!ls.length) {
                aggiungi();
                return;
            }
            svuota(corpo);
            stato.textContent = '';
            const sel = selettore(ls.map(l => [l.id, l.nome]), scelto || primo(ls), () => nota());
            const num = (eti) => h('input', { type: 'number', min: '1', inputmode: 'numeric', 'aria-label': eti }), da = num('Dalla pagina'), a = num('Alla pagina');
            const testoNota = h('div.tenue.piccolo'), lib = () => ls.find(l => l.id === sel.value);
            const mappa = () => { const m = lib().mappa || misure.get(lib().pdf); return m && m.tratti.length ? m : null; };
            const nota = () => prova(async () => {
                const l = lib(), f = l.pdf.find(x => x.id), k = l.pdf;
                if (!mappa() && f && !misure.has(k)) {
                    misure.set(k, null);
                    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
                    const e = await etichettePdf(Biblioteca.file(f.id).then(r => r.blob), f);
                    misure.set(k, e && MappaPagine.daEtichette(e));
                }
                if (l === lib())
                    testoNota.textContent = mappa() ? 'Pagine stampate sul libro.' : 'Pagine del PDF (mappa del libro non pronta).';
            });
            const avanti = () => nota().then(() => {
                const x = da.valueAsNumber, y = a.valueAsNumber || x, m = mappa();
                if (!(x >= 1) || y < x) {
                    stato.textContent = 'Indica da che pagina a che pagina.';
                    return;
                }
                const pa = m ? MappaPagine.aPdf(m, x) : x, pb = m ? MappaPagine.aPdf(m, y) : y;
                const t = pa != null && pb != null ? tratti(lib(), pa, pb) : [];
                if (!t.length) {
                    stato.textContent = 'Queste pagine non sono nel libro.';
                    return;
                }
                conferma({ titolo: lib().nome + ', ' + pagTesto(x, y), tratti: t });
            });
            corpo.append(indietro(), h('div.gruppo', null, riga('Libro', sel), riga('Dalla pagina', da), riga('Alla pagina', a)), testoNota, h('div.bottoni', null, h('button.btn', { type: 'button', onclick: avanti }, 'Avanti')), stato);
            nota();
        }
        function aggiungi() {
            svuota(corpo);
            const ui = () => caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined').then(() => caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined'));
            const fatto = (r) => {
                if (r.note.length)
                    avviso(r.note.join('. ') + '.');
                const ls = libriDi(mat), l = r.ids.map(id => ls.find(x => x.pdf.some(f => f.id === id))).find(Boolean);
                if (l)
                    manuale(l.id);
                else
                    stato.textContent = 'Nessun PDF aggiunto.';
            };
            const file = h('input', { type: 'file', accept: 'application/pdf', multiple: true, hidden: true, onchange: () => prova(async () => {
                    const fs = Array.from(file.files || []);
                    file.value = '';
                    if (!fs.length)
                        return;
                    stato.textContent = 'Leggo ' + fs.length + ' PDF…';
                    await ui();
                    fatto(await BibliotecaUI.daDispositivo(fs, mat, ''));
                }) });
            corpo.append(indietro(), h('div.tenue.piccolo', null, 'Vanno nella Biblioteca' + (mat ? ' (' + (nomeMateria(mat) || mat) + ')' : '') + ' e restano pronti per altri quiz.'), h('div.bottoni', null, file, h('button.btn', { type: 'button', onclick: () => file.click() }, 'Dal dispositivo'), h('button.btn.neutro', { type: 'button', onclick: () => prova(async () => { await ui(); fatto(await BibliotecaUI.daDrive(mat, '')); }) }, 'Da Drive')), stato);
        }
        function conferma(f) {
            svuota(corpo);
            const pag = f.tratti.reduce((s, x) => s + x.a - x.da + 1, 0);
            const n = h('input', { type: 'number', min: '1', max: '60', inputmode: 'numeric', value: String(Math.min(30, Math.max(6, pag * 2))), 'aria-label': 'Quante domande' });
            const ai = IA.unaChiave && !Dominio.senzaAI(), col = selettore([['0', 'Nessuno'], ['1', '1'], ['2', '2'], ['3', '3']], '0'), prob = selettore([['0', 'Nessuno'], ['1', '1'], ['2', '2'], ['3', '3']], '0');
            const tit = c.generico ? f.titolo : c.t;
            const via = (scrivo) => () => prova(async () => {
                const q = Math.min(60, Math.max(1, Math.round(n.valueAsNumber) || 12)), t = (await testo(f.tratti, s => { stato.textContent = s; })).slice(0, IA.gemini || IA.claude ? 120000 : 22000);
                if (!t.replace(/\[p\. \d+\]/g, '').trim())
                    throw new Error('queste pagine non hanno testo leggibile: fai prima l’OCR dalla Biblioteca');
                fg.chiudi();
                if (scrivo || !ai) {
                    CreaQuiz.leggero({ titolo: tit, testo: t, ...base(f) });
                    return;
                }
                const mcq = Math.round(q * 2 / 3), nAbb = Math.min(mcq, +col.value), nNum = Math.min(mcq - nAbb, +prob.value), b = base(f);
                void CreaQuiz.avvia({ ...b, materia: b.materia || 'Generale', argomento: tit, cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: f.titolo, fonti: [], testoIncollato: t, nMcq: mcq - nAbb - nNum, nFill: q - mcq, nAbb, nNum, minuti: v && v.min });
            });
            corpo.append(indietro(), h('div.gruppo', { style: { padding: '12px 14px' } }, h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, f.titolo), h('div.tenue.piccolo', null, pagine(f) + (pag > MAX_PAGINE ? ' · leggo le prime ' + MAX_PAGINE : ''))), h('div.gruppo', null, riga('Domande', n), ai ? riga('Di cui Collegamento', col) : null, ai ? riga('Di cui con calcolo', prob) : null), h('div.bottoni', null, h('button.btn', { type: 'button', onclick: via(false) }, 'Genera il quiz'), h('button.btn.neutro', { type: 'button', onclick: via(true) }, 'Le scrivo io')), stato);
        }
        const fg = foglio({ titolo: 'Quiz · ' + (v ? Studio.etichetta(v.k) : c.t), corpo });
        const lv = c.voce != null ? Stato.prendi(c.libro || '') : undefined;
        if (lv)
            prova(async () => { const f = await conMappa(lv, c.voce).catch((e) => { console.warn('Quiz dal capitolo', e); return null; }); if (f)
                conferma(f);
            else
                inizio(); });
        else
            inizio();
    }
    return { tratti, automatica, apri, daLibro, daVoce, perArgomento, interni: { perLivello, daRifare, testo } };
})();
