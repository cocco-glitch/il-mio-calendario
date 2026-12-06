// 07-conservati.ts — redesign 27/11/2026: codice tolto dall'interfaccia ma conservato per riusarlo.
// tsc lo controlla come il resto (resta compilabile), ma build.mjs non lo mette in nessun file pubblicato:
// app.js resta più leggero (tetto 306 KB gzip). Per riusare una funzione: riportarla nel file d'origine indicato.

// da 07-extra.ts (blocco 4): il riquadro del timer con i pulsanti ▶ per ogni step di oggi
function widgetTimerAvvii(): HTMLElement {
  const g = oggi(), oggiMin = minutiStudio(g, g), sett = minutiStudio(lunedi(g), g);
  const st = Studio.vociDelGiorno(g).filter(x => !x.v.speciale);
  return scheda('Timer e tempo di studio',
    h('div.numeri', null, numero(durata(oggiMin), 'oggi'), numero(durata(sett), 'questa settimana')),
    h('div.chips', { style: { marginTop: '8px' } },
      st.map(x => h('button.chip', { style: { borderLeft: '4px solid ' + coloreChiave(x.v.k) }, onclick: () => Timer.avvia({ m: materiaDi(x.v.k), k: x.v.k, titolo: Studio.etichetta(x.v.k) }) }, '▶ ' + Studio.etichetta(x.v.k))),
      h('button.chip', { onclick: () => Timer.avvia({ titolo: 'Studio libero' }) }, '▶ Studio libero')),
    h('div.tenue.piccolo', null, 'Sessioni da ' + Timer.durate().studio + ' min + pausa ' + Timer.durate().pausa + ' (dal profilo di studio: Altro › Studio e AI).'));
}

// da 07-extra.ts (blocco 4): i riquadri «numero grande» degli esami e degli step in ritardo, in Oggi
function widgetEsami(): HTMLElement | null {
  const prossimi = Stato.tutti<Esame>('esame').filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1).slice(0, 2);
  if (!prossimi.length) return null;
  // v0.34: dati raccolti in tessere (giorni agli esami + step in ritardo)
  const apri = () => { UI.studioVista = 'esami'; UI.studioSub = null; vai('studio'); };
  const rit = Studio.pkPiani().length ? Studio.inRitardo().length : 0;
  return h('div.tessere', { 'aria-label': 'Prossimi esami' },
    prossimi.map((e, i) => { const d = giorniA(e.data); return lungo(h('button.tessera' + (i === 0 ? '.primo' : ''), { onclick: apri, title: e.nome + ' · ' + dataLunga(daYmd(e.data)) },
      h('span.tessera-num', null, h('span.conta', null, String(d)), h('small', null, d === 1 ? ' giorno' : ' giorni')),
      h('span.tessera-eti', null, e.nome.replace(/ semestre filtro$/i, '').replace(/^primo /i, '1° ').replace(/^secondo /i, '2° ').replace(/^terzo /i, '3° ')),
      h('span.tessera-sotto', null, fmt(daYmd(e.data), { weekday: 'short', day: 'numeric', month: 'short' }))), () => MenuLungo.esame(), e.nome); }),
    rit ? h('button.tessera.ritardo', { onclick: () => { UI.studioVista = 'piano'; vai('studio'); } },
      h('span.tessera-num', null, h('span.conta', null, String(rit))), h('span.tessera-eti', null, rit === 1 ? 'step indietro' : 'step indietro'), h('span.tessera-sotto', null, 'Vedi il piano')) : null);
}

// da 08-viste.ts (blocco 4): il banner «Modalità esame» in cima a Oggi
function bannerModoEsame(): HTMLElement | null {
  const n = modalitaEsame(); if (n === null) return null;
  return h('div.modo-esame', { role: 'status' }, '🎯 Modalità esame · ' + (n === 0 ? 'oggi' : n === 1 ? 'domani' : 'tra ' + n + ' giorni') + (n <= 3 ? ' · solo ripasso' : ''),
    h('button.btn-testo', { onclick: () => { const i = imp(); i.modoEsame = 'no'; Stato.salva(i); avviso('Modalità esame spenta: la riattivi da Altro › Aspetto.'); } }, 'Mostra tutto'));
}

// da 07-studiaora.ts (blocco 4): esame più vicino e stato del piano per la riga di «Adesso» (ora la riga è rigaEsami)
function prossimoEsame(): { nome: string; giorni: number; stato: string } | null {
  const e = esamiNoti().filter(x => giorniA(x.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1)[0];
  if (!e) return null;
  const r = Studio.pkPiani().length ? Studio.inRitardo().length : -1;
  return { nome: e.nome.replace(/ semestre filtro$/i, ''), giorni: giorniA(e.data), stato: r < 0 ? '' : r ? 'indietro di ' + r + ' step' : 'in pari ✓' };
}

// da 07-extra.ts: testo del conto alla rovescia (non più usato)
function testoCountdown(d: number): string { return d === 0 ? 'oggi!' : d === 1 ? 'domani' : d < 0 ? 'passato' : 'tra ' + d + ' giorni'; }

// da 03-modello.ts: scadenza di un promemoria come Date (non più usata)
function scadenzaTask(t: Task): Date | null { return t.scadenza ? daDt(t.scadenza) : null; }

// da 07-dominio.ts (04/12): «Crea piano dal libro» creava un CORSO con le sole pagine d'inizio; ora «Parto dall'indice del libro»
// apre PianiAI.apri(true) (piano vero, pagine da–a). PianoClassico (chunk piano-classico.js) tiene creaPiano/estraiCapitoli/distribuisci.
async function testoIndiceDaPdf(f: File): Promise<string> {
  const righe: string[] = [];
  await TestoPdf.con(f, async doc => {   // blocco 1: stesso raggruppamento per y di prima, ora con chiusura del documento
    for (let p = 1; p <= Math.min(doc.numPages, 12); p++) righe.push(...TestoPdf.righe(await TestoPdf.elementi(doc, p)));
  });
  return righe.join('\n');
}
const leggiImmagineIndice = (f: File) => new Promise<string>((ok, ko) => { const r = new FileReader(); r.onload = () => ok(String(r.result)); r.onerror = () => ko(new Error('immagine illeggibile')); r.readAsDataURL(f); });

function wizardPiano(nomeIniziale = ''): void {
  const nome = h('input', { type: 'text', placeholder: 'Es. Storia contemporanea, Diritto privato…', value: nomeIniziale }) as HTMLInputElement;
  const arch = selettore([['', '✨ Deduci dal nome'] as [string, string]].concat(Object.values(ARCHETIPI_DISCIPLINARI).map(a => [a.id, ICONE_ARCHETIPO[a.id] + ' ' + a.etichetta] as [string, string])), '');
  const esame = h('input', { type: 'date', value: ymd(piuGiorni(new Date(), 30)) }) as HTMLInputElement;
  const ore = h('input', { type: 'number', min: '0.5', max: '10', step: '0.5', value: '2', inputMode: 'decimal' }) as HTMLInputElement;
  const indice = h('textarea', { rows: 8, placeholder: 'Incolla l\'indice del libro, una riga per capitolo:\n1 Introduzione ..... 1\n2 La cellula ..... 15\n2.1 Membrane ..... 18' }) as HTMLTextAreaElement;
  const anteprima = h('div.tenue.piccolo');
  const aggiorna = () => { const c = PianoClassico.estraiCapitoli(indice.value); anteprima.textContent = c.length ? c.length + ' argomenti trovati · circa ' + c.reduce((s, x) => s + x.ore, 0) + ' h di studio' : 'Nessun capitolo riconosciuto per ora.'; };
  indice.addEventListener('input', aggiorna);
  // 03/12 (allineamento T4): prima strada l'indice già letto dal libro della Biblioteca; PDF, foto e incolla restano come ripiego
  const libri = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && (l.indice || []).length).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
  const dalLibro = (id: string) => { const l = libri.find(x => x.id === id); if (!l) return;
    indice.value = l.indice!.map(x => x.capitolo + (/^\d+$/.test(String(x.pagina)) ? ' ..... ' + x.pagina : '')).join('\n');
    if (!nome.value.trim()) nome.value = nomeMateria(l.materia) || l.nome; aggiorna(); };
  const libro = libri.length ? selettore([['', 'Nessuno'] as [string, string]].concat(libri.map(l => [l.id, l.nome] as [string, string])), libri[0].id, function () { dalLibro(this.value); }) : null;
  if (libro) dalLibro(libro.value);
  const daPdf = h('button.btn.neutro', { onclick: async () => {
    const fs = await scegliFileIndice('application/pdf'), parti: string[] = [];   // regola utente 27/11: l'indice sta su più file
    for (const f of fs) try { parti.push(await testoIndiceDaPdf(f)); } catch (e: any) { avviso('PDF «' + f.name + '»: ' + (e.message || e), 6000); }
    if (parti.length) { indice.value = parti.join('\n'); aggiorna(); }
  } }, '📄 Indice da PDF (anche più file)');
  const daFoto = Dominio.senzaAI() ? null : h('button.btn.neutro', { onclick: async () => {
    const fs = await scegliFileIndice('image/*'), parti: string[] = [];   // una foto per pagina dell'indice
    for (const [k, f] of fs.entries()) {
      avviso('Leggo la foto dell\'indice' + (fs.length > 1 ? ' ' + (k + 1) + ' di ' + fs.length : '') + '…');
      try { parti.push(await Spiega.vede('Trascrivi l\'indice del libro in questa foto: una riga per voce, nel formato «numero titolo pagina». Solo il testo, niente commenti.', await leggiImmagineIndice(f))); }
      catch (e: any) { avviso('Foto «' + f.name + '»: ' + (e.message || e), 6000); }
    }
    if (parti.length) { indice.value = parti.join('\n'); aggiorna(); }
  } }, '📷 Indice da foto (AI, anche più foto)');
  foglio({ titolo: 'Crea piano dal libro', etichettaSalva: 'Crea',
    corpo: h('div.modulo', null,
      h('div.gruppo', null, libro ? riga('Libro', libro) : null, riga('Materia', nome), riga('Tipo', arch), riga('Data esame', esame), riga('Ore al giorno', ore)),
      h('div.tenue.piccolo', null, libro ? 'Indice preso dal libro: correggilo qui sotto se serve.' : 'Nessun libro con l’indice letto: leggilo da PDF o foto, o incollalo.'),
      h('div.bottoni', null, daPdf, daFoto), indice, anteprima,
      h('div.tenue.piccolo', null, 'Gli argomenti vengono distribuiti fino al giorno prima dell\'esame (gli ultimi giorni restano per il ripasso), senza superare le ore al giorno né 4 argomenti al giorno.')),
    salva: () => {
      try {
        const r = PianoClassico.creaPiano({ nome: nome.value, testo: indice.value, esame: esame.value, oreGiorno: parseFloat(ore.value) || 2, archetipo: eArchetipo(arch.value) ? arch.value : undefined });
        avviso('🗓 Piano «' + r.pk.titolo + '» creato: ' + r.capitoli.length + ' argomenti fino al ' + dataLunga(daYmd(esame.value)) + '. ' + r.avvisi.join(' '), 8000);
      } catch (e: any) { avviso(String(e.message || e), 6000); return false; }
    } });
}

function scegliFileIndice(accetta: string): Promise<File[]> {   // copia di Dominio.scegliFile (locale a Dominio)
  return new Promise(ok => {
    const i = h('input', { type: 'file', multiple: true, accept: accetta, style: { display: 'none' } }) as HTMLInputElement;
    i.onchange = () => { ok(Array.from(i.files || []).sort((a, b) => a.name.localeCompare(b.name, 'it', { numeric: true }))); i.remove(); };
    document.body.appendChild(i); i.click();
  });
}
