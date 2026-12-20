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
        const qui = locale(), vl = await caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined').then(() => VociLocali, () => null);
        if (qui && !vl)
            return avviso('Voci offline assenti: riapri con la rete.');
        if (!qui)
            avvia();
        if (!qui && pronta && !tts && !no)
            await Promise.race([pronta, new Promise(r => setTimeout(r, 2000))]);
        const claude = qui ? vl : tts && !no ? tts : null;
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
                const v = vl?.sistema(l), u = new SpeechSynthesisUtterance(t);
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
    async function posto(el) {
        if (locale())
            return false;
        avvia();
        await pronta;
        return tts?.soundButton ? tts.soundButton(el).catch(() => false) : false;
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
    return { disponibile, lingua, pulisci, dici, ferma, domanda, esito, posto };
})();
