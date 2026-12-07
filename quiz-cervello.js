"use strict";
const CervelloQuiz = (() => {
    const { n2, parole, limiteTesto, leggi, controlla, correttaLunga, LUNGA, fontiDi } = (() => { try {
        return CreaQuiz.interni;
    }
    catch {
        return {};
    } })();
    const normR = (s) => n2(s).replace(',', '.').replace(/[^a-z0-9.\- ]/g, '').trim();
    function giustaR(v, a) { const x = normR(v); return !!x && a.some(y => { const z = normR(y); return x === z || (/^-?\d+(\.\d+)?$/.test(x) && /^-?\d+(\.\d+)?$/.test(z) && Number(x) === Number(z)); }); }
    function linkFonte(fonti, f) {
        const x = fonti.find(y => f && n2(f).includes(n2(y.nome)));
        if (!x || x.id === 'testo-incollato')
            return undefined;
        const p = /p\.\s*(\d+)/.exec(f);
        return 'https://drive.google.com/file/d/' + x.id + '/view' + (p ? '#page=' + p[1] : '');
    }
    const LEZIONE = [
        [/corretta è la più lunga/, 'Scrivi l\'opzione corretta breve quanto i distrattori: mai la più lunga né la più dettagliata.'],
        [/contenuta in un distrattore/, 'Il testo della corretta non deve comparire dentro un distrattore.'],
        [/citazione non trovata/, 'Copia le citazioni carattere per carattere dalle FONTI (stessa punteggiatura), senza riassumere né unire frasi diverse.'],
        [/non digitabile/, 'Nei completamenti solo risposte digitabili da tastiera: niente apici, pedici, ², ·, Δ, π, frecce.'],
        [/4 «perché/, 'Per ogni multipla scrivi esattamente 4 testi in "ew", uno per distrattore, nello stesso ordine.'],
        [/alla cieca|più risposte difendibili/, 'Ogni multipla deve avere UNA sola risposta difendibile secondo la fonte: distrattori chiaramente sbagliati, niente opzioni parzialmente vere.'],
        [/ha completato con/, 'Nei completamenti la frase deve ammettere una sola risposta: aggiungi contesto e metti tra le risposte accettate le varianti corrette.'],
        [/quasi uguale/, 'Varia concetto e formulazione di ogni domanda: niente domande che chiedono la stessa cosa.'],
        [/manca lo spazio/, 'Nei completamenti scrivi «……» nel punto dove va la risposta.'],
        [/troppo corta/, 'La correzione deve avere almeno 4 passaggi: Cosa chiede, Il concetto, i Passaggi, In sintesi.'],
        [/^contenuto:/, 'Controlla ogni affermazione sulla fonte prima di scriverla; niente dati che la fonte non contiene.'],
        [/^italiano:/, 'Rileggi l\'italiano: accordi, accenti (è/e, perché, più), apostrofi e punteggiatura.'],
    ];
    function impara(problemi, materia) {
        for (const p of problemi)
            for (const [re, l] of LEZIONE)
                if (re.test(p)) {
                    MemoriaIA.nota('quiz', 'lezione', l.slice(0, 60), l);
                    if (/^italiano:/.test(p))
                        MemoriaIA.nota('quiz', 'lezione', 'ita-' + p.slice(9, 60), 'Errore già fatto (' + materia + '): ' + p.slice(9, 160));
                }
    }
    const REGOLE = [
        'Adatta il linguaggio, gli esempi e le applicazioni alla materia e alle fonti indicate. Italiano corretto e frasi chiare.',
        'Usa SOLO le informazioni delle FONTI: niente dati, numeri o fatti che non ci sono. Se un calcolo serve, i dati devono essere nel testo della domanda.',
        REGOLA_ARGOMENTO,
        'Multiple (t:"mcq"): 5 opzioni in "o", la CORRETTA È SEMPRE LA PRIMA (verranno mescolate). La corretta NON deve essere la più lunga né la più dettagliata: scrivila breve e simile ai distrattori; allunga i distrattori se serve. Ogni distrattore nasce da un errore tipico preciso (formula invertita, unità non convertita, fattore 2, concetti simili confusi, lettura affrettata).',
        'Completamenti (t:"fill", lv:"Completamento"): testo con «……» al posto della risposta; "a" = risposte accettate DIGITABILI da tastiera iPhone (numeri semplici, parole; niente apici, pedici, ², ⁻, ·, Δ, π, →); varianti utili (sinonimi, singolare/plurale, con/senza unità); "show" = risposta da mostrare.',
        'Tipi "lv": Sbarramento (teoria), Applicativo, Trabocchetto, Problema (calcoli), Completamento. Mix adeguato a quanto richiesto.',
        'Correzione "e" = array di passaggi DISCORSIVI (come un tutor che spiega a voce): "Cosa chiede: …", "Il concetto: … (dove si trova nella fonte)", poi "Passaggio 1: …", "Passaggio 2: …" (nei calcoli: formula, formula inversa esplicita, da dove viene OGNI numero, conversioni di unità esplicite, unità fino in fondo), infine "In sintesi: …" (la regola da ricordare). Minimo 4 elementi.',
        '"ew" (solo mcq) = 4 testi, uno per ogni distrattore nello stesso ordine di o[1..4]: perché è sbagliato e quale errore di ragionamento c\'è dietro. Per i completamenti "ew" = 1 testo con gli errori più probabili.',
        '"cit" = 1-2 citazioni copiate PAROLA PER PAROLA dalle FONTI (frase intera, 10-50 parole), con "f" = nome del file e pagina come indicato tra [[ ]]. Non riformulare le citazioni. "r" = fonte breve (file, pagina).',
        'Niente domande duplicate o quasi uguali tra loro né con quelle elencate come già presenti.',
    ];
    const GIA_MAX = 1500;
    function ultimeGia(gia, max = GIA_MAX) {
        const out = [];
        let tot = 50;
        for (let i = gia.length - 1; i >= 0 && out.length < 40; i--) {
            const q = gia[i].length > 90 ? gia[i].slice(0, 89) + '…' : gia[i];
            if (tot + q.length + 3 > max)
                break;
            out.unshift(q);
            tot += q.length + 3;
        }
        return out;
    }
    function msgGenera(o, fonti, nMcq, nFill, gia, applicazioni, feedback = '') {
        return [{ role: 'system', content: 'Sei un docente esperto che scrive schede di quiz di ' + o.materia + '. Regole obbligatorie:\n- ' + REGOLE.join('\n- ') + MemoriaIA.linee('quiz', 8) + '\nRispondi SOLO con JSON valido: {"applicazioni":["sottoargomento — azione concreta"],"domande":[{"applicazione","t","lv","q","o","e","ew","a","show","r","cit":[{"t","f"}]}]}.' },
            { role: 'user', content: 'ARGOMENTO: ' + o.argomento + '\nCOSA VOGLIO: ' + o.cosa + (o.extra ? '\nINDICAZIONI: ' + o.extra : '') + '\n\nScrivi ' + (nMcq ? nMcq + ' domande a risposta multipla' : '') + (nMcq && nFill ? ' e ' : '') + (nFill ? nFill + ' completamenti' : '') + ' (prima le multiple).'
                    + (applicazioni.length ? '\nUsa queste applicazioni, copiando il nome esatto in ogni domanda: ' + JSON.stringify(applicazioni)
                        : '\nRicava dalle fonti le applicazioni richieste per questo argomento, incluse quelle che non entrano nel quiz. Elencale in applicazioni. Per ogni domanda copia in applicazione la voce che mette alla prova.')
                    + (gia.length ? '\n\nDOMANDE GIÀ PRESENTI (non ripeterle):\n- ' + gia.join('\n- ') : '') + (feedback ? '\n\nCORREGGI QUESTI PROBLEMI:\n' + feedback : '')
                    + '\n\nFONTI:\n' + fonti.map(f => f.testo).join('\n\n') }];
    }
    let chiamata = null, uscita = 0;
    async function chiediMisurato(misure, ...parametri) {
        const [messaggi, fase] = parametri, m = { fase, caratteri: messaggi.reduce((n, x) => n + x.content.length, 0) }, t0 = Date.now();
        misure.push(m);
        if (uscita)
            parametri[2] = { ...(parametri[2] || {}), maxOut: uscita, tronca: false, prudente: true };
        const r = await (chiamata ? chiamata(...parametri) : IA.chiedi(...parametri));
        m.uscita = JSON.stringify(r?.j ?? '').length;
        m.ms = Date.now() - t0;
        if (r?.uso) {
            m.tokIn = r.uso.in;
            m.tokOut = r.uso.out;
        }
        return r;
    }
    const CLASSI = [[/^la corretta è la più lunga/, 'lunga'], [/^la corretta è contenuta/, 'contenuta'], [/opzioni uguali/, 'uguali'], [/4 «perché/, 'ew'],
        [/troppo corta/, 'passi'], [/servono 5 opzioni/, 'opzioni'], [/quasi uguale/, 'doppione'], [/citazione non trovata/, 'citazione'], [/testo mancante/, 'testo'],
        [/tipo sconosciuto/, 'tipo'], [/risposte accettate|non digitabile|manca lo spazio/, 'fill'], [/altra opzione|ha completato con/, 'rev-altra'],
        [/più risposte difendibili/, 'rev-ambigua'], [/^contenuto:/, 'rev-contenuto'], [/^italiano:/, 'rev-italiano'], [/^Correzione:/, 'rev-correzione'],
        [/Applicazione didattica/, 'rev-applicazione'], [/Copertura/, 'copertura'], [/Esito|incompleto/, 'rev-incompleto'], [/Revisione/, 'rev-pausa']];
    const classe = (m) => (CLASSI.find(([re]) => re.test(m)) || [0, 'altro'])[1];
    const citate = (cit, testo) => {
        const ci = cit.map(x => n2(String(x?.t || ''))).filter(x => x.length > 20);
        return testo.split(/(?=\[\[)/).filter(p => { const t = n2(p); return ci.some(x => t.includes(x)); }).join('\n\n');
    };
    const dorme = (ms) => new Promise(ok => setTimeout(ok, ms));
    const inPausa = (e) => !!e?.transitorio || /in pausa per i limiti|Limite gratuito raggiunto/i.test(String(e?.message || e));
    const SOVRACCARICO = /sovraccaric|non raggiungibil/i;
    function attesaRevisore() {
        const ora = Date.now(), fine = Object.values(IA.snapshotQuote().provider)
            .filter(x => x.haChiave && x.ripristinoIl && x.ripristinoIl > ora).map(x => x.ripristinoIl);
        return Math.min(90e3, Math.max(1e3, fine.length ? Math.min(...fine) - ora + 500 : 65e3));
    }
    async function revisiona(ds, fonti, evita, specifica = '', misure = []) {
        const L = 'ABCDE', ordini = ds.map(d => d.t === 'mcq' ? mescolaU([0, 1, 2, 3, 4]) : []);
        const elenco = ds.map((d, i) => (d.t === 'mcq' ? i + ') ' + d.q + '\n' + ordini[i].map((k, j) => '   ' + L[j] + ') ' + d.o[k]).join('\n') : i + ') [completamento] ' + d.q) + (d.applicazione ? '\nApplicazione da verificare: ' + d.applicazione : ''));
        const r = await chiediMisurato(misure, [{ role: 'system', content: 'Sei un revisore severo di quiz universitari italiani. Hai SOLO le fonti. Rispondi in JSON.' },
            { role: 'user', content: 'Risolvi ogni domanda basandoti SOLO sulle fonti, poi controllala. JSON: {"esiti":[{"i":numero,"risposta":"lettera A-E oppure testo del completamento","ambigua":bool,"errori_contenuto":"…o vuoto","errori_italiano":"…o vuoto","applicazione_verificata":bool}]}, un esito per OGNI domanda. applicazione_verificata (se è indicata una applicazione): vera solo se la fonte sostiene questa applicazione e rispondere richiede davvero quella capacità. Segnala in errori_contenuto gli indizi da dettaglio, concordanza grammaticale o ripetizione della consegna, i distrattori implausibili e gli scostamenti dalla specifica confermata. ' + specifica + ' Segnala come ambigua una multipla con più opzioni difendibili. Segnala errori di italiano (ortografia, grammatica, concordanze, punteggiatura) anche piccoli.\n\nDOMANDE:\n' + elenco.join('\n\n') + '\n\nFONTI:\n' + fonti.map(f => f.testo).join('\n\n') }], 'revisiona', { evita, temp: 0 });
        const esiti = new Map();
        for (const x of (r.j && r.j.esiti) || []) {
            if (!x || !Number.isInteger(x.i) || !ds[x.i])
                continue;
            const i = x.i, d = ds[i], p = [];
            if (esiti.has(i) || typeof x.risposta !== 'string' || !x.risposta.trim() ||
                typeof x.ambigua !== 'boolean' || typeof x.errori_contenuto !== 'string' || typeof x.errori_italiano !== 'string') {
                esiti.set(i, ['Esito incompleto o duplicato.']);
                continue;
            }
            if (d.t === 'mcq') {
                const lettera = x.risposta.trim().toUpperCase();
                const k = /^[A-E]$/.test(lettera) ? L.indexOf(lettera) : -1;
                if (k < 0 || ordini[i][k] !== 0)
                    p.push('il revisore, risolvendola alla cieca, ha scelto un\'altra opzione: la domanda è ambigua o la risposta indicata è sbagliata');
            }
            else if (!giustaR(String(x.risposta || ''), d.a || []))
                p.push('il revisore ha completato con «' + String(x.risposta || '').slice(0, 40) + '»: rendi la frase univoca o aggiungi la variante se corretta');
            if (d.applicazione && x.applicazione_verificata !== true)
                p.push('Applicazione didattica da verificare.');
            if (x.ambigua)
                p.push('più risposte difendibili');
            if (x.errori_contenuto && String(x.errori_contenuto).trim().length > 0)
                p.push('contenuto: ' + x.errori_contenuto);
            if (x.errori_italiano && String(x.errori_italiano).trim().length > 0)
                p.push('italiano: ' + x.errori_italiano);
            esiti.set(i, p);
        }
        const correzioni = ds.flatMap((d, i) => esiti.get(i)?.length === 0 ? [{
                i, domanda: d.q, opzioni: d.o, risposta: d.t === 'mcq' ? d.o[0] : d.a,
                mostrata: d.show, spiegazione: d.e, motivi: d.ew, citazioni: d.cit,
            }] : []);
        if (correzioni.length) {
            const tutte = fonti.map(f => f.testo).join('\n\n');
            const controllo = await chiediMisurato(misure, [
                { role: 'system', content: 'Sei un revisore delle correzioni didattiche. Rispondi in JSON.' },
                { role: 'user', content: 'Verifica sui brani delle fonti la pertinenza delle citazioni, la risposta mostrata, ogni passaggio, formule e unità se pertinenti, e il motivo di ciascun distrattore nel suo ordine. Per i completamenti controlla varianti accettate ed errori tipici. Restituisci {"correzioni":[{"i":numero,"problema":stringa}]}, con problema vuoto solo se tutti i controlli passano.\n' + JSON.stringify(correzioni) + '\nFONTI:\n' + (citate(correzioni.flatMap(x => x.citazioni || []), tutte) || tutte) },
            ], 'revisiona', { evita, temp: 0 });
            const cj = controllo.j || {}, giudizi = (Array.isArray(cj.correzioni) ? cj.correzioni : Array.isArray(cj.corrections) ? cj.corrections : []).map((v) => v && v.problema === undefined ? { ...v, problema: v.issue } : v);
            for (const { i } of correzioni) {
                const voci = giudizi.filter((v) => typeof v === 'object' && v !== null && 'i' in v && v.i === i);
                if (voci.length !== 1 || typeof voci[0].problema !== 'string')
                    esiti.set(i, ['Esito incompleto o duplicato.']);
                else if (voci[0].problema.trim())
                    esiti.set(i, ['Correzione: ' + voci[0].problema.trim()]);
            }
        }
        return { esiti, modello: r.modello, prov: r.prov };
    }
    async function scrivi(c, nM, nF, feedback, passo) {
        const out = [], { o, applicazioni } = c;
        const blocco = async (multiple, completamenti) => {
            const tutte = c.gia.concat(c.buone.concat(out).map(d => d.q)), oo = { ...o, extra: [o.extra, c.specifica].filter(Boolean).join('\n') };
            const senza = c.budgetPrompt ? msgGenera(oo, c.fonti, multiple, completamenti, [], applicazioni, feedback).reduce((t, m) => t + m.content.length, 0) : 0;
            const gia = ultimeGia(tutte, c.budgetPrompt ? Math.min(GIA_MAX, c.budgetPrompt - senza) : GIA_MAX);
            const r = await chiediMisurato(c.misure, msgGenera(oo, c.fonti, multiple, completamenti, gia, applicazioni, feedback), 'genera', { temp: .5 });
            c.modelli.add(r.modello);
            if (c.imparaApplicazioni && !applicazioni.length && Array.isArray(r.j?.applicazioni)) {
                for (const nome of r.j.applicazioni) {
                    if (typeof nome === 'string' && nome.trim() && !applicazioni.includes(nome.trim()))
                        applicazioni.push(nome.trim());
                }
            }
            for (const d of (r.j?.domande || []).slice(0, multiple + completamenti)) {
                const applicazione = typeof d.applicazione === 'string' ? d.applicazione.trim() : '';
                if (c.soloApplicazione && applicazione !== c.soloApplicazione)
                    continue;
                const fill = !multiple && d && typeof d.q === 'string' ? { a: typeof d.a === 'string' ? [d.a] : d.a,
                    q: /……|\.\.\.|___/.test(d.q) ? d.q : d.q.replace(/\[\s*…+\s*\]|\(\s*…+\s*\)|_{2,}|…+/, '……') } : {};
                out.push({ ...d, ...fill, _prov: r.prov, applicazione: applicazioni.includes(applicazione) ? applicazione : undefined,
                    t: multiple ? 'mcq' : 'fill', lv: multiple ? d.lv : 'Completamento' });
            }
        };
        for (let k = 0; k < nM; k += LOTTO_DOMANDE) {
            passo('Scrivo le multiple ' + (k + 1) + '–' + Math.min(nM, k + LOTTO_DOMANDE) + '…');
            await blocco(Math.min(LOTTO_DOMANDE, nM - k), 0);
        }
        if (nF) {
            passo('Scrivo i completamenti…');
            await blocco(0, nF);
        }
        return out;
    }
    async function gruppo(c, nM, nF, feedback, passo, giro = 1) {
        const candidate = await scrivi(c, nM, nF, feedback, passo);
        passo('Controlli automatici (giro ' + giro + ')…');
        const problemi = new Map(), sospese = new Map();
        candidate.forEach((d, i) => { const p = controlla(d, c.testoFonti, c.banca.concat(c.buone.map(x => x.q), candidate.filter((_, j) => j !== i).map(x => x.q))); if (p.length)
            problemi.set(d, p); });
        {
            const mcq = (x) => x && x.t === 'mcq' && Array.isArray(x.o) && x.o.length === 5;
            let tot = c.buone.filter(mcq).length, lunghe = c.buone.filter(x => mcq(x) && correttaLunga(x.o) > 0).length;
            for (const d of candidate) {
                if (problemi.has(d) || !mcq(d))
                    continue;
                if (correttaLunga(d.o) === 1) {
                    if (lunghe && (lunghe + 1) > LUNGA.quota * (tot + 1)) {
                        problemi.set(d, ['la corretta è la più lunga in troppe domande (oltre il ' + Math.round(100 * LUNGA.quota) + '%): accorciala o allunga i distrattori']);
                        continue;
                    }
                    lunghe++;
                }
                tot++;
            }
        }
        {
            const t = {};
            for (const d of candidate) {
                const k = String(d._prov || '');
                if (!k)
                    continue;
                (t[k] = t[k] || [0, 0])[1]++;
                if (!problemi.has(d))
                    t[k][0]++;
            }
            for (const k in t)
                IA.segnalaQualita('genera', k, t[k][0], t[k][1]);
        }
        const sane = candidate.filter(d => !problemi.has(d));
        if (sane.length) {
            passo('Revisione indipendente: un altro modello risolve le domande alla cieca e controlla l\'italiano…');
            const gen = Array.from(c.modelli).pop() || '';
            try {
                const rv = await revisiona(sane, c.fonti, gen, c.specifica, c.misure).catch(async (e) => {
                    if (c.rilanciaRevisione || !inPausa(e))
                        throw e;
                    const ms = attesaRevisore();
                    passo('Il revisore è ' + (SOVRACCARICO.test(String(e?.message || e)) ? 'sovraccarico' : 'in pausa per il limite gratuito') + ': riprendo alle ' + new Date(Date.now() + ms).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) + '…');
                    await dorme(ms);
                    return revisiona(sane, c.fonti, gen, c.specifica, c.misure);
                });
                c.modelli.add(rv.modello);
                {
                    const mal = sane.filter((_, i) => { const e = rv.esiti.get(i); return !e || e[0] === 'Esito incompleto o duplicato.' || e.some(m => /ha scelto un'altra opzione/.test(m)); }).length;
                    if (rv.prov)
                        IA.segnalaQualita('revisiona', rv.prov, sane.length - mal, sane.length);
                }
                sane.forEach((d, i) => {
                    const p = rv.esiti.get(i);
                    if (c.scheda && d.applicazione !== c.scheda.copertura)
                        sospese.set(d, 'Copertura della scheda non confermata.');
                    else if (!p || p[0] === 'Esito incompleto o duplicato.')
                        sospese.set(d, p ? p[0] : 'Esito del revisore mancante.');
                    else if (p.length) {
                        sospese.set(d, p.join(' · '));
                        problemi.set(d, p);
                    }
                });
            }
            catch (e) {
                if (c.rilanciaRevisione)
                    throw e;
                if (inPausa(e))
                    c.revisoreInPausa = true;
                passo(c.revisoreInPausa ? 'Revisore ancora in pausa: salvo le domande da rivedere, le rigeneri o le rivedi quando l’AI torna disponibile.' : 'Revisione interrotta. Salvo le domande da rivedere.');
                sane.forEach(d => sospese.set(d, c.revisoreInPausa ? 'Revisione non fatta: l’AI gratuita era in pausa.' : 'Revisione interrotta.'));
            }
        }
        problemi.forEach(p => impara(p, c.o.materia));
        {
            const motivi = {};
            for (const d of candidate)
                if (problemi.has(d) || sospese.has(d))
                    for (const k of new Set((problemi.get(d) || [sospese.get(d)]).map(classe)))
                        motivi[k] = (motivi[k] || 0) + 1;
            c.misure.push({ fase: 'esito', caratteri: 0, candidate: candidate.length, revisionate: sane.length, pronte: sane.filter(d => !sospese.has(d)).length, motivi });
        }
        return { pronte: sane.filter(d => !sospese.has(d)), sospese: Array.from(sospese), scartate: candidate.filter(d => problemi.has(d) && !sospese.has(d)).length,
            difetti: candidate.filter(d => problemi.has(d) || sospese.has(d)).map(d => [d, (problemi.get(d) || [sospese.get(d)]).join('; ')]) };
    }
    async function finestraLotto(o, fonti, da, vicino) {
        const base = msgGenera(o, [], o.nMcq, o.nFill, [], [], '').reduce((t, m) => t + m.content.length, 0) + RISERVA_LOTTO;
        const budget = await IA.budgetComune('genera', IA.USCITA.genera, base + 2000);
        if (budget === null)
            return null;
        const max = Math.min(FONTE_LOTTO, budget - base);
        if (fonti.reduce((t, f) => t + f.testo.length, 0) <= max)
            return null;
        const pagine = fonti.flatMap(f => f.testo.split(/(?=\[\[)/).filter(p => p.trim()).flatMap(p => {
            const testa = (p.match(/^\[\[[^\]]*\]\]/) || [''])[0];
            return CodaQuizRunner.pagineTesto(p.slice(testa.length), Math.min(5000, max - testa.length - 2)).map(x => ({ f, testa, testo: x.testo }));
        }));
        if (!pagine.length)
            return null;
        const v = n2(vicino || '').slice(0, 60), i = v ? pagine.findIndex(p => n2(p.testo).includes(v)) : -1;
        const { scelti: scelte, cursore } = CodaQuizRunner.finestra(pagine, i < 0 ? da : i, max, p => p.testa.length + 2);
        const per = new Map();
        for (const p of scelte) {
            const a = per.get(p.f) || [];
            a.push((p.testa ? p.testa + '\n' : '') + p.testo);
            per.set(p.f, a);
        }
        return { fonti: Array.from(per, ([f, t]) => ({ ...f, testo: t.join('\n\n') })), cursore, budget };
    }
    const RISERVA_LOTTO = 800;
    async function crea(o, passo, destinazione) {
        const chiavi = Array.from(new Set((o.argomento + ' ' + o.extra).split(/[\s,;:/()«»"]+/).map(n2).filter(w => w.length > 3))).slice(0, 12);
        const fonti = [];
        const testoIncollato = o.testoIncollato?.trim();
        const quota = limiteTesto(o.fonti.length + (testoIncollato ? 1 : 0));
        if (testoIncollato) {
            if (testoIncollato.length > quota && !destinazione)
                throw new Error('Il testo supera il limite per queste fonti (' + quota + ' caratteri). Riduci il testo o togli una fonte.');
            fonti.push({ id: 'testo-incollato', nome: 'Testo incollato', pagine: '', testo: '[[Testo incollato]]\n' + testoIncollato });
        }
        for (const f of o.fonti) {
            const x = await leggi(f, chiavi, quota, passo, o.argomento);
            if (x)
                fonti.push(x);
        }
        if (!fonti.length)
            throw new Error('Nelle fonti scelte non ho trovato pagine su «' + o.argomento + '». Prova parole chiave diverse (sinonimi, nome del capitolo) o altre fonti.');
        const scheda = o.scheda === undefined ? undefined : o.pianoSchede?.[o.scheda];
        const misure = [];
        if (scheda) {
            const termini = Array.from(parole(scheda.micro + ' ' + scheda.copertura));
            for (const fonte of fonti) {
                const pagine = fonte.testo.split(/(?=\[\[)/).filter(p => p.trim() && !/^\[\[Testo incollato\]\]\s*$/.test(p));
                if (pagine.length < 2)
                    continue;
                const pertinenti = pagine.filter(p => termini.some(w => parole(p).has(w)));
                if (pertinenti.length)
                    fonte.testo = pertinenti.join('\n');
            }
        }
        const q = destinazione?.quiz, d0 = q && [...q.domande, ...(q.daRivedere || []).map(x => x.domanda)].find(d => d.id === (destinazione?.sostituisci || destinazione?.rigenera?.[0]));
        const tutteFonti = fonti.slice(), finestra = q ? await finestraLotto(o, fonti, q.cursoreFonte || 0, d0?.cit?.[0]?.t) : null;
        if (finestra)
            fonti.splice(0, fonti.length, ...finestra.fonti);
        const testoFonti = fonti.map(f => f.testo).join('\n');
        const banca = Stato.tutti('qcreato').flatMap(r => r.domande.map(d => d.q)).slice(-200);
        if (destinazione)
            banca.push(...destinazione.quiz.domande.map(d => d.q), ...(destinazione.quiz.daRivedere || []).map(x => x.domanda.q));
        const specifica = scheda ? 'Scheda confermata: ' + JSON.stringify(scheda) : '';
        const c = { o, fonti, testoFonti, banca, gia: (destinazione?.quiz.domande || []).map(d => d.q), buone: [], modelli: new Set(), misure, specifica, scheda,
            applicazioni: destinazione?.applicazione ? [destinazione.applicazione] : scheda ? [scheda.copertura] : [...(destinazione?.quiz.applicazioni || [])],
            soloApplicazione: destinazione?.applicazione, imparaApplicazioni: !destinazione || !!destinazione.lotto, budgetPrompt: finestra?.budget };
        const { modelli, applicazioni } = c;
        let scartate = 0, fb = '';
        const sospese = new Map();
        const giri = destinazione?.lotto ? 1 : 3;
        for (let giro = 1; giro <= giri; giro++) {
            const mancaM = o.nMcq - c.buone.filter(d => d.t === 'mcq').length, mancaF = o.nFill - c.buone.filter(d => d.t === 'fill').length;
            if (mancaM <= 0 && mancaF <= 0 || c.revisoreInPausa)
                break;
            if (giro > 1)
                passo('Rigenero ' + (Math.max(0, mancaM) + Math.max(0, mancaF)) + ' domande con i problemi trovati…');
            const f2 = giro > 1 && finestra && await finestraLotto(o, tutteFonti, q.cursoreFonte || 0, d0?.cit?.[0]?.t);
            if (f2)
                Object.assign(c, { fonti: f2.fonti, testoFonti: f2.fonti.map(f => f.testo).join('\n'), budgetPrompt: f2.budget });
            const g = await gruppo(c, Math.max(0, mancaM), Math.max(0, mancaF), fb, passo, giro);
            c.buone.push(...g.pronte);
            g.sospese.forEach(([d, m]) => sospese.set(d, m));
            scartate += g.scartate;
            fb = g.difetti.slice(0, 8).map(([d, m]) => '- «' + String(d.q).slice(0, 90) + '»: ' + m).join('\n');
        }
        let buone = c.buone;
        buone = buone.filter(d => d.t === 'mcq').slice(0, o.nMcq).concat(buone.filter(d => d.t === 'fill').slice(0, o.nFill));
        if (!buone.length && !sospese.size && (!destinazione?.lotto || !scartate))
            throw new Error('Nessuna domanda ha superato i controlli. Prova con fonti più pertinenti o un argomento più preciso.');
        const id = destinazione?.quiz.id || 'qc-' + uid();
        const converti = (d, i) => ({ schedaQuiz: o.scheda, id: id + '-' + (destinazione ? uid() : i + 1), sk: id, applicazione: d.applicazione, t: d.t, lv: d.lv, q: String(d.q).trim(), o: d.t === 'mcq' ? d.o.map((x) => String(x).trim()) : undefined,
            a: d.t === 'fill' ? d.a.map(String) : undefined, show: d.t === 'fill' ? String(d.show || d.a[0]) : undefined, e: d.e.map(String), ew: (d.ew || []).map(String), r: String(d.r || fonti[0].nome),
            cit: d.cit.map((c) => {
                const fonte = fonti.find(f => n2(f.testo).includes(n2(c.t)));
                const porzione = fonte?.testo.split(/(?=\[\[)/).find(t => n2(t).includes(n2(c.t)));
                const nome = porzione?.match(/^\[\[([^\]]+)\]\]/)?.[1] || fonte?.nome || '';
                return { t: c.t.trim(), f: nome, l: linkFonte(fonti, nome) };
            }), gen: true });
        const domande = buone.map(converti);
        const daRivedere = ['mcq', 'fill'].flatMap(tipo => Array.from(sospese).filter(([d]) => d.t === tipo)
            .slice(0, (tipo === 'mcq' ? o.nMcq : o.nFill) - domande.filter(d => d.t === tipo).length)
            .map(([d, motivo], i) => ({ domanda: converti(d, domande.length + (tipo === 'fill' ? o.nMcq : 0) + i), motivo })));
        if (destinazione) {
            const precedente = destinazione.quiz;
            const attuale = Stato.prendi(id);
            if (!attuale || attuale.deleted || attuale.acc !== precedente.acc || attuale.updatedAt !== precedente.updatedAt) {
                throw new Error('Il quiz è cambiato. Riapri la mappa per aggiornarlo.');
            }
            let pendenti = attuale.daRivedere || [];
            if (destinazione.sostituisci) {
                if (!domande.length)
                    throw new Error('Sostituzione non approvata. La domanda originale resta da rivedere. ' + (daRivedere[0]?.motivo || ''));
                pendenti = pendenti.filter(x => x.domanda.id !== destinazione.sostituisci);
            }
            else if (destinazione.rigenera) {
                const via = new Set();
                for (const tipo of ['mcq', 'fill']) {
                    const n = domande.filter(d => d.t === tipo).length;
                    pendenti.filter(x => x.domanda.t === tipo && destinazione.rigenera.includes(x.domanda.id)).slice(0, n).forEach(x => via.add(x.domanda.id));
                }
                pendenti = pendenti.filter(x => !via.has(x.domanda.id)).map(x => destinazione.rigenera.includes(x.domanda.id) ? { ...x, tentativi: (x.tentativi || 0) + 1 } : x);
            }
            else {
                pendenti = pendenti.concat(daRivedere);
            }
            const posizione = attuale.domande.findIndex(d => d.id === destinazione.sostituisci);
            const aggiornate = attuale.domande.slice();
            aggiornate.splice(posizione < 0 ? aggiornate.length : posizione, posizione < 0 ? 0 : 1, ...domande);
            const aggiornato = { ...attuale, misure: (attuale.misure || []).concat(misure), domande: aggiornate, daRivedere: pendenti,
                modelli: Array.from(new Set(attuale.modelli.concat(Array.from(modelli)))), scartate: attuale.scartate + scartate };
            if (destinazione.lotto && attuale.ripresa) {
                aggiornato.fonti = tutteFonti.map(f => ({ nome: f.nome, id: f.id, pagine: f.pagine, mimeType: o.fonti.find(x => x.id === f.id)?.mimeType }));
                if (finestra)
                    aggiornato.cursoreFonte = finestra.cursore;
                aggiornato.applicazioni = Array.from(new Set([...(attuale.applicazioni || []), ...applicazioni]));
                const tutte = aggiornato.domande, presF = tutte.filter(d => d.t === 'fill').length;
                let rip = attuale.ripresa;
                if (o.nFill && !domande.some(d => d.t === 'fill') && !rip.pianoSchede) {
                    rip = { ...rip, vuotiF: (rip.vuotiF || 0) + 1 };
                    if (rip.vuotiF >= 2 && rip.nFill > presF) {
                        passo('I completamenti non superano i controlli: li sostituisco con ' + (rip.nFill - presF) + ' multiple…');
                        rip = { ...rip, nMcq: rip.nMcq + rip.nFill - presF, nFill: presF };
                    }
                    aggiornato.ripresa = rip;
                }
                const mancanoM = tutte.filter(d => d.t === 'mcq').length < rip.nMcq;
                const mancanoF = presF < rip.nFill;
                if (!mancanoM && !mancanoF)
                    delete aggiornato.ripresa;
            }
            await Stato.salva(aggiornato);
            return aggiornato;
        }
        const rec = { id, misure, type: 'qcreato', updatedAt: 0, titolo: o.argomento.charAt(0).toUpperCase() + o.argomento.slice(1), materia: o.materia, argomento: o.argomento, cosa: o.cosa,
            fonti: fonti.map(f => ({ nome: f.nome, id: f.id, pagine: f.pagine, mimeType: o.fonti.find(x => x.id === f.id)?.mimeType })), testoIncollato, applicazioni, domande, daRivedere, creato: new Date().toISOString(), modelli: Array.from(modelli), scartate };
        Stato.salva(rec);
        Trova.ricordaPosto(o.argomento, o.fonti.filter(f => fonti.some(x => x.id === f.id)));
        for (const f of fonti) {
            const pp = new Set();
            for (const d of domande)
                for (const c of d.cit || []) {
                    const m = /p\.\s*(\d+)/.exec(c.f);
                    if (m && n2(c.f).includes(n2(f.nome).slice(0, 15)))
                        pp.add(m[1]);
                }
            if (pp.size)
                MemoriaIA.nota('ricerca', 'pagine', f.id + '|' + o.argomento, Array.from(pp).join(','));
        }
        return rec;
    }
    async function rigeneraTutte(r, passo) {
        const fonti = await fontiDi(r);
        const gruppi = new Map();
        for (const x of r.daRivedere || [])
            gruppi.set(x.domanda.schedaQuiz, [...(gruppi.get(x.domanda.schedaQuiz) || []), x]);
        for (const [scheda, coda] of gruppi) {
            const nMcq = coda.filter(x => x.domanda.t === 'mcq').length;
            const extra = 'Riscrivi queste domande correggendo il problema indicato:\n' + coda.slice(0, 12).map(x => '- «' + x.domanda.q.slice(0, 120) + '»' + (x.domanda.applicazione ? ' (applicazione: ' + x.domanda.applicazione + ')' : '') + ': ' + x.motivo).join('\n');
            r = await crea({ ...r, scheda, fonti, extra, nMcq, nFill: coda.length - nMcq }, passo, { quiz: Stato.prendi(r.id) || r, rigenera: coda.map(x => x.domanda.id) });
        }
        return r;
    }
    async function lotto(r, passo) {
        const o = r.ripresa, tutte = r.domande;
        const scheda = o.pianoSchede?.findIndex((s, i) => tutte.filter(d => d.schedaQuiz === i).length < s.multiple + s.completamenti);
        const target = scheda === undefined ? undefined : o.pianoSchede?.[scheda];
        const presenti = target ? tutte.filter(d => d.schedaQuiz === scheda) : tutte;
        const nMcq = Math.min(LOTTO_DOMANDE, Math.max(0, (target?.multiple ?? o.nMcq) - presenti.filter(d => d.t === 'mcq').length));
        const nFill = Math.min(LOTTO_DOMANDE - nMcq, Math.max(0, (target?.completamenti ?? o.nFill) - presenti.filter(d => d.t === 'fill').length));
        return crea({ ...o, scheda, nMcq, nFill }, passo, { quiz: r, lotto: true });
    }
    const TRANSITORIO = /429|limite|quota|pausa|rete|network|fetch|timeout|tempo|5\d\d/i;
    async function generaInCoda(o, r, stato) {
        await caricaStrumentiQuiz();
        const acc = CodaQuiz.accountAttuale(), src = { tipo: 'qcreato', id: r.id, versione: 'v1' }, spec = { quantita: o.nMcq + o.nFill }, tot = o.nMcq + o.nFill;
        let l = await CodaQuiz.aggiungi(acc, src, spec);
        if (l.stato === 'completato' || l.stato === 'annullato') {
            await CodaQuiz.elimina(acc, l.id);
            l = await CodaQuiz.aggiungi(acc, src, spec);
        }
        if (l.stato === 'in_pausa')
            l = await CodaQuiz.riprendi(acc, l.id, Date.now(), true);
        const maxLotti = Math.ceil(tot / LOTTO_DOMANDE * 2) + 3;
        for (let lotti = 1;; lotti++) {
            const x = Stato.prendi(r.id) || r;
            if (lotti > maxLotti && x.ripresa) {
                const y = { ...x };
                delete y.ripresa;
                await Stato.salva(y);
            }
            const fatti = x.domande.length;
            const e = await CodaQuizRunner.avanza(acc, undefined, { soloLavori: [l.id], passo: t => { stato.textContent = fatti + '/' + tot + ' · ' + t; } });
            if (e.esito === 'completato')
                break;
            if (e.esito === 'checkpoint')
                continue;
            if (e.esito === 'occupato') {
                stato.textContent = 'Un’altra scheda sta generando questo quiz…';
                await dorme(5000);
                await CodaQuiz.recuperaInterrotti(acc);
                lotti--;
                continue;
            }
            const ll = e.lavoro || (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
            if (!ll || ll.stato === 'completato')
                break;
            if (ll.stato === 'in_pausa' || ll.stato === 'annullato')
                throw new Error(ll.ultimoErrore || 'Generazione in pausa.');
            if (ll.stato === 'in_esecuzione') {
                stato.textContent = 'Riprendo la generazione interrotta…';
                await dorme(5000);
                await CodaQuiz.recuperaInterrotti(acc);
                lotti--;
                continue;
            }
            if (e.esito === 'rimandato' && !e.transitorio && !TRANSITORIO.test(e.errore || '')) {
                await CodaQuiz.pausa(acc, l.id);
                throw new Error(e.errore || 'Generazione interrotta.');
            }
            const attesa = Math.max(1000, (ll.prossimoTentativoIl || 0) - Date.now());
            stato.textContent = (e.esito !== 'rimandato' ? 'In attesa' : SOVRACCARICO.test(e.errore || '') ? 'Modelli AI sovraccarichi' : 'Limite del provider') + ': riprendo da solo alle ' + new Date(Date.now() + attesa).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });
            lotti--;
            await dorme(attesa);
        }
        return Stato.prendi(r.id) || r;
    }
    async function daPagine(x, passo) {
        const testo = x.pagine.map(p => '[[' + (p.fileNome || x.nome) + ', p. ' + (p.paginaFile || p.n) + ']]\n' + p.testo).join('\n\n');
        const o = { argomento: x.argomento, materia: x.materia, cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: x.extra, fonti: [], nMcq: x.n, nFill: 0 };
        const c = { o, fonti: [{ id: x.id, nome: x.nome, pagine: x.pagine.map(p => p.paginaFile || p.n).join(','), testo }], testoFonti: testo, banca: x.gia.slice(-200), gia: x.gia.slice(-40),
            buone: [], modelli: new Set(), misure: [], specifica: '', applicazioni: [], imparaApplicazioni: true, rilanciaRevisione: true, budgetPrompt: x.budgetPrompt };
        const prima = [chiamata, uscita], base = x.chiama || IA.chiedi, provider = new Set();
        chiamata = async (...p) => { const r = await base(...p); if (r && r.prov)
            provider.add(String(r.prov)); return r; };
        uscita = x.maxOut || 0;
        try {
            const g = await gruppo(c, x.n, 0, x.feedback || '', passo);
            return { ...g, modelli: Array.from(c.modelli), provider: Array.from(provider), misure: c.misure };
        }
        finally {
            [chiamata, uscita] = prima;
        }
    }
    return { crea, rigeneraTutte, lotto, generaInCoda, daPagine };
})();
