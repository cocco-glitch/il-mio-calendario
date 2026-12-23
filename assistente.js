"use strict";
const scegliTra = (t, o, sotto) => chiedi(t, o, sotto);
const AssistenteAI = (() => {
    const VISTE = {
        oggi: () => vai('oggi'), calendario: () => vai('cal'), studio: () => vaiStudio('piano'), piano: () => vaiStudio('piano'),
        carte: () => vaiStudio('carte'), errori: () => vaiStudio('errori'), statistiche: () => vaiStudio('statistiche'),
        esami: () => vaiStudio('esami'), syllabus: () => vaiStudio('syllabus'),
        appunti: () => vai('appunti'), promemoria: () => vai('task'), note: () => vai('appunti'), impostazioni: () => vai('altro'), altro: () => vai('altro'),
        biblioteca: () => vai('biblioteca'),
    };
    const LIVELLI = {
        risposta: 'libera', apri: 'libera', cerca: 'libera', carte: 'libera', studia_ora: 'libera', quiz_creati: 'libera', pacchetti: 'libera',
        evento: 'conferma', promemoria: 'conferma', appunto: 'conferma', mappa: 'conferma', quiz: 'conferma', lezione_audio: 'conferma',
        carte_pagina: 'conferma', quiz_pagina: 'conferma', quiz_pagine: 'conferma', lezione: 'conferma',
    };
    const livello = (t) => Object.keys(LIVELLI).includes(t) ? LIVELLI[t] : 'mai';
    const GG = ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom'];
    function ricorrenza(s) {
        if (!s)
            return undefined;
        const n = norm(s);
        if (/giorn/.test(n))
            return { freq: 'D', interval: 1 };
        if (/mes/.test(n))
            return { freq: 'M', interval: 1 };
        if (/ann/.test(n))
            return { freq: 'Y', interval: 1 };
        const by = GG.map((g, i) => n.includes(g) ? i : -1).filter(i => i >= 0);
        if (/settiman|ogni/.test(n) || by.length)
            return { freq: 'W', interval: 1, ...(by.length ? { byday: by } : {}) };
        return undefined;
    }
    const ora = (s) => { const m = /^(\d{1,2})[:.](\d{2})/.exec(s || ''); return m ? [+m[1], +m[2]] : undefined; };
    const giorno = (s) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || ''); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
    function descrivi(a) {
        switch (a.tipo) {
            case 'evento': return '📅 Evento «' + a.titolo + '» · ' + (giorno(a.data) ? fmt(giorno(a.data), { weekday: 'short', day: 'numeric', month: 'short' }) : a.data) + (a.tutto_il_giorno ? ' · tutto il giorno' : a.inizio ? ' · ' + a.inizio + (a.fine ? '–' + a.fine : '') : '') + (a.ripeti ? ' · ' + a.ripeti : '');
            case 'promemoria': return '🔔 Promemoria «' + a.titolo + '»' + (a.data && giorno(a.data) ? ' · ' + fmt(giorno(a.data), { weekday: 'short', day: 'numeric', month: 'short' }) : '') + (a.ora ? ' · ' + a.ora : '') + (a.ripeti ? ' · ' + a.ripeti : '');
            case 'appunto': return '📝 Nuovo appunto «' + a.titolo + '»' + (a.modo === 'mano' ? ' (a mano)' : '');
            case 'mappa': return '🗺 Nuova mappa' + (a.titolo ? ' «' + a.titolo + '»' : '');
            case 'quiz': return '✨ Crea un quiz su «' + a.argomento + '»' + (a.materia ? ' · ' + a.materia : '');
            case 'carte': return '🃏 Flashcard' + (a.argomento ? ' su «' + a.argomento + '»' : '');
            case 'cerca': return '🔎 Cerca «' + a.testo + '»';
            case 'apri': return '↗ Apri ' + a.vista;
            case 'studia_ora': return '▶ Studia ora';
            case 'lezione_audio': return '🎙 Lezione audio' + (a.titolo ? ' «' + a.titolo + '»' : '');
            case 'pacchetti': return '☁︎ Aggiorna i pacchetti dal Drive';
            case 'quiz_creati': return '✨ Quiz creati in app';
            case 'risposta': return '💬 ' + a.testo;
        }
    }
    function rapidoDa(a) {
        const g = giorno(a.data) || inizioGiorno(new Date()), o = a.tipo === 'evento' ? ora(a.inizio) : ora(a.ora);
        return { tipo: a.tipo === 'evento' ? 'evento' : 'task', titolo: a.titolo, giorno: g, ora: o, fine: a.tipo === 'evento' ? ora(a.fine) : undefined,
            tuttoIlGiorno: a.tipo === 'evento' ? (!!a.tutto_il_giorno || !o) : false, rrule: a._rr || ricorrenza(a.ripeti), dataEsplicita: !!a.data };
    }
    function esegui(a) {
        switch (a.tipo) {
            case 'evento':
            case 'promemoria': return creaDaRapido(rapidoDa(a));
            case 'appunto': {
                const i = imp();
                if (a.modo) {
                    i.modoAppunti = a.modo;
                    Stato.salva(i, true);
                }
                vai('appunti');
                setTimeout(() => apriAppunto(undefined, { titolo: a.titolo, testo: a.testo || '' }), 150);
                return null;
            }
            case 'mappa':
                vai('appunti');
                apriMappa(undefined, { titolo: a.titolo });
                return null;
            case 'quiz':
                CreaQuiz.perArgomento(a.argomento || '', a.materia);
                return null;
            case 'carte':
                vaiStudio('carte');
                return null;
            case 'cerca':
                UI.q = a.testo;
                vai('cerca');
                return null;
            case 'apri':
                (VISTE[norm(a.vista).split(' ')[0]] || VISTE.oggi)();
                return null;
            case 'studia_ora':
                apriStudiaOra();
                return null;
            case 'lezione_audio':
                vai('appunti');
                setTimeout(() => apriAppunto(undefined, { titolo: a.titolo || 'Lezione ' + new Date().toLocaleDateString('it-IT') }), 150);
                setTimeout(() => audioAppunto?.(), 700);
                return null;
            case 'pacchetti':
                vaiStudio('schede');
                Studio.caricaDaDrive().then(n => avviso(n ? '☁︎ Trovati ' + n + ' pacchetti di studio.' : 'Pacchetti già aggiornati.'), () => avviso('Accedi a Google per leggere i pacchetti.'));
                return null;
            case 'quiz_creati':
                CreaQuiz.elenco();
                return null;
            case 'risposta': return null;
        }
    }
    function contesto() {
        const d = new Date(), gs = Array.from({ length: 8 }, (_, i) => { const x = piuGiorni(inizioGiorno(d), i); return ymd(x) + ' ' + fmt(x, { weekday: 'long' }); });
        const materie = Array.from(new Set(Stato.tutti('pacchetto').flatMap(r => ((r.contenuto && r.contenuto.materie) || []).map((m) => m.nome)).filter(Boolean)));
        return 'Oggi è ' + ymd(d) + ' (' + fmt(d, { weekday: 'long' }) + '), ore ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ' (fuso Europe/Rome). Prossimi giorni: ' + gs.join(', ') + '.\nMaterie dell\'utente: ' + (materie.join(', ') || 'nessuna ancora') + '.';
    }
    const AZIONI = '- evento {titolo, data:"YYYY-MM-DD", inizio:"HH:MM"?, fine:"HH:MM"?, tutto_il_giorno?:bool, ripeti?:"ogni giorno|ogni settimana|ogni lun e gio|ogni mese"}\n'
        + '- promemoria {titolo, data?:"YYYY-MM-DD", ora?:"HH:MM", ripeti?}\n'
        + '- appunto {titolo, testo?, modo?:"testo"|"mano"}\n'
        + '- mappa {titolo} (nuova mappa concettuale: il titolo è l\'argomento centrale)\n'
        + '- quiz {argomento (preciso), materia?, cosa?:"misto|teoria|problemi|trabocchetti", parole? (sinonimi/capitolo utili alla ricerca nel Drive)} = CREARE un quiz nuovo con l\'AI\n'
        + '- carte {argomento?} = flashcard / ripasso carte\n'
        + '- cerca {testo} = cercare tra eventi, promemoria, appunti, note\n'
        + '- apri {vista: ' + Object.keys(VISTE).filter(k => k !== 'altro').join('|') + '}\n'
        + '- studia_ora {} | lezione_audio {titolo?} | pacchetti {} (aggiorna piani/quiz dal Drive) | quiz_creati {} (elenco dei quiz creati in app)\n'
        + 'Nient\'altro: per eliminare, svuotare o gli account spiega dove si fa.\n';
    const SISTEMA = 'Sei l\'assistente dell\'app «Il mio calendario» (calendario, promemoria, studio con quiz e flashcard, appunti a mano e a testo). Trasforma la richiesta in AZIONI JSON: {"azioni":[…]}. Tipi ammessi e campi:\n'
        + AZIONI
        + '- risposta {testo} = solo per domande su come si usa l\'app o se la richiesta non è un\'azione (rispondi in italiano, breve).\n'
        + 'Regole: date sempre assolute calcolate dal contesto; «stasera» = oggi 20:00 se manca l\'ora; più azioni se la frase ne chiede più di una; titoli brevi in italiano con l\'iniziale maiuscola; non inventare dettagli non detti.';
    async function capisci(frase) {
        const uguale = MemoriaIA.migliori('assistente', 'esempio', 1, frase).find(x => norm(x.k) === norm(frase) && x.n >= 2 && (x.v.azioni || []).every((a) => !['evento', 'promemoria'].includes(a.tipo)));
        if (uguale)
            return normalizza(uguale.v);
        const es = MemoriaIA.migliori('assistente', 'esempio', 4, frase);
        const esempi = es.length ? '\nESEMPI DI QUESTO UTENTE (richiesta → azioni che ha confermato; le date erano relative al giorno indicato):\n' + es.map(x => '[' + x.v.data + '] «' + x.k + '» → ' + JSON.stringify({ azioni: x.v.azioni })).join('\n') : '';
        const r = await IA.chiedi([{ role: 'system', content: SISTEMA + MemoriaIA.linee('assistente', 5) + esempi + '\n\n' + contesto() }, { role: 'user', content: frase }], 'veloce', { temp: 0, economico: true });
        return normalizza(r.j);
    }
    const SIN = { event: 'evento', evento: 'evento', appuntamento: 'evento', reminder: 'promemoria', task: 'promemoria', todo: 'promemoria', promemoria: 'promemoria',
        note: 'appunto', nota: 'appunto', appunto: 'appunto', mappa: 'mappa', mappa_concettuale: 'mappa', mind_map: 'mappa', mindmap: 'mappa', concept_map: 'mappa', quiz: 'quiz', crea_quiz: 'quiz', test: 'quiz', flashcard: 'carte', flashcards: 'carte', cards: 'carte', carte: 'carte', card: 'carte',
        search: 'cerca', cerca: 'cerca', ricerca: 'cerca', open: 'apri', apri: 'apri', vai: 'apri', naviga: 'apri', answer: 'risposta', reply: 'risposta', risposta: 'risposta', messaggio: 'risposta',
        studia_ora: 'studia_ora', study: 'studia_ora', lezione_audio: 'lezione_audio', audio: 'lezione_audio', pacchetti: 'pacchetti', quiz_creati: 'quiz_creati' };
    function normalizza(j) {
        let l = Array.isArray(j) ? j : j ? (j.azioni || j.actions || j.azione || j.action || j.risultato || (j.tipo || j.type ? [j] : [])) : [];
        if (!Array.isArray(l))
            l = [l];
        const out = [];
        for (let a of l) {
            if (!a || typeof a !== 'object')
                continue;
            if (a.parametri || a.params || a.parameters || a.dati)
                a = { ...a, ...(a.parametri || a.params || a.parameters || a.dati) };
            const t = SIN[norm(String(a.tipo || a.type || a.azione || a.action || a.nome || '')).replace(/\s+/g, '_')];
            if (!t)
                continue;
            const x = { tipo: t };
            x.titolo = a.titolo || a.title || a.nome_evento || a.testo || a.text;
            x.data = a.data || a.date || a.giorno;
            x.inizio = a.inizio || a.start || a.ora_inizio || a.ora || a.time;
            x.fine = a.fine || a.end || a.ora_fine;
            x.ora = a.ora || a.time || a.inizio;
            x.tutto_il_giorno = a.tutto_il_giorno || a.allDay || a.all_day;
            x.ripeti = a.ripeti || a.ricorrenza || a.repeat;
            x.argomento = a.argomento || a.topic || a.argument || a.testo || a.query || a.titolo;
            x.materia = a.materia || a.subject;
            x.cosa = a.cosa || a.tipo_domande;
            x.parole = a.parole || a.keywords;
            x.testo = a.testo || a.text || a.query || a.risposta || a.answer || a.messaggio;
            x.vista = a.vista || a.view || a.schermata || a.pagina;
            x.modo = a.modo || a.mode;
            if ((t === 'evento' && x.titolo && x.data) || (t === 'promemoria' && x.titolo) || (t === 'appunto') || (t === 'mappa') || (t === 'quiz' && x.argomento) || (t === 'cerca' && x.testo) || (t === 'apri' && x.vista) || (t === 'risposta' && x.testo) || ['carte', 'studia_ora', 'lezione_audio', 'pacchetti', 'quiz_creati'].includes(t)) {
                if (t === 'appunto' && !x.titolo)
                    x.titolo = 'Nuovo appunto';
                if (t === 'mappa')
                    x.titolo = x.titolo || '';
                out.push(x);
            }
        }
        return out.slice(0, 6);
    }
    const daOggi = (a) => { if (a.tipo === 'promemoria' && !a.data && !a.ripeti && UI.scheda === 'oggi')
        a.data = ymd(oggi()); return a; };
    const conClaude = () => IA.claude && navigator.onLine;
    async function leggi(frase, loc) {
        if (!conClaude())
            return loc;
        let az = [];
        try {
            az = await Promise.race([capisci(frase), new Promise((_, ko) => setTimeout(() => ko(Error('tempo')), 5000))]);
        }
        catch { }
        const cal = az.filter(a => a.tipo === 'evento' || a.tipo === 'promemoria');
        const detto = az[0];
        if (detto?.tipo === 'risposta' && !az.some(a => a.tipo !== 'risposta')) {
            return await scegliTra('Claude risponde', [{ testo: 'Crea ' + (loc.tipo === 'evento' ? 'l’evento' : 'il promemoria'), valore: 'crea', sotto: descriviRapido(loc) }], detto.testo.slice(0, 300)) === 'crea' ? { ...loc, ai: false } : null;
        }
        if (!cal.length && !az.length)
            return { ...loc, ai: false };
        if (az.length > 1 || !cal.length) {
            az.forEach(daOggi);
            proponi(frase, az);
            return 'foglio';
        }
        const ai = { ...rapidoDa(daOggi(cal[0])), ai: true }, d = (r) => r.dataEsplicita ? ymd(r.giorno) : '', o = (r) => r.ora ? r.ora.join(':') : '';
        const lontano = piuGiorni(oggi(), 366) < ai.giorno || ai.giorno < oggi();
        if (!lontano && (!d(loc) || !d(ai) || d(loc) === d(ai)) && (o(loc) === o(ai) || !o(loc) && !loc.dataEsplicita))
            return ai;
        const s = await scegliTra('Claude e la lettura veloce non coincidono: quale è giusta?', [{ testo: '✨ Claude · ' + descriviRapido(ai), valore: 'ai' }, { testo: 'Lettura veloce · ' + descriviRapido(loc), valore: 'loc' }], '«' + frase.slice(0, 80) + '»');
        if (s === 'loc')
            MemoriaIA.nota('assistente', 'lezione', 'data-' + norm(frase).slice(0, 40), 'Per «' + frase.slice(0, 80) + '» l\'utente voleva: ' + descriviRapido(loc) + ', non ' + descriviRapido(ai));
        return s === 'ai' ? ai : s === 'loc' ? { ...loc, ai: false } : null;
    }
    async function chiedi(frase) {
        const pill = h('div.audio-pillola.lavora', { role: 'status' }, h('span.audio-giro'), h('span.audio-stato', null, 'Capisco «' + frase.slice(0, 40) + '»…'));
        radice().appendChild(pill);
        let az = [], errore = '';
        const loc = Locale.capisci(frase);
        if (loc && !(conClaude() && loc.some(a => a.tipo === 'evento' || a.tipo === 'promemoria')))
            az = loc;
        else if (!IA.unaChiave)
            errore = 'manca la chiave AI (Altro › Studio e AI › Spiegazioni AI: Claude)';
        else {
            try {
                az = await capisci(frase);
            }
            catch (e) {
                errore = IA.leggibile(e);
            }
            if (!az.length && loc)
                az = loc;
        }
        pill.remove();
        az.forEach(daOggi);
        if (!az.length) {
            const f = frase.replace(/^(crea(mi)?|fammi|voglio|vorrei)\s+/i, '');
            const s = await scegliTra(errore ? 'L\'AI non ha risposto (' + errore.slice(0, 80) + '). Cosa vuoi fare?' : 'Cosa vuoi fare con «' + frase.slice(0, 60) + '»?', [{ testo: '✨ Crea un quiz su «' + f.slice(0, 40) + '»', valore: 'quiz' }, { testo: '🔎 Cerca «' + f.slice(0, 40) + '»', valore: 'cerca' }, { testo: '🔔 Promemoria «' + f.slice(0, 40) + '»', valore: 'prom' }, { testo: '📝 Nuovo appunto', valore: 'app' }]);
            const scelta = s === 'quiz' ? { tipo: 'quiz', argomento: f } : s === 'cerca' ? { tipo: 'cerca', testo: f } : s === 'prom' ? daOggi({ tipo: 'promemoria', titolo: f }) : s === 'app' ? { tipo: 'appunto', titolo: f } : null;
            if (scelta) {
                const r = esegui(scelta);
                MemoriaIA.nota('assistente', 'esempio', frase, { data: ymd(new Date()), azioni: [scelta] });
                if (r)
                    avviso('✓ Creato: ' + descrivi(scelta));
            }
            return;
        }
        const t = az[0].tipo;
        if (az.length === 1 && (livello(t) === 'libera' && t !== 'risposta' || az === loc && (t === 'quiz' || t === 'lezione_audio'))) {
            esegui(az[0]);
            MemoriaIA.nota('assistente', 'esempio', frase, { data: ymd(new Date()), azioni: az });
            return;
        }
        proponi(frase, az);
    }
    function proponi(frase, az) {
        const risposte = az.filter(a => a.tipo === 'risposta'), fare = az.filter(a => a.tipo !== 'risposta');
        const scelte = fare.map(() => true);
        foglio({ titolo: '✨ Assistente', etichettaSalva: fare.length ? 'Fai' : 'Ok', corpo: h('div.modulo', null, h('div.tenue.piccolo', null, '«' + frase + '»'), ...risposte.map(r => h('p', null, r.testo)), ...fare.map((a, i) => h('label.cq-fonte', null, h('input', { type: 'checkbox', checked: true, onchange: (e) => scelte[i] = e.target.checked }), h('span', null, descrivi(a))))),
            salva: () => {
                const fatti = [];
                fare.forEach((a, i) => { if (scelte[i]) {
                    const r = esegui(a);
                    if (r)
                        fatti.push(r);
                } });
                const conf = fare.filter((_, i) => scelte[i]);
                if (conf.length)
                    MemoriaIA.nota('assistente', 'esempio', frase, { data: ymd(new Date()), azioni: conf });
                fare.forEach((a, i) => { if (!scelte[i])
                    MemoriaIA.nota('assistente', 'lezione', 'no-' + a.tipo + '-' + norm(frase).slice(0, 40), 'Per richieste come «' + frase.slice(0, 80) + '» l\'utente NON voleva: ' + descrivi(a)); });
                if (fatti.length)
                    avviso('✓ Fatto: ' + fatti.length + (fatti.length === 1 ? ' elemento creato' : ' elementi creati'), 5000, () => { const r = fatti[0]; r.type === 'task' ? apriTask(r) : r.type === 'evento' ? apriEvento(r) : null; });
                disegna();
            } });
    }
    return { chiedi, capisci, esegui, descrivi, leggi, livello, AZIONI };
})();
