# Scouting — il lettore rimisura le pagine stampate (U-204, allineamento 4, 11/12/2026)

## Domanda
Dopo una versione nuova di un PDF la mappa pagina stampata → pagina PDF è sospesa (U-204 resto, `MappaLibro.sospendi`).
Il lettore allora mostra solo le pagine del PDF («6 / 14», niente «· p. 4») finché un altro punto (Estrai indice, foglio
Quiz, Centro) non rimisura. Domanda: il lettore deve rimisurare da solo, come, e cosa dice?
Criterio di «fatto»: aprendo nel lettore un libro senza mappa con numeri stampati leggibili, entro la prima pagina
il contatore mostra la pagina del libro giusta per la versione aperta, con 0 token, 0 tocchi in più e senza bloccare la lettura.

## Già nel progetto
- `Biblioteca.misura` (`src/su-richiesta/07-biblioteca.ts:74`): etichette del PDF (`getPageLabels`), se no i numeri
  stampati ai bordi di 6 finestre da 7 pagine (`MappaPagine.daStampati`), il primo tratto all'indietro. È la misura
  di «Estrai indice» e di `assicuraMappa`.
- `Biblioteca.assicuraMappa` (`:85`) misura e, se non trova numeri e il libro ha un indice, fa UNA domanda («A che
  pagina del PDF inizia?»): nel lettore una domanda a sorpresa interromperebbe la lettura.
- `MappaLibro.conMisura` (`src/su-richiesta/07-mappalibro.ts:76`) salva la misura con la firma della versione e riprende
  da sola le ancore sospese se la numerazione è la stessa.
- Il foglio Quiz del piano legge già le sole etichette in memoria (`src/su-richiesta/07-quizpiano.ts:142-145`).
- Lettore: `lettore.js` 3.917/4.096 B gzip (margine 179 B), `src/su-richiesta/07-lettore.ts:42` (contatore), `:62` (Vai a pagina).
- Correzione a mano di una pagina: esiste già in Studia › fonti («Conferma la corrispondenza») e in Centro › ⚙️ Pagine
  (ancore B). Un terzo ingresso nel lettore sarebbe un doppione (regola ⭐ dell'allineamento).

## Misura sul corpus (0 token, Chromium desktop, suite in parallelo)
- **Etichette di pagina (`/PageLabels`): 0 PDF su 14** (6 libri OpenStax in inglese da 755–1.229 pagine, fonti italiane,
  dispense; `pypdf`). La proposta iniziale «rimisura dalle sole etichette» non troverebbe quasi mai niente.
- **Misura completa (`assicuraMappa` = etichette + numeri stampati):** 4 libri su 4 misurati (scarto +11…+17, «stimata»):
  statistica 871 p. 496 ms, economia 995 p. 1.002 ms, psichiatria 1.015 p. 611 ms, fonte italiana 421 p. 594 ms.
  Di questi, 260–496 ms sono apertura del PDF ed etichette, che il lettore ha già fatto. Su telefono [?] da misurare:
  stimato 3–5 volte, cioè 1–4 s, in sottofondo.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Adobe Acrobat | mostra le etichette del PDF se ci sono («Use logical page numbers»), altrimenti la pagina fisica; le etichette si scrivono a mano (Page labels) | standard, nessuna stima | senza etichette nessun numero del libro; nessuna lettura del testo | helpx.adobe.com [C], community.adobe.com [D] |
| Zotero (lettore PDF 7/8) | etichette, altrimenti estrae il numero dal testo della pagina; l'utente corregge il numero di un'annotazione «e delle seguenti» | prova a leggere i numeri stampati, correzione in un tocco | errori di scarto segnalati dagli utenti (off-by-one, etichette vuote) | forums.zotero.org [D] |
| Kindle «Real Page Numbers» | numeri di UNA edizione cartacea, allineati sul testo in cloud | numeri veri del libro | solo alcuni titoli, solo quell'edizione; a una nuova edizione i numeri non valgono | Amazon via howtogeek, alphr [C/D] |
| PDF Expert, Apple Anteprima, Foxit | alcuni rispettano le etichette, altri no | — | comportamento incoerente tra app | paizo.com forum [D] |
| MarginNote, Logseq | richieste degli utenti per allineare numero del PDF e numero stampato | — | non risolto, solo offset a mano | forum.marginnote.com, discuss.logseq.com [D] |

Nessuna app trovata rimisura da sola quando cambia la versione del file. Kindle lega i numeri all'edizione: è lo stesso
principio della firma `mappaPer` (una mappa vale per una versione).

## Cosa dice la ricerca
- Lettura su schermo e su carta: piccolo vantaggio della carta per la comprensione, g = −0,21, maggiore con tempo
  limitato — Delgado et al., Educational Research Review 2018 [A]. L'effetto dello scorrimento contro la paginazione
  è riportato da una fonte secondaria (meta-analisi di rete 2025) [?]: non verificato sul testo originale.
- Il legame diretto «numero di pagina stampato giusto → apprendimento migliore» non ha prove dirette [?]. Il motivo per
  farlo è pratico: le schede, l'indice, il programma e il docente parlano in pagine del libro. Ogni scarto obbliga a una
  ricerca a mano (costo di ricerca, carico estraneo) — teoria del carico cognitivo, Sweller e coll., rassegne [A] sul
  principio generale, nessuna prova specifica sulla numerazione [?].
- Conclusione onesta: è una correzione di affidabilità dei dati, non un intervento didattico. Va fatta perché l'app non
  dica pagine sbagliate né le taccia senza motivo, non perché migliori la memoria.

## Valutazione
| Opzione | Efficacia | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| A · solo etichette (proposta iniziale) | 0/14 PDF del corpus [misura] | ~20 min | +~80 B gzip, 0 token | inutile nella pratica |
| **B · misura completa in sottofondo dopo la prima pagina, senza domande** | 4/4 libri del corpus [misura] | ~45–60 min con test | +~150 B gzip su lettore.js (margine 179 B) o la funzione in biblioteca.js; 0 token | CPU del telefono per 1–4 s [?]; una misura «stimata» può sbagliare di 1 se i numeri ai bordi sono rari |
| C · riga «Misura le pagine del libro» con un tocco | uguale a B se toccata | ~45 min | come B | un tocco in più; chi non lo vede resta senza numeri |
| D · «questa pagina è la n.» nel lettore (stile Zotero) | esatta | ~1,5 h | +~400 B | terzo ingresso per le ancore: doppione |

## Proposta di fusione
**B**, con due regole prese dalle app: da Kindle, la mappa vale per una versione (già fatto con la firma); da Zotero,
il numero si legge dal testo quando mancano le etichette. Scartati A (0/14) e D (doppione: le ancore si danno già in
Studia › fonti e nel Centro).
- Quando: il lettore apre un libro della Biblioteca che non ha mappa (sospesa o mai misurata), fonte diversa da D
  («senza numeri»); parte dopo il disegno della prima pagina, sul documento già aperto; si ferma se il lettore si chiude.
- Come: la stessa misura di `Biblioteca.misura` (etichette, poi numeri stampati), salvata con `MappaLibro.conMisura`
  (firma della versione; ancore sospese riprese da sole se la numerazione è la stessa). Nessuna domanda.
- Cosa dice: il contatore passa da «6 / 14» a «6 / 14 · p. 4»; una riga in `aria-live` «Pagine del libro misurate su
  questa versione». Se non trova numeri: niente, restano le pagine del PDF (come oggi).

## Piano e tattiche
1. `Biblioteca.misura` accetta il documento già aperto ed esce in `Biblioteca.misuraDoc(doc)` (niente codice nuovo
   di misura). `lettore.js` chiama `misuraDoc` solo nel caso sopra; se il peso supera il tetto, la chiamata va in
   biblioteca.js.
2. Test E2E: libro di fisica (italiano) e Cell Biology (inglese) senza mappa → aperto nel lettore → contatore con la
   pagina stampata della versione aperta, firma `mappaPer` della versione, ancora sospesa ripresa con la stessa
   numerazione. Rosso sulla base. Caso senza numeri: nessuna mappa, nessuna domanda, nessun errore. 360 px.
3. Misura su telefono emulato (CPU rallentata ×4 con CDP) per avere il numero vero al posto della stima [?].

## Decisioni per l'utente
1. Opzione B (automatica, in sottofondo, 0 tocchi) invece di C (un tocco)? Consigliata B: 4/4 libri misurati in meno di 1 s su desktop.
2. Vale anche per i libri **mai** misurati aperti nel lettore, non solo dopo una versione nuova? Consigliato sì: stessa
   strada, stesso codice, e oggi quei libri nel lettore non mostrano mai le pagine stampate.
3. Messaggio: solo il contatore con la riga `aria-live` (consigliato, nessun avviso in più) o anche un avviso a comparsa?

**Decise dall'utente l'11/12:** B, anche per i libri mai misurati, solo il contatore (`aria-live`). Fatto con
`Biblioteca.misuraLettore` (solo sul PDF della mappa; non su parti di un libro diviso né con «Scelgo io le pagine»);
E2E `test/u204_lettore_misura.py` (fisica e storia in italiano, Cell Biology in inglese; base 5c0aba2: 5 FAIL).

## Fonti
- Delgado P., Vargas C., Ackerman R., Salmerón L. (2018), Don't throw away your printed books, Educational Research Review — https://www.uv.es/lasalgon/papers/Delgado%202018%20dont%20throw%20away%20your%20printed%20books.pdf [A]
- Adobe, Renumber pages (page labels) — https://helpx.adobe.com/acrobat/desktop/edit-documents/organize-pages/renumber-pages.html [C]
- Zotero forum: page labels e numeri dalle pagine — https://forums.zotero.org/discussion/comment/381330 , https://forums.zotero.org/discussion/comment/519240/ , https://forums.zotero.org/discussion/117794/viewing-a-page-ref-for-annotations-has-off-by-one-problem [D]
- Kindle Real Page Numbers — https://www.howtogeek.com/715778/how-to-see-a-books-page-number-on-amazon-kindle/ , https://www.alphr.com/blogs/2011/02/23/how-to-find-real-page-numbers-on-the-kindle/ [C/D]
- Lettori PDF e etichette — https://paizo.com/threads/rzs43lsn , https://forum.marginnote.com/t/sync-page-number-and-number-on-pages/4343 , https://discuss.logseq.com/t/page-offset-for-pdf-highlights-annotations/5127 [D]
- Misure del progetto: corpus `test/corpus/libri.json` (`~/.cache/imc-corpus`), 11/12/2026.
