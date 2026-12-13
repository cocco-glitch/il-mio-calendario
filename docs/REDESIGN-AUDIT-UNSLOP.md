# Audit unslop di tutta l'app a 360 px (R13 Ondata 4, passo 1)

13/12/2026 · ramo `claude/new-session-gh5h1z` = 07379b4 · v0.90.0 · skill unslop (`.claude/skills/unslop/SKILL.md`, segni da `references/signs.md`).

## Metodo
- Build locale, Chromium 360 × 780, data fissata al 13/12/2026, proprietario locale, aspetto predefinito dell'utente (piloti accesi, «Grafica: Attuale»).
- 4 varianti: chiaro, scuro, Vivace chiaro, Vivace scuro. Sono 24 schermate per variante: 8 schede, 4 viste del Calendario, 4 sotto-pagine di Altro, quiz, flashcard (fronte, retro, premio), Crea, Centro, Preparazione.
- Per ogni schermata ci sono la foto e le misure lette dal DOM: emoji visibili, «!», taglie di carattere, pesi ≥ 700, raggi, bagliori (`box-shadow 0 0 Npx`), sfumature e animazioni infinite.
- Script e foto, non versionati: `/tmp/claude-0/s/176621997700/scratchpad/audit/` (`audit.py`, cartelle `chiaro/`, `scuro/`, `vivace/`, `vivace-scuro/`, `misure.json`).
- Etichette: **[V]** misurato o visto in foto, **[I]** ipotesi.

## Verdetto complessivo
- **Aspetto predefinito (Attuale, petrolio): slop leggero [V].**
  - Accento unico petrolio #0f6e78, neutri grigi, carattere scelto (Atkinson Hyperlegible Next, zeri barrati).
  - 0 bagliori, 0 sfumature visibili, 0 animazioni infinite, 0 «!» nelle 24 schermate.
  - Secondo unslop serve la modalità **rifinitura**: si tiene la marca (petrolio, Atkinson, quaderno a puntini) e si corregge solo quello che l'audit trova.
- **Vivace (in prova, viola): slop pesante [V].**
  - L'accento viola #5b3df5 è il primo segno della lista.
  - Nel tema scuro le superfici sono tinte di viola.
  - Bagliori su 9 classi: `.btn`, `.fab`, `.carte-mostra`, `studia-ora`, `crea-btn`, `cp-barra`, `.qz-metro .ora`, `agenda-giorno.oggi` e `pillola-serie-fiamma`, più `drop-shadow` sull'icona della scheda attiva.
  - Lo sfondo ha le stelle (`radial-gradient`, `style.css:108-110`).

## Schermata per schermata (aspetto predefinito)
| Schermata | Slop | Segni trovati [V] |
|---|---|---|
| Oggi | poco | 3 riquadri numerici uguali affiancati (28 gg · ripassi · 0/3), tipico dei modelli; ✨ sul pulsante AI; 2 pieni d'accento («＋» in testata e «Inizia»); gergo «verifiche di concetto/giorno: 0» con trattino lungo; la barra delle schede copre l'ultima riga |
| Calendario (4 viste) | poco | ✨ sul pulsante AI; titoli degli eventi tagliati nelle viste settimana e mese («Simul», «Chi 1.»), dovuto alla densità; il «＋» fluttuante copre la riga del giorno nel Mese; Agenda con 29 testi a peso ≥ 700 |
| Studio | molto | 3 livelli di schede (Ripassa/Piano/Corsi/Progressi → Schede/Syllabus/Tabelle/Esami → Step); pillola «In ritardo di 41 step»; 3 numeri uguali con gergo («prioritarie», «raffinamento»); «pag. 21 / 19 / 24» illeggibile |
| Biblioteca | per niente | il segnaposto è tagliato («Cerca titolo, cartella, arg») |
| Appunti | poco | creazione doppia: «＋ Nuovo appunto» e il «＋» fluttuante; «Seleziona» largo quanto lo schermo anche senza appunti; la sintassi «domanda :: risposta» è nel corpo della pagina |
| Altro | per niente | — |
| Altro › Aspetto | poco | riquadri dei preset con angoli diversi dal resto; tre stili di comando diversi (riquadri, select, pulsante «Volume e prova») |
| Altro › Studio e AI | molto | 7 emoji visibili 👑 🎒 📚 🎓 💼 📦 🔌; virgolette dritte in «Soglia "da rifare"» |
| Promemoria | poco | il segnaposto è tagliato («(Invio per salvare in Ir») |
| Cerca | per niente | — |
| Quiz (domanda) | molto | prima delle risposte ci sono 5 tasti tondi, un titolo doppio («Quiz audit» in testata e nel corpo), «Allenamento neuro», l'emoji 🔊, «Punteggio 0» isolato, 3 chip e 3 caselle alte per la certezza: a 780 px si vedono 2 risposte su 5 (U-104 ancora aperto); ✨ nel titolo |
| Flashcard | poco | carta e pulsante attaccati ai bordi (0 px di margine a 360); emoji 🔊; il premio «+3 giorni» è il momento giusto ma è un riquadro piatto |
| Crea | per niente | — |
| Centro di creazione | molto | 🏗 nel titolo; triangoli ▶ nativi dei `details`; 5 stili di comando; testo 12 px fitto |
| Preparazione | poco | data ISO «2027-01-10»; etichetta e select disallineati |

## Debito di sistema (misure su `public/style.css` e `src/`) [V]
| Misura | Oggi | Segno unslop |
|---|---|---|
| `style.css` | 138.409 B, 1.422 righe | — |
| Colori hex | 155 | rampa unica dai token |
| Pesi ≥ 700 nel CSS | 62 regole (800 in 9: `.oggi-giorno`, `.agenda-num`, `.etichetta`, `.esame-giorni`, `.qz-punti`…) | pesi 400–600 |
| Titoli di testata | 700 (`style.css:153,745`) | 500–600, gerarchia dalla taglia |
| Taglie di carattere distinte | 24 | scala di pochi passi |
| Raggi distinti | 13 | 4 più pillola, raggi annidati |
| Sfumature | 15 (`linear/radial/conic`) | solo scala tonale di un neutro |
| `@keyframes` | 27, di cui 5 infiniti | niente movimento in loop su ciò che non è vivo |
| `style:{}` nei .ts | 161 | token |
| Emoji nelle stringhe .ts | 821 (146 distinte), quasi tutte sostituite da `04-simboli`, ma 4 schermate le mostrano ancora | un solo set di icone |
| Etichetta piccola spaziata | `.etichetta` 12 px, peso 800, `letter-spacing .04em` | niente etichette piccole spaziate |
| Puntini che si accendono al tocco | `style.css:1087-1092` (fuori dallo studio) | decorazione luminosa [I]: da valutare con la regola «niente aloni» |
| Bagliori fuori dalle ricompense | 20 selettori `data-stile="vivace"` più i token `--neon-*` (`style.css:82-119, 1214-1274`) | eccezione dell'utente: solo ricompense |

## Cosa funziona già (si tiene)
- Atkinson Hyperlegible Next: scelto per la leggibilità, con zeri barrati e cifre tabellari. Si adatta a uno studente che legge per ore.
- Accento petrolio unico sui pulsanti primari, con neutri grigi.
- Quaderno a puntini fermo dove si studia.
- Icone a linea di un solo set (`icona()`) quasi ovunque.
- Stati vuoti con titolo e testo (Biblioteca, Appunti).
- Voti delle flashcard su scala semantica (`--sem-*`).

## Direzione proposta (5 righe, da confermare)
Vedi la risposta in chat del 13/12. Dopo la conferma va riportata qui con la data.
