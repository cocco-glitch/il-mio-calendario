// 07-libropiano.ts — 25/12/2026 (casi 3 e 7, rilievi di D; chunk libro-piano.js, tetto 3 KB): «Libro e pagine» di un piano già creato.
// Da «Gestisci», dall'avviso «Il PDF è cambiato» e prima di una lezione su pagine da controllare. Le pagine sono quelle del PDF, come nel lettore; niente cambia da solo.
// Salvando, gli argomenti toccati o da controllare puntano al PDF di adesso (anche quelli nati dall'indice). Le lezioni già fatte non si toccano.
// Il piano può cambiare su un altro dispositivo mentre il foglio è aperto (rilievo di D): «Salva» riparte da quello di adesso e ci riporta solo ciò che è scritto qui. Test: test/libro_piano.py
const LibroPiano = (() => {
  type Riga = { u: UnitaAI; f: PdfLibro; da: HTMLInputElement; a: HTMLInputElement; era: string; via: boolean };
  /** `poi` = ciò che l'utente stava aprendo: si apre dopo «Salva», o subito con le pagine di adesso. */
  function apri(pid: string, poi?: () => void): void {
    let p!: PkPianoAI, U: UnitaAI[] = [], suoi = new Set<string | undefined>(), l0 = '', firme = new Map<string, string>();   // firma = da dove legge ogni argomento, nel piano da cui il foglio è partito
    const leggi = (): boolean => {
      const c = Stato.prendi<Rec & { contenuto?: PkPianoAI }>('pk-' + pid)?.contenuto; if (!c) return false;
      p = JSON.parse(JSON.stringify(c)); U = p.unita.concat(p.unitaFuori || []); const l = U.map(u => fonteUnita(p, u)?.l.id);
      suoi = new Set(l.filter(Boolean)); l0 = [...suoi][0] || ''; firme = new Map(U.map((u, i) => [u.uid, JSON.stringify([u.titolo, u.fileId, u.pagine, l[i]])])); return true;
    };
    if (!leggi()) return;
    const mat = p.vincoliAI.materiaCodice, val = (r: Riga) => r.da.value + '-' + r.a.value;
    const zona = h('div'), nota = h('p.tenue.piccolo'), male = h('p.piccolo.lp-male', { role: 'alert' }); let righe: Riga[] = [];
    const campo = () => { const s = campoLibro(() => libriScelta({ materia: mat }), l0, { etichetta: 'Libro del piano', materia: mat }); s.addEventListener('change', () => disegnaRighe()); return s; };
    let sel = campo(); const nuovo = () => sel.value !== l0;
    const disegnaRighe = () => {
      const l = Stato.prendi<LibroRec>(sel.value), q: PkPianoAI = nuovo() ? { ...p, vincoliAI: { ...p.vincoliAI, libro: idsLibro(sel.value) } } : p; male.textContent = '';
      righe = l ? U.flatMap(u => {
        const x = fonteUnita(q, u), qui = x && (!nuovo() || x.l.id === l.id), f = qui ? x.f : inFila(l).pdf.find(y => y.id); if (!f) return [];
        const da = qui ? x.da : u.pagine?.[0] ?? 1, a = qui ? x.a : u.pagine?.[1] ?? da, num = (n: number, t: string) => h('input.campo-num', { type: 'text', inputMode: 'numeric', value: String(n), 'aria-label': t + u.titolo }) as HTMLInputElement;
        return [{ u, f, da: num(da, 'Da pagina, '), a: num(a, 'A pagina, '), era: da + '-' + a, via: !qui || !!pdfCambiato(p, u) }]; }) : [];
      const cambi = l ? U.map(u => pdfCambiato(p, u)).find(Boolean) : undefined;
      nota.textContent = (cambi && cambi[0] && cambi[1] ? 'Il PDF è cambiato: ' + cambi[0] + ' pagine prima, ' + cambi[1] + ' ora. ' : '') + 'Le pagine sono quelle del PDF.';
      zona.replaceChildren(...righe.map(r => h('div.lp-riga', null, h('b', null, r.u.titolo), h('div', null, r.da, '–', r.a, h('span.tenue.piccolo', null, r.via ? 'da controllare' : ''),
        h('button.btn-testo', { type: 'button', 'aria-label': 'Vedi ' + r.u.titolo, onclick: () => void apriPdf(r.f.id!, +r.da.value || 1, r.f.nome) }, 'Vedi')))));
    };
    disegnaRighe();
    /** Il piano di adesso, con ciò che è scritto qui. `false` = non si salva: il piano non c'è più, o un argomento toccato qui è cambiato anche altrove (si vede com'è ora). */
    const riporta = (): boolean => {
      const scritte = righe.filter(r => r.era !== val(r)), prime = firme, scelto = nuovo(), l1 = l0;
      if (!leggi()) { male.textContent = 'Questo piano non c’è più: è stato eliminato da un altro dispositivo.'; return false; }
      if (!scelto && l0 !== l1) { const s = campo(); sel.replaceWith(s); sel = s; }
      disegnaRighe(); const no = new Map<string, string>(), cambiato = (u: UnitaAI) => { if (firme.get(u.uid) !== prime.get(u.uid)) no.set(u.uid, u.titolo); };
      if (nuovo()) U.forEach(cambiato);   // con un libro scelto qui si riscrivono tutti
      for (const r of scritte) { cambiato(r.u); const x = righe.find(y => y.u.uid === r.u.uid); if (x && !no.has(r.u.uid)) { x.da.value = r.da.value; x.a.value = r.a.value; } }
      if (no.size) male.textContent = 'Cambiato su un altro dispositivo: «' + [...no.values()].join('», «') + '». Ricontrolla, poi salva.';
      return !no.size;
    };
    const salva = (): boolean => {
      if (!riporta()) return false;
      if (!righe.length) { male.textContent = 'Scegli il libro.'; return false; }
      const no = righe.find(r => { const a = +r.da.value, b = +r.a.value; return !(Number.isInteger(a) && Number.isInteger(b) && a >= 1 && b >= a && b <= (r.f.pagine || Infinity)); });
      if (no) { male.textContent = 'Pagine da correggere: «' + no.u.titolo + '»' + (no.f.pagine ? ' (il PDF ha ' + no.f.pagine + ' pagine)' : '') + '.'; no.da.focus(); return false; }
      for (const r of righe) if (r.via || r.era !== val(r)) {
        const s = { fileId: r.f.id!, nomeFile: r.f.nome, pagine: [+r.da.value, +r.a.value] as [number, number] }; Object.assign(r.u, s);
        for (const g of p.giorni) for (const v of g.voci) if (v.uid === r.u.uid && v.sorgenteRef) v.sorgenteRef = { ...v.sorgenteRef, ...s };
      }
      if (suoi.size < 2 || nuovo()) p.vincoliAI.libro = idsLibro(sel.value); p.vincoliAI.viste = Date.now();
      PianiAI.salvaPiano(p); disegna(); poi?.(); return true;
    };
    const fg = foglio({ titolo: 'Libro e pagine', etichettaSalva: 'Salva', salva, corpo: h('div.modulo', null, h('label.lp-libro', null, 'Libro del piano', sel), nota,
      poi ? h('button.btn.neutro', { type: 'button', onclick: () => { fg.chiudi(); poi(); } }, 'Vai avanti con le pagine di adesso') : null, male, zona) });
  }
  return { apri };
})();
