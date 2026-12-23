"use strict";
const QuizScrivi = (() => {
    const ICONA_PIPE = { bozza: 'bozza', pronta: 'pronta', verificata: 'verificata' };
    function paginePdf(testo) {
        const intervalli = h('input.campo', { value: '1', placeholder: '2-4, 8' });
        const file = h('input', { type: 'file', multiple: true, accept: '.pdf,application/pdf', hidden: true, onchange: () => { const fs = Array.from(file.files || []); if (fs.length)
                void tanti(fs.map(f => ({ n: f.name, b: async () => f }))); file.value = ''; } });
        const stato = h('p.piccolo', { role: 'status' }), stima = h('p.piccolo');
        const aggiorna = () => { stima.textContent = testo.value.length + ' caratteri · circa ' + Math.ceil(testo.value.length / 4) + ' token di fonte'; };
        testo.addEventListener('input', aggiorna);
        aggiorna();
        let occupato = false;
        const estrai = async (nome, apri, alPosto) => {
            if (occupato)
                return false;
            occupato = true;
            try {
                let doc = null, salvate = [];
                try {
                    doc = await TestoPdf.apri(await apri());
                }
                catch (e) {
                    if (!alPosto)
                        throw e;
                    salvate = await alPosto(e);
                }
                const nPag = doc ? doc.numPages : salvate.length;
                try {
                    const pagine = new Set();
                    for (const parte of /^\s*tutte\s*$/i.test(intervalli.value) ? ['1-' + nPag] : intervalli.value.split(',')) {
                        const m = /^\s*(\d+)\s*(?:-\s*(\d+))?\s*$/.exec(parte);
                        const a = Number(m?.[1]), b = Number(m?.[2] || a);
                        if (!m || a < 1 || b < a || b > nPag)
                            throw new Error('Scegli pagine PDF tra 1 e ' + nPag + '.');
                        for (let i = a; i <= b; i++)
                            pagine.add(i);
                    }
                    const brani = [], lacune = [];
                    for (const i of pagine) {
                        stato.textContent = 'Lettura pagina ' + i;
                        let t = (doc ? await TestoPdf.pagina(doc, i, 'spazi') : TestoPdf.spaziDaEol(salvate[i - 1])).trim();
                        if (doc && t.replace(/\s/g, '').length < 25) {
                            const pagina = await doc.getPage(i);
                            const Detector = window.TextDetector;
                            if (Detector) {
                                const canvas = document.createElement('canvas');
                                try {
                                    const base = pagina.getViewport({ scale: 1 });
                                    const viewport = pagina.getViewport({ scale: Math.min(2, 2200 / Math.max(base.width, base.height)) });
                                    canvas.width = Math.ceil(viewport.width);
                                    canvas.height = Math.ceil(viewport.height);
                                    await pagina.render({ canvasContext: canvas.getContext('2d'), viewport }).promise;
                                    const riconosciuto = (await new Detector().detect(canvas)).map(r => r.rawValue).join('\n');
                                    if (riconosciuto.trim().length > t.length)
                                        t = riconosciuto.trim();
                                }
                                catch {
                                    stato.textContent = 'OCR locale non disponibile.';
                                }
                                finally {
                                    canvas.width = canvas.height = 0;
                                }
                            }
                            if (t.replace(/\s/g, '').length < 25)
                                lacune.push(i);
                        }
                        brani.push('[[' + nome + ', p. ' + i + ']]\n' + t);
                    }
                    testo.value = [testo.value, ...brani].filter(Boolean).join('\n\n');
                    aggiorna();
                    stato.textContent = lacune.length ? 'Testo insufficiente. Trascrivi o correggi le pagine ' + lacune.join(', ') : 'Pagine estratte: ' + Array.from(pagine).join(', ');
                    return true;
                }
                finally {
                    await TestoPdf.chiudi(doc);
                }
            }
            catch (e) {
                stato.textContent = e instanceof Error ? e.message : 'PDF illeggibile.';
                return false;
            }
            finally {
                occupato = false;
            }
        };
        const tanti = async (fs) => { let ok = 0; for (const f of fs)
            if (await estrai(f.n, f.b))
                ok++; if (fs.length > 1)
            stato.textContent = 'PDF letti: ' + ok + ' di ' + fs.length + (ok < fs.length ? ' (gli altri: pagine fuori dal file o illeggibili)' : ''); };
        const daLibro = async () => {
            await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
            const r = await Biblioteca.perAppunti().catch(e => { stato.textContent = e instanceof Error ? e.message : String(e); return null; });
            if (!r)
                return;
            if (r === 'dev') {
                file.click();
                return;
            }
            const p = r.pagine;
            intervalli.value = r.da + (r.max > 1 ? '-' + (r.da + r.max - 1) : '');
            await estrai(r.f.name.replace(/txt$/, 'pdf'), async () => p ? Promise.reject(r) : r.f, p && (async () => p));
        };
        const el = h('fieldset', null, h('legend', null, 'Estratti PDF'), h('label', null, 'Pagine PDF da leggere («tutte» = l’intero file)', intervalli), h('button.chip', { type: 'button', onclick: () => void daLibro() }, '📚 Pagine da un libro o dal dispositivo'), file, stato, stima);
        return { el, occupato: () => occupato };
    }
    const archivio = () => CreaQuiz.tutti().flatMap(r => r.domande || []);
    const statoPipe = (stepId) => {
        const r = Stato.prendi('ps-' + stepId);
        return r && !r.deleted ? r : { id: 'ps-' + stepId, type: 'pipestep', updatedAt: 0, stepId, schedaProlissa: 'bozza', schedaCondensata: 'bozza' };
    };
    function pannelloPipeline(stepId) {
        const box = h('div.gruppo.cq-pipe');
        const disegna = () => {
            svuota(box);
            if (!stepId) {
                box.hidden = true;
                return;
            }
            box.hidden = false;
            const p = statoPipe(stepId), dom = archivio().filter(d => Neuro.stepDi(d) === stepId || d.sk === stepId || d.subtopic === stepId), cop = Neuro.copertura(dom);
            const giro = (k) => { const r = statoPipe(stepId); r[k] = Neuro.prossimoStato(r[k]); Stato.salva(r, true); disegna(); };
            box.append(h('div.gruppo-titolo', null, 'Pipeline di studio · ' + stepId), h('div.chips', null, h('button.chip', { type: 'button', title: 'Tocca per cambiare stato', onclick: () => giro('schedaProlissa') }, 'Scheda prolissa: ' + ICONA_PIPE[p.schedaProlissa]), h('button.chip', { type: 'button', title: 'Tocca per cambiare stato', onclick: () => giro('schedaCondensata') }, 'Scheda condensata: ' + ICONA_PIPE[p.schedaCondensata])), h('div.piccolo', null, 'Banca quiz: ' + cop.quizBankCount + ' domande · Bloom ' + [1, 2, 3, 4].map(b => b + ':' + cop.bloom[b]).join(' ') + ' · copertura ' + cop.pct + '%'
                + (cop.mancanti.length && cop.quizBankCount ? ' (mancano i livelli ' + cop.mancanti.join(', ') + ')' : '')));
        };
        disegna();
        return box;
    }
    function leggiFile(accetta) {
        return new Promise(ok => {
            const i = h('input', { type: 'file', multiple: true, accept: accetta, style: { display: 'none' } });
            i.onchange = () => { const fs = Array.from(i.files || []); i.remove(); Promise.all(fs.map(f => f.text().catch(() => ''))).then(ok); };
            document.body.appendChild(i);
            i.click();
        });
    }
    function leggero(pre = {}) {
        const v = visore('Scrivi o importa domande', () => { });
        const campo = (nome, el) => h('label.cql-campo', null, h('span', null, nome), el);
        const materia = campoMateria(materieScelta(pre.materia).map(([, n]) => [n, n]), pre.materia || '', nome => { materiaPerNome(nome); return nome.trim(); }, true);
        if (pre.materia && !materia.value)
            materia.value = pre.materia;
        const codMat = () => codiciMaterie().find(c => stessaMateria(c, materia.value)) || materia.value;
        const titolo = h('input.campo', { type: 'text', value: pre.titolo || '', placeholder: 'Es. Enzimi, ripasso lampo' });
        const step = h('input.campo', { type: 'text', value: pre.stepId || '', placeholder: 'Facoltativo, es. B-2.1' });
        const testo = h('textarea.campo', { rows: 6, value: pre.testo || '', 'aria-label': 'Domande in JSON o testo', placeholder: 'Incolla il JSON delle domande o un testo' });
        const app = Appunti.tutti().filter(a => (a.testo || '').trim()).slice(0, 60);
        const badge = h('div.cq-badge'), anteprima = h('div.tenue.piccolo');
        const elencoDomande = h('div.cql-domande'), escluse = new Set();
        const testa = h('div.cql-testa'), elenco = h('div.gruppo.cql-elenco', { hidden: true }, testa, badge, anteprima, elencoDomande);
        const estratti = h('textarea.campo', { rows: 4, value: pre.testo || '' });
        const lettore = paginePdf(estratti);
        const pipe = h('div');
        let pronte = [];
        const idQuiz = 'qc-' + uid();
        const conta = h('span.cql-conta'), salvaBtn = h('button.btn.cql-salva', { type: 'button', onclick: () => void salva() }, conta);
        const leggiBtn = h('button.btn.cql-leggi', { type: 'button', onclick: () => daTesto(testo.value) }, 'Leggi');
        const disegna = () => {
            svuota(elencoDomande);
            svuota(testa);
            for (const [i, d] of pronte.entries()) {
                elencoDomande.append(h('div.cql-domanda', null, h('label', null, h('input', { type: 'checkbox', checked: !escluse.has(d.id), onchange: (e) => { if (e.target.checked)
                        escluse.delete(d.id);
                    else
                        escluse.add(d.id); disegna(); } }), h('span', null, d.q)), h('button.btn-ico', { type: 'button', 'aria-label': 'Modifica domanda', title: 'Modifica domanda', onclick: () => Editor.apri(d, idQuiz, nuova => {
                        if (!nuova)
                            return;
                        if (!Neuro.deduplica([nuova], archivio().concat(pronte.filter(x => x !== d))).nuove.length) {
                            avviso('Domanda già presente.');
                            return;
                        }
                        pronte[i] = { ...nuova, id: d.id };
                        disegna();
                    }, true) }, icona('matita', 18))));
            }
            const n = pronte.filter(d => !escluse.has(d.id)).length;
            elenco.hidden = !pronte.length;
            if (pronte.length)
                testa.append(h('span', null, 'Pronte da salvare: ', h('span.cql-conta', null, String(n))), h('button.btn-testo', { type: 'button', onclick: async () => { if (await chiedi('Svuotare l’elenco?', [{ testo: 'Svuota', valore: '1', pericolo: true }], 'Le domande non salvate vanno perse.')) {
                        pronte = [];
                        escluse.clear();
                        badge.textContent = '';
                        anteprima.textContent = '';
                        disegna();
                    } } }, 'Svuota'));
            conta.textContent = n ? 'Salva ' + n + (n === 1 ? ' domanda' : ' domande') + ' e apri' : 'Salva e apri il quiz';
            leggiBtn.classList.toggle('neutro', !!pronte.length);
            salvaBtn.classList.toggle('neutro', !pronte.length);
        };
        const mostra = (dom, extra) => {
            const d = Neuro.deduplica(dom, archivio().concat(pronte));
            pronte = pronte.concat(d.nuove.map(x => ({ ...x, id: idQuiz + '-' + uid(), sk: idQuiz, gen: true })));
            badge.textContent = d.badge;
            anteprima.textContent = extra.filter(Boolean).join(' · ');
            disegna();
        };
        const daTesto = (t) => {
            if (!t.trim()) {
                avviso('Incolla prima qualcosa.');
                return;
            }
            if (!Neuro.sembraJson(t))
                return daCloze(t);
            const r = Neuro.importa(t, idQuiz);
            if (r.errore && !r.domande.length) {
                avviso(r.errore, 6000);
                return;
            }
            mostra(r.domande, [r.riparazioni.length ? 'Riparato: ' + r.riparazioni.join(', ') : '', r.scartate ? r.scartate + ' scartate (incomplete)' : '']);
        };
        const daCloze = async (t) => {
            if (!t.trim()) {
                avviso('Incolla prima qualcosa.');
                return;
            }
            const cantiere = await caricaChunk('quiz-cantiere.js', () => typeof CantiereQuiz !== 'undefined').then(() => CantiereQuiz, () => undefined);
            const c = Neuro.cloze(t, { sk: idQuiz, stepId: step.value.trim() || undefined, max: 12, cantiere });
            if (!c.length) {
                avviso(cantiere ? 'Non ho trovato frasi adatte (servono frasi complete; **grassetto** sui termini aiuta).' : 'Per le domande dal testo serve la connessione la prima volta.', 6000);
                return;
            }
            mostra(c, [c.length + ' domande dal testo, senza AI']);
        };
        const caricaFile = async () => { for (const t of await leggiFile('.json,.imcpack,application/json'))
            if (t)
                daTesto(t); };
        const daDrive = async () => { try {
            for (const f of await scegliFileDrive({ titolo: 'Scegli uno o più quiz JSON o .imcpack', multi: true }))
                daTesto(await Drive.scaricaTesto(f.id));
        }
        catch {
            avviso('Impossibile leggere il quiz da Drive.');
        } };
        const usaAppunto = (a) => { if (!step.value.trim() && (a.micro || a.sub)) {
            step.value = String(a.micro || a.sub);
            aggiornaPipe();
        } daCloze(a.testo); };
        const daAppunto = () => {
            if (!app.length) {
                avviso('Nessun appunto con del testo.');
                return;
            }
            const fg = foglio({ titolo: 'Da un appunto', corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Completamenti dai punti chiave dell’appunto, senza AI.'), h('div.gruppo', null, app.map(a => h('button.voce-lista', { type: 'button', onclick: () => { fg.chiudi(); usaAppunto(a); } }, icona('appunti', 18), h('span.voce-corpo', null, h('span.voce-titolo', null, a.titolo || 'Appunto senza titolo')))))) });
        };
        const aMano = () => Editor.apri(null, idQuiz, d => { if (d)
            mostra([d], ['Domanda scritta a mano']); }, true);
        const nAI = h('input.campo', { type: 'number', min: 1, max: 60, value: 10, style: { width: '6em' } });
        const breaker = h('div');
        const generaAI = async () => {
            const n = Math.max(1, Math.min(60, parseInt(nAI.value, 10) || 10)), arg = titolo.value.trim() || step.value.trim() || 'il testo incollato';
            const prompt = Neuro.promptGemini({ argomento: arg, materia: materia.value || undefined, archetipo: Dominio.archetipoMateria(codMat()), n, testo: testo.value.trim() || undefined, stepId: step.value.trim() || undefined });
            svuota(breaker);
            if (Neuro.serveBreaker(n) && !Dominio.senzaAI() && IA.unaChiave) {
                CreaQuiz.daTesto({ argomento: arg, materia: materia.value, testoIncollato: testo.value.trim(), nMcq: n, nFill: 0, pianoId: pre.pianoId, voceId: pre.voceId });
                return;
            }
            if (Dominio.senzaAI() || !IA.unaChiave) {
                breaker.append(h('div.qz-neuro', null, h('b', null, 'AI dell\'app non disponibile: usa un chatbot sul web'), h('p.piccolo', null, '1) Copia il prompt · 2) incollalo in un chatbot (Gemini, ChatGPT, Claude…) · 3) incolla qui sopra il JSON che ti restituisce e premi «Leggi».'), h('button.btn', { type: 'button', onclick: async () => {
                        try {
                            await navigator.clipboard.writeText(prompt);
                            avviso('Prompt copiato: incollalo nel chatbot.');
                        }
                        catch (_) {
                            const r = h('textarea.campo', { rows: 4, readOnly: true, 'aria-label': 'Prompt da copiare', value: prompt });
                            breaker.querySelector('textarea')?.remove();
                            breaker.append(r);
                            r.focus();
                            r.select();
                            avviso('Appunti non disponibili: il prompt è nel riquadro sotto, selezionato: copialo da lì.', 6000);
                        }
                    } }, 'Copia il prompt')));
                return;
            }
            breaker.append(h('div.tenue.piccolo', null, 'Genero ' + n + ' domande con una sola chiamata…'));
            try {
                const g = await IA.testo([{ role: 'user', content: prompt }], 'genera', { temp: 0.5, attese: n * IA.TOK_DOMANDA, archetipo: Dominio.archetipoMateria(codMat()) });
                svuota(breaker);
                daTesto(g.testo);
                breaker.append(h('div.tenue.piccolo', null, 'Generate con ' + g.modello + '. Controllale prima di salvarle.'));
            }
            catch (e) {
                svuota(breaker);
                breaker.append(h('div.tenue.piccolo', null, maiuscola(IA.leggibile(e))));
            }
        };
        const conAI = () => foglio({ titolo: 'Genera con l’AI', senzaBozza: true, etichettaSalva: 'Genera domande', salva: () => { void generaAI(); },
            corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Sul titolo, la materia e il testo incollato. Le domande arrivano nell’elenco, da controllare prima di salvare.'), campo('Quante domande', nAI)) });
        let salvataggio = false;
        const salva = async () => {
            if (salvataggio)
                return;
            if (lettore.occupato()) {
                avviso('Attendi la lettura delle pagine.');
                return;
            }
            const selezionate = Neuro.deduplica(pronte.filter(d => !escluse.has(d.id)), archivio()).nuove;
            if (!selezionate.length) {
                avviso(pronte.length ? 'Nessuna domanda nuova da salvare.' : 'Prima leggi o scrivi qualche domanda.');
                return;
            }
            if (!materia.value) {
                avviso('Scegli la materia: serve a ritrovare il quiz e a scegliere il tipo di domande.', 6000);
                (materia.el.querySelector('select') || materia.el).focus();
                return;
            }
            const t = titolo.value.trim() || 'Quiz leggero ' + new Date().toLocaleDateString('it-IT'), st = step.value.trim();
            const domande = selezionate.map(d => { const x = { ...d, sk: idQuiz }; if (st)
                x.stepId = st; return x; });
            const rec = { id: idQuiz, type: 'qcreato', updatedAt: 0, titolo: t, pianoId: pre.pianoId, voceId: pre.voceId, materia: materia.value, argomento: st || t, cosa: 'leggero', testoIncollato: estratti.value.trim(), fonti: estratti.value.trim() ? [{ id: 'testo-incollato', nome: 'Estratti selezionati', pagine: '' }] : [], domande, creato: new Date().toISOString(), modelli: [], scartate: 0 };
            salvataggio = true;
            try {
                await ArchivioQuiz.pronto();
                await ArchivioQuiz.salvaQuiz(rec);
            }
            catch {
                salvataggio = false;
                avviso('Salvataggio interrotto. Riprova.');
                return;
            }
            avviso('Salvato: ' + domande.length + (domande.length === 1 ? ' domanda.' : ' domande.'));
            v.chiudi();
            CreaQuiz.apri(rec);
        };
        const aggiornaPipe = () => { svuota(pipe); pipe.append(pannelloPipeline(step.value.trim())); };
        step.addEventListener('change', aggiornaPipe);
        lungo(leggiBtn, () => [
            { t: 'Domande dal testo', ic: 'tratteggio', f: () => daCloze(testo.value) },
            { t: 'Carica file .json o .imcpack', ic: 'cartella', f: () => void caricaFile() },
            { t: 'Importa quiz da Drive', ic: 'nuvola', f: () => void daDrive() },
            { t: 'Da un appunto', ic: 'appunti', f: daAppunto },
        ], 'Leggi');
        const altre = tendina('Altre fonti', () => [
            { testo: 'Carica file .json o .imcpack', azione: () => void caricaFile() },
            { testo: 'Importa quiz da Drive', azione: () => void daDrive() },
            { testo: 'Da un appunto…', azione: daAppunto },
            { testo: 'Domande dal testo', azione: () => daCloze(testo.value) },
            { testo: 'Scrivi una domanda', azione: aMano },
            { testo: 'Genera con l’AI…', azione: conAI },
        ], 'Altre fonti');
        altre.classList.add('cql-altre');
        v.corpo.append(h('div.pagina.modulo.cql', null, h('p.tenue.piccolo', null, 'Sul dispositivo, senza AI: le domande già presenti vengono saltate. Controlla le altre sulle fonti del corso prima di salvare.'), h('div.cql-campi', null, campo('Materia', materia.el), campo('Titolo', titolo), campo('Step', step)), testo, h('div.cql-azioni', null, leggiBtn, altre), breaker, elenco, h('details.cq-avanzate.cql-pagine', null, h('summary', null, 'Pagine di riferimento (facoltative)'), campo('Pagine o estratti', estratti), lettore.el), h('div.bottoni', null, salvaBtn), pipe));
        disegna();
        aggiornaPipe();
        if (pre.appunto) {
            const a = app.find(x => x.id === pre.appunto) || Stato.prendi(pre.appunto);
            if (a && !a.deleted)
                usaAppunto(a);
        }
        if (!navigator.webdriver || window.__aiutiAuto)
            setTimeout(() => conAiuti(() => Aiuti.uno((imp().aiutiVisti || []).includes('cqlaltre') ? 'lungoleggi' : 'cqlaltre'), true), 700);
    }
    return { apri: leggero };
})();
