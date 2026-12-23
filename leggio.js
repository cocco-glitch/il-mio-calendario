"use strict";
const Leggio = (() => {
    const PASSO = 280, RESPIRO = 3100, GIRO = 1100, ZITTO = 300;
    const p = (c, d) => '<path class="' + c + '" d="' + d + '"/>', cerchio = (c) => '<circle class="' + c + '" cx="50" cy="57" r="29"/>';
    const SVG = '<svg class="lg" viewBox="-2 -3 104 108" aria-hidden="true"><g class="lg-corpo">' + p('m-g lg-nastro', 'M43 84h14v20l-7-5.5-7 5.5Z') + cerchio('m-b') + cerchio('m-a')
        + '<g class="lg-giro">' + p('lg-r lg-sx', 'M10.8 57 21 50.4 29.2 57 21 63.6Z') + p('lg-r lg-dx', 'M89.2 57 79 50.4 70.8 57 79 63.6Z')
        + p('m-g lg-stella', 'M50 9Q52.4 28 66.4 31 54 32.5 50 38.2 46 32.5 33.6 31 47.6 28 50 9Z') + '</g><g class="lg-viso">' + p('m-l lg-archi', 'M33 60Q39.5 50.5 46 60M54 60Q60.5 50.5 67 60')
        + p('m-l lg-occhi', 'M39.5 57v1M60.5 57v1') + p('m-l m-s lg-b0', 'M44.5 69Q50 73 55.5 69') + p('m-p lg-b1', 'M45.5 69Q50 67.5 54.5 69 50 75.5 45.5 69Z')
        + p('m-p lg-b2', 'M44 68Q50 66 56 68 50 82 44 68Z') + p('m-l m-s lg-b3', 'M44.5 71.5Q50 68.5 55.5 71.5') + '</g></g></svg>';
    const SU = 'felice|corpo:translateY(-4px)|stella:scale(1.2)|sx:translateY(-9px) rotate(-20deg)|dx:translateY(-9px) rotate(20deg)';
    const GESTI = { paragrafo: '550||corpo:translateY(-2.2px)', chiave: '600|felice|corpo:translateY(2.3px)|stella:scale(1.17) rotate(7deg)', figura: '1900||corpo:rotate(4deg)',
        domanda: '1800|chiede|corpo:rotate(9deg)', fine: GIRO + '|' + SU, giusta: '1000|' + SU, sbagliata: '1200|triste|corpo:rotate(-7deg)' };
    function monta(barra, corpo, ferma = false) {
        const D = corpo.closest('dialog');
        let b = null, s, casa = '', tace = 0, volto = 0, n = 0, vista = true, chiave = 2, lettere = '', vivi = [], espr = [];
        const parte = (x) => s.querySelector('.lg-' + x), base = () => { s.dataset.f = tace ? 'parla' : 'felice'; };
        const anima = (x, picco, ms) => {
            const da = Math.min(.5, PASSO / ms);
            espr.push(parte(x).animate(picco ? { transform: ['none', picco, picco, 'none'], offset: [0, da, 1 - da] } : { transform: ['rotate(0)', 'rotate(1turn)'] }, { duration: ms, composite: 'add' }));
        };
        const respira = (e, a, z) => e.animate({ transform: [a, z] }, { duration: RESPIRO / 2, iterations: Infinity, direction: 'alternate', easing: 'ease-in-out' });
        function gesto(g, giu = false) {
            if (!b || ferma || !muovi())
                return;
            const [ms, f, ...pezzi] = GESTI[g].split('|');
            if (f) {
                s.dataset.f = f;
                clearTimeout(volto);
                volto = window.setTimeout(base, +ms);
            }
            if (g === 'figura')
                pezzi.push(giu ? 'dx:translate(5px,13px) rotate(42deg)' : 'dx:translate(10px,-3px)');
            pezzi.forEach(x => { const [k, picco] = x.split(':'); anima(k, picco, +ms); });
            if (g === 'fine')
                anima('giro', '', tace ? GIRO : PASSO);
        }
        function zitto() {
            clearTimeout(tace);
            tace = 0;
            if (!b)
                return;
            vivi.forEach(a => a.pause());
            clearTimeout(volto);
            delete s.dataset.b;
            base();
            espr.forEach(a => { if (a.playState === 'running')
                a.playbackRate = Math.max(1, (Number(a.effect.getTiming().duration) - Number(a.currentTime)) / PASSO); });
        }
        function guarda(el) {
            const r = el?.getBoundingClientRect(), q = b.getBoundingClientRect(), x = r ? r.x + 80 - q.x : 0, y = r ? r.y - q.y : 0, m = Math.hypot(x, y) / 2.4 || 1;
            if (muovi())
                s.style.cssText = '--gx:' + x / m + 'px;--gy:' + y / m + 'px';
        }
        function sposta(dentro) {
            if (!b || dentro === (b.parentElement === barra))
                return;
            const da = b.getBoundingClientRect(), f = document.activeElement === b;
            b.getAnimations().forEach(a => a.cancel());
            if (dentro) {
                casa = b.style.cssText;
                b.style.visibility = '';
                barra.prepend(b);
            }
            else {
                b.style.cssText = casa;
                D.append(b);
            }
            if (f)
                b.focus({ preventScroll: true });
            if (!dentro && !b.dispatchEvent(new CustomEvent('wind-posa', { detail: da, cancelable: true })) || !muovi())
                return;
            const a = b.getBoundingClientRect(), m = (da.width - a.width) / 2, z = zoomDi(b);
            b.animate({ transform: ['translate(' + (da.x - a.x + m) / z + 'px,' + (da.y - a.y + m) / z + 'px) scale(' + da.width / a.width + ')', 'none'] }, { duration: PASSO, easing: 'ease-out' });
        }
        function prendi() {
            if (b || !(b = D.querySelector('.masc-tasto')))
                return;
            b.querySelector('.masc').insertAdjacentHTML('beforeend', SVG);
            s = b.querySelector('.lg');
            base();
            sposta(vista);
        }
        const io = new IntersectionObserver(r => { const k = r[r.length - 1].intersectionRatio; vista = k > .9 || k > .5 && vista; sposta(vista); }, { root: D, threshold: [.5, .92] });
        const mo = new MutationObserver(rr => {
            prendi();
            rr.forEach(r => r.addedNodes.forEach(x => {
                const e = x instanceof Element && x.closest('.qz-appena') && x.querySelector('.qz-verdetto');
                if (e)
                    gesto(e.matches('.ok') ? 'giusta' : 'sbagliata');
            }));
        });
        prendi();
        io.observe(barra);
        mo.observe(D, { childList: true, subtree: true });
        return {
            riga(el, q) {
                barra.classList.add('legge');
                chiave = 2;
                lettere = '';
                if (!b)
                    return;
                guarda(el);
                if (q) {
                    gesto('fine');
                    setTimeout(() => { if (tace)
                        gesto('domanda'); }, GIRO);
                }
                if (!el)
                    return;
                lettere = [...el.childNodes].map(x => x instanceof Element && x.matches('.linguetta') ? '' : x.textContent).join('').toLowerCase();
                const c = [...el.querySelectorAll('em')].map(x => x.textContent).find(x => x.length < lettere.length / 2) || corpo.querySelector('.lz-pos').textContent.replace(/^.*? · /, '');
                const k = lettere.indexOf(c.toLowerCase()), fig = el.nextElementSibling;
                if (k >= 0)
                    chiave = (k + c.length / 2) / lettere.length;
                if (fig?.matches('.lz-fig')) {
                    guarda(fig);
                    gesto('figura', fig.getBoundingClientRect().y > b.getBoundingClientRect().bottom);
                }
                else
                    gesto('paragrafo');
            },
            punto(f) {
                if (!b || !muovi())
                    return;
                const muta = !tace;
                clearTimeout(tace);
                tace = window.setTimeout(zitto, ZITTO);
                if (muta) {
                    base();
                    if (!vivi.length)
                        vivi = [respira(s, 'translateY(1px)', 'translateY(-1px)'), respira(parte('nastro'), 'rotate(-3deg)', 'rotate(3deg)')];
                    vivi.forEach(a => a.play());
                }
                const k = Math.round(f * lettere.length), z = lettere.slice(k, k + 2).normalize('NFD');
                const o = f >= .97 ? '0' : !lettere ? String(n % 3) : /[aeo]/.test(z) ? '2' : /[iuy]/.test(z) ? '1' : '0';
                if (s.dataset.b !== o)
                    s.dataset.b = o;
                if (++n % 26 === 0)
                    anima('occhi', 'scaleY(.1)', 180);
                if (f >= chiave) {
                    chiave = 2;
                    gesto('chiave');
                }
            },
            fine() { zitto(); if (b)
                guarda(); barra.classList.remove('legge'); },
            via() {
                zitto();
                io.disconnect();
                mo.disconnect();
                if (!b)
                    return;
                sposta(false);
                s.remove();
                b = null;
            },
        };
    }
    return { monta };
})();
