// Voce per Ascolta: la tendina e la scelta della voce del sistema (PWA) o di Claude (artefatto).
// V1 (20/12, utente, prove sull'iPad): tolte le cinque voci offline eSpeak (Alba, Iris, Luce, Bruno, Elio: «quasi inquietanti»), il loro
// worker e public/voci (2,1 MB scaricati a ogni installazione). Restano la voce del sistema e, nell'artefatto, quella di Claude.
const VociLocali = (() => {
  const SIS = 'imc-voce-sistema';
  // 155 V0 (18/12): la voce del sistema si sceglie per qualità nota, non per ordine d'elenco (su iPad la prima era spesso una Eloquence).
  // Regola sulla piattaforma, non sui contenuti: fuori Eloquence, voci «effetti» di Apple ed eSpeak del sistema (Readium,
  // json/filters/novelty.json e veryLowQuality.json, anche coi nomi italiani). Le «effetti» e le vecchie MacinTalk si riconoscono
  // dall'identificativo (uguale in ogni lingua), le Eloquence anche dal nome.
  const ROBOT = /eloquence|espeak|voice\.(albert|badnews|bahh|bells|boing|bubbles|cellos|goodnews|hysterical|organ|princess|trinoids|whisper|deranged|zarvox|fred|junior|kathy|ralph)\b|^(eddy|flo|grandma|grandpa|nonna|nonno|jacques|reed|rocko|sandy|shelley)\b/i;
  const NOTE = 'federica emma alice paola luca ava zoe allison nicky samantha joelle evan nathan tom alex serena kate daniel jamie oliver stephanie karen lee matilda moira tessa'.split(' ');
  const robot = (v: SpeechSynthesisVoice): boolean => ROBOT.test(v.name + '|' + v.voiceURI);
  /** V1, regola C (SCOUT 2026-12-20 voci di D): su iOS la qualità sta nell'identificativo (voiceURI, com.apple.voice.premium|enhanced|
   *  compact.it-IT.Nome), non nel nome; WebKit dà localService e default veri a tutte. Ordine: premium > enhanced (o «natural», «neural»,
   *  «migliorata» nel nome) > voci note (Readium it.json, en.json) > compact > le altre; a parità la regione principale (it-IT, en-US, en-GB).
   *  Prima di tutto la voce del dispositivo (va senza rete: la PWA è la bacheca offline); su iOS lo sono tutte, quindi lì decide la qualità. */
  function punti(v: SpeechSynthesisVoice): number {
    const n = v.name.toLowerCase(), x = (n + '|' + v.voiceURI).toLowerCase(), k = NOTE.indexOf(n.replace(/^microsoft /, '').split(/[ (-]/)[0]);
    return (robot(v) ? -999 : 0) + (/premium/.test(x) ? 400 : /enhanced|natural|neural|migliorat/.test(x) ? 300 : 0) + (k < 0 ? 0 : 100 - k)
      + (/compact|ttsbundle/.test(x) ? 20 : 0) + (/^(it-it|en-us|en-gb)$/.test(String(v.lang).toLowerCase().replace('_', '-')) ? 2 : 0) + (v.localService ? 500 : 0);
  }
  /** Voci del sistema per una lingua, dalla migliore. */
  const voci = (l: 'it' | 'en'): SpeechSynthesisVoice[] => typeof speechSynthesis > 'u' ? [] :
    speechSynthesis.getVoices().filter(x => x.lang.toLowerCase().startsWith(l)).sort((a, b) => punti(b) - punti(a));
  /** La voce per una lettura: quella scelta nella tendina se è della lingua e c'è ancora, altrimenti la migliore (Automatica). */
  function sistema(l: 'it' | 'en'): SpeechSynthesisVoice | null {
    const v = voci(l), s = localStorage.getItem(SIS);
    return v.find(x => x.voiceURI === s) || v[0] || null;
  }
  /** 17/12 (154): la tendina «Voce» per Ascolta, una sola per PWA e artefatto, da Altro › Aspetto e dal 🔊 tenuto premuto (Ascolta.scegli).
   *  PWA: Automatica e le voci del dispositivo. Artefatto: Automatica (la voce scelta nelle impostazioni di Claude) + le 4
   *  voci di Claude (`tts`), con nomi italiani; se qui Claude non offre la sua voce resta solo Automatica. «Prova la voce» passa da
   *  VoceStudio.dici, la stessa strada di quiz, flashcard e lezione. */
  function apri(): void {
    let riparte: (() => void) | undefined;   // la lezione che leggeva: riparte alla chiusura del foglio, con la voce nuova
    const zitta = () => { riparte = typeof LezioneVoce !== 'undefined' && LezioneVoce.sospendi() || riparte; ferma(); };
    const scelta = selettore(IN_ARTEFATTO ? [['', 'Automatica'], ['buttery', 'Velluto'], ['airy', 'Brezza'], ['glassy', 'Cristallo'], ['rounded', 'Ambra']] : [['', 'Automatica']], '', function () {
      zitta();
      const v = this.value;
      if (!IN_ARTEFATTO) v ? localStorage.setItem(SIS, v.slice(2)) : localStorage.removeItem(SIS);
      else v ? localStorage.setItem('imc-voce-claude', v) : localStorage.removeItem('imc-voce-claude');
    });
    scelta.setAttribute('aria-label', 'Voce per Ascolta');
    // 155 V0: nella PWA una sola tendina con Automatica e le voci del dispositivo (IT poi EN, dalla migliore, senza le robotiche); sotto, quante voci il sistema dà a Safari (su iPad le «Migliorate» non arrivano: WebKit 290497). Chrome dà le voci
    // dopo: la tendina si ridisegna a «voiceschanged».
    const diagnosi = h('p.piccolo.tenue', null);
    function voceSistema(): void {
      if (IN_ARTEFATTO) return void (scelta.value = localStorage.getItem('imc-voce-claude') || '');
      scelta.replaceChildren(scelta.options[0]);
      const buone = (l: 'it' | 'en') => voci(l).filter(v => !robot(v)).slice(0, 8), it = buone('it'), en = buone('en');
      if (it.length + en.length) scelta.append(h('optgroup', { label: 'Voci del dispositivo' }, ...[...it, ...en].map(v =>
        h('option', { value: 's:' + v.voiceURI }, v.name.replace(/^microsoft | online.*| - .*| \(.*/gi, '') + (it.includes(v) ? ' · italiano' : ' · inglese') + (v.localService ? '' : ' · in rete')))));
      const s = 's:' + localStorage.getItem(SIS);
      scelta.value = [...scelta.options].some(o => o.value === s) ? s : '';
      const r = [...voci('it'), ...voci('en')].filter(robot).length;
      diagnosi.textContent = `Voci del dispositivo: ${it.length} italiane, ${en.length} inglesi, ${r} robotiche escluse.`;
    }
    voceSistema();
    if (!IN_ARTEFATTO && typeof speechSynthesis < 'u') speechSynthesis.onvoiceschanged = voceSistema;
    if (IN_ARTEFATTO) void claudeRuntime()?.use('tts').then(t => { if (!t) scelta.querySelectorAll('option[value]:not([value=""])').forEach(o => o.remove()); }, () => undefined);
    let inProva = false;
    const prova = h('button.btn', { type: 'button', onclick: async () => {
      if (inProva) return ferma();
      zitta(); inProva = true; prova.textContent = 'Ferma';
      // V1: la frase nella lingua della voce scelta (prima sempre in italiano: con Samantha o Daniel si sentiva Alice)
      const en = /^en/i.test(voci('en').find(x => 's:' + x.voiceURI === scelta.value)?.lang || '');
      try { await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); await VoceStudio.dici([en ? 'Hi, I am Wind. Which topic shall we review today?' : 'Ciao, sono Wind. Quale argomento ripassiamo oggi?'], en ? 'en' : 'it'); }
      catch { /* fermata o voce assente */ }
      if (inProva) { inProva = false; prova.textContent = 'Prova la voce'; }
    } }, 'Prova la voce') as HTMLButtonElement;
    function ferma(): void { if (typeof VoceStudio !== 'undefined') VoceStudio.ferma(); inProva = false; prova.textContent = 'Prova la voce'; }
    foglio({ titolo: 'Voce', senzaBozza: true, allaChiusura: () => { if (inProva) ferma(); riparte?.(); },
      corpo: h('div', null, riga('Ascolta', scelta),
        h('p.tenue', null, 'Una voce per quiz, flashcard e lezioni, uguale in ogni riga. La scelta resta su questo dispositivo.'),
        prova, IN_ARTEFATTO ? h('p.piccolo.tenue', null, 'Automatica è la voce scelta nelle impostazioni di Claude.') : diagnosi,
        // Tutorial voci (21/12, SCOUT 16 punto c): la voce Migliorata su iOS passa da «Leggi selezione», su Android dai dati vocali di Google; la riga su Automatica è nel tutorial
        IN_ARTEFATTO ? null : h('button.btn-testo.voce-migliore', { type: 'button', onclick: () => conAiuti(() => Aiuti.uno('vocemigliore', true)) }, 'Come avere una voce migliore')) });
    if (!IN_ARTEFATTO && (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('vocemigliore'), true), 700);
  }
  /** 23/12: la voce di Claude si è fermata per un guasto. «stopped» = fermata da chi ascolta, dalla pagina o con l'audio dell'app Claude spento: niente avviso. */
  function guasto(e: { code?: string }): void {
    const c = e?.code || 'sconosciuto';
    if (c !== 'stopped' && c !== 'not_granted') avviso('La voce di Claude ' + (c === 'rate_limited' ? 'è al limite: riprova più tardi.' : 'non risponde (' + c + '): riprova con un tocco.'), 8000);
  }
  return { guasto, apri, sistema };
})();
