// test/testo_wind.mjs — TestoWind (07-testowind.ts), 22/12/2026 notte: il testo della spiegazione di Wind, prima e dopo la chiamata, a 0 token.
// Regole di lingua e di struttura provate su più materie, con fonti in italiano e in inglese (⭐ universalità). Ogni gruppo ha i casi che devono
// cambiare E i casi che devono restare intatti. Moduli veri transpilati al volo (mai dist/). Uso: node test/testo_wind.mjs (uscita 1 se fallisce).
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url)), SRC = path.join(QUI, '..', 'src');
const ts = createRequire(import.meta.url)('typescript');
const reg = [], avv = [];
const sb = { console, Registro: { errore: (a, e) => reg.push(e.message) }, avviso: x => avv.push(x), carattereWind: m => '\nCARATTERE(' + m + ')' };
vm.createContext(sb);
const cod = ['01-json.ts', '07-rimandi.ts', '07-locale.ts', 'su-richiesta/07-numeri.ts', 'su-richiesta/07-indicepagine.ts', 'su-richiesta/07-testowind.ts'].map(f => fs.readFileSync(path.join(SRC, f), 'utf8')).join('\n');
vm.runInContext(ts.transpileModule(cod, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText + '\n;this.Locale = Locale; this.Numeri = Numeri; this.T = TestoWind;', sb);
const { T, Locale, Numeri } = sb;

let ok = 0, ko = 0;
const vero = (c, nome, r = '') => { if (c) { ok++; console.log('  ✓ ' + nome); } else { ko++; console.log('  ✗ ' + nome + (r ? ' — «' + String(r).slice(0, 400) + '»' : '')); } };
const ug = (r, a, nome) => vero(r === a, nome, r);
const P = (n, testo) => ({ n, s: String(n), testo });

console.log('A. FRASI SU CIÒ CHE LE PAGINE NON DICONO');
const via = (t, nome) => ug(T.piena(t), '', 'via: ' + nome), resta = (t, nome) => ug(T.piena(t), t, 'resta: ' + nome);
via('Le pagine non dicono come si calcola la costante.', 'fisica, le pagine non dicono');
via('Il libro qui non spiega il perché [p. 4].', 'storia, il libro non spiega');
via('In queste pagine non c\'è la dimostrazione.', 'matematica, in queste pagine non c\'è');
via('Il meccanismo non è descritto nelle pagine.', 'biologia, passivo');
via('Il testo si interrompe qui.', 'testo interrotto');
via('Non posso descrivere la figura 3.2.', 'figura non vista');
via('Non vedo la figura, quindi guarda il libro.', 'figura non vista 2');
ug(T.piena('La domanda cala quando il prezzo sale, ma le pagine non dicono di quanto [p. 7].'), 'La domanda cala quando il prezzo sale [p. 7].', 'economia: resta la parte che spiega');
ug(T.piena('Anche se il libro non lo dice, la membrana lascia passare gli ioni [p. 3].'), 'La membrana lascia passare gli ioni [p. 3].', 'biologia: «anche se…» in apertura');
resta('Le fonti del tempo non dicono chi vinse la battaglia [p. 9].', 'storia: le fonti storiche sono contenuto');
resta('Il testo del contratto non è valido senza la firma [p. 2].', 'diritto: «testo» del contratto');
resta('La figura del padre non è definita dal ruolo economico [p. 5].', 'psicologia: figura non è un\'immagine');
resta('La forza non compie lavoro se non c\'è spostamento [p. 12].', 'fisica: «non c\'è» di contenuto');
resta('Il libro di Keynes non piacque ai contemporanei [p. 1].', 'economia: libro come argomento');
// 23/12, verifica indipendente (W-1): frasi vere che la regola toglieva
resta('Qui l\'aspirina non è indicata, perché aumenta il rischio di emorragia [p. 4].', 'medicina: controindicazione');
resta('Qui la derivata non è definita, perché i due limiti sono diversi [p. 4].', 'matematica: non definita');
resta('Qui non c\'è attrito, quindi l\'energia si conserva [p. 4].', 'fisica: «qui non c\'è»');
resta('Nel blocco del pensiero il discorso si interrompe all\'improvviso [p. 4].', 'psichiatria: il discorso del paziente');
resta('Nell\'alessia pura il paziente dice «non riesco a leggere», ma scrive bene [p. 4].', 'neurologia: parole del paziente tra virgolette');
via('Il secondo principio, citato più avanti, non è spiegato qui.', '«non è spiegato qui»');
via('Qui non si spiega come si ricava la formula.', '«qui non si spiega»');
ug(T.ripulisci('Se il paragrafo finisce qui, la clausola non si applica [p. 2].', [P(2, 'Se il paragrafo finisce qui, la clausola non si applica al contratto.')]), 'Se il paragrafo finisce qui, la clausola non si applica [p. 2].', 'diritto: la frase sta nella pagina');
const par = 'La domanda cala se il prezzo sale. Le pagine non dicono di quanto [p. 7].\n\nIl testo si interrompe qui [p. 8].\n\nPerò il libro non lo spiega. Tuttavia l\'offerta cresce con il prezzo [p. 8].';
ug(T.perFrase(par, T.piena), 'La domanda cala se il prezzo sale [p. 7].\n\nL\'offerta cresce con il prezzo [p. 8].', 'paragrafi interi: pagina riattaccata, paragrafo vuoto tolto, niente «tuttavia» orfano');
ug(T.perFrase('Le pagine non dicono altro.', T.piena), 'Le pagine non dicono altro.', 'mai un testo vuoto');
ug(T.perFrase('Vedi Fig. Rossa. Il sig. Rossi va via [p. 1].', x => x), 'Vedi Fig. Rossa. Il sig. Rossi va via [p. 1].', 'senza cambi il testo resta identico');

ug(T.piena('Anche se il libro non lo dice, le pagine non spiegano il motivo.'), '', 'due vuoti nella stessa frase: niente da salvare');

console.log('B. LETTERE, GLOSSE, NUMERI DI FORMULA');
ug(Numeri.lettere('il fag\u043e lisa il batterio'), 'il fago lisa il batterio', 'biologia: «о» cirillica dentro una parola latina');
ug(Numeri.lettere('la parola мир vuol dire pace, λ è la lunghezza d\'onda'), 'la parola мир vuol dire pace, λ è la lunghezza d\'onda', 'parola russa e lettera greca restano');
ug(Numeri.glosse('il motore (motore) gira, il «lavoro» («lavoro») no'), 'il motore gira, il «lavoro» no', 'glossa uguale alla parola via');
ug(Numeri.glosse('un acido grasso (acido grasso, fatty acid) e le tetradi (tetradi)'), 'un acido grasso (fatty acid) e le tetradi', 'biologia: glossa doppia con la virgola, resta solo l\'originale');
ug(Numeri.lettere('v_o, x_0 e t_{0} con v_o² = 2'), 'v₀, x₀ e t₀ con v₀² = 2', 'fisica: pedice «_o» e «_0» dopo una lettera sola');
ug(Numeri.lettere('nome_o, x_01, riga_0 e H_2O'), 'nome_o, x_01, riga_0 e H_2O', 'informatica e chimica: gli altri trattini bassi restano');
ug(Numeri.glosse('la forza (force) è un vettore'), 'la forza (force) è un vettore', 'glossa diversa resta');
ug(T.ripulisci('La velocità è v = s / t (2.4) nel moto uniforme [p. 4].', [P(4, 'v = s / t (2.4)')]), 'La velocità è v = s / t nel moto uniforme [p. 4].', 'numero di formula tolto');

console.log('C. CITAZIONI «…»');
const STORIA = P(3, 'Nel 1348 la peste nera arrivò in Europa dai porti del Mediterraneo e uccise un terzo degli abitanti.'), PSI = P(9, 'Working memory can hold only a limited amount of information for a few seconds.');
const c = (t, oltre = []) => T.ripulisci(t, [STORIA, PSI], oltre);
let x = 'Torna qui «la peste nera arrivò in Europa dai porti» [p. 3].';
ug(c(x, ['3']), x, 'storia IT: citazione vera, resta');
x = 'Come già visto, «working memory can hold only a limited amount of information» [p. 9].';
ug(c(x, ['9']), x, 'psicologia EN: citazione vera, resta');
vero(!c('La società cambia in fretta dopo il contagio [p. 3].\n\nRicorda che «la peste portò subito nuove libertà ai contadini poveri» [p. 9].', ['9']).includes('libertà'), 'richiamo falso: via la frase');
ug(c('La società cambia: «la peste portò subito nuove libertà ai contadini» [p. 3].'), 'La società cambia: la peste portò subito nuove libertà ai contadini [p. 3].', 'citazione falsa nella pagina della schermata: via solo le virgolette');
ug(c('Qui la parola «lavoro» inganna chi legge [p. 3].'), 'Qui la parola «lavoro» inganna chi legge [p. 3].', 'virgolette di una parola restano');
const lunga = 'uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti ventuno ventidue';
vero(T.ripulisci('Il testo dice «' + lunga + '» [p. 1].', [P(1, lunga)]).includes('venti…»'), 'al massimo 20 parole');

console.log('D. RICHIAMI, SIMBOLI, STUDENTE');
const FIS = [P(10, 'La forza è una grandezza vettoriale. La forza si misura in newton e ha una direzione. La forza cambia il moto di un corpo.'), P(11, 'Il paesaggio della valle è verde e piovoso in autunno.'),
  P(12, 'Lo spostamento è la distanza orientata tra due punti.'), P(13, 'Il lavoro di una forza dipende dalla forza e dallo spostamento lungo la direzione del moto.')];
let r = T.richiami('lavoro di una forza', [FIS[3]], FIS, [{ concetto: 'forza', pagine: [10], testo: '' }]);
vero(r.length >= 1 && r[0].p.n === 10 && FIS[0].testo.includes(r[0].t.split('. ')[0]) && r.every(y => y.p.n !== 13), 'fisica IT: passaggio vero dalla pagina del concetto già spiegato', JSON.stringify(r));
const LAW = [P(1, 'A contract is an agreement between two parties. A valid contract needs an offer and an acceptance.'), P(2, 'The weather was mild and the harbour was quiet that year.'), P(3, 'Breach of contract means that one party fails to perform the agreement.')];
r = T.richiami('breach of contract', [LAW[2]], LAW, [{ concetto: 'contract', pagine: [1], testo: '' }]);
vero(r.length === 1 && r[0].p.n === 1, 'diritto EN: idem', JSON.stringify(r));
ug(JSON.stringify(T.richiami('lavoro', [FIS[3]], [FIS[3]], [])), '[]', 'senza altre pagine: nessun richiamo');
r = T.richiami('lavoro di una forza', [FIS[0], FIS[3]], FIS, [{ concetto: 'forza', pagine: [10], testo: '' }]);
vero(!r.some(y => [10, 13].includes(y.p.n)), 'una pagina già nella schermata non è un richiamo', JSON.stringify(r));
ug(T.simboli(['La forza F agisce, a è l\'accelerazione, ΔT cresce e il PIL e il DNA contano [p. 3].', 'E lo spostamento s.']).join(' '), 'F ΔT PIL DNA s', 'simboli e sigle, non le parole di una lettera');
const R = 'Il lavoro di una forza e lo spostamento';
let s = T.studente(['Forza', 'Fotosintesi'], ['Spostamento', 'Legge di Hardy'], R);
vero(/sa già: Forza\./.test(s) && /fragili: Spostamento\./.test(s) && !/Hardy|Fotosintesi/.test(s), 'solo i concetti che c\'entrano con le pagine', s);
ug(T.studente(['Fotosintesi'], ['Legge di Hardy'], R), '', 'niente che c\'entri: niente nel prompt');

console.log('E. PROMPT');
const ctx = (mie, o = {}) => ({ concetto: 'lavoro', istr: 'in 4-6 paragrafi', pagine: mie.map(x => '[p. ' + x.s + ']\n' + x.testo).join('\n\n'), mie, gia: [], sa: [], fragili: [], linee: '', ric: [], ...o });
let p = T.prompt(ctx([FIS[3]]), '§CODA§');
vero(!/non bastano/.test(p) && /mai frasi su ciò che le pagine non dicono/.test(p), 'via «Se le pagine non bastano, dillo»');
vero(/senza termini in altre lingue/.test(p) && !/originale tra parentesi/.test(p), 'pagine in italiano: niente originale tra parentesi');
vero(/originale tra parentesi/.test(T.prompt(ctx([LAW[2]]), '')), 'pagine in inglese: originale la prima volta');
vero(p.indexOf('§CODA§') < p.indexOf('[p. 13]') && !/PASSAGGI GIÀ VISTI/.test(p) && /Non rimandare a pagine/.test(p), 'carattere prima delle pagine; senza passaggi niente richiami');
p = T.prompt(ctx([FIS[3]], { gia: [{ concetto: 'forza', pagine: [10], testo: 'La forza F agisce [p. 10].' }], ric: [{ p: FIS[0], t: FIS[0].testo }] }), '');
vero(/Già spiegati nelle schermate prima: forza\. Non rispiegarli/.test(p) && /già nominati: F\./.test(p) && /al massimo 20 parole/.test(p) && p.trim().endsWith(FIS[0].testo), 'già spiegati, simboli e passaggi in fondo');

console.log('G. CORREZIONI DAI GIUDICI (22/12 notte, 38 spiegazioni vere)');
// 1. pagine condivise
vero(/§ALTRI§/.test(T.prompt(ctx([FIS[3]], { altri: ' §ALTRI§' }), '')), 'pagina condivisa: la riga arriva nel prompt (il testo si prova in lezione_schermate.py)');
// 2. termini già definiti
const DEF = ['Ti serve sapere (non dal libro): il coseno di un angolo è un numero tra −1 e 1. La forza risultante è la somma delle forze.\n\nSi guarda la componente, cioè la parte lungo il moto [p. 1].', 'Ti serve sapere (non dal libro): un neurone è una cellula che trasmette segnali.'];
let d = Array.from(Locale.definiti(DEF));
ug(d.join('|'), 'coseno|forza risultante|componente|neurone', 'fisica e biologia: termini definiti nei «Ti serve sapere» e negli incisi');
ug(Locale.nonDalLibro('Ti serve sapere (non dal libro): il coseno è un rapporto tra lati. Il joule è l\'unità del lavoro.\n\nIl lavoro cresce [p. 2].', d), 'Ti serve sapere (non dal libro): Il joule è l\'unità del lavoro.\n\nIl lavoro cresce [p. 2].', 'fisica: via la ridefinizione, resta il termine nuovo');
ug(Locale.nonDalLibro('Ti serve sapere (non dal libro): i neuroni sono cellule nervose.\n\nIl segnale parte [p. 2].', d), 'Il segnale parte [p. 2].', 'biologia: tutto già definito (anche al plurale), via il paragrafo');
ug(Locale.nonDalLibro('Ti serve sapere (non dal libro): il contratto è un accordo.\n\nObbliga le parti [p. 2].', d), 'Ti serve sapere (non dal libro): il contratto è un accordo.\n\nObbliga le parti [p. 2].', 'diritto: termine nuovo, resta');
vero(/Già definiti: [^.]*coseno[^.]*\. Non ridefinirli/.test(T.prompt(ctx([FIS[3]], { gia: [{ concetto: 'forza', pagine: [10], testo: DEF[0] }] }), '')), 'nel prompt: già definiti, non ridefinirli');
ug(Array.from(Locale.definiti(['Ti serve sapere (non dal libro): il quoziente è un rapporto. Si misura in punti. Questo è utile. Non è una percentuale. Ciò significa che varia.'])).join('|'), 'quoziente', 'psicologia: «si misura», «questo è», «non è» non sono termini');
// 5. passaggi citabili: frasi intere, mai obiettivi né elenchi
const cit = (t, k) => Locale.citabili(t, [k], 450);
ug(cit('Obiettivi: alla fine saprai\nCalcolare il lavoro totale come il lavoro compiuto dalla forza risultante.\nIl lavoro totale è la somma dei lavori delle singole forze.', 'lavoro'), 'Il lavoro totale è la somma dei lavori delle singole forze.', 'fisica IT: obiettivo con l\'infinito escluso');
ug(cit('By the end of this section, you will be able to:\nExplain how a contract is formed.\nDescribe what a contract is.\nA contract is an agreement that the law enforces.', 'contract'), 'A contract is an agreement that the law enforces.', 'diritto EN: obiettivi in elenco esclusi');
ug(cit('contratto, accordo, parti\nTipi di contratto e loro effetti\nIl contratto obbliga le parti che lo hanno firmato.', 'contratto'), 'Il contratto obbliga le parti che lo hanno firmato.', 'diritto IT: titoli e pezzi senza verbo esclusi');
ug(cit('Calcolare il lavoro che si compie contro la gravità.\nIl lavoro si misura in joule.', 'lavoro'), 'Il lavoro si misura in joule.', 'fisica IT: chi comincia con l\'infinito è un obiettivo, anche con un verbo dentro');
ug(cit('• Il lavoro è positivo.\n• Il lavoro è nullo.\nIl lavoro è una grandezza scalare.', 'lavoro'), 'Il lavoro è una grandezza scalare.', 'fisica IT: punti di un elenco esclusi');
ug(cit('Explain how a contract is formed.\nExplain is a verb.', 'contract'), 'Explain how a contract is formed.', 'EN: fuori dagli obiettivi la stessa frase resta');
ug(cit('Tipi di contratto. Contratto di vendita.', 'contratto'), '', 'niente frasi intere: niente passaggio');
// 3, 7, 8 nel prompt
p = T.prompt(ctx([FIS[3]]), '');
vero(/fatto, un passaggio o un esempio/.test(p) && /annunci/.test(p) && /mezza frase/.test(p), 'niente frasi che annunciano o ripetono');
vero(/a parole/.test(p) && /2 simboli nuovi/.test(p) && /prima del caso generale/.test(p), 'formula persa a parole, simboli pochi per volta, prima l\'esempio');

console.log('H. SECONDO GIRO DEI GIUDICI (22/12 notte)');
// l'esempio già raccontato: si passano le frasi già scritte che parlano delle stesse cose delle pagine di adesso
const GF = [{ concetto: 'forza', pagine: [10], testo: 'La forza ha una direzione [p. 10].\n\nUna valigetta portata lungo il corridoio resta alla stessa altezza [p. 10]. Un treno frena in stazione [p. 10].' }];
const PF = [{ n: 13, s: '13', testo: 'Chi porta la valigetta nel corridoio e poi per le scale cambia la sua altezza. Il lavoro dipende dallo spostamento.' }];
let e = T.raccontato(GF, PF, 'lavoro');
vero(/valigetta portata lungo il corridoio/.test(e) && !/treno/.test(e) && !/\[p\./.test(e), 'fisica: la scena già usata che torna nelle pagine, senza la sua pagina', e);
const GD = [{ concetto: 'proposta', pagine: [3], testo: 'A seller mails a signed letter to the buyer [p. 3]. Courts read every term together [p. 3].' }];
e = T.raccontato(GD, [{ n: 4, s: '4', testo: 'When the buyer receives the signed letter from the seller, acceptance takes effect.' }], 'accettazione');
vero(/signed letter/.test(e) && !/Courts/.test(e), 'diritto EN: idem', e);
ug(T.raccontato([], PF, 'lavoro'), '', 'prima schermata: niente');
ug(T.raccontato([{ concetto: 'neurone', pagine: [1], testo: 'Il neurone trasmette segnali elettrici [p. 1].' }], PF, 'lavoro'), '', 'biologia: niente in comune, niente riga');
ug(T.raccontato([{ concetto: 'forza', pagine: [10], testo: 'Una valigetta di cuoio attraversa il corridoio [p. 10].' }], PF, 'lavoro'), '', 'due parole in comune non bastano');
ug(T.raccontato([{ concetto: 'Lavoro e spostamento', pagine: [10], testo: 'Il lavoro dipende dallo spostamento [p. 10].' }], PF, 'lavoro'), '', 'i titoli dei concetti non contano come scena in comune');
vero(T.raccontato([{ concetto: 'forza', pagine: [10], testo: Array(40).fill(GF[0].testo.split('\n\n')[1]).join(' ') }], PF, 'lavoro').length <= 900, 'mai più di 900 battute');
p = T.prompt(ctx(PF, { gia: GF }), '');
vero(/GIÀ RACCONTATO[^\n]*\n[^\n]*valigetta/.test(p) && /solo la novità/.test(p), 'nel prompt: scena già raccontata, solo la novità');
vero(!/GIÀ RACCONTATO/.test(T.prompt(ctx(PF), '')), 'niente titolo vuoto');
vero(/ultima frase di un paragrafo/.test(p) && /domanda viene prima della sua risposta/.test(p), 'niente frase finale che ridice, domanda prima della risposta');
vero(/al massimo 3/.test(p) && /ragionamento non regge/.test(p), '«Ti serve sapere»: fino a 3 termini, quelli indispensabili');
ug(Locale.nonDalLibro('Ti serve sapere (non dal libro): il calore è energia che passa. Il sistema è la parte studiata. La traslazione è un moto. Il gas è uno stato.\n\nCresce [p. 2].'), 'Ti serve sapere (non dal libro): il calore è energia che passa. Il sistema è la parte studiata. La traslazione è un moto.\n\nCresce [p. 2].', 'tre termini restano, il quarto no');
ug(Locale.nonDalLibro('Ti serve sapere (non dal libro): la norma è una regola scritta. Vale per tutti. Entra in vigore dopo la pubblicazione.\n\nObbliga [p. 2].'), 'Ti serve sapere (non dal libro): la norma è una regola scritta. Vale per tutti.\n\nObbliga [p. 2].', 'diritto: la terza frase resta solo se definisce un termine');

console.log('CONVERSIONI SBAGLIATE (24/12): «900 mg sono 9 g» ha un conto coerente (900/100) ma non è vero. IT ed EN');
{ const storte = ['900 mg sono 9 g', '900 mg sono 9 g, più di 2 g [p. 7].', '900 mg = 9 g', 'La dose è 500 mg, cioè 5 g.', '2 km sono 200 m', '5 cm corrispondono a 0,5 m', '3 ore sono 300 minuti', '900 mg is 9 g', '2 hours equals 100 minutes', '1.500 mg sono 15 g', '2 000 mg sono 20 g', 'una dose di 900 mg è 9 g', '500 mg di paracetamolo sono 5 g', '750 ml sono 7,5 litri', '2 giorni, cioè 24 ore', '3 weeks are 14 days', '15 × 60 = 900 mg = 9 g', '90 secondi sono 2,5 minuti', '250 µg sono 2,5 mg', '64 chili sono 6400 grammi'];
const giuste = ['900 mg sono 0,9 g', '1.500 mg sono 1,5 g', '2 000 mg sono 2 g', '90 minuti sono 1,5 ore', '90 minuti sono 1 ora e mezza', '90 minutes are 1 hour and a half', '1 ora e 30 minuti sono 5400 secondi', '3 compresse da 500 mg sono 1,5 g', 'tre compresse da 500 mg sono 1,5 g', '2 × 500 mg = 1 g', '2 g + 300 mg = 2300 mg', '1 cm = 5 km sulla carta', 'In scala, 1 cm corrisponde a 10 km', '1 kg di carne sono 700 g', '1 kg di carne cruda sono 700 g cotti', '36 km/h = 10 m/s', '5 mg/kg = 350 mg', '900 mg sono meno di 2 g', '500 mg al giorno, cioè 15 g al mese', '8 ore, cioè 1/3 di giorno', 'È sbagliato che 900 mg sono 9 g', 'Hai scritto che 900 mg sono 9 g: il conto è un altro', 'No, 900 mg non sono 9 g', '3 settimane sono 21 giorni', '37 settimane sono circa 9 mesi', '1 l di acqua è 1 kg', '100 ml sono circa 0,1 l', 'La prima dura 2 ore, la seconda 30 minuti', '50 km sono 2 ore di viaggio', 'Ogni dose da 500 mg è 1 g al giorno', '200 m è 2 volte 100 m', '1 day is 24 hours', '1 metro è 100 cm', '15 mg per kg sono 1 g', '2 ore sono 120 min', 'Il polso batte 70 volte al minuto', '5 min sono 300 s', '1,5 l = 1500 ml', 'un litro sono 1000 ml', '5 cartons of 200 ml are 1 liter', '10 s sono 0,17 min', 'da 5 m a 500 cm'];
  for (const x of storte) vero(Numeri.conversione(x), 'storta: ' + x); for (const x of giuste) ug(Numeri.conversione(x), '', 'nessun giudizio o giusta: ' + x);
  ug(Numeri.conversione('1 cm = 5 km', 'Nel modello 1 cm = 5 km.'), '', 'la stessa uguaglianza nel libro vale');
  ug(T.ripulisci('Il massimo è 9 g [p. 7]. Quindi 900 mg sono 9 g [p. 7].', [P(7, 'Il massimo è 9 g, la prova usa 900 mg.')]), 'Il massimo è 9 g [p. 7].', 'nella spiegazione cade solo la frase storta, anche se i due numeri sono nel libro'); }

console.log('F. CARATTERE: RIFIUTO E SECONDA CHIAMATA');
const pag = [P(1, 'A riposo il neurone sta a -70 mV e la pompa usa energia.')], buono = 'A riposo il neurone sta a −70 mV [p. 1].', falso = 'A riposo sta a −70 mV, non a −95 mV [p. 1]. La pompa consuma energia per restare in funzione [p. 1].';
const prova = async (risposte, nome, va) => { const car = []; reg.length = avv.length = 0; const r = await T.conCarattere(pag, async c => { car.push(c); const y = risposte[car.length - 1]; if (y instanceof Error) throw y; return { testo: y, modello: 'm' }; }); vero(va(r, car), nome, JSON.stringify([r, car])); };
await prova([buono], 'testo fedele: una chiamata', (r, c) => r.testo === buono && c.length === 1 && !reg.length);
await prova([falso, buono], 'rifiuto: la seconda ha il carattere e i numeri da togliere', (r, c) => r.testo === buono && c.length === 2 && c.every(y => y.includes('CARATTERE(lezione)')) && c[1].includes('95') && reg.length === 1 && avv.length === 1);
await prova([falso, falso], 'due rifiuti: niente terza chiamata, via la frase con il numero inventato', (r, c) => c.length === 2 && !r.testo.includes('95') && r.testo.includes('La pompa consuma energia') && r.modello === 'm');
await prova([falso, Error('rete')], 'seconda fallita: resta la prima ripulita', (r, c) => c.length === 2 && !r.testo.includes('95') && r.testo.includes('pompa'));

console.log('\nTestoWind ' + ok + '/' + (ok + ko) + (ko ? '' : ' TUTTO OK'));
process.exit(ko ? 1 : 0);
