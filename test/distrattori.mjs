// test/distrattori.mjs — 13/12/2026, voce 57-quinquies proposta 1: riparazione a 0 token dei distrattori assurdi o doppioni nelle pronte.
// FiltroQuiz.daTogliere vero (src/su-richiesta/07-filtroquiz.ts) nella sandbox di test/corpus/banco_cantiere.mjs.
// ⭐ Universalità: domande scritte per il test, di quattro materie (economia, biologia, farmacologia, fisica), con opzioni in italiano e in inglese;
// nessun testo dei libri del banco. Le regole sono di lingua (estremo nullo o infinito detto a parole) e di forma (frasi coordinate in altro ordine).
// Uso: node test/distrattori.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Distrattori N/N»)
import { sandbox } from './corpus/banco_cantiere.mjs';

let ok = 0, ko = 0;
function t(nome, fn) { try { fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function uguale(a, b, m) { if (a !== b) throw new Error((m || '') + ' atteso ' + JSON.stringify(b) + ', ottenuto ' + JSON.stringify(a)); }
const F = sandbox().FiltroQuiz;
if (typeof F.daTogliere !== 'function') { console.log('  ✗ FiltroQuiz.daTogliere assente\nDistrattori 0/1'); process.exit(1); }
const via = (q, o) => F.daTogliere({ t: 'mcq', q, o });

console.log('Estremo nullo o infinito detto a parole: si toglie');
t('economia IT: «Si azzera» tra le variazioni della domanda', () => uguale(via('Che cosa succede alla quantità domandata di un bene normale se il suo prezzo aumenta?',
  ['Diminuisce', 'Aumenta', 'Si azzera', 'Resta invariata', 'Raddoppia']), 2));
t('biologia IT: «istantaneamente» nella risposta di un processo graduale', () => uguale(via('Come cambia la frequenza cardiaca all\'inizio di uno sforzo fisico?',
  ['Aumenta per portare più ossigeno ai muscoli', 'Diminuisce per risparmiare energia', 'Si ferma istantaneamente', 'Resta uguale a quella di riposo', 'Si dimezza per la fatica dei muscoli']), 2));
t('farmacologia IT: «annullamento completo»', () => uguale(via('Quale effetto ha un antiacido sul contenuto dello stomaco?',
  ['Riduce l\'acidità del succo gastrico', 'Aumenta la produzione di acido', 'Annullamento completo degli enzimi digestivi', 'Rallenta lo svuotamento intestinale', 'Blocca i recettori del dolore']), 2));
t('fisica EN: «drops to zero»', () => uguale(via('What happens to the period of a pendulum when its length is doubled?',
  ['It increases by a factor of about 1.4', 'It drops to zero', 'It is halved', 'It stays exactly the same', 'It doubles']), 1));
t('farmacologia EN: «instantly»', () => uguale(via('How does an oral laxative usually act?',
  ['Over several hours in the bowel', 'Within a few minutes in the mouth', 'Through the skin after a few days', 'It works instantly on the brain', 'Only after a week of therapy']), 3));
t('due distrattori nulli: si toglie solo il primo (restano 4 opzioni)', () => uguale(via('Che cosa succede al risparmio delle famiglie se il reddito cresce?',
  ['Di solito cresce anch\'esso', 'Si azzera del tutto', 'Diventa pari a zero', 'Diminuisce sempre', 'Resta invariato']), 1));

console.log('Doppione: stesse frasi coordinate in altro ordine');
t('economia IT: doppione di un distrattore', () => uguale(via('Che cosa accade in una fase di inflazione da domanda?',
  ['I prezzi salgono e la produzione cresce', 'I prezzi scendono, ma i salari salgono', 'Le imposte crescono e i consumi calano', 'I salari salgono, ma i prezzi scendono', 'La moneta sparisce dalla circolazione']), 3));
t('fisica EN: doppione con «and»/«but»', () => uguale(via('What happens to a gas heated in a sealed rigid container?',
  ['Pressure rises and volume stays fixed', 'Volume rises, but pressure falls', 'Mass rises and density stays fixed', 'Pressure falls and volume rises', 'Nothing changes at all']), 3));
t('biologia IT: un distrattore che ripete la corretta in altro ordine', () => uguale(via('Che cosa succede durante l\'inspirazione?',
  ['Il diaframma si contrae e il torace si allarga', 'Il diaframma si rilassa e il torace si restringe', 'Il torace si allarga e il diaframma si contrae', 'I polmoni si svuotano', 'Il cuore rallenta']), 2));

console.log('Non si tocca');
t('coppie scambiate (economia IT): non sono doppioni', () => uguale(via('In quali condizioni conviene risparmiare di più?',
  ['Prezzi bassi e tassi alti', 'Prezzi alti e tassi bassi', 'Prezzi alti e tassi alti', 'Prezzi bassi e tassi bassi', 'Nessuna delle due']), 0));
t('coppie scambiate (fisica EN): non sono doppioni', () => uguale(via('Which conditions favour the liquid state?',
  ['Low temperature and high pressure', 'High temperature and low pressure', 'High temperature and high pressure', 'Low temperature and low pressure', 'Any condition at all']), 0));
t('ordine dentro la frase: «A causa B» e «B causa A» non sono doppioni', () => uguale(via('Quale relazione descrive il testo?',
  ['La domanda determina il prezzo, ma l\'offerta resta fissa', 'Il prezzo determina la domanda, ma l\'offerta resta fissa', 'L\'offerta determina il prezzo', 'Il prezzo è casuale', 'Nessuna relazione']), 0));
t('la domanda parla di zero (fisica IT): si lascia', () => uguale(via('In quale punto del lancio verticale la velocità si azzera?',
  ['Nel punto più alto', 'Alla partenza', 'A metà salita', 'Si azzera all\'arrivo a terra', 'In nessun punto']), 0));
t('la corretta è un estremo nullo (biologia IT): si lascia', () => uguale(via('Che cosa accade alla fotosintesi al buio completo?',
  ['Si azzera', 'Raddoppia', 'Resta uguale', 'Si dimezza', 'Aumenta di poco']), 0));
t('domanda negativa (farmacologia IT): si lascia', () => uguale(via('Quale di questi effetti NON è tipico di un lassativo?',
  ['Riduce l\'acidità gastrica', 'Ammorbidisce le feci', 'Aumenta il volume intestinale', 'Il transito si azzera', 'Stimola la peristalsi']), 0));
t('tre o più distrattori nulli: è il tema della domanda, si lascia', () => uguale(via('Quale grandezza resta diversa da zero in un circuito aperto?',
  ['La tensione ai capi', 'La corrente si azzera', 'La potenza si azzera', 'L\'energia dissipata si azzera', 'La resistenza diventa pari a zero']), 0));
t('termini, non estremi: «si annullano a vicenda», «velocità istantanea», «tende all\'infinito»', () => {
  uguale(via('Che cosa accade a due onde in opposizione di fase?', ['Si annullano a vicenda', 'Si sommano', 'Raddoppiano', 'Cambiano colore', 'Si fermano']), 0);
  uguale(via('Che cosa misura il tachimetro di un\'auto?', ['La velocità istantanea', 'La velocità media', 'L\'accelerazione', 'La distanza', 'Il tempo']), 0);
  uguale(via('Che cosa fa la funzione 1/x quando x si avvicina a 0 da destra?', ['Tende all\'infinito', 'Vale 1', 'Vale 0', 'Diventa negativa', 'Oscilla']), 0);
});
t('la corretta diventerebbe la più lunga: si lascia (sarebbe un indizio)', () => uguale(via('Che cosa succede alla quantità domandata se il prezzo sale molto?',
  ['Scende in modo marcato', 'Cresce', 'Resta uguale', 'Si azzera all\'improvviso e per sempre', 'Sale']), 0));
t('4 opzioni o completamento: niente da togliere', () => {
  uguale(via('Che cosa succede alla domanda se il prezzo sale?', ['Diminuisce', 'Aumenta', 'Si azzera', 'Resta invariata']), 0);
  uguale(F.daTogliere({ t: 'fill', q: 'La domanda …… se il prezzo sale', a: ['diminuisce'] }), 0);
});

console.log('\nDistrattori ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
