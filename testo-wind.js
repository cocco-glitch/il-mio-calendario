"use strict";
const DomandeLezione = (() => {
    const str0 = (x) => (typeof x === 'string' ? x : '');
    const ogg = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : null);
    const lista = (x) => (Array.isArray(x) ? x : []);
    const ordina = (q, op) => op.sort((a, b) => impronta(q + a) < impronta(q + b) ? -1 : 1);
    function da(j) {
        const o = ogg(j), out = [], str = (x) => Locale.lettere(typeof x === 'string' ? x : '');
        for (const x of lista(o?.domande).map(ogg)) {
            if (!x || out.length >= 5)
                continue;
            const q = str(x.q).trim(), op = Array.from(new Set(lista(x.opts).map(y => str(y).trim()).filter(Boolean))), g = str(x.giusta).trim();
            const giusta = /^[a-e]$/i.test(g) && !op.includes(g) ? op[g.toUpperCase().charCodeAt(0) - 65] : op.find(y => y.toLowerCase() === g.toLowerCase());
            if (q && giusta && op.length >= 3 && op.length <= 5)
                out.push({ q, opts: ordina(q, op), giusta, spieg: str(x.spieg).trim() });
        }
        const p = ogg(o?.perche), pq = str(p?.q).trim();
        if (pq && str(p.attesa).trim())
            out.push({ q: pq, giusta: str(p.attesa).trim(), perche: true });
        return out;
    }
    const prompt = (sc, pagine, fig = '') => 'Sei Wind, il tutor dell\'app. Scrivi le domande di verifica sul concetto «' + sc.concetto + '», in italiano, dalle pagine qui sotto.\n'
        + 'Da 2 a 5 domande a scelta multipla, una per ogni punto chiave del concetto, con 4 opzioni plausibili e una sola giusta; poi una domanda «Perché…?» '
        + 'a risposta libera su una causa o un meccanismo. ' + Locale.REGOLA_LUNGA + ' Usa SOLO le pagine: ogni spiegazione e la risposta attesa finiscono con [p. N]. «spieg» si legge dopo il verdetto: non dire se è giusto o sbagliato. ' + carattereWind('nota') + '. Domande, opzioni e «attesa» neutre.\n'
        + 'Solo JSON: {"domande":[{"q":"…","opts":["…","…","…","…"],"giusta":"testo identico dell\'opzione giusta","spieg":"perché è giusta [p. N]"}],'
        + '"perche":{"q":"Perché …?","attesa":"risposta attesa in 1-2 frasi [p. N]"}}' + fig + '\n\n' + pagine;
    async function lunghe(lz, i, ds, livello) {
        const rip = Locale.lungheDaRiparare(ds, Locale.contaLunghe(lz.schermate.filter((_, k) => k !== i).flatMap(s => s.domande))).da.map(k => ds[k]);
        if (!rip.length)
            return;
        let nuove = [];
        try {
            nuove = lista(ogg((await IA.chiedi([{ role: 'user', content: Locale.promptOpzioni(lz.schermate[i].concetto, rip) }], 'genera', { livello, tronca: false })).j)?.domande);
        }
        catch (e) {
            console.warn('Lezione: opzioni non riscritte', e);
        }
        Locale.opzioniNuove(rip, nuove).forEach((x, n) => { if (x)
            rip[n].opts = ordina(rip[n].q, rip[n].opts); });
    }
    async function giudica(d, risposta, livello) {
        const r = await IA.chiedi([{ role: 'user', content: 'Valuta la risposta di uno studente alla domanda «' + d.q + '».\nRisposta attesa (dal libro): «' + d.giusta
                    + '»\nRisposta dello studente: «' + risposta + '»\nÈ giusta se contiene l\'idea centrale, anche con parole diverse; le piccole imprecisioni non contano. '
                    + '«commento», solo con la risposta attesa. Se è sbagliata: ' + carattereWind('errore') + '. Se è giusta, stesso tono: che cosa l\'ha resa giusta. Forme neutre. Solo JSON: {"ok":true|false,"commento":"2-3 frasi in italiano: cosa va e cosa manca"}' }], 'genera', { livello, tronca: false });
        const o = ogg(r.j);
        if (!o || typeof o.ok !== 'boolean')
            throw Error('giudizio illeggibile');
        return { ok: o.ok, commento: str0(o.commento).trim() };
    }
    return { da, prompt, lunghe, giudica };
})();

const TestoWind = (() => {
    const CIT = /\[pp?\.\s*[0-9ivxlcdm][^\]]*\]/gi;
    const paragrafi = (t) => String(t || '').split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
    const M = (x) => x.replace(/^([«"“*(]*)(\p{Ll})/u, (_, a, b) => a + b.toUpperCase());
    const frasi = (p) => p.split(/(?<=(?<!(?:^|[^\p{L}])(?:\p{L}{1,2}|[Ff]ig|[Cc]ap|[Pp]rof|[Dd]ott))[.!?…][»"”)*]*|[.!?…]\s*\[[^\]]*\])\s+(?=[\p{Lu}«"“*])/u);
    const lung = (x) => x.replace(CIT, '').split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;
    function perFrase(testo, fa) {
        const out = paragrafi(testo).map(p => {
            if (/^\W*paragone/i.test(p))
                return p;
            const cit = p.match(CIT) || [], fs = frasi(p);
            let tolta = false;
            const nuove = fs.map(f => { let x = fa(f, f.match(CIT) || cit); if (x && tolta)
                x = M(x.replace(/^(?:ma|però|tuttavia|comunque|in ogni caso)(?!\p{L}),?\s*/iu, '')); tolta = !x; return x; }).filter(Boolean);
            const s = nuove.join(' ');
            if (s === fs.join(' '))
                return p;
            if (nuove.length < fs.length && lung(s) < 4)
                return '';
            return cit.length && !s.match(CIT) ? s.replace(/\s*([.!?…]*)$/, ' ' + cit[cit.length - 1] + '$1') : s;
        }).filter(Boolean).join('\n\n');
        return out || testo;
    }
    const richiami = (c, mie, libro, gia) => IndicePagine.richiami(c, mie, libro, gia, Locale);
    const simboli = (testi) => [...new Set((testi.join(' ').replace(CIT, ' ').match(/(?<![\p{L}\p{N}])(?:[Α-Ωα-ω][A-Za-z₀-₉]{0,3}|[b-df-hj-np-zB-DF-HJ-NP-Z][0-9₀-₉]{0,2}|[A-Z][a-z]?[A-Z]+[0-9₀-₉]*)(?![\p{L}\p{N}'’])/gu) || []))].slice(0, 20);
    function studente(sa, fragili, testo) {
        const R = IndicePagine.radici(Locale, testo), c = (x) => IndicePagine.centra(Locale, x, R);
        const f = fragili.filter(c).slice(0, 4), s = sa.filter(x => !fragili.includes(x) && c(x)).slice(0, 6);
        return (s.length ? ' Lo studente sa già: ' + s.join('; ') + '. Usali senza spiegarli.' : '')
            + (f.length ? ' Punti ancora fragili: ' + f.join('; ') + '. Spiegali con un passaggio in più, senza dire che li ha sbagliati.' : '');
    }
    const italiano = (t) => { const w = t.toLowerCase().match(/\p{L}+/gu) || []; return !w.length || w.filter(x => /^(?:il|lo|la|gli|di|che|è|del|della|per|non|sono|con|una?)$/.test(x)).length > .08 * w.length; };
    function raccontato(gia, mie, concetto) {
        const R = IndicePagine.radici(Locale, mie.map(p => p.testo).join(' ')), T = IndicePagine.radici(Locale, [concetto, ...gia.map(g => g.concetto)].join(' '));
        const v = gia.flatMap(g => g.testo.replace(CIT, '').split(/(?<=[.!?])\s+|\n+/)).map((t, i) => ({ t: t.replace(/\s+([.,;:!?])/g, '$1').trim(), i, n: [...IndicePagine.radici(Locale, t)].filter(x => R.has(x) && !T.has(x)).length }));
        let tot = 0;
        return v.filter(x => x.n > 2).sort((a, b) => b.n - a.n).filter(x => (tot += x.t.length + 1) <= 900).sort((a, b) => a.i - b.i).map(x => x.t).join(' ');
    }
    function prompt(c, coda) {
        const testo = c.mie.map(p => p.testo).join(' '), testi = c.gia.map(g => g.testo), sim = simboli(testi), def = Locale.definiti(testi), det = raccontato(c.gia, c.mie, c.concetto);
        return 'Sei Wind, il tutor dell\'app. Spiega il concetto «' + c.concetto + '» ' + c.istr + '.\n'
            + 'Usa SOLO le pagine qui sotto: niente che non ci sia scritto. Ogni paragrafo finisce con la pagina da cui viene, nella forma [p. N] (più pagine: [pp. N-M]). '
            + 'Spiega quello che c\'è: mai frasi su ciò che le pagine non dicono, su figure che non hai o su testo interrotto. «Il libro» e «le pagine» solo quando serve distinguere la fonte. '
            + 'Ogni frase aggiunge un fatto, un passaggio o un esempio: mai frasi che annunciano o ripetono, nemmeno l\'ultima frase di un paragrafo; una domanda viene prima della sua risposta; il ponte tra paragrafi è mezza frase attaccata al contenuto. '
            + 'Prima l\'idea, poi la formula, al massimo 2 simboli nuovi per frase; l\'esempio con i numeri delle pagine prima del caso generale. Se manca la formula, di\' la relazione a parole come le pagine. '
            + 'Scrivi in italiano' + (italiano(testo) ? ', senza termini in altre lingue tra parentesi. ' : '; dei termini tecnici metti l\'originale tra parentesi la prima volta, se è diverso. ')
            + 'I numeri delle formule («(2.4)») non si scrivono. Paragrafi separati da una riga vuota, senza titoli né elenchi. ' + Locale.PREREQ
            + studente(c.sa, c.fragili, c.concetto + ' ' + testo) + (c.altri || '')
            + (c.gia.length ? ' Già spiegati nelle schermate prima: ' + c.gia.map(g => g.concetto).join('; ') + '. Non rispiegarli.' : '')
            + (sim.length ? ' Simboli e sigle già nominati: ' + sim.join(', ') + '. Usali senza rinominarli.' : '')
            + (def.length ? ' Già definiti: ' + def.slice(-20).join(', ') + '. Non ridefinirli.' : '')
            + (c.ric.length ? ' Solo se il ragionamento non regge senza, un richiamo a una cosa già vista: al massimo 20 parole tra «…» copiate dai PASSAGGI GIÀ VISTI, con la loro [p. N].' : ' Non rimandare a pagine che non sono qui sotto.')
            + (c.corr || []).slice(-3).map(x => ' Errore già corretto sul libro: non «' + x.da + '», ma «' + x.a + '».').join('') + c.linee + coda + '\n\n' + c.pagine
            + (det ? '\n\nGIÀ RACCONTATO allo studente (non ridirlo: se la scena o l\'esempio torna, solo la novità, in mezza frase)\n' + det : '')
            + (c.ric.length ? '\n\nPASSAGGI GIÀ VISTI (solo per i richiami, non da spiegare)\n' + c.ric.map(x => '[p. ' + x.p.s + '] ' + x.t).join('\n') : '');
    }
    const FONTE = '(?:(?:le|queste|tue) pagine|(?:il|questo) (?:libro|testo|brano|capitolo|estratto)|l[\'’]estratto|(?:la|questa) pagina)', DOVE = '(?:(?:nel|in quest)[\\p{L}\']* (?:pagin\\p{L}+|libro|testo|brano|estratto)|nell[\'’]estratto)', FIG = '(?:figura|immagine|tabella)', DETTO = '(?:spiegat|riportat|indicat|definit|scritt|trattat|precisat|specificat|fornit|present|descritt)\\p{L}*';
    const VUOTO = RegExp([
        FONTE + '(?:\\s+(?:qui|che ho|a disposizione|di questa lezione|del libro|(?:fornit|allegat|disponibil)\\p{L}+))*\\s+(?:però\\s+)?non\\s+(?:(?:lo|la|li|le|ne|ci|mi|si|è|sono|viene|vengono)\\s+)*(?:dic|spieg|riport|indic|conten|contien|specific|precis|mostr|forni|approfond|tratt|descriv|definisc|chiari|bast|parl|elenc|danno|dà|entra|svilupp|c[\'’]è)',
        DOVE + '[^,;.]{0,30}\\s+non\\s+(?:c[\'’]è|ci sono|si (?:trov|dic|spieg|parl)|compar|(?:è|sono|viene|vengono)\\s+' + DETTO + ')',
        'qui\\s+non\\s+(?:(?:si|viene|vengono|è)\\s+)?(?:dic|dett|spieg|riport|parl|tratt[aio]|approfond|specific|precis)',
        'non\\s+(?:è|sono|viene|vengono)\\s+' + DETTO + '\\s+(?:' + DOVE + '|dal libro|dalle pagine)', 'non\\s+(?:è|sono|viene|vengono)\\s+(?:spiegat|riportat|trattat|precisat|specificat)\\p{L}*\\s+qui',
        'non\\s+(?:posso|riesco a|sono in grado di)\\s+(?:\\p{L}+\\s+)?(?:spiegar|veder|descriver|approfondir|mostrar|legger|completar|ricostruir)',
        'non\\s+(?:ho|vedo|ricevo)\\s+(?:(?:il|la|le|l[\'’]|quest\\p{L}+)\\s*)?(?:' + FIG + '|pagin|testo)', FIG + '[^,;.]{0,25}\\s(?:che\\s+)?non\\s+(?:vedo|mi\\s|è\\s+(?:stata\\s+)?(?:fornit|allegat|disponibil|visibil))',
        '(?:' + FONTE + '|la frase|il paragrafo)\\s+(?:qui\\s+)?(?:si interromp|si ferma|finisc\\p{L}* qui|è\\s+(?:tagliat|interrott|troncat|incomplet))',
    ].map(x => '(?<!\\p{L})(?:' + x + ')').join('|'), 'iu');
    function piena(f, _cit, pagine = '') {
        const m = VUOTO.exec(f.replace(/«[^«»]*»/g, x => '«' + '_'.repeat(x.length - 2) + '»'));
        if (!m)
            return f;
        if (pagine) {
            const p = new Set(parole(pagine)), w = parole(f.replace(CIT, '')).filter(x => x.length > 3);
            if (w.length > 3 && w.filter(x => p.has(x)).length >= w.length * .7)
                return f;
        }
        const cit = (f.match(CIT) || []).join(' '), chiudi = (x) => lung(x) >= 4 && !VUOTO.test(x) ? M(x.replace(CIT, '').trim().replace(/[\s,;:.]+$/, '')) + (cit ? ' ' + cit : '') + '.' : '';
        if (/^\W*(?:anche se|benché|sebbene)(?!\p{L})/iu.test(f)) {
            const k = f.indexOf(',', m.index + m[0].length);
            return k < 0 ? '' : chiudi(f.slice(k + 1));
        }
        const t = /^(.*?)(?:\s*[;—–(]\s*|,?\s+(?:ma|però|anche se|benché|sebbene)\s+)(?:[^\s,;]+\s+){0,3}$/iu.exec(f.slice(0, m.index));
        return t ? chiudi(t[1]) : '';
    }
    const parole = (x) => x.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/-\s*\n\s*/g, '').match(/[\p{L}\p{N}]+/gu) || [];
    const intere = (cit) => cit.flatMap(c => c.replace(/^\[pp?\.\s*|\]$/gi, '').split(/\s*[-–,]\s*/)).map(x => x.toLowerCase());
    const venti = (q) => { const w = q.split(/\s+/); return w.length > 20 ? w.slice(0, 20).join(' ') + '…' : q; };
    function citata(f, cit, pag, oltre) {
        const e = intere(cit), da = pag.findIndex(p => p.s.toLowerCase() === e[0]), a = e[1] ? pag.findIndex(p => p.s.toLowerCase() === e[1]) : da;
        const testo = da < 0 ? '' : pag.slice(da, Math.max(da, a) + 1).map(p => p.testo).join('\n'), piano = ' ' + parole(testo).join(' ') + ' ';
        let falsa = false;
        const x = f.replace(/«([^«»]+)»/g, (tutto, q) => {
            const w = parole(q);
            if (w.length < 5 || !e.length)
                return tutto;
            if (testo && q.split('…').every(z => piano.includes(' ' + parole(z).join(' ') + ' ') || !parole(z).length))
                return '«' + venti(q) + '»';
            const t = testo && Locale.trattoFonte(q, testo);
            if (t)
                return '«' + venti(t) + '»';
            falsa = true;
            return q;
        });
        return falsa && e.some(y => oltre.has(y)) ? '' : x;
    }
    const ripulisci = (testo, pag, oltre = [], prima = []) => {
        const o = new Set(oltre.map(x => x.toLowerCase())), tutte = pag.map(p => p.testo).join('\n');
        return perFrase(Locale.senzaNumFormula(Locale.glosse(Locale.lettere(Locale.nonDalLibro(testo, Locale.definiti(prima)) || testo))), (f, cit) => { const x = piena(f, cit, tutte); return x && citata(x, cit, pag, o); });
    };
    function senzaNumeri(testo, fonti, pag) {
        for (let k = 0; k < 3; k++) {
            const m = /^numeri non nelle pagine: (.*)$/.exec(Locale.fedele(testo, fonti, pag));
            if (!m)
                break;
            const re = RegExp('(?<![\\p{L}\\p{N}]|\\d[.,])(?:' + m[1].split(', ').map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![\\p{N}]|[.,]\\d)', 'u');
            testo = perFrase(testo, f => re.test(f.replace(CIT, '')) ? '' : f);
        }
        return testo;
    }
    async function conCarattere(pag, f) {
        const fonti = pag.map(p => p.testo).join('\n'), car = carattereWind('lezione'), a = await f(car), m = Locale.fedele(a.testo, fonti, pag);
        if (!m || !a.testo)
            return a;
        Registro.errore('lezione', Error('carattere: ' + m), 'avviso', ['spiegazione riscritta']);
        avviso('Wind riscrive la spiegazione più fedele al libro…');
        const b = await f(car + '\nLa versione di prima aveva ' + m + '. Riscrivila con lo stesso carattere: solo i numeri scritti nelle pagine, ogni paragrafo con la sua [p. N].').catch(() => null);
        if (b && b.testo && !Locale.fedele(b.testo, fonti, pag))
            return b;
        const p = [b, a].filter(x => x && x.testo).map(x => { const t = senzaNumeri(x.testo, fonti, pag); return { ...x, testo: t, q: t.length / x.testo.length }; });
        return p.length > 1 && p[1].q > p[0].q + .1 ? p[1] : p[0];
    }
    return { parole, frasi, richiami, raccontato, simboli, studente, prompt, perFrase, piena, citata, ripulisci, senzaNumeri, conCarattere };
})();
