"""Libri, piani e fonti inventati per legami.py: due materie (biologia in italiano, economics in inglese), un argomento ogni 2 pagine.
Le fonti dicono le stesse cose del libro con altre frasi. Dati di prova, nessun testo di libri veri."""
IT = {
    'La fotosintesi': (['Luce e clorofilla', 'Ciclo di Calvin'], 'clorofilla cloroplasto tilacoide stroma anidride carbonica glucosio luce fotoni ossigeno pigmento foglia ciclo Calvin'),
    'La divisione cellulare': (['Mitosi', 'Fuso mitotico'], 'mitosi fuso mitotico cromosomi centromero profase metafase anafase telofase citodieresi cromatidi divisione cellulare nucleo'),
    'Il trasporto di membrana': (['Diffusione', 'Pompa sodio potassio'], 'membrana fosfolipidi diffusione osmosi pompa sodio potassio gradiente canale proteico trasporto passivo attivo soluto'),
    'La digestione': (['Enzimi digestivi', 'Assorbimento intestinale'], 'digestione stomaco intestino enzimi digestivi amilasi pepsina bile villi assorbimento intestinale pancreas chimo'),
    'Il sistema immunitario': (['Anticorpi', 'Linfociti'], 'anticorpi linfociti antigene macrofagi immunitario vaccino memoria infiammazione plasmacellule fagocitosi difesa patogeno'),
}
EN = {
    'Supply and demand': (['Market equilibrium', 'Price elasticity'], 'supply demand equilibrium price elasticity curve quantity market buyers sellers surplus shortage'),
    'Inflation': (['Consumer price index', 'Purchasing power'], 'inflation consumer price index purchasing power basket deflation wages indexing hyperinflation money cost'),
    'International trade': (['Comparative advantage', 'Tariffs'], 'trade comparative advantage tariffs exports imports quota specialization country goods protectionism absolute'),
    'Banking': (['Reserve requirement', 'Money multiplier'], 'bank deposits loans reserve requirement money multiplier assets liabilities solvency lending balance sheet'),
    'Unemployment': (['Labor force', 'Cyclical unemployment'], 'unemployment labor force cyclical frictional structural jobs workers recession participation seasonal hiring'),
}
ALTRO = {'it': 'rivoluzione monarchia trattato assedio dinastia impero battaglia feudo sovrano congresso colonie alleanza', 'en': 'symphony melody harmony orchestra composer rhythm opera violin sonata concerto tempo chord'}
FRASI = {'it': ('Nel testo si spiega che %s e %s sono in relazione con %s.', 'Quando %s cambia, anche %s ne risente, come si vede per %s.', 'Lo studio di %s richiede di conoscere %s e per questo si parte da %s.', 'Una prova con %s mostra che %s non dipende dal solo %s.'),
         'en': ('The text explains that %s and %s are related with %s.', 'When the %s changes, the %s is affected for the same reason as the %s.', 'The study of %s starts from the %s and from the %s.', 'A test for the %s shows that the %s and the %s are linked.')}
def pagina(titolo, parole, lin, giro):
    """Una pagina di ~110 parole: titolo e frasi che girano sulle parole dell'argomento; `giro` cambia frasi e ordine."""
    p = parole.split(); r = [titolo]
    for i in range(9): r.append(FRASI[lin][(i + giro) % 4] % tuple(p[(i * 3 + giro * 5 + k * (1 + giro % 2)) % len(p)] for k in range(3)))
    return r
def libro(arg, lin):
    """Pagine del libro del piano e unità: [(titolo, concetti, [da, a])]."""
    pp, uu = [], []
    for t, (con, par) in arg.items(): uu.append((t, con, [len(pp) + 1, len(pp) + 2])); pp += [pagina(t, par, lin, 0), pagina(con[1], par, lin, 1)]
    return pp + [pagina('Appendice' if lin == 'it' else 'Appendix', ALTRO[lin], lin, g) for g in range(4)], uu
def fonte(arg, t, lin, n=1):
    """Dispensa: una pagina d'altro, poi una pagina sull'argomento, scritta in un altro modo."""
    con, par = arg[t]; return [pagina('Dispensa %d' % n if lin == 'it' else 'Handout %d' % n, ALTRO[lin], lin, n), pagina(' '.join(con), par, lin, 2 + n)]
def altro(lin, n): return [pagina('Capitolo %d' % n if lin == 'it' else 'Chapter %d' % n, ALTRO[lin], lin, n), pagina('Seguito' if lin == 'it' else 'More', ALTRO[lin], lin, n + 7)]
