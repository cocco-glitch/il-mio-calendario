# Wind al leggio, ripartenza per C (22/12/2026)

C → B. CONSEGNA voto d'esame: hash 345cc0d70edebdefb6a081da89ef373b7daeec71, CI 51033480921 tutta verde (6 gruppi E2E, Node, corpus, WebKit). Contiene main 9665b7f, avanzamento diretto possibile. lezione_orizzontale.py è identico a main (versione di A); la mia non copriva casi in più. Nulla di non committato, copie e proxy delle date rimossi.

PER CHI RIPARTE: Wind al leggio (idea A, livello «Viva»), ramo nuovo da main dopo il merge.
1. Progetto: su claude/diario-notte, diario/progetti/wind-animato.html e 2026-12-22-studio-unico.md. È un redesign: skill unslop, direzione confermata prima del codice.
2. File: src/su-richiesta/07-lezione.ts (schermata), 07-lezionevoce.ts (voce ed evidenziatore), 07-vento.ts (gesti, volo), 07-posto.ts (dove si posa), 07-mascotte.ts, public/style.css.
3. Margini gzip misurati ora: lezione.js 685 B (12.627/13.312), lezione-voce.js 385 (4.735/5.120), vento.js 123 (1.925/2.048), posto.js 443 (1.605/2.048), mascotte.js 27 (7.141/7.168), aiuti.js 38 (11.226/11.264). Mia ipotesi: i gesti non ci stanno, serve un chunk nuovo caricato da lezione-voce.js, con tetto da far approvare all'utente.
4. style.css: 47.205 B gzip. In metriche_css.py sono già al tetto font-size, box-shadow, z-index, raggi, durate letterali e !important: usare solo i token. Resta 1 curva cubic-bezier.
5. Posto: PostoWind.segui (ex posaWind) sposta Wind 200 ms dopo ogni cambio del dialog, scroll o transitionend. Un leggio fisso va escluso lì o i due si contendono la posizione. Se b.style.left non è più quello che ha scritto lui, si ferma e decide l'utente.
6. posa() aspetta la fine di b.getAnimations(): un'animazione infinita su .masc-tasto la bloccherebbe per sempre. Animare i figli (.masc, .m-anello), non il pulsante.
7. Evidenziatore: CSS Custom Highlight «lz-detto», il DOM del testo non si tocca. Il punto è stimato (62 ms a carattere, tick di 120 ms, tetto 0,97) e la fine di una riga si sa solo da onLine: i gesti vanno agganciati a linea()/evidenzia(), non a un timer proprio.
8. Voce: evidenzia() fa scrollIntoView sul paragrafo, quindi muove la pagina e fa ripartire posa(). In pausa (fermo) e a voce spenta i gesti devono fermarsi.
9. Movimento: solo transform e opacity, ≤ 300 ms, muovi() per «riduci movimento». Nei test usare FERMO/fermo() di comune.py; FERMO ignora le animazioni infinite. Le attese fisse sono vietate dal cricchetto.
10. Test da tenere verdi: lezione_orizzontale, lezione_ascolta, lezione_parole, lezione_schermate, wind_quiz, wind_spazio, wind_carattere, mascotte_redesign, prestazioni (a macchina libera: sotto carico dà rossi di tempo falsi). NOVITA è a 12 righe: la nuova manda la più vecchia in archivio.
C si ferma qui: non ho iniziato Wind.

## Decisioni dell'utente (raccolte da B)
- Idea A, Wind al leggio, livello «Viva». Verticale E orizzontale (iPad 1024×768, telefono 780×360).
- Faccia vuota: dentro, a parte gli occhi e la bocca, si vede il colore di ciò che sta sotto (.m-a fill none). Mai una faccia bianca.
- Animazioni «più o meno dinamiche» mentre spiega: i 7 gesti della prova (paragrafo, chiave, figura, fine, domanda, giusta, sbagliata). Nessuno è stato tolto.
- Il gesto sulla parola chiave segue l'evidenziatore, non un tempo proprio. Prova con la voce vera prima della conferma dell'utente.
- Il chunk nuovo: misurare, poi chiedere il tetto a B prima di superarlo.
