"use strict";
const SessioneQuiz = (() => {
    const account = () => localStorage.getItem('imc-email') || '';
    const copia = (x) => JSON.parse(JSON.stringify(x));
    const propria = (r) => !r.acc || r.acc === String(JSON.parse(account() || '""')).toLowerCase();
    function leggi(id) {
        const r = Stato.prendi(id);
        return r && r.versione === 1 && r.dispositivo === Privacy.idDispositivo() && propria(r) ? copia(r) : undefined;
    }
    async function riprendi(id) {
        const r = leggi(id);
        if (!r) {
            avviso('Sessione non disponibile su questo dispositivo.');
            return;
        }
        if (r.info?.misto) {
            await caricaMotoreStudio();
            ComponiQuiz.riprendi(r);
            return;
        }
        await QuizApp.apri(r.pk, r.m, r.micro, r.scheda, r.generato ? () => r.dati.domande : undefined, { occh: r.info?.occh || 'Quiz ripreso', titolo: r.info?.titolo || r.scheda.titolo, ...r.info, sessione: r.id, strumenti: r.strumenti });
    }
    let attivo = null, termina, rilascio = Promise.resolve();
    async function blocca(el) {
        if (!navigator.locks) {
            avviso('La ripresa sicura richiede un browser aggiornato.');
            return false;
        }
        if (termina) {
            attivo?.remove();
            termina();
            await rilascio;
        }
        return new Promise(ok => {
            rilascio = navigator.locks.request('imc-quiz-attivo-' + account(), { ifAvailable: true }, async (lock) => {
                if (!lock) {
                    ok(false);
                    return;
                }
                attivo = el;
                await new Promise(fine => {
                    const osserva = new MutationObserver(() => { if (!el.isConnected)
                        termina?.(); });
                    termina = () => { osserva.disconnect(); termina = undefined; attivo = null; fine(); };
                    osserva.observe(document.body, { childList: true });
                    ok(true);
                });
            }).catch(e => { console.warn('Blocco quiz non disponibile', e); ok(false); });
        });
    }
    function collega(r, ctx) {
        const stato = h('span.tenue.piccolo', { role: 'status', 'aria-live': 'polite' }), barra = h('div.qz-strumenti.chips');
        const altri = h('div.qz-strumenti.qz-altri.chips', { id: 'qz-altri' });
        const proprietario = account();
        if (!document.querySelector('[data-quiz-sessione]'))
            document.head.appendChild(h('link', { rel: 'stylesheet', href: 'quiz-sessione.css', 'data-quiz-sessione': '1' }));
        let dentro = false, revisione = 0;
        const salva = (fai) => {
            if (dentro) {
                fai?.();
                return;
            }
            if (account() !== proprietario) {
                stato.textContent = 'Account cambiato · riapri il quiz';
                return;
            }
            dentro = true;
            const n = ++revisione;
            stato.textContent = 'Salvataggio…';
            const p = Stato.atomico(() => {
                if (fai)
                    fai();
                r.stato = copia(ctx.leggi());
                Stato.salva(copia(r), true);
                const s = sessioneAperta(), i = s?.attiva, v = i === undefined ? undefined : s?.voci[i];
                if (s && i !== undefined && v?.id === r.scheda.id && v.avviata !== undefined && !v.fatto && !v.esclusa && v.quizSessione !== r.id)
                    Stato.salva({ ...s, voci: s.voci.map((x, k) => k === i ? { ...x, quizSessione: r.id } : x) }, true);
            });
            dentro = false;
            p.then(() => { if (n === revisione) {
                stato.textContent = 'Salvato';
                riprova.hidden = true;
            } }, e => {
                console.warn('Checkpoint quiz non salvato', e);
                if (n === revisione) {
                    stato.textContent = 'Non salvato · riprova';
                    riprova.hidden = false;
                }
            });
        };
        const bottone = (testo, fai) => h('button.chip', { type: 'button', onclick: fai }, testo);
        const corrente = () => ctx.leggi().P[ctx.leggi().cur];
        const segna = bottone('Segna', () => { const x = corrente(); x.segnata = !x.segnata; salva(); aggiorna(); });
        const revisa = bottone('Contrassegnate', () => {
            const s = ctx.leggi(), lista = s.P.map((x, i) => ({ x, i })).filter(v => v.x.segnata);
            if (!lista.length)
                return;
            pannello('Domande contrassegnate', d => {
                for (const { x, i } of lista) {
                    if (s.finito)
                        d.appendChild(h('details', null, h('summary', null, (i + 1) + ' · ' + testoPiano(x.d.q)), h('p', null, 'Risposta corretta: ' + (x.d.t === 'mcq' ? x.d.o[0] : x.d.show || 'Vedi correzione del quiz')), h('p', null, Array.isArray(x.d.e) ? x.d.e.join('\n') : x.d.e)));
                    else
                        d.appendChild(bottone((i + 1) + ' · ' + testoPiano(x.d.q), () => { d.close(); ctx.vai(i); }));
                }
            });
        });
        function pannello(titolo, riempi) {
            const prima = document.activeElement;
            const d = h('dialog.qz-pannello', { 'aria-label': titolo });
            d.append(h('div.qz-pannello-testa', null, h('h2', null, titolo), bottone('Chiudi pannello', () => d.close())));
            riempi(d);
            d.addEventListener('close', () => { altri.insertBefore(stato, guida); d.remove(); salva(); if (prima?.isConnected)
                prima.focus(); }, { once: true });
            d.addEventListener('click', e => { if (e.target === d) {
                const b = d.getBoundingClientRect();
                if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom)
                    d.close();
            } });
            document.body.appendChild(d);
            d.showModal();
        }
        function mostraNota(x, indice) {
            pannello('Note rapide', d => {
                const campo = h('textarea', { rows: 8, 'aria-label': 'Nota della domanda', value: x.nota || '',
                    oninput: () => { x.nota = campo.value; salva(); } });
                const penna = h('div.qz-nota-penna');
                let pagina = null;
                const modi = schede('Modo della nota', [['testo', 'Tastiera'], ['penna', 'Penna']], 'imc-nota-modo', k => {
                    campo.style.display = k === 'testo' ? '' : 'none';
                    penna.style.display = k === 'penna' ? '' : 'none';
                    if (k === 'penna' && !pagina)
                        pagina = paginaMano(penna, x.notaMano, () => { if (pagina) {
                            x.notaMano = pagina.dati();
                            salva();
                        } }, 'quadretti');
                });
                const vuota = () => !campo.value.trim() && (!x.notaMano || manoVuota(x.notaMano));
                const promuovi = bottone('Salva come appunto', () => {
                    if (vuota()) {
                        avviso('Scrivi prima la nota.');
                        return;
                    }
                    if (x.appunto && Stato.prendi(x.appunto)) {
                        avviso('Appunto già creato: le modifiche alla nota rapida non lo sovrascrivono.');
                        return;
                    }
                    const t = trovaScheda(x.d.sk), id = 'ap-' + r.id + '-' + indice;
                    salva(() => {
                        const a = Appunti.nuovo({ id, titolo: 'Dal quiz · ' + (t ? t.s.titolo : r.scheda.titolo), testo: campo.value,
                            ...(x.notaMano && !manoVuota(x.notaMano) ? { mano: x.notaMano } : {}), ...(t ? { sub: t.k, micro: t.micro, subMano: 1 } : {}),
                            origine: { tipo: 'quiz', scheda: x.d.sk, concetti: x.d.concetto ? [x.d.concetto] : [] } });
                        Stato.salva(a, true);
                        x.appunto = id;
                    });
                    promuovi.textContent = 'Appunto creato';
                });
                d.append(h('p.tenue.piccolo', null, 'Si salva da sola. Diventa un appunto solo se lo chiedi.'), modi.barra, campo, penna, promuovi, stato);
                modi.avvia();
            });
        }
        function schede(nome, voci, chiave, mostra) {
            const barra = h('div.qz-schede', { role: 'tablist', 'aria-label': nome });
            const bt = voci.map(([k, t]) => h('button', { type: 'button', role: 'tab', onclick: () => scegli(k) }, t));
            function scegli(k) {
                localStorage.setItem(chiave, k);
                voci.forEach(([v], i) => bt[i].setAttribute('aria-selected', String(v === k)));
                mostra(k);
            }
            barra.append(...bt);
            return { barra, avvia: () => { const k = localStorage.getItem(chiave); scegli(voci.some(v => v[0] === k) ? k : voci[0][0]); } };
        }
        const conNota = (x) => !!x.nota?.trim() || !!(x.notaMano && !manoVuota(x.notaMano));
        const icona = (simbolo, nome, fai) => h('button.chip.qz-icona', { type: 'button', 'aria-label': nome, title: nome, onclick: fai }, simbolo);
        const note = icona('📝', 'Note rapide', () => mostraNota(corrente(), ctx.leggi().cur));
        const svolgimento = bottone('Svolgimento', () => pannello('Svolgimento dell’esercizio', d => {
            const x = corrente();
            if (!x || ctx.leggi().consegnato) {
                d.close();
                return;
            }
            const campo = h('textarea', { rows: 10, 'aria-label': 'Passaggi dello svolgimento', value: x.svolgimento || '', oninput: () => {
                    if (ctx.leggi().consegnato) {
                        campo.readOnly = true;
                        campo.value = x.svolgimento || '';
                        return;
                    }
                    x.svolgimento = campo.value;
                    salva();
                } });
            d.append(h('p.tenue.piccolo', null, 'Qui i passaggi; la risposta da consegnare va sotto la domanda.'), campo, stato);
        }));
        const istruzioneOrale = h('p.tenue.piccolo.qz-essenziale', null, 'Rispondi a voce e annota i punti esposti. Rubrica alla consegna.');
        const statoTasti = { espr: '', sopra: '', fatto: false, sci: false };
        const calcolo = icona('🧮', 'Calcolo', () => pannello('Calcolo', d => {
            const tasti = h('div'), formule = h('div');
            const modi = schede('Modo di calcolo', [['tasti', 'Tasti'], ['formule', 'Formule']], 'imc-calcolo-modo', k => {
                tasti.hidden = k !== 'tasti';
                formule.hidden = k !== 'formule';
                if (k === 'tasti' && !tasti.childElementCount)
                    caricaChunk('quiz-calcolatrice.js', () => typeof Calcolatrice !== 'undefined')
                        .then(() => Calcolatrice.monta(tasti, statoTasti), (e) => { tasti.textContent = 'Calcolatrice non disponibile: ' + e.message; });
            });
            d.append(modi.barra, tasti, formule, stato);
            modi.avvia();
            d = formule;
            const campo = h('textarea', { rows: 7, 'aria-label': 'Espressioni di calcolo', value: r.calcolo,
                placeholder: 'm = 2\nm*9,81 =', oninput: () => { r.calcolo = campo.value; salva(); } });
            const esito = h('p.tenue.piccolo.calcolo-unita', { role: 'status', 'aria-live': 'polite' });
            const unita = () => { const x = campo.selectionStart === campo.selectionEnd ? Unita.diagnosi(campo.value, campo.selectionStart) : null; esito.textContent = x?.errore ? 'Conversione non eseguita: ' + x.errore + '.' : ''; };
            campo.addEventListener('input', unita);
            campo.addEventListener('click', unita);
            d.append(h('p.tenue.piccolo', null, 'Scrivi un’espressione con = e premi Invio. Gradi; unità: «72 km/h in m/s =».'), campo, calcoliInTesto(campo, () => { r.calcolo = campo.value; salva(); }, Unita.suggerisci), esito);
        }));
        const root = ctx.barra.closest('.visore'), corpo = root?.querySelector(':scope > .visore-dentro > .visore-corpo');
        const risposta = (x) => x.risposta !== undefined || (x.picked !== null && !x.daConf);
        const nomiCause = ['Non conoscevo il concetto', 'Ho confuso due formule', 'Ho letto male', 'Ho indovinato'];
        function causa(x, d) {
            const sel = h('select', { 'aria-label': 'Motivo dell’errore', onchange: () => { x.causa = sel.value; salva(); } }, h('option', { value: '' }, 'Scegli il motivo'), ...nomiCause.map(t => h('option', { value: t }, t)));
            sel.value = x.causa || '';
            d.appendChild(sel);
        }
        function riepilogo(soloDubbi = false) {
            const s = ctx.leggi();
            pannello(soloDubbi ? 'Revisione dei dubbi' : 'Domande del quiz', d => {
                s.P.forEach((x, i) => {
                    const dubbia = x.segnata || x.cert === 1 || x.cert === 2 || !!x.problema;
                    if (soloDubbi && !dubbia)
                        return;
                    const et = (i + 1) + ' · ' + (risposta(x) ? 'Risposta salvata' : 'Da completare') + (dubbia ? ' · Dubbio' : '');
                    if (!s.finito)
                        d.appendChild(bottone(et, () => { d.close(); ctx.vai(i); }));
                    else {
                        const det = h('details', null, h('summary', null, et + ' · ' + testoPiano(x.d.q)), h('p', null, x.picked === null ? 'Senza risposta' : x.ok ? 'Risposta corretta' : 'Risposta errata'), h('p', null, 'Corretta: ' + (x.d.t === 'mcq' ? x.d.o[0] : x.d.show || 'Vedi rubrica')), h('p', null, Array.isArray(x.d.e) ? x.d.e.join('\n') : x.d.e));
                        if (x.problema)
                            det.appendChild(h('p', null, 'Segnalazione locale · ' + x.problema.tipo + ': ' + x.problema.testo));
                        if (!x.ok && x.picked !== null)
                            causa(x, det);
                        d.appendChild(det);
                    }
                });
            });
        }
        const naviga = bottone('Domande', () => riepilogo());
        const dubbi = bottone('Rivedi dubbi', () => riepilogo(true));
        const segnala = bottone('Segnala un problema', () => {
            const x = corrente();
            if (!x)
                return;
            pannello('Segnala un problema', d => {
                const tipo = h('select', { 'aria-label': 'Tipo di problema' }, ...['Domanda ambigua', 'Risposta potenzialmente errata', 'Fonte o spiegazione', 'Altro']
                    .map(t => h('option', { value: t }, t)));
                const testo = h('textarea', { rows: 4, 'aria-label': 'Dettagli del problema', value: x.problema?.testo || '' });
                tipo.value = x.problema?.tipo || 'Domanda ambigua';
                d.append(h('p', null, 'Resta salvata in questo tentativo, solo su questo dispositivo.'), tipo, testo, bottone('Salva segnalazione', () => { x.problema = { tipo: tipo.value, testo: testo.value.trim() }; salva(); d.close(); aggiorna(); }), bottone('Rimuovi segnalazione', () => { delete x.problema; salva(); d.close(); aggiorna(); }));
            });
        });
        const evidenzia = bottone('Evidenzia selezione', () => {
            const p = root?.querySelector('.qz-domanda'), sel = window.getSelection(), x = corrente();
            if (!p || !sel?.rangeCount || sel.isCollapsed || !x) {
                avviso('Seleziona prima le parole nella domanda.');
                return;
            }
            const range = sel.getRangeAt(0);
            if (!p.contains(range.startContainer) || !p.contains(range.endContainer)) {
                avviso('Seleziona solo il testo della domanda.');
                return;
            }
            const prima = document.createRange();
            prima.selectNodeContents(p);
            prima.setEnd(range.startContainer, range.startOffset);
            const da = prima.toString().length, a = da + range.toString().length;
            x.evidenze = [...(x.evidenze || []), { da, a }].sort((u, v) => u.da - v.da).reduce((v, t) => {
                const fine = v[v.length - 1];
                if (fine && t.da <= fine.a)
                    fine.a = Math.max(fine.a, t.a);
                else
                    v.push({ ...t });
                return v;
            }, []);
            sel.removeAllRanges();
            salva();
            disegna();
        });
        evidenzia.addEventListener('pointerdown', e => e.preventDefault());
        const cancellaEvidenze = bottone('Togli evidenziazioni', () => { delete corrente().evidenze; salva(); disegna(); });
        const pulito = bottone('Schermo pulito', () => { r.pulito = pulito.getAttribute('aria-pressed') !== 'true'; salva(); aggiorna(); });
        const tempo = bottone('Tempo', () => { r.timerChiuso = !r.timerChiuso; salva(); aggiornaTempo(); });
        tempo.classList.add('misto-tempo');
        tempo.setAttribute('aria-label', 'Comprimi o espandi il timer');
        const media = h('span.tenue.piccolo.qz-media');
        const avvisati = new Set();
        function aggiornaTempo() {
            const s = ctx.leggi();
            if (!s.P.length || account() !== proprietario)
                return;
            const secondi = Math.max(0, Math.ceil(((r.limite || Date.now()) - (r.limite ? Date.now() : r.inizio)) / 1000));
            tempo.textContent = r.timerChiuso ? 'Mostra tempo' : (r.limite ? 'Resta ' : '') + Math.floor(secondi / 60) + ':' + String(secondi % 60).padStart(2, '0');
            tempo.setAttribute('aria-expanded', String(!r.timerChiuso));
            if (r.limite && !s.finito && !s.consegnato)
                for (const k of [10, 1]) {
                    if (secondi < k * 60 && r.limite - r.inizio > k * 60000 && !avvisati.has(k)) {
                        avvisati.add(k);
                        avviso(k === 1 ? 'Manca 1 minuto' : 'Mancano 10 minuti');
                    }
                }
            if (r.limite && !secondi && !s.finito && !s.consegnato) {
                avviso('Tempo scaduto: consegna automatica. Le non risposte contano come errate.');
                ctx.consegna();
            }
        }
        const tick = window.setInterval(() => { if (!root?.isConnected)
            clearInterval(tick);
        else
            aggiornaTempo(); }, 1000);
        function disegna() {
            const p = root?.querySelector('.qz-domanda'), x = corrente();
            if (!p || !x)
                return;
            p.querySelectorAll('mark').forEach(m => m.replaceWith(...m.childNodes));
            p.normalize();
            const walk = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), nodi = [];
            let n, pos = 0;
            while ((n = walk.nextNode())) {
                nodi.push({ n: n, da: pos });
                pos += n.textContent?.length || 0;
            }
            for (const { n, da } of nodi.reverse())
                for (const e of [...(x.evidenze || [])].reverse()) {
                    const inizio = Math.max(0, e.da - da), fine = Math.min(n.length, e.a - da);
                    if (fine <= inizio)
                        continue;
                    const testo = n.splitText(inizio);
                    testo.splitText(fine - inizio);
                    const m = document.createElement('mark');
                    testo.replaceWith(m);
                    m.appendChild(testo);
                }
            const s = ctx.leggi();
            if (s.mq === 'esame' && !s.consegnato) {
                const campo = root?.querySelector('#qz-ans');
                if (campo && x.risposta !== undefined)
                    campo.value = x.bozza || String(x.risposta);
            }
            if (x.picked !== null && x.ok === false && !root?.querySelector('[data-causa-quiz]')) {
                const box = h('div', { 'data-causa-quiz': '1' }, h('p', null, 'Perché ho sbagliato (facoltativo)'));
                causa(x, box);
                root?.querySelector('#qz-why')?.appendChild(box);
            }
            aggiorna();
            aggiornaTempo();
        }
        let fonte, principale, liberaFonte, schedaFonte = '';
        const libro = bottone('Libro', () => { if (fonte)
            chiudiLibro();
        else
            apriLibro(); });
        const citazione = bottone('Apri pagina citata', () => { void apriCitazione(); });
        async function apriCitazione() {
            const x = corrente(), rif = x?.d.sourceRef;
            if (!x || !rif)
                return;
            try {
                await caricaFontiStudio();
                if (!root?.isConnected || corrente() !== x)
                    return;
                const id = r.info?.fontiStudio?.[x.d.sk]?.libro;
                const libri = Stato.tutti('libro').filter(l => l.id === id || l.id === rif.libro || l.nome.trim().toLowerCase() === rif.libro?.trim().toLowerCase());
                if (libri.length !== 1)
                    throw Error('Identifica un solo libro corrispondente alla citazione.');
                FontiStudio.paginaCitata(libri[0], rif);
                chiudiLibro(false);
                r.citazioneAperta = { domanda: x.d.id, libro: libri[0].id, fonte: { ...rif } };
                apriLibro();
            }
            catch (e) {
                avviso(e instanceof Error ? e.message : String(e));
            }
        }
        const aiutoFonte = h('span.tenue.piccolo');
        function annotaConsultazione() {
            const s = ctx.leggi(), x = corrente();
            if (!s.finito && x && x.picked === null && !x.consultataFonte && fonte?.querySelector('canvas')) {
                x.consultataFonte = true;
                salva();
            }
            aiutoFonte.textContent = x?.consultataFonte ? 'Con consultazione del libro · esclusa dalla padronanza autonoma' : '';
        }
        function chiudiLibro(memoria = true) {
            liberaFonte?.();
            liberaFonte = undefined;
            fonte?.remove();
            fonte = undefined;
            schedaFonte = '';
            root?.classList.remove('qz-con-fonti');
            if (principale && corpo) {
                while (principale.firstChild)
                    corpo.insertBefore(principale.firstChild, principale);
                principale.remove();
                principale = undefined;
            }
            libro.setAttribute('aria-expanded', 'false');
            if (memoria) {
                r.libroAperto = false;
                delete r.citazioneAperta;
                salva();
                if (libro.isConnected)
                    libro.focus();
            }
        }
        function apriLibro() {
            if (!root || !corpo || fonte || !corrente())
                return;
            const sk = corrente().d.sk, t = trovaScheda(sk), c = t || (r.pk ? { pk: r.pk, m: r.m, micro: r.micro, s: r.scheda } : null);
            if (!c) {
                avviso('Collega un PDF dalla scheda per consultarlo qui.');
                return;
            }
            schedaFonte = sk;
            principale = h('div.qz-corpo-principale');
            while (corpo.firstChild)
                principale.appendChild(corpo.firstChild);
            corpo.appendChild(principale);
            const larghezza = h('input', { type: 'range', min: 33, max: 60, value: 40, 'aria-label': 'Larghezza del pannello Libro' });
            larghezza.oninput = () => corpo.style.setProperty('--qz-libro-larghezza', larghezza.value + '%');
            corpo.style.setProperty('--qz-libro-larghezza', larghezza.value + '%');
            const testata = h('div.qz-libro-testa', null, h('b', null, 'Libro'), h('label.qz-libro-larghezza', null, 'Larghezza ', larghezza), bottone('Chiudi libro', () => chiudiLibro()));
            const contenuto = h('div'), qui = h('aside.qz-libro', { 'aria-label': 'Libro di consultazione' }, testata, contenuto);
            fonte = qui;
            corpo.appendChild(qui);
            root.classList.add('qz-con-fonti');
            libro.setAttribute('aria-expanded', 'true');
            r.libroAperto = true;
            salva();
            const rif = r.info?.fontiStudio?.[sk], cit = r.citazioneAperta?.domanda === corrente().d.id ? r.citazioneAperta : undefined;
            caricaFontiStudio().then(() => {
                if (fonte !== qui || !root.isConnected)
                    return;
                liberaFonte = FontiStudioUI.apri(c.pk, c.m, c.micro, c.s, { contenitore: contenuto, soloFonte: true, libro: cit?.libro || rif?.libro, chiave: rif?.chiave, citazione: cit?.fonte, alPagina: annotaConsultazione,
                    suLibro: id => {
                        if (!root.isConnected || fonte !== qui || r.info?.fontiStudio?.[sk]?.libro === id)
                            return;
                        r.info = { occh: r.info?.occh || 'Quiz', titolo: r.info?.titolo || r.scheda.titolo, ...r.info, fontiStudio: { ...r.info?.fontiStudio, [sk]: { libro: id, chiave: rif?.chiave || sk } } };
                        salva();
                    } });
            }).catch(e => { if (fonte === qui) {
                chiudiLibro();
                avviso('Libro non disponibile: ' + String(e));
            } });
        }
        const fineVista = new MutationObserver(() => { if (!root?.isConnected) {
            chiudiLibro(false);
            fineVista.disconnect();
        } });
        fineVista.observe(document.body, { childList: true });
        const riprova = bottone('Riprova salvataggio', () => salva());
        const leggiPref = () => { let p = {}; try {
            p = JSON.parse(localStorage.getItem('imc-quiz-preferenze') || '{}');
        }
        catch (_) { } return { testo: 0, senzaStat: false, calmo: false, vibra: true, ...p }; };
        let pref = leggiPref(), risposte = -1;
        const applica = () => {
            if (!root)
                return;
            for (const k of [1, 2])
                root.classList.toggle('qz-testo-' + k, pref.testo === k);
            root.classList.toggle('qz-senza-stat', pref.senzaStat);
            root.classList.toggle('qz-calmo', pref.calmo);
        };
        const lettura = bottone('Lettura', () => pannello('Preferenze di lettura', d => {
            const cambia = (nuove) => { pref = { ...pref, ...nuove }; localStorage.setItem('imc-quiz-preferenze', JSON.stringify(pref)); applica(); };
            const testo = h('select', { 'aria-label': 'Dimensione del testo del quiz', onchange: () => cambia({ testo: +testo.value }) }, ...['Normale', 'Grande', 'Molto grande'].map((t, i) => h('option', { value: String(i), selected: pref.testo === i }, t)));
            const scelta = (t, k) => { const c = h('input', { type: 'checkbox', checked: pref[k], onchange: () => cambia({ [k]: c.checked }) }); return h('label.qz-scelta', null, c, ' ' + t); };
            d.append(h('p.tenue.piccolo', null, 'Solo su questo dispositivo; punteggio e padronanza non cambiano.'), testo, scelta('Nascondi punteggio e tempo medio durante lo studio', 'senzaStat'), scelta('Riduci le animazioni', 'calmo'), scelta('Vibrazione leggera alla conferma della risposta', 'vibra'), scelta('Nuovo aspetto (prova)', 'pilota'));
        }));
        const apriAltri = (si) => { altri.hidden = !si; menu.setAttribute('aria-expanded', '' + si); localStorage.setItem('imc-quiz-strumenti', si ? '1' : ''); };
        const menu = icona('⋯', 'Strumenti', () => apriAltri(altri.hidden));
        menu.classList.add('qz-menu');
        menu.setAttribute('aria-controls', 'qz-altri');
        const guida = bottone('Come si usa', () => conAiuti(() => Aiuti.uno('quizstrumenti', true)));
        apriAltri(!!localStorage.getItem('imc-quiz-strumenti'));
        for (const el of [naviga, dubbi, pulito, tempo, stato, riprova, segna, note, calcolo, libro, citazione, svolgimento, menu, guida, lettura])
            el.classList.add('qz-essenziale');
        riprova.hidden = true;
        ctx.barra.append(barra, altri);
        if (!navigator.webdriver || window.__aiutiAuto)
            setTimeout(() => conAiuti(() => Aiuti.uno('quizstrumenti'), true), 700);
        function aggiorna() {
            const s = ctx.leggi(), n = s.P.filter(x => x.segnata).length;
            const fatte = s.P.filter(risposta).length;
            applica();
            if (pref.pilota && root)
                caricaChunk('quiz-pilota.js', () => typeof QuizPilota < 'u').then(() => QuizPilota.disegna(root, ctx.leggi()));
            if (risposte >= 0 && fatte > risposte && pref.vibra && !s.finito)
                try {
                    navigator.vibrate?.(12);
                }
                catch (_) { }
            risposte = fatte;
            segna.textContent = corrente()?.segnata ? 'Togli contrassegno' : 'Segna';
            segna.setAttribute('aria-pressed', String(!!corrente()?.segnata));
            revisa.textContent = 'Contrassegnate (' + n + ')';
            revisa.disabled = !n;
            const ammesso = s.finito || (r.strumenti.fonti ?? s.mq !== 'esame');
            libro.hidden = !ammesso;
            citazione.hidden = !ammesso || !corrente()?.d.sourceRef?.pagina;
            if (r.citazioneAperta && corrente() && r.citazioneAperta.domanda !== corrente().d.id) {
                delete r.citazioneAperta;
                chiudiLibro(false);
            }
            if (fonte && (!ammesso || schedaFonte !== corrente()?.d.sk))
                chiudiLibro(!ammesso);
            if (ammesso && r.libroAperto && !fonte && corrente())
                apriLibro();
            annotaConsultazione();
            const pulitoAttivo = r.pulito ?? (!!r.info?.misto?.esame && !s.finito);
            root?.classList.toggle('qz-pulito', pulitoAttivo);
            pulito.textContent = pulitoAttivo ? 'Mostra strumenti' : 'Schermo pulito';
            pulito.setAttribute('aria-pressed', String(pulitoAttivo));
            naviga.textContent = 'Domande · ' + s.P.filter(x => !risposta(x)).length;
            const nd = s.P.filter(x => x.segnata || x.cert === 1 || x.cert === 2 || x.problema).length;
            dubbi.textContent = 'Rivedi dubbi (' + nd + ')';
            dubbi.disabled = !nd;
            const tempi = s.P.filter(x => risposta(x) && x.ms !== undefined);
            media.textContent = tempi.length ? 'Media: ' + Math.round(tempi.reduce((n, x) => n + (x.ms || 0), 0) / tempi.length / 1000) + ' s/domanda' : 'Media: nessuna risposta';
            tempo.hidden = s.finito || !!s.consegnato;
            svolgimento.hidden = s.finito || !!s.consegnato || r.info?.misto?.formato !== 'scritta';
            istruzioneOrale.hidden = s.finito || !!s.consegnato || r.info?.misto?.formato !== 'orale';
            for (const el of [evidenzia, cancellaEvidenze, segnala])
                el.hidden = s.finito;
            barra.replaceChildren(calcolo, note, tempo, naviga, svolgimento, riprova, menu, istruzioneOrale);
            altri.replaceChildren(...(s.finito ? [] : [segna]), dubbi, revisa, evidenzia, cancellaEvidenze, segnala, libro, citazione, aiutoFonte, pulito, lettura, media, stato, guida);
            if (s.finito && s.P.some(x => conNota(x)))
                altri.insertBefore(bottone('Rivedi note', () => pannello('Note del quiz', d => {
                    s.P.forEach((x, i) => { if (conNota(x))
                        d.appendChild(bottone('Domanda ' + (i + 1), () => { d.close(); mostraNota(x, i); })); });
                })), altri.firstChild);
        }
        aggiorna();
        return { salva, aggiorna, disegna, nuova: () => {
                r.id = 'qs-' + uid();
                r.inizio = Date.now();
                r.calcolo = '';
                avvisati.clear();
                r.limite = r.info?.misto?.esame && r.info.misto.minuti ? r.inizio + r.info.misto.minuti * 60000 : undefined;
            } };
    }
    return { leggi, riprendi, collega, blocca };
})();

function disegnaRisultatoQuiz(app, prove, esame, gen, nuoviNumeri, nascosti, fmt, esc, passi, sessione) {
    const livelli = ['Sbarramento', 'Applicativo', 'Trabocchetto', 'Problema', 'Completamento'];
    const tot = prove.length, ok = prove.filter(x => x.ok).length, pct = Math.round(ok * 100 / tot);
    const liv = livelli.map(lv => {
        const gruppo = prove.filter(x => x.d.lv === lv);
        return [lv, gruppo.filter(x => x.ok).length, gruppo.length];
    }).filter(z => z[2]);
    let deb = null;
    for (const z of liv) {
        const err = z[2] - z[1];
        if (err && (!deb || err / z[2] > (deb[2] - deb[1]) / deb[2]))
            deb = z;
    }
    const sb = prove.filter(x => !x.ok);
    let html = '<section class="qz-carta"><div class="qz-punti">' + ok + '<small> / ' + tot + '</small></div><div class="tenue">' + pct + '% di risposte corrette</div>'
        + '<div class="qz-livelli">' + liv.map(z => '<div class="qz-lvriga"><span>' + z[0] + '</span><span class="qz-barra"><span style="width:' + Math.round(z[1] * 100 / z[2]) + '%"></span></span><span>' + z[1] + '/' + z[2] + '</span></div>').join('') + '</div>'
        + (deb ? '<p><b>Punto debole:</b> ' + deb[0] + '</p>' : '<p><b>Nessun punto debole.</b></p>');
    const ill = prove.filter(x => x.caso === 'illusione_competenza'), fort = prove.filter(x => x.caso === 'lucky_guess').length;
    if (ill.length)
        html += '<div class="qz-neuro ko"><b>⚠️ Illusioni di competenza: ' + ill.length + '</b> — eri certo ma era sbagliato. Tornano già oggi in cima al ripasso.<ul>' + ill.map(x => '<li>' + fmt(testoPiano(x.d.q).slice(0, 140)) + '</li>').join('') + '</ul></div>';
    if (fort)
        html += '<p class="tenue piccolo">🍀 ' + fort + (fort === 1 ? ' risposta fortunata' : ' risposte fortunate') + ': da consolidare entro domani.</p>';
    if (sb.length)
        html += '<h3>Da rivedere (' + sb.length + ')</h3>' + sb.map(x => '<details class="qz-altre"><summary>' + fmt(x.d.q) + '</summary>'
            + '<p><b>Risposta corretta:</b> ' + fmt(x.d.t === 'mcq' ? x.d.o[0] : x.d.show) + '</p>' + passi(x.d.e)
            + (x.d.r ? '<p class="tenue piccolo">Ripassa: ' + esc(x.d.r) + '</p>' : '') + '</details>').join('');
    html += '<div class="chips qz-export"><span class="tenue piccolo">Esporta (appunti + .imcpack):</span>'
        + '<button type="button" class="chip" data-exp="errori">Errori</button><button type="button" class="chip" data-exp="illusione">Illusioni</button>'
        + '<button type="button" class="chip" data-exp="bloom3">Bloom ≥ 3</button></div>';
    html += '<div class="qz-nav">' + (sb.length ? '<button type="button" class="btn" data-az="errori">Rifai solo gli errori</button>' : '') + '<button type="button" class="btn neutro" data-az="tutto">' + (nuoviNumeri ? '🎲 Numeri nuovi' : 'Rifai tutto') + '</button></div>'
        + (gen ? '' : '<div class="chips"><button type="button" class="chip" data-az="nuova">➕ Aggiungi una domanda</button>' + (nascosti ? '<button type="button" class="chip" data-az="ripristina">↩︎ Ripristina le domande nascoste (' + nascosti + ')</button>' : '') + '</div>') + '</section>';
    app.innerHTML = html;
    if (esame) {
        const argomenti = new Map();
        for (const x of prove) {
            const t = trovaScheda(x.d.sk), titolo = t ? Studio.etichetta(t.k) : x.d.sk;
            const conta = argomenti.get(titolo) || { giuste: 0, errate: 0, omesse: 0 };
            if (x.picked === null)
                conta.omesse++;
            else if (x.ok)
                conta.giuste++;
            else
                conta.errate++;
            argomenti.set(titolo, conta);
        }
        const misto = sessione.info?.misto, penalita = misto?.penalita;
        const penalitaValida = typeof penalita === 'number' && penalita >= 0 && penalita <= 1 ? penalita : 0;
        const errate = sb.filter(x => x.picked !== null).length;
        const numero = new Intl.NumberFormat('it-IT', { maximumFractionDigits: 2 });
        const riepilogo = h('section.qz-esito-esame', { 'aria-label': 'Risultato per argomento' }, h('h3', null, 'Risultato per argomento'), h('p', { 'data-qz-punteggio-esame': '' }, 'Punteggio: ' + numero.format(ok - penalitaValida * errate) + ' di ' + tot
            + ' · +1 giusta · −' + numero.format(penalitaValida) + ' errata · 0 omessa'), h('ul', null, [...argomenti].map(([titolo, r]) => h('li', null, h('strong', null, titolo), ' · ' + r.giuste + ' giuste · ' + r.errate + ' errate · ' + r.omesse + ' omesse'))));
        app.querySelector('.qz-livelli')?.before(riepilogo);
        if (misto?.combinazione) {
            const opzioni = { ...misto, ...misto.combinazione, strumenti: sessione.strumenti };
            const ids = new Set(sessione.dati.domande.map(d => d.id));
            const nuova = h('button.btn.neutro', { type: 'button', onclick: () => {
                    nuova.disabled = true;
                    void ComponiQuiz.avvia(opzioni, ids).catch(e => { console.warn('Nuova combinazione', e); avviso('Impossibile preparare la nuova combinazione.'); })
                        .finally(() => { nuova.disabled = false; });
                } }, 'Nuova combinazione');
            app.querySelector('.qz-nav')?.appendChild(nuova);
        }
    }
    return { tot, ok, pct, liv, deb, sb };
}

const Unita = (() => {
    const D = (m = 0, kg = 0, s = 0, A = 0, K = 0, mol = 0) => [m, kg, s, A, K, mol];
    const BASE = {
        m: { f: 1, d: D(1) }, g: { f: 1e-3, d: D(0, 1) }, t: { f: 1e3, d: D(0, 1) }, s: { f: 1, d: D(0, 0, 1) },
        min: { f: 60, d: D(0, 0, 1) }, h: { f: 3600, d: D(0, 0, 1) }, d: { f: 86400, d: D(0, 0, 1) },
        A: { f: 1, d: D(0, 0, 0, 1) }, K: { f: 1, d: D(0, 0, 0, 0, 1) }, mol: { f: 1, d: D(0, 0, 0, 0, 0, 1) },
        N: { f: 1, d: D(1, 1, -2) }, J: { f: 1, d: D(2, 1, -2) }, W: { f: 1, d: D(2, 1, -3) }, Pa: { f: 1, d: D(-1, 1, -2) },
        Hz: { f: 1, d: D(0, 0, -1) }, C: { f: 1, d: D(0, 0, 1, 1) }, V: { f: 1, d: D(2, 1, -3, -1) }, 'Ω': { f: 1, d: D(2, 1, -3, -2) },
        ohm: { f: 1, d: D(2, 1, -3, -2) }, L: { f: 1e-3, d: D(3) }, l: { f: 1e-3, d: D(3) }, bar: { f: 1e5, d: D(-1, 1, -2) },
        atm: { f: 101325, d: D(-1, 1, -2) }, mmHg: { f: 133.322387415, d: D(-1, 1, -2) }, cal: { f: 4.184, d: D(2, 1, -2) },
        eV: { f: 1.602176634e-19, d: D(2, 1, -2) }, Wh: { f: 3600, d: D(2, 1, -2) },
        '°C': { f: 1, d: D(0, 0, 0, 0, 1), o: 273.15 }, '°F': { f: 5 / 9, d: D(0, 0, 0, 0, 1), o: 459.67 * 5 / 9 },
    };
    const PREF = { G: 1e9, M: 1e6, k: 1e3, h: 1e2, d: 1e-1, c: 1e-2, m: 1e-3, 'µ': 1e-6, u: 1e-6, n: 1e-9, p: 1e-12 };
    const CON_PREF = new Set(['m', 'g', 's', 'A', 'K', 'mol', 'N', 'J', 'W', 'Pa', 'Hz', 'C', 'V', 'Ω', 'L', 'l', 'bar', 'cal', 'eV', 'Wh']);
    function semplice(nome) {
        if (BASE[nome])
            return BASE[nome];
        for (const p of Object.keys(PREF))
            if (nome.startsWith(p) && CON_PREF.has(nome.slice(p.length))) {
                const b = BASE[nome.slice(p.length)];
                return { f: b.f * PREF[p], d: b.d };
            }
        throw new Error('unità «' + nome + '» non riconosciuta');
    }
    function leggi(testo) {
        const s = testo.trim().replace(/²/g, '^2').replace(/³/g, '^3').replace(/[·∙×]/g, '*').replace(/μ/g, 'µ');
        if (!s || /[()]/.test(s))
            throw new Error('unità non capita');
        let f = 1, o;
        const d = D();
        let segno = 1, n = 0;
        for (const pezzo of s.split(/([*/])/)) {
            if (pezzo === '*') {
                segno = 1;
                continue;
            }
            if (pezzo === '/') {
                segno = -1;
                continue;
            }
            const m = /^(°?[A-Za-zµΩ]+)(?:\^(-?\d+))?$/.exec(pezzo.trim());
            if (!m)
                throw new Error('unità «' + pezzo + '» non capita');
            const u = semplice(m[1]), e = segno * (m[2] ? +m[2] : 1);
            n++;
            if (u.o !== undefined) {
                if (s !== m[1])
                    throw new Error('le temperature si convertono solo da sole');
                o = u.o;
            }
            f *= Math.pow(u.f, e);
            for (let i = 0; i < 6; i++)
                d[i] += u.d[i] * e;
        }
        if (!n)
            throw new Error('unità non capita');
        return { f, d, o };
    }
    const uguali = (a, b) => a.every((x, i) => x === b[i]);
    function converti(valore, da, a) {
        const x = leggi(da), y = leggi(a);
        if (!uguali(x.d, y.d))
            throw new Error('unità non compatibili: ' + da + ' e ' + a);
        if (x.o !== undefined || y.o !== undefined)
            return (valore * x.f + (x.o || 0) - (y.o || 0)) / y.f;
        return valore * x.f / y.f;
    }
    const RIGA = /^(?:\s*[-*]\s*)?(?:[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*\s*=)?\s*(.+?)\s*(°?[A-Za-zµμΩ][A-Za-z0-9µμΩ°·∙×*/^²³]*)\s+(?:in|→|->)\s+(°?[A-Za-zµμΩ][A-Za-z0-9µμΩ°·∙×*/^²³]*)\s*=\s*$/;
    function diagnosi(testo, cursore) {
        const ini = testo.lastIndexOf('\n', cursore - 1) + 1, m = RIGA.exec(testo.slice(ini, cursore));
        if (!m)
            return null;
        try {
            const v = Calcolo.valuta(m[1], Calcolo.variabili(testo.slice(0, ini).split('\n')));
            return { ris: Calcolo.formatta(converti(v, m[2], m[3])) + ' ' + m[3].replace(/μ/g, 'µ') };
        }
        catch (e) {
            return { errore: e.message };
        }
    }
    const suggerisci = (testo, cursore) => {
        const r = diagnosi(testo, cursore);
        return r ? r.ris || null : Calcolo.suggerisci(testo, cursore);
    };
    return { leggi, converti, diagnosi, suggerisci };
})();
