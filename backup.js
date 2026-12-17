"use strict";
const Backup = (() => {
    const NOMI = {
        evento: ['evento', 'eventi'], task: ['promemoria', 'promemoria'], appunto: ['appunto', 'appunti'], nota: ['nota', 'note'],
        carta: ['flashcard', 'flashcard'], mazzo: ['mazzo', 'mazzi'], mappa: ['mappa', 'mappe'], esame: ['esame', 'esami'], categoria: ['categoria', 'categorie'],
    };
    function riepilogo(recs) {
        const c = new Map();
        let altri = 0;
        for (const r of recs)
            if (r && !r.deleted) {
                if (NOMI[r.type])
                    c.set(r.type, (c.get(r.type) || 0) + 1);
                else
                    altri++;
            }
        const parti = Object.keys(NOMI).filter(k => c.get(k)).map(k => c.get(k) + ' ' + NOMI[k][c.get(k) === 1 ? 0 : 1]);
        if (altri)
            parti.push(altri + (altri === 1 ? ' altro dato' : ' altri dati'));
        return parti.join(', ').replace(/, ([^,]*)$/, ' e $1') || 'nessun elemento';
    }
    const immagini = (n) => n + (n === 1 ? ' immagine' : ' immagini');
    async function esporta() {
        const { recs, allegati, mancanti } = await scaricaDati('backup'), nImg = Object.keys(allegati).length;
        avviso('Backup: ' + riepilogo(recs) + (nImg || mancanti ? ' · ' + immagini(nImg) : '') + (mancanti ? ' (' + mancanti + ' non trovate su questo dispositivo)' : '') + '.', 7000);
    }
    async function importa(files) {
        const recs = [], allegati = {};
        let rotti = 0, data = '';
        for (const f of files) {
            try {
                const d = JSON.parse(await f.text()), lista = Array.isArray(d) ? d : d && Array.isArray(d.records) ? d.records : null;
                if (!lista)
                    throw new Error('nessun elenco di record');
                recs.push(...lista);
                if (d.allegati && typeof d.allegati === 'object')
                    for (const [k, v] of Object.entries(d.allegati))
                        if (typeof v === 'string')
                            allegati[k] = v;
                if (typeof d.esportatoIl === 'string' && d.esportatoIl > data)
                    data = d.esportatoIl;
            }
            catch (e) {
                rotti++;
                Registro.errore('import', e, 'avviso', ['backup non leggibile']);
            }
        }
        if (!recs.length) {
            avviso(rotti ? 'File non valido: non è un backup di Il mio calendario.' : 'Il backup è vuoto.');
            return;
        }
        await scegli(recs, allegati, data, rotti);
    }
    async function scegli(recs, allegati, data, rotti) {
        const qui = Stato.esporta().filter(r => !r.deleted).length, nImg = Object.keys(allegati).length;
        const quando = data ? 'del ' + new Date(data).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' }) : 'senza data';
        const scelta = await chiedi('Importare il backup?', [
            { testo: 'Unisci', valore: 'unisci' },
            { testo: 'Solo mancanti o eliminati', valore: 'mancanti' },
            { testo: 'Ripristina tutto', valore: 'ripristina', pericolo: true }
        ], 'Backup ' + quando + ': ' + riepilogo(recs) + (nImg ? ', ' + immagini(nImg) : '') + (rotti ? ' (' + rotti + ' file non leggibili)' : '') + '. Qui ora: ' + qui + ' elementi.\n\n' +
            '«Unisci»: per ogni elemento vince la versione più recente.\n«Solo mancanti o eliminati»: rimette ciò che qui non c’è più, il resto non cambia.\n' +
            '«Ripristina tutto»: riporta ogni elemento com’era nel backup, anche sopra modifiche più recenti fatte qui o su altri dispositivi. Ciò che hai creato dopo il backup resta.');
        if (scelta !== 'unisci' && scelta !== 'mancanti' && scelta !== 'ripristina')
            return;
        let img = 0;
        for (const [rif, d] of Object.entries(allegati))
            if (d.startsWith('data:') && Allegati.rifDi(d) === rif && await Allegati.metti(d))
                img++;
        const c = Riepilogo.conta(recs, scelta);
        Stato.unisci(recs, scelta);
        applicaTema();
        avviso((scelta === 'ripristina' ? 'Ripristinato: ' : 'Importato: ') + Riepilogo.frase(c) + (nImg ? ', ' + immagini(img) + ' su ' + nImg : '') + '.', 8000);
    }
    function esportaMazzo(m) {
        const riga = (a) => a.map(x => (x || '').replace(/[\t\r\n]+/g, ' ')).join('\t'), carte = Carte.carteDi(m.id);
        const nome = (m.nome || '').replace(/[\\/:*?"<>|\x00-\x1f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80) || 'Mazzo';
        const salva = (righe, file) => h('a', { download: file + '.txt',
            href: URL.createObjectURL(new Blob([righe.join('\n')], { type: 'text/plain' })) }).click();
        const base = carte.filter(c => c.tipo !== 'cloze').map(c => riga([c.f, c.r]));
        const buchi = carte.filter(c => c.tipo === 'cloze').map(c => riga([c.f.replace(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g, '{{c1::$1}}'), c.r]));
        if (base.length || !buchi.length)
            salva(['#separator:tab', '#html:false', '#columns:Fronte\tRetro', ...base], nome);
        if (buchi.length)
            salva(['#separator:tab', '#html:false', '#notetype:Cloze', '#columns:Testo\tExtra', ...buchi], nome + ' (completamento)');
        if (base.length && buchi.length)
            avviso('Scaricati 2 file: «' + nome + '» (carte base) e «' + nome + ' (completamento)» da importare in Anki con il tipo «Cloze».');
        return (base.length || !buchi.length ? 1 : 0) + (buchi.length ? 1 : 0);
    }
    async function copie() {
        const l = await CopieLocali.elenco();
        const { chiudi } = foglio({ titolo: 'Copie automatiche', senzaBozza: true, etichettaSalva: 'Chiudi', corpo: h('div', null, h('p.tenue.piccolo', null, 'Una al giorno (le ultime 7) e una prima di ogni grande unione (le ultime 3), solo su questo dispositivo, senza le immagini dei fogli.'), l.length ? l.map(c => h('div.riga-copia', null, h('span', null, new Date(c.quando).toLocaleString('it-IT', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) + ' · ' + c.n + ' elementi' + (c.tipo === 'unione' ? ', prima di un’unione' : '')), h('button.btn.neutro', { type: 'button', onclick: async () => { const r = await CopieLocali.leggi(c.k); chiudi(); await scegli(r, {}, new Date(c.quando).toISOString(), 0); } }, 'Ripristina…')))
                : vuoto('Ancora nessuna copia: la prima arriva poco dopo l’apertura.')) });
    }
    async function cancellaQui() {
        const s = await chiedi('Cancellare i dati da questo dispositivo?', [{ testo: 'Esporta prima il backup', valore: 'bk' }, { testo: 'Cancella i dati', valore: 'via', pericolo: true }], 'Senza Google Drive eventi, appunti, flashcard, quiz e piani sono solo qui: si perdono. Esporta prima il backup per tenerli.');
        if (s === 'bk')
            await esporta();
        else if (s === 'via') {
            await Privacy.svuotaAccount();
            location.reload();
        }
    }
    return { esporta, importa, copie, riepilogo, esportaMazzo, cancellaQui };
})();
