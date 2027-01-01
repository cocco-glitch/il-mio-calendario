# Bussola a mondo (N94) — schizzo, 01/01/2027

Solo schizzo: nessun codice dell'app. Pagina privata: artefatto «Bussola a mondo».

**Direzione (unslop):** prodotto = mappa di un libro di studio; carattere = organico, preciso, da microscopio; mondo = citoscheletro e vetrini, inchiostro su carta; momenti = il groviglio del libro intero e l'argomento acceso; firma = i piccoli carichi che camminano sui filamenti quando la mappa è a riposo.

**File:** `index.html`, `stile.css`, `mondo.js` (albero, posizioni, disegno, gesti, ricerca, elenco), `legami-a-mano.js`, `estrai.py` (libro → dati), `foto.py` e `misure.py` (prove Playwright). `foto.py` cerca la pagina nella cartella `Q`: va adattata.

**I dati non sono nel repo**, perché sono ricavati dai libri: si rifanno con `estrai.py`.
- Biology 2e (Clark, Douglas, Choi; OpenStax): **CC BY-NC-SA 4.0**, e la pagina del libro vieta di darlo in pasto a un'AI senza permesso scritto. Lo script gira in locale e ne escono solo titoli, termini, posizioni e conteggi, mai una frase.
- Psychology 2e (Spielman, Jenkins, Lovett; OpenStax, edizione cnx.org): **CC BY 4.0**. Qui ci sono anche definizioni e frasi, che restano solo nella pagina privata. L'edizione oggi sul sito è invece CC BY-NC-SA 4.0, con lo stesso divieto per le AI: chi rifà i dati usi quella di cnx.org (github.com/cnx-user-books/cnxbook-psychology-2e).

## Misure (Chromium senza scheda grafica, CPU 4×, densità 2; un giro di 4 s per riga)
| | telefono 360×740 | iPad 1180×820 |
|---|---|---|
| tutto il libro in vista | 57 fps | 52 fps |
| dal libro ai termini | 57 | 50 |
| da vicino | 58 | 53 |
| mitocondri accesi | 60 | 60 |
| nomi a schermo, massimo | 32 | 50 |

Tetto del banco con un canvas grande come l'iPad che cambia solo colore: 58 fps. Su un dispositivo vero non è provato.
Nel gesto si disegna una fotografia del libro; se il dispositivo arranca si scende a 1 punto per pixel. Prima di questo l'iPad faceva 5 fps, mentre il cronometro dentro `disegna()` segnava 6 ms: il canvas dipinge dopo, conta solo la cadenza dei fotogrammi.

Nodi: 2.502 in Biology 2e (8 parti, 47 capitoli, 208 sezioni, 2.238 termini), 914 in Psychology 2e. Posizioni: 74 ms, 233 a CPU 4×, una volta sola.
Peso gzip: disegno e interfaccia 15,8 KB, legami a mano 1,1, stile e pagina 4,4; dati 31,3 (Biology) e 61,1 (Psychology, con le frasi).

## Limiti
- Legami nel discorso: regola di F (termine in un altro capitolo, in una frase con un verbo di relazione). Precisione non rimisurata qui.
- Un termine che torna in più di un quarto delle sezioni (13 in Biology) non viene disegnato: i suoi legami non dicono dove studiare.
- In `estrai.py` il riquadro della citazione in fondo a ogni pagina web va tolto: contato, faceva risultare «style» in 204 sezioni su 208.
- I legami funzionali sono scritti a mano per 3 argomenti. Il controllo all'avvio dice solo che il termine compare in quella sezione, non che il libro affermi quel legame.
- Sei voci nella barra in basso: a 360 px ci stanno a 12 px, senza margine.
