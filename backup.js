"use strict";
const Backup = (() => {
    const NOMI = {
        evento: ['evento', 'eventi'], task: ['promemoria', 'promemoria'], appunto: ['appunto', 'appunti'], nota: ['nota', 'note'],
        carta: ['flashcard', 'flashcard'], mazzo: ['mazzo', 'mazzi'], esame: ['esame', 'esami'], categoria: ['categoria', 'categorie'],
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
        return parti.length ? parti.length > 1 ? parti.slice(0, -1).join(', ') + ' e ' + parti[parti.length - 1] : parti[0] : 'nessun elemento';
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
        const n = Stato.unisci(recs, scelta);
        applicaTema();
        avviso((scelta === 'ripristina' ? 'Ripristino completato: ' : 'Importazione completata: ') + n + (n === 1 ? ' elemento aggiornato' : ' elementi aggiornati') + (nImg ? ', ' + immagini(img) + ' su ' + nImg : '') + '.', 7000);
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
    function problemi() {
        const extra = () => 'Salvataggio: ' + DB.modo + (IA.rigaDiagnostica() ? ' · AI: ' + IA.rigaDiagnostica() : '');
        const pre = h('pre.registro-anteprima', { tabindex: '0', 'aria-label': 'Anteprima del registro' });
        const aggiorna = () => { pre.textContent = Registro.testo(extra()); };
        aggiorna();
        const condividi = async () => {
            const t = Registro.testo(extra());
            if (navigator.share)
                try {
                    await navigator.share({ text: t });
                    return;
                }
                catch (e) {
                    if (e.name === 'AbortError')
                        return;
                }
            copia();
        };
        const copia = () => navigator.clipboard.writeText(Registro.testo(extra())).then(() => avviso('Registro copiato: incollalo nel messaggio.'), () => avviso('Non riesco a copiarlo: usa «Scarica .txt».'));
        const scarica = () => {
            const a = h('a', { href: URL.createObjectURL(new Blob([Registro.testo(extra())], { type: 'text/plain' })), download: 'registro-calendario-' + ymd(oggi()) + '.txt' });
            document.body.appendChild(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        };
        const svuota = async () => {
            if (await chiedi('Svuotare il registro?', [{ testo: 'Svuota', valore: 'si', pericolo: true }], 'Problemi e ultime azioni registrati su questo dispositivo verranno cancellati.') !== 'si')
                return;
            Registro.svuota();
            aggiorna();
            avviso('Registro svuotato.');
        };
        foglio({ titolo: 'Problemi tecnici', senzaBozza: true, corpo: h('div', null, h('p.tenue.piccolo', null, 'Errori e ultime azioni di questo dispositivo. Non contiene testi, appunti o chiavi: restano qui finché non li condividi tu.'), pre, h('div.bottoni.registro-azioni', null, h('button.btn', { type: 'button', onclick: () => void condividi() }, 'Condividi'), h('button.btn.neutro', { type: 'button', onclick: copia }, 'Copia'), h('button.btn.neutro', { type: 'button', onclick: scarica }, 'Scarica .txt'), h('button.btn.neutro', { type: 'button', onclick: () => void svuota() }, 'Svuota'))) });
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
    return { esporta, importa, riepilogo, esportaMazzo, problemi, cancellaQui };
})();
