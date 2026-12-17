"use strict";
const Mascotte = (() => {
    const K = 'imc-mascotte';
    const ls = (k) => { try {
        return localStorage.getItem(k) || '';
    }
    catch (_) {
        return '';
    } };
    const scrivi = (k, v) => { try {
        if (v)
            localStorage.setItem(k, v);
        else
            localStorage.removeItem(k);
    }
    catch (_) { } };
    const SVG = '<svg viewBox="-2 -3 104 108" aria-hidden="true"><g class="m-t"><path class="m-g" d="M43 76h14v28l-7-5.5-7 5.5Z"/>'
        + '<circle class="m-b" cx="50" cy="57" r="29"/><circle class="m-a" cx="50" cy="57" r="29"/>'
        + '<g class="m-o"><path class="m-l" data-v="neutra felice confusa" d="M32 61Q39 50.5 46 61"/><path class="m-l" data-v="neutra felice" d="M54 61Q61 50.5 68 61"/>'
        + '<path class="m-p" data-v="ascolto pensa errore legge" d="M34.5 58a4.5 4.5 0 0 0 9 0a4.5 4.5 0 0 0-9 0m22 0a4.5 4.5 0 0 0 9 0a4.5 4.5 0 0 0-9 0"/><path class="m-l" data-v="confusa" d="M54 59q3.5-5 7 0t7 0"/></g>'
        + '<path class="m-l" data-v="felice" d="M44.5 68.5Q50 73.5 55.5 68.5"/>'
        + '<path class="m-l m-s" data-v="errore" d="M43.5 71.5q1.6-2.4 3.25 0t3.25 0 3.25 0 3.25 0"/><path class="m-l m-s" data-v="pensa" d="M47 70.5h7"/><path class="m-l m-s" data-v="confusa" d="M45 71.5l9-2.2"/></g>'
        + '<path class="m-l m-x" data-v="ascolto" d="M5 48Q.5 57 5 66M95 48Q99.5 57 95 66"/><path class="m-l m-x m-e" data-v="errore" d="M90 10v8m0 5v.1"/></svg>';
    let vivo = false, faccia = 'neutra', tLegge = 0;
    const tasti = new Set();
    function figura() {
        const d = h('span.masc', { 'data-s': faccia });
        d.innerHTML = SVG;
        d.append(h('img.m-anello', { src: 'wind-anello.png', alt: '', draggable: 'false' }));
        return d;
    }
    function umore(f) { faccia = f; document.querySelectorAll('.masc').forEach(m => m.setAttribute('data-s', f)); }
    const lettore = () => typeof Lettore !== 'undefined' && document.querySelector('dialog.visore[open]') ? Lettore.ora() : null;
    if (typeof document !== 'undefined')
        document.addEventListener('lettore-pagina', () => {
            if (/ascolto|pensa/.test(faccia))
                return;
            umore('legge');
            clearTimeout(tLegge);
            tLegge = window.setTimeout(() => faccia === 'legge' && umore('neutra'), 1200);
        });
    const conPagina = (t, ctx) => ctx.pagina?.img?.length
        ? [{ type: 'text', text: t }, ...ctx.pagina.img.map(url => ({ type: 'image_url', image_url: { url } }))] : t;
    async function contesto() {
        const c = { dove: UI.scheda }, l = lettore();
        if (l) {
            try {
                const n = l.pagina(), t = await l.testo(n).catch(() => '');
                if (l !== lettore() || n !== l.pagina())
                    return c;
                c.pagina = { libro: l.libro, n, testo: t.slice(0, 6000) };
                c.dove = 'lettore PDF';
                if (IN_ARTEFATTO)
                    Object.assign(c.pagina, await caricaFigure().then(() => FigureLibro.perPagina(l, n, t)).catch(() => null));
            }
            catch (_) { }
        }
        const q = document.querySelector('.qz-carta'), k = document.querySelector('.carte-area');
        if (q) {
            c.domanda = (q.innerText || '').slice(0, 1500);
            c.dove = 'quiz';
        }
        else if (k) {
            c.domanda = (k.innerText || '').slice(0, 800);
            c.dove = 'flashcard';
        }
        return c;
    }
    const SISTEMA = () => 'Sei Wind, mascotte dell\'app di studio «Il mio calendario». Rispondi a ogni domanda: sull\'app (con la GUIDA qui sotto, senza inventare funzioni), di studio, di medicina, generale. '
        + 'In italiano, corretta; breve (2-4 frasi) salvo richiesta o bisogno. '
        + 'Rispondi SOLO con JSON {"risposta":testo,"azioni":[{"tipo":nome,...campi}]} (di solito nessuna azione). Azioni:\n' + AssistenteAI.AZIONI
        + '- quiz_pagina {n} | carte_pagina {n} = quiz o flashcard sulla pagina aperta nel lettore\n- quiz_pagine {da,a,n} = quiz sulle pagine da-a del libro aperto (max 20)\n'
        + '- lezione {da,a} = lezione con Wind (spiegazione passo passo e domande) sulle pagine da-a del libro aperto; proponila se chiede di spiegargli quelle pagine\n'
        + 'LEZIONE PASSO PASSO (chiesta in un quiz o una flashcard): un passo per volta, «Passo 1 di N», mai l\'opzione giusta prima della sua risposta; chiudi chiedendo se proseguire.\n\nGUIDA DELL\'APP:\n' + Aiuti.guida();
    let lista = null, campo = null, mic = null, ant = null;
    const mostra = () => {
        const f = campo ? campo.value.trim() : '', r = f ? rapidoPer(f) : null;
        if (!ant)
            return;
        const d = r ? descriviRapido(r) : '', k = d.indexOf(' — ');
        if (k > 0)
            ant.replaceChildren(d.slice(0, k + 3), h('span.masc-quando', null, d.slice(k + 3)));
        else
            ant.textContent = !f ? '' : d || 'Invio per chiederlo a Wind';
    };
    const storia = [];
    function messaggio(chi, testo) {
        const m = h('div.masc-msg.' + chi, null, testo);
        lista?.append(m);
        lista?.scrollTo({ top: lista.scrollHeight });
        return m;
    }
    const CONFERMA = new Set(['carte_pagina', 'quiz', 'evento', 'promemoria', 'appunto']);
    function scheda(corpo, via, fai) {
        const box = h('div.masc-azione', null, ...corpo);
        const fine = (t) => { box.querySelector('.bottoni')?.remove(); box.append(h('span.tenue.piccolo', null, t)); };
        box.append(h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => { fine('Avviato.'); fai(); } }, via), h('button.btn-testo', { type: 'button', onclick: () => fine('Annullato.') }, 'Annulla')));
        lista?.append(box);
        lista?.scrollTo({ top: lista.scrollHeight });
    }
    function proponi(a, ctx) {
        scheda([h('b', null, a.tipo === 'carte_pagina' ? 'Creo ' + (a.n || 8) + ' flashcard sulla pagina che stai leggendo' : AssistenteAI.descrivi(a)), h('span.tenue.piccolo', null, 'Parte solo se confermi')], 'Avvia', () => void esegui(a, ctx));
    }
    const num = (t, v) => h('label', null, t, h('input', { type: 'number', min: 1, inputMode: 'numeric', value: String(v) }));
    function schedaLezione(da, a) {
        const l = lettore();
        if (!l || !l.id) {
            messaggio('lei', 'Apri prima un libro della Biblioteca nel lettore dei PDF.');
            return;
        }
        const p = l.pagina(), c = [num('Da p.', da || p), num('A p.', a || Math.min(p + 4, l.fine))];
        scheda([h('b', null, 'Lezione con Wind sulle pagine di ' + (Stato.prendi(l.id)?.nome || l.libro)), h('div.bottoni.masc-num', null, ...c), h('span.tenue.piccolo', null, 'Spiegazione passo passo e domande · usa la tua chiave AI')], 'Inizia', () => {
            const [x, y] = c.map(e => e.querySelector('input').valueAsNumber), b = Math.min(y, x + 19, l.fine);
            if (!(x >= 1 && b >= x)) {
                messaggio('lei', '«Da p.» deve venire prima di «A p.».');
                return;
            }
            void caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri(l.id, Array.from({ length: b - x + 1 }, (_, i) => x + i))).catch(e => { messaggio('lei', 'Non riesco ad aprire la lezione: ' + IA.leggibile(e) + '.'); });
        });
    }
    function schedaPagine(da, a, n) {
        const l = lettore();
        if (!l) {
            messaggio('lei', 'Apri prima un libro nel lettore dei PDF.');
            return;
        }
        const p = l.pagina(), c = [num('Da p.', da || p), num('A p.', a || Math.min(p + 4, l.fine)), num('Domande', n || 10)];
        scheda([h('b', null, 'Quiz sulle pagine di ' + l.libro), h('div.bottoni.masc-num', null, ...c), h('span.tenue.piccolo', null, 'Al massimo 20 pagine · usa la tua chiave AI')], 'Crea quiz', () => { const [x, y, k] = c.map(e => e.querySelector('input').valueAsNumber); void quizPagine(x, y, k); });
    }
    async function quizPagine(da, a, n) {
        const l = lettore();
        let nota = '', t = '';
        if (!l || !(da >= 1 && a >= da)) {
            messaggio('lei', l ? '«Da p.» deve venire prima di «A p.».' : 'Apri prima un libro nel lettore dei PDF.');
            return;
        }
        if (a - da > 19)
            nota = 'Massimo 20 pagine. ';
        a = Math.min(a, da + 19, l.fine);
        umore('pensa');
        const att = messaggio('lei', 'Leggo…');
        try {
            for (let i = da; i <= a; i++)
                t += '[[' + l.libro + ', p. ' + i + ']]\n' + await l.testo(i) + '\n\n';
        }
        catch (_) { }
        if (t.length > 6e4) {
            t = t.slice(0, 6e4);
            nota += 'Testo tagliato a 60.000 caratteri. ';
        }
        if (t.replace(/\[\[.*\]\]|\s/g, '').length < 50) {
            att.textContent = 'Pagine senza testo: fuori dal PDF o scansionate (prova l’OCR nel ⋯).';
            umore('confusa');
            return;
        }
        att.textContent = nota + 'Quiz sulle pagine ' + da + '–' + a + '.';
        umore('felice');
        void CreaQuiz.nuovo({ argomento: l.libro + (a > da ? ', pp. ' + da + '–' : ', p. ') + a, testoIncollato: t.trim(), nMcq: Math.max(1, Math.min(30, n || 10)), nFill: 0 });
    }
    async function esegui(a, ctx) {
        if (a.tipo === 'carte_pagina') {
            if (!ctx.pagina) {
                messaggio('lei', 'Apri prima un libro nel lettore dei PDF.');
                return;
            }
            umore('pensa');
            const att = messaggio('lei', 'Preparo le flashcard…');
            try {
                const r = await IA.chiedi([{ role: 'system', content: 'Crea flashcard di studio fedeli alla pagina, in italiano. Rispondi SOLO con JSON {"carte":[{"f":fronte (domanda breve),"r":retro (risposta breve)}]}.' },
                    { role: 'user', content: conPagina('Crea ' + Math.max(1, Math.min(30, a.n || 8)) + ' flashcard da questa pagina (' + ctx.pagina.libro + ', p. ' + ctx.pagina.n + '):\n\n' + ctx.pagina.testo, ctx) }], 'genera');
                const carte = ((r.j && r.j.carte) || []).filter(c => c && c.f && c.r).map(c => ({ f: String(c.f), r: String(c.r) }));
                if (!carte.length)
                    throw Error('nessuna carta');
                const m = Carte.nuovoMazzo(ctx.pagina.libro + ' · p. ' + ctx.pagina.n), n = Carte.riempi(m.id, carte);
                att.textContent = 'Fatto: ' + n + ' flashcard nel mazzo «' + m.nome + '» (Studio › Flashcard).';
                umore('felice');
            }
            catch (e) {
                att.textContent = 'Non sono riuscita a creare le flashcard: ' + IA.leggibile(e) + '.';
                umore('confusa');
            }
            return;
        }
        try {
            AssistenteAI.esegui(a);
        }
        catch (e) {
            messaggio('lei', 'Non riesco a farlo: ' + IA.leggibile(e) + '.');
        }
    }
    const rispostaLocale = (f) => [typeof Aiuti !== 'undefined' && (/novit|di nuovo|cambiat|what.?s new/i.test(f) ? 'Le novità:\n' + Aiuti.novita() : Aiuti.simile(f)), 'Per tutto il resto mi serve una chiave AI: Altro › Studio e AI › Spiegazioni AI › Claude.'].filter(Boolean).join('\n\n');
    async function invia(testo) {
        const f = testo.trim();
        if (!f)
            return;
        messaggio('io', f);
        if (campo)
            campo.value = '';
        mostra();
        const r0 = rapidoPer(f);
        if (r0) {
            const m = messaggio('lei', '…');
            umore('pensa');
            const r = await Assistente.leggi(f, r0);
            if (!r || r == 'foglio') {
                m.textContent = r ? 'Scegli nel foglio cosa fare.' : 'Non ho creato nulla.';
                umore('neutra');
                return;
            }
            const rec = creaDaRapido(r);
            m.textContent = 'Fatto: ' + descriviRapido(r) + (r.ai == false ? ' (letto senza AI)' : '') + '.';
            umore('felice');
            const apri = () => { const a = Stato.prendi(rec.id); if (a && !a.deleted) {
                if (a.type === 'task')
                    apriTask(a);
                else
                    apriEvento(a);
            } };
            m.append(h('div.bottoni', null, h('button.btn-testo', { type: 'button', onclick: () => { Stato.elimina(rec.id); m.textContent = 'Annullato: «' + r.titolo + '» non c\'è più.'; } }, 'Annulla'), h('button.btn-testo', { type: 'button', onclick: apri }, 'Modifica')));
            return;
        }
        if (!IA.unaChiave) {
            umore('confusa');
            const t = rispostaLocale(f);
            messaggio('lei', t);
            return;
        }
        umore('pensa');
        const att = messaggio('lei', '…');
        storia.push({ role: 'user', content: f });
        try {
            await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined');
            await caricaChunk('assistente.js', () => typeof AssistenteAI !== 'undefined');
            const ctx = await contesto();
            const extra = 'Oggi è ' + ymd(new Date()) + '. Schermata: ' + ctx.dove + '.' + (ctx.pagina ? '\nPAGINA APERTA (' + ctx.pagina.libro + ', p. ' + ctx.pagina.n + (ctx.pagina.nota ? '' : ctx.pagina.img ? '; l\'immagine allegata è questa pagina, con la figura' : '') + '):\n' + ctx.pagina.testo + (ctx.pagina.nota || '') : '') + (ctx.domanda ? '\nIN CORSO (' + ctx.dove + '):\n' + ctx.domanda : '');
            const turni = storia.slice(-13).map((m, i, a) => i < a.length - 1 ? m :
                { role: m.role, content: conPagina(extra + '\n\nRICHIESTA: ' + m.content, ctx) });
            const r = await IA.chiedi([{ role: 'system', content: SISTEMA() }, ...turni], 'veloce', { onText: ({ text }) => { const x = /"risposta"\s*:\s*"((?:[^"\\]|\\.)*)/.exec(text); if (x)
                    att.textContent = x[1].replace(/\\n/g, '\n').replace(/\\(.)/g, '$1'); } });
            const j = r.j || {}, risposta = String(j.risposta || j.testo || '').trim() || 'Fatto.';
            storia.push({ role: 'assistant', content: risposta });
            att.textContent = risposta;
            umore('felice');
            for (const a of (Array.isArray(j.azioni) ? j.azioni : []).slice(0, 3))
                if (a && a.tipo) {
                    if (a.tipo === 'lezione')
                        schedaLezione(+a.da, +a.a);
                    else if (/^quiz_pagin/.test(a.tipo)) {
                        const p = a.tipo === 'quiz_pagina' && ctx.pagina ? ctx.pagina.n : 0;
                        schedaPagine(+a.da || p, +a.a || p, +a.n);
                    }
                    else if (CONFERMA.has(a.tipo))
                        proponi(a, ctx);
                    else
                        void esegui(a, ctx);
                }
        }
        catch (e) {
            storia.pop();
            att.textContent = 'Errore: ' + IA.leggibile(e) + '.';
            umore('errore');
        }
    }
    let dettClaude = null, ascoltatore = null, dettando = false, base = '', fisso = '';
    const SR = () => { const w = window; return w.SpeechRecognition || w.webkitSpeechRecognition; };
    const puoDettare = () => !!(dettClaude || SR());
    const segna = (s) => { dettando = s; mic?.setAttribute('aria-pressed', String(s)); umore(s ? 'ascolto' : 'neutra'); if (!s)
        campo?.focus(); };
    const metti = (prov) => { if (campo)
        campo.value = [base, fisso, prov.trim()].filter(Boolean).join(' '); mostra(); };
    function prendiClaude() {
        const c = claudeRuntime();
        if (!c)
            return;
        c.use('dictation').then(x => {
            const d = x;
            if (!d || typeof d.start !== 'function')
                return;
            d.onPartial(({ text }) => { if (dettando)
                metti(text); });
            d.onFinal(({ text }) => { if (dettando) {
                fisso = [fisso, text.trim()].filter(Boolean).join(' ');
                metti('');
            } });
            d.onState(({ state }) => segna(state === 'listening'));
            dettClaude = d;
        }, () => { });
    }
    function detta() {
        base = campo ? campo.value.replace(/\s+$/, '') : '';
        fisso = '';
        if (dettClaude) {
            const d = dettClaude;
            if (dettando) {
                d.stop().catch(() => segna(false));
                return;
            }
            d.start().catch((e) => { segna(false); if (e && e.code === 'not_granted') {
                dettClaude = null;
                if (!SR())
                    mic?.remove();
            } });
            return;
        }
        const R = SR();
        if (!R)
            return;
        if (ascoltatore) {
            ascoltatore.stop();
            return;
        }
        const r = new R();
        r.lang = 'it-IT';
        r.continuous = r.interimResults = true;
        ascoltatore = r;
        segna(true);
        r.onresult = e => metti(Array.from(e.results).map(x => x[0].transcript).join(' ').replace(/\s+/g, ' '));
        r.onerror = e => avviso(/not-allowed|service/.test(e.error) ? 'Microfono negato: consentilo nelle impostazioni del browser.' : 'Non ti ho sentito: riprova o scrivi.');
        r.onend = () => { ascoltatore = null; segna(false); };
        try {
            r.start();
        }
        catch (_) {
            r.onend();
        }
    }
    const fermaDettatura = () => { ascoltatore?.stop(); if (dettando && dettClaude)
        dettClaude.stop().catch(() => { }); };
    function apri(prima, voce = false) {
        const l = lettore();
        lista = h('div.masc-chat', { role: 'log', 'aria-live': 'polite', 'aria-label': 'Conversazione con la mascotte' });
        campo = h('input', { type: 'text', placeholder: 'Scrivi o detta…', 'aria-label': 'Messaggio per la mascotte', enterKeyHint: 'send',
            oninput: mostra, onkeydown: (e) => { if (e.key === 'Enter') {
                e.preventDefault();
                void invia(campo.value);
            } } });
        ant = h('div.rapido-anteprima.masc-anteprima', { 'aria-live': 'polite' });
        mic = puoDettare() ? h('button.btn-ico', { type: 'button', 'aria-label': 'Detta il messaggio', 'aria-pressed': 'false', onclick: detta }, icona('microfono', 20)) : null;
        let gioco = 0;
        const saluto = h('button.masc-saluto', { type: 'button', 'aria-label': 'Anima Wind',
            onclick: () => { saluto.dataset.gioco = String(++gioco % 3); } }, figura());
        const corpo = h('div.modulo.masc-corpo', null, h('div.masc-testa', null, saluto, h('div.tenue.piccolo', null, l ? 'Leggo con te: ' + l.libro + ', p. ' + l.pagina() : IA.unaChiave ? 'Chiedimi quello che vuoi o cosa aggiungere al calendario' : 'Senza chiave AI ti aiuto con la guida dell\'app e aggiungo eventi e promemoria')), l ? h('button.btn-testo', { type: 'button', onclick: () => schedaPagine() }, 'Quiz su più pagine…') : null, lista, h('div.masc-riga', null, campo, mic, h('button.btn', { type: 'button', 'aria-label': 'Invia', onclick: () => void invia(campo.value) }, 'Invia')), ant);
        for (const m of storia.slice(-12))
            messaggio(m.role === 'user' ? 'io' : 'lei', m.content);
        foglio({ titolo: 'Wind', corpo, etichettaSalva: 'Chiudi', senzaBozza: true, allaChiusura: () => { fermaDettatura(); lista = campo = mic = ant = null; umore('neutra'); } });
        if (prima)
            void invia(prima);
        else if (voce && mic)
            detta();
        else
            campo.focus();
    }
    function scorciatoie() {
        const l = lettore(), pag = !!l, p = l ? l.pagina() : 0;
        return [
            { t: 'Scrivi', ic: 'matita', f: () => apri() },
            puoDettare() ? { t: 'Detta', ic: 'microfono', f: () => apri(undefined, true) } : null,
            l && l.id ? { t: 'Lezione con Wind da qui', ic: 'ai', f: () => { apri(); schedaLezione(); } } : null,
            pag ? { t: 'Quiz su più pagine…', ic: 'libri', f: () => { apri(); schedaPagine(); } } : null,
            pag ? { t: 'Flashcard da questa pagina', ic: 'carte', f: () => apri('Crea 8 flashcard da questa pagina') } : { t: 'Studia ora', ic: 'play', f: () => apriStudiaOra() },
            { t: 'Come si usa l\'app?', ic: 'salvagente', f: () => apri('Cosa posso fare in questa schermata?') },
        ];
    }
    function tasto() {
        const b = h('button.masc-tasto', { type: 'button', 'aria-label': 'Wind. Tocca per la chat, tieni premuto per le scorciatoie.', onclick: () => apri() }, figura());
        void caricaChunk('vento.js', () => typeof Vento !== 'undefined').then(() => Vento.lega(b), () => { });
        lungo(b, scorciatoie, 'Mascotte');
        tasti.add(b);
        return b;
    }
    function aggancia(n) {
        if (vivo && n instanceof HTMLDialogElement && n.classList.contains('visore') && !n.querySelector('.masc-tasto'))
            n.append(tasto());
    }
    let osserva;
    function accendi() {
        if (vivo)
            return;
        vivo = true;
        document.documentElement.classList.add('con-mascotte');
        document.body.append(tasto());
        document.querySelectorAll('dialog.visore').forEach(aggancia);
        osserva = new MutationObserver(r => r.forEach(m => {
            m.addedNodes.forEach(aggancia);
            if (m.removedNodes.length)
                tasti.forEach(t => { if (!t.isConnected)
                    tasti.delete(t); });
        }));
        osserva.observe(document.body, { childList: true });
        void caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined');
        prendiClaude();
    }
    function spegni() {
        osserva?.disconnect();
        vivo = false;
        document.documentElement.classList.remove('con-mascotte');
        tasti.forEach(t => t.remove());
        tasti.clear();
    }
    function imposta(si) { scrivi(K, si ? '1' : '0'); if (si)
        accendi();
    else
        spegni(); }
    if (typeof document !== 'undefined' && mascotteAccesa())
        accendi();
    return { imposta, apri, invia, get accesa() { return vivo; } };
})();
