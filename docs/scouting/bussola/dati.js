/* N94 — dati di ESEMPIO, non misurati: le ricomparse qui sotto sono scritte a mano per far vedere il disegno.
   Quelle vere si ricavano dal testo del libro quando entra in Biblioteca (misura del 31/12: l'indice analitico non le dà).
   Libro finto sul modello di OpenStax Biology 2e. */
const LIBRO = { titolo: 'Biology 2e', materia: 'Biologia', pagine: 1484, capitoli: [
  { n: 4, titolo: 'La cellula', argomenti: ['mitocondri', 'ribosomi', 'citoscheletro', 'membrana plasmatica'] },
  { n: 7, titolo: 'Respirazione cellulare', argomenti: ['glicolisi', 'ciclo di Krebs', 'fosforilazione ossidativa'] },
  { n: 9, titolo: 'Comunicazione fra cellule', argomenti: ['recettori', 'secondi messaggeri'] },
  { n: 10, titolo: 'Divisione cellulare', argomenti: ['mitosi', 'ciclo cellulare', 'apoptosi'] },
  { n: 23, titolo: 'Protisti', argomenti: ['endosimbiosi'] },
  { n: 39, titolo: 'Respirazione', argomenti: ['scambi gassosi'] } ] };

const ARG = {
  mitocondri: { cap: 4, pag: '4.3, pp. 131-134', sa: 45,
    spiega: ['Doppia membrana: quella interna ripiegata in creste', 'Produce ATP a partire da glucosio e ossigeno', 'Ha un suo DNA circolare, ereditato per via materna'],
    usa: [
      { cap: 7, titolo: 'Respirazione cellulare', arg: 'ciclo di Krebs', pag: 'p. 243', frase: 'Il ciclo di Krebs avviene nella matrice mitocondriale, dove l acetil-CoA entra dopo la glicolisi.', sa: 20 },
      { cap: 7, titolo: 'Respirazione cellulare', arg: 'fosforilazione ossidativa', pag: 'p. 251', frase: 'La catena di trasporto degli elettroni è inserita nella membrana interna del mitocondrio e genera il gradiente protonico.', sa: 15 },
      { cap: 10, titolo: 'Divisione cellulare', arg: 'apoptosi', pag: 'p. 352', frase: 'Il citocromo c rilasciato dal mitocondrio attiva le caspasi che smontano la cellula.', sa: 0 },
      { cap: 23, titolo: 'Protisti', arg: 'endosimbiosi', pag: 'p. 712', frase: 'I mitocondri derivano da batteri aerobi inglobati da una cellula ospite.', sa: 60 },
      { cap: 39, titolo: 'Respirazione', arg: 'scambi gassosi', pag: 'p. 1162', frase: 'L ossigeno che arriva agli alveoli serve ai mitocondri delle cellule per produrre ATP.', sa: 80 } ],
    nominato: [ { cap: 4, pag: 'Figura 4.19', dove: 'didascalia di una figura' }, { cap: 22, pag: 'Tabella 22.1', dove: 'tabella di confronto' },
      { cap: 33, pag: 'p. 982', dove: 'elenco di esempi' } ] },
  apoptosi: { cap: 10, pag: '10.4, p. 352', sa: 0,
    spiega: ['Morte programmata della cellula, non un danno', 'Le caspasi smontano la cellula dall interno', 'Serve a togliere cellule con il DNA rotto'],
    usa: [ { cap: 10, titolo: 'Divisione cellulare', arg: 'ciclo cellulare', pag: 'p. 347', frase: 'Se il controllo del G1 trova il DNA danneggiato e la riparazione non riesce, la cellula va in apoptosi.', sa: 30 },
      { cap: 4, titolo: 'La cellula', arg: 'mitocondri', pag: 'p. 134', frase: 'Il mitocondrio libera il citocromo c che avvia l apoptosi.', sa: 45 } ],
    nominato: [ { cap: 43, pag: 'p. 1301', dove: 'elenco di esempi' } ] } };
