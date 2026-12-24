"""Coppie che si somigliano e sono diverse: nessuna deve passare per l'altra (24/12/2026, richiesta di B). Accettare una risposta sbagliata è peggio che bocciarne una giusta.
Ogni coppia nei due versi, con articoli, virgolette, parentesi, apostrofi e trattini cambiati, in italiano e in inglese; e il controllo opposto: con gli stessi abiti la risposta giusta passa.
Il giudice è quello dei completamenti (07-giudizioquiz.ts), usato anche dal revisore AI e dalle flashcard «Scrivi la risposta»."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
COPPIE = [x.split('|') for x in '''Na+|K+;Ca2+|Ca+;Ca²⁺|Ca⁺;Fe2+|Fe3+;Na+|Na;Cl-|Cl;OH-|OH;H+|H-;D1|D2;5-HT1A|5-HT2A;5-HT2A|5-HT2C;GABA-A|GABA-B;GABA-A|GABA;beta-1|beta-2;β1|β2;α1|β1;α|β;IgA|IgG;IgM|IgG;T3|T4;C3|C5;B1|B12;mitosi|meiosi;adenina|adenosina;timina|tiamina;citosina|citidina;ipotensione|ipertensione;ipo-tensione|iper-tensione;ipoglicemia|iperglicemia;glicogenolisi|glicogenosintesi;glicolisi|glicogenolisi;lipasi|lipolisi;necrosi|necrasi;fibrosi|fibrasi;trombosi|trombasi;amilasi|amilosio;lattasi|lattosio;saccarasi|saccarosio;p < 0,05|p > 0,05;p<0,05|p≥0,05;p<0,05|p≤0,05;p<0,05|p=0,05;p < 0,05|p < 0,5;n = 20|n = 200;10^3|10^-3;10³|10⁻³;10³|10²;10³|103;5 mg|5 µg;5 mg|5 g;5 mg|5 Mg;5 mg/kg|5 mg;1,5|15;1,5|-1,5;0,05|0,5;1/2|2/1;5'-3'|3'-5';afferente|efferente;endocitosi|esocitosi;anabolismo|catabolismo;simpatico|parasimpatico;simpatico|para-simpatico;reversibile|irreversibile;reversibile|non reversibile;tipico|atipico;tipica|a-tipica;normale|anormale;sinistra|destra;induzione|deduzione;arteria polmonare|vena polmonare;tipo I|tipo II;tipo 1|tipo 2;vitamina A|vitamina D;banda A|banda I;epatite A|epatite B;stadio 1|stadio 2;nervo VII|nervo VIII;Aa|aa;AA|Aa;CO|Co;CO2|CO;NO|NO2;H2O|H2O2;SO4^2-|SO3^2-;l'errore di tipo I|l'errore di tipo II;mitosis|meiosis;adenine|adenosine;thymine|thiamine;hypotension|hypertension;hypo-tension|hyper-tension;afferent|efferent;glycolysis|glycogenolysis;lactase|lactose;absorption|adsorption;ileum|ilium;Hooke's law|Hook's law;Boyle's law|Charles's law;type I error|type II error;typical|atypical;symptomatic|asymptomatic;the A band|the I band;A|the I;reversible|irreversible;un'aldeide|un chetone;l'anione|il catione;anione|l'-anione;A-|A+;A+|A;AB|A;AB|A-B;O|0;-|+;+|-;Rh+|Rh-;Rh positivo|Rh negativo;B-|B+;5%|5‰;5%|0,5%;pre-sinaptico|post-sinaptico;pre-mRNA|mRNA;co-trasporto|trasporto;anti-inflazione|inflazione;ex-post|ex-ante;S-A|S-B;L-DOPA|D-DOPA;L-dopa|dopa;cis-|trans-;d'Ohm|d'Ampère;la|il;una|un;uno|una'''.replace('\n','').split(';')]
ABITI = ['{}', '{}.', '«{}»', '“{}”', '"{}"', "'{}'", '({})', ' {} ', 'la {}', 'il {}', "l'{}", 'l’{}', 'un {}', 'un’{}', 'the {}', 'an {}', 'La {}', 'THE {}']
FRA_LETTERE = r'(?<=[^\W\d_])-(?=[^\W\d_])'   # il meno di Cl- o di -1,5 è un segno: toglierlo cambia la risposta, il trattino di GABA-A no
FORME = [lambda s: s, lambda s: s.replace("'", '’'), lambda s: re.sub(FRA_LETTERE, ' ', s), lambda s: s.replace('-', '–'), lambda s: s.replace('-', '−'), lambda s: s.replace(' ', '')]
casi, giuste = set(), set()
for a, b in COPPIE:
    forme = FORME + ([str.upper, str.lower] if a.lower() != b.lower() and a.upper() != b.upper() else [])   # Co e CO: maiuscolare l'uno dà l'altro
    for chiave, altra in ((a, b), (b, a)):
        for abito in ABITI:
            for f in forme: casi.add((chiave, abito.format(f(altra)))); casi.add((abito.format(chiave), f(altra)))
            for f in FORME[:5]: giuste.add((chiave, abito.format(f(chiave))))
VOTA = """async ([casi, conP]) => { const P = await caricaProblemi(); return casi.filter(([k, v]) => GiudizioQuiz.giusta(v, { a: [k], q: 'Il termine è ……' }, conP ? P : undefined)); }"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(bypass_csp=True, service_workers='block').new_page(); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    casi, giuste = sorted(casi), sorted(giuste)
    for con in (True, False):
        r = pg.evaluate(VOTA, [[list(x) for x in casi], con]); ok(len(casi) > 20000 and not r, '%d coppie, %d prove%s: accettate per sbaglio %d %s' % (len(COPPIE), len(casi), '' if con else ' senza quiz-problemi.js', len(r), r[:12]))
    si = {tuple(x) for x in pg.evaluate(VOTA, [[list(x) for x in giuste], True])}; no = [x for x in giuste if x not in si]; ok(len(giuste) > 5000 and not no, 'le stesse risposte giuste, con gli stessi abiti: %d, bocciate %d %s' % (len(giuste), len(no), no[:14]))
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
