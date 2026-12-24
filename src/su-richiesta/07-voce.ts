// NB-3 (10/12/2026, Ondata 3b «Quaderno di studio»): «🔊 Ascolta», lettura ad alta voce di quiz e flashcard. 0 token, voce del sistema
// (Web Speech API, `speechSynthesis`, anche offline dove il sistema ha le voci). Chunk voce-studio.js, caricato solo quando si accende.
// Scelta dell'utente (10/12): niente copione AI a due voci. Ascoltare vale quanto leggere (g ≈ 0,07) [A]; aiuta la domanda in mezzo
// (test intercalati [B]): per questo la voce legge la domanda, aspetta la risposta toccata dallo studente e poi dice l'esito.
// Le risposte passano dal quiz e dalle carte di sempre (StatQ, FSRS): nessun lettore o archivio nuovo.
// Regola universale: la lingua della voce si sceglie dalle parole funzione dell'italiano e dell'inglese, per qualsiasi libro e materia.
// 17/12 (154, segnalazione dell'utente: titoli ed esercizi con una voce, la lettura con un'altra): una voce e una lingua per lettura.
// La lingua si decide sul contenuto della lettura (o dal suggerimento di chi chiama, come la lezione); una riga cambia lingua solo con
// almeno 3 parole funzione dell'altra; le frasi dell'app si dicono nella lingua della lettura ({app, en}). Nell'artefatto la voce di
// Claude scelta (imc-voce-claude) va su ogni riga; L2 (20/12): simboli a parole nella lingua della riga (Pronuncia.detto: «delta», «x al quadrato»). V1 (20/12, utente): tolte le voci offline eSpeak («quasi inquietanti»); nella PWA solo la voce del sistema. Test: nb3_ascolta.py, voce_unica.py.
const VoceStudio = (() => {
  const IT = new Set('il lo la gli le un una di da del della dei delle che non per con su nel nella è sono come quale quali quando dove perché anche più tra'.split(' '));
  const EN = new Set('the a an of to in on is are was were which what when where why how with for from by that this these those not and or be does do'.split(' '));
  /** 'it' o 'en' dalle parole funzione; senza parole funzione (una risposta corta, un'opzione) vale `base`, la lingua del contenuto intorno. */
  function lingua(t: string, base: 'it' | 'en' = 'it', min = 1): 'it' | 'en' {
    let i = 0, e = 0;
    for (const w of String(t || '').toLowerCase().replace(/^[a-h]: /, '').split(/[^a-zàèéìòù']+/)) { if (IT.has(w)) i++; if (EN.has(w)) e++; }   // «A: …» non è l'articolo inglese
    return e > i && e >= min ? 'en' : i > e && i >= min ? 'it' : base;
  }
  /** Una frase dell'app (esito, «La risposta è:»): fuori dal calcolo della lingua, detta nella lingua della lettura (`en` se inglese). */
  type Frase = string | { app: string; en?: string };
  /** Testo da dire: niente markup, rimandi [[…]], formule tra $…$ lette come sono, abbreviazioni di pagina sciolte. */
  function pulisci(s: string): string {
    const d = document.createElement('div'); d.innerHTML = String(s || '');
    return (d.textContent || '').replace(/\[\[[^\]]*\]\]/g, '').replace(/\$([^$]+)\$/g, '$1').replace(/[*`#]+|(?<![\p{L}\d])_+|_+(?![\p{L}\d])|^\s*>+/gmu, ' ')
      .replace(/\bpp?\.\s*(\d)/g, 'pagina $1').replace(/\s+/g, ' ').trim();
  }
  const disponibile = (): boolean => typeof speechSynthesis < 'u' && typeof SpeechSynthesisUtterance < 'u';
  let turno = 0;
  // 16/12: nell'artefatto la voce di Claude (capacità tts) per quiz, flashcard e lezione: un solo motore. claude.use() può metterci
  // decine di secondi la prima volta: ogni lettura la aspetta, poi usa la voce del sistema, ma non rinuncia per sempre. 23/12 (utente, iPad: icona
  // audio presente e lezione muta): 2 s erano pochi; scaduti, le righe passavano senza suono e accendere l'audio non le faceva ripartire. Ora 15 s.
  type Tts = { speak(r: { text: string; language?: string; rate?: number; voice?: string }[]): Promise<unknown>; stop(): void};
  let tts: Tts | null = null, no = false, parla = false;
  let ult: 'it' | 'en' = 'it';   // lingua dell'ultima lettura: una lettura di sole frasi dell'app resta nella stessa
  const c = typeof claudeRuntime == 'function' ? claudeRuntime() : null;   // nei test Node (vm) non c'è
  let pronta: Promise<void> | undefined;
  const avvia = () => { if (c) pronta ??= c.use('tts').then(x => { if (x && typeof (x as Tts).speak === 'function') tts = x as Tts; }, () => undefined); };
  avvia();
  /** Si aspetta una volta sola: scaduti i 15 s, le letture dopo vanno subito con la voce del sistema (prima 15 s a paragrafo). */
  let tardi = false; const arriva = () => tardi ? null : Promise.race([pronta, new Promise<void>(r => setTimeout(() => r(void (tardi = true)), 15e3))]);
  const locali = () => caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined').then(() => VociLocali, () => null);   // 155: la voce del sistema si sceglie lì
  /** 23/12 (utente, iPad: voce muta): il motivo si dice (VociLocali.guasto), prima l'app taceva. */
  const guasto = (e: { code?: string }) => void locali().then(v => v?.guasto(e));
  /** 24/12 (video dell'utente, iPhone: toccato il paragrafo 3, si sente il 3 e lo schermo segna il 4). In WebKit chi parla è un altro processo e la fine non dice di
   *  QUALE frase è (SpeechSynthesis::didFinishSpeaking): se dopo cancel() si parla subito, la fine dell'annullata arriva dopo e chiude quella nuova. Perciò dopo
   *  un'interruzione si aspetta `quiete`; se la fine falsa arriva lo stesso, la frase si ridice e da lì si aspetta di più. Test: voce_annullata.py. */
  let quiete = 250, zitta = -1e9;   // zitta: quando si è interrotta una lettura
  const ora = () => performance.now(), taci = () => { if (speechSynthesis.speaking) zitta = ora(); speechSynthesis.cancel(); };
  /** Dice le frasi in fila; la promessa si chiude a fine lettura (o subito se interrotta da una lettura nuova o da ferma()). `false` = non le ha dette nessuno. */
  async function dici(frasi: Frase[], suggerita?: 'it' | 'en', sistema?: boolean): Promise<unknown> {   // `sistema`: senza la voce di Claude
    const mio = ++turno;
    const vl = await locali();
    await Ascolta.pronuncia(); const vc = sistema ? null : await claude();
    if (mio !== turno || !vc && !disponibile()) return false;
    void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('voc', document.querySelector('.qz-app') ? 'quiz' : document.querySelector('.carta') ? 'carte' : document.querySelector('.lz') ? 'lezione' : '', undefined, () => parla || disponibile() && speechSynthesis.speaking), () => undefined);   // R6a
    const base = ult = lingua(frasi.map(f => typeof f === 'string' ? pulisci(f) : '').join(' '), suggerita || ult);
    const testi = frasi.map(f => typeof f === 'string' ? (p => (l => ({ t: Ascolta.detto(p, l), l }))(lingua(p, base, 3)))(pulisci(f)) : { t: base === 'en' && f.en || f.app, l: base }).filter(x => x.t); if (!testi[0]) return vc || taci();
    if (vc) {
      parla = true;
      const voice = localStorage.getItem('imc-voce-claude') || undefined;   // undefined: la voce scelta nelle impostazioni di Claude, per tutta la lettura
      try { await vc.speak(testi.map(({ t, l }) => ({ text: t, language: l, rate: Ascolta.ritmo(), voice }))); }
      catch (e) { if ((e as { code?: string })?.code === 'not_granted') no = true; else if (mio === turno) guasto(e as object); return false; }   // fermata: finisce qui; spenta dallo studente: d'ora in poi la voce del sistema
      finally { if (mio === turno) parla = false; }
      return;
    }
    return new Promise(fine => {
      let prove = 2;
      const via = () => { if (mio !== turno) return fine(false); const mia = prove, da = ora(); testi.forEach(({ t, l }, k) => {
        const v = vl?.sistema(l), u = new SpeechSynthesisUtterance(t); u.lang = v ? v.lang.replace('_', '-') : l === 'en' ? 'en-US' : 'it-IT'; if (v) u.voice = v; u.rate = Ascolta.ritmo();   // 21/12: lingua della voce (Daniel en-GB resta en-GB; Android dà it_IT). R3: una sola velocità per quiz, flashcard e lezione
        const chiudi = (x?: false) => {
          // subito dopo un'interruzione, più svelta di qualunque voce (8 ms a lettera): è la fine dell'altra. Questa intanto si sente, e cancel() da solo non la ferma: gliene serve una nuova da annullare
          if (mia !== prove) return; if (!k && mia && mio === turno && da - zitta < 2e3 && ora() - da < t.length * 8 / u.rate) {
            prove--; quiete = 600; setTimeout(() => { speechSynthesis.speak(new SpeechSynthesisUtterance(' ')); parti(); }); }   // fuori dall'evento: WebKit toglie la frase dalla coda solo dopo averlo mandato
          else if (k === testi.length - 1) fine(x); };
        u.onend = () => chiudi(); u.onerror = () => chiudi(false);
        speechSynthesis.speak(u);
      }); }, parti = () => { taci(); const ms = zitta + quiete - ora(); ms > 0 ? setTimeout(via, ms) : via(); };
      parti();
    });
  }
  /** L2 (20/12): la voce di Claude per il lettore della lezione (righe con id, pausa, velocità dal vivo, tasto audio dell'host);
   *  null nella PWA o se tarda più di 15 s (si riprova alla lettura dopo). */
  async function claude(): Promise<Tts | null> { avvia(); await arriva(); return no ? null : tts; }
  function ferma(): void { turno++; parla = false; tts?.stop(); if (disponibile()) taci(); }
  /** Domanda con le opzioni nell'ordine mostrato («A: …»), così si risponde toccando la lettera sentita. */
  const domanda = (q: string, opzioni: string[] = []): string[] => [q, ...opzioni.map((o, k) => 'ABCDEFGH'[k] + ': ' + pulisci(o) + '.')];
  /** Esito dopo la risposta: giusto o no, la risposta corretta, la prima frase della spiegazione (il resto si legge a schermo). */
  function esito(ok: boolean | null, giusta: string, spieg = ''): Frase[] {
    const s = pulisci(spieg), prima = (s.match(/^.{20,}?[.!?](\s|$)/) || [s])[0].trim();
    return [{ app: ok == null ? '' : ok ? 'Giusto.' : 'Sbagliato.', en: ok ? 'Correct.' : ok === false ? 'Wrong.' : '' }, { app: 'La risposta è:', en: 'The answer is:' }, pulisci(giusta) + '.', prima];
  }
  return { get pronta() { return pronta }, disponibile, lingua, pulisci, dici, ferma, domanda, esito, claude, guasto };
})();
