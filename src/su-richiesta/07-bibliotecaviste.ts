// 07-bibliotecaviste.ts — L-C (21/12/2026, utente via B: chunk biblioteca-viste.js, tetto 3 KB). Le due viste speciali della
// Biblioteca, caricate solo quando si scelgono dal menu «Vista»: «Lezioni» (le lezioni create in Claude e arrivate con la sync,
// nella PWA e nell'artefatto) e «Nel cestino» (uscito identico da biblioteca-pagina.js per stare sotto i tetti: regola della
// sottrazione). La PWA non crea lezioni da qui: una lezione con parti vuote dice «Da completare in Claude» (regola L-B).

type CtxViste = {
  btn: (t: string, fn: () => unknown, eti?: string) => HTMLElement; locale: (p: PdfLibro) => boolean; ridisegna: () => void;
  vecchi: () => LibroRec[]; conCestino: () => LibroRec[]; msg: (t: string) => void; libro: (l: LibroRec) => void; /** il menu «Vista» come titolo */ menu: () => HTMLElement;
  /** stato della pagina: `lez` = solo le lezioni di quel libro (dalla Panoramica), `cerca` = testo di «Cerca…» */ st: { lez: string; cerca: string };
};

const BibliotecaViste = (() => {
  /** Lezioni con almeno una schermata, le più recenti prima (stesso filtro del tasto «Riprendi la lezione» in Studia). */
  const lezioni = () => Stato.tutti<LezioneRec>('lezione').filter(x => !x.deleted && x.schermate?.length).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
  /** Pagine come le dice la lezione: numero stampato dalla mappa del libro se c'è, se no quello del PDF. */
  const et = (l: LibroRec | undefined, n: number) => String((l?.mappa?.tratti.length && typeof MappaPagine !== 'undefined' ? MappaPagine.aStampata(l.mappa, n) : null) ?? n);
  const apri = (z: LezioneRec, o: { inizio?: boolean; ascolta?: boolean } = {}, rid: () => void) => void caricaFontiStudio()
    .then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'))
    .then(() => Lezione.apri(z.fileId, z.pagine, { titolo: z.titolo, voce: z.voce, piano: z.piano, alChiudi: rid, ...o }), (e: unknown) => avviso(String((e as Error)?.message || e)));

  const norm = (s: string) => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  function vistaLezioni(c: CtxViste): HTMLElement {
    // 21/12 (allineamento L-C, ok utente): filtro sul libro dalla Panoramica e «Cerca…» su titolo, concetti e libro
    const solo = c.st.lez ? Stato.prendi<LibroRec>(c.st.lez) : undefined, parole = norm(c.st.cerca).split(/\s+/).filter(Boolean);
    const ls = lezioni().filter(z => (!c.st.lez || z.fileId === c.st.lez) && (!parole.length || (t => parole.every(w => t.includes(w)))(
      norm([z.titolo, Stato.prendi<LibroRec>(z.fileId)?.nome, ...z.schermate.map(s => s.concetto)].join(' ')))));
    // le pagine stampate vengono dalla mappa del libro (fonti-studio.js): se serve la si carica e si ridisegna
    if (typeof MappaPagine === 'undefined' && ls.some(z => Stato.prendi<LibroRec>(z.fileId)?.mappa?.tratti.length)) void caricaFontiStudio().then(c.ridisegna, () => undefined);
    const righe = ls.map(z => {
      const l = Stato.prendi<LibroRec>(z.fileId), a = z.pagine[0], b = z.pagine[z.pagine.length - 1];
      const n = z.schermate.length, i = Math.min(Math.max(z.pos || 0, 0), n - 1), manca = z.schermate.some(s => !s.testo);
      const sotto = [l?.nome || 'Libro non nella Biblioteca', a == null ? '' : (a === b ? 'p. ' + et(l, a) : 'pp. ' + et(l, a) + '–' + et(l, b)),
        'schermata ' + (i + 1) + ' di ' + n, new Date(z.updatedAt || 0).toLocaleDateString('it')].filter(Boolean).join(' · ');
      return h('div.bib-riga', null, lungo(h('button.bib-apri', { type: 'button', 'aria-label': 'Riprendi la lezione ' + z.titolo, onclick: () => apri(z, {}, c.ridisegna) },
        h('span.bib-testo', null, h('span.bib-tit', null, z.titolo), h('span.bib-sotto', null, z.schermate[i].concetto),
          h('span.bib-sotto', null, sotto), manca ? h('span.bib-sotto', null, 'Da completare in Claude') : null)),
        // ⭐ tasti multifunzione: scorciatoie; Riprendi è il tocco, le altre sono anche nel tasto della lezione in Studia e nel libro
        () => [{ t: 'Riprendi', ic: 'documento', f: () => apri(z, {}, c.ridisegna) }, { t: 'Dall\'inizio', ic: 'ripeti', f: () => apri(z, { inizio: true }, c.ridisegna) },
          { t: 'Ascolta', ic: 'altoparlante', f: () => apri(z, { ascolta: true }, c.ridisegna) }, l && !l.deleted ? { t: 'Apri il libro', ic: 'libri', f: () => c.libro(l) } : null], z.titolo));
    });
    return h('section.bib-centro', { 'aria-label': 'Lezioni' }, h('div.bib-intesta', null, h('h2', null, c.menu()), h('span.tenue.piccolo', null, ls.length + (ls.length === 1 ? ' lezione' : ' lezioni'))),
      c.st.lez ? h('p.tenue.piccolo', null, 'Solo «' + (solo?.nome || 'libro') + '» · ', h('button.btn-testo', { type: 'button', onclick: () => { c.st.lez = ''; c.ridisegna(); } }, 'Tutte le lezioni')) : null,
      ls.length ? h('div.bib-lista', null, righe) : h('div.vuoto', null, c.st.lez || parole.length ? 'Nessuna lezione trovata' + (c.st.lez ? ' in questo libro' : '') + (parole.length ? ' per «' + c.st.cerca + '»' : '') + '.' : 'Le lezioni si creano in Claude, dal libro: qui arrivano da sole.'));
  }

  function cestino(c: CtxViste): HTMLElement {
    const v = c.vecchi(), cl = c.conCestino(), btn = c.btn, locale = c.locale;
    const elimina = (l: LibroRec, p: PdfLibro) => BibliotecaUI.eliminaPerSempre(l, p, c.msg).then(() => c.ridisegna());
    return h('section.bib-centro', { 'aria-label': 'Nel cestino' }, h('div.bib-intesta', null, h('h2', null, c.menu())),
      h('p.tenue.piccolo', null, 'Ripristina rimette il file nel suo libro; «Elimina per sempre» è bloccato se serve a un passo, un piano o un quiz.'),
      !v.length && !cl.length ? h('div.vuoto', null, 'Il cestino è vuoto.') : null,
      v.map(l => h('div.bib-file', null, h('span.bib-testo', null, h('span.bib-tit', null, '📚 ' + l.nome), h('span.bib-sotto', null, 'Libro intero')),
        btn('Ripristina', async () => { const n = { ...l }; delete n.deleted; await Stato.salva(n); }, 'Ripristina il libro ' + l.nome))),
      cl.map(l => h('div.bib-gruppo-file', null, h('div.bib-intesta', null, h('b', null, l.nome),
        l.pdfCestino!.length > 1 ? btn('Ripristina tutto', async () => { let x = l; for (const p of l.pdfCestino!) x = BibliotecaUI.ripristinaPdf(x, p.id!); await Stato.salva(x); }, 'Ripristina tutto ' + l.nome) : null),
        l.pdfCestino!.map(p => h('div.bib-file', null, h('span.bib-testo', null, h('span.bib-tit', null, '📄 ' + p.nome), h('span.bib-sotto', null, 'Nel cestino dal ' + new Date(p.via).toLocaleDateString('it') + ' · ' + (locale(p) ? 'su questo dispositivo' : 'su Drive'))),
          btn('Ripristina', () => Stato.salva(BibliotecaUI.ripristinaPdf(l, p.id!)), 'Ripristina ' + p.nome),
          btn('Elimina per sempre', () => elimina(l, p), 'Elimina per sempre ' + p.nome))))));
  }

  return { lezioni, vistaLezioni, cestino };
})();
