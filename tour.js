"use strict";
const Tour = (() => {
    const scene = [
        ['Oggi', 'Da dove comincio?', 'In Oggi trovi gli impegni e il prossimo passo. Scorri per seguire una giornata di studio di esempio.'],
        ['Piano', 'Dal libro al piano', 'Aggiungi il PDF in Biblioteca. In Studio apri Piano e scegli Prepara la giornata per creare quiz e flashcard.'],
        ['Quiz', 'Riparti da dove eri', 'Se ti interrompi, riapri lo stesso quiz su questo dispositivo. Ritrovi le risposte e la domanda successiva.'],
        ['Ripasso', 'Cosa ripasso oggi?', 'Riprova le domande sbagliate e gira le flashcard in scadenza. Indica quanto è stato facile ricordare la risposta.'],
        ['Wind', 'Chiedilo a Wind', 'Tocca Wind per scrivere, tieni premuto per le scorciatoie. Trascinalo piano per spostarlo, lancialo per farlo rimbalzare. Due tocchi per volare.'],
    ];
    function esempio(i) {
        const riga = (a, b) => h('div.tour-riga', null, h('span', null, a), h('strong', null, b));
        const nota = (s) => h('span.tour-nota', null, s);
        const titolo = (s) => h('b.tour-tit', null, s);
        const azione = (s) => h('div.tour-azione', null, s);
        switch (i) {
            case 0: return h('div.tour-foglio.agenda', null, h('div.tour-spirale', null, Array.from({ length: 8 }, () => h('i'))), titolo('Maggio'), h('div.tour-giorni', null, ['L', 'M', 'M', 'G', 'V', 'S', 'D'].map((g, j) => h('span', null, g, h('b', null, j + 10)))), riga('09:00', 'Biologia'), riga('11:30', 'Laboratorio'), azione('Inizia'));
            case 1: return h('div.tour-foglio.piano', null, nota('Biologia.pdf'), titolo('La cellula'), riga('01', 'Leggi le pagine 12–18'), riga('02', 'Quiz di 30 domande'), riga('03', 'Ripassa 5 flashcard'), azione('Prepara la giornata'));
            case 2: return h('div.tour-foglio.prova', null, nota('Domanda 12 di 30'), h('div.tour-barra', null, h('i')), titolo('Dove avviene la sintesi proteica?'), riga('A', 'Nei lisosomi'), riga('B', 'Sui ribosomi'));
            case 3: return h('div.tour-mazzo', null, h('div.tour-foglio.fronte', null, nota('Flashcard  1 / 5'), titolo('A cosa servono i ribosomi?'), h('span', null, 'Gira la carta')), h('div.tour-foglio.retro', null, nota('Biologia  ·  pagina 14'), titolo('Producono proteine.'), azione('Ricordata')));
            default: return h('div.tour-foglio.dialogo', null, nota('Wind'), h('div', null, 'Ricordami di ripassare biologia domani alle 9.'), h('div', null, 'Ripassare biologia', h('br'), h('strong', null, 'Domani alle 09:00')), azione('Conferma'));
        }
    }
    function apri(primo = false) {
        if (primo && document.querySelector('dialog[open],.foglio-sfondo'))
            return Promise.resolve(undefined);
        const esistente = document.querySelector('dialog.tour');
        if (esistente) {
            esistente.focus();
            return Promise.resolve(false);
        }
        const d = h('dialog.tour', { 'aria-label': 'Tutorial di Il mio calendario' });
        const numero = h('span'), contenuto = h('div.tour-pagina', { 'aria-live': 'polite', 'aria-atomic': 'true' });
        let indice = 0;
        const salta = h('button.btn-testo', { onclick: () => d.close() }, 'Salta');
        const prima = h('button.btn-testo', { onclick: () => mostra(indice - 1) }, 'Indietro');
        const dopo = h('button.btn', { onclick: () => indice === scene.length - 1 ? d.close('fine') : mostra(indice + 1) });
        const punti = scene.map(([nome], i) => h('button', { 'aria-label': 'Vai a ' + nome, onclick: () => mostra(i) }));
        const centro = h('div.tour-centro', null, contenuto);
        d.append(h('div.tour-testa', null, numero, salta), centro, h('div.tour-punti', null, punti), h('div.tour-piede', null, prima, dopo));
        function mostra(i) {
            if (i < 0 || i >= scene.length)
                return;
            const [nome, titolo, testo] = scene[i];
            const illustrazione = h('div.tour-scena', { 'aria-hidden': 'true' }, esempio(i), h('img.tour-wind', { src: 'wind.png', alt: '', draggable: 'false' }));
            if (i === 2)
                illustrazione.append(h('div.tour-pausa', null, h('span', null, 'Quiz in pausa'), h('b.tour-tit', null, '11 risposte su 30'), h('strong', null, 'Riprendi')));
            const nuovo = h('div.tour-passo', { 'data-passo': i }, illustrazione, h('h2', null, titolo), h('p', null, testo));
            nuovo.style.setProperty('--verso', i < indice ? '-1' : '1');
            contenuto.replaceChildren(nuovo);
            centro.scrollTop = 0;
            indice = i;
            numero.textContent = 'Demo ' + (i + 1) + ' di ' + scene.length + '  ·  ' + nome;
            punti.forEach((p, k) => p.setAttribute('aria-current', String(k === i)));
            if (!i && document.activeElement === prima)
                dopo.focus();
            prima.disabled = !i;
            dopo.textContent = i < scene.length - 1 ? 'Avanti' : primo ? 'Configura' : 'Fine';
        }
        let inizio = null;
        centro.addEventListener('pointerdown', e => {
            if (!e.isPrimary || e.button)
                return;
            inizio = e;
            centro.setPointerCapture(e.pointerId);
        });
        centro.addEventListener('pointercancel', () => { inizio = null; });
        centro.addEventListener('pointerup', e => {
            if (!inizio || e.pointerId !== inizio.pointerId)
                return;
            const dx = e.clientX - inizio.clientX, dy = e.clientY - inizio.clientY;
            inizio = null;
            if (Math.abs(dx) > Math.max(40, Math.abs(dy) * 1.4))
                mostra(indice + (dx > 0 ? -1 : 1));
        });
        d.addEventListener('keydown', e => {
            if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
                e.preventDefault();
                e.stopPropagation();
                mostra(indice + (e.key === 'ArrowLeft' ? -1 : 1));
            }
        });
        mostra(0);
        document.body.append(d);
        d.showModal();
        dopo.focus({ preventScroll: true });
        return new Promise(resolve => d.addEventListener('close', () => {
            d.remove();
            resolve(d.returnValue === 'fine');
        }, { once: true }));
    }
    return { apri };
})();
