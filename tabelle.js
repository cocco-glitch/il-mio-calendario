"use strict";
const TIPI_COL = [['testo', 'Testo'], ['numero', 'Numero'], ['data', 'Data'], ['spunta', 'Spunta'], ['selezione', 'Selezione'], ['materia', 'Materia (quelle dell’app)'], ['link', 'Link / file Drive']];
const aVista = (c, v) => c.tipo === 'materia' && v ? nomeMateria(v) : v;
function csvRighe(testo) {
    const sep = (testo.split('\n')[0].match(/;/g) || []).length > (testo.split('\n')[0].match(/,/g) || []).length ? ';' : ',';
    const out = [];
    let riga = [], cella = '', virg = false;
    for (let i = 0; i < testo.length; i++) {
        const ch = testo[i];
        if (virg) {
            if (ch === '"') {
                if (testo[i + 1] === '"') {
                    cella += '"';
                    i++;
                }
                else
                    virg = false;
            }
            else
                cella += ch;
            continue;
        }
        if (ch === '"')
            virg = true;
        else if (ch === sep) {
            riga.push(cella);
            cella = '';
        }
        else if (ch === '\n' || ch === '\r') {
            if (ch === '\r' && testo[i + 1] === '\n')
                i++;
            riga.push(cella);
            cella = '';
            if (riga.some(x => x !== ''))
                out.push(riga);
            riga = [];
        }
        else
            cella += ch;
    }
    riga.push(cella);
    if (riga.some(x => x !== ''))
        out.push(riga);
    return out;
}
function csvDa(t) {
    const link = (x) => x && typeof x === 'object' ? x.url || x.nome || '' : String(x);
    const q = (v) => { const s = v == null ? '' : typeof v === 'boolean' ? (v ? 'sì' : 'no') : Array.isArray(v) ? v.map(link).join(' ') : typeof v === 'object' ? link(v) : String(v); return /[",;\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    return [t.colonne.map(c => q(c.nome)).join(','), ...t.righe.map(r => t.colonne.map(c => q(aVista(c, r.c[c.id]))).join(','))].join('\n');
}
function importaRighe(t, dati) {
    if (!dati.length)
        return [0, 0];
    const [testa, ...corpo] = dati;
    const mappa = testa.map(nome => {
        const n = nome.trim() || 'Colonna';
        let col = t.colonne.find(c => norm(c.nome) === norm(n));
        if (!col) {
            col = { id: uid(), nome: n, tipo: 'testo' };
            t.colonne.push(col);
        }
        return col;
    });
    const chiave = (c) => mappa.map(col => String(c[col.id] ?? '')).join('\u0001');
    const gia = new Set(t.righe.map(r => chiave(r.c)));
    let saltate = 0;
    for (const r of corpo) {
        const c = {};
        r.forEach((v, i) => {
            const col = mappa[i];
            if (!col)
                return;
            if (col.tipo === 'numero')
                c[col.id] = v === '' ? '' : parseFloat(v.replace(',', '.'));
            else if (col.tipo === 'spunta')
                c[col.id] = /^(s[iì]|x|true|1|vero)$/i.test(v.trim());
            else if (col.tipo === 'data') {
                const m = v.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
                c[col.id] = m ? m[3] + '-' + pad2(+m[2]) + '-' + pad2(+m[1]) : v;
            }
            else if (col.tipo === 'materia') {
                const k = materiaPerNome(v, false);
                c[col.id] = Dominio.codiciMaterie().includes(k) ? k : v;
            }
            else
                c[col.id] = v;
        });
        if (gia.has(chiave(c))) {
            saltate++;
            continue;
        }
        t.righe.push({ id: uid(), c });
    }
    return [corpo.length - saltate, saltate];
}
function dettoImport(r, dove = '') {
    if (!r[0] && r[1])
        return 'Nessuna riga nuova' + dove + ': ' + plurale(r[1], 'riga era già presente', 'righe erano già presenti') + '.';
    return 'Importate ' + plurale(r[0], 'riga', 'righe') + dove + (r[1] ? '; ' + plurale(r[1], 'riga già presente saltata', 'righe già presenti saltate') : '') + '.';
}
const sommaImport = (a, b) => [a[0] + b[0], a[1] + b[1]];
function materieDellApp(t) {
    let cambia = false;
    for (const c of t.colonne)
        if (c.tipo === 'selezione' && norm(c.nome) === 'materia') {
            c.tipo = 'materia';
            delete c.opzioni;
            cambia = true;
            for (const r of t.righe)
                if (typeof r.c[c.id] === 'string' && r.c[c.id]) {
                    const k = materiaPerNome(r.c[c.id], false);
                    if (Stato.esiste('mat-' + k) || Dominio.codiciMaterie().includes(k))
                        r.c[c.id] = k;
                }
        }
    if (cambia)
        Stato.salva(t, true);
}
function vistaTabelleUI() {
    tabelle().forEach(materieDellApp);
    if (UI.tabella) {
        const t = Stato.prendi(UI.tabella);
        if (t)
            return vistaTabella(t);
        UI.tabella = null;
    }
    const lista = tabelle();
    return h('div', { style: { display: 'flex', flexDirection: 'column', gap: '10px' } }, lista.length ? h('section.card', null, h('h2.card-titolo', null, 'Le mie tabelle'), lista.map(t => h('button.voce-lista', { onclick: () => { UI.tabella = t.id; UI.tabQ = ''; UI.tabOrd = ''; disegna(); } }, h('span.voce-corpo', null, h('span.voce-titolo', null, t.nome), h('span.voce-sotto', null, t.righe.length + ' righe · ' + t.colonne.length + ' colonne' + (t.sheet ? ' · collegata a Google Sheet' : ''))), icona('dx', 18))))
        : vuoto('Nessuna tabella. Creane una: colonne di testo, numeri, date, spunte, scelte, link Drive.'), h('button.btn', { onclick: () => apriNuovaTabella() }, '+ Nuova tabella'));
}
function apriNuovaTabella() {
    const nome = h('input.titolo-grande', { type: 'text', placeholder: 'Nome della tabella' });
    const modello = selettore([['vuota', 'Vuota (Titolo, Data, Fatto)'], ['sheet', 'Da un Google Sheet esistente']], 'vuota');
    foglio({ titolo: 'Nuova tabella', etichettaSalva: 'Crea', corpo: h('div.modulo', null, nome, h('div.gruppo', null, riga('Modello', modello))),
        salva: () => {
            const t = { id: 'tab-' + uid(), type: 'tabella', updatedAt: 0, nome: nome.value.trim() || 'Nuova tabella', colonne: [], righe: [] };
            const col = (n, tipo, opzioni) => ({ id: uid(), nome: n, tipo, ...(opzioni ? { opzioni } : {}) });
            t.colonne = [col('Titolo', 'testo'), col('Data', 'data'), col('Fatto', 'spunta')];
            if (modello.value === 'sheet') {
                t.colonne = [];
                Stato.salva(t);
                UI.tabella = t.id;
                collegaSheet(t, true);
                return;
            }
            t.righe.push({ id: uid(), c: {} });
            Stato.salva(t);
            UI.tabella = t.id;
            disegna();
        } });
    setTimeout(() => { if (!document.activeElement || document.activeElement === document.body)
        nome.focus(); }, 50);
}
async function collegaSheet(t, importa) {
    if (serveGoogle())
        return;
    try {
        const sc = await scegliFileDrive({ mime: 'application/vnd.google-apps.spreadsheet', titolo: 'Scegli uno o più Google Sheet', multi: true }), d = sc[0];
        if (!d)
            return;
        t.sheet = { id: d.id, nome: d.name, url: d.url || 'https://docs.google.com/spreadsheets/d/' + d.id };
        if (importa || (await chiedi('Importare le righe?', [{ testo: 'Sì, importa le righe', valore: 'si' }, { testo: 'No, solo collegamento', valore: 'no' }], d.name)) === 'si') {
            let n = [0, 0];
            for (const x of sc)
                n = sommaImport(n, importaRighe(t, csvRighe(await Drive.esportaCsv(x.id))));
            avviso(dettoImport(n, ' da ' + (sc.length > 1 ? sc.length + ' fogli' : 'il foglio') + ' (primo foglio di ciascuno)'));
        }
        if (!t.nome || t.nome === 'Nuova tabella')
            t.nome = d.name;
        Stato.salva(t);
    }
    catch (e) {
        avviso(String(e.message || e), 6000);
    }
}
function editorColonna(t, col) {
    const nuova = !col;
    const c = col ? JSON.parse(JSON.stringify(col)) : { id: uid(), nome: '', tipo: 'testo' };
    const nome = h('input.titolo-grande', { type: 'text', placeholder: 'Nome colonna', value: c.nome });
    const tipo = selettore(TIPI_COL, c.tipo, () => { opz.style.display = tipo.value === 'selezione' ? '' : 'none'; });
    const opz = h('div', { style: { display: c.tipo === 'selezione' ? '' : 'none' } }, riga('Scelte', h('input', { type: 'text', placeholder: 'separate da virgola', value: (c.opzioni || []).join(', ') })));
    const f = foglio({ titolo: nuova ? 'Nuova colonna' : 'Colonna', corpo: h('div.modulo', null, nome, h('div.gruppo', null, riga('Tipo', tipo), opz)),
        salva: () => {
            c.nome = nome.value.trim() || 'Colonna';
            c.tipo = tipo.value;
            c.opzioni = c.tipo === 'selezione' ? opz.querySelector('input').value.split(',').map(x => x.trim()).filter(Boolean) : undefined;
            if (nuova)
                t.colonne.push(c);
            else
                t.colonne[t.colonne.findIndex(x => x.id === c.id)] = c;
            Stato.salva(t);
        },
        elimina: nuova ? undefined : () => chiedi('Eliminare la colonna?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], c.nome + ': i valori di questa colonna andranno persi.').then(s => {
            if (!s)
                return;
            t.colonne = t.colonne.filter(x => x.id !== c.id);
            t.righe.forEach(r => delete r.c[c.id]);
            Stato.salva(t);
            f.chiudi();
        }) });
}
function cella(t, r, col) {
    const v = r.c[col.id];
    const salva = (nv) => { if (r.c[col.id] === nv)
        return; r.c[col.id] = nv; Stato.salva(t, true); };
    switch (col.tipo) {
        case 'spunta': return h('input', { type: 'checkbox', checked: !!v, 'aria-label': col.nome, onchange: (e) => { salva(e.target.checked); } });
        case 'numero': return h('input.cella', { type: 'number', inputMode: 'decimal', value: v == null ? '' : String(v), 'aria-label': col.nome, onchange: (e) => { const x = e.target.value; salva(x === '' ? '' : parseFloat(x)); } });
        case 'data': return h('input.cella', { type: 'date', value: v || '', 'aria-label': col.nome, onchange: (e) => { salva(e.target.value); Stato.notifica(); } });
        case 'materia': {
            const cod = Dominio.codiciMaterie(), cm = campoMateria(cod.map(c => [c, nomeMateria(c)]).concat(v && !cod.includes(v) ? [[v, v]] : []), v || '', materiaPerNome, true);
            cm.el.addEventListener('change', () => { const x = cm.value; if (x)
                salva(x); });
            return cm.el;
        }
        case 'selezione': return selettore([['', '—']].concat((col.opzioni || []).map(o => [o, o])), v || '', function () { salva(this.value); });
        case 'link': {
            const box = h('span.cella-link');
            const lista = Array.isArray(v) ? v : v ? [v] : [], url = lista.length > 0;
            for (const x of lista) {
                const u = urlSicuro(typeof x === 'object' && x ? x.url : x), nome = (typeof x === 'object' && x && x.nome) || 'Apri';
                if (u)
                    box.appendChild(h('a', { href: u, target: '_blank', rel: 'noopener noreferrer' }, nome));
                else if (typeof x === 'object' && x && x.nome)
                    box.appendChild(h('span', null, nome));
            }
            box.appendChild(h('button.btn-testo', { onclick: async () => {
                    const s = await chiedi(col.nome, [{ testo: 'Scegli file dal Drive', valore: 'drive' }, { testo: 'Incolla un link web', valore: 'web' }].concat(url ? [{ testo: 'Togli il link', valore: 'via' }] : []));
                    if (s === 'via') {
                        salva('');
                        Stato.notifica();
                    }
                    else if (s === 'drive') {
                        if (serveGoogle())
                            return;
                        try {
                            const sc = (await scegliFileDrive({ multi: true, titolo: 'Uno o più file' })).map(d => ({ nome: d.name, url: d.url, driveId: d.id }));
                            if (sc.length) {
                                salva(sc.length === 1 ? sc[0] : sc);
                                Stato.notifica();
                            }
                        }
                        catch (e) {
                            Drive.avvisa(e);
                        }
                    }
                    else if (s === 'web') {
                        const inp = h('input', { type: 'url', placeholder: 'https://…', value: typeof v === 'string' ? v : '' });
                        foglio({ titolo: 'Link', corpo: h('div.modulo', null, h('div.gruppo', null, riga('Indirizzo', inp))), salva: () => { const u = inp.value.trim(); salva(u ? (/^https?:\/\//.test(u) ? u : 'https://' + u) : ''); Stato.notifica(); } });
                    }
                } }, url ? '✎' : '+ link'));
            return box;
        }
        default: return h('textarea.cella', { rows: 1, value: v == null ? '' : String(v), 'aria-label': col.nome, oninput: (e) => { const a = e.target; a.style.height = 'auto'; a.style.height = a.scrollHeight + 'px'; }, onchange: (e) => salva(e.target.value) });
    }
}
function vistaTabella(t) {
    const q = norm(UI.tabQ);
    const testoCella = (v) => v == null ? '' : Array.isArray(v) ? v.map(testoCella).join(', ') : typeof v === 'object' ? (v.nome || v.url || '') : String(v);
    let righe = t.righe.filter(r => !q || t.colonne.some(c => norm(testoCella(aVista(c, r.c[c.id]))).includes(q)));
    if (UI.tabOrd) {
        const [cid, dir] = UI.tabOrd.split(':'), col = t.colonne.find(c => c.id === cid);
        if (col)
            righe = righe.slice().sort((a, b) => {
                const x = aVista(col, a.c[cid]), y = aVista(col, b.c[cid]);
                const vx = col.tipo === 'numero' ? (x === '' || x == null ? -Infinity : +x) : col.tipo === 'spunta' ? (x ? 1 : 0) : norm(testoCella(x));
                const vy = col.tipo === 'numero' ? (y === '' || y == null ? -Infinity : +y) : col.tipo === 'spunta' ? (y ? 1 : 0) : norm(testoCella(y));
                return (vx < vy ? -1 : vx > vy ? 1 : 0) * (dir === 'd' ? -1 : 1);
            });
    }
    const ordina = (c) => { UI.tabOrd = UI.tabOrd === c.id + ':a' ? c.id + ':d' : UI.tabOrd === c.id + ':d' ? '' : c.id + ':a'; disegna(); };
    const freccia = (c) => UI.tabOrd === c.id + ':a' ? ' ▲' : UI.tabOrd === c.id + ':d' ? ' ▼' : '';
    const fileCsv = h('input', { type: 'file', multiple: true, accept: '.csv,text/csv,text/plain', style: { display: 'none' }, onchange: () => {
            const fs = Array.from(fileCsv.files || []);
            if (!fs.length)
                return;
            Promise.all(fs.map(f => f.text())).then(tt => { let n = [0, 0]; for (const txt of tt)
                n = sommaImport(n, importaRighe(t, csvRighe(txt))); Stato.salva(t); avviso(dettoImport(n, fs.length > 1 ? ' da ' + fs.length + ' file' : '')); });
        } });
    const esporta = () => {
        const a = h('a', { href: URL.createObjectURL(new Blob(['﻿' + csvDa(t)], { type: 'text/csv' })), download: t.nome.replace(/[\\/:*?"<>|]/g, '_') + '.csv' });
        document.body.appendChild(a);
        a.click();
        a.remove();
    };
    return h('div', { style: { display: 'flex', flexDirection: 'column', gap: '10px' } }, h('button.btn-testo.indietro', { onclick: () => { UI.tabella = null; disegna(); } }, '‹ Tabelle'), h('div.riga-tra', null, h('input.titolo-tab', { type: 'text', value: t.nome, 'aria-label': 'Nome tabella', onchange: (e) => { t.nome = e.target.value.trim() || t.nome; Stato.salva(t); } }), h('button.btn-ico', { 'aria-label': 'Altre azioni', onclick: async () => {
            const s = await chiedi(t.nome, [
                { testo: 'Importa CSV', valore: 'csv' }, { testo: 'Esporta CSV', valore: 'exp' },
                { testo: t.sheet ? 'Ricollega Google Sheet' : 'Collega un Google Sheet', valore: 'sheet' },
                ...(t.sheet ? [{ testo: 'Importa righe dal Google Sheet', valore: 'sheetimp' }] : []),
                { testo: 'Elimina tabella', valore: 'del', pericolo: true }
            ]);
            if (s === 'csv')
                fileCsv.click();
            else if (s === 'exp')
                esporta();
            else if (s === 'sheet')
                collegaSheet(t, false);
            else if (s === 'sheetimp' && t.sheet) {
                if (serveGoogle())
                    return;
                try {
                    const n = importaRighe(t, csvRighe(await Drive.esportaCsv(t.sheet.id)));
                    Stato.salva(t);
                    avviso(dettoImport(n));
                }
                catch (e) {
                    Drive.avvisa(e, undefined, 'Righe non importate. ');
                }
            }
            else if (s === 'del') {
                const ok = await chiedi('Eliminare la tabella?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], t.nome);
                if (ok) {
                    Stato.elimina(t.id);
                    UI.tabella = null;
                }
            }
        } }, '⋯'), fileCsv), t.sheet && urlSicuro(t.sheet.url) ? h('a.collegamento', { href: urlSicuro(t.sheet.url), target: '_blank', rel: 'noopener noreferrer' }, '📊 Apri il Google Sheet: ' + t.sheet.nome) : null, h('input.rapido', { type: 'search', placeholder: 'Filtra righe…', value: UI.tabQ, oninput: (e) => { UI.tabQ = e.target.value; clearTimeout(window.__tq); window.__tq = setTimeout(() => { disegna(); const i = document.querySelector('.rapido'); if (i) {
            i.focus();
            i.setSelectionRange(i.value.length, i.value.length);
        } }, 300); } }), h('div.tab-scroll', null, h('table.tab', null, h('thead', null, h('tr', null, t.colonne.map(c => h('th', null, h('button', { onclick: () => ordina(c), title: 'Ordina' }, c.nome + freccia(c)), h('button.th-mod', { 'aria-label': 'Modifica colonna ' + c.nome, onclick: () => editorColonna(t, c) }, '⚙'))), h('th.th-piu', null, h('button', { onclick: () => editorColonna(t), 'aria-label': 'Aggiungi colonna' }, '+')))), h('tbody', null, righe.map(r => h('tr', null, t.colonne.map(c => h('td.td-' + c.tipo, null, cella(t, r, c))), h('td', null, h('button.btn-ico', { 'aria-label': 'Elimina riga', onclick: () => {
            const i = t.righe.findIndex(x => x.id === r.id);
            if (i < 0)
                return;
            const [via] = t.righe.splice(i, 1);
            Stato.salva(t);
            avviso('Riga eliminata.', 8000, undefined, [{ testo: 'Annulla', fn: () => { const t2 = Stato.prendi(t.id); if (t2 && !t2.righe.some(x => x.id === via.id)) {
                        t2.righe.splice(Math.min(i, t2.righe.length), 0, via);
                        Stato.salva(t2);
                    } } }]);
        } }, icona('x', 16)))))))), h('div.tenue.piccolo', null, righe.length + ' di ' + t.righe.length + ' righe' + (UI.tabOrd ? ' · ordinate' : '') + '. Le righe con una data compaiono anche nel calendario.'), h('button.btn.neutro', { onclick: () => { t.righe.push({ id: uid(), c: {} }); Stato.salva(t); } }, '+ Aggiungi riga'));
}
