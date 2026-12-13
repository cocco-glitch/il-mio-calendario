// Notte 13→14/12/2026 (utente, assetto overnight) · PROTOTIPO dietro l'interruttore «Mascotte assistente (prova)»
// (Altro › Studio e AI › Claude). La mascotte «Bussola» (design/notte-1314/mascotte) diventa il centro operativo:
// un tasto in ogni schermata, anche nel lettore dei PDF; tocco = chat (scritta o a voce), tenuto premuto = scorciatoie.
// Cervello: la guida dell'app (Aiuti.ELENCO), le viste e le azioni dell'assistente di Oggi (AssistenteAI.esegui),
// più il contesto della schermata (pagina del PDF aperta, domanda del quiz o carta in corso) → quiz e flashcard sulla
// pagina, lezioni passo passo. Regola delle conferme: ciò che crea dati o spende token chiede un tocco; aprire no.
// Voce: microfono con il riconoscimento del browser (SpeechRecognition), risposte lette con le voci del sistema.
// Sostituisce il campo «Chiedi o aggiungi…» di Oggi finché l'interruttore è acceso. Nessun dato nuovo oltre a
// localStorage: imc-mascotte (acceso), imc-mascotte-voce (lettura ad alta voce, nome della voce).
const Mascotte = (() => {
  const K = 'imc-mascotte', KV = 'imc-mascotte-voce';
  const ls = (k: string) => { try { return localStorage.getItem(k) || ''; } catch (_) { return ''; } };
  const scrivi = (k: string, v: string) => { try { if (v) localStorage.setItem(k, v); else localStorage.removeItem(k); } catch (_) { /* privata */ } };
  type Faccia = 'neutra' | 'ascolto' | 'pensa' | 'felice' | 'confusa';
  /** Anello con stella a 4 punte e occhi a mezzaluna (concept dell'utente), resa «Carta»: colori dai token, niente bagliori. */
  const SVG = '<svg viewBox="0 0 64 64" aria-hidden="true" class="masc-svg"><circle class="m-anello" cx="32" cy="36" r="21"/><circle class="m-viso" cx="32" cy="36" r="14"/>'
    + '<path class="m-stella" d="M32 3l3.4 8.6L44 15l-8.6 3.4L32 27l-3.4-8.6L20 15l8.6-3.4z"/>'
    + '<path class="m-occhio" d="M24.5 36.5q3-4 6 0"/><path class="m-occhio" d="M33.5 36.5q3-4 6 0"/><path class="m-bocca" d="M28.5 42q3.5 2.6 7 0"/></svg>';
  const CSS = `.masc-tasto{position:fixed;right:16px;bottom:calc(var(--tab-h) + env(safe-area-inset-bottom) + 84px);z-index:6;width:56px;height:56px;padding:4px;border-radius:50%;background:var(--sup);box-shadow:var(--elev-3);border:1px solid var(--linea)}
dialog.visore .masc-tasto{bottom:calc(env(safe-area-inset-bottom) + 76px)}
.masc-svg{display:block;width:100%;height:100%}.masc-svg .m-anello{fill:var(--accento)}.masc-svg .m-viso{fill:var(--sup)}.masc-svg .m-stella{fill:var(--evid-segno,var(--evid));stroke:var(--testo);stroke-width:1.2}
.masc-svg .m-occhio,.masc-svg .m-bocca{fill:none;stroke:var(--testo);stroke-width:2.4;stroke-linecap:round}.masc-svg .m-bocca{opacity:0}
.masc.felice .m-bocca{opacity:1}.masc.confusa .m-occhio:first-of-type{transform:translateY(-2px)}.masc.pensa .m-occhio{transform:translateY(-1.5px)}
.masc.ascolto .m-anello{transform-origin:32px 36px;animation:masc-onda .24s var(--curva) 1}
.masc .m-occhio,.masc .m-bocca,.masc .m-anello{transition:transform .2s var(--curva),opacity .2s var(--curva)}
@keyframes masc-onda{from{transform:scale(1)}50%{transform:scale(1.05)}to{transform:scale(1)}}
@media (prefers-reduced-motion:reduce){.masc *{animation:none!important;transition:none!important}}
html.con-mascotte .rapido-box{display:none}
.masc-chat{display:flex;flex-direction:column;gap:10px;max-height:52dvh;overflow:auto;padding:2px 0 8px}
.masc-msg{max-width:88%;padding:10px 12px;border-radius:var(--r-m);line-height:1.45;white-space:pre-wrap}
.masc-msg.io{align-self:flex-end;background:var(--sup2)}.masc-msg.lei{align-self:flex-start;background:var(--sup);border:1px solid var(--linea)}
.masc-testa{display:flex;align-items:center;gap:10px}.masc-testa .masc{width:44px;height:44px;flex:none}
.masc-riga{display:flex;gap:8px;align-items:center}.masc-riga input{flex:1;min-width:0}
.masc-azione{border:1px solid var(--accento);border-radius:var(--r-m);padding:10px 12px;display:flex;flex-direction:column;gap:8px}
.masc-azione .bottoni{display:flex;gap:8px;flex-wrap:wrap}`;
  let vivo = false, faccia: Faccia = 'neutra';
  const tasti = new Set<HTMLElement>();
  function figura(f: Faccia = faccia): HTMLElement { const d = h('span.masc.' + f); d.innerHTML = SVG; return d; }   // SVG fisso, nessun dato dell'utente
  function umore(f: Faccia): void { faccia = f; document.querySelectorAll('.masc').forEach(m => { m.className = 'masc ' + f; }); }

  // ---------- contesto della schermata ----------
  type Contesto = { dove: string; pagina?: { libro: string; n: number; testo: string }; domanda?: string };
  async function contesto(): Promise<Contesto> {
    const c: Contesto = { dove: UI.scheda };
    const l = typeof Lettore !== 'undefined' ? Lettore.ora() : null;
    if (l && document.querySelector('dialog.visore[open]')) { try { c.pagina = { libro: l.libro, n: l.pagina(), testo: (await l.testo()).slice(0, 6000) }; c.dove = 'lettore PDF'; } catch (_) { /* chiuso nel frattempo */ } }
    const q = document.querySelector<HTMLElement>('.qz-carta'), k = document.querySelector<HTMLElement>('.carte-area');
    if (q) { c.domanda = (q.innerText || '').slice(0, 1500); c.dove = 'quiz'; } else if (k) { c.domanda = (k.innerText || '').slice(0, 800); c.dove = 'flashcard'; }
    return c;
  }
  /** La guida dell'app in una riga per voce: è il «cervello» che rende inutile il tutorial a tappe. */
  function guida(): string {
    if (typeof Aiuti === 'undefined') return '';
    return Aiuti.ELENCO.map(a => '- [' + a.dove.join('/') + '] ' + a.testo).join('\n');
  }
  const SISTEMA = 'Sei la mascotte «Bussola», assistente dell\'app di studio «Il mio calendario» (PWA in italiano: Oggi, Calendario, Studio con piani, quiz e flashcard, Biblioteca con i PDF, Appunti, Altro/impostazioni). '
    + 'Rispondi in italiano, breve e concreto (al massimo 4 frasi, salvo le lezioni). Rispondi SOLO con JSON {"risposta": testo, "azioni": [...]}. '
    + 'Azioni possibili: {"tipo":"apri","vista":"oggi|calendario|studio|piano|carte|errori|statistiche|esami|biblioteca|appunti|promemoria|impostazioni"}, '
    + '{"tipo":"cerca","testo":...}, {"tipo":"studia_ora"}, {"tipo":"evento","titolo","data":"YYYY-MM-DD","inizio":"HH:MM"?}, {"tipo":"promemoria","titolo","data"?,"ora"?}, '
    + '{"tipo":"quiz_pagina","n":numero di domande} (quiz sulla pagina del PDF aperta), {"tipo":"carte_pagina","n":numero} (flashcard sulla pagina aperta), {"tipo":"quiz","argomento"}. '
    + 'Se chiedono come si fa qualcosa nell\'app, rispondi usando la GUIDA qui sotto e, se serve, apri la vista giusta. '
    + 'LEZIONE PASSO PASSO: se lo studente la chiede durante un quiz o una flashcard, dai un passo alla volta (numerato, «Passo 1 di N»), non nominare mai l\'opzione giusta prima che abbia risposto; chiudi chiedendo se proseguire. '
    + 'Non inventare funzioni che la guida non nomina; se una cosa non si può fare dillo.';

  // ---------- chat ----------
  let lista: HTMLElement | null = null, campo: HTMLInputElement | null = null;
  const storia: { role: 'user' | 'assistant'; content: string }[] = [];
  function messaggio(chi: 'io' | 'lei', testo: string): HTMLElement {
    const m = h('div.masc-msg.' + chi, null, testo); lista?.append(m); lista?.scrollTo({ top: lista.scrollHeight }); return m;
  }
  function leggi(testo: string): void {
    if (!ls(KV) || typeof speechSynthesis === 'undefined') return;
    const u = new SpeechSynthesisUtterance(testo); u.lang = 'it-IT';
    const nome = ls(KV), v = speechSynthesis.getVoices().find(x => x.name === nome); if (v) u.voice = v;
    speechSynthesis.cancel(); speechSynthesis.speak(u);
  }
  type AzioneM = AzioneA | { tipo: 'quiz_pagina' | 'carte_pagina'; n?: number };
  /** Cosa basta sapere del riconoscimento vocale del browser (non tutti i browser lo hanno; i tipi DOM non lo descrivono). */
  type Riconoscitore = { lang: string; interimResults: boolean; start(): void; stop(): void; onresult: ((e: { results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }> }) => void) | null; onerror: (() => void) | null; onend: (() => void) | null };
  function descrivi(a: AzioneM): string {
    switch (a.tipo) {
      case 'quiz_pagina': return 'Creo ' + (a.n || 10) + ' domande sulla pagina che stai leggendo';
      case 'carte_pagina': return 'Creo ' + (a.n || 8) + ' flashcard sulla pagina che stai leggendo';
      default: try { return AssistenteAI.descrivi(a as AzioneA); } catch (_) { return a.tipo; }
    }
  }
  const CONFERMA = new Set(['quiz_pagina', 'carte_pagina', 'quiz', 'evento', 'promemoria', 'appunto']);
  /** Una scheda-azione: Avvia / Annulla. Ciò che crea dati o spende token parte solo da qui. */
  function proponi(a: AzioneM, ctx: Contesto): void {
    const box = h('div.masc-azione', null, h('b', null, descrivi(a)), h('span.tenue.piccolo', null, a.tipo.endsWith('_pagina') ? 'Fonte: ' + (ctx.pagina ? ctx.pagina.libro + ', p. ' + ctx.pagina.n : 'nessuna pagina aperta') + ' · usa la tua chiave AI' : 'Parte solo se confermi'));
    const fine = (t: string) => { box.querySelector('.bottoni')?.remove(); box.append(h('span.tenue.piccolo', null, t)); };
    box.append(h('div.bottoni', null,
      h('button.btn', { type: 'button', onclick: () => { fine('Avviato.'); void esegui(a, ctx); } }, 'Avvia'),
      h('button.btn-testo', { type: 'button', onclick: () => fine('Annullato.') }, 'Annulla')));
    lista?.append(box); lista?.scrollTo({ top: lista.scrollHeight });
  }
  async function esegui(a: AzioneM, ctx: Contesto): Promise<void> {
    if (a.tipo === 'quiz_pagina') {
      if (!ctx.pagina) { messaggio('lei', 'Apri prima una pagina nel lettore dei PDF.'); return; }
      void CreaQuiz.nuovo({ argomento: ctx.pagina.libro + ', pagina ' + ctx.pagina.n, testoIncollato: ctx.pagina.testo, nMcq: Math.max(1, Math.min(30, a.n || 10)), nFill: 0 });
      return;
    }
    if (a.tipo === 'carte_pagina') {
      if (!ctx.pagina) { messaggio('lei', 'Apri prima una pagina nel lettore dei PDF.'); return; }
      umore('pensa'); const att = messaggio('lei', 'Preparo le flashcard…');
      try {
        const r = await IA.chiedi([{ role: 'system', content: 'Crea flashcard di studio fedeli al testo, in italiano. Rispondi SOLO con JSON {"carte":[{"f":fronte (domanda breve),"r":retro (risposta breve)}]}.' },
          { role: 'user', content: 'Crea ' + Math.max(1, Math.min(30, a.n || 8)) + ' flashcard da questa pagina (' + ctx.pagina.libro + ', p. ' + ctx.pagina.n + '):\n\n' + ctx.pagina.testo }], 'genera');
        const carte = (((r.j && r.j.carte) || []) as { f?: unknown; r?: unknown }[]).filter(c => c && c.f && c.r).map(c => ({ f: String(c.f), r: String(c.r) }));
        if (!carte.length) throw Error('nessuna carta');
        const m = Carte.nuovoMazzo(ctx.pagina.libro + ' · p. ' + ctx.pagina.n), n = Carte.riempi(m.id, carte);
        att.textContent = 'Fatto: ' + n + ' flashcard nel mazzo «' + m.nome + '» (Studio › Flashcard).'; umore('felice');
      } catch (e) { att.textContent = 'Non sono riuscita a creare le flashcard: ' + (e instanceof Error ? e.message : e) + '.'; umore('confusa'); }
      return;
    }
    try { AssistenteAI.esegui(a as AzioneA); } catch (e) { messaggio('lei', 'Non riesco a farlo: ' + (e instanceof Error ? e.message : e)); }
  }
  /** Senza chiave: la guida in locale (parole in comune con le voci di ELENCO). */
  function rispostaLocale(f: string): string {
    const parole = norm(f).split(/\W+/).filter(p => p.length > 3);
    const migliore = typeof Aiuti === 'undefined' ? null : Aiuti.ELENCO.map(a => ({ a, s: parole.filter(p => norm(a.testo).includes(p)).length })).sort((x, y) => y.s - x.s)[0];
    return (migliore && migliore.s ? migliore.a.testo + '\n\n' : '') + 'Per tutto il resto mi serve una chiave AI: Altro › Studio e AI › Spiegazioni AI › Claude.';
  }
  async function invia(testo: string): Promise<void> {
    const f = testo.trim(); if (!f) return; messaggio('io', f); if (campo) campo.value = '';
    if (Assistente.eRapida(f)) {   // eventi e promemoria con data: come il campo di Oggi, subito e annullabili
      const r = interpreta(f)!, rec = creaDaRapido(r); umore('felice');
      messaggio('lei', 'Fatto: ' + descriviRapido(r) + '.'); avviso('Creato: ' + descriviRapido(r), 7000, undefined, [{ testo: 'Annulla', fn: () => { Stato.elimina(rec.id); avviso('Annullato.'); } }]); return;
    }
    if (!IA.unaChiave) { umore('confusa'); const t = rispostaLocale(f); messaggio('lei', t); leggi(t); return; }
    umore('pensa'); const att = messaggio('lei', '…');
    try {
      await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined');
      await caricaChunk('assistente.js', () => typeof AssistenteAI !== 'undefined');
      const ctx = await contesto();
      const extra = 'Oggi è ' + ymd(new Date()) + '. Schermata: ' + ctx.dove + '.' + (ctx.pagina ? '\nPAGINA APERTA (' + ctx.pagina.libro + ', p. ' + ctx.pagina.n + '):\n' + ctx.pagina.testo : '') + (ctx.domanda ? '\nIN CORSO (' + ctx.dove + '):\n' + ctx.domanda : '');
      storia.push({ role: 'user', content: f });
      // il system resta identico fra un messaggio e l'altro (cache dei prompt): schermata e pagina vanno nell'ultimo messaggio
      const turni = storia.slice(-8).map((m, i, a) => i === a.length - 1 ? { role: m.role, content: extra + '\n\nRICHIESTA: ' + m.content } : m);
      const r = await IA.chiedi([{ role: 'system', content: SISTEMA + '\n\nGUIDA DELL\'APP:\n' + guida() }, ...turni], 'veloce');
      const j = r.j || {}, risposta = String(j.risposta || j.testo || '').trim() || 'Fatto.';
      storia.push({ role: 'assistant', content: risposta });
      att.textContent = risposta; leggi(risposta); umore('felice');
      for (const a of (Array.isArray(j.azioni) ? j.azioni : []).slice(0, 3)) if (a && a.tipo) { if (CONFERMA.has(a.tipo)) proponi(a, ctx); else void esegui(a, ctx); }
    } catch (e) { att.textContent = 'Non riesco a rispondere: ' + (e instanceof Error ? e.message : e) + '.'; umore('confusa'); }
  }

  // ---------- microfono ----------
  let ascoltatore: Riconoscitore | null = null;
  function ascolta(): void {
    const w = window as unknown as Record<string, (new () => Riconoscitore) | undefined>, SR = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!SR) { avviso('Il microfono non è disponibile in questo browser: scrivi la domanda.'); campo?.focus(); return; }
    if (ascoltatore) { ascoltatore.stop(); return; }
    const r = new SR(); r.lang = 'it-IT'; r.interimResults = true; ascoltatore = r; umore('ascolto');
    let finale = '';
    r.onresult = e => { let t = ''; for (const x of Array.from(e.results)) { t += x[0].transcript; if (x.isFinal) finale = t; } if (campo) campo.value = t; umore('ascolto'); };
    r.onerror = () => { avviso('Non ti ho sentito: riprova o scrivi.'); };
    r.onend = () => { ascoltatore = null; umore('neutra'); const t = finale || (campo ? campo.value : ''); if (t.trim()) void invia(t); };
    try { r.start(); } catch (_) { ascoltatore = null; umore('neutra'); }
  }

  // ---------- foglio della chat ----------
  function apri(prima?: string, mic = false): void {
    lista = h('div.masc-chat', { role: 'log', 'aria-live': 'polite', 'aria-label': 'Conversazione con la mascotte' });
    campo = h('input', { type: 'text', placeholder: 'Scrivi qui…', 'aria-label': 'Messaggio per la mascotte', enterKeyHint: 'send',
      onkeydown: (e: KeyboardEvent) => { if (e.key === 'Enter') { e.preventDefault(); void invia(campo!.value); } } }) as HTMLInputElement;
    const voci = typeof speechSynthesis === 'undefined' ? [] : speechSynthesis.getVoices().filter(v => v.lang.toLowerCase().startsWith('it'));
    const voce = h('select', { 'aria-label': 'Voce della mascotte', onchange: (e: Event) => scrivi(KV, (e.target as HTMLSelectElement).value) },
      h('option', { value: '' }, 'Voce spenta'), ...voci.map(v => h('option', { value: v.name, selected: v.name === ls(KV) }, v.name)),
      voci.length ? null : h('option', { value: 'sistema', selected: ls(KV) === 'sistema' }, 'Voce del sistema'));
    const corpo = h('div.modulo', null,
      h('div.masc-testa', null, figura(), h('div.tenue.piccolo', null, IA.unaChiave ? 'Chiedimi come si usa l\'app, una lezione passo passo, un quiz o delle flashcard sulla pagina che leggi.' : 'Senza chiave AI ti aiuto con la guida dell\'app; per il resto serve la chiave Claude.')),
      lista,
      h('div.masc-riga', null, campo,
        h('button.btn-ico', { type: 'button', 'aria-label': 'Parla alla mascotte', onclick: ascolta }, icona('microfono', 20)),
        h('button.btn', { type: 'button', 'aria-label': 'Invia', onclick: () => void invia(campo!.value) }, 'Invia')),
      h('label.masc-riga.piccolo', null, 'Leggi le risposte', voce));
    for (const m of storia.slice(-6)) messaggio(m.role === 'user' ? 'io' : 'lei', m.content);
    if (!storia.length) messaggio('lei', 'Ciao! Sono Bussola. Cosa facciamo?');
    foglio({ titolo: 'Mascotte', corpo, etichettaSalva: 'Chiudi', senzaBozza: true, allaChiusura: () => { ascoltatore?.stop(); lista = null; campo = null; umore('neutra'); } });
    if (prima) void invia(prima); else if (mic) ascolta(); else setTimeout(() => campo?.focus(), 50);
  }
  /** Tenuto premuto (regola dei tasti multifunzione): scorciatoie a funzioni raggiungibili anche dalla chat. */
  function scorciatoie(): (VoceLungo | null)[] {
    const pag = typeof Lettore !== 'undefined' && Lettore.ora() && document.querySelector('dialog.visore[open]');
    return [
      { t: 'Scrivi', ic: 'matita', f: () => apri() },
      { t: 'Parla', ic: 'microfono', f: () => apri(undefined, true) },
      pag ? { t: 'Quiz su questa pagina', ic: 'quiz', f: () => apri('Fammi un quiz di 10 domande su questa pagina') } : null,
      pag ? { t: 'Flashcard da questa pagina', ic: 'carte', f: () => apri('Crea 8 flashcard da questa pagina') } : null,
      { t: 'Studia ora', ic: 'play', f: () => apriStudiaOra() },
      { t: 'Come si usa l\'app?', ic: 'salvagente', f: () => apri('Cosa posso fare in questa schermata?') },
    ];
  }
  function tasto(): HTMLElement {
    const b = h('button.masc-tasto', { type: 'button', 'aria-label': 'Mascotte assistente: tocca per chiedere, tieni premuto per le scorciatoie', onclick: () => apri() }, figura());
    lungo(b, scorciatoie, 'Mascotte'); tasti.add(b); return b;
  }
  /** Un tasto sul body e uno dentro ogni lettore aperto (il lettore è un dialog modale: sta sopra a tutto). */
  function aggancia(n: Node): void {
    if (n instanceof HTMLDialogElement && n.classList.contains('visore') && !n.querySelector('.masc-tasto')) n.append(tasto());
  }
  function accendi(): void {
    if (vivo) return; vivo = true;
    document.head.append(h('style', { 'data-mascotte': '' }, CSS));
    document.documentElement.classList.add('con-mascotte');
    document.body.append(tasto());
    document.querySelectorAll('dialog.visore').forEach(aggancia);
    new MutationObserver(r => r.forEach(m => m.addedNodes.forEach(aggancia))).observe(document.body, { childList: true });
    void caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined');
  }
  function spegni(): void {
    vivo = false; document.documentElement.classList.remove('con-mascotte');
    tasti.forEach(t => t.remove()); tasti.clear(); document.querySelector('style[data-mascotte]')?.remove();
  }
  /** Interruttore (Altro › Studio e AI › Claude). */
  function imposta(si: boolean): void { scrivi(K, si ? '1' : ''); if (si) accendi(); else spegni(); }
  if (ls(K)) accendi();
  return { imposta, apri, invia, get accesa() { return vivo; } };
})();
