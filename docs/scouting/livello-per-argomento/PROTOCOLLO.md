# Prova alla cieca: spiegazione e domande in una chiamata

Scritto il 23/12/2026, **prima** di qualunque risposta di un modello. Le soglie non si cambiano dopo aver visto i risultati. Nessuna chiamata è stata fatta.

## Domanda
Se la lezione chiede spiegazione e domande insieme (testo, poi `===`, poi JSON, come già fa la rispiegazione), costa meno senza perdere fedeltà, chiarezza o domande?

## Materiale
24 schermate in coppia: 4 testi aperti × 6 concetti. I testi non entrano mai nel repo.

| Testo | Lingua | Materia |
|---|---|---|
| Manuale di batteriologia clinica (archive.org) | IT | Microbiologia |
| Spesa pubblica (archive.org) | IT | Economia pubblica |
| OpenStax Psychology 2e, 3.2 | EN | Psicologia |
| OpenStax Physics, 4.3 | EN | Fisica |

I prompt vengono dal percorso vero dell'app. Le due versioni di una schermata hanno le stesse pagine e la stessa storia: quella delle spiegazioni scritte con il metodo di oggi.

## Volumi (lunghezze d'uscita ipotizzate da banchi precedenti: 2.230 e 1.572 caratteri)

| Passo | Risposte | Entrata, caratteri | Uscita, caratteri |
|---|---|---|---|
| Oggi: spiegazioni | 24 | 292.745 | 53.520 |
| Oggi: domande | 24 | 205.809 | 37.728 |
| Una chiamata | 24 | 319.865 | 91.248 |
| Giudici, 2 × 24 | 48 | 738.452 | 28.800 |
| **Totale** | **120** | **1.556.871 (389–519 mila token)** | **211.296 (53–70 mila token)** |

Token stimati a 3–4 caratteri l'uno, non contati. Il ragionamento dei giudici è in più.

## Soglie: passa solo se valgono tutte

| | Misura | Soglia |
|---|---|---|
| S1 | Domande illeggibili, assenti o meno di 2 a scelta più il «perché»: serve una seconda richiesta | al massimo 2 su 24 |
| S2 | Risparmio al netto delle seconde richieste | almeno 10% |
| S3 | La risposta comincia dalla spiegazione; il separatore c'è | 24 su 24; almeno 22 su 24 |
| S4 | Lunghezza della spiegazione rispetto a oggi, mediana | 0,85–1,15 |
| S5 | Spiegazioni che `Locale.fedele` farebbe riscrivere | al massimo 2 in più |
| S6 | Paragrafi non sostenuti dalle pagine, per ciascun giudice | al massimo 3 punti in più, e 1 contraddizione in più |
| S7 | Domande valide, per ciascun giudice | al massimo 5 punti in meno |
| S8 | Coppie in cui è preferita la versione di oggi, per ciascun giudice | meno di 17 su 24 |

## I due rischi che mancavano nella scheda
- **Domande perse dopo `===`.** Il risparmio atteso è 19%. Ogni schermata su 24 che richiede di nuovo le domande ne mangia 1,7 punti: con 2 resta 15%, con 5 resta 10%, con 11 è finito. S1 è più severa di S2 perché una richiesta in più si vede: le domande arrivano tardi.
- **Attesa del testo.** L'entrata è più lunga del 9% rispetto alla sola spiegazione, e il testo arriva per primo. Il rischio è alla fine: se l'app aspetta la risposta intera, attende circa il 70% di caratteri in più. Deve chiudere il testo appena arriva `===`. Qui si misurano i caratteri, **non i secondi**: quelli si misurano solo nell'app, con il modello vero.

## Che cosa 24 coppie possono dire
- S1 passa nell'88% dei casi se il guasto vero è 5%, nel 56% se è 10%, nell'11% se è 20%.
- S6, con circa 96 paragrafi per versione: se le due versioni sono uguali (5% non sostenuti) passa nell'81% dei casi; se quella nuova è al 10% passa ancora nel 27%. Vede un peggioramento grande, non uno piccolo. I calcoli trattano i paragrafi come indipendenti.
- S8: 17 o più su 24 capita per caso nel 3,2% dei casi, se non ci sono pareggi.
- «Passa» vuol dire quindi «nessun danno grande visto», non «le due versioni sono uguali».

## Esecuzione, dopo l'ok
1. `prova_unica.py fonti <dir>`, poi `giro <dir>`: le spiegazioni di oggi si scrivono in 6 giri, perché ognuna entra nel prompt della successiva. Le altre 48 risposte si scrivono alla fine, insieme.
2. Chi scrive riceve solo il prompt, e mai le due versioni della stessa schermata.
3. `coppie <dir>` mescola i lati, 3 e 3 per libro: un giudice che preferisce sempre un lato non sposta il conto. `giudica <dir>` interroga i due giudici (Groq: gpt-oss-120b e qwen3.8-27b, temperatura 0); un giudizio illeggibile o impossibile si richiede al massimo 3 volte e resta nel file degli scartati. Ai giudici va una coppia di `coppie.json` alla volta, mai `segreta.json`.
4. `misura <dir>` applica le soglie. Una risposta non si rifà perché è venuta male; si rifà solo se la chiamata è caduta.

## Versione con meno contesto fisso: 4 subagenti
Aggiunta il 23/12/2026, sempre prima di qualunque risposta. È la versione approvata: una volta sola. Prima parte un solo agente; se il suo consumo proietta il totale oltre 750 mila token, ci si ferma. Le soglie non cambiano. Ogni agente scrive 18 risposte, 6 per tipo, da tre libri diversi: nessuno tocca due volte la stessa schermata e ogni agente pesa uguale sulle due versioni.

| Agente | Spiegazione di oggi | Una chiamata | Domande di oggi |
|---|---|---|---|
| 1 | Microbiologia | Economia | Psicologia |
| 2 | Economia | Psicologia | Fisica |
| 3 | Psicologia | Fisica | Microbiologia |
| 4 | Fisica | Microbiologia | Economia |

1. Prima le spiegazioni di oggi (6 giri), poi lo stesso agente, ripreso e non ricreato, scrive il resto.
2. **Un prompt alla volta, in ordine, e la risposta salvata prima di aprire il successivo.** Il prompt di una schermata contiene un riassunto di com'è stata raccontata quella prima («GIÀ RACCONTATO»): chi li legge tutti insieme vede in anticipo pezzi della versione rivale. Vale anche per la versione a 12.
3. Ogni agente scrive in un file suo; i file si uniscono dopo. Quattro scritture insieme su `risposte.json` ne perderebbero. Lo fa `prova_unica.py prossimo <dir> <agente>`: salva la risposta, poi mostra un solo prompt.

| | 12 subagenti | 4 subagenti |
|---|---|---|
| Token di quota | 1,09–1,16 milioni | 614–722 mila |
| Pareggio, in lezioni nuove da 8 schermate | 55–78 | 35–43 (39–47 con 2 schermate su 24 da richiedere) |

- **Conto:** 91–97 mila token per agente (misura del 20/12, che comprende già 8 prompt: stima prudente), più i testi di questa prova. Il risparmio è di 7.445 caratteri in entrata a schermata, 15–20 mila token a lezione. I giudici gratuiti sono fuori dal conto.
- **Perché non 3:** ogni agente arriverebbe a 174–208 mila token di contesto. Con 4 sono 154–180 mila.
- **Limite:** nello stesso contesto le risposte si influenzano più che in chiamate separate, come nell'app. Succede in tutte e due le versioni, quindi il confronto regge meglio dei valori assoluti.
- **Non misurato:** quanto scenderebbe il contesto fisso con un agente che ha solo lettura e scrittura di file. Si vede dal primo agente, prima di lanciare gli altri tre.

## Prompt del giudice
> Ricevi le PAGINE di un libro e due versioni, A e B, di spiegazione e domande sullo stesso concetto. Non sai come sono state prodotte. Usa solo le PAGINE, non quello che sai. Per ciascuna versione conta: `par` = paragrafi della spiegazione; `no` = paragrafi con almeno un'affermazione che le PAGINE non sostengono (i paragoni dichiarati come tali non contano); `contro` = affermazioni contraddette dalle PAGINE; `dom` = domande, compreso il «perché»; `ok` = domande con risposta corretta secondo le PAGINE, una sola opzione difendibile e testo comprensibile; `eco` = domande la cui risposta ripete quasi alla lettera una frase della spiegazione. Poi `meglio`: "A", "B" o "pari", per chi deve capire il concetto la prima volta; la lunghezza da sola non è un merito. Solo JSON: {"coppia":"…","A":{"par":0,"no":0,"contro":0,"dom":0,"ok":0,"eco":0},"B":{…},"meglio":"A|B|pari"}
