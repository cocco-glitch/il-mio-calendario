"""N59, punto 1: ogni comando di oggi → area nuova e livello. Uso: python3 mappa.py → controlla e scrive 01-mappa-comandi.md.
Fonti: docs/inventario-controlli.json (23/12) e nomi-5aa904d5.json (24/12: giro.js per schermate, Studio nuova, fogli e pressione lunga; libro, chat di Wind e quiz raccolti a parte).
Ogni nome raccolto deve cadere in UNA funzione (prima regola che combacia) o tra i contenuti; un nome senza regola ferma lo script."""
import json, os, re, sys
from collections import Counter
QUI = os.path.dirname(os.path.abspath(__file__))
# area: H Home · C Calendario · S Studio · B Biblioteca · W Wind · I ingranaggio · X dentro un foglio o visore, non cambia · ? senza posto
# livello: 1 visibile subito · 2 un tocco · 3 dentro «Altro» (⋯) o due tocchi
F = [  # chiave | funzione | oggi | area | livello | nota (per «?»: la proposta) | regola sul nome
('cerca', 'Cerca ovunque', 'lente in alto', '?', 2, 'Lente accanto all’ingranaggio, in tutte le aree', r'^(Cerca|Cerca ovunque…)$'),
('nuovo', '«＋»: evento, promemoria, appunto, mappa', 'in alto', '?', 1, '«＋» in alto in Home e Calendario (evento, promemoria); in Studio resta «Crea»', r'^(Nuovo|Nuovo evento|Nuovo evento o promemoria|Evento|Promemoria|Appunto|Mappa)$'),
('rapido', 'Campo «Chiedi o aggiungi» (scrivi «dentista martedì 15»)', 'Oggi', '?', 1, 'Lo stesso campo nella chat di Wind; in Home resta una riga sola', r'^(Chiedi o aggiungi|Chiedi all.assistente)'),
('aiuto', '«?» Suggerimenti di questa schermata', 'in alto', '?', 2, 'Prima voce dell’ingranaggio; Wind risponde già a «come si usa?»', r'^Suggerimenti di questa'),
('promem', 'Elenco dei promemoria (da fare, Inbox, fatti)', 'Altro', '?', 2, 'Calendario: terza vista «Da fare», accanto a Mese e Settimana', r'^(Promemoria Niente|Promemoria \S|Da fare$|Inbox$|Fatti$|Nuovo promemoria)'),
('giornoage', 'Viste Giorno (griglia a ore) e Agenda (elenco lungo)', 'Calendario', '?', 2, 'Giorno = i rami, con «Vedi a ore» per la griglia; Agenda = la lista «Da fare»', r'^(Giorno|Agenda|Agenda da qui|Mostra i giorni successivi)$'),
('progressi', 'Progressi: padronanza, punti deboli, memoria, giorni di fila', 'Studio', '?', 2, 'Studio: «Come vai» in cima alla materia aperta', r'^(Progressi|Ora|Memoria|Padronanza|Punti deboli|# giorni di fila|#/# schede fatte|# argomenti #/#|Statistiche|Tempo|# ore|Sonno|Taratura)'),
('errori', 'Domande sbagliate da rifare, tutte insieme', 'Studio, Ripassa', '?', 2, 'Studio: riga «Da rifare» sotto «Adesso»; per argomento sta già nel mattoncino', r'^(Domande sbagliate|Da rifare$|Errori$)'),
('ritardo', 'In ritardo: ripianifica gli step', 'Oggi e Studio', '?', 1, 'Home: «1 cosa rimasta indietro · Sposta», come nel Calendario della bozza', r'^(Quali$|In ritardo|— niente oggi|Ripianifica)'),
('piani', 'Cambia, crea, prepara, nascondi, elimina un piano', 'Studio, due menu', '?', 3, 'Studio: ⋯ in alto «Il tuo piano». Manca un livello: un piano copre più materie', r'^(Cambia piano|Altre azioni del piano|Piano di |＋ Crea piano|Preparazione del piano|Nascondi$|Elimina il piano|Piano: |Crea piano$)'),
('syllabus', 'Preparazione e copertura del syllabus', 'Studio (tieni premuto)', '?', 3, 'Dentro «Come vai», insieme ai progressi', r'^(Preparazione e syllabus|Materia della preparazione|Aggiorna riepilogo)'),
('giornata', 'Inizio e chiusura della giornata (sonno, energia, concentrazione)', 'Oggi', '?', 2, 'Home: primo e ultimo ramo della giornata', r'^(Inizia la giornata|Chiudi la giornata|Ripasso prima di dormire|Fallo adesso|≤|# h$|#\+ h$)'),
('altriq', 'Quiz importati, centro di creazione avanzato, pacchetti', 'Studio › Altro', '?', 3, 'Studio › Crea › «Avanzate»: centro e importazioni insieme', r'^(I miei quiz|Sposta quiz importati|Centro di creazione|Importa \.imcpack|Domande nuove dall.AI)'),
('schede', 'Corsi a schede: vecchio sistema per passi', 'Studio', '?', 3, 'Mattoncino «Archivio» in fondo a Studio, chiuso; «Nuovo corso» lì dentro', r'^(\+ Nuovo corso|Corsi a schede|Nuovo corso a schede|Solo prioritarie|Segna fatta|Altri modi di fare|Prova a freddo|Scarica i PDF|Crea flashcard per|＋ Appunto|Fatta$|Punteggio|Errori, cose|Apri p\.|Inizia a studiare|Data$)'),
('home', 'Sezione Oggi', 'barra', 'H', 1, 'Diventa Home', r'^Oggi$'),
('sessione', 'Inizia la sessione, durata, materia, metodi', 'Oggi › Altra durata', 'H', 1, 'Tempo e argomento sul posto; metodi con «altro»', r'^(Inizia$|Altra durata|Studia ora|# min$|Durata in minuti|Automatico$|Breve$|Solo consolidare|Restringi|Materia della sessione|Non entrano)'),
('timer', 'Timer di studio', 'menu delle voci', 'H', 2, 'Nella sessione', r'^(Timer|Avvia timer)'),
('esame', 'Esame e giorni mancanti', 'Oggi', 'H', 1, 'Tocco: pagina dell’esame', r'^(Primo appello|Secondo appello|# giorni (Primo|Secondo))'),
('simul', 'Esami e simulazioni: aggiungi, prova a tempo', 'Progressi', 'H', 2, 'Nella pagina dell’esame', r'^(Esami|Nuova simulazione|Aggiungi esame|Simulazione d)'),
('ripassi', 'Ripassi del giorno', 'Oggi', 'H', 1, 'Un ramo della giornata', r'^✓ ripassi'),
('cal', 'Sezione Calendario, viste Mese e Settimana', 'barra', 'C', 1, 'Come nella bozza', r'^(Calendario|Settimana|Mese)$'),
('naviga', 'Avanti, indietro, vai a una data', 'Calendario', 'C', 1, 'Si scorre; la data si tocca', r'^(Precedente|Successivo|Apri giorno|Apri il giorno|.*vai a una data)$'),
('sposta', 'Sposta una voce del piano', 'menu della voce', 'C', 2, 'Anche dalla Home', r'^Sposta$'),
('studio', 'Sezione Studio: piano e argomenti', 'barra', 'S', 1, 'Materia, blocco, argomento', r'^(Studio|Piano|Apri lo step|Segna fatto|Segna da fare)$'),
('voce', 'Azioni di un argomento: studia, quiz, appunto', '⋯ della voce', 'S', 2, 'Il mattoncino dell’argomento', r'^(Azioni: |Studia$|Quiz$|Nuovo appunto su|Azioni:)'),
('crea', 'Crea quiz, flashcard, appunti, mappa', 'Studio', 'S', 1, 'Un tasto solo', r'^(Crea$|Crea quiz|Quiz Scelta|Flashcard Domanda|Appunti Una|Mappa Rettangoli)'),
('carte', 'Flashcard: mazzi, ripasso, ripasso su misura', 'Studio, Ripassa', 'S', 2, 'Materiali dell’argomento; mazzi liberi in «Da sistemare»', r'^(Flashcard|Carte$|Ripassa$|Nuovo mazzo|Ripasso su misura|Soglia «da rifare» #% ·|Importa$)'),
('materiali', 'Materiali per tipo', 'Studio nuova', 'S', 2, 'Filtri nella ricerca dei materiali', r'^(Materiali|Cerca tra i materiali|Tutto|Lezioni|Gestisci, importa e crea|Altro in Studio)$'),
('appunti', 'Appunti e mappe: elenco, cerca, importa, seleziona', 'barra', 'S', 2, 'Deciso: accanto a quiz e carte', r'^(Appunti|Cerca negli appunti|Nuovo appunto$|Nuova mappa|Altro degli appunti|⤓ Importa|Seleziona appunti|Cerca nelle note)'),
('quizavvia', 'Inizia il quiz', 'scheda', 'S', 2, 'Nel mattoncino dell’argomento', r'^Inizia il quiz'),
('bib', 'Sezione Biblioteca, cerca, aggiungi, cartelle', 'barra', 'B', 1, 'Invariata', r'^(Biblioteca|Cerca nella Biblioteca|＋ Aggiungi|＋ Cartella|Cartella |Dal dispositivo|Da Drive|Materia$|.* # libri?$|.* # libro$)'),
('bibviste', 'Recenti, preferiti, tutti i libri, cestino', 'menu Vista', 'B', 2, 'Invariate', r'^(Vista: |Tutti i libri|Recenti|Preferiti|Lezioni ·|Nel cestino|Cestino|Cartelle)'),
('libro', 'Un libro: leggi, sposta, preferito, prepara, piano, mappa', 'Biblioteca', 'B', 2, 'Invariato', r'^(Leggi|PDF |Sposta in…|Seleziona$|Aggiungi ai preferiti|Prepara per Claude|Mappa del libro|Panoramica|File|Indice|Usato da|Dettagli tecnici|← )'),
('wind', 'Chat di Wind: scrivi, detta', 'Oggi, lettore, quiz, lezione', 'W', 1, 'Area sua, chat salvate', r'^(Messaggio per la mascotte|Detta il|Invia|Anima Wind)'),
('imp', 'Impostazioni', 'barra, Altro', 'I', 2, 'Ingranaggio in alto', r'^(Altro$|Altro · agg)'),
('aspetto', 'Aspetto: tema, colore, testo, suoni, Wind, barra', 'Altro', 'I', 3, 'Invariato', r'^(Aspetto|Tema|Colore accento|Dimensione testo|Suoni e voce|Animazioni|Il tuo Wind|Barra e vista|Densità|Carattere$|Effetto vetro)'),
('studioai', 'Studio e AI: livello, soglie, metodi, chiavi, spesa', 'Altro', 'I', 3, '46 controlli in una pagina: da dividere in «Studio» e «AI»', r'^(Studio e AI|Livello|Tipo di materia|scienze_|stem_|Soglia «da rifare» %|Ripassi al giorno|Metodi di studio|Modalità esame|Carattere di Wind|Profilo di studio|Nuova sezione Studio|Vecchie schede|Spiegazioni AI|Chiave |Modello Claude|Tetto di spesa|Mascotte|Incolla chiave|Salva chiave|Prova chiave|Elimina chiave|Avanzate|Avviso dalla|Ordine nel quiz|Modifica avanzata|on$)'),
('calnot', 'Categorie, notifiche, Google Calendar, .ics', 'Altro', 'I', 3, 'Invariato', r'^(Calendario e notifiche|Personale|Salute|Uni$|\+ Nuova categoria|Notifiche sul|Specchio|Importa \.ics|Esporta \.ics|Codice|Prova notifica)'),
('dati', 'Google Drive, copie, backup, cancella', 'Altro', 'I', 3, 'Invariato; lo stato di Drive resta visibile se c’è un errore', r'^(Dati e backup|Accedi con Google|Collega Google|Sincronizza|Chiedi protezione|Carica le registrazioni|Esporta backup|Importa backup|Copie automatiche|Cancella i dati|Da un backup|Prendi da Claude|Problemi tecnici)'),
('quiz', 'Dentro il quiz: risposte, sicurezza, strumenti', 'quiz', 'X', 1, 'Fuori da N59', r'^([A-E] #|Abbastanza sicuro|Certo al|Tiro a|Ascolta|Calcolo|Cambia modalità|Comprimi o|Domande · #|Modifica$|Note rapide|Salta|Spiegazione|Strumenti|Suggerimento \(|◀ Indietro|Vedi il risultato)'),
('moduli', 'Dentro i fogli: evento, promemoria, appunto, mappa', 'fogli', 'X', 1, 'Fuori da N59', r'^(Chiudi|Fatto|Annulla|Salva$|Titolo|Tutto il giorno|Inizio|Fine|Categoria|Altri dettagli|Aggiungi |Note|Cosa devi|Scadenza|Togli|Ripeti|Priorità|Azioni dell|Collega a uno|Modello|Pagina libera|Concetti|Spunti|Dati ·|Reagenti|Formula ·|Termine ·|A vs B|Testo$|A mano|Punto$|Domanda ::|Lettura|Altri strumenti|Scrivi con|Riassunto|Altro della mappa|Argomento centrale|Rimetti in vista|#$)'),
]
G = r'(lun|mar|mer|gio|ven|sab|dom|lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica)'
CONTENUTI = [r'^[◆●▲]', r'^' + G + r' #', r'^(chiusura|sprint|simulazione (#|globale)|riposo|riserva|verifica globale|secondo giro|revisione sim|ripasso formule)', r'^# (nov|dic|gen)', r'(PRIOR|RAFF)\.', r'\(#/#']
R = [(f[0], re.compile(f[6])) for f in F]
def norm(s): return re.sub(r'\d+', '#', s).strip()
def raccolti(extra):
    n = {x.split(' | ', 1)[1] for v in json.load(open(os.path.join(QUI, '../../inventario-controlli.json'), encoding='utf-8')).values() for x in v}
    rif = {norm(x) for x in n}; oltre = set()
    for p in extra:
        d = json.load(open(p, encoding='utf-8')); d = d.get('inv', d)
        for v in d.values():
            if isinstance(v, list): oltre |= {norm(c['nome'] if isinstance(c, dict) else c.split('|', 1)[1]) for c in v if isinstance(c, dict) or (c and '|' in c)}
    return rif, {x for x in oltre if x} - rif
def dove(n):
    for k, r in R:
        if r.search(n): return k
    return 'contenuto' if any(re.search(c, n, re.I) for c in CONTENUTI) else None
def main():
    rif, oltre = raccolti([os.path.join(QUI, 'nomi-5aa904d5.json')]); tutti = {n: dove(n) for n in sorted(rif | oltre)}
    soli = [n for n, k in tutti.items() if k is None]
    if soli: print('SENZA REGOLA %d:' % len(soli)); print('\n'.join('  ' + s for s in soli)); sys.exit(1)
    q = Counter(tutti.values()); vuote = [f[0] for f in F if not q[f[0]]]
    if vuote: print('FUNZIONI SENZA NOMI:', vuote); sys.exit(1)
    json.dump({'nomi': tutti, 'dal_riferimento': sorted(rif)}, open(os.path.join(QUI, 'mappa-comandi.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    A = {'H': 'Home', 'C': 'Calendario', 'S': 'Studio', 'B': 'Biblioteca', 'W': 'Wind', 'I': 'Impostazioni (ingranaggio)', 'X': 'Dentro fogli e quiz: non cambiano'}
    L = {1: 'subito', 2: 'un tocco', 3: 'dentro Altro'}
    senza = [f for f in F if f[3] == '?']; con = [f for f in F if f[3] not in '?X']; fuori = [f for f in F if f[3] == 'X']
    som = lambda fs: sum(q[f[0]] for f in fs)
    nr = sum(1 for n in rif if tutti[n] == 'contenuto')
    o = ['# N59 · Mappa dei comandi', '', 'Generata da `mappa.py` (non si corregge a mano). «Nomi» = quanti nomi diversi raccolti cadono in quella funzione; i numeri nei nomi sono tolti.', '',
         '- Nomi raccolti: **%d** (%d dell’inventario del 23/12, %d in più dal giro su 5aa904d5).' % (len(tutti), len(rif), len(oltre)),
         '- Contenuti, non comandi (giorni, righe del piano): **%d**, di cui %d nell’inventario del 23/12.' % (q['contenuto'], nr),
         '- Funzioni con un posto: **%d** (%d nomi). **Senza posto: %d** (%d nomi). Dentro fogli e quiz, non toccate: %d (%d nomi).' % (len(con), som(con), len(senza), som(senza), len(fuori), som(fuori)), '',
         '## Senza posto nella bozza: proposta da decidere', '', '| Funzione | Oggi | Proposta | Livello | Nomi |', '|---|---|---|---|---|']
    o += ['| %s | %s | %s | %s | %d |' % (f[1], f[2], f[5], L[f[4]], q[f[0]]) for f in senza]
    for a in 'HCSBWIX':
        o += ['', '## ' + A[a], '', '| Funzione | Oggi | Livello | Nota | Nomi |', '|---|---|---|---|---|'] + ['| %s | %s | %s | %s | %d |' % (f[1], f[2], L[f[4]] if a != 'X' else 'invariato', f[5], q[f[0]]) for f in F if f[3] == a]
    o += ['', '## Da fare nell’app dopo l’11/01, solo col sì dell’utente', '',
          '**Il verde riservato al «fatto»** (l’utente ha scelto l’anello solo verde con la spunta, 24/12). Il giorno passato con zero fatte resta tratteggiato.', '',
          '- `PALETTE_MATERIE` (`src/07-studio.ts:50`) ha due verdi, `#2fbf8f` e `#14b8a6`: non si propongono più per le materie nuove (`src/07-extra.ts:599`).',
          '- **Non basta accorciare la lista.** Una materia senza colore salvato lo riceve con «hash del codice % lunghezza della lista» (`src/07-studio.ts:93`). Con 8 colori invece di 10 cambierebbe da solo il 91% dei codici che oggi non sono verdi (contati tutti i 18.278 codici da 1 a 3 lettere). Serve una seconda lista per le materie nuove, e quella vecchia resta per il ripiego.',
          '- Una materia che oggi è verde non cambia colore da sola: glielo si propone. Finché resta verde, è la spunta a dire «finito».']
    open(os.path.join(QUI, '01-mappa-comandi.md'), 'w', encoding='utf-8').write('\n'.join(o) + '\n')
    print('\n'.join(o[4:7]))
if __name__ == '__main__': main()
