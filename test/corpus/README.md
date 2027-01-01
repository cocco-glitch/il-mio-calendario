# test/corpus — banchi di misura

Strumenti di misura, non test della suite: girano a mano, su fonti che **non stanno mai nel repo** (cache in `~/.cache/imc-corpus`).
Ogni banco dice in testa al proprio file che cosa misura, da dove prende le fonti e come si usa.

**Fonti ammesse ai modelli (01/01/2027) — `divieto.py` e `fonti_ammesse.json`.** Un banco chiama un modello vero (Groq, Gemini, Claude, un giudice),
o scrive un prompt che un modello leggerà, solo con fonti dell'elenco. L'elenco nasce vuoto: una voce si aggiunge dopo aver letto i **termini** della
fonte, non solo la licenza (OpenStax ha libri CC BY e vieta lo stesso l'uso con i modelli). Ogni banco passa le sue fonti a `controlla()` prima di
cominciare. Chi prepara pagine sul disco scrive sempre `"fonte"`: l'indirizzo, o «scritta per il banco» se il testo è nostro
e sta nel repo; in quel caso la sua impronta va in `"nostre"` (`python3 test/corpus/divieto.py --impronta file.json`) e si rifà a ogni modifica. Un testo senza origine è
rifiutato. Lo prova `test/divieto_fonti.py`, che è rossa anche se un banco nuovo se ne dimentica.

## Banco del carattere di Wind — `banco_carattere.py`

Misura il carattere di Wind nella spiegazione della lezione (voce P, 20/12/2026): 5 caratteri × 4 fonti aperte di 4 materie
(IT: batteriologia clinica, spesa pubblica; EN: OpenStax Economics 19.1, Psychology 3.2) × 2 concetti = **40 spiegazioni**.

1. `python3 test/corpus/banco_carattere.py prepara` — scarica le fonti, le divide in pagine, gira `banco_lezione.py` e registra gli
   8 prompt di «Spiega» per carattere in `<dir>/p-<carattere>.json` (≈ 10 s con le fonti già in cache). Serve prima la build:
   `node build.mjs && node build-artefatto.mjs`.
2. Le risposte le scrive Claude fuori dall'app (l'app non ha una chiave Claude; i fornitori gratuiti non sono Claude): un subagente per
   carattere, in parallelo. Prompt usato il 20/12 (modello Sonnet):
   > Sei il modello linguistico che risponde dentro un'app di studio. Il file JSON `<dir>/p-<carattere>.json` contiene una lista di 8
   > prompt. Per ciascuno scrivi la risposta che daresti se ti arrivasse da solo: seguilo alla lettera (lingua, numero di paragrafi,
   > citazioni [p. N], uso esclusivo delle pagine, la sezione «CARATTERE DI WIND» e la regola sui paragoni). Nessun preambolo. Salva
   > `<dir>/r-<carattere>.json` come `{"<prompt esatto>": "<risposta>"}` con json.dump(ensure_ascii=False).
3. `python3 test/corpus/banco_carattere.py misura` — `Numeri.fedele` della build vera su ogni testo (quante spiegazioni l'app
   riscriverebbe senza carattere), poi due giudici ciechi su Groq (gpt-oss-120b e qwen3.8-27b, famiglie diverse da Claude) con IC95% di
   Wilson; riprende da dove si è fermato (`giudizi.jsonl`). Riepilogo in `<dir>/riepilogo.json`.

### Costo di un giro completo (misurato il 20/12/2026)

| Passo | Token | Tempo | Spesa |
|---|---|---|---|
| 1 `prepara` | 0 | ≈ 10 s (+ download delle 4 fonti, ≈ 1,1 MB, la prima volta) | 0 |
| 2 subagenti (5 × Sonnet) | 91–97k per subagente, **≈ 467k in tutto** (quasi tutto contesto fisso del subagente; le 8 risposte sono ≈ 5k token d'uscita) | ≈ 1,5 min in parallelo | quota dei subagenti |
| 3 giudici (80 chiamate Groq) | qwen3.8-27b ≈ 1.680 in + 46 out per chiamata, **≈ 69k** a giro; gpt-oss-120b ≈ 3.000 per chiamata (ragiona prima di rispondere), **≈ 120k** a giro | ≈ 15 min a quota piena (limiti al minuto) | 0 (fornitore gratuito, chiave del proxy) |

**Limite che conta:** gpt-oss-120b ha **200.000 token al giorno** (finestra mobile di 24 h): un giro ne usa ~60%, quindi **al più un giro
completo al giorno**. A quota finita `misura` si ferma con il messaggio di Groq e, rilanciata più tardi, riprende dalle spiegazioni mancanti
(ogni riga di `giudizi.jsonl` registra i suoi token). Totale di un giro: ≈ 467k token di subagenti + ≈ 190k token gratuiti di Groq.

### Fornitori non usabili da questa rete (20/12)
- **Gemini**: 401 dal proxy (la chiave non arriva). **Cohere**: chiave di prova, 1.000 chiamate/mese esaurite. **Wikimedia**: 429.

### Esito del 20/12 (voce P)
Fedeltà (nessuna affermazione non sostenuta): gpt-oss 90% [77–96], qwen 100% [91–100]. Carattere riconosciuto alla cieca tra 5:
gpt-oss 65% [50–78], qwen 90% [76–96]. Riscritte senza carattere a 0 token: 2/40 (5%). Punto debole accettato dall'utente:
metafore leggere fuori dal «Paragone» in Ironico e Amichevole (stile, non fatti).

## Risposta aperta (`Rubrica`, 24/12/2026)

Il banco è in `test/rubrica.py`: coppie «punto chiave ← risposta», più materie, italiano e inglese. Tre esiti: trovato, «da controllare», non trovato. Queste frasi sono servite a scrivere le regole: fissano il comportamento, non misurano la precisione. La precisione si misura solo su un gruppo che chi scrive le regole non ha visto.

Limiti noti, risposte giuste che restano «non trovate»:

- l'affermazione detta negando il contrario in un altro pezzo di frase: «Il ghiaccio galleggia» ← «Il ghiaccio non affonda, galleggia»;
- «tutti» detto con «nessuno»: «Tutti i cittadini votano» ← «Nessun cittadino è escluso dal voto».

Un sinonimo che il punto non contiene finisce «da controllare»: il voto lo dà chi studia.
