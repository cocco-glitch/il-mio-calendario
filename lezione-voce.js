"use strict";
const LezioneVoce = (() => {
    const via = (s) => s.replace(/\s*\[pp?\.\s*[^\]]*\]/gi, '').trim();
    const paragrafi = (t) => t.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
    const ultimo = (d) => (d.esiti || []).slice(-1)[0];
    function aggancia(v, lz, vai) {
        const corpo = v.corpo, chiave = lz.fileId + ':' + lz.pagine[0] + '-' + lz.pagine[lz.pagine.length - 1];
        let on = false, fermo = false, parla = false, giro = 0, pos = -1, liv = '', tocco = Date.now(), timer = 0;
        const fatto = new Set(), attese = [];
        const sveglia = () => attese.splice(0).forEach(f => f());
        const mo = new MutationObserver(() => { if (lz.pos !== pos || lz.livello !== liv)
            riavvia();
        else
            sveglia(); });
        const segna = () => { tocco = Date.now(); };
        let fine = null;
        const stop = () => { if (typeof VoceStudio !== 'undefined')
            VoceStudio.ferma(); };
        const tasto = Ascolta.tasto(h('button.chip.piccolo', { type: 'button', 'data-az': 'ascolta', 'aria-pressed': 'false', 'aria-label': 'Ascolta la lezione', title: 'Leggi ad alta voce', 'data-ritmo-altrove': '1',
            onclick: () => accendi(Ascolta.cambia()) }, '🔊'));
        const pausa = h('button.chip.piccolo', { type: 'button', 'data-az': 'pausa', 'aria-pressed': 'false', onclick: () => {
                fermo = !fermo;
                pausa.setAttribute('aria-pressed', String(fermo));
                pausa.textContent = fermo ? 'Riprendi' : 'Pausa';
                riavvia();
            } }, 'Pausa');
        const rit = h('button.chip.piccolo', { type: 'button', 'data-az': 'ritmo', 'aria-label': 'Velocità della voce', onclick: () => Ascolta.metti() }, Ascolta.nomeRitmo());
        const suRitmo = () => { rit.textContent = Ascolta.nomeRitmo(); if (parla)
            riavvia(); };
        document.addEventListener('imc:ritmo', suRitmo);
        v.segnale.addEventListener('abort', () => document.removeEventListener('imc:ritmo', suRitmo));
        const scegli = h('button.chip.piccolo', { type: 'button', 'data-az': 'voce', onclick: Ascolta.scegli }, 'Voce');
        const slot = h('span.lz-voce-host', { 'aria-hidden': 'true' });
        const posto = (el) => { if (el || typeof VoceStudio !== 'undefined')
            void caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined').then(() => VoceStudio.posto(el), () => false); };
        const barra = h('div.lz-voce', { role: 'group', 'aria-label': 'Ascolto della lezione' }, h('span', null, 'Wind legge ad alta voce'), pausa, rit, scegli, slot);
        const metti = () => { if (!tasto.isConnected && !v.segnale.aborted)
            v.barra.append(tasto); };
        async function dici(frasi, g) {
            if (g !== giro)
                return false;
            parla = true;
            try {
                await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined');
                if (g !== giro)
                    return false;
                await VoceStudio.dici(frasi.map(f => typeof f === 'string' ? via(f) : f), VoceStudio.lingua(lz.schermate.map(s => s.concetto + ' ' + s.testo).join(' ')));
            }
            catch (_) { }
            finally {
                parla = false;
            }
            return g === giro;
        }
        const finche = (f, g) => new Promise(ok => { const prova = () => g !== giro ? ok(false) : f() ? ok(true) : attese.push(prova); prova(); });
        function evidenzia(el) {
            corpo.querySelectorAll('.lz-testo p.ora').forEach(p => p.classList.remove('ora'));
            if (el) {
                el.classList.add('ora');
                el.scrollIntoView?.({ block: 'nearest' });
            }
        }
        async function ciclo(g) {
            const i = lz.pos, sc = lz.schermate[i], N = lz.schermate.length, L = lz.livello;
            if (!sc || !await finche(() => sc.testo && sc.livello === L && corpo.querySelector('.lz-testo p:not(.scheletro)') && !corpo.querySelector('.lz-testo .scheletro'), g))
                return;
            if (!fatto.has('t' + i)) {
                if (!await dici([{ app: 'Concetto ' + (i + 1) + ' di ' + N + ': ' + sc.concetto + '.', en: 'Concept ' + (i + 1) + ' of ' + N + ': ' + sc.concetto + '.' }], g))
                    return;
                fatto.add('t' + i);
            }
            const ps = paragrafi(sc.testo);
            for (let k = 0; k < ps.length; k++) {
                if (fatto.has('p' + i + L + k))
                    continue;
                evidenzia(corpo.querySelectorAll('.lz-testo p')[k]);
                const ok = await dici([ps[k]], g);
                evidenzia();
                if (!ok)
                    return;
                fatto.add('p' + i + L + k);
            }
            if (!await finche(() => sc.domande.length && corpo.querySelector('.lz-dom .lz-q'), g))
                return;
            for (let j = 0; j < sc.domande.length; j++) {
                const d = sc.domande[j], box = () => corpo.querySelectorAll('.lz-dom .lz-q')[j];
                if (ultimo(d) !== undefined)
                    continue;
                box()?.scrollIntoView?.({ block: 'nearest' });
                if (d.perche) {
                    let sentita = false;
                    if (!box()?.querySelector('.lz-sentila'))
                        box()?.append(h('button.btn.neutro.lz-sentila', { type: 'button', onclick: () => { sentita = true; sveglia(); } }, 'Sentila'));
                    if (!await dici([d.q, { app: 'Pensa alla risposta, poi tocca «Sentila».', en: 'Think of the answer, then tap Sentila.' }], g))
                        return;
                    if (!await finche(() => sentita || ultimo(d) !== undefined, g))
                        return;
                    if (sentita && !await dici([{ app: 'La risposta attesa è:', en: 'The expected answer is:' }, d.giusta], g))
                        return;
                    continue;
                }
                const n0 = (d.esiti || []).length, risposta = () => (d.esiti || []).length > n0;
                fine = risposta;
                const letta = await dici(VoceStudio.domanda(d.q, d.opts), g);
                fine = null;
                if (!letta || !await finche(risposta, g))
                    return;
                if (!await dici(VoceStudio.esito(ultimo(d) === 1, d.giusta, via(d.spieg || '')), g))
                    return;
                if (ultimo(d) === 0 && !d.variante) {
                    const t = setTimeout(sveglia, 45000), t0 = Date.now();
                    const ok = await finche(() => d.ripara || Date.now() - t0 > 44000 || box()?.querySelector('.lz-ripara > .btn'), g);
                    clearTimeout(t);
                    if (!ok)
                        return;
                    if (d.ripara && !await dici([{ app: 'Wind lo rispiega:', en: 'Wind explains it again:' }, ...paragrafi(d.ripara)], g))
                        return;
                }
            }
            if (i < N - 1) {
                if (await dici([{ app: 'Prossimo concetto.', en: 'Next concept.' }], g) && lz.pos === i)
                    vai(1);
            }
            else
                await dici([{ app: 'Lezione finita: tocca «Fine» per salvare le risposte.', en: 'Lesson over: tap Fine to save your answers.' }], g);
        }
        function riavvia() {
            giro++;
            stop();
            evidenzia();
            pos = lz.pos;
            liv = lz.livello;
            if (on && !fermo)
                void ciclo(giro);
        }
        function accendi(si) {
            on = si;
            tasto.setAttribute('aria-pressed', String(si));
            tasto.classList.toggle('on', si);
            const el = corpo.querySelector('.lz');
            el?.classList.toggle('ascolto', si);
            Schermo.tieni('lezione-voce', si);
            if (si) {
                el?.prepend(barra);
                mo.observe(corpo, { childList: true, subtree: true });
                clearInterval(timer);
                timer = setInterval(() => {
                    if (fine && fine()) {
                        fine = null;
                        stop();
                    }
                    sveglia();
                }, 400);
                for (const t of ['pointerdown', 'keydown'])
                    document.addEventListener(t, segna, true);
                void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => {
                    Uso.a('lz', chiave, undefined, () => !on ? null : parla && Date.now() - tocco >= 180000 ? true : 'pausa');
                    Uso.a('voc', 'lezione', undefined, () => on ? parla : null);
                }, () => undefined);
                riavvia();
                posto(slot);
            }
            else {
                giro++;
                stop();
                evidenzia();
                barra.remove();
                mo.disconnect();
                clearInterval(timer);
                fermo = false;
                pausa.setAttribute('aria-pressed', 'false');
                pausa.textContent = 'Pausa';
                for (const t of ['pointerdown', 'keydown'])
                    document.removeEventListener(t, segna, true);
                corpo.querySelectorAll('.lz-sentila').forEach(x => x.remove());
                posto(null);
            }
        }
        v.segnale.addEventListener('abort', () => {
            if (on) {
                on = false;
                giro++;
                stop();
                posto(null);
                Schermo.tieni('lezione-voce', false);
                mo.disconnect();
                clearInterval(timer);
                for (const t of ['pointerdown', 'keydown'])
                    document.removeEventListener(t, segna, true);
            }
        });
        if (Ascolta.puo()) {
            metti();
            if (Ascolta.on())
                accendi(true);
        }
    }
    return { aggancia };
})();
