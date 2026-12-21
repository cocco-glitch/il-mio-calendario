"use strict";
const MappaPagine = (() => {
    const APERTO = 99999;
    const ROMANI = [[1000, 'm'], [900, 'cm'], [500, 'd'], [400, 'cd'], [100, 'c'], [90, 'xc'], [50, 'l'], [40, 'xl'], [10, 'x'], [9, 'ix'], [5, 'v'], [4, 'iv'], [1, 'i']];
    function aRomano(n, maiuscolo = false) {
        let out = '';
        for (const [v, r] of ROMANI)
            while (n >= v) {
                out += r;
                n -= v;
            }
        return maiuscolo ? out.toUpperCase() : out;
    }
    function daRomano(t) {
        const s = t.toLowerCase();
        if (!/^[ivxlcdm]+$/.test(s))
            return null;
        let n = 0, i = 0;
        for (const [v, r] of ROMANI)
            while (s.startsWith(r, i)) {
                n += v;
                i += r.length;
            }
        return i === s.length && n > 0 && aRomano(n) === s ? n : null;
    }
    const VOCE = /^\s*(?:(\d+(?:\.\d+)*)|(?:capitolo|chapter|lezione|lesson|sezione|section|modulo|module|unit[àa]|unit|cap|chap|ch)\.?\s*(\d+(?:\.\d+)*|[ivxl]+(?![a-z\d])))/i;
    function codiceVoce(t) {
        const s = String(t || ''), m = VOCE.exec(s);
        if (!m || m[1] || /\d/.test(m[2]))
            return m ? m[1] || m[2] : '';
        return m[2] !== m[2].toUpperCase() && !/^\s*(?:[:.–—-]|$)/.test(s.slice(m[0].length)) ? '' : String(daRomano(m[2]) || '');
    }
    function leggiNumero(x) {
        if (typeof x === 'number')
            return Number.isInteger(x) && x > 0 ? { romano: false, n: x, maiuscolo: false } : null;
        const t = String(x == null ? '' : x).trim();
        if (/^\d{1,5}$/.test(t))
            return Number(t) > 0 ? { romano: false, n: Number(t), maiuscolo: false } : null;
        const r = daRomano(t);
        return r ? { romano: true, n: r, maiuscolo: t === t.toUpperCase() } : null;
    }
    const scrivi = (romano, n, maiuscolo) => romano ? aRomano(n, maiuscolo) : n;
    function intervallo(da, dopo) {
        const x = leggiNumero(da), y = dopo === undefined ? null : leggiNumero(dopo);
        if (!x)
            return null;
        return { da: scrivi(x.romano, x.n, x.maiuscolo), a: y && x.romano === y.romano && y.n > x.n ? scrivi(x.romano, y.n - 1, x.maiuscolo) : null };
    }
    function dallIndice(indice, mappa, codice) {
        codice = codiceVoce(codice);
        const numero = (v) => codiceVoce(v.capitolo);
        const voci = indice.filter(v => v && numero(v)), dentro = (v) => !!v && (numero(v) + '.').startsWith(codice + '.'), i = voci.findIndex(dentro);
        if (i < 0 || voci.filter(v => numero(v) === codice).length > 1 || mappa?.fonte === 'nessuna')
            return null;
        let j = i;
        while (dentro(voci[j + 1]))
            j++;
        const limiti = intervallo(voci[i].pagina, voci[j + 1]?.pagina);
        if (!limiti)
            return null;
        const { da, a } = limiti, m = mappa?.tratti.length ? mappa : null;
        return { stampDa: da, stampA: a, pdfDa: m ? aPdf(m, da) : null, pdfA: m && a !== null ? aPdf(m, a) : null, affidabilita: m ? m.affidabilita : 'nessuna' };
    }
    function daEtichette(etichette) {
        const tratti = [];
        let prec = null;
        etichette.forEach((e, i) => {
            const x = e == null ? null : leggiNumero(e), ultimo = tratti[tratti.length - 1];
            if (x && prec && ultimo && ultimo.pdfA === i && x.romano === prec.romano && x.n === prec.n + 1)
                ultimo.pdfA = i + 1;
            else if (x)
                tratti.push({ pdfDa: i + 1, pdfA: i + 1, stampDa: scrivi(x.romano, x.n, x.maiuscolo) });
            prec = x;
        });
        return tratti.length ? { fonte: 'auto-etichette', tratti, affidabilita: 'esatta' } : null;
    }
    function daStampati(numeriPerPagina) {
        const cand = numeriPerPagina.map((ns, i) => new Set((ns || []).filter(n => n >= 1).map(n => i + 1 - n)));
        const scost = cand.map((c, i) => {
            let best = null, nb = 0;
            c.forEach(d => {
                let v = 0;
                for (let j = Math.max(0, i - 3); j <= Math.min(cand.length - 1, i + 3); j++)
                    if (cand[j].has(d))
                        v++;
                if (v > nb || (v === nb && best !== null && Math.abs(d) < Math.abs(best))) {
                    best = d;
                    nb = v;
                }
            });
            return nb >= 3 ? best : null;
        });
        const tratti = [];
        scost.forEach((d, i) => {
            if (d === null)
                return;
            const ultimo = tratti[tratti.length - 1];
            if (ultimo && ultimo.d === d) {
                ultimo.pdfA = i + 1;
                ultimo.voti++;
            }
            else
                tratti.push({ pdfDa: i + 1, pdfA: i + 1, stampDa: i + 1 - d, d, voti: 1 });
        });
        const buoni = tratti.filter(t => t.voti >= 3).map(({ pdfDa, pdfA, stampDa }) => ({ pdfDa, pdfA, stampDa }));
        return buoni.length ? { fonte: 'auto-stampati', tratti: buoni, affidabilita: 'stimata' } : null;
    }
    function daMano(righe) {
        const ok = righe.map(r => ({ x: leggiNumero(r.stampata), pdf: Math.round(Number(r.pdf)) })).filter(r => r.x && r.pdf > 0).sort((a, b) => a.pdf - b.pdf);
        const tratti = ok.map((r, i) => ({ pdfDa: r.pdf, pdfA: i + 1 < ok.length ? ok[i + 1].pdf - 1 : APERTO, stampDa: scrivi(r.x.romano, r.x.n, r.x.maiuscolo) }));
        return { fonte: 'mano', tratti, affidabilita: tratti.length ? 'esatta' : 'nessuna' };
    }
    function aPdf(m, stampata) {
        const x = leggiNumero(stampata);
        if (!m || !x)
            return null;
        for (const t of m.tratti) {
            const s = leggiNumero(t.stampDa);
            if (!s || s.romano !== x.romano)
                continue;
            const k = x.n - s.n;
            if (k >= 0 && k <= t.pdfA - t.pdfDa)
                return t.pdfDa + k;
        }
        return null;
    }
    function aStampata(m, pdf) {
        const t = m ? m.tratti.find(x => pdf >= x.pdfDa && pdf <= x.pdfA) : undefined, s = t ? leggiNumero(t.stampDa) : null;
        return t && s ? scrivi(s.romano, s.n + pdf - t.pdfDa, s.maiuscolo) : null;
    }
    const VUOTE = new Set(['quale', 'quali', 'della', 'delle', 'degli', 'dello', 'nella', 'nelle', 'negli', 'nello', 'dalla', 'dalle', 'dagli', 'dallo',
        'sulla', 'sulle', 'sugli', 'sullo', 'questo', 'questa', 'questi', 'queste', 'quello', 'quella', 'quelli', 'quelle', 'viene', 'vengono', 'essere',
        'tramite', 'attraverso', 'durante', 'mentre', 'anche', 'ancora', 'sempre', 'perché', 'quando', 'quanto', 'quanti', 'seguenti', 'seguente',
        'corretta', 'corretto', 'affermazione', 'risposta', 'funzione', 'principale', 'rispetto', 'possono', 'perche']);
    function parole(testo, max = 8) {
        const out = [];
        for (const w of String(testo || '').split(/[^\p{L}\p{N}]+/u)) {
            const l = w.toLowerCase();
            if (!(l.length >= 5 || /^\p{Lu}{2,}$/u.test(w)) || VUOTE.has(l) || out.includes(l))
                continue;
            out.push(l);
            if (out.length === max)
                break;
        }
        return out;
    }
    const norm = (t) => String(t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
    function verifica(m, citazione, testoPagina, parole) {
        const c = /\bpp?\.\s*(\d{1,5}|[ivxlcdm]+)\b/i.exec(String(citazione || '')), x = c ? leggiNumero(c[1]) : null;
        const pagina = x ? scrivi(x.romano, x.n, x.maiuscolo) : null, pdf = x ? aPdf(m, pagina) : null, pv = parole.map(norm).filter(Boolean);
        if (pdf === null || !pv.length)
            return { esito: '❓', pagina };
        const quota = (p) => { const t = norm(testoPagina(p) || ''); return t ? pv.filter(w => t.includes(w)).length / pv.length : -1; };
        const qui = quota(pdf);
        if (qui >= 0.5)
            return { esito: '✅', pagina };
        const vicine = [pdf + 1, pdf - 1].map(p => ({ p, q: quota(p) })).filter(v => v.q >= 0.5).sort((a, b) => b.q - a.q);
        if (vicine.length) {
            const s = aStampata(m, vicine[0].p);
            if (s !== null)
                return { esito: '↔', pagina: s };
        }
        if (qui > 0)
            return { esito: '⚠', pagina };
        return { esito: qui < 0 && quota(pdf - 1) < 0 && quota(pdf + 1) < 0 ? '❓' : '✗', pagina };
    }
    function campioneProva(m, k = 3, seme = 1, totale) {
        if (!m)
            return [];
        const pagine = [];
        for (const t of m.tratti) {
            const fine = Math.min(t.pdfA, totale || (t.pdfA === APERTO ? t.pdfDa + 49 : t.pdfA));
            for (let p = t.pdfDa; p <= fine; p++)
                pagine.push(p);
        }
        let x = (seme >>> 0) || 1;
        const rnd = () => { x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0; return x / 4294967296; };
        for (let i = pagine.length - 1; i > 0; i--) {
            const j = Math.floor(rnd() * (i + 1));
            [pagine[i], pagine[j]] = [pagine[j], pagine[i]];
        }
        return pagine.slice(0, k).sort((a, b) => a - b).map(pdf => ({ pdf, stampata: aStampata(m, pdf) }));
    }
    function segmento(nome) {
        const m = /(\d{1,4})\s*[-–_]\s*(\d{1,4})(?!.*\d{1,4}\s*[-–_]\s*\d)/.exec(String(nome || '').replace(/\.pdf$/i, ''));
        return m && +m[2] > +m[1] ? [+m[1], +m[2]] : null;
    }
    const segmentoDa = (nome) => (segmento(nome) || [null])[0];
    function nomeLibro(nome) {
        return String(nome || '').replace(/\.pdf$/i, '').replace(/\d{1,4}\s*[-–_]\s*\d{1,4}/g, ' ').replace(/[\s_\-–()]+/g, ' ').trim() || String(nome || '');
    }
    return { APERTO, aRomano, daRomano, codiceVoce, intervallo, dallIndice, daEtichette, daStampati, daMano, aPdf, aStampata, parole, verifica, campioneProva, segmento, segmentoDa, nomeLibro };
})();

const FontiStudio = (() => {
    const slugLibro = (x) => x.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    const idLibro = (materia, nome) => 'lib-' + slugLibro(materia) + '-' + slugLibro(nome);
    function intervalli(testo, file) {
        const out = testo.split(/[,;\n]+/).filter(x => x.trim()).map(x => {
            const m = /^\s*(\d+)\s*(?:[-–]\s*(\d+))?\s*$/.exec(x);
            if (!m)
                throw new Error('Usa pagine PDF come 5-8, 12-14.');
            const da = Number(m[1]), a = Number(m[2] || m[1]);
            if (!Number.isSafeInteger(da) || !Number.isSafeInteger(a) || da < 1 || a < da)
                throw new Error('Controlla l’ordine delle pagine.');
            return { file, da, a };
        }).sort((a, b) => a.da - b.da);
        const uniti = [];
        for (const x of out) {
            const p = uniti[uniti.length - 1];
            if (p && x.da <= p.a + 1)
                p.a = Math.max(p.a, x.a);
            else
                uniti.push({ ...x });
        }
        return uniti;
    }
    const titolo = (s) => s.replace(/^\s*\d+(?:\.\d+)*\s*[.:–-]?\s*/, '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    function firma(l, intervalli) {
        return JSON.stringify(intervalli.map(v => {
            const p = l.pdf.find(p => p.nome === v.file);
            return [v.file, p?.id || '', p?.versione || '', v.da, v.a];
        }));
    }
    function validaIntervalli(l, intervalli) {
        if (!intervalli.length)
            throw new Error('Indica almeno un intervallo.');
        for (const v of intervalli) {
            const fs = l.pdf.filter(f => f.nome === v.file), p = fs[0];
            if (fs.length !== 1 || !p.versione)
                throw new Error('Identifica il PDF e la sua versione prima di confermare le pagine.');
            if (!Number.isInteger(v.da) || !Number.isInteger(v.a) || v.da < 1 || v.a < v.da || p.pagine && v.a > p.pagine)
                throw new Error('Intervallo fuori dalle pagine del PDF.');
        }
    }
    function conferma(l, chiave, intervalli, quando) {
        validaIntervalli(l, intervalli);
        const copia = normalizza(intervalli);
        return { ...l, risoluzioniStudio: { ...l.risoluzioniStudio, [chiave]: { intervalli: copia, firma: firma(l, copia), quando } } };
    }
    function normalizza(lista) {
        const per = new Map();
        for (const v of lista)
            per.set(v.file, [...per.get(v.file) || [], v]);
        return Array.from(per, ([file, voci]) => intervalli(voci.map(v => v.da + '-' + v.a).join(','), file)).flat();
    }
    function risolvi(l, r) {
        const mano = l.risoluzioniStudio?.[r.chiave];
        if (mano) {
            let valida = mano.firma === firma(l, mano.intervalli);
            try {
                validaIntervalli(l, mano.intervalli);
            }
            catch (_) {
                valida = false;
            }
            return { stato: valida ? 'confermato' : 'conflitto', voci: [], intervalli: mano.intervalli.map(v => ({ ...v })),
                motivi: [valida ? 'pagine confermate da te per questa versione del PDF' : 'PDF cambiato o non disponibile: riconferma le pagine; la correzione precedente è conservata'] };
        }
        const nomi = [r.titolo, ...r.sinonimi || []].map(titolo).filter(Boolean);
        const voci = (l.indice || []).flatMap((v, i) => nomi.includes(titolo(v.capitolo)) ? [i] : []);
        const out = { stato: 'mancante', voci, intervalli: [], motivi: [] };
        if (!voci.length) {
            out.motivi.push('nessun titolo corrispondente nell’indice: scegli il capitolo o indica le pagine');
            return out;
        }
        if (voci.length !== 1) {
            out.stato = 'conflitto';
            out.motivi.push('più voci dell’indice hanno lo stesso titolo: scegli quella corretta');
            return out;
        }
        return daIndice(l, voci[0]);
    }
    function daIndice(l, i) {
        const voce = l.indice?.[i];
        const out = { stato: voce ? 'da_confermare' : 'mancante', voci: voce ? [i] : [], intervalli: [], motivi: [] };
        if (!voce) {
            out.motivi.push('Voce dell’indice non disponibile.');
            return out;
        }
        out.motivi.push('titolo esatto nell’indice');
        const p = MappaPagine.dallIndice(l.indice, l.mappa, voce.capitolo);
        if (!p || p.pdfDa === null || p.pdfA === null) {
            out.motivi.push('confini PDF incompleti: conferma la corrispondenza delle pagine e la fine del capitolo');
            return out;
        }
        const seg = l.pdf.map(f => ({ ...f, base: (f.segmentoDa || 1) - 1 })).sort((a, b) => a.base - b.base);
        seg.forEach((f, i) => {
            const da = Math.max(p.pdfDa, f.base + 1), a = Math.min(p.pdfA, seg[i + 1]?.base ?? p.pdfA);
            if (da <= a)
                out.intervalli.push({ file: f.nome, da: da - f.base, a: a - f.base });
        });
        if (!out.intervalli.length)
            out.motivi.push('nessun segmento PDF per l’intervallo');
        return out;
    }
    function paginaCitata(l, r) {
        if (!r.libro || (r.libro !== l.id && slugLibro(r.libro) !== slugLibro(l.nome)))
            throw Error('Il libro citato non corrisponde al manuale selezionato.');
        const fs = l.pdf.filter(f => !r.file || f.nome === r.file), f = fs[0];
        if (fs.length !== 1 || !f.id || !f.versione)
            throw Error('Identifica il file PDF della citazione.');
        if (!r.versione)
            throw Error('Citazione senza versione: verifica l’edizione e le pagine nel libro; nessun salto automatico.');
        if (r.versione !== f.versione)
            throw Error('La citazione appartiene a un’altra versione del PDF.');
        const t = (r.pagina || '').trim();
        if (!/^(?:[1-9]\d*|[ivxlcdm]+)$/i.test(t))
            throw Error('La citazione non indica una singola pagina precisa.');
        if (r.numerazione !== 'pdf' && l.mappa?.affidabilita !== 'esatta')
            throw Error('Conferma la corrispondenza delle pagine stampate prima del salto.');
        const assoluta = r.numerazione === 'pdf' ? Number(t) : MappaPagine.aPdf(l.mappa, t);
        const pagina = assoluta === null ? NaN : assoluta - (r.numerazione === 'pdf' ? 0 : (f.segmentoDa || 1) - 1);
        if (!Number.isSafeInteger(pagina) || pagina < 1 || !f.pagine || pagina > f.pagine)
            throw Error('La pagina citata è fuori dal PDF identificato.');
        return { file: f.nome, pagina };
    }
    function copertura(l, domande) {
        var _a;
        const out = {};
        for (const q of domande) {
            let p;
            if (!q.sourceRef)
                continue;
            try {
                p = paginaCitata(l, q.sourceRef);
            }
            catch (_) {
                continue;
            }
            const x = out[_a = p.file + '#' + p.pagina] || (out[_a] = { citate: 0, verificate: 0 }), f = q.verificaStudio?.fonte;
            x.citate++;
            if (f?.file === p.file && f.versione === l.pdf.find(y => y.nome === p.file)?.versione && f.pagina === p.pagina)
                x.verificate++;
        }
        return out;
    }
    const recenti = (l, v, max = 6) => [v, ...(l.pagineRecenti || []).filter((x) => x.file !== v.file || x.pagina !== v.pagina)].slice(0, max);
    const numeri = (l, iv) => [...new Set(iv.flatMap(x => {
            const b = ((l.pdf.find(f => f.nome === x.file) || {}).segmentoDa || 1) - 1;
            return Array.from({ length: x.a - x.da + 1 }, (_, i) => b + x.da + i);
        }))].sort((a, b) => a - b);
    return { risolvi, daIndice, conferma, firma, idLibro, intervalli, normalizza, paginaCitata, copertura, recenti, numeri };
})();

const FontiStudioUI = (() => {
    function daVoce(voce) {
        const t = Studio.trovaSotto(voce.k);
        if (!t) {
            avviso('Apri il dettaglio di questa attività per scegliere le risorse.');
            return;
        }
        const schede = t.sub.microstep.flatMap(mi => mi.schede.map(s => ({ micro: mi.n, s })));
        if (!schede.length) {
            avviso('Questa attività non ha ancora schede collegate.');
            return;
        }
        const libri = Stato.tutti('libro'), quando = (id) => Math.max(0, ...libri.map(l => l.lettureStudio?.[id]?.quando || 0));
        const aperte = schede.map((x, i) => ({ i, q: Studio.prog(x.s.id)?.fatta ? 0 : quando(x.s.id) })).sort((a, b) => b.q - a.q);
        let scelta = aperte[0]?.q ? aperte[0].i : Math.max(0, schede.findIndex(x => !Studio.prog(x.s.id)?.fatta));
        const sel = h('select', { 'aria-label': 'Scheda da studiare' }, ...schede.map((x, i) => h('option', { value: String(i), selected: i === scelta || undefined }, x.micro + ' · ' + x.s.titolo)));
        sel.onchange = () => { scelta = Number(sel.value); };
        const f = foglio({ titolo: voce.t, corpo: h('div.modulo', null, h('h2', null, t.sub.titolo), h('p', null, 'Obiettivo: ' + voce.t), voce.min ? h('p.piccolo', null, 'Tempo previsto nel piano: ' + voce.min + ' minuti') : null, h('p.piccolo', null, 'Apri le pagine del manuale, poi verifica quello che hai studiato. La lettura resta distinta dalla preparazione verificata.'), h('label', null, 'Da dove riprendere', sel), h('button.btn', { onclick: () => { f.chiudi(); const x = schede[scelta]; apri(t.pk, t.mat.m, x.micro, x.s); } }, 'Inizia a studiare'), h('details', null, h('summary', null, 'Dettagli e altre attività'), ...schede.map(x => h('button.btn-testo', { onclick: () => { f.chiudi(); apriScheda(t.pk, t.mat.m, x.micro, x.s); } }, x.s.titolo)))) });
    }
    function apri(pk, m, micro, scheda, opz = {}) {
        const account = localStorage.getItem('imc-email') || '', materia = pk.materie.find(x => x.m === m)?.nome || m;
        const richiesta = { chiave: opz.citazione ? 'cit-' + sha256Hex(JSON.stringify(opz.citazione)) : opz.chiave || scheda.id, titolo: scheda.titolo };
        function risolviLettura(l) {
            if (!opz.citazione)
                return FontiStudio.risolvi(l, richiesta);
            const p = FontiStudio.paginaCitata(l, opz.citazione);
            return { stato: 'confermato', voci: [], intervalli: [{ file: p.file, da: p.pagina, a: p.pagina }], motivi: ['Pagina della citazione per il file e la versione indicati. La selezione di studio resta invariata.'] };
        }
        let libro = opz.libro ? Stato.prendi(opz.libro) : undefined, primaApertura = !libro, documenti = new Map(), giro = 0, ridisegna, chiuso = false, notificato = '';
        const libera = () => { chiuso = true; ++giro; ridisegna?.disconnect(); for (const doc of documenti.values())
            void TestoPdf.chiudi(doc); documenti.clear(); };
        const dentro = opz.contenitore ? h('div.fonti-dentro-quiz') : null;
        if (dentro)
            opz.contenitore.appendChild(dentro);
        const v = dentro ? { corpo: dentro, chiudi: () => { libera(); dentro.remove(); } } : visore('Studia · ' + scheda.titolo, libera);
        const valido = () => !chiuso && v.corpo.isConnected && account === (localStorage.getItem('imc-email') || '');
        const stato = h('p.piccolo', { 'role': 'status', 'aria-live': 'polite' });
        const retry = h('button.btn.neutro', { hidden: true, onclick: async () => { try {
                const l = attuale();
                if (!l)
                    throw Error('Libro non più disponibile.');
                await salva({ ...l });
                if (v.corpo.querySelector('.fonti-prepara'))
                    prepara(true);
            }
            catch (e) {
                messaggio(e);
            } } }, 'Riprova salvataggio fonte');
        let salvataggio = 0;
        async function salva(l) {
            if (!valido())
                throw new Error('Account cambiato: riapri lo studio.');
            const n = ++salvataggio;
            libro = l;
            stato.textContent = 'Salvataggio…';
            try {
                await Stato.atomico(() => { Stato.salva(l, true); });
                if (n === salvataggio) {
                    retry.hidden = true;
                    stato.textContent = 'Salvato su questo dispositivo';
                    if (valido() && notificato !== l.id) {
                        notificato = l.id;
                        opz.suLibro?.(l.id);
                    }
                }
            }
            catch (e) {
                console.warn('Fonte non salvata', e);
                if (n === salvataggio) {
                    retry.hidden = false;
                    stato.textContent = 'Non salvato: riprova prima di chiudere.';
                }
                throw Error('Non salvato: riprova prima di chiudere.');
            }
        }
        const messaggio = (e) => { stato.textContent = e instanceof Error ? e.message : String(e); };
        const attuale = () => libro ? Stato.prendi(libro.id) : undefined;
        function strumentiIndice() {
            const box = h('div'), d = h('details.fonti-indice', null, h('summary', null, 'Indice e ricerca nel manuale'), box);
            d.addEventListener('toggle', async () => {
                if (!d.open || box.childNodes.length)
                    return;
                try {
                    await caricaChunk('fonti-indice.js', () => typeof FontiIndiceUI !== 'undefined');
                    if (valido() && box.isConnected)
                        FontiIndiceUI.monta(box, attuale, valido, v => prepara(true, undefined, v));
                }
                catch (e) {
                    messaggio(e);
                }
            });
            return d;
        }
        function prepara(forza = false, preferito, proposta) {
            if (!valido())
                return;
            ++giro;
            ridisegna?.disconnect();
            svuota(v.corpo);
            const corpo = h('div.modulo.fonti-prepara');
            v.corpo.appendChild(corpo);
            const libri = libriScelta({ materia: m, serve: 'uno' }).filter(l => stessaMateria(l.materia, m));
            if (primaApertura) {
                libro = libri.find(l => l.nome === pk.risorse.libri[m]?.nome) || (libri.length === 1 ? libri[0] : undefined);
                primaApertura = false;
            }
            const selezione = campoLibro(() => libriScelta({ materia: m, serve: 'uno' }), libro?.id || '', { vuota: 'Nuovo libro dai PDF', materia: m, etichetta: 'Libro da studiare' });
            selezione.addEventListener('change', () => { libro = Stato.prendi(selezione.value); prepara(); });
            const nomeLibro = h('input', { type: 'text', value: libro?.nome || '', placeholder: 'Nome del libro', 'aria-label': 'Nome del libro per i PDF' });
            const file = h('input', { type: 'file', accept: 'application/pdf', multiple: true, 'aria-label': 'Scegli il PDF da studiare' });
            const pagine = h('input', { type: 'text', placeholder: '5-8, 12-14', 'aria-label': 'Intervalli di pagine del PDF' });
            const fonte = h('select', { 'aria-label': 'File PDF degli intervalli' }, ...(libro?.pdf || []).map(f => h('option', { value: f.nome }, f.nome)));
            const extra = h('div.fonti-intervalli'), righe = [];
            let numeroRiga = 0;
            function aggiungiRiga(nome = '', valore = '') {
                const n = ++numeroRiga;
                const sel = h('select', { 'aria-label': 'File PDF aggiuntivo ' + n }, ...(attuale()?.pdf || []).map(f => h('option', { value: f.nome, selected: f.nome === nome || undefined }, f.nome)));
                const campo = h('input', { type: 'text', value: valore, placeholder: '5-8, 12-14', 'aria-label': 'Pagine PDF aggiuntive ' + n });
                const rimuovi = h('button.chip', { type: 'button', onclick: () => { invalida(); righe.splice(righe.findIndex(r => r.box === box), 1); box.remove(); } }, 'Rimuovi intervallo ' + n);
                const box = h('fieldset', null, h('legend', null, 'Altro file o intervallo ' + n), h('label', null, 'File', sel), h('label', null, 'Pagine PDF', campo), rimuovi);
                sel.onchange = invalida;
                campo.oninput = invalida;
                righe.push({ file: sel, pagine: campo, box, rimuovi });
                extra.appendChild(box);
            }
            const aggiungi = h('button.chip', { type: 'button', onclick: () => { invalida(); aggiungiRiga(); } }, 'Aggiungi un altro file o intervallo');
            const drive = h('button.btn.neutro', { type: 'button', hidden: !libro?.pdf.length, onclick: async () => {
                    invalida();
                    occupato(true);
                    try {
                        const prima = attuale();
                        if (!prima)
                            throw Error('Scegli prima un libro.');
                        stato.textContent = 'Controllo i PDF su Drive…';
                        await caricaFontiDrive();
                        const trovati = [];
                        for (const f of prima.pdf) {
                            trovati.push(await FontiStudioDrive.identifica(f));
                            if (!valido() || !corpo.isConnected)
                                return;
                        }
                        const corrente = attuale();
                        if (!corrente || JSON.stringify(corrente.pdf) !== JSON.stringify(prima.pdf))
                            throw Error('Il libro è cambiato durante il controllo: riapri le fonti.');
                        const v = conVersioni(corrente, trovati.map(t => t.pdf), Date.now());
                        const x = v.cambia ? MappaLibro.sospendi(v.l) : v.l;
                        const m = trovati.length === 1 ? trovati[0].mappa : null;
                        await salva(m ? MappaLibro.conMisura(x, m) : x);
                        prepara(true);
                    }
                    catch (e) {
                        messaggio(e);
                    }
                    finally {
                        occupato(false);
                    }
                } }, 'Collega o aggiorna i PDF da Drive');
            const anteprima = h('div', { 'aria-label': 'Testo estratto da controllare' });
            let daConfermare = [], revisione = 0, controllata;
            const firmaControllo = (l) => JSON.stringify([l.id, FontiStudio.firma(l, daConfermare), pagine.value, fonte.value, righe.map(r => [r.file.value, r.pagine.value])]);
            const invalida = () => { ++revisione; controllata = undefined; conferma.hidden = true; svuota(anteprima); };
            const occupato = (si) => { for (const el of [file, pagine, fonte, nomeLibro, selezione, controlla, conferma, aggiungi, drive, ...righe.flatMap(r => [r.file, r.pagine, r.rimuovi])])
                si ? el.setAttribute('disabled', '') : el.removeAttribute('disabled'); };
            const conferma = h('button.btn', { type: 'button', hidden: true, onclick: async () => {
                    try {
                        const l = attuale();
                        if (!l)
                            return;
                        if (controllata !== firmaControllo(l)) {
                            invalida();
                            throw Error('Le pagine sono cambiate: ricontrollale prima di confermare.');
                        }
                        occupato(true);
                        await salva(FontiStudio.conferma(l, richiesta.chiave, daConfermare, Date.now()));
                        await leggi();
                    }
                    catch (e) {
                        messaggio(e);
                    }
                    finally {
                        occupato(false);
                    }
                } }, 'Conferma queste pagine');
            const controlla = h('button.btn.neutro', { type: 'button', onclick: async () => {
                    const mio = ++revisione;
                    occupato(true);
                    try {
                        const l = attuale();
                        if (!l)
                            throw Error('Scegli prima un PDF.');
                        daConfermare = FontiStudio.normalizza([{ file: fonte, pagine }, ...righe].flatMap(r => {
                            const lista = FontiStudio.intervalli(r.pagine.value, r.file.value);
                            if (!lista.length)
                                throw Error('Indica le pagine per ogni file o rimuovi la riga vuota.');
                            return lista;
                        }));
                        FontiStudio.conferma(l, richiesta.chiave, daConfermare, Date.now());
                        svuota(anteprima);
                        conferma.hidden = true;
                        for (const it of daConfermare) {
                            const doc = await documento(l, it.file), f = l.pdf.find(f => f.nome === it.file);
                            for (let n = it.da; n <= it.a; n++) {
                                const testo = await testoDi(doc, n, f);
                                if (!valido() || !corpo.isConnected || mio !== revisione)
                                    return;
                                anteprima.appendChild(h('details', { open: n === it.da || undefined }, h('summary', null, it.file + ' · PDF ' + n), h('p', null, testo || 'Testo non estraibile: controlla il PDF e trascrivi il contenuto prima di generare domande.')));
                            }
                        }
                        anteprima.appendChild(h('p.piccolo', null, 'Controlla titoli, formule e tabelle nel PDF. Il testo estratto non certifica la correttezza scientifica.'));
                        controllata = firmaControllo(l);
                        conferma.hidden = false;
                    }
                    catch (e) {
                        messaggio(e);
                    }
                    finally {
                        occupato(false);
                    }
                } }, 'Controlla queste pagine');
            pagine.addEventListener('input', invalida);
            fonte.addEventListener('change', invalida);
            file.onchange = async () => {
                const files = Array.from(file.files || []);
                if (!files.length)
                    return;
                invalida();
                const mio = revisione, n = nomeLibro.value.trim();
                occupato(true);
                try {
                    stato.textContent = 'Leggo ' + files.length + ' PDF…';
                    await caricaBibliotecaUI();
                    const a = await BibliotecaUI.daDispositivo(files, m, '', undefined, libro && (!n || n === libro.nome) ? libro : { nome: n || files[0].name.replace(/\.pdf$/i, '') });
                    let l = Stato.tutti('libro').find(x => !x.deleted && x.pdf.some(f => f.id === a.ids[0]));
                    if (!valido() || !corpo.isConnected || mio !== revisione || !l) {
                        if (!l)
                            stato.textContent = a.note.join('. ');
                        return;
                    }
                    const f = files.find(f => f.name === l.pdf[0].nome && !a.note.some(x => x.startsWith(f.name + ':')));
                    if (f && l.fonte !== 'mano' && l.pdf.length === 1) {
                        const mappa = await TestoPdf.con(new Uint8Array(await f.arrayBuffer()), async (doc) => MappaPagine.daEtichette(await doc.getPageLabels() || []));
                        await salva(l = { ...l, mappa });
                    }
                    libro = l;
                    prepara(true, files[0].name);
                    if (a.note.length)
                        stato.textContent = a.note.join('. ');
                }
                catch (e) {
                    messaggio(e);
                }
                finally {
                    occupato(false);
                }
            };
            let risoluzione;
            if (libro) {
                risoluzione = risolviLettura(libro);
                if (risoluzione.stato === 'confermato' && !forza) {
                    void leggi().catch(messaggio);
                    return;
                }
                const gruppi = new Map();
                for (const x of proposta || risoluzione.intervalli)
                    gruppi.set(x.file, [...gruppi.get(x.file) || [], x.da === x.a ? String(x.da) : x.da + '-' + x.a]);
                for (const [i, [nome, range]] of [...gruppi].entries()) {
                    if (i === 0) {
                        fonte.value = nome;
                        pagine.value = range.join(', ');
                    }
                    else
                        aggiungiRiga(nome, range.join(', '));
                }
                if (preferito && fonte.value !== preferito) {
                    fonte.value = preferito;
                    pagine.value = '';
                    for (const r of righe)
                        r.box.remove();
                    righe.length = 0;
                }
            }
            corpo.append(h('h2', null, scheda.titolo), h('p.piccolo', null, materia + ' · ' + micro + ' · Leggere e spuntare non aumentano la padronanza.'), h('label', null, 'Libro', selezione), h('label', null, 'Nome del libro per i PDF', nomeLibro), h('label', null, 'PDF dal dispositivo (uno o più file)', file), drive, h('p.piccolo', null, risoluzione?.motivi.join(' · ') || 'Collega il manuale. Puoi anche scegliere un PDF senza accedere a Google.'), ...(libro ? [strumentiIndice()] : []), ...(proposta ? [h('p.piccolo', null, 'Pagine proposte da indice o ricerca: controllale prima di confermare. La selezione salvata resta invariata.')] : []), h('label', null, 'File', fonte), h('label', null, 'Pagine del PDF, anche intervalli separati', pagine), extra, aggiungi, controlla, anteprima, conferma, stato, retry);
        }
        async function documento(l, nome) {
            const f = l.pdf.find(f => f.nome === nome);
            if (!f?.id || !f.versione)
                throw Error('Scegli il PDF per identificarne la versione.');
            const key = f.id + '@' + f.versione;
            if (!documenti.has(key)) {
                let doc;
                try {
                    doc = await TestoPdf.apri(await PdfCache.prendi(f.id, undefined, f.versione));
                }
                catch (e) {
                    await caricaFontiDrive();
                    doc = await FontiStudioDrive.alPosto(f, e);
                }
                if (!valido()) {
                    await TestoPdf.chiudi(doc);
                    throw Error('Visualizzatore chiuso.');
                }
                documenti.set(key, doc);
            }
            return documenti.get(key);
        }
        const testoDi = (doc, n, f) => Array.isArray(doc) ? doc[n - 1] || '' : TestoPdf.pagina(doc, n, 'eol', f.id + '@' + f.versione);
        async function leggi() {
            ++giro;
            ridisegna?.disconnect();
            const l = attuale();
            if (!l || !valido())
                return;
            const r = risolviLettura(l);
            if (r.stato !== 'confermato') {
                prepara();
                return;
            }
            const firma = FontiStudio.firma(l, r.intervalli), pagine = r.intervalli.flatMap(x => Array.from({ length: x.a - x.da + 1 }, (_, i) => ({ file: x.file, pagina: x.da + i })));
            const lettura = l.lettureStudio?.[richiesta.chiave], salvata = lettura?.firma === firma ? lettura : undefined;
            let i = Math.max(0, pagine.findIndex(p => p.file === salvata?.ultima.file && p.pagina === salvata?.ultima.pagina)), zoom = 1;
            const lette = new Set(salvata?.lette || []), segnalibri = new Set(salvata?.segnalibri || []), key = (p) => p.file + '#' + p.pagina;
            svuota(v.corpo);
            const num = h('span', { 'aria-label': 'Pagina PDF corrente' });
            const testo = h('p.fonti-estratto'), note = h('div.fonti-contesto'), documentoUI = h('div.fonti-documento', null, h('p', { 'role': 'status' }, 'Apro pagina…')), corpo = h('div.fonti-lettura', null, note, documentoUI);
            const segna = h('button.chip', { 'aria-label': 'Segnalibro su questa pagina', onclick: () => { const k = key(pagine[i]); segnalibri.has(k) ? segnalibri.delete(k) : segnalibri.add(k); void mostra().catch(messaggio); } }, 'Segnalibro');
            const letta = h('input', { type: 'checkbox', 'aria-label': 'Pagina letta' });
            letta.onchange = () => { const k = key(pagine[i]); letta.checked ? lette.add(k) : lette.delete(k); aggiornaStato(); void registra().catch(messaggio); };
            const links = h('div.chips'), storico = h('div'), ultime = h('div.chips', { 'aria-label': 'Ultime pagine aperte' }), statoPag = h('p.piccolo', { 'aria-label': 'Stato della pagina' });
            const rif = h('div.piccolo'), origine = h('details.fonti-origine', null, h('summary', null, 'Origine della pagina'), rif);
            const aggiornaOrigine = () => {
                if (!origine.open)
                    return;
                void caricaChunk('fonti-indice.js', () => typeof FontiIndiceUI !== 'undefined').then(() => {
                    if (valido() && origine.open)
                        FontiIndiceUI.mostraRiferimento(rif, attuale() || l, pagine[i], async (a) => { const c = attuale(); if (!c || !valido())
                            throw Error('Libro non più disponibile.'); await salva(MappaLibro.conAncore(c, a)); aggiornaOrigine(); });
                }).catch(messaggio);
            };
            origine.ontoggle = aggiornaOrigine;
            let cop = {};
            const conta = (n, s, p) => n + ' ' + (n === 1 ? s : p);
            const aggiornaStato = () => {
                const k = key(pagine[i]), c = cop[k], tot = pagine.map(key);
                statoPag.textContent = (lette.has(k) ? 'Letta' : 'Non ancora letta') + ' · ' + (c ? 'citata da ' + conta(c.citate, 'domanda', 'domande') + ', ' + (c.verificate ? conta(c.verificate, 'verificata', 'verificate') : 'nessuna verificata') : 'nessuna domanda la cita') +
                    '. Selezione: ' + tot.filter(x => lette.has(x)).length + '/' + tot.length + ' lette, ' + tot.filter(x => cop[x]).length + ' citate, ' + tot.filter(x => cop[x]?.verificate).length + ' verificate.';
            };
            void Banca.scheda(pk, m, micro, scheda, true).then(d => { cop = FontiStudio.copertura(l, d.domande); if (valido())
                aggiornaStato(); }).catch(() => { });
            async function registra() {
                const corrente = attuale();
                if (!corrente)
                    throw Error('Libro non più disponibile: riapri lo studio.');
                const precedente = corrente.lettureStudio?.[richiesta.chiave], archivio = { ...corrente.lettureStudioArchivio };
                if (precedente && precedente.firma !== firma)
                    archivio[sha256Hex(richiesta.chiave + '|' + precedente.firma)] = { ...precedente, chiave: richiesta.chiave };
                await salva({ ...corrente, lettureStudioArchivio: archivio, pagineRecenti: FontiStudio.recenti(corrente, { chiave: richiesta.chiave, titolo: scheda.titolo, ...pagine[i], quando: Date.now() }),
                    lettureStudio: { ...corrente.lettureStudio, [richiesta.chiave]: { firma, ultima: pagine[i], lette: [...lette], segnalibri: [...segnalibri], quando: Date.now() } } });
            }
            async function mostra() {
                stato.textContent = 'Apro pagina…';
                documentoUI.setAttribute('aria-busy', 'true');
                segna.setAttribute('disabled', '');
                letta.disabled = true;
                const mio = ++giro, p = pagine[i], doc = await documento(l, p.file);
                if (!valido() || mio !== giro)
                    return;
                segna.setAttribute('aria-pressed', String(segnalibri.has(key(p))));
                letta.checked = lette.has(key(p));
                aggiornaStato();
                svuota(links);
                pagine.filter(p => segnalibri.has(key(p))).forEach(p => links.appendChild(h('button.chip', { 'aria-label': 'Vai al segnalibro PDF ' + p.pagina, onclick: () => { i = pagine.findIndex(x => key(x) === key(p)); void mostra().catch(messaggio); } }, p.file + ' · ' + p.pagina)));
                const f = l.pdf.find(f => f.nome === p.file);
                let canvas;
                const estratto = await testoDi(doc, p.pagina, f);
                if (Array.isArray(doc))
                    canvas = FontiStudioDrive.vista(estratto, zoom);
                else {
                    const pagina = await doc.getPage(p.pagina), base = pagina.getViewport({ scale: 1 }), scala = Math.max(1, documentoUI.clientWidth - 16) / base.width * zoom;
                    const vp = pagina.getViewport({ scale: scala * Math.min(devicePixelRatio, 2) });
                    const tela = canvas = h('canvas.pdf-tela');
                    tela.width = vp.width;
                    tela.height = vp.height;
                    tela.style.width = (zoom * 100) + '%';
                    tela.style.maxWidth = 'none';
                    await pagina.render({ canvasContext: tela.getContext('2d'), viewport: vp }).promise;
                }
                if (!valido() || mio !== giro)
                    return;
                svuota(documentoUI);
                documentoUI.appendChild(canvas);
                documentoUI.removeAttribute('aria-busy');
                segna.removeAttribute('disabled');
                letta.disabled = false;
                num.textContent = p.pagina + ' · ' + p.file + ' · ' + (i + 1) + ' di ' + pagine.length + ' pagine selezionate';
                aggiornaOrigine();
                testo.textContent = estratto || 'Testo non estraibile: usa il PDF visivo; nessuna generazione da testo incompleto.';
                opz.alPagina?.();
                await registra();
                svuota(storico);
                svuota(ultime);
                for (const x of (attuale()?.pagineRecenti || []).slice(1)) {
                    const j = pagine.findIndex(y => key(y) === key(x));
                    ultime.appendChild(j < 0 ? h('span.piccolo.tenue', null, x.titolo + ' · PDF ' + x.pagina) : h('button.chip', { 'aria-label': 'Torna alla pagina recente PDF ' + x.pagina, onclick: () => { i = j; void mostra().catch(messaggio); } }, '↺ ' + x.pagina));
                }
                const vecchie = Object.values(attuale()?.lettureStudioArchivio || {}).filter(x => x.chiave === richiesta.chiave);
                if (vecchie.length)
                    storico.appendChild(h('details', null, h('summary', null, 'Edizioni precedenti (' + vecchie.length + ')'), ...vecchie.map(x => h('p.piccolo', null, x.ultima.file + ' · ultima pagina PDF ' + x.ultima.pagina + ' · ' + x.segnalibri.length + ' segnalibri conservati; pagine da riconfermare per la nuova edizione.'))));
            }
            const ns = FontiStudio.numeri(l, r.intervalli), entra = h('button.btn.neutro.lz-entra', { onclick: () => lz() }), scrivi = () => {
                const x = Stato.tutti('lezione').find(y => !y.deleted && y.fileId === l.id && y.schermate?.length && y.pagine.join() === ns.join());
                entra.hidden = !!opz.soloFonte || (IN_ARTEFATTO ? !IA.unaChiave : !x);
                entra.textContent = x ? 'Riprendi la lezione · ' + (x.pos + 1) + ' di ' + x.schermate.length : 'Lezione con Wind';
            };
            scrivi();
            const lz = (o = {}) => void (async () => {
                try {
                    await registra();
                    await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
                    if (!valido())
                        return;
                    const d = await Banca.scheda(pk, m, micro, scheda, true).catch(() => null);
                    await Lezione.daStudia(l, ns, scheda, d?.focus, { ...o, alChiudi: scrivi });
                }
                catch (e) {
                    messaggio(e);
                }
            })();
            note.append(h('h2', null, scheda.titolo), num, ...(opz.citazione ? [h('p.piccolo', null, 'Pagina citata · ' + opz.citazione.libro + ' · ' + opz.citazione.pagina)] : []), h('div.bottoni', null, h('button.chip', { 'aria-label': 'Pagina precedente', onclick: () => { i = Math.max(0, i - 1); void mostra().catch(messaggio); } }, '←'), h('button.chip', { 'aria-label': 'Pagina successiva', onclick: () => { i = Math.min(pagine.length - 1, i + 1); void mostra().catch(messaggio); } }, '→'), segna), h('div.chips', null, h('button.chip', { 'aria-label': 'Riduci zoom PDF', onclick: () => { zoom = Math.max(0.5, zoom - 0.25); void mostra().catch(messaggio); } }, '−'), h('button.chip', { 'aria-label': 'Aumenta zoom PDF', onclick: () => { zoom = Math.min(3, zoom + 0.25); void mostra().catch(messaggio); } }, '+')), h('label.piccolo', null, letta, ' Pagina letta'), statoPag, links, h('details', null, h('summary', null, 'Ultime pagine'), ultime), origine, ...(!opz.citazione ? [strumentiIndice()] : []), h('details', null, h('summary', null, 'Testo estratto'), testo), h('button.btn', { hidden: !!opz.soloFonte, onclick: async () => {
                    try {
                        await registra();
                        await caricaStudioVerifica();
                        if (!valido())
                            return;
                        v.chiudi();
                        await StudioVerificaUI.apri(pk, m, micro, scheda, l.id, richiesta.chiave);
                    }
                    catch (e) {
                        messaggio(e);
                    }
                } }, 'Verifica quello che hai studiato'), lungo(entra, () => [{ t: 'Livello semplice', ic: 'documento', f: () => lz({ livello: 'breve' }) },
                { t: 'Livello dettagliato', ic: 'libri', f: () => lz({ livello: 'dettagliata' }) }, { t: 'Ricomincia dal primo concetto', ic: 'ripeti', f: () => lz({ inizio: true }) }, { t: 'Ascolta la lezione', ic: 'altoparlante', f: () => lz({ ascolta: true }) }], 'Lezione con Wind'), h('button.btn-testo', { onclick: () => apriAppunto(undefined, { titolo: scheda.titolo + ' · PDF ' + pagine[i].pagina, testo: 'Fonte: ' + l.nome + ' · ' + pagine[i].file + ' · PDF ' + pagine[i].pagina + '\n', sub: m + micro.split('.').slice(0, 2).join('.'), subMano: 1 }) }, 'Appunto da questa pagina'), h('button.btn-testo', { hidden: !!opz.citazione, onclick: () => { prepara(true); } }, 'Rivedi le pagine'), storico, stato, retry);
            if (opz.soloFonte) {
                const comandi = note.querySelector('.bottoni'), altri = h('details.fonti-comandi', null, h('summary', null, 'Strumenti e pagine del libro'));
                for (const el of Array.from(note.children))
                    if (el !== num && el !== comandi && el !== stato && el !== retry)
                        altri.appendChild(el);
                note.insertBefore(altri, stato);
            }
            v.corpo.appendChild(corpo);
            let larghezza = documentoUI.clientWidth;
            ridisegna = new ResizeObserver(voci => { const w = voci[0]?.contentRect.width || 0; if (valido() && Math.abs(w - larghezza) > 1) {
                larghezza = w;
                void mostra().catch(messaggio);
            } });
            ridisegna.observe(documentoUI);
            await mostra();
        }
        prepara();
        return libera;
    }
    return { apri, daVoce };
})();
