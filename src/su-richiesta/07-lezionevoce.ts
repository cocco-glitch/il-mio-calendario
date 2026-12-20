// =====================================================================
// 07-lezionevoce.ts — R3 «Ascolta la lezione» (16/12/2026; scheda docs/scouting/2026-12-16-lezione-ascoltata.md, scelte dell'utente
// 1a solo tocco, 2b voce di Claude nell'artefatto, 3a spazio senza alzare tetti). Chunk lezione-voce.js, caricato con la lezione.
// L2 (20/12, lettore della lezione): per ogni concetto UNA lettura: titolo, paragrafi (righe con id «p<k>» e una pausa tra l'uno e
// l'altro, gapBeforeMs), poi «Ora le domande sullo schermo». Le domande, gli esiti e le rispiegazioni NON si leggono: si guardano e si
// toccano. Pausa e ripresa nella stessa frase (tts.pause/resume), velocità cambiata dal vivo (tts.setRate), barra a paragrafi che si
// riempie con onLine/onPosition, salto al paragrafo prima o dopo. Una riga conta come «letta» solo quando è finita davvero (inizia la
// riga dopo o la lettura si chiude): fermata a metà, si riprende da lì. Dove l'app Claude disegna il suo tasto audio (soundButton),
// il suono parte spento: si legge quando lo studente lo accende (onSound). Fuori dall'artefatto: voce del sistema, un paragrafo alla
// volta (pausa e velocità ripartono dall'inizio del paragrafo). Prove: ascoltare ≈ leggere (g = 0,07) [A]; voce e testo identici
// insieme non aiutano [A/B]: in ascolto a schermo c'è solo il paragrafo che si sente.
// Test: test/lezione_ascolta.py (voce del sistema), test/lezione_lettore.py (voce di Claude), test/tasto_audio_host.py
// =====================================================================
const LezioneVoce = (() => {
  type Riga = { text: string; id: string; language?: string; voice?: string; gapBeforeMs?: number };
  type Tts = { speak(r: Riga[], o?: { rate?: number }): Promise<unknown>; pause?(): Promise<void>; resume?(): Promise<void>; setRate?(r: number): Promise<void>;
    onLine?(f: (e: { id?: string }) => void): () => void; onPosition?(f: (e: { ms: number; id?: string }) => void): () => void;
    onSound?(f: (e: { drawn: boolean; on: boolean }) => void): () => void; soundButton?(el: Element | null): Promise<boolean> };
  /** Le citazioni «[p. N]» restano sullo schermo: a voce sarebbero rumore. */
  const via = (s: string) => s.replace(/\s*\[pp?\.\s*[^\]]*\]/gi, '').trim();
  const paragrafi = (t: string) => t.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
  const ritmo = () => Number(localStorage.getItem('imc-voce-ritmo')) || 1;

  /** Aggancia l'ascolto alla schermata della lezione: 🔊 nella barra; acceso, la barra con indietro, pausa, avanti e velocità. */
  function aggancia(v: Visore, lz: LezioneRec, _vai: (d: number) => void): void {
    const corpo = v.corpo, chiave = lz.fileId + ':' + lz.pagine[0] + '-' + lz.pagine[lz.pagine.length - 1];
    let on = false, fermo = false, parla = false, vivo = false, giro = 0, pos = -1, liv = '', tocco = Date.now();
    let tts: Tts | null = null, preso: Promise<void> | null = null, disegnato = false, suono = true, sentito = false;
    let righe: Riga[] = [], cur = -1, salto: number | null = null, pre = '', lingua: 'it' | 'en' = 'it';
    const fatto = new Set<string>(), attese: (() => void)[] = [], via0: (() => void)[] = [];
    const sveglia = () => attese.splice(0).forEach(f => f());
    const mo = new MutationObserver(() => { if (lz.pos !== pos || lz.livello !== liv) { cur = -1; riavvia(); } else sveglia(); });
    const segna = () => { tocco = Date.now(); };
    const stop = () => { if (typeof VoceStudio !== 'undefined') VoceStudio.ferma(); };

    const tasto = Ascolta.tasto(h('button.chip.piccolo', { type: 'button', 'data-az': 'ascolta', 'aria-pressed': 'false', 'aria-label': 'Ascolta la lezione', title: 'Leggi ad alta voce', 'data-ritmo-altrove': '1',
      onclick: () => accendi(Ascolta.cambia()) }, '🔊'));
    const pausa = h('button.chip.piccolo', { type: 'button', 'data-az': 'pausa', 'aria-pressed': 'false', onclick: () => {
      fermo = !fermo; scrivi();
      const f = tts && vivo ? (fermo ? tts.pause : tts.resume) : undefined;   // L2: la voce di Claude si ferma e riprende nella stessa frase
      if (f) void f.call(tts).catch(riavvia); else riavvia(); } }, 'Pausa');
    const scrivi = () => { pausa.setAttribute('aria-pressed', String(fermo)); pausa.textContent = fermo ? 'Riprendi' : 'Pausa'; };
    const salta = (d: number) => { if (!righe.length) return; const j = salto = Math.max(0, Math.min(righe.length - 1, Math.max(cur, 0) + d));
      righe.slice(j).forEach(r => fatto.delete(pre + r.id)); fermo = false; scrivi(); riavvia(); };   // da lì si rilegge: torna «da leggere»
    const ind = h('button.chip.piccolo', { type: 'button', 'data-az': 'indietro', 'aria-label': 'Paragrafo prima', onclick: () => salta(-1) }, icona('sx', 18));
    const ava = h('button.chip.piccolo', { type: 'button', 'data-az': 'avanti', 'aria-label': 'Paragrafo dopo', onclick: () => salta(1) }, icona('dx', 18));
    // 18/12: la velocità è una sola (Ascolta.metti), anche dal 🔊 tenuto premuto e da Altro › Aspetto; L2: dal vivo con setRate
    const rit = h('button.chip.piccolo', { type: 'button', 'data-az': 'ritmo', 'aria-label': 'Velocità della voce', onclick: () => Ascolta.metti() }, Ascolta.nomeRitmo());
    const suRitmo = () => { rit.textContent = Ascolta.nomeRitmo(); if (tts?.setRate && vivo) void tts.setRate(ritmo()).catch(() => undefined); else if (parla) riavvia(); };
    document.addEventListener('imc:ritmo', suRitmo); v.segnale.addEventListener('abort', () => document.removeEventListener('imc:ritmo', suRitmo));
    // L1 (20/12): lo spazio del tasto audio dell'host (app Claude): lì e non nell'angolo in basso, sopra i tasti di figure e visori
    const slot = h('span.lz-voce-host', { 'aria-hidden': 'true' });
    const traccia = h('div.lz-traccia', { 'aria-hidden': 'true' });   // L2: un tratto per paragrafo, pieno quando è stato detto
    const barra = h('div.lz-voce', { role: 'group', 'aria-label': 'Ascolto della lezione' }, h('span.lz-voce-nome', null, 'Wind legge ad alta voce'), ind, pausa, ava, rit, slot, traccia);
    const metti = () => { if (!tasto.isConnected && !v.segnale.aborted) v.barra.append(tasto); };

    /** Disegna la barra a paragrafi: pieni i detti, quello che si sente riempito per la parte `f` (0–1). */
    function disegna(f = 0): void {
      const ps = righe.filter(r => r.id[0] === 'p');
      if (traccia.childElementCount !== ps.length) traccia.replaceChildren(...ps.map(() => h('span', null, h('i'))));
      ps.forEach((r, k) => { const s = traccia.children[k] as HTMLElement, ora = righe[cur]?.id === r.id;
        s.classList.toggle('ora', ora); (s.firstChild as HTMLElement).style.transform = 'scaleX(' + (fatto.has(pre + r.id) ? 1 : ora ? f : 0) + ')'; });
    }
    function evidenzia(el?: Element | null): void {
      corpo.querySelectorAll('.lz-testo p.ora').forEach(p => p.classList.remove('ora'));
      if (el) { el.classList.add('ora'); el.scrollIntoView?.({ block: 'nearest' }); }
    }
    /** Inizia la riga `id`: la riga di prima è finita davvero (letta), si evidenzia il paragrafo che si sente. */
    function linea(id?: string): void {
      const j = righe.findIndex(r => r.id === id); if (j < 0) return;
      if (cur >= 0 && cur < j) for (let k = cur; k < j; k++) fatto.add(pre + righe[k].id);
      cur = j; evidenzia(id![0] === 'p' ? corpo.querySelectorAll('.lz-testo p')[+id!.slice(1)] : null); disegna();
    }
    /** La voce di Claude, presa una volta: righe, posizione e tasto audio dell'host (suono spento all'avvio dove c'è). */
    const prendi = () => preso ??= caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined').then(() => VoceStudio.claude()).then(async x => {
      const t = x as Tts | null; if (!t || v.segnale.aborted) { preso = null; return; }
      tts = t;
      via0.push(t.onLine?.(e => linea(e.id)) || (() => undefined),
        t.onPosition?.(e => { const r = righe[cur]; if (r && e.id === r.id) disegna(Math.min(0.95, e.ms * ritmo() / (r.text.length * 62))); }) || (() => undefined),
        t.onSound?.(e => { sentito = true; disegnato = e.drawn; const era = suono; suono = !e.drawn || e.on; if (suono && !era && on && !fermo && !vivo) riavvia(); }) || (() => undefined));
      if (on && await t.soundButton?.(slot).catch(() => false) && !sentito) { disegnato = true; suono = false; }
    }, () => { preso = null; });
    /** Legge le righe dalla `da`; `true` se sono state dette tutte (nessun cambio, pausa, salto o spegnimento nel frattempo). */
    async function leggi(da: number, g: number): Promise<boolean> {
      cur = da; disegna(); const rr = righe.slice(da), ult = pre + rr[rr.length - 1].id;
      if (tts) {
        if (disegnato && !suono) return false;   // L2: aspetta che lo studente accenda il suono dal tasto dell'host (onSound)
        vivo = parla = true;
        const voice = localStorage.getItem('imc-voce-claude') || undefined;
        try { await tts.speak(rr.map((r, j) => ({ ...r, text: Locale.parlabile(r.text, lingua), language: lingua, voice, gapBeforeMs: j ? 600 : undefined })), { rate: ritmo() }); }
        catch (e) { if ((e as { code?: string })?.code === 'not_granted') { tts = null; accendi(false); } return false; }
        finally { if (g === giro) vivo = parla = false; }
      } else {
        for (const r of rr) {
          if (g !== giro) return false; linea(r.id); parla = true;
          try { await VoceStudio.dici([r.text], lingua); } catch (_) { /* fermata: decide `giro` */ } finally { parla = false; }
        }
      }
      if (g !== giro) return false;
      fatto.add(ult); cur = -1; evidenzia(); disegna(); return true;
    }
    /** Aspetta che `f` sia vera (a ogni cambio della schermata); `false` se l'ascolto è ripartito. */
    const finche = (f: () => unknown, g: number) => new Promise<boolean>(ok => { const prova = () => g !== giro ? ok(false) : f() ? ok(true) : attese.push(prova); prova(); });

    /** Una schermata, una lettura: titolo, paragrafi, «Ora le domande sullo schermo». Riparte a ogni cambio (posizione, livello, pausa). */
    async function ciclo(g: number): Promise<void> {
      const i = lz.pos, sc = lz.schermate[i], N = lz.schermate.length, L = lz.livello;
      if (!sc || !await finche(() => sc.testo && sc.livello === L && corpo.querySelector('.lz-testo p:not(.scheletro)') && !corpo.querySelector('.lz-testo .scheletro'), g)) return;
      await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); await prendi(); if (g !== giro) return;
      lingua = VoceStudio.lingua(lz.schermate.map(s => s.concetto + ' ' + s.testo).join(' '));
      const en = lingua === 'en'; pre = i + L + ':';
      righe = [{ id: 't', text: (en ? 'Concept ' + (i + 1) + ' of ' : 'Concetto ' + (i + 1) + ' di ') + N + ': ' + sc.concetto + '.' },
        ...paragrafi(sc.testo).map((p, k) => ({ id: 'p' + k, text: via(p) })).filter(r => r.text),
        { id: 'q', text: en ? 'Now the questions on the screen.' : 'Ora le domande sullo schermo.' }];
      const da = salto ?? righe.findIndex(r => !fatto.has(pre + r.id)); salto = null;
      if (da < 0) { disegna(); return; }
      await leggi(da, g);
    }
    function riavvia(): void {
      giro++; stop(); vivo = parla = false; evidenzia(); pos = lz.pos; liv = lz.livello;
      if (on && !fermo) void ciclo(giro); else disegna();
    }
    function spegni(): void {
      giro++; stop(); tts?.soundButton?.(null).catch(() => false); mo.disconnect(); Schermo.tieni('lezione-voce', false);
      for (const t of ['pointerdown', 'keydown']) document.removeEventListener(t, segna, true);
    }
    function accendi(si: boolean): void {
      on = si; tasto.setAttribute('aria-pressed', String(si)); tasto.classList.toggle('on', si);
      const el = corpo.querySelector('.lz'); el?.classList.toggle('ascolto', si);
      if (si) {
        Schermo.tieni('lezione-voce', true);
        el?.prepend(barra); mo.observe(corpo, { childList: true, subtree: true });
        for (const t of ['pointerdown', 'keydown']) document.addEventListener(t, segna, true);
        // registro d'uso: la lezione conta mentre la voce parla solo dopo 3 min senza tocchi (prima conta già il tempo a schermo)
        void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => {
          Uso.a('lz', chiave, undefined, () => !on ? null : parla && Date.now() - tocco >= 180000 ? true : 'pausa');
          Uso.a('voc', 'lezione', undefined, () => on ? parla : null);
        }, () => undefined);
        if (tts) void tts.soundButton?.(slot).catch(() => false);
        riavvia();
      } else { spegni(); evidenzia(); barra.remove(); fermo = false; scrivi(); }
    }
    v.segnale.addEventListener('abort', () => { via0.splice(0).forEach(f => f()); if (on) { on = false; spegni(); } });
    if (Ascolta.puo()) { metti(); if (Ascolta.on()) accendi(true); }
  }
  return { aggancia };
})();
