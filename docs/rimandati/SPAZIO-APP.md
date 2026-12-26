# Spazio in app.js: due spostamenti rimandati a dopo l'11/01/2027

Misure del 25/12/2026. Il blocco 2 (calcolo dei piani → `piano-schede.js`) è fatto: commit `01bc2c67`, −2.252 B.
Tetto di `app.js`: 307.200 B compressi (gzip di Python, livello 9).

| | Blocco 1: impostazioni | Blocco 3: benvenuto |
|---|---|---|
| Che cosa si sposta | `sezioneAspetto`, `sezioneNotifiche`, `sezioneStudio` (`src/08-viste.ts`) | `Dominio.benvenuto` (`src/07-dominio.ts`) |
| Dove va | chunk nuovo `impostazioni.js` | chunk nuovo `benvenuto.js` |
| Spazio liberato in app.js | 2.904 B netti | 1.168 B netti |
| Peso del chunk | circa 3,8 KB | circa 1,8 KB |
| Tetto da proporre | 4,5 KB | 2,5 KB |
| Rischio | medio | medio: tocca l'avvio |

## Che cosa può rompersi

- **Blocco 1.** `set-pilota.js` ritocca la pagina dopo il disegno: arrivato il chunk va ridisegnata la pagina intera, non la sola sezione. `test/motore.mjs` legge il testo di `08-viste.ts`.
- **Blocco 3.** Il primo avvio senza rete deve funzionare: il chunk va tra i file salvati dal service worker. La Suite Node legge i testi del benvenuto in `07-dominio.ts`.

## Attesa al primo tocco

4 ms; 47 ms con il processore rallentato 4 volte. Mediana di 7 prove con server locale: la rete vera non è compresa.

## Se non bastano

- **Riserva:** `apriRipianifica`, 846 B.
- **Esclusi:** `sezioneCalendari` (1,1 KB), `avviaCarte` (3,3 KB: dopo l'11/01, è la strada delle flashcard), lettura rapida delle frasi (2,4 KB: serve subito e senza rete), carattere di Wind (circa 2 KB).

## Come si verifica

Come per il blocco 2: confronto a caso fra versione vecchia e nuova, prova senza rete, guasti messi apposta. Prima di cominciare si rifanno le misure: questi numeri valgono per la versione del 25/12.
