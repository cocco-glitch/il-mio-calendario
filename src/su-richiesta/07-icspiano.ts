// =====================================================================
// 07-icspiano.ts — fusione F5c (intervento 13): blocchi del piano in un file .ics, pausa dai social e guida a Comandi.
// Chunk ics-piano.js, caricato dopo ics.js (usa icsTesta, icsPiega, icsData, icsEsc, esportaIcs) dal tasto «Esporta .ics».
// =====================================================================
/** Fusione F5c (intervento 13, A11 dell'altro artefatto): i soli blocchi del piano da oggi in un file .ics, dentro l'esportazione che c'era.
 *  Con orario: «STUDIO · …» (l'automazione di Comandi su iPhone li riconosce) e avviso 5 minuti prima; senza orario (né `gcalStudioOra`):
 *  evento di un giorno come lo specchio Google. UID stabile per piano e passo. «Solo le novità» ricorda per dispositivo cosa è già partito. */
interface BloccoIcs { chiave: string; firma: string; inizio: string; fine: string; tutto: boolean; titolo: string; note: string; }
const IcsPiano = (() => {
  const LSK = 'imc-ics-piano';
  const inviati = (): { at: string; firme: Record<string, string> } => { try { return JSON.parse(localStorage.getItem(LSK) || '') || { at: '', firme: {} }; } catch { return { at: '', firme: {} }; } };
  function blocchi(): BloccoIcs[] {
    const oggiK = ymd(new Date()), out: BloccoIcs[] = [], base = imp().gcalStudioOra || '', coda: Record<string, number> = {};
    for (const p of [...Studio.pianiAttivi(), ...Studio.pianiVirtuali()]) for (const g of p.giorni) for (const v of g.voci as VocePianoAI[]) {
      const data = Studio.dataVoce(v, g, p.id); if (!data || data < oggiK) continue;
      const dur = v.ora && v.min || 60, off = coda[data] || 0, ora = Studio.oraVoce(v, p.id) || (base ? hm(piuMinuti(daDt(data + 'T' + base), off)) : '');
      if (!v.ora && base) coda[data] = off + dur;   // senza orario, una dopo l'altra dall'ora scelta
      const nome = (p.modo === 'raffinamento' && !v.speciale ? 'Raffina ' : '') + Studio.nomeVoce(v), chiave = 'piano-' + p.id + '-' + v.k;
      const note = ((v.d || g.nota || '') + '\n\nDal piano «' + p.titolo + '» di Il mio calendario.').trim(), i = data + 'T' + ora;
      out.push(ora ? { chiave, firma: i + '|' + dur + '|' + nome, inizio: i, fine: dtStr(piuMinuti(daDt(i), dur)), tutto: false, titolo: 'STUDIO · ' + nome, note }
        : { chiave, firma: data + '|' + nome, inizio: data, fine: ymd(piuGiorni(daYmd(data), 1)), tutto: true, titolo: '📚 ' + nome, note });
    }
    return out.sort((a, b) => a.inizio.localeCompare(b.inizio));
  }
  function documento(bb: BloccoIcs[], avvisa = true): string {
    const L = icsTesta(), ora = new Date().toISOString().replace(/[-:]/g, '').slice(0, 15) + 'Z';
    for (const b of bb) {
      L.push('BEGIN:VEVENT', 'UID:' + b.chiave.replace(/[^A-Za-z0-9_-]/g, '-') + '@il-mio-calendario', 'DTSTAMP:' + ora, 'DTSTART' + icsData(b.inizio, b.tutto), 'DTEND' + icsData(b.fine, b.tutto),
        'SUMMARY:' + icsEsc(b.titolo), 'DESCRIPTION:' + icsEsc(b.note), b.tutto ? 'TRANSP:TRANSPARENT' : 'TRANSP:OPAQUE');
      if (avvisa && !b.tutto) L.push('BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + icsEsc(b.titolo), 'TRIGGER:-PT5M', 'END:VALARM');
      L.push('END:VEVENT');
    }
    return icsPiega(L);
  }
  const salvaFile = (nome: string, testo: string) => { const a = h('a', { href: URL.createObjectURL(new Blob([testo], { type: 'text/calendar' })), download: nome }) as HTMLAnchorElement; document.body.appendChild(a); a.click(); a.remove(); };
  function stato() {
    const tutti = blocchi(), inv = inviati();
    return { tutti, inv, novita: tutti.filter(b => inv.firme[b.chiave] !== b.firma), cambiati: tutti.filter(b => inv.firme[b.chiave] !== undefined && inv.firme[b.chiave] !== b.firma).length };
  }
  function manda(bb: BloccoIcs[], tutto: boolean): void {
    const st = stato(); if (!bb.length) { avviso('Nessun blocco da oggi in poi nei piani attivi.'); return; }
    salvaFile('Studio ' + ymd(new Date()) + '.ics', documento(bb));
    const firme = tutto ? {} : { ...st.inv.firme }; for (const b of bb) firme[b.chiave] = b.firma;
    try { localStorage.setItem(LSK, JSON.stringify({ at: new Date().toISOString(), firme })); } catch { /* memoria piena: alla prossima manda di nuovo tutto */ }
    avviso(plurale(bb.length, 'blocco', 'blocchi') + ' nel file. Aprilo sull\'iPhone, scegli il calendario e tocca «Aggiungi tutti».'
      + (tutto && st.inv.at ? ' Prima togli gli eventi STUDIO mandati l\'altra volta, o avrai doppioni.' : st.cambiati ? ' Togli dal calendario ' + (st.cambiati === 1 ? 'il blocco vecchio cambiato' : 'i ' + st.cambiati + ' blocchi vecchi cambiati') + '.' : ''), 10000);
  }
  function pausa(): void {
    void chiedi('Pausa dal blocco dei social', [{ testo: '15 minuti', valore: '15' }, { testo: '30 minuti', valore: '30' }, { testo: '60 minuti', valore: '60' }, { testo: 'Fino a stasera', valore: '0' }],
      'Crea un evento «PAUSA STUDIO»: finché dura, l\'automazione di Comandi lascia aperti i social.').then(v => {
      if (v === null) return;
      const a = new Date(), m = Number(v), b = m ? piuMinuti(a, m) : new Date(a.getFullYear(), a.getMonth(), a.getDate(), 23, 59);
      salvaFile('Pausa studio.ics', documento([{ chiave: 'pausa-' + Date.now(), firma: '', inizio: dtStr(a), fine: dtStr(b), tutto: false, titolo: 'PAUSA STUDIO', note: 'Pausa presa da Il mio calendario.' }], false));
      avviso('Aprilo e aggiungilo al calendario: fino alle ' + dtStr(b).slice(11) + ' i social restano aperti.', 7000);
    });
  }
  function guida(): void {
    foglio({ titolo: 'Blocco dei social su iPhone', corpo: h('div.modulo', null,
      h('p.tenue.piccolo', null, 'Una volta sola, circa 10 minuti. Conta solo che i blocchi si chiamino «STUDIO · …», come quelli del file.'),
      h('ol.guida', null, ['Comandi › Automazione › + › App. Scegli Instagram, TikTok, YouTube. Spunta «È aperta» ed «Esegui immediatamente», poi «Nuova automazione vuota».',
        'Aggiungi «Trova eventi di calendario» con Titolo contiene «PAUSA STUDIO», Data di inizio prima di Data corrente, Data di fine dopo Data corrente. Chiama il risultato «Pausa».',
        'Aggiungi «Se» › «Pausa» non ha alcun valore.',
        'Dentro il Se: «Trova eventi di calendario» con Titolo inizia con «STUDIO ·», Data di inizio prima di Data corrente, Data di fine dopo Data corrente.',
        'Sotto: «Se» › risultato ha un valore › «Vai alla schermata Home» e «Mostra notifica»: «Sei in un blocco di studio».',
        'Salva e prova: apri Instagram durante un blocco STUDIO, devi tornare alla Home.'].map(t => h('li', null, t))),
      h('p.tenue.piccolo', null, 'Con l\'iPhone in inglese: Shortcuts › Automation, «Find Calendar Events», «If», «Go to Home Screen». L\'automazione la spegni quando vuoi: protegge dal gesto automatico, non da una scelta presa a freddo.')) });
  }
  /** Il tasto «Esporta .ics» delle Impostazioni: una tendina con le scelte (regola del menu a tendina), il calendario intero resta la prima. */
  async function scegli(): Promise<void> {
    const st = stato(), n = st.novita.length;
    const v = await chiedi('Cosa esporto?', [{ testo: 'Tutto il calendario', valore: 'tutto' },
      { testo: 'Blocchi del piano da oggi (' + st.tutti.length + ')', valore: 'piano' },
      ...(st.inv.at && n ? [{ testo: 'Solo le novità del piano (' + n + ')', valore: 'novita' }] : []),
      { testo: 'Pausa dal blocco dei social', valore: 'pausa' }, { testo: 'Come bloccare i social durante i blocchi', valore: 'guida' }],
      'I blocchi del piano arrivano con un avviso 5 minuti prima' + (st.inv.at ? '. Ultimo invio da qui: ' + dataBreve(new Date(st.inv.at)) + '.' : '.'));
    if (v === 'tutto') salvaFile('il-mio-calendario-' + ymd(new Date()) + '.ics', esportaIcs());
    else if (v === 'piano') manda(st.tutti, true);
    else if (v === 'novita') manda(st.novita, false);
    else if (v === 'pausa') pausa();
    else if (v === 'guida') guida();
  }
  return { blocchi, documento, scegli };
})();
