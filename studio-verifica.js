"use strict";
const QualitaFonteStudio = (() => {
    function durata(osservazioni) {
        const valide = osservazioni.filter(ms => Number.isFinite(ms) && ms >= 1000 && ms <= 1800000).slice(-30).sort((a, b) => a - b);
        if (valide.length < 3)
            return { secondi: 60, campione: 0 };
        const i = Math.floor(valide.length / 2), mediana = valide.length % 2 ? valide[i] : (valide[i - 1] + valide[i]) / 2;
        return { secondi: Math.max(60, Math.ceil(mediana / 1000)), campione: valide.length };
    }
    const testo = (v) => String(v || '').normalize('NFC').toLowerCase().replace(/\s+/g, ' ').trim();
    const risposta = (q) => q.t === 'mcq' ? q.o?.[0] || '' : q.show || q.a?.[0] || '';
    const firma = (q) => sha256Hex(JSON.stringify([q.sk, q.t, q.q, q.o, q.a, q.show, q.e, q.ew, q.sequenzaOk, q.coppieOk, q.rubricaPunti, q.concetto, q.sourceRef]));
    function formato(q) {
        const errori = [];
        if (!q.id || !q.sk || !q.q?.trim() || !String(Array.isArray(q.e) ? q.e.join(' ') : q.e || '').trim())
            errori.push('Mancano domanda, risposta spiegata o identificativi.');
        if (q.t === 'mcq') {
            if (!q.o || q.o.length < 2 || q.o.some(x => !x.trim()) || new Set(q.o.map(testo)).size !== q.o.length)
                errori.push('Opzioni assenti, vuote o duplicate.');
        }
        else if (q.t === 'fill') {
            if (!q.a?.some(x => x.trim()))
                errori.push('Manca la risposta accettata.');
        }
        else if (q.t === 'sequenza') {
            if (!q.sequenzaOk?.length || new Set(q.sequenzaOk.map(testo)).size !== q.sequenzaOk.length)
                errori.push('Sequenza non univoca.');
        }
        else if (q.t === 'abbinamento') {
            if (!q.coppieOk?.length || q.coppieOk.some(c => c.length !== 2 || !c[0].trim() || !c[1].trim()))
                errori.push('Coppie incomplete.');
        }
        else if (q.t === 'risposta_aperta_rubrica') {
            if (!q.rubricaPunti?.length)
                errori.push('Manca la rubrica della risposta aperta.');
        }
        else
            errori.push('Tipo di domanda non supportato.');
        return errori;
    }
    function calcoloValido(q, c) {
        if (!c.unitaConfermate || !Number.isFinite(c.atteso) || !c.espressione.trim())
            return false;
        try {
            const risultato = Calcolo.valuta(c.espressione, {}, Calcolo.FUN, false), uguale = (n) => Number.isFinite(n) && Math.abs(n - c.atteso) <= Math.max(1, Math.abs(c.atteso)) * 1e-9;
            const m = /^\s*([-+]?\d+(?:[.,]\d+)?(?:e[-+]?\d+)?)\s*(.*)$/i.exec(risposta(q));
            return !!m && uguale(risultato) && uguale(Number(m[1].replace(',', '.'))) && testo(m[2]) === testo(c.unita);
        }
        catch (_) {
            return false;
        }
    }
    function attestazioneAttuale(q, l) {
        const a = q.verificaStudio;
        if (!a || !l || l.deleted || l.id !== a.fonte.libro || a.scientifica !== 'manuale' || !Number.isFinite(a.quando) || a.firma !== firma(q))
            return false;
        const file = l.pdf.filter(f => f.nome === a.fonte.file);
        return file.length === 1 && file[0].id === a.fonte.id && file[0].versione === a.fonte.versione && !formato(q).length
            && (!a.richiedeCalcolo || !!a.calcolo && calcoloValido(q, a.calcolo));
    }
    function valuta(q, l, pagine) {
        const motivi = formato(q), v = q.verificaStudio;
        const r = { formale: motivi.length ? 'invalida' : 'valida', fonte: 'non_verificata', scientifica: 'da_verificare', calcolo: 'non_richiesto', pronta: false, stato: 'da_revisionare', motivi };
        if (!v)
            r.motivi.push('Fonte e correttezza scientifica non ancora verificate.');
        else {
            const fs = l.pdf.filter(f => f.nome === v.fonte.file), f = fs[0], p = pagine.find(p => p.file === v.fonte.file && p.pagina === v.fonte.pagina);
            if (v.fonte.libro !== l.id || fs.length !== 1 || f.id !== v.fonte.id || f.versione !== v.fonte.versione) {
                r.fonte = 'conflitto';
                r.motivi.push('La fonte o la versione è cambiata.');
            }
            else if (!p || p.incompleta || !p.testo.trim()) {
                r.fonte = 'incompleta';
                r.motivi.push('La pagina deve essere estratta e controllata interamente.');
            }
            else if (v.fonte.estratto.trim().length < 20 || !testo(p.testo).includes(testo(v.fonte.estratto))) {
                r.fonte = 'conflitto';
                r.motivi.push('L’estratto di supporto non risulta nella pagina identificata.');
            }
            else
                r.fonte = 'verificata';
            if (v.firma === firma(q) && v.scientifica === 'manuale' && Number.isFinite(v.quando))
                r.scientifica = 'manuale';
            else
                r.motivi.push('Risposta o spiegazione modificate: serve una nuova revisione scientifica.');
            if (v.richiedeCalcolo || v.calcolo) {
                r.calcolo = v.calcolo && calcoloValido(q, v.calcolo) ? 'verificato' : 'da_verificare';
                if (r.calcolo === 'da_verificare')
                    r.motivi.push('Controlla espressione, risultato atteso, segni e unità.');
            }
        }
        r.pronta = r.formale === 'valida' && r.fonte === 'verificata' && r.scientifica === 'manuale' && r.calcolo !== 'da_verificare';
        r.stato = r.pronta ? 'verificata' : r.formale === 'invalida' ? 'rifiutata' : r.fonte === 'verificata' ? 'verificata_parzialmente' : 'da_revisionare';
        return r;
    }
    function attesta(q, l, p, op, quando) {
        if (!op.scientifica)
            throw Error('Conferma esplicitamente la verifica di risposta, spiegazione e distrattori.');
        const f = l.pdf.find(f => f.nome === p.file);
        if (!f?.id || !f.versione || !f.pagine || p.pagina < 1 || p.pagina > f.pagine || !Number.isInteger(p.pagina))
            throw Error('Identifica file, versione e pagina della fonte.');
        const v = { firma: firma(q), quando, scientifica: 'manuale', richiedeCalcolo: op.richiedeCalcolo,
            ...(op.calcolo ? { calcolo: { ...op.calcolo } } : {}), fonte: { libro: l.id, file: f.nome, id: f.id, versione: f.versione, pagina: p.pagina, estratto: op.estratto.trim() } };
        const r = valuta({ ...q, verificaStudio: v }, l, [p]);
        if (!r.pronta)
            throw Error(r.motivi.join(' '));
        return v;
    }
    function pianifica(qs, l, pagine, concetti, op) {
        if (!Number.isFinite(op.minuti) || op.minuti < 0 || !Number.isFinite(op.secondiDomanda) || op.secondiDomanda <= 0 || !Number.isInteger(op.perConcetto) || op.perConcetto < 1)
            throw Error('Tempo e quantità non validi.');
        const disponibili = [], daRivedere = [], gruppi = new Map(), conflitti = [];
        for (const q of qs) {
            if (!valuta(q, l, pagine).pronta) {
                daRivedere.push(q);
                continue;
            }
            const f = testo(q.q);
            gruppi.set(f, [...gruppi.get(f) || [], q]);
        }
        for (const gruppo of gruppi.values()) {
            if (new Set(gruppo.map(q => testo(risposta(q)))).size > 1) {
                conflitti.push(gruppo.map(q => q.id));
                daRivedere.push(...gruppo);
            }
            else
                disponibili.push(gruppo[0]);
        }
        let posti = Math.floor(op.minuti * 60 / op.secondiDomanda);
        const riusate = [], deficit = [], escluse = [];
        const per = [...new Set(concetti.map(x => x.trim()).filter(Boolean))];
        for (const concetto of per) {
            const gia = disponibili.filter(q => testo(q.concetto) === testo(concetto)).slice(0, Math.min(op.perConcetto, posti));
            riusate.push(...gia);
            posti -= gia.length;
        }
        for (const concetto of per) {
            const mancano = op.perConcetto - riusate.filter(q => testo(q.concetto) === testo(concetto)).length, n = Math.min(mancano, posti);
            if (n)
                deficit.push({ concetto, n });
            posti -= n;
            if (mancano > n)
                escluse.push({ concetto, n: mancano - n, motivo: 'tempo insufficiente' });
        }
        return { riusate, daRivedere, disponibili, deficit, escluse, conflitti, minuti: (riusate.length + deficit.reduce((s, x) => s + x.n, 0)) * op.secondiDomanda / 60 };
    }
    return { valuta, attesta, pianifica, firma, durata, attestazioneAttuale };
})();

async function apriPaginaCitata(pk, m, micro, sc, r) {
    await caricaFontiStudio();
    const l = Stato.tutti('libro').filter(l => !l.deleted && (l.id === r.libro || l.nome.trim().toLowerCase() === r.libro?.trim().toLowerCase()));
    if (l.length !== 1)
        throw Error('Identifica un solo libro corrispondente alla citazione.');
    FontiStudio.paginaCitata(l[0], r);
    FontiStudioUI.apri(pk, m, micro, sc, { libro: l[0].id, citazione: r });
}
const StudioVerificaUI = (() => {
    async function apri(pk, m, micro, s, libroId, chiave) {
        const account = localStorage.getItem('imc-email'), v = visore('Verifica lettura · ' + s.titolo), stato = h('p', { role: 'status', 'aria-live': 'polite' }, 'Controllo fonte e banca…');
        v.corpo.appendChild(stato);
        const vivo = () => v.corpo.isConnected && account === localStorage.getItem('imc-email');
        try {
            await caricaMotoreStudio();
            const letto = Stato.prendi(libroId);
            if (!letto)
                throw Error('Libro non più disponibile.');
            const l = letto;
            const r = FontiStudio.risolvi(l, { chiave, titolo: s.titolo });
            if (r.stato !== 'confermato')
                throw Error(r.motivi.join(' '));
            const firma = FontiStudio.firma(l, r.intervalli), pagine = [];
            for (const file of [...new Set(r.intervalli.map(x => x.file))]) {
                const f = l.pdf.find(f => f.nome === file);
                if (!f?.id || !f.versione)
                    throw Error('Identifica la versione del PDF.');
                const leggi = async (testoDi) => {
                    for (const it of r.intervalli.filter(x => x.file === file))
                        for (let pagina = it.da; pagina <= it.a; pagina++) {
                            const testo = await testoDi(pagina);
                            if (!vivo())
                                return;
                            pagine.push({ file, pagina, testo, incompleta: testo.replace(/\s/g, '').length < 20 || /\uFFFD/.test(testo) });
                        }
                };
                let dati, salvato;
                try {
                    dati = await PdfCache.prendi(f.id, undefined, f.versione);
                }
                catch (e) {
                    await caricaFontiDrive();
                    salvato = await FontiStudioDrive.alPosto(f, e);
                }
                if (salvato) {
                    const t = salvato;
                    await leggi(async (n) => t[n - 1] || '');
                }
                else
                    await TestoPdf.con(dati, doc => leggi(n => TestoPdf.pagina(doc, n, 'eol', f.id + '@' + f.versione)));
                if (!vivo())
                    return;
            }
            const dati = await Banca.scheda(pk, m, micro, s);
            if (!vivo())
                return;
            const etichette = Concetti.etichette(dati.focus || ''), assegnati = Concetti.assegna(s.id, s.titolo, dati.domande, etichette, Locale);
            let domande = dati.domande.map(q => ({ ...q, concetto: q.concetto || assegnati.get(q.id)?.etichetta || s.titolo }));
            const concetti = [...new Set([...etichette, ...domande.map(q => q.concetto || s.titolo)])];
            if (!concetti.length)
                concetti.push(s.titolo);
            const minuti = h('input', { type: 'number', min: 1, max: 180, value: 15, 'aria-label': 'Minuti per la verifica' });
            const per = h('input', { type: 'number', min: 1, max: 10, value: 3, 'aria-label': 'Domande per concetto' });
            const quadro = h('div'), elenco = h('div'), azioni = h('div.bottoni');
            const chiaveLocale = sha256Hex(chiave + '|' + Privacy.idDispositivo());
            let lavori = l.verificheStudio?.[chiaveLocale]?.firmaFonte === firma ? [...l.verificheStudio[chiaveLocale].lavori] : [], generando = false;
            const idGenerata = (l, id) => 'sgr-' + l.id + '-' + id;
            svuota(v.corpo);
            const contenuto = h('div.fonti-prepara.studio-verifica');
            v.corpo.appendChild(contenuto);
            contenuto.append(h('h2', null, s.titolo), h('p.piccolo', null, 'Formato, riscontro nella fonte e revisione scientifica sono controlli distinti. Le domande non verificate possono servire per una diagnostica, senza avanzare la padronanza.'), h('div.modulo', null, h('label', null, 'Minuti disponibili', minuti), h('label', null, 'Domande per concetto', per)), quadro, azioni, elenco, stato);
            function fonteAttuale() {
                if (!vivo())
                    throw Error('Vista chiusa o account cambiato.');
                const adesso = Stato.prendi(libroId);
                if (!adesso)
                    throw Error('La fonte non è più disponibile.');
                const risolta = FontiStudio.risolvi(adesso, { chiave, titolo: s.titolo });
                if (risolta.stato !== 'confermato' || FontiStudio.firma(adesso, risolta.intervalli) !== firma)
                    throw Error('La fonte è cambiata: riapri e riconferma le pagine.');
                return adesso;
            }
            const durata = QualitaFonteStudio.durata(Stato.tutti('quizsessione').filter(x => !x.info?.diagnostica)
                .sort((a, b) => a.updatedAt - b.updatedAt).flatMap(x => x.stato.P.filter(p => p.ok !== null && !p.consultataFonte).map(p => p.ms || 0)));
            const tra = (el, a, b, d) => { const n = Math.round(Number(el.value)); return el.value.trim() && Number.isFinite(n) ? Math.min(b, Math.max(a, n)) : d; };
            const piano = () => QualitaFonteStudio.pianifica(domande, fonteAttuale(), pagine, concetti, { minuti: tra(minuti, 1, 180, 15), secondiDomanda: durata.secondi, perConcetto: tra(per, 1, 10, 3) });
            async function leggiGenerati() {
                const tutti = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(x => x.specifica.schedaStudio === s.id && x.specifica.firmaFonteStudio === firma);
                lavori = [...new Set([...lavori, ...tutti.map(x => x.id)])];
                domande = domande.filter(q => !q.id.startsWith('sgr-') || !!q.verificaStudio);
                for (const lavoro of tutti)
                    for (const raw of [...lavoro.risultati || [], ...(lavoro.revisioni || []).map(x => x.domanda)]) {
                        const id = idGenerata(lavoro, String(raw.id));
                        if (domande.some(q => q.id === id))
                            continue;
                        const q = ImportaQuiz.domanda(raw, s.id, String(lavoro.specifica.step));
                        if (!q)
                            continue;
                        const n = CodaQuizQualita.pagineCitate(raw)[0], p = lavoro.input?.pagine.find(p => p.n === n), f = l.pdf.find(f => f.nome === p?.fileNome);
                        domande.push({ ...q, id, sk: s.id, concetto: String(lavoro.specifica.concettoStudio),
                            ...(p && f ? { sourceRef: { libro: l.nome, file: f.nome, versione: f.versione, pagina: String(p.paginaFile), numerazione: 'pdf' } } : {}) });
                    }
            }
            async function collegaLavori() {
                const corrente = fonteAttuale();
                await Stato.atomico(() => {
                    fonteAttuale();
                    Stato.salva({ ...corrente, verificheStudio: { ...corrente.verificheStudio,
                            [chiaveLocale]: { firmaFonte: firma, lavori: [...lavori], quando: Date.now() } } }, true);
                });
            }
            async function genera(riprendi = false) {
                if (generando)
                    return;
                generando = true;
                disegna();
                try {
                    fonteAttuale();
                    if (pagine.some(p => p.incompleta))
                        throw Error('Fonte incompleta: trascrivi e controlla le parti mancanti prima di generare.');
                    stato.textContent = 'Controllo la coda locale…';
                    await caricaStrumentiQuiz();
                    fonteAttuale();
                    const acc = CodaQuiz.accountAttuale();
                    await CodaQuiz.recuperaInterrotti(acc);
                    await leggiGenerati();
                    if (riprendi && !lavori.length) {
                        stato.textContent = 'Nessuna generazione da riprendere.';
                        return;
                    }
                    if (!riprendi) {
                        const p = piano(), input = { pagine: pagine.map((p, i) => ({ n: i + 1, testo: p.testo, fileNome: p.file, fileId: l.pdf.find(f => f.nome === p.file)?.id, paginaFile: p.pagina })),
                            pagineVuote: 0, fonti: r.intervalli.map(it => { const f = l.pdf.find(f => f.nome === it.file); return { id: f.id, nome: f.nome, versione: f.versione, pagine: it.a - it.da + 1, pagineVuote: 0, primaPagina: it.da, ultimaPagina: it.a }; }) };
                        for (const mancante of p.deficit) {
                            const pendenti = domande.filter(q => q.id.startsWith('sgr-') && q.concetto === mancante.concetto && !q.verificaStudio && QualitaFonteStudio.valuta(q, fonteAttuale(), pagine).formale === 'valida').length;
                            const n = Math.max(0, mancante.n - pendenti);
                            if (!n)
                                continue;
                            const spec = { studioVerifica: true, schedaStudio: s.id, firmaFonteStudio: firma, concettoStudio: mancante.concetto,
                                materia: pk.materie.find(x => x.m === m)?.nome || m, codiceMateria: m, argomento: mancante.concetto, step: m + '-' + micro.split('.').slice(0, 2).join('.'),
                                microstep: micro, quantita: n, maxPerBatch: Math.min(n, LOTTO_DOMANDE), domandeEsistenti: domande.map(q => q.q) };
                            const lavoro = await CodaQuiz.aggiungi(acc, { tipo: 'libro_pdf', id: l.id, versione: sha256Hex(firma) }, spec, Date.now(), input);
                            lavori = [...new Set([...lavori, lavoro.id])];
                        }
                    }
                    await collegaLavori();
                    while (vivo()) {
                        fonteAttuale();
                        stato.textContent = 'Generazione del solo deficit · checkpoint dopo ogni blocco…';
                        const passo = await CodaQuizRunner.avanza(acc, CodaQuiz.proprietarioTab(), { soloLavori: lavori });
                        if (!vivo())
                            return;
                        await leggiGenerati();
                        disegna();
                        if (passo.esito === 'checkpoint' || passo.esito === 'completato')
                            continue;
                        stato.textContent = passo.esito === 'rimandato' ? 'Coda conservata: ' + (passo.errore || 'provider non disponibile') :
                            passo.esito === 'occupato' ? 'Un’altra finestra sta usando la coda. Riprova qui.' : 'Candidati conservati. Rivedi fonte e correttezza prima della verifica.';
                        break;
                    }
                }
                catch (e) {
                    if (vivo())
                        stato.textContent = e instanceof Error ? e.message : String(e);
                }
                finally {
                    generando = false;
                    if (vivo()) {
                        const messaggio = stato.textContent;
                        disegna();
                        stato.textContent = messaggio;
                    }
                }
            }
            async function quiz(lista, diagnostica) {
                try {
                    fonteAttuale();
                    if (!lista.length)
                        throw Error('Non ci sono domande disponibili.');
                    if (!diagnostica && lista.some(q => !QualitaFonteStudio.valuta(q, fonteAttuale(), pagine).pronta))
                        throw Error('Una domanda richiede ancora una revisione.');
                    v.chiudi();
                    await QuizApp.apri(pk, m, micro, s, () => lista, { occh: diagnostica ? 'Diagnostica · fonte da verificare' : 'Verifica lettura · fonte verificata',
                        titolo: s.titolo, diagnostica, verifica: !diagnostica, focus: concetti.join('; '), immagini: dati.immagini, fontiStudio: { [s.id]: { libro: libroId, chiave } } });
                }
                catch (e) {
                    stato.textContent = String(e instanceof Error ? e.message : e);
                }
            }
            function rivedi(q) {
                const fonte = h('select', { 'aria-label': 'Pagina di supporto' }, ...pagine.map((p, i) => h('option', { value: String(i) }, p.file + ' · PDF ' + p.pagina)));
                const estratto = h('textarea', { rows: 5, 'aria-label': 'Estratto di supporto' });
                const originale = h('p.fonti-estratto'), scientifica = h('input', { type: 'checkbox', 'aria-label': 'Confermo la revisione scientifica' });
                const richiede = h('input', { type: 'checkbox', 'aria-label': 'Richiede verifica del calcolo' });
                const espressione = h('input', { type: 'text', 'aria-label': 'Espressione da verificare' });
                const atteso = h('input', { type: 'number', step: 'any', 'aria-label': 'Risultato numerico atteso' });
                const unita = h('input', { type: 'text', 'aria-label': 'Unità del risultato' });
                const unitaOk = h('input', { type: 'checkbox', 'aria-label': 'Ho controllato le unità' });
                const errore = h('p', { role: 'status' }), calcoli = h('fieldset', { hidden: true }, h('legend', null, 'Calcolo locale e unità'), h('label', null, 'Espressione', espressione), h('label', null, 'Risultato', atteso), h('label', null, 'Unità (vuoto se adimensionale)', unita), h('label', null, unitaOk, ' Ho controllato unità, segni e ordine di grandezza'));
                const aggiorna = () => { const p = pagine[Number(fonte.value)]; originale.textContent = p.testo; estratto.value = p.testo.slice(0, 1200); scientifica.checked = false; };
                fonte.onchange = aggiorna;
                richiede.onchange = () => { calcoli.hidden = !richiede.checked; };
                aggiorna();
                const risposta = q.t === 'mcq' ? q.o?.[0] || '' : q.show || q.a?.[0] || '';
                let occupato = false;
                const salva = h('button.btn', { type: 'button', onclick: async () => {
                        if (occupato)
                            return;
                        occupato = true;
                        salva.setAttribute('disabled', '');
                        try {
                            const libro = fonteAttuale(), p = pagine[Number(fonte.value)], f = libro.pdf.find(f => f.nome === p.file);
                            let sourceRef = { libro: libro.nome, file: p.file, versione: f.versione, pagina: String(p.pagina), numerazione: 'pdf' };
                            try {
                                if (q.sourceRef) {
                                    const cit = FontiStudio.paginaCitata(libro, q.sourceRef);
                                    if (cit.file === p.file && cit.pagina === p.pagina)
                                        sourceRef = { ...q.sourceRef };
                                }
                            }
                            catch (_) { }
                            const nuova = { ...q, sourceRef };
                            const op = { estratto: estratto.value, scientifica: scientifica.checked, richiedeCalcolo: richiede.checked };
                            if (richiede.checked)
                                op.calcolo = { espressione: espressione.value, atteso: atteso.value.trim() ? Number(atteso.value) : NaN, unita: unita.value, unitaConfermate: unitaOk.checked };
                            nuova.verificaStudio = QualitaFonteStudio.attesta(nuova, libro, p, op, Date.now());
                            await Stato.atomico(() => {
                                fonteAttuale();
                                const id = 'mq-' + q.id, prima = Stato.prendi(id);
                                Stato.salva({ ...prima, id, type: 'modq', updatedAt: 0, qid: q.id, sk: q.sk, originale: prima?.originale || { ...q },
                                    ...(q.id.startsWith('sgr-') ? { nuova: true } : {}), campi: q.id.startsWith('sgr-') ? { ...nuova } :
                                        { ...prima?.campi, concetto: nuova.concetto, sourceRef: nuova.sourceRef, verificaStudio: nuova.verificaStudio } }, true);
                            });
                            if (!vivo())
                                return;
                            domande = domande.map(x => x.id === nuova.id ? nuova : x);
                            fog.chiudi();
                            disegna();
                            stato.textContent = 'Verifica manuale salvata nella stessa banca.';
                        }
                        catch (e) {
                            errore.textContent = e instanceof Error ? e.message : String(e);
                        }
                        finally {
                            occupato = false;
                            salva.removeAttribute('disabled');
                        }
                    } }, 'Conferma verifica della domanda');
                const fog = foglio({ titolo: 'Rivedi domanda e fonte', corpo: h('div.modulo', null, h('p', null, q.q), h('p', null, 'Risposta attesa: ' + risposta), h('p', null, Array.isArray(q.e) ? q.e.join('\n') : q.e), q.o ? h('ul', null, ...q.o.map(x => h('li', null, x))) : null, h('label', null, 'Pagina della fonte', fonte), h('details', { open: true }, h('summary', null, 'Testo reale della pagina'), originale), h('label', null, 'Passaggio che sostiene risposta e spiegazione', estratto), h('label', null, scientifica, ' Ho confrontato risposta, spiegazione e distrattori con la fonte.'), h('label', null, richiede, ' Questa domanda richiede un calcolo'), calcoli, salva, errore) });
            }
            function disegna() {
                try {
                    const p = piano();
                    svuota(quadro);
                    svuota(elenco);
                    svuota(azioni);
                    quadro.append(h('p', null, p.riusate.length + ' domande riusabili · ' + p.daRivedere.length + ' da rivedere · ' + p.deficit.reduce((s, x) => s + x.n, 0) + ' mancanti'), ...p.deficit.map(x => h('p.piccolo', null, x.concetto + ': mancano ' + x.n)), ...p.escluse.map(x => h('p.piccolo', null, x.concetto + ': ' + x.n + ' rimandate, ' + x.motivo)), h('p.piccolo', null, (durata.campione ? 'Stima da ' + durata.campione + ' risposte recenti: ' : 'Stima prudente: ') + p.minuti +
                        ' minuti. Le durate non vengono compresse per far entrare più domande.'));
                    if (p.conflitti.length)
                        quadro.appendChild(h('p', null, 'Risposte incompatibili per la stessa domanda: ' + p.conflitti.length + ' conflitti esclusi dalla verifica.'));
                    const inizia = h('button.btn', { disabled: !p.riusate.length, onclick: () => { void quiz(p.riusate, false); } }, 'Inizia la verifica con domande controllate');
                    inizia.disabled = generando || !p.riusate.length;
                    azioni.appendChild(inizia);
                    if (p.deficit.length)
                        azioni.appendChild(h('button.btn' + (p.riusate.length ? '.neutro' : ''), { disabled: generando || pagine.some(p => p.incompleta), onclick: () => { void genera(); } }, 'Genera solo il deficit'));
                    if (lavori.length)
                        azioni.appendChild(h('button.btn.neutro', { disabled: generando, onclick: () => { void genera(true); } }, 'Riprendi generazione locale'));
                    const diagnostiche = domande.filter(q => QualitaFonteStudio.valuta(q, fonteAttuale(), pagine).formale === 'valida');
                    if (diagnostiche.length)
                        azioni.appendChild(h('button.btn.neutro', { onclick: () => { void quiz(diagnostiche, true); } }, 'Diagnostica senza avanzare la padronanza'));
                    if (pagine.some(p => p.incompleta))
                        quadro.appendChild(h('p', null, 'Fonte incompleta: controlla il PDF e trascrivi le parti mancanti prima di generare domande.'));
                    for (const [i, q] of domande.entries()) {
                        const esito = QualitaFonteStudio.valuta(q, fonteAttuale(), pagine);
                        elenco.appendChild(h('details', null, h('summary', null, (i + 1) + '. ' + q.q + ' · ' + esito.stato.replace(/_/g, ' ')), h('p.piccolo', null, 'Formato: ' + esito.formale + ' · Fonte: ' + esito.fonte + ' · Scienza: ' + esito.scientifica + ' · Calcolo: ' + esito.calcolo), ...esito.motivi.map(t => h('p.piccolo', null, t)), h('button.chip', { onclick: () => rivedi(q) }, 'Rivedi domanda ' + (i + 1))));
                    }
                    stato.textContent = 'Valutazione locale pronta. La generazione AI parte solo dal comando esplicito.';
                }
                catch (e) {
                    stato.textContent = e instanceof Error ? e.message : String(e);
                }
            }
            minuti.oninput = disegna;
            per.oninput = disegna;
            const giusto = (el, a, b, d) => () => { const v = String(tra(el, a, b, d)); if (v !== el.value) {
                el.value = v;
                disegna();
            } };
            minuti.onchange = giusto(minuti, 1, 180, 15);
            per.onchange = giusto(per, 1, 10, 3);
            if (lavori.length) {
                await caricaStrumentiQuiz();
                await CodaQuiz.recuperaInterrotti(CodaQuiz.accountAttuale());
                await leggiGenerati();
            }
            disegna();
        }
        catch (e) {
            if (vivo())
                stato.textContent = e instanceof Error ? e.message : String(e);
        }
    }
    return { apri };
})();

const CondividiMazzo = (() => {
    const FORMATO = 'mazzo-flashcard', PESO = 2e6, CARTE = 5000, IMG = /!\[[^\]]*\]\([^)]*\)/g;
    const PERSONALI = new RegExp([String.raw `[\w.+-]+\s?(?:@|[[(]at[\])])\s?[\w-]+(?:\s?(?:\.|[[(]dot[\])])\s?[\w-]+)+`, String.raw `\b[a-z]{2}\d{2}(?: ?[a-z0-9]{4}){3,7}(?: ?[a-z0-9]{1,3})?\b`,
        String.raw `\b[a-z]{3} ?[a-z]{3} ?\d{2}[a-z]\d{2} ?[a-z]\d{3} ?[a-z]\b`, String.raw `(?:https?:\/\/)?(?:(?:drive|docs|photos|forms)\.google\.com|photos\.app\.goo\.gl|(?:www\.)?dropbox\.com|1drv\.ms|(?:www\.)?icloud\.com)\/\S+`,
        String.raw `(?:\+|\b|\()\d[\d\s.\/()-]{6,}\d`].join('|'), 'gi');
    function telefono(x, dopo) {
        if (/^\s?(?:[munkMGcd]?[mgslLJWVNKC]|Pa|Hz|mol|bpm|%|°|€|\$)(?![\p{L}])/u.test(dopo) || /^\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}/.test(x))
            return false;
        const g = x.match(/\d+/g) || [''], g0 = g[0] || '', est = /^(?:\+|00)/.test(x), n = g.join('').replace(/^(?:00)?39(?=[03]\d{8})/, '');
        if (g.length > 1 && (g.every(y => /00$/.test(y)) || g.slice(1).every(y => y === '000')))
            return false;
        return est ? n.length >= 8 && n.length <= 15 : /^3\d{8,9}$/.test(n) ? g0.length > 2 || g0 === '39' : /^0[1-9]\d{5,9}$/.test(n) && g0.length > 1 && (g.length > 1 || n.length > 7);
    }
    const testo = (x, n) => typeof x === 'string' ? x.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').slice(0, n).trim() : '';
    const senzaImg = (s) => { const t = s.replace(IMG, ''); return t === s ? s.trim() : senzaImg(t); };
    const titolo = (x) => testo(x, 80).replace(/^⚠️?\s*/u, '').replace(/^Errori dei quiz$/i, 'Domande dei quiz').replace(/\s*·\s*errori$/i, '') || 'Mazzo';
    function puro(x, c = { carte: 0, mazzi: 0, img: 0 }, liv = 0) {
        const o = (x || {}), out = { nome: titolo(o.nome), carte: [], sotto: [] };
        if (++c.mazzi > 200 || liv > 8)
            throw Error('troppi sotto-mazzi');
        for (const y of Array.isArray(o.carte) ? o.carte : []) {
            const f0 = testo(y?.f, 2e4), r0 = testo(y?.r, 2e4), f = senzaImg(f0), r = senzaImg(r0), tag = testo(y?.tag, 60);
            if (f !== f0 || r !== r0)
                c.img++;
            if (!f || !r && !Carte.isCloze(f))
                continue;
            if (++c.carte > CARTE)
                throw Error('più di 5.000 carte');
            out.carte.push({ f, r, ...(tag && tag !== 'errore' ? { tag } : {}), ...(y.inversa === true ? { inversa: true } : {}) });
        }
        for (const y of Array.isArray(o.sotto) ? o.sotto : [])
            out.sotto.push(puro(y, c, liv + 1));
        return out;
    }
    const grezzo = (m) => ({ nome: m.nome, carte: Stato.tutti('carta').filter(c => c.mazzo === m.id), sotto: Carte.figli(m.id).map(grezzo) });
    const tutte = (m) => m.carte.concat(...m.sotto.map(tutte));
    const nomi = (m) => m.sotto.flatMap(s => [s.nome, ...nomi(s)]);
    const scrivi = (m) => JSON.stringify({ formato: FORMATO, ...m });
    const conta = (m) => plurale(tutte(m).length, 'carta', 'carte');
    const riga = (c) => h('div', { style: { borderTop: '1px solid var(--linea)', padding: '6px 0', overflowWrap: 'anywhere' } }, h('div', { innerHTML: htmlCarta(c.f, 'mostra') }), h('div.tenue', { innerHTML: htmlCarta(c.r) }));
    const vedi = (l) => h('details', null, h('summary', { style: { padding: '12px 0' } }, 'Vedi le carte'), ...l.slice(0, 100).map(riga), l.length > 100 ? h('div.tenue.piccolo', null, '… e altre ' + (l.length - 100)) : null);
    function segnato(t) {
        const out = [];
        let i = 0;
        for (const m of t.matchAll(PERSONALI)) {
            if (/^[+(\d]/.test(m[0]) && !/[@[]|\(at/i.test(m[0]) && !telefono(m[0], t.slice(m.index + m[0].length)))
                continue;
            if (/^[a-z]{2}\d{2}/i.test(m[0]) && !/@/.test(m[0]) && m[0].replace(/\D/g, '').length < 12)
                continue;
            out.push(t.slice(i, m.index), h('mark', { style: { background: 'var(--sem-arancio-bg)', color: 'var(--sem-arancio)' } }, m[0]));
            i = m.index + m[0].length;
        }
        return i ? [...out, t.slice(i)] : null;
    }
    function apri(m) {
        const n = { carte: 0, mazzi: 0, img: 0 };
        let d;
        try {
            d = puro(grezzo(m), n);
        }
        catch (e) {
            avviso('Mazzo troppo grande da condividere: ' + e.message + '.');
            return;
        }
        if (!n.carte) {
            avviso('In questo mazzo non ci sono carte da condividere.');
            return;
        }
        const fuori = new Set(), errori = Carte.carteDi(m.id).some(c => c.mazzo.startsWith('mz-err'));
        const dubbie = tutte(d).flatMap(c => {
            const s = segnato([c.f, c.r, c.tag].filter(Boolean).join(' — '));
            if (!s)
                return [];
            fuori.add(c);
            return [h('label.cq-fonte', null, h('input', { type: 'checkbox', onchange: (e) => { if (e.target.checked)
                        fuori.delete(c);
                    else
                        fuori.add(c); } }), h('span', { style: { overflowWrap: 'anywhere' } }, ...s))];
        });
        const nome = h('input', { type: 'text', value: d.nome, maxLength: 80, 'aria-label': 'Nome del mazzo', style: { width: '100%' } });
        const senza = (x) => ({ ...x, carte: x.carte.filter(c => !fuori.has(c)), sotto: x.sotto.map(senza) });
        foglio({ titolo: 'Condividi mazzo', etichettaSalva: 'Condividi', senzaBozza: true, corpo: h('div.modulo', { 'data-condividi': '' }, h('label', null, 'Nome del mazzo', nome), h('div', null, h('b', null, conta(d) + (n.mazzi > 1 ? ' in ' + n.mazzi + ' mazzi' : ''))), n.mazzi > 1 ? h('div.tenue.piccolo', null, 'Sotto-mazzi: ' + nomi(d).join(', ')) : null, h('div.tenue.piccolo', null, 'Partono solo domande, risposte ed etichette. Voti, date, ripassi, email e appunti restano qui.'), h('div.piccolo', null, 'Rileggi le carte: i nomi di persona non li riconosco. Un caso clinico riconoscibile non va condiviso.'), n.img ? h('div.piccolo', null, plurale(n.img, 'carta aveva un’immagine', 'carte avevano un’immagine') + ': parte solo il testo.') : null, errori ? h('div.piccolo', null, 'Nate dai tuoi quiz: solo fra compagni, per studio.') : null, dubbie.length ? h('div', { 'data-dubbie': '' }, h('b', null, 'Forse dati personali'), h('div.tenue.piccolo', null, 'Queste restano fuori. Spunta quelle da mandare lo stesso.'), ...dubbie) : null, vedi(tutte(d))),
            salva: () => {
                if ([nome.value, ...nomi(d)].some(segnato)) {
                    avviso('Nel nome di un mazzo c’è un’email o un telefono: cambialo prima di condividere.');
                    return false;
                }
                const x = { ...senza(d), nome: nome.value }, t = scrivi(puro(x));
                if (!tutte(x).length) {
                    avviso('Non resta nessuna carta da mandare.');
                    return false;
                }
                if (t.length > PESO) {
                    avviso('Mazzo troppo grande: il massimo è 2 MB. Condividi i sotto-mazzi uno alla volta.');
                    return false;
                }
                void manda(titolo(nome.value), t);
            } });
    }
    async function manda(nome, t) {
        const f = new File([t], (nome.replace(/[\\/:*?"<>|]+/g, ' ').trim() || 'Mazzo') + ' (flashcard).txt', { type: 'text/plain' });
        if (navigator.canShare?.({ files: [f] }))
            try {
                await navigator.share({ files: [f] });
                return;
            }
            catch (e) {
                if (e.name === 'AbortError')
                    return;
            }
        const a = h('a', { href: URL.createObjectURL(f), download: f.name });
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
        avviso('Scaricato «' + f.name + '». Il tuo compagno lo apre da Flashcard › Importa.', 9000);
    }
    function crea(m, padre, segno) {
        const z = Carte.nuovoMazzo(m.nome, padre, segno ? { condiviso: segno } : {});
        let n = Carte.riempi(z.id, m.carte);
        const ids = Carte.idDi(z.id, m.carte);
        for (const [k, c] of m.carte.entries())
            if (c.inversa) {
                const x = Stato.prendi(ids[k]);
                if (x)
                    void Stato.salva({ ...x, inversa: true }, true);
            }
        for (const s of m.sotto)
            n += crea(s, z.id);
        return n;
    }
    async function importa(t, padre, fatto) {
        let d;
        const n = { carte: 0, mazzi: 0, img: 0 };
        try {
            if (t.length > PESO)
                throw Error('supera 2 MB');
            d = puro(JSON.parse(t), n);
            if (!n.carte)
                throw Error('non ha carte');
        }
        catch (e) {
            avviso('Mazzo non importato: ' + (e instanceof SyntaxError ? 'il file è rovinato' : e.message) + '.', 9000);
            return;
        }
        const segno = Carte.hash(scrivi(d)), gia = Carte.mazzi().find(m => m.condiviso === segno || m.nome === d.nome && scrivi(puro(grezzo(m))) === scrivi(d));
        if (gia && await chiedi('«' + d.nome + '» c’è già', [{ testo: 'Importa una copia', valore: 'si' }], 'Hai già questo mazzo, con le stesse carte. Una copia le farebbe ripassare due volte.') !== 'si')
            return;
        foglio({ titolo: 'Mazzo ricevuto', etichettaSalva: 'Importa', senzaBozza: true, corpo: h('div.modulo', { 'data-ricevuto': '' }, h('h3', null, d.nome), h('div', null, conta(d) + (n.mazzi > 1 ? ' in ' + n.mazzi + ' mazzi' : '') + ', tutte da imparare.'), h('div.tenue.piccolo', null, 'Le ha scritte un’altra persona: controllale sul tuo libro.'), vedi(tutte(d))), salva: () => { avviso('Importate ' + crea(d, padre, segno) + ' carte.'); fatto(); } });
    }
    return { segnato, FORMATO, puro, grezzo, scrivi, apri, importa };
})();
