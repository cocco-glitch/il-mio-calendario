"use strict";
const FontiIndiceUI = (() => {
    const RUOLI = new Map(Object.entries({ H: 'Titolo', H1: 'Titolo', H2: 'Sottotitolo', H3: 'Sottotitolo', H4: 'Sottotitolo', H5: 'Sottotitolo', H6: 'Sottotitolo',
        P: 'Paragrafo', Table: 'Tabella', Formula: 'Formula', Caption: 'Didascalia', Figure: 'Figura', Reference: 'Riferimento' }));
    async function elementiStrutturati(doc, n) {
        const p = await doc.getPage(n);
        try {
            const struttura = await p.getStructTree();
            if (!struttura)
                return [];
            const items = await TestoPdf.contenuto(p, { includeMarkedContent: true });
            const perMarca = new Map(), marche = [];
            for (const x of items) {
                if (x.type === 'beginMarkedContent' || x.type === 'beginMarkedContentProps')
                    marche.push(x.id);
                else if (x.type === 'endMarkedContent')
                    marche.pop();
                else if (x.str)
                    for (const id of new Set(marche)) {
                        if (!id)
                            continue;
                        const contenuto = perMarca.get(id) || [];
                        contenuto.push(x.str + (x.hasEOL ? '\n' : ' '));
                        perMarca.set(id, contenuto);
                    }
            }
            const testo = (x) => {
                if (x.type === 'content' && x.id)
                    return perMarca.get(x.id)?.join('').trim() || '';
                const figli = (x.children || []).map(testo).filter(Boolean);
                return figli.join(x.role === 'TR' ? ' | ' : x.role === 'Table' ? '\n' : ' ') || x.alt || '';
            };
            const estratti = [];
            const visita = (x) => {
                const tipo = x.role && RUOLI.get(x.role), brano = tipo && (x.role === 'Figure' && x.alt ? x.alt : testo(x)).trim();
                if (tipo && brano)
                    estratti.push({ tipo, testo: brano });
                if (tipo && x.role !== 'Figure' && x.role !== 'Table')
                    return;
                for (const f of x.children || [])
                    if (!tipo || f.role === 'Caption')
                        visita(f);
            };
            visita(struttura);
            return estratti;
        }
        finally {
            p.cleanup?.();
        }
    }
    function mostraRiferimento(box, l, p, fissa) {
        const f = l.pdf.find(f => f.nome === p.file), aff = l.mappa?.affidabilita || 'nessuna';
        const voci = aff !== 'nessuna' ? (l.indice || []).filter((_, i) => FontiStudio.daIndice(l, i).intervalli
            .some(x => x.file === p.file && p.pagina >= x.da && p.pagina <= x.a)) : [];
        const stampata = aff !== 'nessuna' && f ? MappaPagine.aStampata(l.mappa, (f.segmentoDa || 1) - 1 + p.pagina) : null;
        const indice = !l.indice?.length ? 'Indice del manuale non disponibile: la pagina resta legata solo a documento e versione.' :
            aff === 'nessuna' ? 'Indice presente, ma manca la corrispondenza delle pagine stampate: la pagina non è ancora legata a una voce.' :
                !voci.length ? 'Nessuna voce dell’indice con confini verificabili per questa pagina.' :
                    (aff === 'esatta' ? 'Voci dell’indice: ' : 'Voci dell’indice stimate, da confermare: ') + voci.map(v => v.capitolo).join(' · ');
        box.replaceChildren(h('p', null, l.nome + ' · ' + p.file + ' · pagina PDF ' + p.pagina + (stampata !== null ? ' · pagina stampata ' + stampata + (aff === 'esatta' ? '' : ' (stimata)') : '')), h('p', { style: { overflowWrap: 'anywhere' } }, 'Versione: ' + (f?.versione || 'non identificata: riseleziona il PDF dal dispositivo')), h('p', null, indice));
        if (!fissa || !f || aff === 'esatta' || !l.indice?.length)
            return;
        const campo = h('input', { 'aria-label': 'Pagina stampata di questa pagina PDF', placeholder: 'es. 23 o xii', size: 6 }), esito = h('span', { role: 'status' });
        const assoluta = (f.segmentoDa || 1) - 1 + p.pagina;
        box.appendChild(h('p', null, h('label', null, 'Pagina stampata ', campo), ' ', h('button.chip', { onclick: async () => {
                const a = { stampata: campo.value.trim(), pdf: assoluta };
                if (!MappaLibro.valida(a)) {
                    esito.textContent = ' Pagina stampata non valida.';
                    return;
                }
                try {
                    await fissa(a);
                }
                catch (e) {
                    esito.textContent = ' Corrispondenza non salvata: ' + (e instanceof Error ? e.message : String(e));
                }
            } }, 'Conferma la corrispondenza'), esito));
    }
    function monta(box, attuale, valido, scegli) {
        const account = localStorage.getItem('imc-email') || '', iniziale = attuale();
        if (!iniziale)
            return;
        const firma = JSON.stringify([iniziale.pdf, iniziale.indice, iniziale.mappa]);
        const corrente = () => { const l = attuale(); return valido() && box.isConnected && account === (localStorage.getItem('imc-email') || '') && l && JSON.stringify([l.pdf, l.indice, l.mappa]) === firma ? l : undefined; };
        let giro = 0;
        const testo = h('input', { type: 'search', 'aria-label': 'Cerca nel manuale', placeholder: 'Titolo, termine o formula' });
        const affini = h('input', { type: 'checkbox', 'aria-label': 'Includi termini affini' });
        const stato = h('p.piccolo', { role: 'status', 'aria-live': 'polite' }), risultati = h('div'), indice = h('div');
        const parole = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().split(/\s+/).filter(Boolean);
        const termini = () => { const p = parole(testo.value.trim()); return affini.checked ? Locale.espandi(p) : p; };
        const trova = (s) => {
            const t = parole(s), p = termini();
            return !p.length || (affini.checked ?
                p.some(w => t.some(v => Locale.radice(v) === Locale.radice(w))) : p.every(w => t.join(' ').includes(w)));
        };
        function proponi(v) {
            if (!corrente()) {
                stato.textContent = 'Fonte o account cambiato: riapri indice e ricerca.';
                return;
            }
            scegli(v);
        }
        function elenco() {
            ++giro;
            svuota(risultati);
            svuota(indice);
            stato.textContent = '';
            const l = corrente();
            if (!l)
                return;
            const voci = (l.indice || []).map((v, i) => ({ v, i })).filter(x => trova(x.v.capitolo));
            if (!l.indice?.length)
                indice.appendChild(h('p.piccolo', null, 'Indice non disponibile: puoi cercare nel testo dei PDF locali o indicare le pagine.'));
            else if (!voci.length)
                indice.appendChild(h('p.piccolo', null, 'Nessuna voce dell’indice corrispondente.'));
            for (const { v, i } of voci) {
                const livello = MappaPagine.codiceVoce(v.capitolo).split('.').length;
                const b = h('button.btn-testo', { type: 'button', onclick: () => {
                        const l = corrente();
                        if (!l || typeof FontiStudio === 'undefined') {
                            stato.textContent = 'Fonte cambiata: riapri l’indice.';
                            return;
                        }
                        const r = FontiStudio.daIndice(l, i);
                        if (!r.intervalli.length) {
                            stato.textContent = r.motivi.join(' · ');
                            return;
                        }
                        proponi(r.intervalli);
                    } }, v.capitolo + ' · pagina stampata ' + v.pagina);
                b.style.marginInlineStart = Math.min(3, livello - 1) + 'em';
                indice.appendChild(h('div', null, b));
            }
        }
        const cerca = h('button.chip', { type: 'button', onclick: async () => {
                const l = corrente(), query = testo.value.trim();
                if (!l || !query) {
                    stato.textContent = 'Scrivi un termine da cercare.';
                    return;
                }
                const mio = ++giro;
                svuota(risultati);
                let pagine = 0, trovati = 0, vuote = 0;
                const mancanti = [];
                const frase = affini.checked || parole(query).length < 2 ? '' : parole(query).join(' ');
                const normalizza = (t) => parole(t).join(' ');
                const segmenti = l.pdf.slice().sort((a, b) => (a.segmentoDa || 1) - (b.segmentoDa || 1));
                const sovrapposti = new Map();
                const giaLetto = (f, assoluta, brano) => {
                    if (!f.segmentoDa || !segmenti.some(s => s !== f && s.segmentoDa && s.pagine && assoluta >= s.segmentoDa && assoluta < s.segmentoDa + s.pagine))
                        return false;
                    const perPagina = sovrapposti.get(assoluta) || new Map();
                    sovrapposti.set(assoluta, perPagina);
                    const chiave = brano.normalize('NFC').replace(/\s+/g, ' ').trim();
                    const origine = perPagina.get(chiave);
                    if (!origine)
                        perPagina.set(chiave, f.nome);
                    return !!origine && origine !== f.nome;
                };
                const mostra = (v, etichetta, estratto, tipo) => {
                    if (++trovati <= 50)
                        risultati.appendChild(h('div', null, h('button.btn-testo', { type: 'button', onclick: () => proponi(v) }, etichetta), tipo ? h('span.piccolo.tenue', { 'data-tipo-pdf': tipo }, ' · ' + tipo) : null, h('p.piccolo', null, estratto)));
                };
                let precedente;
                const dalTesto = [];
                stato.textContent = 'Cerco nei PDF già disponibili su questo dispositivo…';
                for (const f of segmenti) {
                    if (mio !== giro || !corrente())
                        return;
                    if (!f.id || !f.versione) {
                        mancanti.push(f.nome);
                        precedente = undefined;
                        continue;
                    }
                    try {
                        const scorri = async (N, testoDi, struttura) => {
                            for (let n = 1; n <= N; n++) {
                                if (mio !== giro || !corrente())
                                    return;
                                const t = await testoDi(n);
                                if (mio !== giro || !corrente())
                                    return;
                                pagine++;
                                if (!t.trim())
                                    vuote++;
                                const etichetta = f.nome + ' · PDF ' + n, pagina = { file: f.nome, da: n, a: n }, assoluta = (f.segmentoDa || 1) - 1 + n;
                                const brani = t.trim().split(/\n\s*\n/).filter(Boolean);
                                let elementi = [];
                                try {
                                    elementi = await struttura(n);
                                }
                                catch (e) {
                                    console.warn('Struttura PDF non leggibile', f.nome, n, e);
                                }
                                if (mio !== giro || !corrente())
                                    return;
                                const nuovi = brani.filter(b => !giaLetto(f, assoluta, b));
                                const strutturato = elementi.find(x => trova(x.testo) && !giaLetto(f, assoluta, x.testo));
                                for (const x of elementi)
                                    giaLetto(f, assoluta, x.testo);
                                const corrispondenze = brani.filter(trova);
                                const estratto = strutturato?.testo || nuovi.find(trova) || (!corrispondenze.length && nuovi.length && trova(nuovi.join(' ')) ? nuovi.join(' ') : '');
                                if (estratto)
                                    mostra([pagina], etichetta, estratto.slice(0, 240), strutturato?.tipo);
                                if (frase) {
                                    const testo = normalizza(t), p = precedente;
                                    if (n === 1 && f.segmentoDa && p && p.file !== f.nome && p.assoluta + 1 === assoluta && p.testo && testo) {
                                        const coda = (' ' + p.testo).slice(-frase.length - 1), testa = (testo + ' ').slice(0, frase.length + 1), esatta = ' ' + frase + ' ';
                                        const ponte = coda + ' ' + testa, i = ponte.indexOf(esatta);
                                        if (i >= 0 && i + 1 < coda.length && i + esatta.length - 1 > coda.length + 1) {
                                            mostra([{ file: p.file, da: p.pagina, a: p.pagina }, pagina], p.file + ' · PDF ' + p.pagina + ' → ' + etichetta, ponte.trim());
                                        }
                                    }
                                    precedente = { file: f.nome, pagina: n, assoluta, testo };
                                }
                                stato.textContent = 'Pagine cercate: ' + pagine + ' · risultati: ' + trovati;
                            }
                        };
                        let dati, salvato;
                        try {
                            dati = await PdfCache.prendi(f.id, undefined, f.versione, true);
                        }
                        catch (e) {
                            await caricaFontiDrive();
                            salvato = await FontiStudioDrive.alPosto(f, e);
                        }
                        if (salvato) {
                            const t = salvato;
                            dalTesto.push(f.nome);
                            await scorri(t.length, async (n) => t[n - 1] || '', async () => []);
                        }
                        else
                            await TestoPdf.con(dati, doc => scorri(doc.numPages, n => TestoPdf.pagina(doc, n, 'eol', f.id + '@' + f.versione), n => elementiStrutturati(doc, n)));
                    }
                    catch (e) {
                        console.warn('Ricerca PDF incompleta', e);
                        mancanti.push(f.nome);
                        precedente = undefined;
                    }
                }
                if (mio !== giro || !corrente())
                    return;
                stato.textContent = 'Ricerca terminata: ' + pagine + ' pagine · ' + trovati + ' risultati' + (trovati > 50 ? ' (mostrati i primi 50; restringi la ricerca)' : '') +
                    (mancanti.length ? ' · File non cercati: ' + mancanti.join(', ') : '') + (dalTesto.length ? ' · Cercati nel testo salvato su Drive, senza titoli e tabelle: ' + dalTesto.join(', ') : '') + (vuote ? ' · Pagine senza testo utile: ' + vuote + '; nessuna ricerca nelle immagini.' : '');
            } }, 'Cerca nei PDF locali');
        testo.oninput = elenco;
        affini.onchange = elenco;
        box.append(h('label', null, 'Cerca nel manuale', testo), h('label.piccolo', null, affini, ' Includi termini affini'), h('p.piccolo', null, 'I termini affini sono suggerimenti locali, non equivalenze scientifiche. Scegli una voce o un risultato, poi controlla e conferma le pagine. Nessun download automatico dei PDF.'), cerca, h('button.chip', { type: 'button', onclick: () => { ++giro; stato.textContent = 'Ricerca interrotta; i risultati parziali non attestano la copertura del manuale.'; } }, 'Interrompi ricerca'), stato, indice, risultati);
        elenco();
    }
    return { monta, mostraRiferimento };
})();

const Altrui = (() => {
    let idSito = null;
    function caricaIdSito() {
        if (!idSito)
            idSito = (async () => {
                const pk = new Set(), voci = new Set(), titoli = new Set();
                try {
                    const r = await fetch('studio/indice.json', { cache: 'no-cache' });
                    if (!r.ok)
                        return { pk, voci, titoli };
                    for (const f of await r.json()) {
                        const p = await fetch('studio/' + f, { cache: 'no-cache' });
                        if (!p.ok)
                            continue;
                        const c = await p.json();
                        pk.add(c.id);
                        for (const m of c.materie || [])
                            for (const ss of m.sottostep || []) {
                                voci.add(ss.k);
                                for (const mi of ss.microstep || [])
                                    for (const s of mi.schede || []) {
                                        voci.add(s.id);
                                        titoli.add(norm(s.titolo));
                                    }
                            }
                    }
                }
                catch (_) { }
                if (!pk.size)
                    idSito = null;
                return { pk, voci, titoli };
            })();
        return idSito;
    }
    async function pulisci(e) {
        const s = await caricaIdSito();
        let n = 0;
        const togli = (r) => { Stato.elimina(r.id); n++; };
        for (const r0 of Stato.esporta()) {
            const r = r0;
            if (r.deleted)
                continue;
            if (r.type === 'impostazioni' || r.type === 'categoria') {
                if (r.acc && r.acc !== e && r.type === 'impostazioni') {
                    const d0 = predefiniti()[0];
                    Stato.salva({ ...d0 }, false, d0);
                    n++;
                }
                continue;
            }
            if (r.acc && r.acc !== e) {
                togli(r);
                continue;
            }
            if (r.daSito) {
                togli(r);
                continue;
            }
            if (r.type === 'pacchetto' && r.contenuto && s.pk.has(r.contenuto.id)) {
                togli(r);
                continue;
            }
            if (['progresso', 'statq', 'modq', 'propq', 'ripasso', 'spostamento', 'notascheda'].includes(r.type)) {
                const chiave = String(r.sk || r.id || '').replace(/^(prog|rip|sp|nota|mq|pq|sq)-/, '');
                if (s.voci.has(chiave) || Array.from(s.voci).some(v => v.length > 4 && chiave.startsWith(v + '-') && /^[CBF]-/.test(v))) {
                    togli(r);
                    continue;
                }
            }
            if (r.type === 'spiegazione' && r.quiz && s.titoli.has(norm(String(r.quiz).split(' — ').pop() || ''))) {
                togli(r);
                continue;
            }
        }
        return n;
    }
    let chiesto = false;
    async function scollega(file, dir, subito = false) {
        const io = Privacy.idDispositivo();
        if (!subito) {
            const manca = await daSalvare();
            if (manca)
                return manca;
        }
        await Privacy.svuotaAccount();
        localStorage.removeItem('imc-dispositivo');
        Blocco.svuotato();
        await conferma(io, file, dir);
        Drive.logout();
        avviso('Questo dispositivo è stato scollegato dal tuo account: dati locali cancellati. Se vedi ancora un programma di studio, è quello pubblicato nel sito.', 12000);
        return '';
    }
    async function conferma(io, file, dir) {
        if (file)
            for (let n = 0; n < 3; n++) {
                if (n)
                    await new Promise(r => setTimeout(r, n * 2500));
                try {
                    const firma = await Drive.firmaDati(file), j = JSON.parse(await Drive.scaricaTesto(file)), d = (Array.isArray(j) ? j : j.records).find((r) => r.id === io);
                    if (!d)
                        return;
                    d.vuoto = new Date().toISOString();
                    d.updatedAt = Math.max(Date.now(), (d.updatedAt || 0) + 1);
                    if (await Drive.firmaDati(file) !== firma)
                        continue;
                    await Drive.carica('dati.json', dir, JSON.stringify(j), 'application/json', file);
                    return;
                }
                catch (e) {
                    console.warn('Scollegato, conferma non scritta', e);
                }
            }
    }
    async function daSalvare() {
        await Privacy.conProteggi();
        const q = await Proteggi.soloQui(), spento = imp().audioSuDrive === false;
        q.pdf = pdfDaCopiare() ? q.pdf : 0;
        const cosa = Proteggi.elenco(spento ? { ...q, audio: 0 } : q);
        if (cosa)
            return cosa;
        if (q.audio) {
            const audio = Proteggi.elenco(q);
            if (chiesto)
                return audio;
            chiesto = true;
            if (await chiedi('Dispositivo scollegato', [{ testo: 'Cancella anche l’audio', valore: 'si', pericolo: true }], 'Il tuo account è stato scollegato da qui e i dati vanno cancellati. Solo su questo dispositivo c’è: ' + audio + ', perché il caricamento su Drive è spento. Per tenerlo, annulla e riaccendilo in Altro › Dati e backup.') !== 'si')
                return audio;
        }
        return '';
    }
    async function chiediScollega(d) {
        let s = d.revocato ? 'subito' : await chiedi('Scollegare «' + d.nome + '»?', [
            { testo: 'Salva e scollega', valore: 'salva', consigliata: true, sotto: 'È tuo: manda tutto su Drive, poi cancella ed esce.' },
            { testo: 'Scollega subito', valore: 'subito', pericolo: true, sotto: 'È perso o rubato: cancella senza mandare niente.' }
        ], 'Succede alla prossima apertura dell’app su quel dispositivo, con internet.');
        if (s === 'subito' && await chiedi('Scollegare subito «' + d.nome + '»?', [{ testo: 'Scollega subito', valore: 'si', pericolo: true }], 'Si perde ciò che è stato fatto lì e non è su Drive (ultimo accesso: ' + quando(d.ultimo) + '). '
            + 'Succede solo se l’app si apre lì con internet e l’accesso Google valido: aspetta di leggere qui «cancellato», poi chiudi la sua sessione Google. Fino ad allora bloccalo con Dov’è o Trova il mio dispositivo. Se lì l’app non è aggiornata, prima manda tutto su Drive.') !== 'si')
            s = null;
        if (!s)
            return;
        d.revocato = s === 'subito' ? 'subito' : true;
        d.chiesto = new Date().toISOString();
        await Stato.salva(d);
        disegna();
    }
    const attesa = (d) => Date.now() - (Date.parse(d.chiesto || '') || d.updatedAt) > 3 * 864e5 ? ' · conferma non arrivata: puoi chiudere la sua sessione Google. I dati già lì possono esserci ancora' : ' · da scollegare: aspetto che apra l’app';
    const quando = (g) => new Date(g).toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    function dispositivi() {
        const mio = Privacy.idDispositivo();
        const lista = Stato.tutti('dispositivo').sort((a, b) => b.ultimo < a.ultimo ? -1 : 1);
        const cb = h('input', { type: 'checkbox', 'aria-label': 'Chiedi di entrare dopo 14 giorni', checked: Blocco.acceso(), onchange: () => void Blocco.accendi(cb.checked) });
        const blocco = h('div', { 'data-blocco': '' }, h('div.widget-riga', null, h('span.nome', null, 'Chiedi di entrare dopo 14 giorni'), h('label.interruttore', null, cb, h('span'))), h('div.tenue.piccolo', null, 'Se per 14 giorni non riesce un accesso a Google, l’app nasconde i dati finché non entri. Non cancella niente. Vale per tutti i tuoi dispositivi. Senza internet resti fuori anche tu. È una barriera, non una cifratura: chi è esperto può aggirarla, e se la sessione Google è aperta si entra.'));
        return scheda('Dispositivi riconosciuti', h('div.tenue.piccolo', null, 'Vedono i tuoi dati solo i dispositivi con il tuo account Google. Uno scollegato, alla prossima apertura, cancella i dati ed esce.'), ...lista.map(d => h('div.cq-fonte', null, h('span', null, d.id === mio ? '📍' : d.revocato ? '⛔' : '📱'), h('span', null, h('b', null, d.nome + (d.id === mio ? ' (questo)' : '')), h('span.tenue.piccolo', null, ' · ultimo accesso ' + quando(d.ultimo) + (d.vuoto ? ' · cancellato il ' + quando(d.vuoto) : d.revocato ? attesa(d) : '')), d.id !== mio && d.revocato !== 'subito' && !d.vuoto ? h('div', null, h('button.btn-testo', { 'data-scollega': '', onclick: () => void chiediScollega(d) }, d.revocato ? 'Scollega subito' : 'Scollega questo dispositivo')) : null))), blocco);
    }
    return { pulisci, scollega, dispositivi };
})();
