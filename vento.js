"use strict";
const Vento = (() => {
    function lega(b) {
        b.setAttribute('aria-description', 'Doppio tocco o V per il volo. Trascina, lancia o usa le frecce.');
        const chiave = b.closest('.visore') ? 'imc-wind-lettore' : 'imc-wind';
        const figura = b.querySelector('.masc'), anello = b.querySelector('.m-anello');
        const limita = (n) => Math.max(0, Math.min(1, n));
        const sposta = (x, y) => {
            b.style.left = 'calc(8px + ' + x + ' * (100% - 68px))';
            b.style.top = 'calc(8px + env(safe-area-inset-top) + ' + y + ' * (100% - 68px - env(safe-area-inset-top) - env(safe-area-inset-bottom)))';
            b.style.bottom = b.style.right = 'auto';
        };
        try {
            const [x, y] = JSON.parse(localStorage.getItem(chiave) || '[]');
            if (Number.isFinite(x) && Number.isFinite(y))
                sposta(limita(x), limita(y));
        }
        catch (_) { }
        let pos = [];
        function piazza(x, y, salva = false) {
            const css = getComputedStyle(document.documentElement);
            const alto = parseFloat(css.getPropertyValue('--wind-alto')) || 0;
            const basso = parseFloat(css.getPropertyValue('--wind-basso')) || 0;
            pos = [limita((x - 8) / Math.max(1, innerWidth - 68)), limita((y - 8 - alto) / Math.max(1, innerHeight - 68 - alto - basso))];
            sposta(pos[0], pos[1]);
            if (salva)
                ricorda();
        }
        function ricorda() { try {
            localStorage.setItem(chiave, JSON.stringify(pos));
        }
        catch (_) { } }
        void caricaChunk('rimbalzo.js', () => typeof Rimbalzo !== 'undefined').then(() => Rimbalzo.lega(b, piazza, ricorda), () => undefined);
        void caricaChunk('posto.js', () => typeof PostoWind !== 'undefined').then(() => PostoWind.segui(b), () => undefined);
        let volo, giro, attesa = 0;
        const fisso = () => !!b.closest('.lz-voce');
        function vola() {
            if (fisso())
                return;
            if (!muovi()) {
                avviso('Le animazioni sono disattivate.');
                return;
            }
            const { left, top } = b.getBoundingClientRect();
            const ax = 18, ay = 46, dx = innerWidth - 52 - 2 * ax, dy = innerHeight - 52 - 2 * ay;
            const lato = left > innerWidth / 2 ? 1 : -1;
            const fasi = Array.from({ length: 91 }, (_, i) => {
                const t = i / 90, a = t * 2 * Math.PI, k = Math.min(1, 5 * t, 5 * (1 - t));
                const peso = k * k * (3 - 2 * k);
                const x = ax + dx * (.5 + lato * .49 * Math.cos(a + .8));
                const y = ay + dy * (.5 - .47 * Math.sin(2 * a - 1.6));
                return { transform: 'translate(' + ((x - left) * peso) + 'px,' + ((y - top) * peso) + 'px)' };
            });
            volo = b.animate(fasi, { duration: 3000, easing: 'ease-in-out' });
            giro = anello.animate([{ transform: 'rotate(0)' }, { transform: 'rotate(2turn)' }], { duration: 3000, easing: 'ease-in-out' });
        }
        let id = -1, x = 0, y = 0, sx = 0, sy = 0, mosso = false;
        b.addEventListener('pointerdown', e => {
            if (e.button || !e.isPrimary)
                return;
            if (attesa)
                clearTimeout(attesa);
            const r = b.getBoundingClientRect();
            if (volo?.playState === 'running') {
                volo.cancel();
                giro?.cancel();
                piazza(r.left, r.top);
            }
            id = e.pointerId;
            x = e.clientX;
            y = e.clientY;
            sx = r.left;
            sy = r.top;
            mosso = false;
            b.setPointerCapture(id);
        });
        b.addEventListener('pointermove', e => {
            if (id !== e.pointerId || (!mosso && Math.hypot(e.clientX - x, e.clientY - y) <= 10))
                return;
            clearTimeout(attesa);
            attesa = 0;
            mosso = true;
            if (fisso())
                return;
            b.classList.add('in-mano');
            piazza(sx + e.clientX - x, sy + e.clientY - y);
        });
        b.addEventListener('pointercancel', () => { attesa = 0; });
        b.addEventListener('lostpointercapture', e => {
            if (id !== e.pointerId)
                return;
            id = -1;
            b.classList.remove('in-mano');
            if (!mosso) {
                if (document.querySelector('.lungo-menu'))
                    attesa = 0;
                return;
            }
            if (fisso())
                return;
            ricorda();
            if (muovi())
                figura.animate([{ transform: 'scale(1.3) rotate(-8deg)' }, { transform: 'scale(1.08) rotate(4deg)' }, { transform: 'scale(1.16)' }], 280);
        });
        b.addEventListener('click', e => {
            if (!e.detail)
                return;
            e.stopImmediatePropagation();
            if (mosso)
                return;
            if (attesa) {
                clearTimeout(attesa);
                attesa = 0;
                vola();
                return;
            }
            if (muovi())
                anello.animate([{ transform: 'rotate(0)' }, { transform: 'rotate(1turn)' }], { duration: 280, easing: 'ease-out' });
            attesa = window.setTimeout(() => {
                attesa = 0;
                if (b.isConnected && !b.closest('[inert]') && !document.querySelector('.lungo-menu, .masc-chat'))
                    Mascotte.apri();
            }, 260);
        }, true);
        b.addEventListener('keydown', e => {
            if (e.key.toLowerCase() === 'v' && !e.ctrlKey && !e.metaKey && !e.repeat) {
                vola();
                return;
            }
            if (!e.key.startsWith('Arrow') || fisso())
                return;
            e.preventDefault();
            const r = b.getBoundingClientRect();
            piazza(r.left + (e.key === 'ArrowRight' ? 24 : e.key === 'ArrowLeft' ? -24 : 0), r.top + (e.key === 'ArrowDown' ? 24 : e.key === 'ArrowUp' ? -24 : 0), true);
        });
    }
    return { lega };
})();
