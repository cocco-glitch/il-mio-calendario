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
        const r = FontiStudio.daIndice(l, i), c = (/^\s*(\d+(?:\.\d+)*)/.exec(l.indice[i].capitolo) || [])[1], q = c ? MappaPagine.dallIndice(l.indice, l.mappa, c) : null;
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
            return { titolo: u.titolo, tratti: [{ id: u.fileId, nome: u.nomeFile || 'PDF del piano', da: u.pagine[0], a: u.pagine[1] }] };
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
            await TestoPdf.con((await Biblioteca.file(x.id)).blob, async (d) => {
                for (let i = x.da; i <= Math.min(x.a, d.numPages) && n < MAX_PAGINE; i++, n++) {
                    passo('Leggo pagina ' + i + '…');
                    out.push('[p. ' + i + '] ' + await TestoPdf.pagina(d, i));
                }
            });
        }
        return out.join('\n');
    }
    const voce = (titolo, sotto, via, eti) => h('button.voce-lista', { type: 'button', onclick: via, 'aria-label': eti || null }, h('span.voce-corpo', null, h('span.voce-titolo', null, titolo), h('span.voce-sotto', null, sotto)));
    const apri = (p, v) => con({ t: v.t, mat: p.vincoliAI?.materiaCodice || materiaDi(v.k), p, v });
    const daLibro = (l, t) => con({ t: t || l.nome, mat: l.materia, libro: l.id, generico: !t });
    const daVoce = (l, i) => con({ t: l.indice[i].capitolo, mat: l.materia, libro: l.id, voce: i });
    const perArgomento = (t, nome) => con({ t, mat: '', nome });
    function con(c) {
        const { p, v, mat } = c, corpo = h('div.modulo.crea.qp');
        const stato = h('div.tenue.piccolo', { role: 'status', 'aria-live': 'polite' });
        const prova = (f) => Promise.resolve().then(f).catch((e) => { stato.textContent = '⚠️ ' + (e && e.message || e); });
        const vai = (f) => () => { fg.chiudi(); f(); };
        const indietro = () => h('button.btn-testo.crea-indietro', { type: 'button', onclick: inizio }, '‹ Tutti i modi');
        const diLibro = (f) => { const l = f && Stato.tutti('libro').find(x => !x.deleted && (x.pdf || []).some(d => d.id && f.tratti.some(t => t.id === d.id))); return l ? nomeMateria(l.materia) || l.materia || l.nome : ''; };
        const base = (f) => ({ ...(p && v ? { pianoId: p.id, voceId: v.k } : {}), materia: c.nome || nomeMateria(mat) || diLibro(f) });
        const primo = (ls) => (ls.find(l => l.id === c.libro) || ls[0]).id;
        const pagine = (f) => f.tratti.map(x => x.nome + ' ' + pagTesto(x.da, x.a)).join(' + ');
        const nuovo = () => CreaQuiz.nuovo({ argomento: c.t, ...base() });
        function inizio() {
            svuota(corpo);
            stato.textContent = '';
            const sessioni = p && v ? CreaQuiz.sessioniDalPiano(p, v).filter(x => x.domande.length) : [];
            const vu = v && v.uid, fatti = p && v ? CreaQuiz.tutti().filter(r => r.pianoId === p.id && (r.voceId === v.k || !!vu && (r.uid || (r.voceId || '').split('~')[2]) === vu) && r.domande.length) : [], au = c.libro ? null : automatica(p, v, mat, c.t);
            corpo.append(h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, c.t), ...(sessioni.length || fatti.length ? [h('div.tenue.piccolo', null, 'Pronti'), h('div.gruppo', null, sessioni.map(x => voce('▶ ' + x.microstep, x.domande.length + '/' + x.richieste + ' pronte · banca ' + x.disponibili, vai(() => CreaQuiz.sessione(p, v, x)), 'Avvia sessione ' + x.microstep + ' con ' + x.domande.length + ' di ' + x.richieste + ' domande pronte; banca ' + x.disponibili)), fatti.flatMap(r => {
                    const x = CreaQuiz.daRifare(r), torna = () => { };
                    return [x.viste && x.domande.length ? voce('▶ ' + r.titolo + ' · nuove o sbagliate', x.domande.length + ' di ' + r.domande.length + ': prima le mai viste, poi le sbagliate', vai(() => CreaQuiz.tentativo(r, x.domande, 'neuro', torna))) : null,
                        voce('▶ ' + r.titolo, 'Domande: ' + r.domande.length, vai(() => CreaQuiz.apri(r, torna)))];
                }))] : []), h('div.tenue.piccolo', null, 'Crea nuove domande'), h('div.gruppo', null, c.libro ? null : voce('Automatica', au ? pagine(au) : libriDi(mat).some(l => (l.indice || []).length) ? 'Cerco «' + c.t + '» nell’indice dei tuoi libri' : libriDi(mat).length ? 'Scegli le pagine del libro: il resto lo faccio io' : 'Da un testo, un appunto o dal tuo Drive', au ? () => conferma(au) : libriDi(mat).some(l => (l.indice || []).length) ? () => indice(c.t) : libriDi(mat).length ? () => manuale() : vai(nuovo)), voce('Dall’indice del libro', 'Scegli il capitolo: le pagine le trovo io', () => indice()), voce('Scelgo io le pagine', 'Un libro della Biblioteca, da pagina a pagina', () => manuale()), voce('Aggiungi PDF', 'Da Drive o dal dispositivo, anche più file insieme', aggiungi), p ? voce('Quiz già pronti su Drive', 'File «… quiz» fatti fuori dall’app', vai(() => ImportaDrive.apri())) : null), stato);
        }
        function indice(argomento = '') {
            const ls = libriDi(mat).filter(l => (l.indice || []).length);
            if (!ls.length) {
                stato.textContent = 'Nessun libro con l’indice letto: aprilo nella Biblioteca, oppure scegli tu le pagine.';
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
                    nota.textContent = 'Nessun capitolo di questo libro parla di «' + argomento + '»: scegli dall’indice completo o cerca un’altra parola.';
            }
            function disegna() {
                const l = ls.find(x => x.id === sel.value), q = nq(cerca.value);
                svuota(lista);
                if (indiceVecchio(l))
                    lista.append(h('div.tenue.piccolo', { role: 'status', style: { padding: '10px 14px' } }, AVVISO_VERSIONE));
                lista.append(...l.indice.map((x, i) => ({ x, i })).filter(({ x }) => !q || nq(x.capitolo).includes(q)).slice(0, 30)
                    .map(({ x, i }) => voce(x.capitolo, 'p. ' + x.pagina, () => prova(async () => { stato.textContent = ''; const f = await conMappa(l, i); if (f)
                    conferma(f);
                else
                    stato.textContent = 'Serve la pagina del PDF dove inizia «' + x.capitolo + '»: riprova e scrivila.'; }))));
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
            const sel = selettore(ls.map(l => [l.id, l.nome]), scelto || primo(ls), () => nota());
            const num = (eti) => h('input', { type: 'number', min: '1', inputmode: 'numeric', 'aria-label': eti }), da = num('Dalla pagina'), a = num('Alla pagina');
            const testoNota = h('div.tenue.piccolo'), lib = () => ls.find(l => l.id === sel.value);
            const mappa = () => { const m = lib().mappa || misure.get(lib().pdf); return m && m.tratti.length ? m : null; };
            const nota = () => prova(async () => {
                const l = lib(), f = l.pdf.find(x => x.id), k = l.pdf;
                if (!mappa() && f && !misure.has(k)) {
                    misure.set(k, null);
                    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
                    misure.set(k, await TestoPdf.con((await Biblioteca.file(f.id)).blob, async (d) => MappaPagine.daEtichette(await d.getPageLabels() || [])));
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
            corpo.append(indietro(), h('div.tenue.piccolo', null, 'Vanno nella Biblioteca' + (mat ? ' (' + (nomeMateria(mat) || mat) + ')' : '') + ' e restano pronti per i prossimi quiz.'), h('div.bottoni', null, file, h('button.btn', { type: 'button', onclick: () => file.click() }, 'Dal dispositivo'), h('button.btn.neutro', { type: 'button', onclick: () => prova(async () => { await ui(); fatto(await BibliotecaUI.daDrive(mat, '')); }) }, 'Da Drive')), stato);
        }
        function conferma(f) {
            svuota(corpo);
            const pag = f.tratti.reduce((s, x) => s + x.a - x.da + 1, 0);
            const n = h('input', { type: 'number', min: '1', max: '60', inputmode: 'numeric', value: String(Math.min(30, Math.max(6, pag * 2))), 'aria-label': 'Quante domande' });
            const tit = c.generico ? f.titolo : c.t;
            const via = (scrivo) => () => prova(async () => {
                const q = Math.min(60, Math.max(1, Math.round(n.valueAsNumber) || 12)), t = (await testo(f.tratti, s => { stato.textContent = s; })).slice(0, IA.gemini ? 120000 : 22000);
                if (!t.replace(/\[p\. \d+\]/g, '').trim())
                    throw new Error('queste pagine non hanno testo leggibile: fai prima l’OCR dalla Biblioteca');
                fg.chiudi();
                if (scrivo || !IA.unaChiave || Dominio.senzaAI()) {
                    CreaQuiz.leggero({ titolo: tit, testo: t, ...base(f) });
                    return;
                }
                const mcq = Math.round(q * 2 / 3), b = base(f);
                void CreaQuiz.avvia({ ...b, materia: b.materia || 'Generale', argomento: tit, cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: f.titolo, fonti: [], testoIncollato: t, nMcq: mcq, nFill: q - mcq, minuti: v && v.min });
            });
            corpo.append(indietro(), h('div.gruppo', { style: { padding: '12px 14px' } }, h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, f.titolo), h('div.tenue.piccolo', null, pagine(f) + (pag > MAX_PAGINE ? ' · leggo le prime ' + MAX_PAGINE : ''))), h('div.gruppo', null, riga('Domande', n)), h('div.bottoni', null, h('button.btn', { type: 'button', onclick: via(false) }, 'Genera il quiz'), h('button.btn.neutro', { type: 'button', onclick: via(true) }, 'Le scrivo io')), stato);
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
    return { tratti, automatica, apri, daLibro, daVoce, perArgomento };
})();
