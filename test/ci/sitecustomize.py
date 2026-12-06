# test/ci/sitecustomize.py — R15 U-038 (06/12): aggancio per la CI, caricato da Python all'avvio se test/ci è in PYTHONPATH.
# Non cambia nessun test e senza la variabile non fa nulla.
#   IMC_BROWSER=webkit|firefox  i test che chiamano p.chromium.launch() usano quel motore (accorgimento 1: l'iPad è WebKit).
#                               I test che aprono una sessione CDP (gesti, prestazioni) funzionano solo con Chromium.
import os

B = os.environ.get('IMC_BROWSER', '')
if B and B != 'chromium':
    try:
        if B not in ('webkit', 'firefox'): raise ValueError('IMC_BROWSER sconosciuto: ' + B)
        from playwright.sync_api._generated import Playwright
        Playwright.chromium = property(lambda self: getattr(self, B))
    except Exception as e:   # l'aggancio non deve mai rompere un test: lo dice e lascia fare
        print('aggancio IMC_BROWSER non attivo:', e)
