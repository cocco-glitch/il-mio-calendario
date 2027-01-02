# N158 — «Ricalcola» tiene il taglio che il piano ha già

Cura pronta in locale il 3/1/2027, sopra 777ff10b: se e quando esce lo decide l'utente.

## Il difetto
«Ricalcola» partiva sempre da «nessun taglio». Un piano «Senza ripassi» ricalcolato e confermato perdeva il taglio: tornavano da fare quiz e mappe degli argomenti già studiati, e «Scegli tu» li proponeva per primi.

Caso di prova: due piani, 101 argomenti da 60 minuti, 58 fatti, 9 giorni all'esame, 12 ore e «Senza ripassi», poi 7 ore. Argomenti nuovi in calendario, su 43:

| | Prima | Dopo |
|---|---|---|
| «Ricalcola» a 7 ore, orari 9-18 | 31 | 35 |
| poi «Scegli tu» | 0 | 30 |

## La cura
- **Da dove riparte:** `Pianificatore.taglioDei(piani)`. Tagli uguali: quello. Diversi: -1, «Com'è in ogni piano», ognuno il suo.
- **Chi lo toglie:** solo chi tocca la scala (`scelto`). Resta anche quando senza taglio entrerebbe tutto: la scala mostra allora solo lui, scelto, con le ore che costa.
- **«Giornata intera» (3)** riparte da «Solo lezione e quiz» (2): le ore sono quelle scritte. Le ore allargate sono N141.
- **«Solo le unità più importanti» (6) e «Tutto, compresso» (7)** non si tengono, come prima: sono misurati sulle ore di allora, e con ore o data nuove gli argomenti fuori devono poter tornare (`ricalcola_fatto`, `p156_ricalcola`). Chi li usa può ancora perderli con «Conferma»: la scala dice «scelto l'altra volta».
- **«Scegli tu»** chiusa senza confermare: torna il taglio del piano. Cambiati i «Ripassi», se di quello che era scelto non resta niente da fare, torna la proposta.
- **«Ci sta tutto quello che hai scelto»** quando alcuni argomenti sono esclusi a mano.
- **Piani senza taglio:** identici, 24 piani casuali su 24.

## Il prezzo
24 piani casuali col taglio: argomenti nuovi mai meno di prima, di più in 3. Dove entrava tutto anche senza taglio, tenerlo lascia meno minuti di studio, perché mancano ripassi, mappe e carte.

## Che cosa non cura
- **Chi ha già perso il taglio:** non si riconosce. Ne esce da «Scegli tu»: «Ripassi» → «Senza ripassi», poi «Avanti» e «Conferma». Con la versione di prima serviva anche «⋯» → «Torna alla proposta» (12 prove su 12).
- **Versione vecchia su un altro dispositivo:** se ricalcola quella, il taglio si perde ancora.
- **Ordine della proposta:** misurato e non messo. Con chi ha la lezione già fatta in fondo, dalla trappola «Scegli tu» passa da 0-3 a 10-26 argomenti nuovi su 43, ma i quiz degli argomenti già studiati scendono da 24-52 a 1-4.

Prova: `test/taglio_tenuto.py`.
