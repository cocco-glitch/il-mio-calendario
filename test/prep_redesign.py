# Redesign 9 (15/12): pannello Preparazione a 360 px con i dati veri del proprietario.
# Prima: «Studia ATP come moneta energetica» / «Verifica ATP come …» ripetevano il titolo della voce in ogni pulsante (2 righe
# ciascuno), «1 domande», data «2027-01-10», triangoli nativi; foglio alto 3911 px. Ora: «Studia» · «Verifica» su una riga
# (nome intero nell'aria-label), plurale giusto, data in italiano, freccia dell'app.
import re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    # 22/12: un esame di prova a +20 giorni; dal 12/01/2027 nei dati veri non resta nessun appello futuro e la tessera non c'è
    pg.evaluate("() => { Stato.salva({ id: 'esame-prova-prep', type: 'esame', updatedAt: 1, nome: 'Esame di prova', data: ymd(piuGiorni(new Date(), 20)) }); disegna(); }")
    pg.locator('.og-tessera[aria-label$="apri la preparazione"]').first.click(); pg.locator('.preparazione ol > li').first.wait_for(timeout=20000)   # 19/12: fuori sessione «Preparazione» si apre dalla tessera dell'esame
    r = pg.evaluate("""() => { const d = document.querySelector('.preparazione'), voci = [...d.querySelectorAll('ol > li')];
      return { n: voci.length, testo: d.innerText,
        pulsanti: voci.map(li => [...li.querySelectorAll('button')].map(b => [b.textContent.trim(), b.getAttribute('aria-label') || '', Math.round(b.getBoundingClientRect().top)])),
        titoli: voci.map(li => li.querySelector('strong').textContent),
        triangoli: [...d.querySelectorAll('summary')].filter(s => getComputedStyle(s).display === 'list-item').length,
        oriz: d.scrollWidth > d.clientWidth + 1 } }""")
    ok(r['n'] >= 3, '%d lacune in elenco' % r['n'])
    ok(all(all(x[0] in ('Studia', 'Verifica') for x in ps) for ps in r['pulsanti']), 'i pulsanti dicono solo l\'azione (%s)' % r['pulsanti'][0])
    ok(all(all(x[1] == x[0] + ' ' + t for x in ps) for ps, t in zip(r['pulsanti'], r['titoli'])), 'il nome intero del concetto resta nell\'aria-label')
    ok(all(len(set(x[2] for x in ps)) <= 1 for ps in r['pulsanti']), 'Studia e Verifica sulla stessa riga')
    ok(not re.search(r'\b1 domande\b', r['testo']), 'niente «1 domande»')
    ok(not re.search(r'\d{4}-\d{2}-\d{2}', r['testo']), 'nessuna data in formato AAAA-MM-GG')
    ok(r['triangoli'] == 0, 'nessun triangolo nativo (%d)' % r['triangoli'])
    ok(not r['oriz'], 'niente scorrimento orizzontale a 360 px')
    ctx.close(); b.close()
print('TUTTO OK prep_redesign' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
