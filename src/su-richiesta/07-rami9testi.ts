// 07-rami9testi.ts — N59 (27/12/2026, scelte di B): le parole del layout nuovo. Chunk testi-rami.js, chiesto da rami.js. Se non arriva si leggono i testi di oggi, mai un vuoto.
// Qui stanno la tabella delle strade «Altro › …» (una sola), il nome dell'intensità al posto di «L2» e i suggerimenti delle schermate nuove. A interruttore spento non fa niente.
// Prova: test/testi_rami.py, che legge tutte le scritte del codice e fallisce se nasce una strada «Altro › …» senza la sua riga.
const TestiRami = (() => {
  const V = ' ?[›→] ?', SA = 'Altro' + V + 'Studio e AI', DB = 'Altro' + V + 'Dati e backup';
  /** Dalla più precisa alla più generale: vale la prima che trova la frase. */
  const STRADE: [RegExp, string][] = ([
    ['Nell’app: ' + DB + V + 'I miei dati,', 'Nell’app, in Dati e backup o Dati e copie:'],   // si legge in Claude ma parla dell'app installata, che può avere l'altro layout
    [SA + V + 'Spiegazioni AI(' + V + 'Claude)?', 'Impostazioni › AI'],
    ['(Modalità esame.*)' + SA, '$1Impostazioni › Studio'], ['(profilo di studio.*|modulo del piano.*)' + SA, '$1Impostazioni › Studio › Profilo'], ['(Carattere di Wind.*)' + SA, '$1Wind › Carattere'], ['(Data facoltativa.*)' + SA, '$1Impostazioni › Studio'],
    ['((?:Claude|Lo alzi|alzalo|permessi).*)' + SA, '$1Impostazioni › AI'],
    ['^Altro' + V + '(Aspetto|Calendario|Studio e AI|Dati e backup)(.* · )', 'Impostazioni › $1$2'],
    [DB + '(?=' + V + 'Copie)', 'Impostazioni › Dati e copie › Copie di sicurezza'],
    [DB + '(' + V + '(Google Drive|I miei dati))?', 'Impostazioni › Dati e copie'],
    ['Promemoria e Note sono in Altro e nei riquadri di Oggi', 'I promemoria sono in Calendario, «Da fare»; gli appunti in Studio, «Materiali»'],
  ] as [string, string][]).map(([a, b]) => [new RegExp(a, 's'), b]);
  const intensita = (n: string) => Pianificatore.configLivello(+n).nome;
  const RE = /Altro ?[›→]|in Altro e|De-load| L\d |torno al livello/;
  /** Il testo com'è nel layout nuovo; uguale se non c'è niente da cambiare. */
  function testo(t: string): string {
    if (!RE.test(t) || !vuoleRami()) return t;
    const s = STRADE.find(([r]) => r.test(t)); if (s) t = t.replace(s[0], s[1]);
    return t.replace(/^ L(\d) $/, (_, n) => ' ' + intensita(n) + ' ').replace(/(De-load fino.*)\(L(\d) → L(\d)\)/s, (_, a, x, y) => a + '(' + intensita(x) + ' → ' + intensita(y) + ')').replace(/torno al livello (\d)/, (_, n) => 'torno a «' + intensita(n) + '»');
  }
  function cambia(n: Node): void {
    if (!RE.test(n.nodeType === 3 ? n.nodeValue! : n.textContent!)) return;
    const w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT);
    for (let t = n.nodeType === 3 ? n : w.nextNode(); t; t = w.nextNode()) { const v = t.nodeValue!, x = testo(v); if (x !== v && !t.parentElement?.closest(ZONE_UTENTE)) t.nodeValue = x; }
  }
  // ---------- Suggerimenti ----------
  /** In fondo, i suggerimenti di oggi che ciascuno sostituisce (parlano di pulsanti che qui non ci sono): le novità che li citano mostrano il nuovo.
   *  `su`: solo nella prima schermata dell'area, dove in testata non c'è la freccia. */
  const su = '.testata:not(:has(.indietro)) ~ main ', S = (id: string, dove: string, sel: string, testo: string, ...al: string[]): Aiuto => ({ id: 'rm-' + id, dove: [dove as Scheda], sel, testo, al });
  const NUOVI: Aiuto[] = [
    S('adesso', 'oggi', su + '.rm-b.capo', 'La prima cosa da fare, nell’ordine del piano. Tocca «Inizia»: si apre e parte il tempo.', 'adesso'),
    S('oggi', 'oggi', su + '.rm-b.sx', 'Tocca per vedere la giornata. Il cerchio diventa verde con la spunta quando hai finito tutto.', 'oggipiega', 'agendaoggi'),
    S('ing', 'oggi', '.rm-ing', 'Qui ci sono le impostazioni. Tieni premuto per rivedere i suggerimenti di una schermata.'),
    S('giorni', 'studio', su + '.rm-str [aria-pressed=true]', 'Un cerchio per giorno. Toccane uno per vedere le sue attività; scorri di lato per gli altri.'),
    S('attivita', 'studio', su + '.rm-b .rm-apri.ha-lungo', 'Tocca per vedere i suoi livelli, da L1 a L4, coi materiali di ognuno. Il cerchietto a destra la segna come fatta.', 'studionuova'),
    S('prepara', 'studio', su + '.rm-rg.pre', 'Crea quiz e flashcard per gli argomenti di oggi che non li hanno ancora.'),
    S('piano', 'studio', su + '.rm-pn', 'Da qui scendi: piano, materie, argomenti. La freccia in alto torna indietro di un passo.', 'step', 'studiotre'),
    S('mese', 'cal', '.rm-q:not(.fuori)', 'Il cerchio è lo studio, i puntini sono gli impegni. Tocca un giorno per aprirlo, tieni premuto per aggiungere qualcosa.', 'lungomese'),
    S('ore', 'cal', '[data-v="ore"]', 'La giornata con gli orari: lì un impegno si sposta trascinandolo.'),
    S('fare', 'cal', '.rm-ca .segmenti button:last-child', 'I promemoria: scaduti, di oggi, prossimi e senza data.'),
    S('libro', 'biblioteca', '[data-ogg]:not([data-v^="c|"])', 'Tocca un libro: si apre sul posto, con «Leggi», argomenti e file. Tieni premuto per spostarlo o eliminarlo.', 'bibviste'),
    S('cartella', 'biblioteca', '[data-v^="c|"]', 'Tocca per entrare. Per spostare un libro, tienilo premuto e trascinalo su una cartella.'),
    S('campo', 'wind', 'main input[aria-label="Messaggio per la mascotte"]', 'Chiedi, o scrivi un impegno come lo diresti: «dentista martedì alle 16».'),
  ];
  const VIA = NUOVI.flatMap(a => a.al!);
  /** Ciò che un suggerimento uscito da sé non copre mai: gli avvisi e il comando principale di un libro aperto. Un avviso nuovo va qui e nella tabella di 26-avvisi.md (avvisi_rami V12). */
  const LIBERI = 'main :is(.rm-drive, .rm-avv, .primi-passi, [data-sostituite], [data-v="vecchio"], .rm-pan > .bib-scheda, .bib-lista > [role="status"], .bib-lista > .bib-dubbio, .rm-pan > .btn, .rm-cp > .btn), #timer-barra, #pillole > *';
  /** Se ne copre uno aspetta: si toglie prima di vedersi, non conta come letto e il disegno dopo ci riprova. Quello chiesto con «?» resta. */
  function scansa(): void {
    const f = document.querySelector('.aiuto[data-solo]'), a = f?.getBoundingClientRect();
    if (a && [...document.querySelectorAll(LIBERI)].some(e => { const b = e.getBoundingClientRect(); return b.height && b.left < a.right && a.left < b.right && b.top < a.bottom && a.top < b.bottom; })) f!.remove();
  }
  let ultima = '';
  let occhio: MutationObserver | null = null;
  /** Dal primo disegno: ciò che è già a schermo, poi ogni testo che arriva. */
  function guarda(): void {
    if (occhio) return; cambia(document.body);
    occhio = new MutationObserver(l => { if (vuoleRami()) for (const m of l) if (m.type === 'characterData') cambia(m.target); else m.addedNodes.forEach(cambia); scansa(); }); occhio.observe(document.body, { childList: true, subtree: true, characterData: true });
  }
  return {
    testo, STRADE,
    /** L'elenco dei suggerimenti da usare adesso: quello di oggi a interruttore spento. */
    voci: (l: Aiuto[]): Aiuto[] => !vuoleRami() ? l : [...NUOVI, ...l.filter(a => !VIA.includes(a.id)).map(a => ({ ...a, testo: testo(a.testo) }))],
    /** Il fumetto del primo uso: uno solo per schermata, per sempre (B, 27/12). Vero = già dato, o la schermata sta ancora arrivando: se no in Home sceglierebbe l'ingranaggio, l'unico già a posto. O c'è l'avviso di accesso a Drive, che il fumetto coprirebbe: aspetta che se ne vada. */
    dato: (s: Scheda, visti: string[]) => vuoleRami() && (queueMicrotask(() => { document.querySelector('.aiuto')?.setAttribute('data-solo', ''); scansa(); }), !document.querySelector('main .rm') || !!document.querySelector('.rm-drive') || NUOVI.some(a => a.dove.includes(s) && visti.includes(a.id))),
    /** Dopo il disegno: Home e Studio li chiede già l'app (09-main.ts), qui le altre aree. */
    dopo(): void {
      guarda(); const s = UI.scheda, nuova = s !== ultima; ultima = s;
      if (s !== 'oggi' && s !== 'studio' && (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.dopo(s, nuova), true), 400);
    },
  };
})();
