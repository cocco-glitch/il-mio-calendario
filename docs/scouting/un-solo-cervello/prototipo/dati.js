// Dati INVENTATI. Oggi è giovedì 12 novembre 2026.
const OGGI = 12, NG = ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom'], NL = ['Lunedì', 'Martedì', 'Mercoledì', 'Giovedì', 'Venerdì', 'Sabato', 'Domenica'];
const a = (id, n, s, q, r = 0, m = {}) => ({ id, n, s, q, r, m });   // s: f fatto · m a metà · v da fare · r: domande da rifare
const T = { lez: 'Riascoltata il 10', quiz: '9 giuste su 12', carte: '20 carte', app: '1 pagina' };
const MAT = [
  { id: 'bio', n: 'Biologia', bl: [
    { id: 'cellula', n: 'La cellula', p: ['esame'], ar: [a('acqua', 'L’acqua e i sali', 'f', 'ripasso il 16', 0, T), a('proteine', 'Le proteine', 'f', 'ripasso il 16', 2, T), a('nucleo', 'Il nucleo', 'f', 'ripasso il 18', 0, T), a('membrane', 'Le membrane', 'm', 'oggi', 3, { lez: 'Fatta stamattina', quiz: '7 giuste su 10', carte: '12 carte' }), a('citoscheletro', 'Il citoscheletro', 'v', 'ven 13'), a('mitocondri', 'I mitocondri', 'v', 'sab 14'), a('ciclo', 'Il ciclo cellulare', 'v', 'lun 16')] },
    { id: 'genetica', n: 'Genetica', p: ['esame'], ar: [a('mendel', 'Le leggi di Mendel', 'f', 'ripasso il 17', 0, T), a('dna', 'Il DNA', 'f', 'ripasso il 17', 0, T), a('replica', 'La replicazione', 'v', 'mar 17'), a('mutazioni', 'Le mutazioni', 'v', 'gio 19')] },
    { id: 'corpo', n: 'Il corpo umano', p: ['esame'], ar: [a('cuore', 'Il cuore', 'v', 'sab 21'), a('respiro', 'Il respiro', 'v', 'lun 23'), a('rene', 'Il rene', 'v', 'mer 25')] }] },
  { id: 'chi', n: 'Chimica', bl: [
    { id: 'materia', n: 'Com’è fatta la materia', p: ['esame'], ar: [a('atomo', 'L’atomo', 'f', 'ripasso il 15', 0, T), a('tavola', 'La tavola periodica', 'f', 'ripasso il 16', 1, T), a('legami', 'I legami chimici', 'v', 'rimasto indietro')] },
    { id: 'soluz', n: 'Le soluzioni', p: ['esame'], ar: [a('conc', 'La concentrazione', 'v', 'oggi'), a('acidi', 'Acidi e basi', 'v', 'ven 13'), a('tamponi', 'I tamponi', 'v', 'mer 18')] }] },
  { id: 'fis', n: 'Fisica', bl: [
    { id: 'mecc', n: 'Il movimento', p: ['esame', 'recupero'], ar: [a('vettori', 'I vettori', 'f', 'ripasso il 14', 0, T), a('cinem', 'La cinematica', 'f', 'ripasso il 16', 1, T), a('dinam', 'La dinamica', 'v', 'oggi')] },
    { id: 'fluidi', n: 'I fluidi', p: ['recupero'], ar: [a('press', 'La pressione', 'v', 'sab 14'), a('berno', 'La legge di Bernoulli', 'v', 'ven 20')] }] }];
const PIANI = [{ id: 'esame', n: 'Esame del 30 novembre', q: 'Tre materie, fino al 29' }, { id: 'recupero', n: 'Recupero di Fisica', q: 'Una materia, fino al 20' }];
let nv = 0; const v = (g, ora, ar, t, min, f = 0) => ({ id: 'v' + nv++, g, ora, ar, t, min, f });
const VOCI = [v(9, '16:00', 'legami', 'Lezione', 50), v(10, '9:00', 'atomo', 'Ripasso', 10, 1), v(10, '10:00', 'nucleo', 'Lezione', 50, 1), v(10, '15:00', 'dna', 'Quiz', 20, 1), v(10, '18:00', 'cinem', 'Quiz', 20, 1),
  v(11, '9:00', 'mendel', 'Ripasso', 10, 1), v(11, '11:00', 'tavola', 'Quiz', 20), v(12, '9:00', 'membrane', 'Lezione', 50, 1), v(12, '11:30', 'conc', 'Lezione', 50), v(12, '15:00', 'dinam', 'Lezione', 50), v(12, '18:30', 'proteine', 'Ripasso', 10),
  v(13, '9:00', 'citoscheletro', 'Lezione', 50), v(13, '15:00', 'acidi', 'Lezione', 50), v(14, '9:00', 'mitocondri', 'Lezione', 50), v(14, '11:00', 'press', 'Lezione', 50), v(14, '18:00', 'vettori', 'Ripasso', 10), v(15, '18:00', 'atomo', 'Ripasso', 10),
  v(16, '9:00', 'ciclo', 'Lezione', 50), v(16, '10:30', 'membrane', 'Quiz', 20), v(16, '12:00', 'acidi', 'Quiz', 20), v(16, '15:00', 'dinam', 'Quiz', 20), v(16, '16:00', 'acqua', 'Ripasso', 10), v(16, '16:15', 'proteine', 'Ripasso', 10), v(16, '16:30', 'tavola', 'Ripasso', 10), v(16, '16:45', 'cinem', 'Ripasso', 10), v(16, '17:00', 'nucleo', 'Ripasso', 10),
  v(17, '9:00', 'replica', 'Lezione', 50), v(17, '18:00', 'dna', 'Ripasso', 10), v(18, '9:00', 'tamponi', 'Lezione', 50), v(19, '9:00', 'mutazioni', 'Lezione', 50), v(20, '9:00', 'berno', 'Lezione', 50), v(21, '9:00', 'cuore', 'Lezione', 50)];
const EVENTI = [{ g: 12, ora: '20:00', n: 'Cena con Marta' }, { g: 14, ora: '16:00', n: 'Dentista' }];
const PROM = [{ n: 'Prenotare la visita', q: 'oggi', f: 0 }, { n: 'Restituire il libro in biblioteca', q: 'ven 13', f: 0 }, { n: 'Comprare i quaderni', q: '', f: 0 }, { n: 'Pagare la mensa', q: 'fatto ieri', f: 1 }];
const BIB = [{ id: 'cbio', n: 'Biologia', c: 'bio', l: [{ id: 'l1', n: 'Biologia di base', q: 'PDF, 412 pagine', u: ['nucleo', 'membrane', 'citoscheletro'] }, { id: 'l2', n: 'Diapositive sulla cellula', q: 'PDF, 38 pagine', u: ['membrane'] }] }, { id: 'cchi', n: 'Chimica', c: 'chi', l: [{ id: 'l3', n: 'Chimica generale', q: 'PDF, 530 pagine', u: ['atomo', 'conc'] }] }, { id: 'cfis', n: 'Fisica', c: 'fis', l: [{ id: 'l4', n: 'Fisica per tutti', q: 'PDF, 298 pagine', u: ['vettori', 'dinam'] }] }];
const CHAT = [{ id: 'c1', n: 'Le membrane', q: 'oggi', ar: 'membrane', m: [['io', 'Perché il potassio esce dalla cellula?'], ['w', 'Perché dentro ce n’è di più che fuori, e i canali del potassio sono aperti a riposo.', 'Biologia di base, pagina 112']] }, { id: 'c2', n: 'Come organizzo il ripasso', q: 'ieri', m: [['io', 'Quante carte al giorno?'], ['w', 'Con il tuo piano bastano 20 carte, in circa 10 minuti.']] }];
const LIBERI = [{ n: 'Appunti del 3 novembre', q: 'Appunto' }, { n: 'Formule sparse', q: '14 carte' }];
