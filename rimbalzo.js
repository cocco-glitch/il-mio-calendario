"use strict";
const Rimbalzo = (() => {
    function lega(b, piazza, ricorda) {
        const svg = b.querySelector('svg'), occhi = svg.querySelector('.m-o');
        let frame = 0, fine = 0, ultimo = -Infinity, dito = -1;
        const campioni = [];
        function gruppo(nome) {
            const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
            g.setAttribute('class', nome);
            svg.append(g);
            return g;
        }
        function ripristina() {
            clearTimeout(fine);
            svg.querySelector('.stordito')?.remove();
            occhi.style.visibility = '';
        }
        function urto(dx, dy, alto) {
            Tocco.suono('rimbalzo');
            const luce = gruppo('scintille');
            for (let i = 0; i < 4; i++) {
                const a = Math.atan2(dy, dx) + (i % 2 ? 1 : -1) * (1.24 + .36 * i);
                const x = 50 + dx * 39, y = 55 + dy * 39;
                const stella = gruppo('m-g');
                luce.append(stella);
                stella.innerHTML = '<path d="M0 -10Q1 -1 8 0Q1 1 0 10Q-1 1 -8 0Q-1 -1 0 -10"/>';
                const vola = (r) => 'translate(' + (x + r * Math.cos(a)) + 'px,' + (y + r * Math.sin(a)) + 'px)';
                stella.animate([{ transform: vola(0) + ' scale(.4)' }, { transform: vola(19), offset: .35 },
                    { transform: vola(45) + ' scale(0)', opacity: 0 }], { duration: 360, fill: 'forwards' });
            }
            setTimeout(() => luce.remove(), 370);
            clearTimeout(fine);
            fine = window.setTimeout(ripristina, 1500);
            if (svg.querySelector('.stordito'))
                return;
            occhi.style.visibility = 'hidden';
            const scena = gruppo('stordito');
            for (const x of [39, 61]) {
                const g = gruppo('m-l m-s');
                scena.append(g);
                g.setAttribute('transform', 'translate(' + x + ' 57)');
                g.innerHTML = '<path d="M0 0c-1 -3 4 -3 4 0C4 6 -5 6 -6 0C-7 -9 7 -10 8 -1"/>';
                g.firstElementChild.animate([{ transform: 'rotate(0)' }, { transform: 'rotate(1turn)' }], { duration: 490, iterations: Infinity });
            }
            for (let i = 0; i < 3; i++) {
                const u = gruppo('uccello');
                scena.append(u);
                u.innerHTML = '<path class="m-g" d="M-9 0Q-5 -12 5 -8L13 -12L10 -4Q16 10 0 9L-13 5Q-5 4 -9 0Z"/><circle class="m-p" cx="-4" cy="-2" r="2"/><path class="m-a" style="stroke-width:2" d="M2 3Q10 -15 16 -9Q15 3 2 3Z"/>';
                u.lastElementChild.animate([{ transform: 'rotate(-24deg)' }, { transform: 'rotate(60deg)' }], { duration: 105, direction: 'alternate', iterations: Infinity });
                u.animate(Array.from({ length: 37 }, (_, j) => {
                    const a = 2 * Math.PI * (j / 36 + i / 3), k = Math.sin(a);
                    return { transform: 'translate(' + (50 + 43 * Math.cos(a)) + 'px,' + ((alto ? 12 : -7) + k * 12) + 'px) scale(' + (k > 0 ? 1 : -1) + ',' + (.85 + .15 * k) + ')' };
                }), { duration: 1050, iterations: Infinity });
            }
        }
        function ferma() {
            if (frame) {
                cancelAnimationFrame(frame);
                frame = 0;
                ricorda();
            }
            ripristina();
        }
        b.addEventListener('keydown', ferma);
        b.addEventListener('pointerdown', e => {
            if (!e.isPrimary || e.button)
                return;
            ferma();
            dito = e.pointerId;
            campioni.length = 0;
            campioni.push(e);
        });
        b.addEventListener('pointermove', e => {
            if (e.pointerId !== dito)
                return;
            while (campioni.length && e.timeStamp - campioni[0].timeStamp > 95)
                campioni.shift();
            campioni.push(e);
        });
        b.addEventListener('lostpointercapture', () => { dito = -1; });
        b.addEventListener('pointerup', e => {
            if (e.pointerId !== dito || !muovi() || !b.classList.contains('in-mano'))
                return;
            const p = campioni.find(s => e.timeStamp - s.timeStamp <= 95);
            if (!p)
                return;
            const dx = e.clientX - p.clientX, dy = e.clientY - p.clientY;
            const d = Math.hypot(dx, dy), v = Math.min(2900, d * 1000 / Math.max(16, e.timeStamp - p.timeStamp));
            if (v < 800 || d < 28)
                return;
            let vx = dx * v / d, vy = dy * v / d, prima = performance.now();
            let { left: x, top: y } = b.getBoundingClientRect();
            const css = getComputedStyle(document.documentElement);
            const min = 8 + (parseFloat(css.getPropertyValue('--wind-alto')) || 0);
            const max = innerHeight - 60 - (parseFloat(css.getPropertyValue('--wind-basso')) || 0);
            const destro = innerWidth - 60;
            function passo(ora) {
                if (!b.isConnected || document.hidden || !muovi()) {
                    ferma();
                    return;
                }
                const dt = Math.max(0, Math.min(.035, (ora - prima) / 1000));
                prima = ora;
                const freno = Math.exp(-2.8 * dt);
                x += vx * dt;
                y += vy * dt;
                const lato = x < 8 ? -1 : x > destro ? 1 : 0, bordo = y < min ? -1 : y > max ? 1 : 0;
                if (lato) {
                    x = lato < 0 ? 8 : destro;
                    vx *= -.72;
                }
                if (bordo) {
                    y = bordo < 0 ? min : max;
                    vy *= -.72;
                }
                vx *= freno;
                vy *= freno;
                piazza(x, y);
                if ((lato || bordo) && ora - ultimo > 120) {
                    ultimo = ora;
                    urto(lato, bordo, y < min + 22);
                }
                if (Math.hypot(vx, vy) > 24)
                    frame = requestAnimationFrame(passo);
                else {
                    frame = 0;
                    ricorda();
                }
            }
            frame = requestAnimationFrame(passo);
        });
    }
    return { lega };
})();
