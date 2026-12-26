"""24/12/2026 (chiesto da B per l'uscita): schermo bloccato o telefonata (N40) mentre la figura è aperta, voce del dispositivo.
WebKit svuota la coda senza mandare eventi. La voce finta è quella di voce_sospesa.py, la lezione con le figure quella di figura_voce.py.
- F1 figura aperta da Wind, la voce sparisce: «Riprendi» sullo stesso paragrafo, la figura e lo sfondo scurito si tolgono, niente riparte da sé, nessuna sorveglianza accesa;
- F2 «Riprendi»: rilegge quel paragrafo dall'inizio, la figura si riapre quando Wind la nomina, e si arriva a «Finito»;
- F3 figura aperta dallo studente: resta aperta mentre la voce è ferma, e dopo «Riprendi» la lettura arriva in fondo;
- F4 figura aperta e tocco sulla barra: la figura di Wind si toglie, la voce legge il paragrafo toccato e lo schermo segna quello.
Italiano e inglese, telefono e iPad. Su un iPhone vero non è provato. Uso: python3 test/figura_sospesa.py"""
import os
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read(); _v = open(os.path.join(QUI, 'voce_sospesa.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
import textwrap
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')])
exec(_v[_v.index('VOCE_WK = '):_v.index('PP = [')]); exec('\n'.join(r for r in _v.split('\n') if r.startswith(('TIMER = ', 'VEGLIE = '))))
STATO = "() => ({ n: document.querySelector('.lz-voce-n').textContent, tasto: document.querySelector('[data-az=pausa]').textContent, parla: LezioneVoce.parla, fig: document.querySelectorAll('.lz-apre').length, veli: document.querySelectorAll('.lz-velo').length, dette: __udito.length })"
NE_PARLA = "() => !!document.querySelector('.lz-apre') && /Fig/.test(__udito.at(-1)?.t) && !__udito.at(-1).intero"; RIPRENDI = "() => document.querySelector('[data-az=pausa]').textContent === 'Riprendi'"; FINITA = "() => document.querySelector('.lz-voce-n').textContent === 'Finito'"
PREME = "() => document.querySelector('[data-az=pausa]').click()"
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def lezione(L, w, hh):
        ctx, pg = apri(L, w, hh, sistema=True, altro=['window.__opz = { ms: 14 }', VOCE_WK, TIMER]); aspetta(pg, NE_PARLA, 30000); return ctx, pg
    for L, w, hh in ((IT, 390, 780), (EN, 1180, 742)):
        nome = '%d×%d' % (w, hh); ctx, pg = lezione(L, w, hh); prima = pg.evaluate(STATO); frase = pg.evaluate("() => { __sospendi(); return __udito.at(-1).t; }"); aspetta(pg, RIPRENDI, 6000); aspetta(pg, "() => !document.querySelector('.lz-apre')", 3000); x = pg.evaluate(STATO)
        ok(x['n'] == prima['n'] and not x['parla'] and x['fig'] == x['veli'] == 0, 'F1 %s: %s → %s' % (nome, prima, x))
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now()") + 2500); v = pg.evaluate(VEGLIE); ok(pg.evaluate(STATO) == x and v == 0, 'F1 %s: dopo 2,5 s niente riparte da sé, sorveglianze accese %d' % (nome, v))
        pg.evaluate(PREME); aspetta(pg, NE_PARLA, 15000); y = pg.evaluate(STATO); dopo = pg.evaluate("n => __udito.slice(n).map(u => u.t)", x['dette']); aspetta(pg, FINITA, 40000)
        ok(y['n'] == prima['n'] and dopo[-1] == frase and pg.evaluate("n => __udito.slice(n).every(u => u.intero)", x['dette']) and pg.evaluate(VEGLIE) == 0 and not pg.perr, 'F2 %s: ripresa su «%s», figura riaperta alla stessa frase, poi Finito %s' % (nome, y['n'], pg.perr[:1])); ctx.close()
    # F3
    ctx, pg = apri(IT, 390, 780, sistema=True, altro=['window.__opz = { ms: 30 }', VOCE_WK, TIMER]); aspetta(pg, "() => __udito.length > 1 && !__udito.at(-1).intero && [...document.querySelectorAll('.lz-testo .lz-rim')].some(r => r.fig?.i)", 30000); pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()"); a = pg.evaluate(STATO)
    pg.evaluate("() => __sospendi()"); aspetta(pg, RIPRENDI, 6000); x = pg.evaluate(STATO); pg.evaluate(PREME); aspetta(pg, FINITA, 60000); ok(a['fig'] == x['fig'] == 1 and x['n'] == a['n'] and not pg.perr, 'F3 aperta dallo studente: %s → %s, poi Finito %s' % (a, x, pg.perr[:1])); ctx.close()
    # F4
    for L, w, hh in ((IT, 390, 780), (EN, 1180, 742)):
        ctx, pg = lezione(L, w, hh); n = pg.evaluate("() => __udito.length"); pg.evaluate("() => { const t = document.querySelector('.lz-traccia'), r = t.firstElementChild.getBoundingClientRect(); for (const k of ['pointerdown', 'pointerup']) t.dispatchEvent(new PointerEvent(k, { bubbles: true, clientX: r.x + r.width / 2, clientY: r.y + 2, pointerId: 1 })); }")
        aspetta(pg, "() => __udito.length > %d" % n, 8000); x = pg.evaluate(STATO); t = pg.evaluate("() => [__udito.at(-1).t, document.querySelector('.lz-testo p').textContent]"); ok(x['n'].startswith('Paragrafo 1 ') and t[1].strip()[:15] == t[0].strip()[:15] and x['fig'] == x['veli'] == 0 and not pg.perr, 'F4 %d×%d, barra: %s, si sente «%s» %s' % (w, hh, x, t[0][:30], pg.perr[:1])); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
