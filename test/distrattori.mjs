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
t('la corretta diventerebbe la più lunga: l\'estremo nullo resta (sarebbe un indizio); esce invece «Sale», doppione di scala di «Cresce» (1c)', () => uguale(via('Che cosa succede alla quantità domandata se il prezzo sale molto?',
  ['Scende in modo marcato', 'Cresce', 'Resta uguale', 'Si azzera all\'improvviso e per sempre', 'Sale']), 4));
t('4 opzioni: l\'estremo nullo si toglie solo con 5; completamento: niente', () => {
  uguale(via('Che cosa succede alla domanda se il prezzo sale?', ['Diminuisce', 'Aumenta', 'Si azzera', 'Resta invariata']), 0);
  uguale(F.daTogliere({ t: 'fill', q: 'La domanda …… se il prezzo sale', a: ['diminuisce'] }), 0);
});

// 13/12 (laboratorio a 0 token, leve 1c e D1: test/corpus/lab/leva1c.py, levaD.py; il codice vero dà le stesse opzioni tolte su 445/445 giudicate)
console.log('Leva 1c: doppioni di scala o di formula, relazioni fuori scala (anche con 4 opzioni, mai sotto 3)');
t('economia IT: «Si dimezza» e «Diventa la metà» sono la stessa posizione', () => uguale(via('Se l\'offerta di moneta raddoppia a parità di produzione, come varia il potere d\'acquisto?',
  ['Si dimezza', 'Raddoppia', 'Rimane invariato', 'Diventa la metà', 'Quadruplica']), 3));
t('biologia EN: «increases» e «rises slightly» (grado tolto) ripetono la corretta', () => uguale(via('What happens to heart rate at the start of exercise?',
  ['It increases', 'It decreases', 'It rises slightly', 'It remains constant', 'It is halved']), 2));
t('fisica IT: formula equivalente «v = t / 2» = «t = 2v»', () => uguale(via('Quale relazione lega v e t nel grafico?',
  ['v = 2t', 't = 2v', 'v = t / 2', 'v = t', 'v = 4t']), 2));
t('chimica EN: relazione fuori scala («pA = 0») quando le altre confrontano pA e pB', () => uguale(via('Gas A diffuses faster than gas B at the same temperature. Which is true of their molar masses?',
  ['mA < mB', 'mA > mB', 'mA = mB', 'mA = 0']), 3));
t('con 4 opzioni un doppione di scala si toglie, e ne restano 3', () => uguale(via('Come cambia la domanda di un bene di lusso quando il reddito sale?',
  ['Aumenta', 'Diminuisce', 'Cresce lievemente', 'Resta invariata']), 2));
t('con 3 opzioni non si toglie nulla', () => uguale(via('Come cambia il volume di un gas se la pressione raddoppia a temperatura costante?', ['Si dimezza', 'Diventa la metà', 'Raddoppia']), 0));
t('posizioni diverse o oggetti diversi: non sono doppioni', () => {
  uguale(via('Che cosa succede ai prezzi?', ['La domanda aumenta', 'L\'offerta aumenta', 'La domanda diminuisce', 'L\'offerta diminuisce', 'Nulla cambia']), 0);
  uguale(via('How is current related to resistance at fixed voltage?', ['Inversely proportional', 'Directly proportional', 'Independent', 'Exponential', 'Logarithmic']), 0);
  uguale(via('Quale relazione vale?', ['R = 2f', 'f = 2R', 'R = f', 'R = 4f', 'f = 4R']), 0);
});

console.log('Leva D1: convergenza (la corretta è l\'opzione «centrale»), a quota sul lotto');
const centrale = ['Il prezzo sale', 'Il prezzo scende', 'La domanda sale', 'Il reddito cresce', 'Le imposte calano'];
const strutturale = ['Il prezzo sale e la domanda scende', 'Il prezzo sale e l\'offerta scende', 'Il costo sale e la domanda scende', 'Il prezzo cala e la domanda scende', 'Le imposte crescono sempre'];
const neutra = ['Mitosi', 'Meiosi', 'Fissione binaria', 'Gemmazione', 'Sporulazione'];
t('economia IT: la corretta al centro, c\'è un distrattore da togliere', () => { const c = F.convergenza(centrale); uguale(c.unico && c.margine > 0, true); uguale(c.via > 0, true); });
t('dopo la riparazione la corretta non è più il centro unico', () => { const c = F.convergenza(centrale), w = centrale.filter((_, j) => j !== c.via); uguale(F.convergenza(w).margine < 0, true); });
t('convergenza strutturale (ogni distrattore = corretta con un pezzo cambiato): togliere un\'opzione non basta, si lascia', () => { const c = F.convergenza(strutturale); uguale(c.margine > 0, true); uguale(c.via, 0); });
t('biologia IT: opzioni senza parole in comune, nessun centro', () => { const c = F.convergenza(neutra); uguale(c.unico, false); uguale(c.via, 0); });
t('quota: in un lotto di 5 domande convergenti se ne riparano 4 (il caso ne lascia 1: Σ 1/5 = 1)', () => uguale(F.convergenti([centrale, centrale, centrale, centrale, centrale]).size, 4));
const cellula = ['The cell divides', 'The cell grows', 'The tissue divides', 'The organ shrinks', 'The nucleus moves'];
t('biologia EN: anche in inglese la corretta al centro si ripara', () => uguale(F.convergenza(cellula).via > 0, true));
const altrove = ['Il reddito cresce', 'Il prezzo sale', 'Il prezzo scende', 'La domanda sale', 'Le imposte calano'];   // il centro è un distrattore
t('quota: 1 convergente su 5 domande con un centro resta com\'è (il caso ne dà 1)', () => uguale(F.convergenti([cellula, altrove, altrove, altrove, altrove]).size, 0));
t('quota: le domande senza centro non contano nell\'attesa (1 su 5 con centro, attese 0,2 → si ripara)', () => uguale(F.convergenti([cellula, neutra, neutra, neutra, neutra]).size, 1));

console.log('\nDistrattori ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
