"""Stato del simulatore: processi vivi, richieste in attesa del modello simulato, giri finiti. «LOTTO PRONTO» quando ogni processo vivo
aspetta una risposta (nessuno sta ancora lavorando): è il momento di lanciare un sottoagente sul lotto. Con --aspetta N attende fino a N s."""
import glob, json, os, sys, time
QUI = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.abspath(os.path.join(QUI, '..', '..', 'artifacts', 'sim'))
def vivo(pid):
    try: os.kill(pid, 0); return not open('/proc/%d/stat' % pid).read().split()[2] == 'Z'
    except Exception: return False
def stato():
    pids = {os.path.basename(f)[:-4]: int(open(f).read()) for f in glob.glob(os.path.join(SIM, 'log', '*.pid'))}
    vivi = sorted(k for k, p in pids.items() if vivo(p))
    att = sorted(f for f in glob.glob(os.path.join(SIM, 'attesa', '*.json')) if not os.path.exists(os.path.join(SIM, 'cache', os.path.basename(f)[:-5] + '.txt')))
    chi = {}
    for f in att:
        try: chi[json.load(open(f, encoding='utf-8'))['etichetta']] = os.path.basename(f)
        except Exception: pass
    return vivi, att, chi
fino = time.time() + (int(sys.argv[sys.argv.index('--aspetta') + 1]) if '--aspetta' in sys.argv else 0)
while True:
    vivi, att, chi = stato(); pronto = bool(vivi) and all(v in chi for v in vivi)
    if pronto or not vivi or time.time() >= fino: break
    time.sleep(3)
print('vivi %d · in attesa %d · cache %d · %s' % (len(vivi), len(att), len(glob.glob(os.path.join(SIM, 'cache', '*.txt'))),
      'LOTTO PRONTO' if pronto else ('TUTTI FINITI' if not vivi else 'al lavoro: ' + ', '.join(v for v in vivi if v not in chi))))
for f in att: print('  ', os.path.relpath(f, SIM), os.path.getsize(f), 'B')
