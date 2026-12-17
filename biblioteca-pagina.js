"use strict";
const BibliotecaPagina = (() => {
    const S = { vista: 'tutti', cerca: '', libro: '', tab: 'panoramica', scelti: new Set(), file: new Set(), seleziona: false, subito: '',
        msg: null };
    let radice = null;
    const norm = (s) => String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const assenti = new Set(), altrove = (p) => !!p.id && assenti.has(p.id);
    const locale = (p) => !!p.id && p.id.startsWith('locale-') && !assenti.has(p.id), suDrive = (p) => !!p.id && !p.id.startsWith('locale-');
    const attivi = () => Biblioteca.libri().filter(l => !l.deleted && (l.pdf || []).length > 0);
    const cartellaDi = (l) => String(l.cartella || '').trim() || nomeMateria(l.materia);
    const pagine = (l) => l.pdf.reduce((s, p) => s + (p.pagine || 0), 0);
    const plur = (n, uno, piu) => n + ' ' + (n === 1 ? uno : piu);
    function dove(l) {
        const loc = l.pdf.some(locale), drv = l.pdf.some(suDrive);
        return loc && drv ? 'Su questo dispositivo + Drive' : loc ? 'Su questo dispositivo' : drv ? 'Su Drive' : l.pdf.some(altrove) ? 'Su un altro dispositivo' : 'Solo metadati';
    }
    const sotto = (l) => [l.pdf.length + ' PDF', pagine(l) ? pagine(l) + ' pagine' : '', dove(l)].filter(Boolean).join(' · ');
    const conCestino = () => Biblioteca.libri().filter(l => !l.deleted && (l.pdfCestino || []).length > 0);
    const vecchi = () => Array.from(Stato.rec.values()).filter(r => r.type === 'libro' && r.deleted);
    function voci() {
        const a = attivi(), cart = Array.from(new Set(a.map(cartellaDi))).sort((x, y) => x.localeCompare(y, 'it'));
        const n = conCestino().reduce((s, l) => s + l.pdfCestino.length, 0) + vecchi().length;
        return [['tutti', 'Tutti i materiali', a.length], ['recenti', 'Recenti', null], ['preferiti', 'Preferiti', a.filter(l => l.preferito).length],
            ['dispositivo', 'Su questo dispositivo', a.filter(l => l.pdf.some(locale)).length], ['drive', 'Su Drive', a.filter(l => l.pdf.some(suDrive)).length],
            ...(cart.length ? ['Cartelle'] : []), ...cart.map(c => ['c:' + c, c, a.filter(l => cartellaDi(l) === c).length]),
            ['cestino', 'Nel cestino', n]];
    }
    const titoloVista = () => { const v = voci().find(x => typeof x !== 'string' && x[0] === S.vista); return v ? v[1] : 'Tutti i materiali'; };
    function filtra() {
        const v = S.vista, parole = norm(S.cerca).split(/\s+/).filter(Boolean);
        let ls = attivi().filter(l => parole.every(w => norm([l.nome, cartellaDi(l), nomeMateria(l.materia), l.materia, ...l.pdf.map(p => p.nome), ...(l.indice || []).map(x => x.capitolo)].join(' ')).includes(w)));
        if (v === 'preferiti')
            ls = ls.filter(l => l.preferito);
        else if (v === 'dispositivo')
            ls = ls.filter(l => l.pdf.some(locale));
        else if (v === 'drive')
            ls = ls.filter(l => l.pdf.some(suDrive));
        else if (v.startsWith('c:'))
            ls = ls.filter(l => cartellaDi(l) === v.slice(2));
        if (v === 'recenti')
            return ls.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 12);
        return ls.sort((a, b) => a.nome.localeCompare(b.nome, 'it'));
    }
    const ridisegna = () => { if (radice && radice.isConnected)
        disegna(); };
    const avvisa = (t, annulla) => { S.msg = { t, annulla }; ridisegna(); };
    async function cestina(perLibro, descr) {
        for (const [lid, ids] of perLibro) {
            const l = Stato.prendi(lid);
            if (l)
                await Stato.salva(BibliotecaUI.cestinaPdf(l, ids, Date.now()));
        }
        avvisa(descr + ' nel cestino. Si possono ripristinare; i file su Drive non si toccano.', async () => {
            for (const [lid, ids] of perLibro) {
                let l = Stato.prendi(lid);
                if (!l)
                    continue;
                ids.forEach(id => { l = BibliotecaUI.ripristinaPdf(l, id); });
                await Stato.salva(l);
            }
            avvisa('Ripristinati.');
        });
    }
    async function cestinaLibri(ids = Array.from(S.scelti)) {
        const m = new Map();
        let n = 0;
        for (const id of ids) {
            const l = Stato.prendi(id);
            if (l) {
                const f = l.pdf.filter(p => p.id).map(p => p.id);
                n += f.length;
                m.set(id, new Set(f));
            }
        }
        fine();
        await cestina(m, plur(m.size, 'libro', 'libri') + ' (' + plur(n, 'PDF', 'PDF') + ')');
    }
    async function spostaLibri() {
        const ids = Array.from(S.scelti), dove = await chiedi('Cartella per ' + plur(ids.length, 'libro', 'libri'), [{ testo: 'Sposta', valore: '' }], 'Vuoto = cartella della materia.', S.vista.startsWith('c:') ? S.vista.slice(2) : '');
        if (dove === null)
            return;
        for (const id of ids) {
            const l = Stato.prendi(id);
            if (!l)
                continue;
            const n = { ...l };
            if (dove.trim())
                n.cartella = dove.trim();
            else
                delete n.cartella;
            await Stato.salva(n);
        }
        fine();
        avvisa(plur(ids.length, 'libro spostato', 'libri spostati') + (dove.trim() ? ' in «' + dove.trim() + '»' : ' nella cartella della materia') + '.');
    }
    const btn = (t, fn, eti) => h('button.btn.neutro', { type: 'button', 'aria-label': eti || null, onclick: () => { Promise.resolve(fn()).catch((e) => avvisa('Errore: ' + (e && e.message || e))); } }, t);
    function aggiungi() {
        const m = BibliotecaUI.moduloAggiungi('', S.vista.startsWith('c:') ? S.vista.slice(2) : '', (_, t) => { m.stato.textContent = t; });
        foglio({ titolo: 'Aggiungi materiali', etichettaSalva: 'Fatto', senzaBozza: true, salva: () => undefined, corpo: h('div.modulo', null, m.el) });
    }
    function rigaLibro(l) {
        const c = h('input', { type: 'checkbox', 'aria-label': 'Seleziona il libro ' + l.nome, checked: S.scelti.has(l.id),
            onchange: () => { if (c.checked)
                S.scelti.add(l.id);
            else
                S.scelti.delete(l.id); ridisegna(); } });
        return h('div.bib-riga' + (S.libro === l.id ? '.attivo' : ''), null, selezione() ? c : null, lungo(h('button.bib-apri', { type: 'button', onclick: () => apri(l, 'panoramica') }, h('span.bib-icona', { 'aria-hidden': 'true' }, 'PDF'), h('span.bib-testo', null, h('span.bib-tit', null, (l.preferito ? '★ ' : '') + l.nome), h('span.bib-sotto', null, cartellaDi(l) + ' · ' + sotto(l) + BibliotecaUI.capitolo(l, S.cerca)))), () => [l.pdf[0] ? { t: 'Leggi', ic: 'documento', f: () => leggi(l, l.pdf[0]) } : null, { t: 'Indice', ic: 'libri', f: () => apri(l, 'indice') },
            { t: 'Seleziona', ic: 'spunta', f: () => { S.seleziona = true; S.scelti.add(l.id); ridisegna(); } },
            { t: l.preferito ? 'Togli dai preferiti' : 'Aggiungi ai preferiti', ic: 'stella', f: () => void Stato.salva({ ...l, preferito: !l.preferito }).then(ridisegna) },
            IN_ARTEFATTO || !l.pdf.some(p => p.id) ? null : { t: 'Prepara per Claude', ic: 'nuvola', f: () => { S.subito = l.id; apri(l, 'panoramica'); } },
            { t: 'Nel cestino…', ic: 'cestino', pericolo: true, f: () => void chiedi('Spostare nel cestino?', [{ testo: 'Nel cestino', valore: '1', pericolo: true }], l.nome).then(s => { if (s)
                    void cestinaLibri([l.id]); }) }], l.nome));
    }
    const selezione = () => S.seleziona || S.scelti.size > 0, fine = () => { S.scelti.clear(); S.seleziona = false; };
    function apri(l, tab) { S.libro = l.id; S.tab = tab; S.file.clear(); S.msg = null; ridisegna(); }
    const scegli = (k) => { S.vista = k; S.libro = ''; fine(); S.msg = null; ridisegna(); };
    function menuViste() {
        const b = tendina(titoloVista() + ' ▾', () => voci().filter(v => typeof v !== 'string').map(v => {
            const [k, t, n] = v;
            return { testo: (k.startsWith('c:') ? '📁 ' : '') + t + (n != null ? ' · ' + n : ''), attiva: S.vista === k, azione: () => scegli(k) };
        }), 'Vista: ' + titoloVista() + '. Cambia vista');
        b.classList.add('bv-viste');
        return b;
    }
    function centro() {
        if (S.vista === 'cestino')
            return cestino();
        const ls = filtra(), n = S.scelti.size;
        const sel = n ? h('div.bib-sel', { role: 'region', 'aria-label': 'Libri selezionati' }, h('b', null, plur(n, 'libro selezionato', 'libri selezionati')), btn('Sposta ' + plur(n, 'libro', 'libri'), spostaLibri), btn('Nel cestino', cestinaLibri, 'Metti nel cestino ' + plur(n, 'libro', 'libri')), btn('Deseleziona', () => { fine(); ridisegna(); })) : null;
        return h('section.bib-centro', { 'aria-label': titoloVista() }, h('div.bib-intesta', null, h('h2', null, menuViste()), h('span.tenue.piccolo', null, plur(ls.length, 'libro', 'libri'), ls.length ? ' · ' : null, ls.length ? h('button.btn-testo', { type: 'button', 'aria-pressed': String(selezione()), onclick: () => { if (selezione())
                fine();
            else
                S.seleziona = true; ridisegna(); } }, selezione() ? 'Fine' : 'Seleziona') : null)), ls.length ? h('div.bib-lista', null, ls.map(rigaLibro)) : S.cerca ? vuoto('Nessun materiale trovato per «' + S.cerca + '».') : attivi().length ? vuoto('Nessun libro in questa vista.') : vuoto('Tocca «＋ Aggiungi» per i PDF dal dispositivo o da Drive.', 'Biblioteca vuota'), sel);
    }
    function cestino() {
        const v = vecchi(), cl = conCestino();
        const elimina = (l, p) => BibliotecaUI.eliminaPerSempre(l, p, t => { S.msg = { t }; }).then(() => ridisegna());
        return h('section.bib-centro', { 'aria-label': 'Nel cestino' }, h('div.bib-intesta', null, h('h2', null, 'Nel cestino')), h('p.tenue.piccolo', null, 'Ripristina rimette il file nel suo libro; «Elimina per sempre» è bloccato se serve a un passo, un piano o un quiz.'), !v.length && !cl.length ? h('div.vuoto', null, 'Il cestino è vuoto.') : null, v.map(l => h('div.bib-file', null, h('span.bib-testo', null, h('span.bib-tit', null, '📚 ' + l.nome), h('span.bib-sotto', null, 'Libro intero')), btn('Ripristina', async () => { const n = { ...l }; delete n.deleted; await Stato.salva(n); }, 'Ripristina il libro ' + l.nome))), cl.map(l => h('div.bib-gruppo-file', null, h('div.bib-intesta', null, h('b', null, l.nome), l.pdfCestino.length > 1 ? btn('Ripristina tutto', async () => { let x = l; for (const p of l.pdfCestino)
            x = BibliotecaUI.ripristinaPdf(x, p.id); await Stato.salva(x); }, 'Ripristina tutto ' + l.nome) : null), l.pdfCestino.map(p => h('div.bib-file', null, h('span.bib-testo', null, h('span.bib-tit', null, '📄 ' + p.nome), h('span.bib-sotto', null, 'Nel cestino dal ' + new Date(p.via).toLocaleDateString('it') + ' · ' + (locale(p) ? 'su questo dispositivo' : 'su Drive'))), btn('Ripristina', () => Stato.salva(BibliotecaUI.ripristinaPdf(l, p.id)), 'Ripristina ' + p.nome), btn('Elimina per sempre', () => elimina(l, p), 'Elimina per sempre ' + p.nome))))));
    }
    const scheda = (t, ...c) => h('div.bib-scheda', null, h('b', null, t), ...c);
    function studioDelLibro(l, piani) {
        const p = piani[piani.length - 1];
        return scheda('Studio', h('span', null, piani.length ? 'Piano: ' + p.titolo + (piani.length > 1 ? ' (e altri ' + (piani.length - 1) + ')' : '') : 'Nessun piano usa ancora questo libro.'), h('div.bib-azioni', null, p ? tastoGiornata(p.id, { 'data-bib': 'prepara' }) : null, h('button.btn' + (p ? '.neutro' : ''), { type: 'button', 'data-bib': 'piano', onclick: () => PianiAI.apri(l.id) }, p ? 'Crea un altro piano' : 'Crea piano'), (l.indice || []).length ? lungo(h('button.btn.neutro', { type: 'button', 'data-bib': 'mappa', onclick: () => apriMappaLibro(l.id) }, icona('mappa', 18), 'Mappa del libro'), () => [{ t: 'Apri la mappa del libro', ic: 'mappa', f: () => apriMappaLibro(l.id) },
            { t: 'Ricostruisci a memoria', ic: 'matita', sotto: 'I concetti sbagliati vanno nel ripasso', f: () => apriMappaLibro(l.id, true) },
            { t: 'Mappa dai concetti dei quiz', ic: 'quiz', sotto: 'Già colorata: rosso = da studiare', f: () => apriMappaConcetti(l.id) },
            { t: 'Nuova mappa vuota sul libro', ic: 'piu', f: () => apriMappa(undefined, { titolo: l.nome, libro: l.id }) }], 'Mappa del libro') : null));
    }
    const conMappa = () => conMappaConcetti();
    let padPronta = false;
    const padDi = (l) => {
        if (padPronta && typeof MappaConcetti !== 'undefined')
            return MappaConcetti.padronanza(l);
        if (!padPronta) {
            padPronta = true;
            void conMappa().then(ridisegna, () => undefined);
        }
        return null;
    };
    const conSospese = (l, f) => void caricaFontiStudio()
        .then(async () => { const r = Stato.prendi(l.id); if (r && r.sospesa) {
        await Stato.salva(f(r));
        ridisegna();
    } }, () => avviso('Non disponibile: controlla la connessione.'));
    function sospese(l) {
        const n = l.sospesa ? l.sospesa.ancore.length : 0;
        return n ? scheda('Pagine sospese', h('span', null, plur(n, 'pagina confermata', 'pagine confermate') + ' a mano sulla versione precedente del PDF ' + (n === 1 ? 'è sospesa: riprendila' : 'sono sospese: riprendile') + ' se la numerazione non è cambiata.'), h('div.bib-azioni', null, h('button.btn.neutro', { type: 'button', onclick: () => conSospese(l, r => MappaLibro.riprendi(r)) }, 'Riprendi'), h('button.btn.pericolo', { type: 'button', onclick: () => void chiedi('Scartare le pagine sospese?', [{ testo: 'Scarta', valore: '1', pericolo: true }], 'Le pagine della versione nuova restano quelle misurate.').then(x => { if (x)
                conSospese(l, r => MappaLibro.scarta(r)); }) }, 'Scarta'))) : null;
    }
    function claude(l) {
        if (!l.pdf.some(p => p.id))
            return null;
        const st = h('span', { role: 'status', 'data-stato-claude': '' }, 'Controllo…'), cp = () => caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined');
        const b = IN_ARTEFATTO ? null : h('button.btn.neutro', { type: 'button', 'data-prepara-claude': '', onclick: async () => {
                if (serveGoogle())
                    return;
                b.disabled = true;
                try {
                    await cp();
                    await CopiaPdf.preparaLibro(l, s => { st.textContent = s; });
                    st.textContent = '✓ Pronto per Claude';
                    avviso('«' + l.nome + '» è pronto per Claude.');
                }
                catch (e) {
                    st.textContent = 'Non preparato: ' + (e instanceof Error ? e.message : e);
                }
                finally {
                    b.disabled = false;
                }
            } }, 'Prepara per Claude');
        if (b && S.subito === l.id) {
            S.subito = '';
            queueMicrotask(() => b.click());
        }
        void cp().then(() => CopiaPdf.pronto(l)).then(ok => {
            if (st.textContent === 'Controllo…')
                st.textContent = ok ? '✓ Pronto per Claude'
                    : IN_ARTEFATTO ? 'Non ancora: nella PWA apri questo libro e tocca «Prepara per Claude».' : 'Da preparare: in Claude i PDF oltre 10 MB si leggono solo così.';
        }, () => { st.textContent = 'Stato non disponibile.'; });
        return scheda('Claude', st, b);
    }
    function panoramica(l) {
        const u = BibliotecaUI.usiLibro(l), prec = l.pdf.reduce((s, p) => s + (p.precedenti || []).length, 0);
        return h('div.bib-schede', null, indiceVecchio(l) ? scheda('Da ricontrollare', h('span', null, AVVISO_VERSIONE), h('button.btn-testo', { type: 'button', onclick: () => { S.tab = 'indice'; ridisegna(); } }, 'Vai all’indice')) : null, sospese(l), claude(l), studioDelLibro(l, u.piani), scheda('Cartella', h('span', null, cartellaDi(l))), scheda('Disponibilità', h('span', null, dove(l)), h('span.bib-sotto', null, l.pdf.filter(locale).length + ' file sul dispositivo · ' + l.pdf.filter(suDrive).length + ' file su Drive' + (l.pdf.some(p => !p.id) ? ' · ' + plur(l.pdf.filter(p => !p.id).length, 'file non salvato', 'file non salvati') : ''))), scheda('Versione', ...l.pdf.map(p => h('span.bib-sotto', null, p.nome + ' · ' + (locale(p) ? 'copia su questo dispositivo' : altrove(p) ? 'su un altro dispositivo' : p.driveModificato ? 'su Drive dal ' + new Date(p.driveModificato).toLocaleDateString('it') : 'su Drive'))), prec ? h('span.bib-sotto', null, plur(prec, 'versione precedente conservata', 'versioni precedenti conservate')) : null, h('details.bib-sotto', null, h('summary', null, 'Dettagli tecnici'), l.id, ...l.pdf.map(p => p.versione ? ' · ' + p.nome + ' ' + p.versione.slice(0, 8) : ''))), scheda('Usato da', h('span', null, u.passi.length || u.elementi.length ? [u.passi.length ? plur(u.passi.length, 'passo', 'passi') + ' del percorso' : '', u.elementi.length ? plur(u.elementi.length, 'elemento salvato', 'elementi salvati') : ''].filter(Boolean).join(' · ') : 'Ancora nessuno strumento'), u.passi.length || u.elementi.length ? h('button.btn-testo', { type: 'button', onclick: () => { S.tab = 'collegamenti'; ridisegna(); } }, 'Vedi i collegamenti') : null));
    }
    const leggi = (l, p, n) => void caricaFontiStudio().then(() => caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')).then(() => Lettore.apri(l, p, n), () => avviso('Lettore non disponibile: controlla la connessione.'));
    const apriA = (l, pag) => apriLibroA(l, pag);
    function fileParti(l) {
        const n = Array.from(S.file).filter(id => l.pdf.some(p => p.id === id)).length;
        return h('div.bib-lista', null, h('p.tenue.piccolo', null, 'Qui le azioni valgono per i singoli file: gli altri PDF del libro restano dove sono.'), l.pdf.map((p, i) => {
            const c = h('input', { type: 'checkbox', 'aria-label': 'PDF ' + p.nome, disabled: !p.id, checked: !!p.id && S.file.has(p.id),
                onchange: () => { if (c.checked)
                    S.file.add(p.id);
                else
                    S.file.delete(p.id); ridisegna(); } });
            const stato = h('span.bib-sotto', null, [p.pagine ? p.pagine + ' pagine' : '', p.segmentoDa ? 'parte ' + (i + 1) + ' dal p. ' + p.segmentoDa : '', locale(p) ? 'Su questo dispositivo · impronta ' + (p.versione || '').slice(0, 8) : altrove(p) ? 'Su un altro dispositivo' : 'Su Drive',
                (p.precedenti || []).length ? plur(p.precedenti.length, 'versione precedente', 'versioni precedenti') : ''].filter(Boolean).join(' · '));
            if (locale(p))
                void PdfCache.presente(p.id + '@' + p.versione).then(ok => { if (!ok)
                    stato.textContent += ' · ⚠ non più in cache: aggiungilo di nuovo'; });
            return h('label.bib-file', null, c, h('span.bib-icona', { 'aria-hidden': 'true' }, 'PDF'), h('span.bib-testo', null, h('span.bib-tit', null, p.nome), stato), p.id ? h('button.btn.neutro.bib-leggi', { type: 'button', 'aria-label': 'Leggi ' + p.nome, onclick: (e) => { e.preventDefault(); leggi(l, p); } }, 'Leggi') : null);
        }), n ? h('div.bib-sel', { role: 'region', 'aria-label': 'File selezionati' }, h('b', null, plur(n, 'file selezionato', 'file selezionati')), btn('🗑 Nel cestino', async () => { const ids = new Set(Array.from(S.file).filter(id => l.pdf.some(p => p.id === id))); S.file.clear(); await cestina(new Map([[l.id, ids]]), ids.size + ' file' + ' di «' + l.nome + '»'); }, 'Metti nel cestino ' + n + ' file')) : null, (l.pdfCestino || []).length ? h('p.tenue.piccolo', null, plur(l.pdfCestino.length, 'file di questo libro è', 'file di questo libro sono') + ' nel cestino.', ' ', h('button.btn-testo', { type: 'button', onclick: () => { S.vista = 'cestino'; S.libro = ''; ridisegna(); } }, 'Apri il cestino')) : null);
    }
    let estraendo = false;
    async function estrai(l, b) {
        if (estraendo) {
            avviso('Sto già estraendo un indice: aspetta o tocca «Interrompi».');
            return;
        }
        const prima = l.indice;
        estraendo = true;
        b.disabled = true;
        b.setAttribute('aria-busy', 'true');
        b.textContent = 'Estraggo…';
        let v = [], fermo = false, errore = '';
        const testo = (t) => 'Estraggo l’indice di «' + l.nome + '»: ' + t;
        S.msg = { t: testo('apro il PDF…'), ferma: () => { fermo = true; const m = document.querySelector('.bib-msg span'); if (m)
                m.textContent = 'Mi fermo dopo questa pagina…'; } };
        ridisegna();
        const ctl = { fermo: () => fermo, passo: (t) => { const m = document.querySelector('.bib-msg span'); if (m && !fermo)
                m.textContent = testo(t); } };
        try {
            v = await Biblioteca.estraiIndice(l, ctl);
        }
        catch (e) {
            if (!fermo) {
                console.warn('[biblioteca] indice', e);
                errore = e instanceof Error ? e.message : String(e);
            }
        }
        finally {
            estraendo = false;
        }
        if (fermo) {
            S.msg = { t: 'Estrazione interrotta: l’indice di prima non è cambiato.' };
            ridisegna();
            return;
        }
        const c = v.length ? IndiceArgomenti.controlla(v) : null, dubbi = c ? c.dubbie.size + c.doppie.size + c.mancanti.length : 0;
        S.msg = v.length ? { t: 'Indice estratto: ' + plur(v.length, 'argomento', 'argomenti') + ' salvati sul libro.' + (dubbi ? ' Restano voci con ⚠: tocca «Ripara errori» per sistemarle.' : ''), annulla: prima && prima.length ? async () => { const q = Stato.prendi(l.id); if (q)
                await Stato.salva({ ...q, indice: prima }); S.msg = null; ridisegna(); } : undefined }
            : errore ? { t: (navigator.onLine === false ? 'Sei offline: ' : '') + 'non sono riuscito a leggere il PDF (' + errore + '). L’indice di prima non è cambiato: riprova.' }
                : { t: 'Non ho trovato un indice con i numeri di pagina nelle prime e nelle ultime pagine del PDF.' };
        ridisegna();
    }
    async function correggi(l, i) {
        const prima = l.indice || [], x = prima[i];
        if (!x)
            return;
        const r = await chiedi('Pagina di «' + x.capitolo + '»', [{ testo: 'Salva', valore: '' }], 'Il numero stampato sul libro, come nell’indice (es. 35 o xii).', String(x.pagina));
        if (r == null)
            return;
        const t = r.trim(), e = IndiceArgomenti.controllaPagina(prima, i, t);
        if (e)
            return avviso(e);
        const nuovo = prima.slice();
        nuovo[i] = { ...x, pagina: /^\d+$/.test(t) ? +t : t };
        await Stato.salva({ ...(Stato.prendi(l.id) || l), indice: nuovo });
        avvisa('«' + x.capitolo + '» ora comincia a p. ' + t + '.', async () => { const q = Stato.prendi(l.id); if (q)
            await Stato.salva({ ...q, indice: prima }); S.msg = null; ridisegna(); });
    }
    const ripara = (l) => void caricaChunk('diagnosi-indice.js', () => typeof DiagnosiIndice !== 'undefined').then(() => DiagnosiIndice.apri(l, (prima, n) => avvisa('Indice riparato: ' + plur(n, 'correzione applicata', 'correzioni applicate') + '.', async () => { const q = Stato.prendi(l.id); if (q)
        await Stato.salva({ ...q, indice: prima }); S.msg = null; ridisegna(); })), () => avviso('Riparazione non disponibile: controlla la connessione.'));
    const IX = { l: '', cerca: '', solo: false, corr: false };
    function indice(l) {
        const v = l.indice || [], c = IndiceArgomenti.controlla(v), fonti = { auto: 'calcolata in automatico', mano: 'scritta a mano', indice: 'dall’indice del libro', nessuna: 'nessuna' };
        const pdf = l.pdf.some(p => p.id), vecchio = IndiceArgomenti.vecchio(v), dubbi = c.dubbie.size + c.doppie.size, errori = dubbi + c.mancanti.length, vedi = dubbi + c.lunghe.size;
        if (IX.l !== l.id)
            Object.assign(IX, { l: l.id, cerca: '', solo: false, corr: false });
        if (!vedi)
            IX.solo = false;
        const pad = v.length ? padDi(l) : null;
        const pp = (i) => { const a = IndiceArgomenti.fine(v, i); return String(a) === String(v[i].pagina) ? 'p. ' + a : 'pp. ' + v[i].pagina + '–' + a; };
        const lista = () => {
            const parole = norm(IX.cerca).split(/\s+/).filter(Boolean), righe = v.map((x, i) => i).filter(i => (!IX.solo || c.dubbie.has(i) || c.doppie.has(i) || c.lunghe.has(i)) && parole.every(w => norm(v[i].capitolo).includes(w)));
            return righe.length ? h('ol.bib-indice', null, righe.map(i => {
                const d = c.dubbie.has(i) || c.doppie.has(i), lg = c.lunghe.has(i);
                return h('li' + (d || lg ? '.bib-dubbio' : ''), null, lungo(h('button.bib-arg', { type: 'button', title: d ? 'Pagina fuori ordine: tocca per correggerla' : IX.corr ? 'Correggi la pagina' : lg ? 'Argomento molto lungo: controlla che nell’indice non manchi la voce dopo' : 'Apri nel lettore',
                    onclick: () => { if (d || IX.corr) {
                        IX.corr = false;
                        void correggi(l, i);
                    }
                    else
                        apriA(l, v[i].pagina); } }, h('span', null, pad && MappaConcetti.segno(pad.get(i)), v[i].capitolo), h('span.tenue', null, pp(i) + (d ? c.doppie.has(i) ? ' ⚠ ripetuto' : ' ⚠ fuori ordine' : lg ? ' ⚠ ' + c.quante[i] + ' pagine' : ''))), () => MenuLungo.argomento(l, i, () => apriA(l, v[i].pagina), () => void correggi(l, i)), v[i].capitolo), h('button.btn-testo.bib-quiz', { type: 'button', 'aria-label': 'Quiz su ' + v[i].capitolo, onclick: () => void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.daVoce(l, i)) }, 'Quiz'));
            })) : h('div.vuoto', null, 'Nessun argomento trovato.');
        };
        let el = lista();
        const menu = tendina('⋯', () => [
            vedi ? { testo: IX.solo ? 'Mostra tutti gli argomenti' : 'Solo da controllare (' + vedi + ')', attiva: IX.solo, azione: () => { IX.solo = !IX.solo; ridisegna(); } } : null,
            { testo: 'Correggi una pagina', attiva: IX.corr, azione: () => { IX.corr = !IX.corr; avviso(IX.corr ? 'Tocca l’argomento da correggere.' : 'Correzione annullata.'); } },
            pdf ? { testo: 'Estrai di nuovo', azione: () => { const b = menu; void estrai(l, b); } } : null
        ], 'Azioni dell’indice');
        menu.classList.add('bib-indice-menu');
        const cerca = v.length > 20 ? h('input.bib-cerca.bib-indice-cerca', { type: 'search', value: IX.cerca, placeholder: 'Cerca argomento', 'aria-label': 'Cerca argomento', oninput: () => { IX.cerca = cerca.value; const n = lista(); el.replaceWith(n); el = n; } }) : null;
        return h('div.bib-lista', null, indiceVecchio(l) ? h('p.piccolo', { role: 'status' }, AVVISO_VERSIONE) : null, h('p.tenue.piccolo', null, 'Corrispondenza delle pagine: ' + (l.mappa ? fonti[l.fonte] || l.fonte : 'non ancora calcolata (si crea all’estrazione, se il PDF ha i numeri di pagina, o al primo piano)') + (l.ancore && l.ancore.length ? ' · ' + plur(l.ancore.length, 'pagina di riferimento', 'pagine di riferimento') : '') + '.'), h('div.bib-intesta', null, h('span.tenue.piccolo', null, v.length ? plur(v.length, 'argomento', 'argomenti') + ': tocca per aprirlo nel lettore.' : 'Estrai l’indice una volta: poi quiz, piani e lettore lo usano senza ricaricare il PDF.'), v.length ? menu : h('button.btn.bib-estrai', { type: 'button', disabled: !pdf || undefined, onclick: (e) => void estrai(l, e.currentTarget) }, 'Estrai indice')), vecchio && pdf ? h('p.bib-dubbio.piccolo', null, '⚠ Questo indice ha ancora le voci dei capitoli. ', h('button.btn-testo', { type: 'button', onclick: (e) => void estrai(l, e.currentTarget) }, 'Estrai di nuovo'), ' per tenere solo gli argomenti.') : null, errori ? h('div.bib-dubbio.bib-errori', null, h('span.piccolo', null, '⚠ ' + plur(errori, 'errore', 'errori') + ' nell’indice' + (c.mancanti.length ? ' (manca ' + c.mancanti.slice(0, 3).join(', ') + (c.mancanti.length > 3 ? '…' : '') + ')' : '') + '.'), pdf ? h('button.btn.bib-ripara', { type: 'button', onclick: () => ripara(l) }, 'Ripara errori') : null) : null, cerca, v.length ? el : h('div.vuoto', null, 'Indice non ancora estratto.'));
    }
    function dettaglio(l) {
        const tabs = [['panoramica', 'Panoramica'], ['file', 'File'], ['indice', 'Indice'], ['collegamenti', 'Usato da']];
        return h('section.bib-dettaglio', { 'aria-label': 'Dettaglio di ' + l.nome }, h('button.btn-testo.bib-indietro', { type: 'button', onclick: () => { S.libro = ''; ridisegna(); } }, '← ' + titoloVista()), h('div.bib-testa', null, h('span.bib-badge', null, 'Libro'), h('div', null, h('h2', null, l.nome), h('span.bib-sotto', null, [nomeMateria(l.materia), l.pdf.length + ' file', pagine(l) ? pagine(l) + ' pagine' : ''].filter(Boolean).join(' · '))), h('button.btn-ico', { type: 'button', 'aria-label': l.preferito ? 'Togli dai preferiti' : 'Aggiungi ai preferiti', 'aria-pressed': String(!!l.preferito), onclick: () => void Stato.salva({ ...l, preferito: !l.preferito }) }, l.preferito ? '★' : '☆')), h('div.segmenti', { role: 'tablist', 'aria-label': 'Sezioni del libro' }, tabs.map(([k, t]) => h('button' + (S.tab === k ? '.attivo' : ''), { type: 'button', role: 'tab', 'aria-selected': String(S.tab === k), onclick: () => { S.tab = k; ridisegna(); } }, t))), S.tab === 'file' ? fileParti(l) : S.tab === 'indice' ? indice(l) : S.tab === 'collegamenti' ? BibliotecaUI.collegamenti(l) : panoramica(l));
    }
    function disegna() {
        const el = radice, l = S.libro ? Stato.prendi(S.libro) : undefined;
        if (l && (l.deleted || !l.pdf.length))
            S.libro = '';
        for (const id of Array.from(S.scelti))
            if (!attivi().some(x => x.id === id))
                S.scelti.delete(id);
        svuota(el);
        el.classList.add('bib', 'bv');
        el.classList.toggle('con-dettaglio', !!S.libro);
        const cerca = h('input.bib-cerca', { type: 'search', value: S.cerca, placeholder: 'Cerca…', 'aria-label': 'Cerca nella Biblioteca: titolo, cartella, argomento o file',
            oninput: () => { S.cerca = cerca.value; const c = el.querySelector('.bib-centro'); if (c)
                c.replaceWith(centro()); } });
        const msg = S.msg ? h('div.bib-msg', { role: 'status' }, h('span', null, S.msg.t), S.msg.annulla ? btn('↶ Annulla', S.msg.annulla) : null, S.msg.ferma ? h('button.btn.neutro', { type: 'button', onclick: S.msg.ferma }, 'Interrompi') : null, h('button.btn-testo', { type: 'button', 'aria-label': 'Chiudi il messaggio', onclick: () => { S.msg = null; ridisegna(); } }, '✕')) : null;
        const libro = S.libro ? Stato.prendi(S.libro) : undefined;
        const d = libro ? dettaglio(libro) : null;
        if (d && msg)
            d.insertBefore(msg, d.children[1]);
        el.append(h('div.bib-colonna', null, h('div.bib-barra', null, cerca, h('button.btn', { type: 'button', onclick: aggiungi }, '＋ Aggiungi')), d ? null : msg, centro()), d || '');
    }
    function monta(el) {
        radice = el;
        disegna();
        const qui = attivi().flatMap(l => l.pdf).filter(p => p.id?.startsWith('locale-') && !assenti.has(p.id));
        void Promise.all(qui.map(p => PdfCache.presente(p.id + '@' + p.versione).then(ok => ok || assenti.add(p.id)))).then(() => { if (assenti.size && radice === el)
            disegna(); });
    }
    return { monta, filtra, stato: S };
})();
