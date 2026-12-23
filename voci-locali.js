"use strict";
const VociLocali = (() => {
    const SIS = 'imc-voce-sistema';
    const ROBOT = /eloquence|espeak|voice\.(albert|badnews|bahh|bells|boing|bubbles|cellos|goodnews|hysterical|organ|princess|trinoids|whisper|deranged|zarvox|fred|junior|kathy|ralph)\b|^(eddy|flo|grandma|grandpa|nonna|nonno|jacques|reed|rocko|sandy|shelley)\b/i;
    const NOTE = 'federica emma alice paola luca ava zoe allison nicky samantha joelle evan nathan tom alex serena kate daniel jamie oliver stephanie karen lee matilda moira tessa'.split(' ');
    const robot = (v) => ROBOT.test(v.name + '|' + v.voiceURI);
    function punti(v) {
        const n = v.name.toLowerCase(), x = (n + '|' + v.voiceURI).toLowerCase(), k = NOTE.indexOf(n.replace(/^microsoft /, '').split(/[ (-]/)[0]);
        return (robot(v) ? -999 : 0) + (/premium/.test(x) ? 400 : /enhanced|natural|neural|migliorat/.test(x) ? 300 : 0) + (k < 0 ? 0 : 100 - k)
            + (/compact|ttsbundle/.test(x) ? 20 : 0) + (/^(it-it|en-us|en-gb)$/.test(String(v.lang).toLowerCase().replace('_', '-')) ? 2 : 0) + (v.localService ? 500 : 0);
    }
    const voci = (l) => typeof speechSynthesis > 'u' ? [] :
        speechSynthesis.getVoices().filter(x => x.lang.toLowerCase().startsWith(l)).sort((a, b) => punti(b) - punti(a));
    function sistema(l) {
        const v = voci(l), s = localStorage.getItem(SIS);
        return v.find(x => x.voiceURI === s) || v[0] || null;
    }
    function apri() {
        const scelta = selettore(IN_ARTEFATTO ? [['', 'Automatica'], ['buttery', 'Velluto'], ['airy', 'Brezza'], ['glassy', 'Cristallo'], ['rounded', 'Ambra']] : [['', 'Automatica']], '', function () {
            ferma();
            const v = this.value;
            if (!IN_ARTEFATTO)
                v ? localStorage.setItem(SIS, v.slice(2)) : localStorage.removeItem(SIS);
            else
                v ? localStorage.setItem('imc-voce-claude', v) : localStorage.removeItem('imc-voce-claude');
        });
        scelta.setAttribute('aria-label', 'Voce per Ascolta');
        const diagnosi = h('p.piccolo.tenue', null);
        function voceSistema() {
            if (IN_ARTEFATTO)
                return void (scelta.value = localStorage.getItem('imc-voce-claude') || '');
            scelta.replaceChildren(scelta.options[0]);
            const buone = (l) => voci(l).filter(v => !robot(v)).slice(0, 8), it = buone('it'), en = buone('en');
            if (it.length + en.length)
                scelta.append(h('optgroup', { label: 'Voci del dispositivo' }, ...[...it, ...en].map(v => h('option', { value: 's:' + v.voiceURI }, v.name.replace(/^microsoft | online.*| - .*| \(.*/gi, '') + (it.includes(v) ? ' · italiano' : ' · inglese') + (v.localService ? '' : ' · in rete')))));
            const s = 's:' + localStorage.getItem(SIS);
            scelta.value = [...scelta.options].some(o => o.value === s) ? s : '';
            const r = [...voci('it'), ...voci('en')].filter(robot).length;
            diagnosi.textContent = `Voci del dispositivo: ${it.length} italiane, ${en.length} inglesi, ${r} robotiche escluse.`;
        }
        voceSistema();
        if (!IN_ARTEFATTO && typeof speechSynthesis < 'u')
            speechSynthesis.onvoiceschanged = voceSistema;
        if (IN_ARTEFATTO)
            void claudeRuntime()?.use('tts').then(t => { if (!t)
                scelta.querySelectorAll('option[value]:not([value=""])').forEach(o => o.remove()); }, () => undefined);
        let inProva = false;
        const prova = h('button.btn', { type: 'button', onclick: async () => {
                if (inProva)
                    return ferma();
                inProva = true;
                prova.textContent = 'Ferma';
                const en = /^en/i.test(voci('en').find(x => 's:' + x.voiceURI === scelta.value)?.lang || '');
                try {
                    await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined');
                    await VoceStudio.dici([en ? 'Hi, I am Wind. Which topic shall we review today?' : 'Ciao, sono Wind. Quale argomento ripassiamo oggi?'], en ? 'en' : 'it');
                }
                catch { }
                if (inProva) {
                    inProva = false;
                    prova.textContent = 'Prova la voce';
                }
            } }, 'Prova la voce');
        function ferma() { if (typeof VoceStudio !== 'undefined')
            VoceStudio.ferma(); inProva = false; prova.textContent = 'Prova la voce'; }
        foglio({ titolo: 'Voce', senzaBozza: true, allaChiusura: ferma,
            corpo: h('div', null, riga('Ascolta', scelta), h('p.tenue', null, 'Una voce per quiz, flashcard e lezioni, uguale in ogni riga. La scelta resta su questo dispositivo.'), prova, IN_ARTEFATTO ? h('p.piccolo.tenue', null, 'Automatica è la voce scelta nelle impostazioni di Claude.') : diagnosi, IN_ARTEFATTO ? null : h('button.btn-testo.voce-migliore', { type: 'button', onclick: () => conAiuti(() => Aiuti.uno('vocemigliore', true)) }, 'Come avere una voce migliore')) });
        if (!IN_ARTEFATTO && (!navigator.webdriver || window.__aiutiAuto))
            setTimeout(() => conAiuti(() => Aiuti.uno('vocemigliore'), true), 700);
    }
    function guasto(e) {
        const c = e?.code || 'sconosciuto';
        if (c !== 'stopped' && c !== 'not_granted')
            avviso('La voce di Claude ' + (c === 'rate_limited' ? 'è al limite: riprova più tardi.' : 'non risponde (' + c + '): riprova con un tocco.'), 8000);
    }
    return { guasto, apri, sistema };
})();
