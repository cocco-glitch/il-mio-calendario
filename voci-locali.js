"use strict";
const VociLocali = (() => {
    const chiave = 'imc-voce-locale', SIS = 'imc-voce-sistema';
    const ROBOT = /eloquence|espeak|voice\.(albert|badnews|bahh|bells|boing|bubbles|cellos|goodnews|hysterical|organ|princess|trinoids|whisper|deranged|zarvox|fred|junior|kathy|ralph)\b|^(eddy|flo|grandma|grandpa|nonna|nonno|jacques|reed|rocko|sandy|shelley)\b/i;
    const NOTE = 'federica emma alice paola luca ava zoe allison nicky samantha joelle evan nathan tom alex serena kate daniel jamie oliver stephanie karen lee matilda moira tessa'.split(' ');
    const robot = (v) => ROBOT.test(v.name + '|' + v.voiceURI);
    function punti(v) {
        const n = v.name.toLowerCase(), k = NOTE.indexOf(n.replace(/^microsoft /, '').split(/[ (-]/)[0]);
        return (robot(v) ? -99 : 0) + (v.localService ? 50 : 0) + (/natural|neural|premium|enhanced|migliorat|^google/.test(n) ? 20 : 0) + (k < 0 ? 0 : 20 - k / 2) + (v.default ? 1 : 0);
    }
    const voci = (l) => typeof speechSynthesis > 'u' ? [] :
        speechSynthesis.getVoices().filter(x => x.lang.toLowerCase().startsWith(l)).sort((a, b) => punti(b) - punti(a));
    function sistema(l) {
        const v = voci(l), s = localStorage.getItem(SIS);
        return v.find(x => x.voiceURI === s) || v[0] || null;
    }
    const profili = [['', 'Automatica'], ['f2', 'Alba'], ['f3', 'Iris'], ['f5', 'Luce'], ['m1', 'Bruno'], ['m3', 'Elio']];
    let worker, audio, turno = 0;
    let termina;
    function motore() {
        return worker ?? (worker = new Worker('voci/espeak-worker.js', { type: 'module' }));
    }
    async function prepara() {
        var _a;
        (_a = motore()).onerror ?? (_a.onerror = () => { worker?.terminate(); worker = undefined; });
        await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined');
    }
    function stop() {
        turno++;
        audio?.stop();
        audio = undefined;
        termina?.();
        termina = undefined;
    }
    async function speak(frasi) {
        stop();
        const id = turno, voce = localStorage.getItem(chiave), c = Tocco.contesto();
        try {
            if (!c || !voce || !profili.some(([v]) => v === voce))
                throw Error();
            if (c.state !== 'running')
                await new Promise((ok, ko) => {
                    const t = setTimeout(ko, 3000);
                    termina = () => { clearTimeout(t); ok(); };
                    c.resume().then(termina, ko);
                });
            if (turno !== id)
                return;
            const w = motore();
            for (const f of frasi) {
                let resto = f.text.trim();
                while (resto && id === turno) {
                    const spazio = resto.lastIndexOf(' ', 320);
                    const fine = resto.length <= 320 || spazio < 1 ? 320 : spazio;
                    const testo = resto.slice(0, fine);
                    resto = resto.slice(fine).trimStart();
                    await new Promise((ok, ko) => {
                        const timer = setTimeout(() => ko(Error()), 15000);
                        termina = () => { clearTimeout(timer); ok(); };
                        w.onerror = ko;
                        w.onmessage = ({ data }) => {
                            if (data.id !== id || turno !== id)
                                return;
                            clearTimeout(timer);
                            try {
                                if (data.errore)
                                    throw Error();
                                if (!data.pcm.length)
                                    return ok();
                                const buffer = c.createBuffer(1, data.pcm.length, data.hz);
                                buffer.getChannelData(0).set(Float32Array.from(data.pcm, x => x / 32768));
                                audio = c.createBufferSource();
                                audio.buffer = buffer;
                                audio.connect(c.destination);
                                audio.onended = () => { if (id === turno)
                                    audio = undefined; ok(); };
                                audio.start();
                            }
                            catch (e) {
                                ko(e);
                            }
                        };
                        w.postMessage({ id, voce, lingua: f.language || 'it', testo, ritmo: f.rate || 1 });
                    });
                }
            }
        }
        catch {
            if (id !== turno)
                return;
            stop();
            worker?.terminate();
            worker = undefined;
            avviso('Voce offline non disponibile. Riprova o scegli Automatica in Aspetto.');
        }
    }
    function apri() {
        const k = IN_ARTEFATTO ? 'imc-voce-claude' : chiave;
        const scelta = selettore(IN_ARTEFATTO ? [['', 'Automatica'], ['buttery', 'Velluto'], ['airy', 'Brezza'], ['glassy', 'Cristallo'], ['rounded', 'Ambra']] : [['', 'Automatica']], '', function () {
            ferma();
            const v = this.value, sis = v.startsWith('s:');
            if (sis)
                localStorage.setItem(SIS, v.slice(2));
            else
                localStorage.removeItem(SIS);
            if (v && !sis) {
                localStorage.setItem(k, v);
                if (!IN_ARTEFATTO)
                    void prepara().catch(() => avviso('Riprova con la rete attiva.'));
            }
            else
                localStorage.removeItem(k);
        });
        scelta.setAttribute('aria-label', 'Voce per Ascolta');
        const diagnosi = h('p.piccolo.tenue', null);
        function voceSistema() {
            if (IN_ARTEFATTO)
                return void (scelta.value = localStorage.getItem(k) || '');
            scelta.replaceChildren(scelta.options[0]);
            const buone = (l) => voci(l).filter(v => !robot(v)).slice(0, 8), it = buone('it'), en = buone('en');
            if (it.length + en.length)
                scelta.append(h('optgroup', { label: 'Voci del dispositivo' }, ...[...it, ...en].map(v => h('option', { value: 's:' + v.voiceURI }, v.name.replace(/^microsoft | online.*| - .*| \(.*/gi, '') + (it.includes(v) ? ' · italiano' : ' · inglese') + (v.localService ? '' : ' · in rete')))));
            scelta.append(h('optgroup', { label: 'eSpeak, sempre senza rete' }, ...profili.slice(1).map(([v, t]) => h('option', { value: v }, t))));
            const s = 's:' + localStorage.getItem(SIS);
            scelta.value = localStorage.getItem(k) || ([...scelta.options].some(o => o.value === s) ? s : '');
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
                try {
                    await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined');
                    await VoceStudio.dici(['Ciao, sono Wind. Quale argomento ripassiamo oggi?']);
                }
                catch { }
                if (inProva) {
                    inProva = false;
                    prova.textContent = 'Prova la voce';
                }
            } }, 'Prova la voce');
        function ferma() { if (typeof VoceStudio !== 'undefined')
            VoceStudio.ferma(); stop(); inProva = false; prova.textContent = 'Prova la voce'; }
        foglio({ titolo: 'Voce', senzaBozza: true, allaChiusura: ferma,
            corpo: h('div', null, riga('Ascolta', scelta), h('p.tenue', null, 'Una voce per quiz, flashcard e lezioni, uguale in ogni riga. La scelta resta su questo dispositivo.'), prova, h('p.piccolo.tenue', null, IN_ARTEFATTO ? 'Automatica è la voce scelta nelle impostazioni di Claude.'
                : 'Automatica sceglie la voce migliore del dispositivo per ogni lingua. Una voce scelta vale per la sua lingua.'), IN_ARTEFATTO ? null : diagnosi) });
    }
    return { speak, stop, apri, prepara, sistema };
})();
