"use strict";
const VoceStudio = (() => {
    const IT = new Set('il lo la gli le un una di da del della dei delle che non per con su nel nella è sono come quale quali quando dove perché anche più tra'.split(' '));
    const EN = new Set('the a an of to in on is are was were which what when where why how with for from by that this these those not and or be does do'.split(' '));
    function lingua(t, base = 'it', min = 1) {
        let i = 0, e = 0;
        for (const w of String(t || '').toLowerCase().replace(/^[a-h]: /, '').split(/[^a-zàèéìòù']+/)) {
            if (IT.has(w))
                i++;
            if (EN.has(w))
                e++;
        }
        return e > i && e >= min ? 'en' : i > e && i >= min ? 'it' : base;
    }
    function pulisci(s) {
        const d = document.createElement('div');
        d.innerHTML = String(s || '');
        return (d.textContent || '').replace(/\[\[[^\]]*\]\]/g, '').replace(/\$([^$]+)\$/g, '$1').replace(/[*_`#>|~]+/g, ' ')
            .replace(/\bpp?\.\s*(\d)/g, 'pagina $1').replace(/\s+/g, ' ').trim();
    }
    const disponibile = () => typeof speechSynthesis !== 'undefined' && typeof SpeechSynthesisUtterance !== 'undefined';
    function voce(l) {
        const v = speechSynthesis.getVoices().filter(x => x.lang.toLowerCase().startsWith(l));
        return v.find(x => x.localService) || v[0] || null;
    }
    let turno = 0;
    let tts = null, no = false, parla = false;
    const locale = () => !IN_ARTEFATTO && !!localStorage.getItem('imc-voce-locale');
    let ult = 'it';
    const c = typeof claudeRuntime == 'function' ? claudeRuntime() : null;
    let pronta;
    function avvia() { if (c)
        pronta ?? (pronta = c.use('tts').then(x => { if (x && typeof x.speak === 'function')
            tts = x; }, () => undefined)); }
    if (c && !locale())
        avvia();
    const ritmo = () => Number(localStorage.getItem('imc-voce-ritmo')) || 1;
    async function dici(frasi, suggerita) {
        const mio = ++turno;
        const qui = locale();
        if (qui) {
            try {
                await caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined');
            }
            catch {
                avviso('Voci offline assenti: riapri con la rete.');
                return;
            }
        }
        else
            avvia();
        if (!qui && pronta && !tts && !no)
            await Promise.race([pronta, new Promise(r => setTimeout(r, 2000))]);
        const claude = qui ? VociLocali : tts && !no ? tts : null;
        if (mio !== turno || !claude && !disponibile())
            return;
        if (!claude)
            speechSynthesis.cancel();
        void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('voc', document.querySelector('.qz-app') ? 'quiz' : document.querySelector('.carta') ? 'carte' : document.querySelector('.lz') ? 'lezione' : '', undefined, () => parla || disponibile() && speechSynthesis.speaking), () => undefined);
        const base = ult = lingua(frasi.map(f => typeof f === 'string' ? pulisci(f) : '').join(' '), suggerita || ult);
        const testi = frasi.map(f => typeof f === 'string' ? { t: pulisci(f), l: lingua(pulisci(f), base, 3) } : { t: base === 'en' && f.en || f.app, l: base }).filter(x => x.t);
        if (!testi.length)
            return;
        if (claude) {
            parla = true;
            const voice = localStorage.getItem('imc-voce-claude') || undefined;
            try {
                await claude.speak(testi.map(({ t, l }) => ({ text: t, language: l, rate: ritmo(), voice })));
            }
            catch (e) {
                if (e?.code === 'not_granted')
                    no = true;
            }
            finally {
                if (mio === turno)
                    parla = false;
            }
            return;
        }
        return new Promise(fine => {
            testi.forEach(({ t, l }, k) => {
                const v = voce(l), u = new SpeechSynthesisUtterance(t);
                u.lang = l === 'en' ? 'en-US' : 'it-IT';
                if (v)
                    u.voice = v;
                u.rate = ritmo();
                if (k === testi.length - 1) {
                    u.onend = () => fine();
                    u.onerror = () => fine();
                }
                if (mio === turno)
                    speechSynthesis.speak(u);
            });
        });
    }
    function ferma() { turno++; parla = false; if (typeof VociLocali !== 'undefined')
        VociLocali.stop(); if (tts)
        tts.stop(); if (disponibile())
        speechSynthesis.cancel(); }
    const LETTERE = 'ABCDEFGH';
    const domanda = (q, opzioni = []) => [q, ...opzioni.map((o, k) => LETTERE[k] + ': ' + pulisci(o) + '.')];
    function esito(ok, giusta, spieg = '') {
        const s = pulisci(spieg), prima = (s.match(/^.{20,}?[.!?](\s|$)/) || [s])[0].trim();
        return [{ app: ok == null ? '' : ok ? 'Giusto.' : 'Sbagliato.', en: ok ? 'Correct.' : ok === false ? 'Wrong.' : '' }, { app: 'La risposta è:', en: 'The answer is:' }, pulisci(giusta) + '.', prima];
    }
    return { disponibile, lingua, pulisci, dici, ferma, domanda, esito };
})();
