# N87 Suggerimenti coperti da un foglio (G, 31/12/2026, 15:39Z)
Commit ff8d35fc, solo locale, sopra 9bcec73c. aiuti.js 12.544 B su 12.544.

src/su-richiesta/07-aiuti.ts, in uno():
```ts
- const aperto = document.querySelector<HTMLElement>('.aiuto');
+ let aperto = document.querySelector<HTMLElement>('.aiuto');
+ if (aperto && el && !radice().contains(aperto) && radice().contains(el)) { chiudi(); aperto = null; }
```
src/su-richiesta/07-pianocrea.ts:319, nell'osservatore:
```ts
- if (e[0].intersectionRatio >= 1) { io.disconnect(); setTimeout(() => conAiuti(() => Aiuti.uno('paiavanzate'), true), 400); }
+ if (e[0].intersectionRatio >= 1) setTimeout(() => conAiuti(() => { Aiuti.uno('paiavanzate'); if (document.querySelector('.aiuto[data-aiuto="paiavanzate"]') || (imp().aiutiVisti || []).includes('paiavanzate')) io.disconnect(); }, true), 400);
```
Prove: test/aiuti_coperti.py nuova; test/aiuti.py caso 10 più severo (senza cura 3 rossi, con cura 5 giri su 5 verdi), riga 153 invariata. Altra prova che chiude un suggerimento con un clic da programma: test/perche_quiz.py:71, non toccata.
Da fare: suite intera, WebKit, Node, velocità, lettura di D.
