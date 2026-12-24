"""Parti comuni di carte_sostituite.py e sostituite_ordini.py: la regola vecchia copiata da 952c20c1, i mazzi di prova, l'app aperta su un dispositivo finto."""
import datetime
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, BASE = servi(); err = []; T = [0]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ora(pg, g=0): T[0] += 20; pg.clock.set_fixed_time(datetime.datetime(2026, 12, 24, 10, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=g, seconds=T[0]))
VECCHIA = r"""() => { const K = UnioneMem.chiave, vicino = (a, b) => { const x = norm(a), y = norm(b); return Carte.riscritta(a, b) || Math.min(x.length, y.length) > 3 && (x.includes(y) || y.includes(x)); };
  const eredita = (da, a) => { for (const v of ['', '-r']) { const m = Stato.prendi('mem-cr-' + da.id + v); if (!m || Stato.prendi('mem-cr-' + a.id + v)) continue;
      Stato.salva({ ...m, id: 'mem-cr-' + a.id + v, er: 'carta:' + a.id + (v ? ':r' : '') }, true); Stato.elimina(m.id); } Stato.salva(a, true); Stato.elimina(da.id); };
  window.G = { K, di: f => [...Stato.rec.values()].filter(x => x.type === 'carta' && x.f === f).sort((a, b) => !!a.deleted - !!b.deleted)[0], log: (c, v = '') => { const m = Stato.prendi('mem-cr-' + c.id + v); return m ? m.log.map(K) : []; },
    mazzo: (id, nome) => Stato.salva({ id, type: 'mazzo', nome, updatedAt: 0 }),
    aggiungi(m, f, r) { const id = Carte.idDi(m, [{ f, r }])[0], orf = Stato.tutti('carta', true).filter(c => c.mazzo === m && c.id !== id), prima = Stato.prendi(id); if (prima && prima.f === f && prima.r === r) return;
      const n = { id, type: 'carta', updatedAt: 0, mazzo: m, f, r, tipo: 'base' }; Stato.salva(n, true); const v = prima ? undefined : orf.find(c => norm(c.f) === norm(f) ? vicino(c.r, r) : Carte.riscritta(c.f, f)); if (v) eredita(v, n); },
    vota(f, g, sec = 5) { Carte.valuta({ c: G.di(f), rev: false }, g, sec, 'gira'); const l = Stato.prendi('mem-cr-' + G.di(f).id).log; return K(l[l.length - 1]); } }; }"""
PRONTO = "() => new Promise((s, n) => caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined').then(s, n))"
RIAPRI = '() => { const r = [...Stato.rec].sort((a, b) => a[0] < b[0] ? -1 : 1); Stato.rec.clear(); for (const [k, v] of r) Stato.rec.set(k, v); }'   # alla riapertura le carte arrivano dall’archivio in ordine di id, non di nascita (D)
TOLTE = "() => ImportaCarte.tolte().map(t => [t.c.f, t.voti[0].length, t.al ? t.al.f : null])"
N = 'Che cosa innerva il nervo %s?'
def nuovo(b, d=None):
    T[0] = 0; pg = dispositivo(b, BASE, d or Drive()); a_mano(pg); ora(pg); pg.evaluate(VECCHIA); pg.evaluate(PRONTO); return pg
def fila(pg):
    pg.evaluate("() => G.mazzo('mz-n', 'Nervi cranici')")
    for i, (n, r, voti) in enumerate((('I', 'Olfatto', []), ('II', 'Vista', [3]), ('III', 'Muscoli retti superiore, inferiore e mediale', [3, 2]), ('IV', 'Obliquo superiore', [1]), ('V', 'Faccia', [3]), ('VI', 'Retto laterale', [4]))):
        ora(pg, -20 + i * 2); pg.evaluate("([f, r]) => G.aggiungi('mz-n', f, r)", [N % n, r])
        for g in voti: ora(pg, -20 + i * 2); pg.evaluate("([f, g]) => G.vota(f, g)", [N % n, g])
    ora(pg)
def esito(): print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
