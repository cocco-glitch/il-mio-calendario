"use strict";
const Crea = (() => {
    const COSE = [
        ['quiz', 'Quiz', 'Scelta multipla e completamenti'],
        ['carte', 'Flashcard', 'Domanda e risposta, con i ripassi'],
        ['appunti', 'Appunti', 'Una pagina, anche scritta a penna'],
        ['mappe', 'Mappa', 'Rettangoli e legami: li scrivi tu'],
    ];
    function fonti(cosa, d) {
        const piani = d.piani.map(p => ({ k: 'piano', id: p.id, titolo: p.titolo, sotto: 'Tutte le unità, con pagine e livelli' }));
        const libri = d.libri.map(l => ({ k: 'libro', id: l.id, titolo: l.nome, sotto: 'Libro della Biblioteca · ' + l.materia }));
        if (d.altri)
            libri.push({ k: 'altro', titolo: 'Un altro libro…', sotto: 'Tutta la Biblioteca' });
        const appunti = d.appunti.map(a => ({ k: 'appunto', id: a.id, titolo: a.titolo || 'Appunto senza titolo', sotto: 'Dal testo del tuo appunto' }));
        const mappe = (s) => (d.mappe || []).map(m => ({ k: 'mappa', id: m.id, titolo: m.titolo || 'Mappa senza titolo', sotto: s }));
        if (cosa === 'mappe')
            return [{ k: 'vuoto', titolo: 'Mappa vuota', sotto: 'Parti dall’argomento centrale' }, { k: 'concetti', titolo: 'Dai concetti dei quiz', sotto: 'Scegli il libro: la mappa nasce già colorata' },
                ...libri.filter(l => l.k === 'altro' || d.libri.some(x => x.id === l.id && x.indice)).map(l => l.k === 'altro' ? l : ({ ...l, sotto: 'Dai titoli dell’indice · ' + l.sotto.split(' · ')[1] }))];
        if (cosa === 'quiz')
            return [...piani, ...libri, ...mappe('Dal testo della tua mappa'), { k: 'argomento', titolo: 'Un argomento', sotto: 'Dall’indice, dalle pagine o dal tuo Drive' }, { k: 'importa', titolo: 'Quiz già pronti su Drive', sotto: 'File «… quiz» fatti fuori dall’app' }];
        if (cosa === 'carte')
            return [...appunti, ...mappe('Un concetto per carta, senza AI'), { k: 'mazzo', titolo: 'Le scrivo io', sotto: 'Un mazzo nuovo, carta per carta' }, { k: 'importa', titolo: 'Da file', sotto: 'Anki, Quizlet, Markdown o JSON' }];
        return [{ k: 'vuoto', titolo: 'Pagina nuova', sotto: 'Vuota o da un modello' }, ...libri.map(l => l.k === 'altro' ? l : ({ ...l, sotto: 'Appunti sul libro · ' + l.sotto.split(' · ')[1] }))];
    }
    const voce = (titolo, sotto, via, ico) => h('button.voce-lista', { type: 'button', onclick: via }, ico ? icona(ico, 20) : null, h('span.voce-corpo', null, h('span.voce-titolo', null, titolo), h('span.voce-sotto', null, sotto)));
    function dati() {
        const piani = Studio.pkPiani().filter(p => p.origine === 'ai_neuro');
        const tutti = libriScelta(), libri = tutti.slice(0, tutti.length > 6 ? 5 : 6);
        const appunti = Stato.tutti('appunto').filter(a => !a.deleted && a.testo.trim()).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 6);
        const mappe = Stato.tutti('mappa').filter(m => !m.deleted && m.nodi.some(n => n.padre !== null && n.t.trim())).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 3);
        return { piani, libri: libri.map(l => ({ id: l.id, nome: l.nome, materia: nomeMateria(l.materia), indice: !!(l.indice || []).length })), appunti, altri: tutti.length > libri.length,
            mappe: mappe.map(m => ({ id: m.id, titolo: m.titolo })) };
    }
    function esegui(cosa, f) {
        if (f.k === 'altro') {
            void scegliLibro('Scegli il libro').then(l => { if (l)
                esegui(cosa, { k: 'libro', id: l.id, titolo: l.nome, sotto: '' }); });
            return;
        }
        const libro = f.id ? Stato.prendi(f.id) : undefined, ap = f.id ? Stato.prendi(f.id) : undefined, mp = f.k === 'mappa' && f.id ? Stato.prendi(f.id) : undefined;
        if (cosa === 'mappe' && f.k === 'concetti') {
            void scegliLibro('Concetti di quale libro?').then(l => { if (l) {
                vai('appunti');
                apriMappaConcetti(l.id);
            } });
            return;
        }
        if (cosa === 'mappe') {
            vai('appunti');
            if (f.k === 'libro' && libro)
                apriMappaLibro(libro.id);
            else
                apriMappa();
            return;
        }
        if (mp) {
            daMappa(cosa, mp);
            return;
        }
        if (cosa === 'quiz') {
            if (f.k === 'piano')
                conStrumentiQuiz(() => CodaQuizUI.apri({ pianoId: f.id }));
            else if (f.k === 'libro' && libro)
                CreaQuiz.perLibro(libro);
            else if (f.k === 'importa')
                ImportaDrive.apri();
            else
                CreaQuiz.perArgomento('');
        }
        else if (cosa === 'carte') {
            if (f.k === 'appunto' && ap)
                void aiDomande(ap, righe => { const a = Stato.prendi(ap.id) || ap; a.testo = a.testo.replace(/\s*$/, '') + '\n\n## Domande\n' + righe.join('\n') + '\n'; const r = Appunti.salva(a); avviso('🃏 ' + (r[0] || righe.length) + ' flashcard create da «' + (a.titolo || 'appunto') + '».'); disegna(); });
            else if (f.k === 'mazzo')
                void chiedi('Nome del mazzo', [{ testo: 'Crea', valore: '' }], 'Es. «2.2.4 Calore latente» per collegarlo allo step.', '').then(n => { if (n) {
                    const m = Carte.nuovoMazzo(n);
                    disegna();
                    editorCarta(m.id);
                } });
            else
                void importaCarte();
        }
        else
            apriAppunto(undefined, libro ? { titolo: 'Appunti · ' + libro.nome } : {});
    }
    function daMappa(cosa, m) {
        const l = m.fonte ? Stato.prendi(m.fonte.libro) : undefined;
        if (cosa === 'quiz')
            void conMappe().then(() => {
                if (m.nodi.filter(n => n.t.trim()).length < 3) {
                    avviso('La mappa è troppo corta per un quiz: scrivi almeno due concetti oltre al centro.');
                    return;
                }
                void CreaQuiz.nuovo({ argomento: m.titolo, testoIncollato: MappaModello.testo(m), materia: l ? l.materia : '' });
            }, () => avviso('Mappa non disponibile: controlla la connessione.'));
        else
            void conMappaConcetti().then(() => {
                const n = MappaConcetti.ricorda(m, m.nodi.map(x => x.id));
                avviso(n ? plurale(n, 'flashcard', 'flashcard') + ' dalla mappa «' + m.titolo + '»: le trovi in Flashcard › Mappe.' : 'La mappa è vuota: scrivi prima qualche concetto.');
            }, () => avviso('Mappa non disponibile: controlla la connessione.'));
    }
    function apri(cosa) {
        const corpo = h('div.modulo.crea');
        let fg;
        const passo1 = () => { svuota(corpo); corpo.append(h('div.tenue.piccolo', null, 'Cosa vuoi creare?'), h('div.gruppo', null, COSE.map(([k, t, s]) => voce(t, s, () => passo2(k), k === 'quiz' ? 'ai' : k === 'carte' ? 'carte' : k === 'mappe' ? 'mappa' : 'appunti')))); };
        const passo2 = (k) => {
            svuota(corpo);
            const nome = COSE.find(c => c[0] === k)[1], lista = fonti(k, dati());
            corpo.append(h('button.btn-testo.crea-indietro', { type: 'button', onclick: passo1 }, '‹ ' + nome + ' · cambia'), h('div.tenue.piccolo', null, 'Da dove parto?'), h('div.gruppo', null, lista.map(f => voce(f.titolo, f.sotto, () => { fg.chiudi(); esegui(k, f); }))));
        };
        fg = foglio({ titolo: 'Crea', corpo });
        if (cosa)
            passo2(cosa);
        else
            passo1();
    }
    function avanzati() {
        const via = (f) => () => { fg.chiudi(); conStrumentiQuiz(f); };
        const fg = foglio({ titolo: 'Strumenti avanzati', corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Per chi vuole controllare ogni passo. Per creare e basta usa «Crea».'), h('div.gruppo', null, [['🏗️ Centro di creazione', 'I quiz di uno step con l’AI, passo per passo', () => CentroUI.apri()], ['⚙️ Genera quiz in app', 'Coda di generazione, quote e provider AI', () => CodaQuizUI.apri()]]
                .map(([t, s, f]) => h('button.voce-lista', { type: 'button', onclick: via(f) }, h('span.voce-corpo', null, h('span.voce-titolo', null, t), h('span.voce-sotto', null, s)))))) });
    }
    function quizCreati() {
        const v = visore('✨ Quiz creati in app', () => { });
        const lista = CreaQuiz.tutti();
        const menu = (r) => [
            r.domande.length ? { t: 'Esporta quiz', ic: 'carica', f: () => QuizApp.esporta(r.domande, 'tutti', r.titolo, Dominio.archetipoMateria(r.materia)) } : null,
            { t: 'Rinomina', ic: 'matita', f: () => r.ripresa ? avviso('Rinominalo quando la generazione è finita.') : void chiedi('Rinomina il quiz', [{ testo: 'Salva', valore: '' }], '', r.titolo).then(t => {
                    const x = Stato.prendi(r.id);
                    if (x && t?.trim()) {
                        void Stato.salva({ ...x, titolo: t.trim() });
                        v.chiudi();
                        quizCreati();
                    }
                }) },
            { t: 'Elimina…', ic: 'cestino', pericolo: true, f: () => void chiedi('Eliminare «' + r.titolo + '»?', [{ testo: 'Elimina', valore: '1', pericolo: true }]).then(s => { if (s) {
                    Stato.elimina(r.id);
                    void ArchivioQuiz.migra();
                    v.chiudi();
                    quizCreati();
                } }) }
        ];
        v.corpo.append(h('div.pagina', null, h('div.bottoni', null, h('button.btn', { onclick: () => { v.chiudi(); apri('quiz'); } }, '＋ Crea un quiz')), lista.length ? h('div.chips', null, h('span.piccolo', null, 'Esporta:'), ...[['errori', 'Errori'], ['illusione', 'Illusioni'], ['bloom3', 'Bloom ≥ 3']].map(([fx, n]) => h('button.chip', { onclick: () => QuizApp.esporta(lista.flatMap(r => r.domande), fx, 'Quiz creati in app', Dominio.archetipoMateria(lista[0] ? lista[0].materia : '')) }, n))) : null, lista.length ? h('div.lista', null, ...lista.map(r => {
            const st = QuizApp.stat(r.id);
            const ultima = st.length ? { ok: st.filter(x => x.esito).length, n: st.length } : null;
            return h('div.qc-riga', null, lungo(h('button.voce-lista', { onclick: () => { v.chiudi(); CreaQuiz.apri(r); } }, h('span.voce-corpo', null, h('span.voce-titolo', null, '✨ ' + r.titolo), h('span.voce-sotto', null, r.materia + (r.ripresa ? ' · Generazione da riprendere' : '') + ' · ' + r.domande.length + (r.domande.length === 1 ? ' domanda' : ' domande') + (r.daRivedere?.length ? ' · ' + r.daRivedere.length + ' in coda' : '')
                + (r.creato && !isNaN(Date.parse(r.creato)) ? ' · ' + new Date(r.creato).toLocaleDateString('it-IT') : '')
                + (ultima ? ' · ultime risposte: ' + ultima.ok + (ultima.ok === 1 ? ' giusta' : ' giuste') + ' su ' + ultima.n : '')
                + (r.fonti.length ? ' · fonti: ' + r.fonti.map(f => f.nome + (f.pagine ? ' p. ' + f.pagine.split(',').slice(0, 4).join(',') + (f.pagine.split(',').length > 4 ? '…' : '') : '')).join('; ') : '')))), () => menu(r), r.titolo), tendina('⋯', () => menu(r).map(x => x && { testo: x.t, azione: x.f, pericolo: x.pericolo }), 'Azioni: ' + r.titolo));
        })) : vuoto('Nessun quiz creato in app per ora.')));
    }
    return { COSE, fonti, apri, avanzati, quizCreati };
})();
