"use strict";
const VociLocali = (() => {
    const chiave = 'imc-voce-locale';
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
                                const canale = buffer.getChannelData(0);
                                for (let i = 0; i < canale.length; i++)
                                    canale[i] = data.pcm[i] / 32768;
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
        const scelta = selettore(IN_ARTEFATTO ? [['', 'Automatica'], ['buttery', 'Velluto'], ['airy', 'Brezza'], ['glassy', 'Cristallo'], ['rounded', 'Ambra']] : profili, localStorage.getItem(k) || '', function () {
            ferma();
            if (this.value) {
                localStorage.setItem(k, this.value);
                if (!IN_ARTEFATTO)
                    void prepara().catch(() => avviso('Riprova con la rete attiva.'));
            }
            else
                localStorage.removeItem(k);
        });
        scelta.setAttribute('aria-label', 'Voce per Ascolta');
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
                : 'Automatica usa la voce del sistema. Le altre cinque funzionano senza rete con eSpeak NG.')) });
    }
    return { speak, stop, apri, prepara };
})();
