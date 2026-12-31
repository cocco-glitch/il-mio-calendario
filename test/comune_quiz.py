"""Un quiz HTML come quelli veri (18 domande, un disegno, citazioni), fatto dal generatore del progetto (studio/strumenti/quiz) in una cartella temporanea. Contenuti inventati, italiano e inglese.
26/12/2026: spiegazioni.py e quizapp.py leggevano un quiz da /home/claude, che altrove non esiste: il primo si saltava e il secondo taceva, anche in CI."""
import json, os, shutil, subprocess, sys, tempfile

MOTORE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio', 'strumenti', 'quiz')
# (domanda, giusta, quattro sbagliate): la giusta è sempre la prima nei dati, il motore la mescola
_SCELTE = [('Che cosa misura la mediana di un campione?', 'Il valore centrale', ['La somma dei valori', 'Il valore massimo', 'La distanza dalla media', 'Il numero dei casi']),
           ('What does a demand curve show?', 'Quantity bought at each price', ['The cost of labour', 'The profit of a firm', 'The tax on imports', 'The number of sellers'])]
_VUOTI = [('Un catalizzatore …… l’equilibrio di una reazione.', 'non sposta', 'sposta'), ('When supply rises and demand is fixed, the price …… .', 'falls', 'rises')]
DOMANDE = [{'t': 'mcq', 'q': '%s (n. %d)' % (q, i + 1), 'giusta': g, 'sbagliate': s} for i in range(12) for q, g, s in [_SCELTE[i % 2]]] \
        + [{'t': 'fill', 'q': '%s (n. %d)' % (q, i + 13), 'giusta': g, 'sbagliate': [s]} for i in range(6) for q, g, s in [_VUOTI[i % 2]]]


def _js(d, i):
    x = {'t': d['t'], 'lv': 'Sbarramento' if d['t'] == 'mcq' else 'Completamento', 'q': d['q'], 'r': 'Libro inventato, p. 1', 'e': ['Passo inventato.', 'In sintesi: ' + d['giusta'] + '.'], 'ew': ['Errore inventato.'] * len(d['sbagliate']),
         'x': {'cit': [{'t': 'Frase inventata n. %d.' % (i + 1), 'f': 'Libro inventato, p. 1', 'l': 'https://example.com/#page=1'}], 'cl': ''}}
    x.update({'o': [d['giusta']] + d['sbagliate'], 'c': 0} if d['t'] == 'mcq' else {'a': [d['giusta']], 'show': d['giusta']})
    if i == 0: x['img'] = [{'s': 'riga', 'cap': 'Una riga', 'f': 'disegno inventato'}]
    return json.dumps(x, ensure_ascii=False)


def crea():
    """Il testo HTML del quiz. Se il generatore manca o si rompe solleva l'errore: mai un salto."""
    d = tempfile.mkdtemp(prefix='imc-quiz-')
    try:
        m = os.path.join(d, 'motore'); shutil.copytree(MOTORE, m); c = os.path.join(d, 'dati'); os.makedirs(c)   # build.py scrive accanto a sé: si usa una copia
        with open(os.path.join(c, 'd.js'), 'w', encoding='utf-8') as f:
            f.write('var M = {"Libro inventato, p. 1": [["Libro p. 1", "https://example.com/#page=1"]]};\nvar IMG = { riga: \'<svg viewBox="0 0 10 10" xmlns="http://www.w3.org/2000/svg"><path d="M0 5h10" stroke="currentColor"/></svg>\' };\nvar q = { questions: [\n' + ',\n'.join(_js(x, i) for i, x in enumerate(DOMANDE)) + '\n]};\n')
        with open(os.path.join(c, 'meta.json'), 'w', encoding='utf-8') as f: json.dump({'out': 'quiz.html', 'title': 'Quiz inventato', 'eyebrow': 'Prova', 'h1': 'Quiz inventato', 'focus': 'Statistica, economia, chimica', 'src': 'Fonti inventate', 'data': ['d.js']}, f)
        subprocess.run([sys.executable, os.path.join(m, 'build.py'), os.path.join(c, 'meta.json')], check=True, capture_output=True)
        with open(os.path.join(m, 'out', 'quiz.html'), encoding='utf-8') as f: return f.read()
    finally: shutil.rmtree(d, ignore_errors=True)


def di(testo):
    """La domanda mostrata, cercata dal testo."""
    return next(x for x in DOMANDE if x['q'].split('……')[-1].strip() in testo.replace('\xa0', ' '))
