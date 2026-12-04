"""Libro simulato «Fisiologia umana» (418 pagine PDF) + programma d'esame + verità di riferimento (JSON).
Realismo: copertina, colophon, prefazione e introduzione con numeri romani; indice su 4 pagine con puntini e voci a capo;
numero stampato nella testatina (pari: «N  Fisiologia umana», dispari: «Capitolo X · Titolo  N»); NESSUNA etichetta di pagina
nel PDF; contenuto da p. 1 stampata = p. 13 PDF (scarto +12); bibliografia e indice analitico in fondo."""
import json, os, sys, random
OUT = sys.argv[1]
random.seed(7)
CAP = [
 ("Omeostasi e fisiologia cellulare", [("Il concetto di omeostasi", 6), ("Compartimenti dei liquidi corporei", 8), ("Membrane e trasporto", 10), ("Potenziale di membrana a riposo", 8)]),
 ("Fisiologia del neurone", [("Potenziale d'azione", 10), ("Conduzione dell'impulso nervoso", 7), ("Sinapsi e neurotrasmettitori", 10), ("Integrazione sinaptica", 6)]),
 ("Sistema nervoso centrale", [("Organizzazione del sistema nervoso", 8), ("Sistemi sensoriali", 10), ("Controllo motorio", 9), ("Sistema nervoso autonomo", 8), ("Funzioni cognitive superiori", 7)]),
 ("Muscolo", [("Muscolo scheletrico", 9), ("Accoppiamento eccitazione-contrazione nel muscolo scheletrico", 7), ("Meccanica della contrazione", 7), ("Muscolo liscio", 6)]),
 ("Cuore", [("Elettrofisiologia cardiaca", 10), ("Elettrocardiogramma", 8), ("Ciclo cardiaco", 8), ("Gittata cardiaca e sua regolazione", 8)]),
 ("Circolazione", [("Emodinamica", 8), ("Arterie e pressione arteriosa", 8), ("Microcircolo e scambi capillari", 7), ("Regolazione della pressione arteriosa", 9)]),
 ("Respirazione", [("Meccanica respiratoria", 9), ("Scambi gassosi", 8), ("Trasporto dei gas nel sangue", 8), ("Controllo della respirazione", 7)]),
 ("Rene", [("Filtrazione glomerulare", 9), ("Riassorbimento e secrezione tubulare", 10), ("Concentrazione e diluizione dell'urina", 8), ("Equilibrio acido-base", 9)]),
 ("Apparato digerente", [("Motilità gastrointestinale", 8), ("Secrezioni digestive", 9), ("Digestione e assorbimento", 9), ("Fegato e vie biliari", 7)]),
 ("Sistema endocrino", [("Principi di endocrinologia", 7), ("Asse ipotalamo-ipofisi", 8), ("Tiroide", 7), ("Surrene", 8), ("Pancreas endocrino e glicemia", 8)]),
 ("Metabolismo e termoregolazione", [("Bilancio energetico", 7), ("Termoregolazione", 7), ("Esercizio fisico", 8)]),
 ("Riproduzione", [("Apparato riproduttivo maschile", 7), ("Apparato riproduttivo femminile", 8), ("Gravidanza e allattamento", 8)]),
]
SCARTO = 12
ROM = ['i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x', 'xi', 'xii']
# pagine stampate: apertura del capitolo (1 pagina) + sezioni
voci, p = [], 1   # voci: (num, titolo, pagina stampata, livello)
pagine_cont = {}  # pagina stampata -> (cap, sez, titolo sezione, inizio?)
for ci, (ct, sez) in enumerate(CAP, 1):
    voci.append((str(ci), ct, p, 1)); pagine_cont[p] = (ci, 0, ct, True); p += 1
    for si, (st, n) in enumerate(sez, 1):
        voci.append(('%d.%d' % (ci, si), st, p, 2))
        for k in range(n): pagine_cont[p + k] = (ci, si, st, k == 0)
        p += n
FINE_CONT = p - 1
APP = [("Bibliografia", p, 4), ("Indice analitico", p + 4, 406 - (p + 4) + 1)]
for t, a, n in APP:
    voci.append(('', t, a, 1))
    for k in range(n): pagine_cont[a + k] = (0, 0, t, k == 0)
TOT_STAMP = 406
assert max(pagine_cont) == TOT_STAMP, max(pagine_cont)

FRASI = ["{t}: il meccanismo descritto in questa sezione mantiene costante una variabile fisiologica grazie a un sistema di controllo a feedback negativo.",
 "Nel contesto di {t} il sensore rileva lo scostamento, il centro di integrazione lo confronta con il valore di riferimento e l'effettore lo corregge.",
 "Un esempio clinico di {t} è la risposta dell'organismo a una perdita acuta di volume, che attiva meccanismi nervosi e ormonali.",
 "La grandezza misurata per {t} si esprime in unità del Sistema Internazionale e varia entro un intervallo fisiologico ristretto.",
 "Quando {t} viene alterato oltre la capacità di compenso compare un quadro patologico che il medico deve saper riconoscere.",
 "Le cellule coinvolte in {t} possiedono canali ionici e trasportatori specifici che determinano la loro risposta agli stimoli.",
 "Lo studio di {t} richiede di collegare la struttura microscopica dei tessuti con la funzione osservata a livello di organo.",
 "Per {t} la legge di Fick descrive il flusso netto come proporzionale all'area, al gradiente e inversamente allo spessore.",
 "In laboratorio {t} si valuta con prove funzionali che confrontano il soggetto con valori di riferimento per età e sesso.",
 "Una regola pratica per ricordare {t} è distinguere la fase di innesco, la fase di mantenimento e la fase di risoluzione."]

def testo_pagina(stamp):
    ci, si, st, inizio = pagine_cont[stamp]
    if ci == 0:
        righe = ([st] if inizio else []) + ['%s, %s. Fisiologia umana, %d edizione, pagine %d-%d.' % (random.choice(['Rossi', 'Bianchi', 'Guyton', 'Berne']), random.choice(['A.', 'M.', 'L.']), random.randint(2, 9), random.randint(10, 400), random.randint(401, 900)) for _ in range(10)] \
            if st == 'Bibliografia' else ([st] if inizio else []) + ['%s, %d, %d' % (random.choice(['acetilcolina', 'aldosterone', 'barocettori', 'clearance', 'diastole', 'emoglobina', 'filtrazione', 'gittata', 'insulina', 'potenziale']), random.randint(1, 390), random.randint(1, 390)) for _ in range(14)]
        return righe
    if si == 0:
        return ['Capitolo %d' % ci, st, 'In questo capitolo si studiano: ' + ', '.join(s for s, _ in CAP[ci - 1][1]) + '.']
    righe = (['%d.%d %s' % (ci, si, st)] if inizio else [])
    k0 = (stamp * 3) % len(FRASI)
    for j in range(8): righe.append(FRASI[(k0 + j) % len(FRASI)].format(t=st.lower()) .replace('  ', ' ') + (' (p. %d)' % stamp if j == 7 else ''))
    return righe

def avvolgi(r, n=86):
    out, cur = [], ''
    for w in r.split(' '):
        if len(cur) + len(w) + 1 > n: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return out + [cur]

pagine = []   # liste di righe per pagina PDF
pagine.append(['FISIOLOGIA UMANA', 'Seconda edizione', 'Casa editrice di prova'])
pagine.append(['ii', 'Copyright 2026 Casa editrice di prova. Tutti i diritti riservati.'])
pagine.append(['Prefazione  iii', 'Questo manuale accompagna lo studente di Medicina nel corso di Fisiologia umana.'])
pagine.append(['iv  Fisiologia umana', 'Ogni capitolo si chiude con domande di autovalutazione.'])
# indice: 4 pagine (v-viii), voci a capo per i titoli lunghi
righe_ind = []
for num, t, pst, liv in voci:
    lab = (num + ' ' if num else '') + t
    if liv == 1 and num: lab = 'Capitolo ' + lab
    if len(lab) > 58:
        cut = lab[:58].rfind(' '); righe_ind.append(lab[:cut]); lab = lab[cut + 1:]
    righe_ind.append(lab + ' ' + '.' * max(3, 62 - len(lab)) + ' ' + str(pst))
per = (len(righe_ind) + 3) // 4
for k in range(4):
    blocco = righe_ind[k * per:(k + 1) * per]
    head = ('Indice  ' + ROM[4 + k]) if k % 2 == 0 else (ROM[4 + k] + '  Fisiologia umana')
    pagine.append([head] + (['Indice'] if k == 0 else []) + blocco)
for k in range(4):
    head = ('Introduzione  ' + ROM[8 + k]) if k % 2 == 0 else (ROM[8 + k] + '  Fisiologia umana')
    pagine.append([head, 'La fisiologia studia il funzionamento normale dell organismo umano.', 'Il metodo sperimentale guida ogni capitolo.'])
assert len(pagine) == SCARTO
for stamp in range(1, TOT_STAMP + 1):
    ci, si, st, _ = pagine_cont[stamp]
    capt = CAP[ci - 1][0] if ci else st
    head = ('%d  Fisiologia umana' % stamp) if stamp % 2 == 0 else ('Capitolo %d · %s  %d' % (ci, capt, stamp) if ci else '%s  %d' % (st, stamp))
    corpo = []
    for r in testo_pagina(stamp): corpo += avvolgi(r)
    pagine.append([head] + corpo)

def esc(s): return s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
def pdf(pagine):
    n = len(pagine); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, righe in enumerate(pagine):
        flusso = ' '.join('BT /F1 %d Tf 50 %d Td (%s) Tj ET' % (10 if k else 9, 760 - 15 * k, esc(r)) for k, r in enumerate(righe))
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso.encode('cp1252')), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('cp1252'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return bytes(d)

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'Fisiologia umana.pdf'), 'wb').write(pdf(pagine))
PROGRAMMA = """Università degli Studi di Prova - Corso di Laurea in Medicina e Chirurgia
Insegnamento: Fisiologia umana I (9 CFU) - A.A. 2026/2027
Obiettivi formativi
Lo studente deve comprendere i meccanismi di regolazione delle funzioni dell'organismo.
Programma
Modulo 1 - Fisiologia cellulare: omeostasi, compartimenti dei liquidi corporei, membrane e trasporto, potenziale di membrana a riposo.
Modulo 2 - Neurofisiologia: potenziale d'azione, conduzione dell'impulso nervoso, sinapsi e neurotrasmettitori, integrazione sinaptica; sistemi sensoriali, controllo motorio, sistema nervoso autonomo.
Modulo 3 - Muscolo: muscolo scheletrico, accoppiamento eccitazione-contrazione, meccanica della contrazione, muscolo liscio.
Modulo 4 - Cardiovascolare: elettrofisiologia cardiaca, elettrocardiogramma, ciclo cardiaco, gittata cardiaca; emodinamica, pressione arteriosa e sua regolazione, microcircolo.
Modulo 5 - Respirazione: meccanica respiratoria, scambi gassosi, trasporto dei gas, controllo della respirazione.
Modulo 6 - Rene: filtrazione glomerulare, riassorbimento e secrezione tubulare, concentrazione dell'urina, equilibrio acido-base.
Esclusi dal programma di questo modulo: apparato digerente, endocrinologia, metabolismo e riproduzione (Fisiologia umana II).
Testi consigliati
Fisiologia umana, seconda edizione, capitoli 1-8.
Modalità d'esame
Prova scritta con domande a risposta multipla e colloquio orale."""
open(os.path.join(OUT, 'programma.txt'), 'w', encoding='utf-8').write(PROGRAMMA)
verita = {'scarto': SCARTO, 'pagine_pdf': len(pagine), 'fine_contenuto': FINE_CONT,
          'voci': [{'num': a, 'titolo': b, 'stampata': c, 'livello': d} for a, b, c, d in voci],
          'in_programma': [n for n, _, _, l in voci if n and int(n.split('.')[0]) <= 8 and l == 2 and not (n.startswith('3.') and n in ('3.1', '3.5'))]}
json.dump(verita, open(os.path.join(OUT, 'verita.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(pagine), 'pagine PDF; contenuto fino a p.', FINE_CONT, '; voci', len(voci), '; righe indice', len(righe_ind), '; per pagina', per)
