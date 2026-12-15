# Redesign della mascotte Wind (unslop, 15/12/2026)

Cosa si ridisegna:
- il tasto fluttuante;
- la figura «Segnalibro»;
- il foglio della chat, con anteprima e dettatura.

Codice: `src/su-richiesta/07-mascotte.ts`. Foto a 360 px (chiaro e scuro): `masc-oggi-*.png` e `masc-chat-*.png` nel blocco degli appunti della sessione.

Modalità: **rifinitura**, perché il resto dell'app ha già seguito la direzione del 13/12 (`docs/REDESIGN-AUDIT-UNSLOP.md`). Si tengono la figura, i colori dei token e gli 8 stati, che dal 15/12 sono 7: «parla» è stato tolto.

## Audit (segni trovati)
| # | Segno | Dove |
|---|---|---|
| 1 | Grande fascia vuota: il campo è sotto il primo messaggio e i due terzi del foglio restano vuoti, con il campo lontano dal pollice | `.masc-chat` (`max-height: 52dvh`) e `.masc-riga` in `apri()` |
| 2 | Titolo generico «Mascotte» al posto del nome del contesto («Wind») | `foglio({ titolo: 'Mascotte' })` |
| 3 | Saluto con punto esclamativo («Ciao! Sono Wind. Cosa facciamo?») | `apri()`, primo messaggio |
| 4 | Righe disallineate: campo 44 px, «Invia» 46 px, microfono senza riquadro con altezza diversa | `.masc-riga` |
| 5 | L'anteprima è in accento e grassetto: compete con «Invia», che è l'unica azione primaria | `.rapido-anteprima` dentro la chat |
| 6 | Il tasto copre il testo dell'ultima riga della scheda (es. «Negli ultimi 7 giorni…»): il contenuto non può scorrere oltre il tasto | `.masc-tasto` (56 px, `bottom: tab-h + 84px`) |
| 7 | Due righe dicono la stessa cosa: «Senza chiave AI ti aiuto…» in testa e il saluto subito sotto | `.masc-testa` e primo messaggio |
| 8 | Il CSS della mascotte sta nel chunk (7,0 su 7 KB): non c'è spazio per nessuna correzione | `const CSS` in `07-mascotte.ts` |

Segni non trovati:
- niente gradienti, aloni, emoji o maiuscole spaziate;
- l'unico movimento in loop è l'ascolto (`m-pu`), che segnala uno stato vivo ed è ammesso.

## Direzione (da confermare)
1. **Prodotto:** l'assistente del calendario di studio. Gli chiedi qualsiasi cosa e aggiunge eventi e promemoria con una frase.
2. **Carattere:** paziente, preciso, un po' complice.
3. **Mondo:** la scrivania d'esame del 13/12. Wind è un segnalibro di stoffa con la stella d'evidenziatore, appoggiato al quaderno a puntini.
4. **Momento:** la figura di Wind è l'unica cosa a colori pieni: anello petrolio, stella e nastro giallo evidenziatore. Il foglio intorno resta quieto, con i neutri e un solo accento su «Invia».
5. **Firma:** nell'anteprima, il «quando» di ciò che verrà creato è sottolineato a evidenziatore, come la data di un appuntamento segnata sul quaderno. Esempio: «Evento: Dentista — <u>mercoledì 16 dicembre · 15:00</u>».

## Interventi proposti
1. Campo in fondo al foglio, a portata di pollice, con anteprima e microfono; i messaggi riempiono lo spazio sopra e scorrono.
2. Titolo «Wind»; una sola riga in testa; saluto senza punto esclamativo.
3. Campo, microfono e «Invia» tutti a 44 px, sulla stessa riga, con il microfono in un riquadro.
4. Anteprima in grigio tenue a 14 px, con il «quando» sottolineato a evidenziatore (la firma).
5. Tasto a 52 px; in fondo alle viste uno spazio pari al tasto, così l'ultima riga si legge.
6. Il CSS della mascotte passa in `public/style.css`, rispettando i cricchetti di `metriche_css`. Libera circa 0,8 KB nel chunk.

## Esito (15/12/2026)
Direzione e interventi 1–6 confermati dall'utente e applicati.

| Segno / intervento | Prima | Dopo |
|---|---|---|
| CSS iniettato nel chunk | `<style data-mascotte>` in `mascotte.js` | sezione «Mascotte Wind» in `public/style.css`, token e cricchetti |
| Peso `mascotte.js` (gzip) | 7.151 B (tetto 7 KB) | 6.223 B (−928 B) |
| Peso `style.css` (gzip) | 36.470 B | 37.472 B (+1.002 B, ma in cache del service worker) |
| Saluto | «Ciao! Sono Wind. Cosa facciamo?» | tolto; la testa dice cosa sa fare, su una riga |
| Riga del campo | altezze diverse | campo, microfono e «Invia» a 44 px su una riga a 360 px |
| Anteprima | testo pieno | grigio `--tenue`, cifre tabellari, «quando» a evidenziatore (firma) |
| Tasto | 56 px, copriva l'ultima riga | 52 px, sopra la barra delle schede e del timer |
| Foglio | chat corta e vuoto sotto | chat che riempie il foglio, messaggi in basso vicino al campo |

Verifiche: `mascotte_redesign` (nuovo, in `tutti.sh`), `mascotte`, `mascotte_dettatura`, `metriche_css`, suite 184/184, cricchetti, `prestazioni`, contratto 71/71, centro 105/105, `inventario`, `a11y`, `mappe_revisione`: tutto verde. Foto a 360 px chiaro e scuro in Chromium.
