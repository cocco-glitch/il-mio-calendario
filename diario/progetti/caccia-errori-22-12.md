# Caccia agli errori, notte 22–23/12/2026

Base: 0ad7b536 (= online a531a793 + evidenziatore a frasi + pronuncia). Dati inventati, build locale, nessuna correzione prima di aver raccolto tutto.
Zone: **A** interfaccia e percorsi · **B** calcoli (ripassi, piano, date, statistiche, voti) · **C** dati e sincronizzazione · **D** sicurezza, chiamate AI, offline, velocità.
Gravità: alta = dati persi o funzione bloccata; media = risultato sbagliato; bassa = fastidio.

## B · calcoli (4 errori riprodotti, 1 minore)

| Sigla | Gravità | Che cosa succede | Dove | Rimedio | Ore |
|---|---|---|---|---|---|
| B-1 | alta | Un'attività finita **in anticipo** sparisce dal piano al primo «Ricalcola» e al secondo torna da rifare. Esempio: L3 previsto il 16, finito il 14 → dopo 2 ricalcoli L3 di nuovo aperto, 40 min | 07-adattapiano.ts, `ricalcola`: `if (g.data > oggiV) continue` butta le voci fatte dei giorni futuri | spostarle nel giorno in cui sono state finite (`dataFatta`) | 1 |
| B-2 | alta | Eliminato un corso, i suoi argomenti occupano **tutti** i posti del giorno (3) per sempre: sono i più dimenticati, quindi sempre primi, ma non si possono aprire. I ripassi degli argomenti veri non compaiono più. Pesano anche su «a rischio» in Progressi | 07-memoria.ts, `delGiorno`: non controlla che l'argomento esista; `elementiPerMateria` esclude solo gli importati | filtrare chi non ha più una scheda da proporre, in `delGiorno` e nei conti | 1 |
| B-3 | alta | Piano **vuoto** se la fascia di studio comincia nel calo dopo pranzo: dalle 13:00 con 1, 1,5 e 2 ore al giorno, dalle 14:00 con 1 ora. 0 unità su 4, fino a 2.295 min di sole flashcard. Dalle 9, 15, 16 o 17 lo stesso piano è «ottimale» | 07-pianificatore.ts, ramo `~DIP~` del ciclo dei giorni: il blocco leggero usa tutto `resto` | metterlo solo se dopo resta posto per un blocco intero; se no lo studio comincia alla fine del calo | 1,5 |
| B-4 | media | Le lezioni con Wind non contano in «Tempo di studio», negli ultimi 7 giorni e nei giorni di fila: 45 + 50 + 40 min di lezione in tre giorni → 0 min | 07-extra.ts:160 `minutiStudio` legge solo le sessioni del timer | sommare il registro d'uso, senza doppio conteggio (regola già in `minutiPerVoce`) | 2 |
| B-5 | bassa | Al cambio d'ora del 31/10/2027, fra mezzanotte e l'1, «domani» è ancora oggi nel rituale del mattino | 07-rituali.ts:87 `Date.now() + 864e5` | `piuGiorni(oggi(), 1)` | 0,2 |

Come sono stati provati: B-1, B-2, B-3 e B-4 nell'app vera in Chromium, orologio fermo; B-5 sulla funzione di data.
Controllati e **a posto**: formule e pesi FSRS-5; 48.000 passi di ripasso casuali senza violazioni (difficoltà 1–10, stabilità positiva, un errore non la alza, una risposta giusta non la abbassa); 300 piani casuali: nessuna voce il giorno dell'esame o dopo, nessuna sovrapposizione, mai oltre le ore scelte, mai un ripasso prima dello studio; soglie dei voti; giorni all'esame; ritenzione 0,95 negli ultimi 14 giorni.
Limite: 144 combinazioni casuali su 300 non danno un piano (tempo insufficiente): non ho ricontrollato una per una che il motivo sia sempre giusto.

## A, C, D
In arrivo.
