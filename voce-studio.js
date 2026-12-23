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
        return (d.textContent || '').replace(/\[\[[^\]]*\]\]/g, '').replace(/\$([^$]+)\$/g, '$1').replace(/[*`#]+|(?<![\p{L}\d])_+|_+(?![\p{L}\d])|^\s*>+/gmu, ' ')
            .replace(/\bpp?\.\s*(\d)/g, 'pagina $1').replace(/\s+/g, ' ').trim();
    }
    const disponibile = () => typeof speechSynthesis !== 'undefined' && typeof SpeechSynthesisUtterance !== 'undefined';
    let turno = 0;
    let tts = null, no = false, parla = false;
    let ult = 'it';
    const c = typeof claudeRuntime == 'function' ? claudeRuntime() : null;
    let pronta;
    const avvia = () => { if (c)
        pronta ?? (pronta = c.use('tts').then(x => { if (x && typeof x.speak === 'function')
            tts = x; }, () => undefined)); };
    avvia();
    let tardi = false;
    const arriva = () => tardi ? null : Promise.race([pronta, new Promise(r => setTimeout(() => r(void (tardi = true)), 15e3))]);
    const locali = () => caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined').then(() => VociLocali, () => null);
    const guasto = (e) => void locali().then(v => v?.guasto(e));
    async function dici(frasi, suggerita, sistema) {
        const mio = ++turno;
        const vl = await locali();
        await Ascolta.pronuncia();
        const vc = sistema ? null : await claude();
        if (mio !== turno || !vc && !disponibile())
            return false;
        if (!vc)
            speechSynthesis.cancel();
        void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('voc', document.querySelector('.qz-app') ? 'quiz' : document.querySelector('.carta') ? 'carte' : document.querySelector('.lz') ? 'lezione' : '', undefined, () => parla || disponibile() && speechSynthesis.speaking), () => undefined);
        const base = ult = lingua(frasi.map(f => typeof f === 'string' ? pulisci(f) : '').join(' '), suggerita || ult);
        const testi = frasi.map(f => typeof f === 'string' ? (p => (l => ({ t: Ascolta.detto(p, l), l }))(lingua(p, base, 3)))(pulisci(f)) : { t: base === 'en' && f.en || f.app, l: base }).filter(x => x.t);
        if (!testi.length)
            return;
        if (vc) {
            parla = true;
            const voice = localStorage.getItem('imc-voce-claude') || undefined;
            try {
                await vc.speak(testi.map(({ t, l }) => ({ text: t, language: l, rate: Ascolta.ritmo(), voice })));
            }
            catch (e) {
                if (e?.code === 'not_granted')
                    no = true;
                else if (mio === turno)
                    guasto(e);
                return false;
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
                u.lang = v ? v.lang.replace('_', '-') : l === 'en' ? 'en-US' : 'it-IT';
                if (v)
                    u.voice = v;
                u.rate = Ascolta.ritmo();
                if (k === testi.length - 1) {
                    u.onend = () => fine();
                    u.onerror = () => fine(false);
                }
                if (mio === turno)
                    speechSynthesis.speak(u);
            });
        });
    }
    async function claude() { avvia(); await arriva(); return no ? null : tts; }
    function ferma() { turno++; parla = false; if (tts)
        tts.stop(); if (disponibile())
        speechSynthesis.cancel(); }
    const LETTERE = 'ABCDEFGH';
    const domanda = (q, opzioni = []) => [q, ...opzioni.map((o, k) => LETTERE[k] + ': ' + pulisci(o) + '.')];
    function esito(ok, giusta, spieg = '') {
        const s = pulisci(spieg), prima = (s.match(/^.{20,}?[.!?](\s|$)/) || [s])[0].trim();
        return [{ app: ok == null ? '' : ok ? 'Giusto.' : 'Sbagliato.', en: ok ? 'Correct.' : ok === false ? 'Wrong.' : '' }, { app: 'La risposta è:', en: 'The answer is:' }, pulisci(giusta) + '.', prima];
    }
    return { get pronta() { return pronta; }, disponibile, lingua, pulisci, dici, ferma, domanda, esito, claude, guasto };
})();
