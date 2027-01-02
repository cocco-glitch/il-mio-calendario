#!/usr/bin/env python3
"""Pre-push rapido (audit 17/12, P2-14): prima di ogni `git push`, in meno di 3 minuti, i controlli che più probabilmente
cadono per i file cambiati. Non sostituisce la CI (tutti gli E2E in 6 gruppi): ferma prima i rossi più probabili.

Cosa gira, in quest'ordine; un rosso in 1 e 2 (controlli brevi) o nella velocità ferma tutto prima delle prove lunghe:
  1. tipi (`tsc --noEmit`), in parallelo a 2;
  2. con `test/tutti.sh` (SOLO=...), che fa la build e giudica ogni test come in CI:
     suite Node, tutti i test .mjs, i cricchetti statici veloci;
  3. la velocità, da sola, poi gli E2E legati ai file cambiati (LEGATI: sempre) e quelli scelti per i file cambiati, finché sta nel tempo (`--budget`, 150 s; se i test toccati lo superano, i vicini hanno comunque 300 s). Da hook, su un ramo, anche i vicini rispetto a main:
     prima i test toccati nel diff, poi quelli con più punti. Punti di un test per un file sorgente cambiato:
       - 3 per ogni commit della storia recente che ha cambiato insieme il file e il test (co-modifica);
       - 2 se il test nomina il file (es. «07-calpilota.ts» nella docstring);
       - 1 per ogni nome globale del file (Studio, PianiAI…) usato dal test, pesato per rarità (un nome usato da tutti vale ~0).
Quale diff: da hook, i commit che stai spingendo (riga di git su stdin); a mano, `origin/main...HEAD` o la base data.
Si salta: `git push --no-verify`, oppure PREPUSH=0. Senza file di codice cambiati (solo docs) esce subito.

Uso a mano:  python3 scripts/prepush.py [base] [--fino rev] [--budget 150] [--elenco]
             base..fino (default: origin/main...HEAD); --elenco mostra la scelta senza eseguire; --fino serve a misurarla sul passato.
Hook:        .githooks/pre-push (lancia `prepush.py --gancio`), attivato da `npm install` (script «prepare»: git config core.hooksPath .githooks).
"""
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZERI = '0' * 40
TESTI = os.path.join(RADICE, 'test')   # cartella dei test letti per i punti (la misura retrospettiva la sposta)
TEMPI = ('prestazioni',)   # misurano millisecondi: girano senza niente accanto, e per prime
ARTEFATTO = {'artefatto_build'}   # test Node che ricostruiscono dist-artefatto
GUIDA = 'src/su-richiesta/07-aiuti.ts'   # se cambia, girano tutti i test che ne leggono i testi (Aiuti.guida, novita, ELENCO…)
SEMPRE = ('forma_dati', 'v065_ecosistema', 'u072_percorsi_altro')   # con qualunque file dell'app cambiato (23 s + pochi secondi): la forma dei dati e il giro quiz → piano → errori → carte → «Annulla» (24/12: rosso in CI, non scelto qui); 25/12: i percorsi «Altro › …» scritti nei testi (1 s), che si rompono anche se cambia il titolo di una scheda
LARGHI = ['salto_in_ci', 'cricchetto_popup', 'cricchetto_indirizzi', 'claude_chiave', 'k18_dati_account', 'v046_gateway', 'nb2_allinea', 'motore_piano', 'blocco_chiuso']   # 01/01 (N127, sì di B): leggono tutti i test o tutti i sorgenti, quindi cadono per qualunque file e coi punti non si prevede; salto_in_ci (1 s) era rosso solo in CI. Circa 47 s, fuori dal tempo delle prove vicine, che restano quelle di prima
STATICI = ['pesi_chunk', 'metriche_css', 'mascotte_novita', 'cricchetto_attese', 'cricchetto_deboli', 'cricchetto_stili', 'csp'] + LARGHI   # 0–4 s l'uno (cricchetto_deboli ~1 s: 2 rossi in CI nella settimana del 14-21/12, SCOUT 18 n. 1), prendono i rossi «di forma»; pesi_chunk (25/12): un pezzo oltre il tetto passava, `prestazioni` entra solo a punti
CODICE = re.compile(r'^(src/|public/|test/|scripts/|\.githooks/|build\.mjs$|chunks\.json$|tsconfig\.json$|07-SUITE|package\.json$)')
APP = re.compile(r'^(src/|public/|build\.mjs$|chunks\.json$|tsconfig\.json$)')   # ciò che cambia l'app: allora si misura la velocità
STORIA = 1500   # commit guardati per le co-modifiche (~38 giorni di lavoro al ritmo di dicembre)
# File usati da più schermate: questi test girano sempre quando cambiano (24/12: il giudice delle risposte era passato qui e rosso in CI, su carte e carte_risposta)
# 25/12: chi cancella i dati di qui (zerotoken, 2 s, e p8_lapidi_magre rossi solo in CI: i test toccati nel diff avevano già speso tutto il tempo)
ESCE = ['due_finestre', 'perdita_muta', 'zerotoken', 'p8_lapidi_magre', 'proteggi_dati', 'riparo_account', 'scollega_dispositivo', 'altro_account']
# 26/12: chi calcola il piano. Con ab72002d la spinta era verde su 145 prove, la CI rossa su queste due, non scelte. Un minuto
# 01/01 (N111, sì di B): tagli_simulazione rossa solo in CI, 308ª con 3,5 punti; con le altre due che provano i tagli dai tasti, 166 s in più solo quando cambia il calcolo del piano
PIANO = ['motore_piano', 'piano_integro', 'tagli_simulazione', 'prove_tagli', 'ricalcola_anteprima']
# 26/12: chi entra, esce, cambia account o sincronizza. altro_account rosso solo nei test completi: 20 s con pochi punti, 81° su 175. Circa 6 minuti, solo quando cambia 06-drive.ts
ACCESSO = ['altro_account', 'riparo_account', 'cambio_account', 'varco_account', 'sync', 'sync_tocco', 'ponte_prima_sync', 'sync_bloccata', 'guasto_una_volta']
# 31/12: rosse solo in CI (26 e 32 s, fuori dal tempo delle «vicine»): chi tocca la coda dei quiz le gira sempre
CODA = ['carta_aggiunta', 'pillola_anello', 'quiz_completa', 'coda_annulla', 'coda_ferma', 'coda_piani', 'coda_motore', 'coda_rovinata', 'giornata_piani', 'completa_sera', 'quiz_due_dispositivi', 'genera_giornata', 'giornata_pdf_grande', 'hud_mancanti', 'avanzamento_esame', 'coda_prosegue', 'coda_riprova', 'coda_parallela', 'coda_piano_claude', 'v0642_codaquiz']
# 02/01/2027: 03-modello.ts ha la porta dei dati e l'unione; tre rossi di sincronizzazione visti solo in CI (un campo aggiunto a un libro che non l'aveva: l'eliminazione tornava)
UNIONI = ['campi_assenti', 'unione_rovinati', 'orologio_sync', 'campi_unione', 'salvataggi_lotto']
LEGATI = {'chunks.json': ['rami_installa'], **dict.fromkeys(['07-unionelibro.ts', '07-unionememoria.ts', '07-unioneparti.ts'], UNIONI), '07-rami12coda.ts': ['coda_motore', 'coda_rovinata', 'coda_rami'], **dict.fromkeys(['07-codaquiz.ts', '07-codaquizrunner.ts', '07-codaquizui.ts', '07-codaquizqualita.ts', '07-giornata.ts', '07-pianificazionequiz.ts', '07-archivioquiz.ts', '07-archivioquizscrivi.ts'], CODA), 'prepush.py': ['prepush_scelta'], 'pre-push': ['prepush_scelta'], '06-drive.ts': ACCESSO, '08-viste.ts': ['inventario'], '07-setpilota.ts': ['set_pilota'], **dict.fromkeys(['07-pianificatore.ts', '07-motorepiano.ts', '07-ricalcola.ts', '07-contiricalcolo.ts', '07-adattapiano.ts'], PIANO), '02-db.ts': ['perdita_muta', 'riparo_schede', 'dati_cancellati', 'riapertura_cancella', 'due_finestre'], '03-modello.ts': ['perdita_muta', 'riparo_schede', 'dati_cancellati', 'due_finestre'] + UNIONI, '06-privacy.ts': ESCE, '07-altrui.ts': ESCE, '07-proteggi.ts': ESCE, '07-carte.ts': ['carte', 'carte_risposta', 'carte_scrivi'], '07-giudizioquiz.ts': ['carte', 'carte_risposta', 'carte_scrivi', 'quiz_voto_scritto', 'quiz_coppie']}
RAMI = re.compile(r'(src/su-richiesta/07-(rami|studionuovo|materiali|sessionestudio|mascotte|aiuti)|src/07-studio\.ts$|test/forma_base\.js$)')   # 01/01 (N127, sì di B): il layout a rami, i pezzi che forma_rami carica, 07-studio.ts e i dati di prova. Rossa solo in CI con la scala dell'argomento, che aveva tolto una funzione chiamata da lì
RISERVA = 300.0   # secondi per i vicini anche quando i test toccati hanno già speso tutto (28/12: 57 toccati per 1.500 s, `inventario` fuori e rosso solo nei test completi: più grande l'uscita, meno vicini)
SOGLIA = 0.3   # punti minimi per entrare (misura in docs/audit: recall a pari tempo)


def git(*a, puo_fallire=False):
    """Un errore di git ferma il pre-push: ignorato, un diff fallito era una lista vuota («niente da provare», verde) e le co-modifiche sono rimaste a zero dal 19 al 26/12."""
    r = subprocess.run(['git', *a], cwd=RADICE, capture_output=True, text=True, encoding='utf-8')
    if r.returncode and not puo_fallire:
        sys.exit(f'pre-push: ROSSO, git non risponde e non so che cosa provare. «git {" ".join(a[:3])}»: {r.stderr.strip()[-300:] or "uscita " + str(r.returncode)}')
    return r.stdout


def voci_tutti():
    """Le voci di test/tutti.sh, lette dal file (una sola fonte: niente elenco doppio da tenere allineato)."""
    t = open(os.path.join(RADICE, 'test', 'tutti.sh'), encoding='utf-8').read()
    mjs = re.search(r'^MJS="([^"]*)"', t, re.M).group(1).split()
    py = re.search(r'^PY="([^"]*)"', t, re.M).group(1).split()
    nb = re.search(r'^NON_BLOCCANTI="([^"]*)"', t, re.M).group(1).split()
    return mjs, py, set(nb)


def durate():
    d = {}
    for r in open(os.path.join(RADICE, 'test', 'durate-ci.txt'), encoding='utf-8'):
        p = r.split()
        if len(p) >= 2 and not r.startswith('#'):
            d[p[0]] = max(1.0, float(p[1]))   # 01/01: le voci sotto il secondo sono scritte 0, e la scelta divide per la durata
    return d


SPINTI = []   # (ramo, commit) dei rami in arrivo: li riempie base_da_stdin. Non le cancellazioni né le etichette


def altro_da_provare():
    """31/12 (N78.e): i test girano sui file della cartella. Se la spinta porta un altro commit, o la cartella ha modifiche non salvate, il verde vale per un'altra versione: main spinto così il 31/12. Torna il motivo, o ''."""
    qui = git('rev-parse', 'HEAD').strip()
    for ramo, sha in SPINTI:
        if sha != qui:
            return f'stai spingendo {sha[:12]} ({ramo}), ma questa cartella è ferma su {qui[:12]}: si proverebbe un\'altra versione.\n  Che cosa fare: spingi dalla cartella che ha quel commit, oppure qui `git switch --detach {sha[:12]}` e ripeti la spinta.'
    # anche i file nuovi mai aggiunti: la build li prende, il commit no. studio/pacchetti lo riscrive la build
    sporchi = [r[3:].split(' -> ')[-1].strip('"') for r in git('status', '--porcelain', '--untracked-files=all').splitlines()]
    sporchi = [x for x in sporchi if CODICE.match(x) and not x.startswith('studio/pacchetti/')] if SPINTI else []
    if sporchi:
        return f'la cartella è sul commit giusto ({qui[:12]}), ma ha modifiche non salvate: {", ".join(sporchi[:5])}{" e altri " + str(len(sporchi) - 5) if len(sporchi) > 5 else ""}. Si proverebbero quelle, non il commit.\n  Che cosa fare: aggiungile con un commit, oppure mettile da parte con `git stash -u`, e ripeti la spinta.'
    return ''


def base_da_stdin():
    """Da hook git scrive «<ref locale> <sha locale> <ref remoto> <sha remoto>» per ogni ramo spinto."""
    if sys.stdin is None or sys.stdin.isatty():
        return None
    righe = [r.split() for r in sys.stdin.read().splitlines() if r.strip()]
    SPINTI[:] = [(r[2], r[1]) for r in righe if len(r) == 4 and r[1] != ZERI and not r[2].startswith('refs/tags/')]
    for loc_ref, loc_sha, _rem_ref, rem_sha in (r for r in righe if len(r) == 4):
        if loc_sha == ZERI:
            continue   # cancellazione di un ramo remoto: niente da provare
        if rem_sha != ZERI and git('cat-file', '-t', rem_sha, puo_fallire=True).strip() == 'commit':
            return rem_sha + '..' + loc_sha
        return 'origin/main...' + loc_sha   # ramo nuovo: tutto quello che non è su main
    return ''   # solo cancellazioni


def cambiati(rango):
    return [f for f in git('diff', '--name-only', rango).splitlines() if f]


def comodifiche(fino='HEAD'):
    """{file sorgente: Counter(test → commit in comune)} sulla storia recente fino a `fino` compreso."""
    out, co, attuale = git('log', '-n', str(STORIA), '--name-only', '--format=tformat:@@', fino), defaultdict(Counter), []
    def chiudi():
        tt = [f[5:-3] for f in attuale if f.startswith('test/') and f.endswith('.py')]
        for f in attuale:
            if not f.startswith('test/'):
                for t in tt:
                    co[f][t] += 1
    for r in out.splitlines():
        if r == '@@':
            chiudi(); attuale = []
        elif r:
            attuale.append(r)
    chiudi()
    return co


PAROLA = re.compile(r'[A-Za-z_][A-Za-z0-9_-]{5,}')
NOME = re.compile(r'^(?:const|let|var|function|class|namespace|interface|type)\s+([A-Z][A-Za-z0-9_]{3,})', re.M)


def nomi_globali(f):
    try:
        return set(NOME.findall(open(os.path.join(RADICE, f), encoding='utf-8').read()))
    except OSError:
        return set()   # file cancellato nel diff


def scegli(file, py, dur, budget, fino='HEAD', rango=None):
    testi = {}
    for t in py:
        try:
            testi[t] = open(os.path.join(TESTI, t + '.py'), encoding='utf-8').read()
        except OSError:
            pass
    punti, perche = Counter(), defaultdict(list)
    # 01/01 (N127, di G): una prova che ne lancia un'altra con runpy (forma_rami, calendario_giri) vale anche il testo di quella, ed entra quando entra lei
    gemelle = {t: g for t, s in testi.items() if 'runpy.run_path(' in s for g in re.findall(r"'(\w+)\.py'", s) if g in testi and g != t}
    testi.update({t: testi[t] + testi[g] for t, g in gemelle.items()})
    toccati = [t for t in py if 'test/' + t + '.py' in file]
    toccati += sorted({t for f in file for t in LEGATI.get(os.path.basename(f), []) if t in py and t not in toccati})
    toccati += [t for t, g in gemelle.items() if g in toccati and t not in toccati]   # prima di SEMPRE: forma_dati gira a ogni modifica dell'app, e forma_rami (98 s) gira con RAMI
    if any(f.startswith('src/') for f in file):   # 24/12: una funzione nuova che legge i record salvati cade su quelli rovinati, ovunque stia: rosso visto solo in CI
        toccati += [t for t in SEMPRE if t in py and t not in toccati]
    if any(RAMI.match(f) for f in file) and 'forma_rami' in py and 'forma_rami' not in toccati:
        toccati.append('forma_rami')
    if GUIDA in file:   # 24/12: accorciata una riga della guida, cartelle_vista ne pretendeva le parole: rosso visto solo in CI
        toccati += [t for t in testi if re.search(r'\bAiuti\.', testi[t]) and t not in toccati]
    sorgenti = [f for f in file if not f.startswith('test/') and CODICE.match(f)]
    co = comodifiche(fino) if sorgenti else {}
    rarita = lambda k: math.log(len(testi) / k) / math.log(len(testi)) if k else 0   # 1 = indizio unico, 0 = lo hanno tutti
    for f in sorgenti:
        cf = {t: n for t, n in co.get(f, {}).items() if t in testi}
        w = rarita(len(cf))   # tutti.sh o 07-aiuti.ts cambiano con quasi ogni test: il loro legame vale poco
        for t, n in cf.items():
            punti[t] += 3 * n * w; perche[t].append(f'{n}× con {os.path.basename(f)}')
        base = os.path.basename(f)
        cit = [t for t, s in testi.items() if base in s]
        for t in cit:
            punti[t] += 2 * rarita(len(cit)); perche[t].append('nomina ' + base)
        if f.endswith('.ts') and not rango:   # senza diff (solo l'elenco dei file): i nomi globali del file
            for nome in nomi_globali(f):
                usa = [t for t, s in testi.items() if re.search(r'\b' + nome + r'\b', s)]
                if usa:
                    for t in usa:
                        punti[t] += rarita(len(usa))
    if rango and sorgenti:
        # le parole delle righe cambiate (funzioni, campi, classi CSS, testi): il test che le nomina prova proprio quel punto
        righe = [r[1:] for r in git('diff', '-U0', rango, '--', *sorgenti).splitlines() if r[:1] in '+-' and r[:3] not in ('+++', '---')]
        parole = set(PAROLA.findall('\n'.join(righe)))
        for p in sorted(parole):   # ordine fisso: i decimali si sommano sempre allo stesso modo
            usa = [t for t, s in testi.items() if p in s]
            if 0 < len(usa) <= len(testi) // 20:   # in più di 1 test su 20 è una parola comune, non un indizio
                for t in usa:
                    punti[t] += rarita(len(usa)); perche[t].append('usa «' + p + '»')
    scelti, speso, vicini = [], 0.0, 0.0
    fissi = sum(dur.get(t, 20) for t in toccati); posto = max(budget - fissi, RISERVA if fissi > budget else 0)
    # a pari tempo conviene il test con più punti al secondo (zaino greedy): 3 test da 5 s valgono più di 1 da 15 s
    altri = sorted((t for t in punti if t not in toccati and punti[t] >= SOGLIA), key=lambda t: (-round(punti[t] / dur.get(t, 20), 9), t))   # a pari punti decide il nome: lo stesso commit prova sempre le stesse cose
    ordine = toccati + altri
    for t in ordine:
        d = dur.get(t, 20)
        if t not in toccati:
            if vicini + d > posto:
                continue   # un test toccato nel diff gira sempre; gli altri solo se c'è tempo
            vicini += d
        scelti.append(t); speso += d
    return scelti, speso, punti, perche, toccati


NON_VALIDA, GIRI = 'misura non valida', 3
def velocita(voci, esegui):
    """27/12 (B): i test di velocità girano per primi e da soli: in fondo, una macchina lenta si scopriva dopo 43 minuti di prove verdi. Limiti e confronto con la versione online sono quelli di sempre.
    Si rimisura, fino a 3 volte in tutto, SOLO se ogni rosso è «misura non valida» (oltre il limite anche la versione online: è la macchina). Più lenti dell'online = rosso al primo colpo. Tre non valide = rosso."""
    for t in voci:
        for k in range(1, GIRI + 1):
            r = esegui(t); righe = [x.strip() for x in (r.stdout + r.stderr).splitlines()]; rossi = [x for x in righe if re.search('FAIL|rror', x)]
            if r.returncode == 0: print(f'  ok  {t} (misura {k} di {GIRI})', flush=True); break
            print(f' FAIL {t} (misura {k} di {GIRI})\n' + '\n'.join('        ' + x for x in rossi or righe[-3:]), flush=True)
            if 'Traceback' in r.stdout + r.stderr: print('\n'.join('        | ' + x for x in (r.stdout + r.stderr).splitlines()[-40:]), flush=True)   # caduto, non lento
            if k == GIRI or not rossi or not all(NON_VALIDA in x for x in rossi): return False
    return True


def limite_velocita(t, dur):
    """Il triplo della durata scritta, mai sotto 5 minuti: una macchina lenta (circa 150 s il 27/12, contro 76) deve poter finire e dirlo lei, «misura non valida»."""
    return max(300, round(3 * dur.get(t, 20)))


def a_tempo(comando, cartella, limite):
    """27/12 (F): una misura appesa teneva ferma la spinta per sempre. L'uscita va in un file e non in un tubo: un browser rimasto aperto terrebbe il tubo occupato anche a prova uccisa. Scaduto = si ferma tutto il gruppo, rosso."""
    with tempfile.TemporaryFile('w+', encoding='utf-8', errors='replace') as f:
        p = subprocess.Popen(comando, cwd=cartella, stdout=f, stderr=subprocess.STDOUT, start_new_session=True, env=dict(os.environ, PYTHONUNBUFFERED='1', PYTHONUTF8='1'))
        scaduto = False
        try: p.wait(timeout=limite)
        except subprocess.TimeoutExpired: scaduto = True
        finally:
            if p.poll() is None:   # scaduto, o spinta interrotta a mano
                try: os.killpg(p.pid, signal.SIGKILL)
                except (AttributeError, OSError): p.kill()   # Windows non ha i gruppi
                p.wait()
        f.seek(0); out = f.read()
    if scaduto: out += f'\nFAIL tempo scaduto ({limite} s): la misura era appesa\n'
    return subprocess.CompletedProcess(comando, 1 if scaduto else p.returncode, out, '')


def ambiente(base, dur):
    """Le variabili per tutti.sh. DETTAGLI (R58, 27/12): di ogni prova rossa il registro porta la traccia, non solo «Timeout exceeded»: il caso può non ripetersi."""
    return dict(base, SENZA_BUILD='1', TEMPO_MAX=base.get('TEMPO_MAX', '120'), DETTAGLI=base.get('DETTAGLI', '40'), TEMPI_LUNGHI=' '.join(f'{t}={2 * d:.0f}' for t, d in dur.items() if 2 * d > 120))


def main():
    args = sys.argv[1:]
    elenco = '--elenco' in args
    fino = args[args.index('--fino') + 1] if '--fino' in args else 'HEAD'
    budget = float(args[args.index('--budget') + 1]) if '--budget' in args else 150.0
    pos = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] not in ('--budget', '--fino'))]
    if os.environ.get('PREPUSH') == '0':
        print('pre-push: saltato (PREPUSH=0)'); return 0
    if '--gancio' in args:   # da .githooks/pre-push: i commit spinti arrivano su stdin (gli argomenti di git sono remoto e URL)
        rango = base_da_stdin()
    else:
        rango = pos[0] + '..' + fino if pos else 'origin/main...' + fino
    if rango is None:
        rango = 'origin/main...' + fino
    if rango == '':
        return 0
    file = cambiati(rango)
    codice = [f for f in file if CODICE.match(f)]
    if not codice:
        print(f'pre-push: {len(file)} file cambiati ({rango}), nessuno di codice: niente da provare'); return 0
    motivo = altro_da_provare()
    if motivo:
        print('pre-push: ROSSO, nessuna prova fatta e spinta fermata: ' + motivo); return 1
    mjs, py, nb = voci_tutti()
    dur = durate()
    nodo = ['suite-node'] + [m + '.mjs' for m in mjs if m not in ARTEFATTO]   # ~30 s, girano in parallelo agli E2E: fuori dal conto del tempo
    t_fissi = 10 + sum(dur.get(v, 2) for v in STATICI)   # 10 s = build
    resto = max(0.0, budget - t_fissi + sum(dur.get(v, 2) for v in LARGHI))
    e2e, speso, punti, perche, toccati = scegli(codice, py, dur, resto, fino, rango)
    if '--gancio' in args and not rango.startswith('origin/main'):   # 28/12: una correzione piccola su un ramo grande si confrontava solo col ramo: i vicini di tutta l'uscita non giravano più
        r2 = 'origin/main...HEAD'; c2 = [f for f in cambiati(r2) if CODICE.match(f)]
        if c2:
            v2, _, p2, q2, t2 = scegli(c2, py, dur, resto, fino, r2)
            for t in v2:
                if t not in e2e and ('test/' + t + '.py') not in c2:
                    e2e.append(t); speso += dur.get(t, 20); punti[t] = p2[t]; perche[t] = ['rispetto a main: ' + x for x in q2[t][:1]] or ['rispetto a main']
    if any(APP.match(f) for f in codice + (cambiati('origin/main...HEAD') if '--gancio' in args else [])):   # 27/12: con l'uscita spinta a pezzi, un pezzo di sole prove saltava la velocità in silenzio
        for t in TEMPI:
            if t in py and t not in e2e:
                e2e.append(t); speso += dur.get(t, 20); punti[t] = 0.0; perche[t] = ["l'app del ramo è diversa da main"]
    e2e = [t for t in e2e if t not in STATICI]
    print(f'pre-push: {len(codice)} file di codice cambiati ({rango})')
    print(f'  fissi: tipi e suite Node + {len(mjs)} .mjs (in parallelo), build, {", ".join(STATICI)} (~{t_fissi:.0f} s)')
    print(f'  E2E scelti: {len(e2e)} (~{speso:.0f} s in CI) su {len(py)}')
    for t in e2e:
        motivo = ('toccato nel diff' if 'test/' + t + '.py' in file else 'sempre, con questi file') if t in toccati else '; '.join(perche[t][:2]) or 'nomi in comune'
        print(f'    {t:28} {dur.get(t, 20):>4.0f} s  {punti[t]:5.1f} p  {motivo}{"  (non bloccante)" if t in nb else ""}')
    if elenco:
        return 0
    if git('status', '--porcelain', '--untracked-files=no').strip():
        print('  ⚠ modifiche non committate: i test girano sui file come sono ora, non sui commit spinti')
    t0 = time.time()
    sfondo = dict(cwd=RADICE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
    if subprocess.run(['node', 'build.mjs'], cwd=RADICE, stdout=subprocess.DEVNULL).returncode:
        print('pre-push: ROSSO, la build non parte'); return 1
    tsc = subprocess.Popen(['npx', 'tsc', '-p', 'tsconfig.json', '--noEmit'], shell=(os.name == 'nt'), **sfondo)
    # una build sola: tutti.sh la salta (SENZA_BUILD); i test Node non usano il browser, gli E2E restano in serie
    # 24/12: un test lungo di suo (e1_rotazione, 160 s) col limite di 120 s non poteva mai passare: il limite è il doppio della durata scritta, mai sotto 120 s. Uno appeso fallisce ancora
    env = ambiente(os.environ, dur)
    tutti = lambda voci: subprocess.run(['bash', 'test/tutti.sh'], cwd=RADICE, env=dict(env, SOLO=' '.join(voci))).returncode if voci else 0   # senza voci SOLO sarebbe vuoto, e girerebbe tutto
    # 27/12 (B): prima ciò che è fisso e breve, e un rosso lì ferma tutto: due spinte erano cadute dopo un'ora per un cricchetto e una guardia. Le prove sono le stesse, cambia solo l'ordine
    nodi = subprocess.Popen(['bash', 'test/tutti.sh'], env=dict(env, SOLO=' '.join(nodo)), **sfondo)
    rc = tutti(STATICI)
    out_nodi = nodi.communicate()[0]
    print('\n'.join(('test Node: ' + r) if r[:1].isdigit() else r for r in out_nodi.splitlines() if not r.startswith('  ok  ')))   # solo rossi e conto
    out_tsc = tsc.communicate()[0]
    if tsc.returncode:
        print(' FAIL tipi (tsc)'); print('\n'.join('        ' + r for r in out_tsc.splitlines()[:8]))
    else:
        print('  ok  tipi (tsc)', flush=True)
    # 23/12: chi ricostruisce dist-artefatto da solo: cancellava i file sotto un E2E dell'artefatto in corso (voce_host senza la barra)
    rc |= tutti([m + '.mjs' for m in mjs if m in ARTEFATTO])
    dove = '' if rc == 0 and nodi.returncode == 0 and tsc.returncode == 0 else ' nei controlli brevi: velocità e prove lunghe non sono girate'
    # 22/12: la velocità da sola, a test Node finiti: in parallelo misurava il carico (stesso commit: 164-189 ms da solo, 172-249 in parallelo)
    if not dove and not velocita([t for t in e2e if t in TEMPI], lambda t: a_tempo([sys.executable, f'test/{t}.py'], RADICE, limite_velocita(t, dur))):
        dove = ' alla velocità: le prove lunghe non sono girate'
    # 1/1: i due insiemi sono disgiunti, e tutti.sh conta solo il suo. Senza questa riga il conto finale sembrava
    # mancare di una prova rispetto a «E2E scelti» di sopra: è la velocità, girata da sola qui accanto.
    lente, veloci = [t for t in e2e if t not in TEMPI], [t for t in e2e if t in TEMPI]
    esito = not dove and tutti(lente) == 0
    print(f'pre-push: {"verde" if esito else "ROSSO"} in {time.time() - t0:.0f} s'
          + ('' if esito else f'{dove} — push fermato. Correggi, oppure `git push --no-verify` se il rosso è noto e non tuo.'))
    print(f'  E2E: {len(e2e)} su {len(e2e)} ({len(lente)} in tutti.sh + {len(veloci)} di velocità)')
    return 0 if esito else 1


if __name__ == '__main__':
    sys.exit(main())
