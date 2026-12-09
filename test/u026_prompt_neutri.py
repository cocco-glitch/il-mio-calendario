"""U-026 (09/12): i prompt per le AI non portano dati fissi del proprietario
(«semestre filtro di Medicina», elenco «Chimica, Biologia, Fisica»): valgono per
qualsiasi studente e materia (regola ⭐ dell'universalità). Test statico sui sorgenti."""
import pathlib, re, sys
src = pathlib.Path(__file__).resolve().parent.parent / 'src'
falliti = []
def ok(c, m):
    print(('ok ' if c else 'FAIL ') + m)
    if not c: falliti.append(m)
testi = {p: p.read_text(encoding='utf-8') for p in src.rglob('*.ts')}
# 1) nessuna stringa di prompt col semestre filtro di Medicina
hit = [str(p.relative_to(src)) for p, t in testi.items() if re.search(r"semestre filtro di Medicina'|semestre filtro di Medicina\.", t)]
ok(not hit, 'nessun prompt «semestre filtro di Medicina»: %s' % hit)
# 2) nessun ripiego con le materie del proprietario nei prompt
hit = [str(p.relative_to(src)) for p, t in testi.items() if "|| 'Chimica, Biologia, Fisica'" in t]
ok(not hit, 'nessun ripiego «Chimica, Biologia, Fisica»: %s' % hit)
# 3) i prompt di appunti passano dal tutor neutro con la materia dedotta
ap = testi[src / '07-appunti.ts']
ok('const tutorDi = (a: Appunto) => Dominio.promptTutor(Spiega.materia(' in ap and ap.count('content: tutorDi(a)') >= 3, 'flashcard, riassunto e Feynman partono dal tutor con la materia dedotta')
# 4) il tutor non ha più il ramo del proprietario
dom = testi[src / '07-dominio.ts']
corpo = dom[dom.index('function promptTutor'):dom.index('// ---------- §5')]
ok("ruolo === 'owner'" not in corpo, 'promptTutor senza ramo del proprietario')
# 5) lo storico delle simulazioni non scrive una data fissa: legge il piano
sim = testi[src / '07-simulazioni.ts']
ok('Simulazione 3, domenica 22/11' not in sim and 'prossimaSim()' in sim, 'prossima simulazione letta dal piano, non scritta fissa')
print('TUTTO OK' if not falliti else 'FALLITI: %d' % len(falliti))
sys.exit(1 if falliti else 0)
