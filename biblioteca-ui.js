"use strict";
const BibliotecaUI = (() => {
    const { idLibro, unisci, elenco, libri, pdfDi } = Biblioteca;
    function cestinaPdf(l, ids, quando) {
        const via = l.pdf.filter(p => p.id && ids.has(p.id));
        return via.length ? { ...l, pdf: l.pdf.filter(p => !via.includes(p)), pdfCestino: [...(l.pdfCestino || []), ...via.map(p => ({ ...p, via: quando, pos: l.pdf.indexOf(p) }))] } : l;
    }
    function ripristinaPdf(l, id) {
        const c = (l.pdfCestino || []).find(p => p.id === id);
        if (!c)
            return l;
        const { via: _via, pos, ...p } = c, resto = l.pdf.filter(x => x.nome !== p.nome);
        resto.splice(Math.min(pos ?? resto.length, resto.length), 0, p);
        return { ...l, pdf: resto, pdfCestino: (l.pdfCestino || []).filter(x => x !== c) };
    }
    function usiPdf(l, nome) {
        const r = Object.entries(l.risoluzioniStudio || {}).filter(([, v]) => (v.intervalli || []).some(i => i.file === nome)).map(([k]) => k);
        const le = Object.entries(l.lettureStudio || {}).filter(([, v]) => v && v.ultima && v.ultima.file === nome).map(([k]) => k);
        return Array.from(new Set([...r, ...le]));
    }
    const eliminaPdf = (l, id) => ({ ...l, pdfCestino: (l.pdfCestino || []).filter(p => p.id !== id) });
    const citato = (libri, id) => libri.some(l => [...(l.pdf || []), ...(l.pdfCestino || [])].some(p => p.id === id || (p.precedenti || []).some(v => v.id === id)));
    function giaPresente(libri, id) {
        for (const l of libri)
            if (!l.deleted) {
                if ((l.pdf || []).some(p => p.id === id))
                    return { libro: l, cestino: false };
                if ((l.pdfCestino || []).some(p => p.id === id))
                    return { libro: l, cestino: true };
            }
        return null;
    }
    function spostabili(libri, scelti) {
        const interi = [], parziali = [];
        for (const l of libri)
            if (!l.deleted) {
                const ids = (l.pdf || []).filter(p => p.id).map(p => p.id), n = ids.filter(id => scelti.has(id)).length;
                if (n && n === ids.length)
                    interi.push(l.id);
                else if (n)
                    parziali.push(l.nome);
            }
        return { interi, parziali };
    }
    function nomeLibero(esiste, materia, nome) {
        for (let k = 2;; k++) {
            const n = nome + ' (' + k + ')';
            if (!esiste(idLibro(materia, n)))
                return n;
        }
    }
    function parteDi(nome, pagine) {
        const g = MappaPagine.segmento(nome);
        if (!g)
            return null;
        const n = g[1] - g[0] + 1, anni = g[0] >= 1800 && g[1] <= 2100, libro = MappaPagine.nomeLibro(nome);
        if (pagine ? Math.abs(n - pagine) > Math.max(3, pagine * 0.05) : n < 10 || anni)
            return null;
        return libro && libro !== nome ? { libro, da: g[0] } : null;
    }
    async function aggiungi(out, materia, cartella, pdf, nuovaVersione) {
        const c = giaPresente(libri(), pdf.id);
        if (c) {
            if (c.cestino) {
                await Stato.salva(ripristinaPdf(c.libro, pdf.id));
                out.note.push(pdf.nome + ': era nel cestino, ripristinato');
            }
            else
                out.note.push(pdf.nome + ': già presente in «' + c.libro.nome + '»');
            out.ids.push(pdf.id);
            return;
        }
        let nome = pdf.nome.replace(/\.pdf$/i, ''), lid = idLibro(materia, nome);
        await caricaFontiStudio();
        const parte = parteDi(pdf.nome, pdf.pagine), base = parte && Stato.prendi(idLibro(materia, parte.libro));
        if (parte && (!base || base.pdf.every(p => p.segmentoDa))) {
            nome = parte.libro;
            lid = idLibro(materia, nome);
            pdf = { ...pdf, segmentoDa: parte.da };
        }
        const prec = Stato.prendi(lid);
        const nv = prec && prec.pdf.some(p => p.nome === pdf.nome && p.id) ? await nuovaVersione(nome) : true;
        if (nv === null) {
            await liberaCache(pdf.id);
            out.note.push(pdf.nome + ': annullato, non aggiunto');
            return;
        }
        if (!nv) {
            nome = nomeLibero(id => !!Stato.prendi(id), materia, nome);
            lid = idLibro(materia, nome);
        }
        await Stato.salva(unisci(Stato.prendi(lid), lid, materia, nome, cartella, pdf, Date.now()));
        out.ids.push(pdf.id);
    }
    const versione = async (titolo) => (r => r === null ? null : r === 's')(await chiedi('«' + titolo + '» è già nella Biblioteca con un altro file', [{ testo: 'È una nuova versione', valore: 's' }, { testo: 'È un libro diverso', valore: '' }], 'Con una nuova versione le pagine già confermate di questo file andranno ricontrollate.'));
    async function daDispositivo(files, materia, cartella, nuovaVersione = versione) {
        const out = { ids: [], note: [] };
        for (const f of files) {
            const dati = new Uint8Array(await f.arrayBuffer());
            const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', dati)), x => x.toString(16).padStart(2, '0')).join(''), id = 'locale-' + hash;
            const gia = giaPresente(libri(), id);
            if (!gia || !await PdfCache.presente(id + '@' + hash)) {
                let ok = false;
                try {
                    ok = await PdfCache.conserva(id, dati, hash);
                }
                catch (_) { }
                if (!ok)
                    throw new Error('«' + f.name + '» non salvato: spazio del dispositivo esaurito. Libera spazio (Cestino → Elimina per sempre) o usa Drive.');
            }
            const pagine = gia ? undefined : await TestoPdf.con(dati.slice(), async (d) => d.numPages);
            await aggiungi(out, materia, cartella, { nome: f.name, id, versione: hash, pagine }, nuovaVersione);
        }
        return out;
    }
    async function daDrive(materia, cartella) {
        const out = { ids: [], note: [] };
        if (serveGoogle())
            return out;
        const sc = await scegliFileDrive({ mime: 'application/pdf', multi: true, titolo: 'PDF da Drive per la Biblioteca' });
        for (const f of sc)
            await aggiungi(out, materia, cartella, { nome: f.name, id: f.id }, versione);
        return out;
    }
    async function liberaCache(id) {
        if (!id.startsWith('locale-'))
            return;
        try {
            const c = await caches.open('imc-pdf'), base = location.origin + '/__pdf/';
            for (const r of await c.keys()) {
                const k = decodeURIComponent(r.url.slice(base.length));
                if (k === id || k.startsWith(id + '@'))
                    await c.delete(r);
            }
            const u = JSON.parse(localStorage.getItem('imc-pdf-uso') || '{}');
            for (const k of Object.keys(u))
                if (k === id || k.startsWith(id + '@'))
                    delete u[k];
            localStorage.setItem('imc-pdf-uso', JSON.stringify(u));
        }
        catch (_) { }
    }
    const citatoDa = (id) => Array.from(Stato.rec.values()).filter(r => !r.deleted && r.type !== 'libro' && JSON.stringify(r).includes('"' + id + '"'));
    async function eliminaPerSempre(l, p, msg) {
        const usi = l.pdf.some(x => x.nome === p.nome) ? [] : usiPdf(l, p.nome), piani = citatoDa(p.id).length;
        if (usi.length || piani) {
            msg('«' + p.nome + '» serve ancora a ' + [usi.length ? usi.length + (usi.length > 1 ? ' passi' : ' passo') + ' del percorso di studio' : '', piani ? piani + (piani > 1 ? ' piani o elementi salvati' : ' piano o elemento salvato') : ''].filter(Boolean).join(' e ') + ': ripristinalo, oppure sostituiscilo con una nuova versione.');
            return false;
        }
        if (await chiedi('Eliminare per sempre «' + p.nome + '»?', [{ testo: 'Elimina', valore: 's', pericolo: true }], 'Non si può annullare.' + (p.id.startsWith('locale-') ? ' La copia sul dispositivo viene cancellata.' : ' Il file su Drive resta dov’è.')) !== 's')
            return false;
        const dopo = eliminaPdf(l, p.id);
        await Stato.salva(dopo);
        const resto = libri().map(x => x.id === l.id ? dopo : x);
        for (const id of [p.id, ...(p.precedenti || []).map(v => v.id).filter(Boolean)])
            if (!citato(resto, id))
                await liberaCache(id);
        msg('«' + p.nome + '» eliminato per sempre.');
        return true;
    }
    function moduloAggiungi(materia, cartellaPre, dopo) {
        const mats = Array.from(new Set([...Stato.tutti('materia').filter(m => !m.deleted).map(m => m.codice), ...Studio.pkStep().flatMap(p => p.materie.map(m => m.m)), materia])).filter(Boolean);
        const mat = campoMateria(mats.map(c => [c, nomeMateria(c)]), mats.includes(materia) ? materia : '', materiaPerNome, true);
        const cart = h('input', { type: 'text', placeholder: 'Cartella (facoltativa)', 'aria-label': 'Cartella', value: cartellaPre });
        const stato = h('div.tenue.piccolo', { 'aria-live': 'polite' }, mats.length ? 'I PDF restano sul dispositivo o su Drive.' : 'Scrivi la materia del libro, poi scegli il PDF.');
        const fatto = (a, da) => { const n = a.ids.length - a.note.length; dopo(a, [n ? n + ' PDF aggiunt' + (n === 1 ? 'o ' : 'i ') + da + '.' : '', ...a.note.map(x => x + '.')].filter(Boolean).join(' ')); };
        const prova = (f) => { const m = mat.value; if (!m) {
            stato.textContent = mats.length ? 'Scegli o scrivi prima la materia.' : 'Scrivi prima la materia.';
            return;
        } f(m).catch((e) => { stato.textContent = 'Errore: ' + (e && e.message || e); }); };
        const file = h('input', { type: 'file', accept: 'application/pdf', multiple: true, hidden: true, onchange: () => prova(async (m) => {
                const fs = Array.from(file.files || []);
                file.value = '';
                if (!fs.length)
                    return;
                stato.textContent = 'Leggo ' + fs.length + ' PDF…';
                fatto(await daDispositivo(fs, m, cart.value.trim()), 'dal dispositivo');
            }) });
        return { stato, el: h('div', null, h('div.gruppo', null, riga('Materia', mat.el), riga('Cartella', cart)), h('div.bottoni', null, file, h('button.btn', { type: 'button', onclick: () => prova(async () => file.click()) }, '📱 Dal dispositivo'), h('button.btn.neutro', { type: 'button', onclick: () => prova(async (m) => fatto(await daDrive(m, cart.value.trim()), 'da Drive')) }, '☁️ Da Drive')), stato) };
    }
    function apri(campo, materia = '') {
        const scelti = new Set((campo ? campo.value : '').split(/[,\s]+/).filter(Boolean));
        const cerca = h('input', { type: 'search', placeholder: 'Cerca per titolo, file, cartella o materia…', 'aria-label': 'Cerca nella Biblioteca', oninput: () => disegna() });
        const lista = h('div.lista-file'), cestino = h('div');
        const mod = moduloAggiungi(materia, '', (a, t) => { a.ids.forEach(id => scelti.add(id)); stato.textContent = t; disegna(); }), stato = mod.stato;
        function disegna() {
            svuota(lista);
            const gruppi = elenco(libri(), cerca.value, nomeMateria);
            if (!gruppi.length)
                lista.append(h('div.tenue.piccolo', null, cerca.value ? 'Nessun materiale trovato.' : 'Biblioteca vuota: aggiungi PDF dal dispositivo o da Drive.'));
            for (const g of gruppi) {
                lista.append(h('div.piccolo', null, h('b', null, '📁 ' + g.cartella)));
                let ultimo = '';
                for (const v of g.voci) {
                    const delLibro = g.voci.filter(x => x.libro === v.libro);
                    if (delLibro.length > 1 && v.libro !== ultimo) {
                        const tutti = h('input', { type: 'checkbox', 'aria-label': 'Tutto il libro ' + v.titolo, checked: delLibro.every(x => scelti.has(x.id)),
                            onchange: () => { delLibro.forEach(x => tutti.checked ? scelti.add(x.id) : scelti.delete(x.id)); disegna(); } });
                        lista.append(h('label', { style: { display: 'block' } }, tutti, ' 📚 ' + v.titolo + ' — tutto il libro (' + delLibro.length + ' PDF)'));
                    }
                    ultimo = v.libro;
                    const c = h('input', { type: 'checkbox', 'aria-label': 'PDF ' + v.pdf, checked: scelti.has(v.id), onchange: () => { if (c.checked)
                            scelti.add(v.id);
                        else
                            scelti.delete(v.id); } });
                    const dove = h('span.tenue', null, v.id.startsWith('locale-') ? ' · 📱 dispositivo, versione ' + (v.versione || '').slice(0, 8) : ' · ☁️ Drive');
                    if (v.id.startsWith('locale-'))
                        void PdfCache.presente(v.id + '@' + v.versione).then(ok => { if (!ok)
                            dove.textContent += ' · ⚠ non più in cache: aggiungilo di nuovo'; });
                    lista.append(h('label', { style: { display: 'block', marginLeft: delLibro.length > 1 ? '1.5em' : '' } }, c, ' 📄 ' + v.titolo + (v.pdf.replace(/\.pdf$/i, '') !== v.titolo ? ' (' + v.pdf + ')' : '') + (v.pagine ? ' · ' + v.pagine + ' pag.' : ''), dove));
                }
            }
            const aperto = !!cestino.querySelector('details')?.open;
            svuota(cestino);
            const vecchi = Array.from(Stato.rec.values()).filter(r => r.type === 'libro' && r.deleted);
            const pdfVia = libri().filter(l => !l.deleted).flatMap(l => (l.pdfCestino || []).map(p => ({ l, p })));
            if (vecchi.length + pdfVia.length)
                cestino.append(h('details', { open: aperto || undefined }, h('summary', null, '🗑 Cestino (' + (vecchi.length + pdfVia.length) + ')'), ...vecchi.map(l => h('div.piccolo', null, '📚 ' + l.nome + ' ', h('button.btn.neutro', { type: 'button', onclick: () => { delete l.deleted; void Stato.salva(l); disegna(); } }, 'Ripristina'))), ...pdfVia.map(({ l, p }) => h('div.piccolo', null, '📄 ' + p.nome + ' (' + l.nome + ') ', h('button.btn.neutro', { type: 'button', 'aria-label': 'Ripristina ' + p.nome, onclick: () => { void Stato.salva(ripristinaPdf(l, p.id)); disegna(); } }, 'Ripristina'), ' ', h('button.btn.neutro', { type: 'button', 'aria-label': 'Elimina per sempre ' + p.nome, onclick: () => void perSempre(l, p).catch((e) => { stato.textContent = 'Errore: ' + (e && e.message || e); }) }, 'Elimina per sempre')))));
        }
        async function perSempre(l, p) {
            if (await eliminaPerSempre(l, p, t => { stato.textContent = t; })) {
                scelti.delete(p.id);
                disegna();
            }
        }
        const sposta = async () => {
            const { interi, parziali } = spostabili(libri(), scelti);
            if (parziali.length) {
                stato.textContent = 'La cartella vale per il libro intero: seleziona tutti i PDF di ' + parziali.map(n => '«' + n + '»').join(', ') + ' (casella «tutto il libro»).';
                return;
            }
            if (!interi.length) {
                stato.textContent = 'Seleziona almeno un PDF.';
                return;
            }
            const dove = await chiedi('Cartella per ' + interi.length + ' materiali', [{ testo: 'Sposta', valore: '' }], 'Vuoto = cartella della materia.', '');
            if (dove === null)
                return;
            for (const id of interi) {
                const l = Stato.prendi(id);
                if (l) {
                    const n = { ...l, cartella: dove.trim() || undefined };
                    if (!dove.trim())
                        delete n.cartella;
                    void Stato.salva(n);
                }
            }
            disegna();
        };
        const butta = () => {
            const ids = new Set(Array.from(scelti).filter(id => pdfDi(id)));
            if (!ids.size) {
                stato.textContent = 'Seleziona almeno un PDF.';
                return;
            }
            const toccati = libri().filter(l => !l.deleted && l.pdf.some(p => p.id && ids.has(p.id)));
            for (const l of toccati)
                void Stato.salva(cestinaPdf(l, ids, Date.now()));
            ids.forEach(id => scelti.delete(id));
            disegna();
            svuota(stato);
            stato.append(ids.size + ' PDF nel cestino; gli altri PDF dei libri restano. I file su Drive non si toccano. ', h('button.btn.neutro', { type: 'button', onclick: () => { for (const l0 of toccati) {
                    let l = Stato.prendi(l0.id);
                    ids.forEach(id => { l = ripristinaPdf(l, id); });
                    void Stato.salva(l);
                } ids.forEach(id => scelti.add(id)); stato.textContent = 'Ripristinati.'; disegna(); } }, '↶ Annulla'));
        };
        const sh = foglio({ titolo: '📚 Biblioteca', etichettaSalva: campo ? 'Usa nel piano' : 'Chiudi', senzaBozza: true,
            corpo: h('div.modulo', null, cerca, lista, h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: sposta }, '📁 Sposta in cartella'), h('button.btn.neutro', { type: 'button', onclick: butta }, '🗑 Nel cestino')), mod.el, cestino, h('div.tenue.piccolo', null, 'I PDF restano sul dispositivo o su Drive; al piano serve solo l’indice.')),
            salva: () => {
                if (!campo)
                    return;
                const ids = Array.from(scelti).filter(id => pdfDi(id) || (!id.startsWith('locale-') && !citato(libri(), id)));
                campo.value = ids.join(', ');
                campo.dispatchEvent(new Event('input'));
                avviso('📚 ' + ids.length + ' PDF nel piano.');
            } });
        void sh;
        disegna();
    }
    function usiLibro(l) {
        const passi = Array.from(new Set([...Object.keys(l.risoluzioniStudio || {}), ...Object.keys(l.lettureStudio || {})])), el = new Map();
        for (const p of [...l.pdf, ...(l.pdfCestino || [])])
            if (p.id)
                citatoDa(p.id).forEach(r => el.set(r.id, r));
        const elementi = Array.from(el.values());
        const piani = elementi.filter(r => r.type === 'pacchetto' && r.contenuto?.origine === 'ai_neuro').map(r => r.contenuto)
            .sort((a, b) => String(a.aggiornato || '').localeCompare(String(b.aggiornato || '')));
        return { passi, elementi, piani };
    }
    function capitolo(l, cerca) {
        const n = (s) => s.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), p = n(cerca).split(/\s+/).filter(Boolean);
        const x = p.some(w => !n(l.nome).includes(w)) && (l.indice || []).find(v => p.some(w => n(v.capitolo).includes(w)));
        return x ? ' · in «' + x.capitolo + '», p. ' + x.pagina : '';
    }
    const voceUso = (t, f) => f ? h('button.voce-lista', { type: 'button', onclick: f }, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, t), icona('dx', 18)) : h('div.bib-sotto', null, t);
    function collegamenti(l) {
        const u = usiLibro(l);
        return h('div.bib-lista', null, h('h3', null, 'Passi del percorso di studio'), u.passi.length ? h('div.gruppo', null, u.passi.map(k => voceUso((() => { try {
            return Studio.etichetta(k);
        }
        catch (_) {
            return k;
        } })(), Studio.trovaSotto(k) ? () => vaiStudio('piano', { sub: k }) : null))) : h('p.tenue.piccolo', null, 'Nessun passo usa ancora questo libro.'), h('h3', null, 'Elementi salvati'), u.elementi.length ? h('div.gruppo', null, u.elementi.map((r) => voceUso(({ pacchetto: 'Piano', qcreato: 'Quiz', carta: 'Flashcard', mazzo: 'Mazzo', appunto: 'Appunto', esame: 'Esame' }[r.type] || 'Elemento') + ' · ' + (r.titolo || r.contenuto?.titolo || r.nome || 'senza titolo'), r.contenuto?.tipo === 'piano' ? () => apriPianoDi(r.contenuto.id) : r.type === 'qcreato' ? () => CreaQuiz.apri(r) : r.type === 'appunto' ? () => apriAppunto(r) : /^(mazzo|carta)$/.test(r.type) ? () => vaiStudio('carte') : null))) : h('p.tenue.piccolo', null, 'Nessun piano, quiz o appunto cita i suoi file.'));
    }
    return { collegamenti, cestinaPdf, capitolo, ripristinaPdf, usiPdf, eliminaPdf, citato, giaPresente, spostabili, nomeLibero, daDispositivo, daDrive, citatoDa, usiLibro, eliminaPerSempre, apri, moduloAggiungi };
})();
