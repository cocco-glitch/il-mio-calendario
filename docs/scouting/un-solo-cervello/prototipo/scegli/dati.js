// Dati inventati: titoli dagli indici di libri aperti (OpenStax, Biology 2e e College Physics 2e), minuti e segni finti.
const LIBRI = { bio: ['Biologia', `
Lo studio della vita: Il metodo scientifico | Temi e livelli di organizzazione
Le basi chimiche della vita: Atomi, isotopi, ioni e molecole | L’acqua | Il carbonio
Macromolecole biologiche: Sintesi delle macromolecole | Carboidrati | Lipidi | Proteine | Acidi nucleici
Struttura della cellula: Come si studiano le cellule | Cellule procariotiche | Cellule eucariotiche | Sistema di endomembrane | Citoscheletro | Giunzioni fra cellule
Membrane: Componenti e struttura | Trasporto passivo | Trasporto attivo | Endocitosi ed esocitosi
Metabolismo: Energia e metabolismo | Energia libera e di attivazione | Le leggi della termodinamica | ATP | Enzimi
Respirazione cellulare: Energia nei sistemi viventi | Glicolisi | Piruvato e ciclo di Krebs | Fosforilazione ossidativa | Metabolismo senza ossigeno | Legami con le altre vie metaboliche | Regolazione della respirazione
Fotosintesi: Che cos’è la fotosintesi | Reazioni alla luce | Ciclo di Calvin
Comunicazione fra cellule: Molecole segnale e recettori | Propagazione del segnale | Risposta al segnale | Segnali negli organismi unicellulari
Riproduzione cellulare: Divisione cellulare | Il ciclo cellulare | Controllo del ciclo cellulare | Cancro e ciclo cellulare | Divisione nei procarioti
Meiosi: Il processo della meiosi | Riproduzione sessuata
Mendel e l’ereditarietà: Gli esperimenti di Mendel | Caratteri ereditari | Leggi dell’ereditarietà
Ereditarietà moderna: Teoria cromosomica e associazione | Malattie cromosomiche
Struttura e funzione del DNA: Le basi storiche | Struttura e sequenziamento | Come si replica il DNA | Replicazione nei procarioti | Replicazione negli eucarioti | Riparazione del DNA
Geni e proteine: Il codice genetico | Trascrizione nei procarioti | Trascrizione negli eucarioti | Maturazione dell’RNA | Ribosomi e sintesi proteica
Espressione genica: Regolazione dell’espressione | Regolazione nei procarioti | Regolazione epigenetica | Regolazione della trascrizione | Regolazione dopo la trascrizione | Regolazione della traduzione | Cancro e regolazione genica
Biotecnologie e genomica: Biotecnologie | Mappe dei genomi | Sequenziamento dei genomi | Applicazioni della genomica | Genomica e proteomica
Evoluzione: Capire l’evoluzione | Come nascono le specie | Ritmi della speciazione
Evoluzione delle popolazioni: Evoluzione di una popolazione | Genetica di popolazione | Evoluzione adattativa
Virus: Evoluzione e struttura dei virus | Infezioni virali e ospiti | Prevenzione e cura | Prioni e viroidi
Batteri e archei: Diversità dei procarioti | Struttura dei procarioti | Metabolismo dei procarioti | Malattie batteriche | Batteri utili
Il corpo animale: Forma e funzione | Tessuti primari | Omeostasi
Nutrizione e digestione: Apparati digerenti | Nutrizione e produzione di energia | Processi della digestione | Regolazione della digestione
Sistema nervoso: Neuroni e glia | Come comunicano i neuroni | Sistema nervoso centrale | Sistema nervoso periferico | Malattie del sistema nervoso
Sensi: I processi sensoriali | Sensi somatici | Gusto e olfatto | Udito ed equilibrio | Vista
Sistema endocrino: Tipi di ormoni | Come agiscono gli ormoni | Ormoni e processi del corpo | Regolazione degli ormoni | Ghiandole endocrine
Apparato muscolo-scheletrico: Tipi di scheletro | Ossa | Articolazioni e movimento | Contrazione muscolare
Apparato respiratorio: Sistemi di scambio dei gas | Scambi attraverso le superfici respiratorie | Respirazione polmonare | Trasporto dei gas
Apparato circolatorio: Sistemi circolatori | Componenti del sangue | Cuore e vasi sanguigni | Flusso e pressione del sangue
Osmoregolazione ed escrezione: Osmoregolazione | I reni | Sistemi escretori | Scorie azotate | Controllo ormonale
Sistema immunitario: Immunità innata | Immunità adattativa | Anticorpi | Quando le difese non funzionano
Riproduzione e sviluppo: Metodi di riproduzione | Fecondazione | Anatomia riproduttiva | Controllo ormonale della riproduzione | Gravidanza e parto | Fecondazione e primo sviluppo | Organogenesi`],
fis: ['Fisica', `
Grandezze e misure: Grandezze fisiche e unità | Accuratezza e cifre significative | Stime
Moto in una dimensione: Spostamento | Vettori e sistemi di riferimento | Velocità | Accelerazione | Equazioni del moto | Caduta libera | Grafici del moto
Moto in due dimensioni: Vettori col metodo grafico | Vettori col metodo analitico | Moto del proiettile | Somma delle velocità
Leggi di Newton: Prima legge e inerzia | Seconda legge | Terza legge | Normale e tensione | Problemi con le forze
Attrito ed elasticità: Attrito | Resistenza dell’aria | Sforzo e deformazione
Moto circolare e gravitazione: Angolo e velocità angolare | Accelerazione centripeta | Forza centripeta | Gravitazione universale | Leggi di Keplero
Lavoro ed energia: Lavoro | Energia cinetica | Energia potenziale gravitazionale | Forze conservative | Conservazione dell’energia | Potenza | Lavoro ed energia nel corpo umano
Quantità di moto: Quantità di moto e forza | Impulso | Conservazione della quantità di moto | Urti elastici | Urti anelastici
Statica: Prima condizione di equilibrio | Seconda condizione di equilibrio | Stabilità | Macchine semplici | Muscoli e articolazioni
Fluidi in equilibrio: Densità | Pressione | Pressione e profondità | Principio di Pascal | Principio di Archimede | Tensione superficiale e capillarità | Pressioni nel corpo
Fluidi in movimento: Portata e velocità | Equazione di Bernoulli | Viscosità e legge di Poiseuille | Moto turbolento | Diffusione e osmosi
Temperatura e gas: Temperatura | Dilatazione termica | Legge dei gas ideali | Teoria cinetica | Cambiamenti di fase | Umidità ed evaporazione
Calore: Calore | Capacità termica | Calore latente | Conduzione | Convezione | Irraggiamento
Termodinamica: Primo principio | Primo principio e trasformazioni | Secondo principio | Macchina di Carnot | Entropia
Onde e suono: Legge di Hooke | Moto armonico semplice | Onde | Sovrapposizione e interferenza | Suono | Intensità del suono | Effetto Doppler | Ultrasuoni
Elettrostatica: Carica elettrica | Conduttori e isolanti | Legge di Coulomb | Campo elettrico | Potenziale elettrico | Condensatori
Corrente e circuiti: Corrente | Legge di Ohm | Potenza elettrica | Resistenze in serie e in parallelo | Leggi di Kirchhoff
Magnetismo: Campi magnetici | Forza su una carica in moto | Forza su un filo | Induzione e legge di Faraday
Ottica: Riflessione | Rifrazione | Lenti | L’occhio`],
// solo per provare la schermata con più di due materie
chi: ['Chimica', `
Atomi e legami: Struttura dell’atomo | Tavola periodica | Legame ionico | Legame covalente
Reazioni: Bilanciamento | Stechiometria | Ossidoriduzioni
Soluzioni: Concentrazione | Acidi e basi | pH e tamponi`],
sta: ['Statistica', `
Descrivere i dati: Media e mediana | Varianza | Grafici
Probabilità: Regole di base | Teorema di Bayes | Distribuzione normale
Inferenza: Intervalli di confidenza | Test di ipotesi | Correlazione`],
sto: ['Storia contemporanea', `
Ottocento: Restaurazione | Risorgimento | Seconda rivoluzione industriale
Novecento: Prima guerra mondiale | Fascismo | Seconda guerra mondiale | Guerra fredda`] };
const ERR = ['Enzimi', 'Glicolisi', 'Fosforilazione ossidativa', 'Trasporto attivo', 'Come si replica il DNA', 'Ribosomi e sintesi proteica', 'Leggi dell’ereditarietà', 'Come comunicano i neuroni', 'Seconda legge', 'Conservazione dell’energia', 'Equazione di Bernoulli', 'Principio di Archimede', 'Primo principio', 'Legge di Coulomb', 'Resistenze in serie e in parallelo'];
const INI = ['Trasporto passivo', 'Il ciclo cellulare', 'Il processo della meiosi', 'Equazioni del moto', 'Attrito', 'Legge dei gas ideali'], LEZ = ['Glicolisi', 'Cellule eucariotiche', 'Seconda legge'];
const CAP = [], TUTTI = [];
for (const m in LIBRI) LIBRI[m][1].trim().split('\n').forEach((r, i) => { const k = r.indexOf(': '), c = { id: m + i, m, t: r.slice(0, k), a: [] }; CAP.push(c);
  r.slice(k + 2).split(' | ').forEach((t, j) => { let x = 7; for (const y of m + i + t) x = (x * 31 + y.charCodeAt(0)) % 9973;
    const lez = LEZ.includes(t), a = { id: c.id + '-' + j, m, c, t, lez, ini: INI.includes(t), err: ERR.includes(t), min: lez ? 15 + x % 2 * 5 : 40 + x % 13 * 5 }; c.a.push(a); TUTTI.push(a); }); });
