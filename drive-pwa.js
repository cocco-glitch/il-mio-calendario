"use strict";
const DrivePwa = (() => {
    function rigaPonte() {
        let t = 0;
        try {
            t = Number(JSON.parse(localStorage.getItem('imc-ponte') || '{}').t) || 0;
        }
        catch (_) { }
        if (!t)
            return 'Dati per Claude: partono con la prossima sincronizzazione.';
        const d = new Date(t), quando = ymd(d) === ymd(new Date()) ? 'alle ' + hm(d) : 'il ' + d.getDate() + '/' + (d.getMonth() + 1) + ' alle ' + hm(d);
        return 'Dati per Claude aggiornati ' + quando + '. Partono al massimo ogni 10 minuti; «Sincronizza ora» li manda subito.';
    }
    function scheda(box) {
        box.replaceChildren(h('div.tenue.piccolo', null, 'Account: ' + Drive.stato.email + '. Dati in "Calendario personale/dati", backup giornaliero in "backup" (ultimi 30). L\'app non elimina mai file: al massimo li sposta in "_cestino app".'), h('div.tenue.piccolo', { 'data-ponte': '' }, rigaPonte()), h('div.bottoni', null, h('button.btn', { onclick: () => Drive.syncOra() }, 'Sincronizza ora'), h('button.btn.neutro', { 'aria-label': 'Esci da questo dispositivo', onclick: () => chiedi('Uscire dall\'account su questo dispositivo?', [{ testo: 'Esci e cancella i dati da qui', valore: 'via', pericolo: true }, { testo: 'Esci soltanto', valore: 'esci' }], 'Prima l\'app invia a Drive le ultime modifiche; se non ci riesce, non cancella nulla.').then(s => { if (s)
                Privacy.esci(s === 'via'); }) }, 'Esci')), Privacy.sezione());
    }
    function aggiornaRiga() { document.querySelectorAll('[data-ponte]').forEach(e => { e.textContent = rigaPonte(); }); }
    return { scheda, rigaPonte, aggiornaRiga };
})();
