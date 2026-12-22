"use strict";
const CollegaQuiz = (() => {
    const N = 4, MAX = 5, PA = 3, PB = 5, CA = 32, CB = 48;
    const testo = (x) => typeof x === 'string' || typeof x === 'number' ? String(x).replace(/\s*⟨\d+⟩/g, '').replace(/\s+/g, ' ').trim() : '';
    const k = (s) => (' ' + s.toLowerCase() + ' ').replace(/[.,;:)]+ $|[,;:)]* \(*/g, ' ').replace(/['’]([st]) /g, " '$1 ").replace(/(\p{L})['’](?=\p{L})/gu, "$1' ");
    const dentro = (x, y) => k(x).includes(k(y)), parole = (s) => s.split(' ').length;
    const regola = (n) => '\nScrivi anche ' + n + (n === 1 ? ' domanda' : ' domande') + ' di COLLEGAMENTO, in un elenco a parte dello stesso JSON: "collegamenti":[{"applicazione","q","coppie":[{"a","b","p","s"}],"r"}]. '
        + '"q" = la consegna: dice che cosa si collega a che cosa e si capisce da sola. "coppie" = ' + MAX + ' coppie dello stesso genere (termine e significato, causa ed effetto, parte e funzione, autore e opera…): "a" = 1-' + PA + ' parole, "b" = 1-' + PB
        + ' parole che non ripetono "a", tutte della stessa forma; ogni "a" va con UNA sola "b" e nessuna "b" va bene per due "a". "p" = una frase che spiega quella coppia, senza nominare le altre. "s" = il numero della frase delle FONTI che la dice. '
        + 'Se le FONTI non danno almeno ' + N + ' coppie così, scrivi meno domande di collegamento.';
    function messaggi(m, n) {
        return m.map(x => x.role === 'user' ? { ...x, content: x.content.replace('Scrivi  (prima le multiple).', 'Nessuna multipla: "domande":[].').replace('\n\nFONTI:\n', () => regola(n) + '\n\nFONTI:\n') } : x);
    }
    function schema(base, solo) {
        const T = { type: 'string' }, x = JSON.parse(JSON.stringify(base));
        if (solo)
            delete x.properties.domande;
        x.properties.collegamenti = { type: 'array', items: { type: 'object', required: ['q', 'coppie'], properties: { applicazione: T, q: T, r: T,
                    coppie: { type: 'array', minItems: N, maxItems: MAX, items: { type: 'object', required: ['a', 'b', 'p', 's'], properties: { a: T, b: T, p: T, s: { type: 'integer' } } } } } } };
        x.required = solo ? ['collegamenti'] : ['domande', 'collegamenti'];
        return x;
    }
    function componi(d) {
        d.coppieOk = d._cp.map(x => [x.a, x.b]);
        d.show = d.coppieOk.map(x => x.join(' → ')).join('; ');
        d.e = d._cp.map(x => '«' + x.a + '» → «' + x.b + '»: ' + x.p);
        d.cit = d._cp.flatMap((x, i) => x.c && d._cp.findIndex(y => y.c?.t === x.c.t) === i ? [x.c] : []);
        return d;
    }
    function leggi(j, n, cita) {
        return (Array.isArray(j?.collegamenti) ? j.collegamenti : []).filter(d => d && typeof d === 'object').slice(0, n).map(d => componi({
            q: testo(d.q), r: testo(d.r) || undefined, applicazione: d.applicazione, t: 'abbinamento', lv: 'Applicativo', e: [], show: '', coppieOk: [], cit: [],
            _cp: (Array.isArray(d.coppie) ? d.coppie : []).slice(0, MAX).map((x) => {
                const c = cita(x?.s);
                return { a: testo(x?.a), b: testo(x?.b), p: testo(x?.p), c: c && typeof c.t === 'string' ? c : undefined };
            })
        }));
    }
    function prepara(d) {
        const ok = (d._cp || []).filter((x, i, cp) => x.a && x.b && x.p && x.c && !dentro(x.b, x.a) && !cp.slice(0, i).some(y => k(y.a) === k(x.a) || dentro(y.b, x.b) || dentro(x.b, y.b)));
        const corte = ok.filter(x => parole(x.a) <= PA && parole(x.b) <= PB && x.a.length <= CA && x.b.length <= CB);
        d._cp = corte.length >= N ? corte : ok;
        componi(d);
        return corte.length >= N ? [] : ok.length >= N ? ['coppie troppo lunghe: al massimo ' + PA + ' parole a sinistra e ' + PB + ' a destra'] : ['servono ' + N + ' coppie diverse, senza ambiguità e con la loro frase della fonte'];
    }
    function togli(d, i) { const e = d.e.filter((_, j) => j !== i); d._cp = d._cp.filter((_, j) => j !== i); componi(d); d.e = e; }
    const CIECO = ' [collegamento]: «risposta» = tutte le coppie, per esempio «1-C 2-A 3-D 4-B»; «ambigua» se una destinazione va bene per più voci.';
    const elenco = (d, ordine) => '[collegamento] ' + d.q + '\n' + d._cp.map((x, i) => '   ' + (i + 1) + ') ' + x.a).join('\n') + '\n   Destinazioni:\n' + ordine.map((i, j) => '   ' + 'ABCDE'[j] + ') ' + d._cp[i].b).join('\n');
    function verdetto(d, risposta, ordine) {
        const scelte = new Map(Array.from(risposta.toUpperCase().matchAll(/([1-5])[^A-Z0-9]*([A-E])(?![A-Z])/g), m => [+m[1] - 1, ordine['ABCDE'.indexOf(m[2])]]));
        const storte = d._cp.map((_, i) => i).filter(i => scelte.get(i) !== i);
        if (storte.length > 2 || storte.length && d._cp.length <= N)
            return ['il revisore ha collegato diversamente «' + storte.map(i => d._cp[i].a).join('», «') + '»'];
        if (storte.length)
            togli(d, storte[0]);
        while (d._cp.length > N)
            togli(d, N);
        return [];
    }
    const CORREZIONI = 'Le domande con «coppie» sono di collegamento: «corretta_ok» è vera se ogni coppia è sostenuta dalle FONTI e nessuna voce va bene anche con un\'altra destinazione; elenchi dei distrattori vuoti; per «correggi»: "campi_nuovi":{"domanda":"…","coppie":[["voce","destinazione"]],"passaggi":["…"]}, stesso ordine, al massimo ' + PA + ' e ' + PB + ' parole. ';
    function correggi(d, v) {
        const cp = Array.isArray(v.coppie) && v.coppie.length === d._cp.length ? v.coppie : [], e = Array.isArray(v.passaggi) && v.passaggi.length === d._cp.length ? v.passaggi : [];
        return componi({ ...d, _cp: d._cp.map((x, i) => {
                const y = cp[i], [a, b] = Array.isArray(y) ? y : [y?.a, y?.b];
                return { ...x, a: testo(a) || x.a, b: testo(b) || x.b, p: testo(e[i]).replace(/^«[^»]*» → «[^»]*»:\s*/, '') || x.p };
            }) });
    }
    return { regola, messaggi, schema, leggi, prepara, CIECO, elenco, verdetto, CORREZIONI, correggi };
})();
