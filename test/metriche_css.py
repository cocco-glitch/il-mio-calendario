"""Fase D2 (03/12/2026): metriche del CSS a cricchetto (docs/REDESIGN-AUDIT.md §6). Contano solo i valori letterali,
non i token var(--…). Ogni numero può solo scendere: se scende, abbassa il tetto qui e in CONSTRAINTS.md.
  python3 test/metriche_css.py"""
import os, re, sys
QUI = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(QUI, '..', 'public', 'style.css'), encoding='utf-8').read()
s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
decl = [(p, v.strip()) for p, v in re.findall(r'([\w-]+)\s*:\s*([^;{}]+)', s)]
lett = lambda prop: {v for p, v in decl if p == prop and 'var(' not in v}
tempi = ' '.join(v for p, v in decl if p in ('transition', 'animation', 'transition-duration', 'animation-duration') and 'infinite' not in v)
k = re.findall(r'@keyframes\s+([\w-]+)', s)
M = {
    'hex fuori dai token': sum(len(re.findall(r'#[0-9a-fA-F]{3,8}\b', v)) for p, v in decl if not p.startswith('--')),
    'durate letterali (no cicli infiniti)': len(set(re.findall(r'(?<![\w.-])(\d*\.?\d+m?s)\b', tempi)) - {'.01ms'}),
    'curve cubic-bezier diverse': len(set(re.findall(r'cubic-bezier\([^)]*\)', s))),
    'raggi letterali diversi': len({v for v in lett('border-radius') if v not in ('50%', '0')}),
    'font-size diversi': len({v for p, v in decl if p == 'font-size'}),
    'box-shadow diverse': len({v for p, v in decl if p == 'box-shadow'}),
    'z-index letterali diversi': len(lett('z-index')),
    'keyframes doppi': len({x for x in k if k.count(x) > 1}),
    '!important': s.count('!important'),
}
TETTO = {   # 13/12 R13 A (U-099/U-100): hex 88 → 53 (accento con --su-accento, risposte del quiz e premio sui token), ombre 26 → 20 (vetro e alone tolti dai pulsanti); 03/12 D2 passo 2 (neon Vivace + ombre sui livelli --elev-* + font fuori scala); passo 1 (la durata rimasta è il timer lineare di 1 s); prima: hex 95, durate 26, curve 5, raggi 27, font 30, ombre 30, z 19, doppi 3, important 19
    'hex fuori dai token': 53, 'durate letterali (no cicli infiniti)': 1, 'curve cubic-bezier diverse': 4,
    # 1/1, font-size 24 -> 25: .segno (font-size 0) nasconde il segno di una formula lasciandolo nella copia. Provato
    # prima a non aggiungere niente: (a) riusare .solo-lettori, che pero ritaglia il testo fuori dal riquadro e su
    # WebKit, il motore dell'iPad, potrebbe non finire negli appunti: qui WebKit non c'e e non si puo misurare;
    # (b) togliere un font-size gia presente per restare a 24: nessuno e ridondante, e unificare 17px con 18px
    # cambierebbe l'aspetto di sei elementi, fuori da questa correzione. Scartato anche lo stile scritto dentro il
    # tag, che aggirerebbe il cricchetto invece di rispettarlo.
    'raggi letterali diversi': 1, 'font-size diversi': 25, 'box-shadow diverse': 20, 'z-index letterali diversi': 7,
    'keyframes doppi': 0, '!important': 19,
}
ko = 0
for n, v in M.items():
    ok = v <= TETTO[n]; ko += not ok
    print('  %s  %-38s %3d (tetto %d)' % ('ok' if ok else 'FAIL', n, v, TETTO[n]))
print('TUTTO OK' if not ko else ' FAIL metriche CSS salite'); sys.exit(1 if ko else 0)
