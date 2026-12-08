"""Collaudo a corpus: scelta dell'argomento e testo delle sue pagine (pdf.js), condivisi da stress.py e ai_vera.py.
[sha, titolo, materia, pagine, scelta in [0,1)] → { voce, pagine, caratteri }; il testo resta in window._fonte, il titolo in window._argomento."""

FONTE = """async ([sha, titolo, materia, pagine, scelta]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  const b = new Uint8Array(await (await fetch('/__corpus/' + sha + '.pdf')).arrayBuffer());
  await PdfCache.conserva('locale-' + sha, b, 'v1');
  const lib = { id: 'cx-' + sha.slice(0, 8), type: 'libro', updatedAt: 0, nome: titolo, materia, fonte: 'auto', mappa: null, pdf: [{ nome: titolo + '.pdf', id: 'locale-' + sha, versione: 'v1', pagine }] };
  await Stato.salva(lib, true);
  const voci = await Biblioteca.estraiIndice(Stato.prendi(lib.id)), l = Stato.prendi(lib.id), tr = l.mappa && l.mappa.tratti[0], sc = tr ? tr.pdfDa - (+tr.stampDa || 1) : 0;
  // argomento scelto dal seme fra quelli con un intervallo credibile (2–15 pagine, in avanti)
  const buone = voci.map((v, i) => [i, v.pagina, i + 1 < voci.length ? voci[i + 1].pagina - 1 : v.pagina]).filter(x => x[2] - x[1] >= 1 && x[2] - x[1] <= 14);
  const [i, da, a] = buone[Math.floor(scelta * buone.length)];
  const testo = []; await TestoPdf.con(new Blob([await PdfCache.prendi('locale-' + sha, undefined, 'v1', true)]), async pdf => {
    for (let p = da + sc; p <= a + sc; p++) testo.push(await TestoPdf.pagina(pdf, p)); });
  window._fonte = testo.join('\\n\\n'); window._argomento = voci[i].capitolo;
  return { voce: i, pagine: a - da + 1, caratteri: window._fonte.length };
}"""
