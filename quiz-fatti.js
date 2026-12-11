"use strict";
const FattiQuiz = (() => {
    const REGOLA = 'Ogni domanda mette alla prova UN fatto dei FATTI, uno per fatto nello stesso ordine: "fi" = il numero del fatto ([F2] → 2). La risposta corretta è vera per quel fatto; '
        + 'usa il contesto del fatto per distrattori plausibili e per i passaggi, con la pagina del fatto «(p. 12)». Le FONTI qui sono i FATTI con il loro contesto: niente informazioni che non ci sono.';
    function msg(o, numerato, n, gia) {
        return [{ role: 'system', content: 'Sei un docente esperto di ' + o.materia + '. Dalle FONTI estrai fatti atomici per un quiz. Regole obbligatorie:\n- '
                    + ['ogni fatto è UNA informazione verificabile affermata da una frase numerata ⟨n⟩ delle FONTI: "s" = quel numero',
                        '"f" = il fatto in italiano, vero in sé, al massimo 25 parole, senza rimandi a testo, capitolo, sezione, figura, tabella o esercizio',
                        '"k" = il termine chiave (1-3 parole) che la domanda metterà alla prova',
                        'mai obiettivi della sezione, domande d\'esercizio, didascalie, né un valore di un esempio presentato come regola generale',
                        'fatti tutti diversi tra loro e da quelli delle domande già presenti, distribuiti su TUTTO il testo, dall\'inizio alla fine'].join('\n- ')
                    + '\nRispondi SOLO con JSON valido: {"fatti":[{"s":12,"f":"…","k":"…"}]}.' },
            { role: 'user', content: 'ARGOMENTO: ' + o.argomento + '\nEstrai ' + n + ' fatti.' + (gia.length ? '\n\nDOMANDE GIÀ PRESENTI (non ripeterne i fatti):\n- ' + gia.join('\n- ') : '') + '\n\nFONTI:\n' + numerato }];
    }
    const SCHEMA = { type: 'object', required: ['fatti'], properties: { fatti: { type: 'array', items: { type: 'object', required: ['s', 'f'], properties: { s: { type: 'integer' }, f: { type: 'string' }, k: { type: 'string' } } } } } };
    function scegli(grezzi, frasi, n) {
        const visti = new Set(), tutti = [];
        for (const x of Array.isArray(grezzi) ? grezzi : []) {
            const s = typeof x?.s === 'number' ? x.s : typeof x?.s === 'string' ? +x.s.replace(/\D/g, '') : NaN, f = typeof x?.f === 'string' ? x.f.trim() : '';
            if (!frasi[s] || !f || visti.has(s))
                continue;
            visti.add(s);
            tutti.push({ s, f, k: typeof x.k === 'string' ? x.k.trim() : '' });
        }
        tutti.sort((a, b) => a.s - b.s);
        if (tutti.length <= n)
            return tutti;
        return Array.from({ length: n }, (_, j) => tutti[n === 1 ? 0 : Math.round(j * (tutti.length - 1) / (n - 1))]);
    }
    function blocco(fatti, { frasi, pag }) {
        return fatti.map((x, i) => '[F' + (i + 1) + '] ' + x.f + (x.k ? ' (chiave: ' + x.k + ')' : '') + '\n  frase: «' + frasi[x.s] + '»' + (pag[x.s] ? ' [' + pag[x.s] + ']' : '')
            + '\n  contesto: ' + [frasi[x.s - 1], frasi[x.s + 1]].filter(Boolean).join(' … ')).join('\n');
    }
    async function prepara(chiedi, o, num, n, gia, modello) {
        const r = await chiedi(msg(o, num.testo, n * 2, gia), { temp: .3, schema: SCHEMA });
        modello(r.modello);
        const fatti = scegli(r.j?.fatti, num.frasi, n);
        return fatti.length ? { fatti, testo: blocco(fatti, num) } : null;
    }
    const regole = (tutte) => tutte.filter(r => !/^"cit" =|^Distribuisci/.test(r)).concat(REGOLA);
    function schema(base) {
        const x = JSON.parse(JSON.stringify(base)), it = x.properties.domande.items;
        delete it.properties.cit;
        it.properties.fi = { type: 'integer' };
        it.required = it.required.map((k) => k === 'cit' ? 'fi' : k);
        return x;
    }
    function s(fatti, d, i) {
        const fi = d.fi;
        delete d.fi;
        return fatti[Number.isInteger(fi) && fi >= 1 && fi <= fatti.length ? fi - 1 : Math.min(i, fatti.length - 1)].s;
    }
    return { prepara, regole, schema, s };
})();
