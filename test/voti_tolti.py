"""24/12/2026: un voto annullato (o ereditato da un'altra carta) non rientra dall'altro dispositivo. Prima l'unione lo capiva contando quanti ripassi mancavano: annullato «Di nuovo» e votato «Facile» il conto
tornava pari e il registro diventava 3-3-1-4 invece di 3-3-4, su tutti e due. Ora la memoria della carta tiene le chiavi dei voti tolti (`tolti`, UnioneMem).
- T1 storie a caso (seme fisso) su tre dispositivi e un Drive, sincronizzati in ordine sparso: voti, annullamenti anche del primo voto, annullamenti dopo che è arrivato il voto di un altro: tutti uguali, fermi, nessun
  voto tolto rientra, nessun voto buono si perde, stato uguale a chi avesse votato giusto subito; A+B = B+A, e rifarla non cambia niente;
- T2 un dispositivo con l'app di prima (non guarda il campo, e lo perde quando vota) finché non si aggiorna: il codice nuovo non perde mai un voto buono;
- T3 l'elenco si ferma a 100, e i 100 più recenti non rientrano · T4 due voti uguali nello stesso secondo: annullarne uno lascia l'altro (Carte.valuta vera) · T5 lapidi, account diversi, campo rovinato;
- T6 due dispositivi veri con Drive finto: annulla e rivota dopo l'invio, l'altro che ha votato prima dell'annullamento, prossima data uguale a quella di chi vota giusto subito, backup ripristinato, carta eliminata e rimessa.
Dati sintetici. Simulati: Google Drive e accesso."""
import datetime, os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, BASE = servi(); err = []; T = [0]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ora(pg, g=0): T[0] += 60; pg.clock.set_fixed_time(datetime.datetime(2026, 12, 24, 10, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=g, seconds=T[0]))
BANCO = r"""() => { const cp = x => JSON.parse(JSON.stringify(x)), D = n => new Date(Date.parse('2026-01-01') + n * 864e5).toISOString().slice(0, 10), T0 = Date.parse('2026-01-01'), K = x => JSON.stringify(x), gg = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
  const caso = seme => { let a = seme; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
  /** Come Carte.valuta e «Annulla»: sul record di adesso (r, anche una lapide). */
  const vota = (r, day, g, t, sec) => { const m = r && !r.deleted ? r : null, st = Fsrs.passo(m ? { d: m.d, s: m.s } : null, g, m ? Math.max(0, gg(m.ultimo, D(day))) : 0);
    return { id: 'mem-cr-x', type: 'memoria', er: 'carta:x', updatedAt: t, d: st.d, s: st.s, ultimo: D(day), due: D(day + (g === 1 ? 0 : Fsrs.intervallo(st.s, .9))), n: (m ? m.n : 0) + 1, lapsi: (m ? m.lapsi : 0) + (m && g === 1 ? 1 : 0), log: (m ? m.log : []).concat([[D(day), g, null, sec]]).slice(-50), ...(r?.tolti ? { tolti: r.tolti } : {}) }; };
  const annulla = (r, k, t) => { const m = UnioneMem.senza ? UnioneMem.senza(r, [k]) : { ...r, log: r.log.filter(x => K(x) !== k), n: r.n - 1 }, z = { ...m, tolti: UnioneMem.tutti ? UnioneMem.tutti({ tolti: [k] }, r) : [k], updatedAt: t }; if (!z.log.length) z.deleted = true; return z; };
  window.V = { cp, D, T0, K, caso, vota, annulla, eq: (a, b) => StatQC.uguali(a, b) }; }"""
STORIE = r"""vecchia => { const { cp, D, T0, K, caso, vota, annulla, eq } = V, U = (a, b) => UnioneMem.unisci(a, b) || ((b.updatedAt || 0) > (a.updatedAt || 0) ? b : a);
  // l'app di prima: unisce senza guardare `tolti` (che resta com'è nella copia che vince) e lo perde quando vota
  const nudo = x => { const y = cp(x); delete y.tolti; return y; }, U0 = (a, b) => { const u = U(nudo(a), nudo(b)), v = b.updatedAt > a.updatedAt || b.updatedAt === a.updatedAt && eq(nudo(u), nudo(b)) ? b : a; return { ...u, ...(v.tolti ? { tolti: v.tolti } : {}) }; };
  const no = { diversi: 0, mossi: 0, rientra: 0, perso: 0, stato: 0, ordine: 0, due: 0, dati: 0 }; let casi = 0, tolti = 0, primo = null, giri = 0, dopo = 0, sua = 0, nostre = 0;
  for (let seme = 1; seme <= 1500; seme++) { const c = caso(seme * 17), int = n => Math.floor(c() * n), dev = [null, null, null], miei = [[], [], []], buoni = new Map(), via = new Set(); let drive = null, day = 0, sec = 0, t = 0;
    const male = k => { no[k]++; primo = primo || [k, seme]; };
    const sync = i => { const a = dev[i]; if (!drive) { if (a) drive = cp(a); return; } if (!a) { dev[i] = cp(drive); return; } if (vecchia && i === 2) { const x = eq(a, drive) ? a : U0(a, drive), l = x.deleted ? [] : x.log.map(K); if (a.log.concat(drive.log).some(v => buoni.has(K(v)) && !l.includes(K(v)))) sua = seme; dev[i] = cp(x); if (!eq(x, drive)) { drive = cp(x); giri++; } return; }
      const p = cp(a), q = cp(drive), x = eq(a, drive) ? a : U(a, drive), y = eq(a, drive) ? a : U(drive, a); if (!eq(x, y)) male('ordine'); if (!eq(a, p) || !eq(drive, q)) male('dati'); if (!eq(U(x, x), x) || !eq(U(x, a), x)) male('ordine'); dev[i] = cp(x); if (!eq(x, drive)) { drive = cp(x); giri++; } };
    for (let k = 0, n = 4 + int(14); k < n; k++) { const i = int(3), z = c(); t = T0 + day * 864e5 + ++sec * 1000;
      if (z < .45) { day += int(4); t = T0 + day * 864e5 + sec * 1000; const g = 1 + int(4); dev[i] = vota(vecchia && i === 2 && dev[i] ? nudo(dev[i]) : dev[i], day, g, t, sec); const v = [D(day), g, null, sec]; buoni.set(K(v), v); miei[i].push(K(v)); }
      else if (z < .65) { const q = miei[i].pop(); if (q && dev[i] && !dev[i].deleted && dev[i].log.some(x => K(x) === q) && !(vecchia && i === 2)) { dev[i] = annulla(dev[i], q, t); buoni.delete(q); via.add(q); tolti++; } }
      else sync(i); }
    for (let k = 0; k < 4; k++) for (const i of [0, 1, 2]) sync(i);
    if (vecchia) { const g0 = giri; for (let k = 0; k < 10; k++) for (const i of [0, 1, 2]) sync(i); if (giri - g0 > 3) dopo++; vecchia = false; for (let k = 0; k < 4; k++) for (const i of [2, 0, 1]) sync(i); vecchia = true; }   // poi si aggiorna anche lui
    const fermo = cp(drive); { const era = vecchia; vecchia = false; for (const i of [2, 1, 0, 2]) sync(i); vecchia = era; } casi++;
    if (!drive) continue; const l = drive.deleted ? [] : drive.log.map(K), pari = x => { const y = cp(x); if (vecchia) delete y.tolti; return y; };
    if (!dev.every(x => eq(pari(x), pari(drive)))) male('diversi'); if (!eq(fermo, drive)) male('mossi'); if (l.some(x => via.has(x))) male('rientra'); if ([...buoni.keys()].some(x => !l.includes(x))) { male('perso'); if (sua !== seme) nostre++; }
    if (l.length && !l.some(x => via.has(x))) { let v = null; for (const x of drive.log) v = vota(v, Math.round((Date.parse(x[0]) - T0) / 864e5), x[1], 0, x[3]); if (drive.n !== l.length || v.lapsi !== drive.lapsi || v.ultimo !== drive.ultimo || Math.abs(v.s - drive.s) > 1e-6 * v.s || Math.abs(v.d - drive.d) > 1e-6 * v.d) male('stato'); if (v.due !== drive.due) male('due'); }
  } return { casi, tolti, no, primo, rimbalzi: dopo, nostre }; }"""
Q = "() => { const m = Stato.prendi('mem-cr-cr-p'); return m ? [m.log.map(x => x[1]).join(''), m.n, m.due] : null; }"
VOTA = "async v => { Carte.valuta({ c: Stato.prendi('cr-p'), rev: false }, v, 5, 'gira'); await Stato.scritto(); }"
ANNULLA = "async () => { const r = Stato.prendi('mem-cr-cr-p'), k = JSON.stringify(r.log[r.log.length - 1]); Stato.salva(V.annulla(r, k, 0)); await Stato.scritto(); }"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = dispositivo(b, BASE, Drive()); a_mano(pg); pg.evaluate(BANCO)
    r = pg.evaluate(STORIE, False); print('      ', r)
    ok(r['casi'] == 1500 and r['tolti'] > 1000 and not any(r['no'].values()), 'T1 %d storie, %d voti tolti: tre dispositivi uguali e fermi, niente rientra, niente perso, stato e data come chi vota giusto subito' % (r['casi'], r['tolti']))
    r = pg.evaluate(STORIE, True); print('      ', r)
    ok(not r['nostre'] and r['no']['perso'] <= 40 and not any(r['no'][k] for k in ('diversi', 'mossi', 'rientra')), 'T2 un dispositivo sulla versione di prima, poi aggiornato: tutti uguali e fermi, niente rientra; un voto buono si perde solo quando a unire è la versione di prima (%d storie su %d, erano 119)' % (r['no']['perso'], r['casi']))
    r = pg.evaluate("""() => { const { vota, annulla, T0, K, cp } = V; let m = vota(null, 0, 3, T0, 1), via = []; for (let i = 2; i < 200; i++) { m = vota(m, i, 1, T0 + i * 864e5, i); const k = K(m.log[m.log.length - 1]); via.push(cp(m)); m = annulla(m, k, T0 + i * 864e5 + 1); }
      return [m.tolti.length, m.n, m.due, via.slice(-100).filter(x => (UnioneMem.unisci(m, x).log || []).length !== 1).length]; }""")
    ok(r == [100, 1, r[2], 0], 'T3 198 annullamenti: elenco fermo a 100, nessuna delle ultime 100 copie vecchie fa rientrare il voto %s' % r)
    pg.evaluate("async () => { await Stato.salva({ id: 'mz-p', type: 'mazzo', nome: 'P', updatedAt: 0 }); await Stato.salva({ id: 'cr-p', type: 'carta', mazzo: 'mz-p', tipo: 'base', f: 'D?', r: 'R', updatedAt: 0 }); }"); ora(pg)
    for v in (1, 1, 1): pg.evaluate(VOTA, v)
    l = pg.evaluate("() => Stato.prendi('mem-cr-cr-p').log.map(x => JSON.stringify(x))"); pg.evaluate(ANNULLA); q = pg.evaluate(Q); pg.evaluate(VOTA, 1); q2 = pg.evaluate(Q); u = pg.evaluate("() => { const m = Stato.prendi('mem-cr-cr-p'); return new Set(m.log.map(x => JSON.stringify(x)).concat(m.tolti)).size; }")
    ok(len(set(l)) == 3 and q[:2] == ['11', 2] and q2[:2] == ['111', 3] and u == 4, 'T4 tre «Di nuovo» uguali nello stesso secondo: annullato uno restano due, rivotato uguale tornano tre %s %s' % (q, q2))
    r = pg.evaluate("""() => { const { vota, annulla, T0, K } = V, U = UnioneMem.unisci, a = vota(vota(null, 0, 3, T0, 1), 5, 1, T0 + 9, 2), z = annulla(a, K(a.log[1]), T0 + 20), magra = { id: a.id, type: 'memoria', updatedAt: T0 + 30, deleted: true };
      return [U(z, { ...a, deleted: true, updatedAt: T0 + 30 }) === null, U({ ...z, acc: 'x' }, { ...a, acc: 'y' }) === null, U(z, magra) === null, UnioneMem.unisci({ ...z, tolti: 'rotto' }, a) !== undefined]; }""")
    ok(r == [True] * 4, 'T5 memoria eliminata davvero, account diversi e lapide di 30 giorni: vince l’ultima come prima; un campo rovinato non ferma l’unione %s' % r)
    r = pg.evaluate("() => { Stato.unisci([{ id: 'mem-cr-rotta', type: 'memoria', updatedAt: Date.now(), er: 'carta:cr-p', d: 5, s: 3, due: '2026-12-24', ultimo: '2026-12-20', n: 1, lapsi: 0, log: [['2026-12-20', 3]], tolti: { a: 1 } }], 'unisci', true); const m = Stato.prendi('mem-cr-rotta'); return !m || m.tolti === undefined || Array.isArray(m.tolti); }"); ok(r, 'T5 un elenco che non è un elenco non arriva all’app')
    def due(storia):
        d = Drive(); a, c = dispositivo(b, BASE, d), dispositivo(b, BASE, d)
        for x in (a, c): a_mano(x); ora(x); x.evaluate(BANCO)
        a.evaluate("async () => { await Stato.salva({ id: 'mz-p', type: 'mazzo', nome: 'P', updatedAt: 0 }); await Stato.salva({ id: 'cr-p', type: 'carta', mazzo: 'mz-p', tipo: 'base', f: 'D?', r: 'R', updatedAt: 0 }); }")
        for g, v in storia: ora(a, g); a.evaluate(VOTA, v)
        ora(a); sync(a); ora(c); sync(c); return a, c
    def pari(a, c, n=3):
        for i in range(n):
            for x in (a, c): ora(x); sync(x)
        return a.evaluate(Q), c.evaluate(Q)
    for nome, storia in (('già ripassata', [(-20, 3), (-10, 3)]), ('nuova', [])):
        a, c = due(storia); ora(a); a.evaluate(VOTA, 4); vero = a.evaluate(Q); a.context.close(); c.context.close()
        a, c = due(storia); ora(a); a.evaluate(VOTA, 1); x = pari(a, c, 1); ora(a); a.evaluate(ANNULLA); ora(a); a.evaluate(VOTA, 4); r = pari(a, c)
        ok(x[1][0][-1] == '1' and r == (vero, vero), 'T6 carta %s: «Di nuovo» già sull’altro dispositivo, annullato e votato «Facile»: su tutti e due come chi vota giusto subito %s, attesi %s' % (nome, r, vero)); a.context.close(); c.context.close()
        a, c = due(storia); ora(a); a.evaluate(VOTA, 1); pari(a, c, 1); ora(c); c.evaluate(VOTA, 3); ora(a); a.evaluate(ANNULLA); r = pari(a, c); at = ''.join(str(v) for _, v in storia) + '3'
        ok(r[0] == r[1] and r[0][0] == at, 'T6 carta %s: l’altro ha votato «Bene» prima dell’annullamento: resta il suo voto, non quello tolto %s, atteso %s' % (nome, r, at))
        copia = a.evaluate("() => JSON.parse(JSON.stringify(Stato.prendi('mem-cr-cr-p')))")
        ora(a); a.evaluate("async () => { await Stato.elimina('cr-p'); await Stato.scritto(); }"); pari(a, c, 1); ora(c); c.evaluate("async () => { const x = JSON.parse(JSON.stringify(Stato.rec.get('cr-p'))); delete x.deleted; await Stato.salva(x); await Stato.scritto(); }"); r = pari(a, c)
        ok(r[0] == r[1] and r[0][0] == at, 'T6 carta %s: eliminata e rimessa, gli stessi ripassi %s' % (nome, r))
        ora(a); a.evaluate("m => { const k = m.tolti && m.tolti[0]; if (k) { m.log.push(JSON.parse(k)); m.n++; } delete m.tolti; Stato.unisci([m], 'ripristina'); }", copia); r = pari(a, c)
        ok(r[0] == r[1] and at[-1] in r[0][0], 'T6 carta %s: ripristinato un backup col voto sbagliato: i due restano uguali e il voto buono c’è %s' % (nome, r)); a.context.close(); c.context.close()
    b.close()
print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
