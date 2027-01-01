"""Precisione delle domande a 0 token (09/12/2026, motore quiz · precisione 80-90%).
Casi veri dalle domande PRONTE del collaudo con AI vera giudicate alla cieca da Opus e Sonnet (banco test/corpus/banco_filtro.py):
- A: «perché è sbagliata» SCAMBIATI fra due distrattori numerici («(8 – 1)» spiega 7, non 6) → riordinati in locale, la domanda resta.
- B: spiegazioni che rimandano a un'altra opzione senza poterle riordinare (11.4, df di 4×2: «(4 – 1 + 2 – 1)» = 4 accanto a 7) → scartata.
- C: distrattori equivalenti «y = 20 + 50x» e «y = 50x + 20» → scartata; «0,5» e «0.50» → scartata; formule diverse → nessun problema.
- D: termini inglesi in domanda/opzioni («Linear regression and correlation», «task») → scartata con «parole inglesi»;
     nomi propri di enti («U.S. Department of Homeland Security») e prestiti d'uso generale («test», «feedback») → nessun problema.
     ⭐ Regola dell'universalità (09/12): il filtro guarda solo la lingua (parole funzione, grafie e finali inglesi), mai il lessico di una materia;
     i casi coprono chimica, biologia, biochimica, storia, psicologia, statistica. Un termine di disciplina passa tradotto con l'originale tra parentesi.
- E: spiegazioni testuali scambiate (l'opzione è citata per intero nella spiegazione dell'altra) → riordinate.
- F: passaggi in UNA frase con le etichette («Cosa chiede: … Il concetto: … Passaggio 1: … In sintesi: …», Gemini 3.5) → 4 passaggi, nessun problema.
- H: rimandi alla struttura del libro («nel lab», «'Lab 1: …'», «nella tabella», «nella figura 3») → scartata; «nel grafico di Lineweaver-Burk», «esami di laboratorio», «ciascuna cella della tabella» → nessun problema.
- I: opzioni tutte in inglese con l'iniziale maiuscola («Force», «Exploitation», «Debt bondage») → «parole inglesi» (prima le opzioni unite
     sembravano un solo nome proprio); nome di un test con il trattino («Goodness-of-Fit») → nessun problema.
- K: distrattori estremi («eliminazione totale», «uso esclusivo», «chiusura definitiva»): la risposta si indovina senza studiare → scartata;
     «Solo cinque», «tutte le celle» in statistica, due «esclusivamente» plausibili (interviste strutturate) → nessun problema.
     K4-K5 (09/12 notte, giudici v5: «tutti i distrattori con Solo/Esclusivamente/Solamente»): «Solo…», «Solamente…», «Only…» contano come estremi
     (ottica in italiano, biologia in inglese); «non solo… ma anche» no.
- M: citazione che è una riga d'esercizio da compilare («3rd quartile = ________») → scartata.
- N: corretta con un formato diverso da tutti i distrattori («H0: …» contro «H0: …; Ha: …») → scartata; «Covalent bonding», «working memory» → parole inglesi;
     «George Washington», «Kraepelin» → nessun problema.
- P (09/12 notte, giudici v5: «la citazione non contiene il valore 3.00 × 10^8 m/s»): se la corretta ha un numero che nessuna citazione riporta,
     si aggiunge (0 token) la frase dell'unità che lo contiene, con file e pagina; fisica (fonte inglese) e chimica (fonte italiana). Numero assente
     dalle fonti → nessuna aggiunta; citazione che ha già il numero → invariata.
- L: refusi di battitura riparati in locale: «ilinfermiere» → «l'infermiere» (la parola c'è altrove nella domanda), «fuori casa?hanno» → «fuori casa?».
- P (09/12, libri dell'utente in italiano): con una fonte in italiano le parole che la fonte usa sono italiane («newton», «kelvin», «watt» in fisica,
  «pixel» altrove) → nessun «parole inglesi»; un termine inglese assente dalla fonte («folding», biologia) resta scartato. Con una fonte inglese:
  le derivate italiane da un nome («parkinsoniani», psichiatria) e le unità dopo un numero («300 kelvin», chimica) non sono inglesi.
- Q (09/12, giudici sul collaudo e revisione indipendente): le parole con in- + in… restano («Ininfiammabile», chimica; «ininfluente», statistica:
  toglierne un pezzo ne rovescia il senso); intestazioni interne tolte («(cx-1a2b3c4d, p. 12)», «[[Fisica.pdf, p. 40]]», «⟨12⟩», fisica);
  opzioni copiate tali e quali da una fonte inglese («Bivariate data», statistica; «Cell membrane», biologia; «Standard Deviation» in maiuscole) → parole
  inglesi; restano «La membrana cellulare», i nomi di enti («Wage and Hour Division», diritto) e i nomi scientifici («Homo sapiens», biologia), le
  derivate da un nome («keynesiane», economia). Fonte mista (appunti italiani + libro inglese): la lingua si decide blocco per blocco.
- R (09/12, giudici v3): il numero di frase ⟨n⟩ ripreso a parole nelle spiegazioni («(fonte 10)», «(frasi 36, 37)», «citata nella fonte 28»;
  farmacologia, biologia) → tolto; «fonti di energia», «fonte primaria» (economia) restano.
- S (09/12, giudici v3): «cita il testo», «come indicato nell'introduzione», «obiettivi della sezione» (fisica, storia, biologia) → riferimento al testo;
  «l'introduzione dell'euro» (economia) resta.
- T (09/12, giudici v3): citazioni che non affermano un fatto (domanda d'esercizio, riquadro degli obiettivi, in inglese e in italiano) → scartata.
- U (09/12, giudici v5): un «perché» senza la sua opzione («: …», fisica) la riprende; frammenti di chiavi («applicazione0», «t0», biologia) non sono
  spiegazioni → «servono 4 perché»; «(frase)», «(frase e)», «(cit. 11)», «(fonte)», «()» tolti dai passaggi (chimica); «(fonte di finanziamento)» e
  «(fonte p. 834)» (economia, farmacologia) restano.
- G: nessun errore JS."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FONTE = ('The degrees of freedom for the test of homogeneity are (number of columns - 1). The cost is a fixed fee plus an hourly rate. '
         'The instructors receive a fixed amount per class and an amount for each student. Structured interviews have higher validity than unstructured ones. '
         'The Wage and Hour Division enforces wage laws. Humans belong to the species Homo sapiens. The standard deviation measures spread. Bivariate data has two variables. The cell membrane surrounds the cell. The sum of an infinite series can converge. An acid-base indicator changes colour.')
CIT = [{'t': 'The degrees of freedom for the test of homogeneity are (number of columns - 1).'}]
E = ['Cosa chiede: i gradi di libertà', 'Il concetto: colonne meno uno', 'Passaggio 1: 4 colonne', 'In sintesi: df = colonne - 1']

def mcq(q, o, ew):
    return {'t': 'mcq', 'lv': 'Applicativo', 'q': q, 'o': o, 'e': E, 'ew': ew, 'cit': CIT}

CASI = {
    'A': mcq('Quanti gradi di libertà ha un test di omogeneità con 4 colonne e 2 righe?', ['3', '8', '4', '7', '6'],
             ['Errore di calcolo moltiplicando le dimensioni senza sottrarre 1 (4 × 2).', 'Confonde i gradi di libertà con il numero di colonne, 4.',
              'Errore di conteggio: somma colonne e righe (4 + 2).', 'Considera il numero di celle meno uno (8 – 1).']),
    'B': mcq('Quanti gradi di libertà ha un test di omogeneità con 4 colonne e 2 righe?', ['3', '8', '4', '7', '6'],
             ['Errore di calcolo moltiplicando le dimensioni senza sottrarre 1 (4 × 2).', 'Errore confondendo i gradi di libertà con il numero totale di colonne.',
              'Errore sommando anziché moltiplicare i termini (4 – 1 + 2 – 1).', 'Errore considerando il numero totale di celle meno uno (8 – 1).']),
    'C1': mcq('Quale equazione descrive il compenso y di un istruttore con x studenti?', ['y = 50 + 20x', 'y = 20 + 50x', 'y = 50x + 20', 'y = 70x', 'y = 20x'],
              ['Scambia quota fissa e quota per studente.', 'Scambia i coefficienti.', 'Somma le due quote.', 'Dimentica la quota fissa.']),
    'C2': mcq('Quale frazione dei casi resta dopo il primo dimezzamento?', ['0,5', '0.50', '0,25', '0,75', '1'], ['Uguale alla corretta.', 'Doppio dimezzamento.', 'Complemento.', 'Nessun dimezzamento.']),
    'C3': mcq('Quale equazione descrive il compenso y di un istruttore con x studenti?', ['y = 50 + 20x', 'y = 20 + 50x', 'y = 70x', 'y = 20x', 'y = 50x'],
              ['Scambia quota fissa e quota per studente.', 'Somma le due quote.', 'Dimentica la quota fissa.', 'Usa la quota fissa come quota per studente.']),
    'D1': mcq('Quale strumento grafico aiuta a capire se due variabili sono legate?', ['Linear regression and correlation', 'Istogramma', 'Diagramma a torta', 'Box plot', 'Tabella di frequenza'],
              ['Mostra una sola variabile.', 'Mostra proporzioni.', 'Mostra la distribuzione.', 'Conta le frequenze.']),
    'D2': mcq('Secondo McGregor, che cosa caratterizza la Teoria X?', ['Controllo stretto di ogni task', 'Autonomia del personale', 'Lavoro di gruppo', 'Fiducia reciproca', 'Delega ampia'],
              ['È la Teoria Y.', 'È la Teoria Y.', 'È la Teoria Y.', 'È la Teoria Y.']),
    'D3': mcq('Quale agenzia federale coordina la U.S. Department of Homeland Security Investigations Division?', ['Il Dipartimento della Sicurezza Interna', 'Il Dipartimento di Giustizia federale', 'Il Dipartimento della Difesa nazionale', 'Il Dipartimento del Tesoro federale', 'L’Agenzia spaziale nazionale USA'],
              ['Si occupa di processi.', 'Si occupa di difesa.', 'Si occupa di finanze.', 'Si occupa di spazio.']),
    'D4': mcq('Quanto costa un servizio di videoscrittura con tariffa oraria e costo fisso, dopo il test di feedback?', ['y = 32x + 31,50', 'y = 31,50x + 32', 'y = 32x', 'y = 31,50x', 'y = 63,50x'],
              ['Scambia i coefficienti.', 'Dimentica il costo fisso.', 'Usa il costo fisso come tariffa.', 'Somma i due valori.']),
    'F': dict(mcq('Quale strumento misura la forza del legame lineare fra due variabili?', ['La correlazione', 'La media', 'La moda', 'La mediana', 'Il campo di variazione'],
              ['«La media» descrive una sola variabile.', '«La moda» è il valore più frequente.', '«La mediana» divide i dati a metà.', '«Il campo di variazione» misura la dispersione.']),
              e=['Cosa chiede: lo strumento per il legame. Il concetto: la correlazione misura la forza. Passaggio 1: escludi le misure di una sola variabile. In sintesi: correlazione = forza del legame.']),
    'D5': mcq('Che cosa si intende per fatica da compassione (compassion fatigue) e quale pratica di consapevolezza (mindfulness) la riduce?', ['Esaurimento emotivo da empatia', 'Un deficit di memoria', 'Una malattia genetica', 'Un disturbo del sonno', 'Una forma di ansia sociale'],
              ['È cognitivo, non emotivo.', 'Non è ereditaria.', 'Riguarda il sonno.', 'Riguarda le relazioni sociali.']),
    'H1': mcq('Durante la fase di analisi esplorativa dei dati nel lab, quanti intervalli sono richiesti?', ['Cinque o sei', 'Dieci', 'Due', 'Venti', 'Tre'], ['Troppi.', 'Troppo pochi.', 'Troppi.', 'Pochi.']),
    'H2': mcq("Qual è l'obiettivo principale del 'Lab 1: Chi-Square Goodness-of-Fit' descritto nella fonte?", ['Verificare l\'adattamento', 'Stimare la media', 'Calcolare la varianza', 'Ordinare i dati', 'Contare le celle'], ['No.', 'No.', 'No.', 'No.']),
    'H3': mcq('Quale dei seguenti elementi è elencato nella tabella come segno di traffico di esseri umani?', ['Non avere documenti', 'Avere un lavoro', 'Viaggiare spesso', 'Parlare due lingue', 'Avere figli'], ['No.', 'No.', 'No.', 'No.']),
    'H4': mcq('Quale esame di laboratorio conferma la diagnosi di ipotiroidismo?', ['Il dosaggio del TSH', 'La glicemia', 'L\'emocromo', 'La creatinina', 'La bilirubina'], ['No.', 'No.', 'No.', 'No.']),
    'I1': mcq('Come viene definita la violenza fisica o psicologica usata per controllare la vittima?', ['Force', 'Exploitation', 'Vulnerability', 'Debt bondage', 'Trafficking'], ['No.', 'No.', 'No.', 'No.']),
    'I2': mcq("Qual è l'obiettivo di un test di bontà di adattamento (Goodness-of-Fit)?", ['Verificare la distribuzione dei dati', 'Confrontare due medie note', 'Stimare una varianza ignota', 'Ordinare i dati raccolti', 'Contare le celle vuote'], ['No.', 'No.', 'No.', 'No.']),
    'K1': mcq('Quale cambiamento ha subito la pratica infermieristica in psichiatria con la pandemia?', ["L'adozione della telemedicina", "L'eliminazione totale dei colloqui clinici", 'La chiusura definitiva dei servizi di crisi', "L'uso esclusivo della corrispondenza postale", 'Un aumento dei ricoveri'], ['No.', 'No.', 'No.', 'No.']),
    'K2': mcq('Quanti intervalli sono richiesti per i dati?', ['Cinque o sei', 'Solo cinque', 'Solo sei', 'Dieci', 'Il valore medio osservato in tutte le celle'], ['No.', 'No.', 'No.', 'No.']),
    'K3': mcq("Quale caratteristica definisce un'intervista strutturata rispetto a una non strutturata?", ["L'uso di una valutazione standard per ogni risposta", "La libertà di porre domande diverse a ogni candidato", 'La focalizzazione esclusiva sui segnali non verbali', "L'assenza di domande preparate in anticipo", 'La valutazione basata esclusivamente sulla somiglianza'], ['No.', 'No.', 'No.', 'No.']),
    'H5': mcq('Quale condizione minima deve valere per ciascuna cella della tabella in un test di omogeneità?', ['Almeno cinque', 'Almeno dieci', 'Maggiore di zero', 'Almeno venti', 'Superiore alla media'], ['No.', 'No.', 'No.', 'No.']),
    'M': dict(mcq('Durante la preparazione del test, quale percentile corrisponde al terzo quartile?', ['Il 75° percentile', 'Il 25° percentile', 'Il 50° percentile', 'Il 37° percentile', 'Il 63° percentile'], ['No.', 'No.', 'No.', 'No.']),
              cit=[{'t': 'f. 3 rd quartile = ________'}]),
    'N1': mcq("Quale coppia di ipotesi definisce il test per l'omogeneità?", ['H0: Le distribuzioni sono uguali', 'H0: Le distribuzioni sono diverse; Ha: sono uguali.', 'H0: Le popolazioni sono indipendenti; Ha: sono dipendenti.', 'H0: Le medie sono uguali; Ha: sono diverse.', 'H0: Le varianze sono uguali; Ha: sono diverse.'], ['No.', 'No.', 'No.', 'No.']),
    'N2': mcq('Quale legame unisce due atomi che condividono una coppia di elettroni?', ['Legame covalente', 'Covalent bonding', 'Legame ionico', 'Legame metallico', 'Ponte a idrogeno'], ['No.', 'No.', 'No.', 'No.']),
    'K4': mcq('Come si riflette la luce su uno specchio piano?', ["Con l'angolo di riflessione uguale a quello di incidenza", 'Solo con raggi perpendicolari allo specchio', 'Esclusivamente con luce monocromatica', 'Solamente se lo specchio è curvo verso l’interno', 'Soltanto quando la superficie è bagnata'], ['No.', 'No.', 'No.', 'No.']),
    'K4b': mcq('Quale molecola attraversa la membrana per diffusione semplice?', ["L'ossigeno", 'Only large proteins', 'Only glucose with a carrier', 'Only charged ions', 'Nessuna molecola'], ['No.', 'No.', 'No.', 'No.']),
    'K5': mcq('Che cosa compone la membrana plasmatica?', ['Fosfolipidi, proteine e colesterolo', 'Non solo lipidi ma anche acidi nucleici', 'Non solo proteine ma anche amido', 'Solo fosfolipidi senza proteine', 'Cellulosa e lignina'], ['No.', 'No.', 'No.', 'No.']),
    'N3': mcq('Quale presidente firmò il Proclama di emancipazione?', ['Abraham Lincoln', 'George Washington', 'Thomas Jefferson', 'Andrew Jackson', 'Kraepelin'], ['No.', 'No.', 'No.', 'No.']),
    'N4': mcq('Quale sistema di memoria mantiene le informazioni per pochi secondi?', ['La memoria di lavoro', 'Il working memory buffer', 'La memoria semantica', 'La memoria episodica', 'La memoria procedurale'], ['No.', 'No.', 'No.', 'No.']),
    'H6': mcq('Nella figura 3, quale organulo produce ATP?', ['Il mitocondrio', 'Il ribosoma', 'Il lisosoma', 'Il nucleo', 'Il vacuolo'], ['No.', 'No.', 'No.', 'No.']),
    'H7': mcq("Nel grafico di Lineweaver-Burk, che cosa indica l'intercetta sull'asse y?", ['Il reciproco di Vmax', 'La Km', 'Il reciproco di Km', 'La Vmax', 'La pendenza'], ['No.', 'No.', 'No.', 'No.']),
    'L': dict(mcq('Quale domanda ilinfermiere può rivolgere al paziente?', ['Hai subito minacce?', 'Qual è il tuo reddito?', 'Che hobby hai fuori casa?hanno', 'Che studi hai fatto?', 'Quanti anni hai?'], ['No.', 'No.', 'No.', 'No.']),
              e=["Cosa chiede: la domanda che l'infermiere può fare.", 'Il concetto: indizi di coercizione.', 'Passaggio 1: cerca le minacce.', 'In sintesi: minacce = indizio.']),
    'P3': mcq('Quali effetti collaterali danno gli antipsicotici a 300 kelvin di temperatura ambiente?', ['Sintomi parkinsoniani', 'Ipertensione', 'Febbre', 'Tosse', 'Insonnia'], ['No.', 'No.', 'No.', 'No.']),
    'Q1': mcq('Quale proprietà ha un gas nobile rispetto alla combustione?', ['Ininfiammabile', 'Infiammabile', 'Esplosivo', 'Comburente', 'Ossidante'], ['No.', 'No.', 'No.', 'No.']),
    'Q2': mcq('Che effetto ha un valore anomalo isolato sulla mediana di un campione grande?', ['È ininfluente', 'È influente', 'La raddoppia', 'La annulla', 'La rende negativa'], ['No.', 'No.', 'No.', 'No.']),
    'Q3': dict(mcq('Quale grandezza si conserva in un urto elastico?', ["L'energia cinetica totale", 'La sola velocità', 'La temperatura', 'La massa di un solo corpo', "L'accelerazione"],
               ['Cambia in modulo (cx-1a2b3c4d, p. 12).', 'Non è in gioco.', 'Non si conserva.', 'Cambia.']),
               e=['Cosa chiede: la grandezza conservata [[Fisica.pdf, p. 40]] ⟨12⟩', 'Il concetto: urto elastico', 'Passaggio 1: niente dissipazione', 'In sintesi: si conserva l\'energia cinetica']),
    'R': dict(mcq('Quale classe di antiaritmici blocca i canali del sodio con cinetica rapida?', ['La classe IB', 'La classe IC', 'La classe II', 'La classe III', 'La classe IV'],
              ['Cinetica lenta (fonte 10).', 'Agisce sui recettori beta (frase 3).', 'Prolunga la ripolarizzazione, descritta nella fonte 28.', 'Blocca i canali del calcio.']),
              e=['Cosa chiede: la cinetica di chinidina (fonte 10) e procainamide (fonte 14)', 'Il concetto: molecola anfipatica inserita nella membrana (fonte 36, 37)',
                 'Passaggio 1: controindicazione citata nella fonte 28.', 'In sintesi: le fonti di energia rinnovabili e la fonte primaria restano parole normali']),
    # S (giudici v3): rimandi al libro scritti a parole (fisica, storia, biologia) e, per controllo, contenuto con le stesse parole (economia, medicina)
    'S1': mcq('Quale settore medico cita il testo tra gli ambiti di applicazione?', ['La diagnostica per immagini', 'La chirurgia', 'La pediatria', 'La dermatologia', 'L\'ortopedia'], ['No.', 'No.', 'No.', 'No.']),
    'S2': mcq('Qual è lo scopo della storiografia come indicato nell\'introduzione?', ['Ricostruire il passato dalle fonti', 'Prevedere il futuro', 'Giudicare i sovrani', 'Elencare le date', 'Raccontare miti'], ['No.', 'No.', 'No.', 'No.']),
    'S3': mcq('Quale abilità rientra negli obiettivi della sezione sulla membrana?', ['Descrivere il doppio strato', 'Contare i cromosomi', 'Misurare il pH', 'Sequenziare il DNA', 'Coltivare batteri'], ['No.', 'No.', 'No.', 'No.']),
    'S4': mcq('Quali effetti ebbe l\'introduzione dell\'euro sui prezzi al consumo?', ['Un aumento percepito dei prezzi', 'Un crollo dei salari', 'La fine del commercio', 'Il ritorno al baratto', 'Nessun cambio di valuta'], ['No.', 'No.', 'No.', 'No.']),
    # T (giudici v3): citazioni che non affermano un fatto: domanda d'esercizio (fisica), obiettivi della sezione (fisica in inglese, biologia in italiano)
    'T1': dict(mcq('Qual è la resistenza equivalente di N resistori uguali in parallelo?', ['R/N', 'NR', 'R', 'R²', 'N/R'], ['No.', 'No.', 'No.', 'No.']),
               cit=[{'t': 'How much do N identical resistors, placed side by side, slow the current down?'}]),
    'T4': dict(mcq('Qual è la resistenza equivalente di N resistori uguali in parallelo?', ['R/N', 'NR', 'R', 'R²', 'N/R'], ['No.', 'No.', 'No.', 'No.']),
               cit=[{'t': 'How much do N identical resistors, placed side by side, slow the current down?'}, {'t': 'The degrees of freedom for the test of homogeneity are (number of columns - 1).'}]),
    'T2': dict(mcq('A cosa serve un trasformatore?', ['A cambiare la tensione', 'A generare carica', 'A immagazzinare energia', 'A misurare la corrente', 'A isolare i fili'], ['No.', 'No.', 'No.', 'No.']),
               cit=[{'t': '7.4 Changing the Voltage LEARNING OBJECTIVES By the end of this section you will be able to: • Say what a transformer is for'}]),
    'T3': dict(mcq('Che cosa forma il doppio strato della membrana?', ['I fosfolipidi', 'Gli zuccheri', 'Gli acidi nucleici', 'Le vitamine', 'I sali minerali'], ['No.', 'No.', 'No.', 'No.']),
               cit=[{'t': 'Al termine di questa sezione sarai in grado di descrivere la struttura della membrana.'}]),
    'Q4': mcq('Come si chiamano i dati con due variabili per ogni unità?', ['Bivariate data', 'Dati univariati', 'Dati nominali', 'Dati ordinali', 'Dati discreti'], ['No.', 'No.', 'No.', 'No.']),
    'Q5': mcq('Quale struttura circonda la cellula?', ['Cell membrane', 'Il nucleo', 'Il citoplasma', 'Il ribosoma', 'Il mitocondrio'], ['No.', 'No.', 'No.', 'No.']),
    'Q7': mcq('Quale divisione federale tutela i salari minimi?', ['Wage and Hour Division', 'Il Dipartimento della Difesa', 'Il Senato', 'La Corte suprema', 'Il Tesoro'], ['No.', 'No.', 'No.', 'No.']),
    'Q8': mcq('A quale specie appartiene l\'uomo moderno?', ['Homo sapiens', 'Homo erectus', 'Homo habilis', 'Australopithecus afarensis', 'Pan troglodytes'], ['No.', 'No.', 'No.', 'No.']),
    'Q9': mcq('Quale misura descrive la dispersione dei dati?', ['Standard Deviation', 'La media', 'La moda', 'La mediana', 'Il massimo'], ['No.', 'No.', 'No.', 'No.']),
    'Q11': mcq('Quali politiche sostengono la spesa pubblica anticiclica?', ['Le politiche keynesiane', 'Le politiche monetariste', 'Il pareggio di bilancio', 'Il protezionismo', 'Il laissez-faire'], ['No.', 'No.', 'No.', 'No.']),
    'Q6': mcq('Quale struttura circonda la cellula?', ['La membrana cellulare', 'Il nucleo', 'Il citoplasma', 'Il ribosoma', 'Il mitocondrio'], ['No.', 'No.', 'No.', 'No.']),
    'U1': mcq('Che cosa va definito prima di descrivere un fenomeno fisico?', ['La grandezza fisica', 'La costante di Planck', 'Il modello teorico', "L'unità di misura", "L'esperimento di riferimento"],
              [': è una costante fondamentale, non la prima definizione.', ': si costruisce dopo le grandezze.', ': viene dopo la grandezza.', ': serve a verificare.']),
    'U2': mcq('Quale molecola forma il doppio strato della membrana?', ['I fosfolipidi', 'Gli zuccheri', 'Gli acidi nucleici', 'Le vitamine', 'I sali minerali'],
              ['«Gli zuccheri» stanno sul glicocalice.', '«Gli acidi nucleici» stanno nel nucleo.', 'applicazione0', 't0']),
    'U3': dict(mcq('Quale soluzione è satura a 20 °C?', ['Quella con 36,2 g di sale in 100 g di acqua', 'Quella con 10 g', 'Quella con 20 g', 'Quella con 30 g', 'Quella con 5 g'], ['No.', 'No.', 'No.', 'No.']),
               e=['Cosa chiede: la soluzione satura (frase).', 'Il concetto: equilibrio dinamico (frase e) (cit. 11) ().', 'Passaggio 1: il risparmio (fonte di finanziamento) e la dose (fonte p. 834).', 'In sintesi: limite di solubilità (fonte ⟨3⟩).']),
    'E': mcq('Che cosa hanno in più le interviste strutturate rispetto a quelle libere?', ['Una validità più alta', 'Un costo più basso', 'Una durata maggiore', 'Meno domande', 'Più candidati'],
             ['«Una durata maggiore» non c’entra: la fonte non ne parla.', '«Un costo più basso» non è indicato dalla fonte.',
              'Il numero di domande non cambia fra i due tipi.', 'Il numero di candidati non dipende dal tipo di intervista.']),
}

with sync_playwright() as p:
    b = p.chromium.launch()
    # 12/12: F (perché dei distrattori su richiesta) è accesa per difetto; questo test controlla il braccio A, che resta con imc-quiz-perche = 'sempre'
    _ctx = b.new_context(service_workers='block'); _ctx.add_init_script("localStorage.setItem('imc-quiz-perche', 'sempre')")
    pg = _ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof FiltroQuiz !== 'undefined'); }")
    r = pg.evaluate("""([casi, fonte]) => Object.fromEntries(Object.entries(casi).map(([k, d]) => { const x = JSON.parse(JSON.stringify(d));
      return [k, { p: FiltroQuiz.controlla(x, fonte, []), ew: x.ew, e: x.e, q: x.q, o: x.o, cit: x.cit }]; }))""", [CASI, FONTE])
    FONTE_IT = ('Nel Sistema Internazionale la forza si misura in newton, il lavoro in joule, la potenza in watt e la temperatura assoluta in kelvin. '
                'La pressione è il rapporto fra la forza e la superficie e si misura in pascal. Le proteine hanno una struttura primaria, secondaria e terziaria. '
                'Lo schermo è formato da pixel. Gli enzimi sono proteine che accelerano le reazioni.')
    PIT = {'P1': mcq('In quale unità si misura la potenza nel Sistema Internazionale?', ['In watt', 'In newton', 'In kelvin', 'In joule', 'In pascal'], ['No.', 'No.', 'No.', 'No.']),
           'P2': mcq('Come si chiama il ripiegamento della catena di una proteina?', ['Il folding della catena', 'La struttura primaria', 'La denaturazione', 'La traduzione', 'La trascrizione'], ['No.', 'No.', 'No.', 'No.'])}
    MISTA = ('[[appunti.pdf, p. 1]]\nNegli appunti del corso la regressione lineare stima la retta che meglio descrive la relazione fra due variabili. '
             'La pendenza della retta indica di quanto cambia la variabile dipendente. Il coefficiente di correlazione misura la forza della relazione.\n\n'
             '[[book.pdf, p. 2]]\nBivariate data has two variables.')
    NUMF = ('[[fis, p. 492]]\nLight needs no medium to travel. Astronomers write its speed with the letter c and measure the sky with it.\n[[fis, p. 493]]\nLight crosses empty space at c = 3.00 × 10^8 m/s, and nothing faster has been measured.\n'
            '[[chi, p. 120]]\nUn gas ideale occupa un volume che dipende da pressione e temperatura. A STP il volume molare di un gas ideale vale 22,4 L.\n')
    NUMQ = [('Qual è la velocità della luce nel vuoto?', ['3.00 × 10^8 m/s', '3.00 × 10^6 m/s', '1.50 × 10^8 m/s', '3.00 × 10^5 km/h', '9.81 m/s'], 'Astronomers write its speed with the letter c and measure the sky with it.', 'Light crosses empty space at c = 3.00 × 10^8 m/s, and nothing faster has been measured.', 'fis, p. 493'),
            ('Quanto vale il volume molare di un gas ideale a STP?', ['22,4 L', '11,2 L', '44,8 L', '24,5 L', '2,24 L'], 'Un gas ideale occupa un volume che dipende da pressione e temperatura.', 'A STP il volume molare di un gas ideale vale 22,4 L.', 'chi, p. 120'),
            ('Quanto vale il volume molare di un gas reale a 500 K?', ['37,1 L', '11,2 L', '44,8 L', '24,5 L', '2,24 L'], 'Un gas ideale occupa un volume che dipende da pressione e temperatura.', None, None)]
    nr = pg.evaluate("""([casi, fonte]) => casi.map(([q, o, c]) => { const d = { t: 'mcq', lv: 'Applicativo', q, o, e: ['Cosa chiede: il valore', 'Il concetto: la costante', 'Passaggio 1: leggi', 'In sintesi: ricorda'],
        ew: ['«' + o[1] + '» sbaglia la potenza.', '«' + o[2] + '» dimezza.', '«' + o[3] + '» cambia unità.', '«' + o[4] + '» è un\\'altra costante.'], cit: [{ t: c, f: 'x' }] };
      FiltroQuiz.controlla(d, fonte, []); return d.cit; })""", [NUMQ, NUMF])
    for (q, o, c, attesa, f), cit in zip(NUMQ, nr):
        if attesa: ok(len(cit) == 2 and cit[0]['t'] == c and cit[1]['t'] == attesa and cit[1].get('f') == f, 'P: «%s» → aggiunta la frase col numero (%s)' % (o[0], cit))
        else: ok(len(cit) == 1, 'P: numero assente dalle fonti → nessuna aggiunta (%s)' % cit)
    mi = pg.evaluate("([d, fonte]) => FiltroQuiz.controlla(JSON.parse(JSON.stringify(d)), fonte, [])", [CASI['Q4'], MISTA])
    ok(any(m.startswith('parole inglesi') and 'Bivariate data' in m for m in mi), 'Q10: fonte mista (appunti italiani + libro inglese) → «Bivariate data» resta inglese (%s)' % mi)
    ri = pg.evaluate("([casi, fonte]) => Object.fromEntries(Object.entries(casi).map(([k, d]) => [k, FiltroQuiz.controlla(JSON.parse(JSON.stringify(d)), fonte, [])]))", [PIT, FONTE_IT])
    ok(not any(m.startswith('parole inglesi') for m in ri['P1']), 'P1: fonte italiana di fisica, «watt», «newton», «kelvin» → non inglesi (%s)' % ri['P1'])
    ok(any(m.startswith('parole inglesi') and 'folding' in m for m in ri['P2']), 'P2: fonte italiana di biologia, «folding» assente dalla fonte → parole inglesi (%s)' % ri['P2'])
    ok(not any(m.startswith('parole inglesi') for m in r['P3']['p']), 'P3: fonte inglese, «parkinsoniani» e «300 kelvin» → non inglesi (%s)' % r['P3']['p'])
    ok(r['Q1']['o'][0] == 'Ininfiammabile' and r['Q2']['o'][0] == 'È ininfluente', 'Q1-Q2: «Ininfiammabile», «ininfluente» restano (%s · %s)' % (r['Q1']['o'][0], r['Q2']['o'][0]))
    ok(not any(re.search(r'\b(?:fonte|frasi?) \d', x) for x in r['R']['e'] + r['R']['ew']) and 'fonti di energia' in r['R']['e'][3] and 'fonte primaria' in r['R']['e'][3]
       and r['R']['e'][2] == 'Passaggio 1: controindicazione citata.' and r['R']['ew'][0] == 'Cinetica lenta.',
       'R: numeri di frase ripresi a parole tolti, «fonti di energia» e «fonte primaria» restano (%s · %s)' % (r['R']['e'][0], r['R']['ew'][2]))
    ok(not r['U1']['p'] and r['U1']['ew'][0].startswith('«La costante di Planck»:') and r['U1']['ew'][3].startswith("«L'esperimento di riferimento»:"),
       'U1: «perché» senza opzione → l’opzione davanti, domanda pronta (%s · %s)' % (r['U1']['p'], r['U1']['ew'][0]))
    ok(any('servono 4' in m for m in r['U2']['p']), 'U2: «applicazione0», «t0» non sono spiegazioni → servono 4 «perché» (%s)' % r['U2']['p'])
    ok(r['U3']['e'][0] == 'Cosa chiede: la soluzione satura.' and r['U3']['e'][1] == 'Il concetto: equilibrio dinamico.' and r['U3']['e'][3] == 'In sintesi: limite di solubilità.'
       and r['U3']['e'][2] == 'Passaggio 1: il risparmio (fonte di finanziamento) e la dose (fonte p. 834).', 'U3: segnaposti di frase e citazione tolti, il resto resta (%s)' % r['U3']['e'])
    for k in ('S1', 'S2', 'S3'): ok(any(m.startswith('riferimento al') for m in r[k]['p']), '%s: rimando al libro a parole → scartata (%s)' % (k, r[k]['p']))
    ok(not any(m.startswith('riferimento al') for m in r['S4']['p']), 'S4: «l\'introduzione dell\'euro» è contenuto, resta (%s)' % r['S4']['p'])
    for k in ('T1', 'T2', 'T3'): ok(any(m.startswith('citazione che non afferma') for m in r[k]['p']), '%s: citazione che non afferma un fatto → scartata (%s)' % (k, r[k]['p']))
    ok(not any(m.startswith('citazione che non afferma') for m in r['A']['p'] + r['Q3']['p']), 'T: una citazione che afferma un fatto resta valida')
    ok(not any(m.startswith('citazione che non afferma') for m in r['T4']['p']) and len(r['T4']['cit']) == 1, 'T4: la domanda d\'esercizio accanto a una frase vera si toglie, la domanda resta (%s · %d citazioni)' % (r['T4']['p'], len(r['T4']['cit'])))
    ok(not any('cx-' in x or 'p. 12' in x for x in r['Q3']['ew']) and not any('[[' in x or '⟨' in x for x in r['Q3']['e']), 'Q3: intestazioni interne tolte (%s · %s)' % (r['Q3']['ew'][0], r['Q3']['e'][0]))
    ok(not any(m.startswith('parole inglesi') for m in r['Q8']['p'] + r['Q11']['p']), 'Q8, Q11: «Homo sapiens» (biologia), «keynesiane» (economia) restano (%s · %s)' % (r['Q8']['p'], r['Q11']['p']))
    ok(any(m.startswith('parole inglesi') for m in r['Q9']['p']), 'Q9: «Standard Deviation» (nella fonte in minuscolo) → parole inglesi (%s)' % r['Q9']['p'])
    ok(any(m.startswith('parole inglesi') and 'Bivariate data' in m for m in r['Q4']['p']), 'Q4: «Bivariate data» copiata dalla fonte inglese → parole inglesi (%s)' % r['Q4']['p'])
    ok(any(m.startswith('parole inglesi') and 'Cell membrane' in m for m in r['Q5']['p']), 'Q5: «Cell membrane» → parole inglesi (%s)' % r['Q5']['p'])
    ok(not any(m.startswith('parole inglesi') for m in r['Q7']['p']), 'Q7: nome proprio di un ente («Wage and Hour Division», diritto) → resta (%s)' % r['Q7']['p'])
    ok(not any(m.startswith('parole inglesi') for m in r['Q6']['p']), 'Q6: opzioni in italiano → nessun «parole inglesi» (%s)' % r['Q6']['p'])
    A = r['A']
    ok(not A['p'] and A['ew'] == [CASI['A']['ew'][0], CASI['A']['ew'][1], CASI['A']['ew'][3], CASI['A']['ew'][2]],
       'A: spiegazioni scambiate fra «7» e «6» riordinate in locale, nessun problema (%s · %s)' % (A['p'], [x[:30] for x in A['ew']]))
    ok(any('non corrisponde alla sua opzione' in m for m in r['B']['p']), 'B: «(4 – 1 + 2 – 1)» accanto a «7» e «(8 – 1)» accanto a «6» → scartata (%s)' % r['B']['p'])
    ok(any('opzioni equivalenti' in m for m in r['C1']['p']), 'C1: «y = 20 + 50x» e «y = 50x + 20» equivalenti → scartata (%s)' % r['C1']['p'])
    ok(any('opzioni equivalenti' in m for m in r['C2']['p']), 'C2: «0,5» e «0.50» equivalenti → scartata (%s)' % r['C2']['p'])
    ok(not r['C3']['p'], 'C3: formule diverse → nessun problema (%s)' % r['C3']['p'])
    for k, parola in (('D1', 'regression'), ('D2', 'task')):
        ok(any(m.startswith('parole inglesi') and parola in m for m in r[k]['p']), '%s: «%s» → «parole inglesi» (%s)' % (k, parola, r[k]['p']))
    ok(not r['D3']['p'], 'D3: nome proprio di un ente in inglese → nessun problema (%s)' % r['D3']['p'])
    ok(not r['D5']['p'], 'D5: termini di disciplina tradotti con l’originale tra parentesi → nessun problema (%s)' % r['D5']['p'])
    ok(not r['D4']['p'], 'D4: prestiti d’uso generale («test», «feedback») → nessun problema (%s)' % r['D4']['p'])
    for k in ('H1', 'H2', 'H3'):
        ok(any(m.startswith('riferimento al') for m in r[k]['p']), '%s: rimando al materiale → scartata (%s)' % (k, r[k]['p']))
    ok(not r['H4']['p'], 'H4: «esame di laboratorio» è contenuto, non rimando → nessun problema (%s)' % r['H4']['p'])
    ok(any(m.startswith('parole inglesi') for m in r['I1']['p']), 'I1: opzioni inglesi con la maiuscola → «parole inglesi» (%s)' % r['I1']['p'])
    ok(not r['I2']['p'], 'I2: «Goodness-of-Fit» tra parentesi → nessun problema (%s)' % r['I2']['p'])
    ok(any(m.startswith('distrattori estremi') for m in r['K1']['p']), 'K1: distrattori estremi → scartata (%s)' % r['K1']['p'])
    ok(any(m.startswith('citazione con spazi da compilare') for m in r['M']['p']), "M: citazione = riga d'esercizio da compilare → scartata (%s)" % r['M']['p'])
    ok(any(m.startswith('la corretta ha un formato diverso') for m in r['N1']['p']), 'N1: corretta «H0: …» fra distrattori «H0: …; Ha: …» → scartata (%s)' % r['N1']['p'])
    ok(any(m.startswith('parole inglesi') for m in r['N2']['p']), 'N2: «Covalent bonding» (chimica) → parole inglesi (%s)' % r['N2']['p'])
    ok(not r['N3']['p'], 'N3: nomi propri con w, th, k («George Washington», «Kraepelin») → nessun problema (%s)' % r['N3']['p'])
    ok(any(m.startswith('parole inglesi') for m in r['N4']['p']), 'N4: «working memory buffer» (psicologia) → parole inglesi (%s)' % r['N4']['p'])
    ok(any(m.startswith('riferimento al') for m in r['H6']['p']), 'H6: «Nella figura 3» (biologia) → scartata (%s)' % r['H6']['p'])
    ok(not r['H7']['p'], 'H7: «Nel grafico di Lineweaver-Burk» (biochimica) è contenuto → nessun problema (%s)' % r['H7']['p'])
    ok(not r['K3']['p'], 'K3: due «esclusivamente» plausibili → nessun problema (%s)' % r['K3']['p'])
    ok(not r['H5']['p'], 'H5: «cella della tabella» è contenuto in statistica → nessun problema (%s)' % r['H5']['p'])
    ok(any(m.startswith('distrattori estremi') for m in r['K4']['p']), 'K4: «Solo…», «Esclusivamente…», «Solamente…», «Soltanto…» → distrattori estremi (%s)' % r['K4']['p'])
    ok(any(m.startswith('distrattori estremi') for m in r['K4b']['p']), 'K4b: «Only…» ×3 + «Nessuna» → distrattori estremi (%s)' % r['K4b']['p'])
    ok(not any(m.startswith('distrattori estremi') for m in r['K5']['p']), 'K5: «non solo… ma anche» non conta (%s)' % r['K5']['p'])
    ok(not r['K2']['p'], 'K2: «Solo cinque», «tutte le celle» → nessun problema (%s)' % r['K2']['p'])
    ok("l'infermiere" in r['L']['q'] and r['L']['o'][2] == 'Che hobby hai fuori casa?' and not r['L']['p'], 'L: refusi riparati (%s · %s · %s)' % (r['L']['q'], r['L']['o'][2], r['L']['p']))
    E2 = r['E']
    ok(not E2['p'] and E2['ew'][0] == CASI['E']['ew'][1] and E2['ew'][1] == CASI['E']['ew'][0],
       'E: spiegazioni testuali scambiate («un costo più basso» ↔ «una durata maggiore») riordinate (%s · %s)' % (E2['p'], [x[:25] for x in E2['ew']]))
    ok(not r['F']['p'], 'F: passaggi in una frase con le etichette → nessun problema (%s)' % r['F']['p'])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
