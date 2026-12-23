"use strict";
const Cartelle = (() => {
    const norm = (s) => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
    const posto = (id) => Stato.prendi('posto-' + id), ord = (a, b) => a.nome.localeCompare(b.nome, 'it', { numeric: true }) || (a.id < b.id ? -1 : 1);
    let memo = { ver: -1, nodi: new Map(), di: new Map(), mat: new Map() };
    const idRicavata = (l, mat) => { const n = norm(l.cartella || ''), k = norm(l.materia ? nomeMateria(l.materia) : ''); return !n || n === k ? mat.get(k) || '' : 'cart-' + n.slice(0, 200); };
    function vista() {
        if (memo.ver === Stato.ver)
            return memo;
        const nodi = new Map(), di = new Map(), mat = new Map(), libri = Stato.tutti('libro').filter(l => !l.deleted);
        const nomeM = new Map(), dettaM = (m) => { let n = nomeM.get(m); if (n == null)
            nomeM.set(m, n = m ? nomeMateria(m) : ''); return n; };
        for (const c of Stato.tutti('cartella').filter(c => !c.deleted).sort((a, b) => a.id < b.id ? -1 : 1)) {
            const k = c.mat && norm(dettaM(c.mat)) || '', gia = !c.nome && mat.get(k);
            nodi.set(c.id, { id: c.id, nome: c.nome || dettaM(c.mat || '') || 'Senza nome', padre: '', mat: c.mat, via: c.via || !!gia, a: gia || undefined });
            if (k && !mat.has(k))
                mat.set(k, c.id);
        }
        for (const m of Array.from(new Set(libri.map(l => l.materia || ''))).sort()) {
            const k = norm(dettaM(m));
            if (k && !mat.has(k))
                mat.set(k, 'cart-m-' + m);
        }
        const ricava = (l) => {
            const n = String(l.cartella || '').trim(), m = l.materia || '', id = idRicavata(l, mat), sua = id === mat.get(norm(dettaM(m)));
            const c = nodi.get(id);
            if (!id)
                return '';
            if (!c)
                nodi.set(id, { id, nome: sua ? dettaM(m) : n, padre: '', mat: sua ? m : undefined });
            else if (!sua && !Stato.prendi(id) && n < c.nome)
                c.nome = n;
            return id;
        };
        for (const l of libri)
            di.set(l.id, posto(l.id)?.dove ?? ((l.pdf || []).length ? ricava(l) : ''));
        const vero = (id) => {
            const visti = new Set();
            for (;;) {
                const n = nodi.get(id);
                if (!n || visti.has(id))
                    return '';
                if (!n.via)
                    return id;
                visti.add(id);
                id = n.a || posto(id)?.dove || '';
            }
        };
        for (const [k, d] of di)
            di.set(k, vero(d));
        for (const n of nodi.values())
            n.padre = vero(posto(n.id)?.dove || '');
        const quando = (id) => posto(id)?.updatedAt || 0, sicuri = new Set(['']);
        for (const n of nodi.values()) {
            const giro = [];
            let x = n.id;
            while (!sicuri.has(x) && !giro.includes(x)) {
                giro.push(x);
                x = nodi.get(x).padre;
            }
            if (!sicuri.has(x))
                nodi.get(giro.slice(giro.indexOf(x)).reduce((a, b) => quando(b) > quando(a) || quando(b) === quando(a) && b > a ? b : a)).padre = '';
            giro.forEach(y => sicuri.add(y));
        }
        return memo = { ver: Stato.ver, nodi, di, mat };
    }
    const cartella = (id) => { const n = vista().nodi.get(id); return n && !n.via ? n : undefined; };
    const di = (id) => { const v = vista(), n = v.nodi.get(id); return n ? n.padre : v.di.get(id) ?? (d => cartella(d) ? d : '')(posto(id)?.dove || ''); };
    const nome = (id) => cartella(id)?.nome || 'Biblioteca';
    function percorso(id) { const r = []; for (let c = cartella(id); c; c = cartella(c.padre))
        r.unshift(c); return r; }
    const dentro = (id) => Array.from(vista().nodi.values()).filter(c => !c.via && c.padre === id).sort(ord);
    const tutte = () => Array.from(vista().nodi.values()).filter(c => !c.via).sort(ord);
    const puo = (id, dove) => (!dove || !!cartella(dove)) && !percorso(dove).some(c => c.id === id);
    function nasce(id, nome, mat) {
        const acc = Privacy.accLocale();
        Stato.unisci([{ id, type: 'cartella', updatedAt: (Stato.rec.get(id)?.updatedAt || 0) + 1, nome: mat ? '' : nome, ...(mat ? { mat } : {}), ...(acc ? { acc } : {}) }]);
    }
    function fissa(id) { const c = cartella(id); if (c && !Stato.prendi(id))
        nasce(id, c.nome, c.mat); }
    const metti = (id, dove) => Stato.salva({ id: 'posto-' + id, type: 'posto', updatedAt: 0, dove }, true);
    const data = (id) => Stato.rec.get(id)?.updatedAt;
    async function sposta(ids, dove) {
        const l = ids.filter(id => puo(id, dove) && di(id) !== dove);
        if (!l.length)
            return null;
        const prima = l.map(id => [id, posto(id)?.dove]), usate = new Set([dove, ...l, ...l.map(di)]);
        usate.forEach(fissa);
        for (const id of l)
            await metti(id, dove);
        Stato.notifica();
        const scritti = new Map(l.map(id => [id, data('posto-' + id)]));
        return async () => { const miei = prima.filter(([id]) => data('posto-' + id) === scritti.get(id)); for (const [id, d] of miei)
            if (d == null)
                Stato.elimina('posto-' + id);
            else
                await metti(id, d); Stato.notifica(); return miei.length; };
    }
    async function crea(n, dove = '') {
        const k = norm(n);
        if (!k)
            return '';
        const gia = dentro(dove).find(c => norm(c.nome) === k);
        if (gia)
            return gia.id;
        const base = 'cart-' + k.slice(0, 200) + (dove ? '@' + impronta(dove) : '');
        let id = base;
        for (let i = 2; vista().nodi.has(id) || Stato.esiste(id); i++)
            id = base + '~' + i;
        fissa(dove);
        await Stato.salva({ id, type: 'cartella', updatedAt: 0, nome: n.trim() }, true);
        if (dove)
            await metti(id, dove);
        Stato.notifica();
        return id;
    }
    async function cambia(id, x) {
        fissa(id);
        const era = { ...Stato.prendi(id) }, scrivi = (y) => Stato.salva({ ...y, updatedAt: 0 });
        await scrivi({ ...era, ...x });
        const d = data(id);
        return async () => { if (data(id) !== d)
            return 0; await scrivi(era); return 1; };
    }
    const rinomina = (id, n) => cambia(id, { nome: n.trim() });
    const elimina = (id) => cambia(id, { via: true });
    function comEra(recs) {
        const vivi = recs.filter(r => r && !r.deleted), nel = new Set(vivi.map(r => r.id)), { mat } = vista(), ric = new Set(vivi.filter(r => r.type === 'libro').map(l => idRicavata(l, mat)));
        return [...Stato.tutti('posto').filter(p => { const o = p.id.slice(6); return nel.has(o) || ric.has(o); }), ...Stato.tutti('cartella').filter(c => ric.has(c.id))].filter(r => !nel.has(r.id)).map(r => ({ ...r, deleted: true }));
    }
    return { cartella, di, nome, percorso, dentro, puo, sposta, crea, rinomina, elimina, tutte, comEra };
})();
