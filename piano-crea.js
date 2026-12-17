"use strict";
const PianoCrea = (() => {
    const GIORNI = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'];
    const idDaLink = (s) => { const m = /[-\w]{25,}/.exec(s); return m ? m[0] : ''; };
    function apri(dalLibro = false) { void PianiAI.adatta(A => apri0(A, dalLibro)); }
    function apri0(A, dalLibro) {
        const tutti = () => libriScelta({ serve: 'uno' }), libri = tutti();
        const l0 = typeof dalLibro === 'string' ? libri.find(l => l.id === dalLibro) : dalLibro ? libri.find(l => (l.indice || []).length) || libri[0] : undefined;
        const nomi = new Map(), perNome = (nome) => { const c = materiaPerNome(nome, false); if (c && !Stato.prendi('mat-' + c))
            nomi.set(c, nome.trim()); return c; };
        const l0m = l0 && l0.materia || '', opz = materieScelta(l0m);
        const materia = campoMateria(opz, l0m, perNome, true);
        const data = h('input', { type: 'date', value: ymd(piuGiorni(new Date(), 21)), min: ymd(piuGiorni(new Date(), 2)) });
        const partenza = selettore([['da_zero', 'Da zero'], ['ripasso', 'Ripasso'], ['raffinamento', 'Raffinamento']], 'da_zero');
        const obiettivo = selettore([['1', '1 · Comprensione'], ['2', '2 · Elaborazione'], ['3', '3 · Applicazione'], ['4', '4 · Transfer']], '4');
        const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => { const c = h('input', { type: 'checkbox', checked: g !== 0 }); c._g = g; return c; });
        const oraDa = h('input', { type: 'time', value: '15:00' }), oraA = h('input', { type: 'time', value: '19:00' });
        const sera = PianiAI.sceltaSera(oraA, false);
        const oreMax = h('input', { type: 'number', min: '0.5', max: '10', step: '0.5', value: '3', inputMode: 'decimal', 'aria-label': 'Ore al giorno', oninput: () => {
                const o = parseFloat(oreMax.value) || 3, l = Pianificatore.MATRICE_LIVELLI.find(c => o <= c.oreRealiMax);
                if (intensita.value !== '4')
                    intensita.value = String(l ? l.livello : 3);
                avvisiBio();
            } });
        const primary = h('input', { type: 'checkbox', checked: !!imp().gcalLeggiPrimary });
        const indice = h('textarea', { rows: 6, placeholder: 'Indice del libro (una riga per capitolo):\n1 Introduzione ..... 1\n2 La cellula ..... 15' });
        const fonti = h('input', { type: 'hidden', placeholder: 'PDF dalla Biblioteca, o id/link Drive separati da virgola', oninput: () => {
                const ids = fonti.value.split(/[,\s]+/).filter(Boolean), dei = Stato.tutti('libro').filter(l => !l.deleted && l.pdf.some(p => ids.includes(p.id)));
                if (libro && dei.length === 1 && tutti().some(l => l.id === dei[0].id))
                    libro.value = dei[0].id;
                esito.textContent = ids.length ? 'Fonti del piano: ' + (dei.map(l => l.nome).join(', ') || ids.length + ' PDF') + '.' : '';
            } });
        const scegliLibri = h('button.btn.neutro', { type: 'button', 'aria-label': 'Apri la Biblioteca per scegliere o aggiungere libri', onclick: async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); Biblioteca.apri(fonti, materia.value); } }, '📚');
        const usaLibro = (id) => {
            const l = tutti().find(x => x.id === id);
            fonti.value = indice.value = '';
            if (!l)
                return;
            const pdf = (l.pdf || []).map(p => p.id).filter(Boolean), ids = l.indicePdf ? [l.indicePdf] : pdf.length === 1 ? pdf : [];
            if (!ids.length && (l.indice || []).length)
                indice.value = testoIndiceLibro(l);
            else
                fonti.value = (ids.length ? ids : pdf).join(', ');
        };
        const usaMappato = () => { const l = libroMappato(libro ? libro.value : '', materia.value); if (!l)
            return; if (libro)
            libro.value = l.id; return indice.value = testoIndiceLibro(l); };
        const libro = libri.length ? campoLibro(tutti, l0 ? l0.id : '', { vuota: 'Nessuno', etichetta: 'Libro della Biblioteca del piano', materia: () => materia.value }) : null;
        if (libro)
            libro.addEventListener('change', () => usaLibro(libro.value));
        if (l0)
            usaLibro(l0.id);
        const profondita = selettore([['', 'Tutte le voci (più fini)'], ['1', 'Solo capitoli'], ['2', 'Capitoli e paragrafi'], ['3', 'Fino ai sottoparagrafi']], '');
        profondita.setAttribute('aria-label', 'Profondità dell’indice');
        const programma = h('textarea', { rows: 2, 'aria-label': 'Programma d’esame o syllabus', placeholder: 'Programma d’esame o syllabus (facoltativo): incollalo qui' });
        const senza = Dominio.senzaAI();
        const sommAI = h('summary'), scriviAI = () => { sommAI.textContent = 'Indice e AI · ' + (usaAI.checked ? 'mappa con l’AI' : 'senza AI'); };
        const usaAI = h('input', { type: 'checkbox', checked: !senza, disabled: senza, onchange: () => scriviAI() });
        scriviAI();
        const esito = h('div.tenue.piccolo');
        const intensita = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (' + c.oreRealiMin + '–' + c.oreRealiMax + ' h)']).concat([A.PERS_VOCE]), '2', function () {
            oreMax.max = this.value === '4' ? '14' : '10';
            oreMax.value = String(A.configPer(+this.value, parseFloat(oreMax.value)).oreRealiMax);
            avvisiBio();
        });
        const profilo = () => PianiAI.profiloSalvato() || Pianificatore.normalizzaProfilo({});
        const boxAvvisi = h('div.tenue.piccolo'), rigaProfilo = h('div.prof-riga');
        function avvisiBio() {
            const o = parseFloat(oreMax.value) || 3, g = A.guardia(+intensita.value, o, profilo());
            boxAvvisi.textContent = (g.livello !== g.richiesto ? '🛡 Livello ' + g.richiesto + ' → ' + g.livello + '. ' : '') + g.avvisi.join(' ')
                + (intensita.value !== '4' && o > 7 ? ' Oltre 7 h al giorno il piano si ferma a 7: per tenere le tue ore scegli «4 · Personalizzata» in Avanzate.' : '');
            const p = PianiAI.profiloSalvato();
            svuota(rigaProfilo);
            rigaProfilo.append(h('span.prof-riga-testo', null, p ? h('b', null, 'Profilo: ') : null, p ? Pianificatore.descriviProfilo(p) : 'Profilo di studio: te lo chiedo prima di creare il piano (7 tocchi, 1 minuto).'), h('button.btn-testo', { type: 'button', onclick: () => void PianiAI.chiediProfilo().then(avvisiBio) }, p ? 'Modifica' : 'Compila ora'));
        }
        let giorniFinale = null;
        const vincoli = () => {
            const m = codiceMateria(materia.value, perNome);
            return {
                materiaCodice: m, archetipo: Dominio.archetipoMateria(m), sorgentiDriveIds: fonti.value.split(/[,\s]+/).map(idDaLink).filter(Boolean),
                dataTarget: data.value, livelloPartenza: partenza.value, livelloObiettivo: (+obiettivo.value || 4),
                finestreSettimanali: giorni.filter(c => c.checked).map(c => ({ giornoSettimana: c._g, oraInizio: oraDa.value || '15:00', oraFine: oraA.value || '19:00' })),
                maxOreGiorno: parseFloat(oreMax.value) || 3, ...(giorniFinale != null ? { giorniFinale } : {}),
                ...(profondita.value ? { profonditaIndice: +profondita.value } : {}),
                ...(programma.value.trim() ? { programma: programma.value.trim().slice(0, 20000) } : {}),
                ...(sera.limite() ? { limiteSera: sera.limite() } : {}),
            };
        };
        const vincoliBP5 = () => {
            const v = vincoli(), p = profilo(), pers = intensita.value === '4';
            let l = +intensita.value;
            if (!pers)
                while (l < 3 && v.maxOreGiorno > Pianificatore.configLivello(l).oreRealiMax)
                    l++;
            const g = A.guardia(l, v.maxOreGiorno, p), cap = A.configPer(pers ? 4 : g.livello, v.maxOreGiorno).oreRealiMax;
            if (v.maxOreGiorno > cap && !pers)
                avviso('🛡 Ore/giorno ridotte a ' + cap + ' h: tetto del livello ' + g.livello + '. Per tenerle scegli «4 · Personalizzata» in Avanzate. ' + g.avvisi.join(' '), 8000);
            v.livelloIntensita = g.livello;
            v.profiloBio = p;
            v.maxOreGiorno = pers ? cap : Math.min(v.maxOreGiorno, cap);
            if (pers)
                v.personalizzata = true;
            return v;
        };
        const mostraRimedi = (f) => {
            svuota(esito);
            esito.append(h('div', null, '⛔ Piano critico: servono ' + f.oreNecessarie + ' h, disponibili ' + f.oreDisponibili + ' h. Nessuna chiamata AI fatta.' +
                (f.taglioSera ? ' Le finestre arrivano alle ' + f.taglioSera + ', ma il piano si ferma alle 21:30.' : '')));
            for (const r of f.rimedi)
                esito.append(h('button.btn.neutro', { onclick: () => {
                        if (r.livelloObiettivo)
                            obiettivo.value = String(r.livelloObiettivo);
                        if (r.maxOreGiorno) {
                            oreMax.value = String(r.maxOreGiorno);
                            oreMax.dispatchEvent(new Event('input'));
                        }
                        if (r.finestre && r.finestre[0]) {
                            oraDa.value = r.finestre[0].oraInizio;
                            oraA.value = r.finestre[0].oraFine;
                            oraA.dispatchEvent(new Event('input'));
                        }
                        if (r.limiteSera)
                            sera.accendi();
                        if (r.nuovaData)
                            data.value = r.nuovaData;
                        if (r.giorniFinale != null)
                            giorniFinale = r.giorniFinale;
                        avviso('Rimedio applicato: premi di nuovo «Crea».');
                    } }, r.testo));
        };
        let inCorso = false;
        const crea = async (sh) => {
            if (inCorso)
                return;
            inCorso = true;
            try {
                const v0 = vincoli();
                if (!v0.materiaCodice || !v0.dataTarget || !v0.finestreSettimanali.length) {
                    avviso(!v0.materiaCodice ? 'Scegli la materia del piano (o scrivine una nuova).' : 'Scegli la data e almeno un giorno.');
                    return;
                }
                if (!PianiAI.profiloSalvato() && !(await PianiAI.chiediProfilo(true))) {
                    esito.textContent = 'Piano non creato: compila il profilo o tocca «Salta» nel questionario.';
                    return;
                }
                avvisiBio();
                const v = vincoliBP5();
                if (!!imp().gcalLeggiPrimary !== primary.checked) {
                    const i = imp(), attiva = primary.checked;
                    i.gcalLeggiPrimary = attiva || undefined;
                    Stato.salva(i);
                    if (attiva && !Drive.collegato) {
                        i.gcalLeggiPrimary = undefined;
                        Stato.salva(i);
                        primary.checked = false;
                        avviso('Per leggere Google Calendar collega prima Google (Altro › Dati e backup): per ora il piano non ne terrà conto.', 7000);
                    }
                    else if (attiva && !(await Drive.ampliaPermessi())) {
                        i.gcalLeggiPrimary = undefined;
                        Stato.salva(i);
                        primary.checked = false;
                        avviso('Accesso in lettura a Google Calendar non concesso: il piano non terrà conto di «primary».', 6000);
                    }
                }
                esito.textContent = 'Calcolo la fattibilità (0 token)…';
                await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined');
                await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
                if (v.programma)
                    await caricaChunk('piano-programma.js', () => typeof ProgrammaPiano !== 'undefined');
                await Studio.pronto();
                if (!indice.value.trim() && !v.sorgentiDriveIds.length)
                    usaMappato();
                const crea = () => Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: usaAI.checked, testoIndice: indice.value, materia: nomeMateria(v.materiaCodice), titolo: PianiAI.titolo(v.materiaCodice, v.dataTarget) }));
                let r = await crea();
                if (!r.piano && r.fatt.stato !== 'critico' && !indice.value.trim() && usaMappato())
                    r = await crea();
                if (!r.piano) {
                    if (r.fatt.stato === 'critico')
                        mostraRimedi(r.fatt);
                    else {
                        esito.textContent = 'Per questa materia mi serve l’indice: incollalo qui sotto, un capitolo per riga, e tocca di nuovo Crea.';
                        const av = indice.closest('details');
                        if (av)
                            av.open = true;
                        indice.focus();
                        indice.scrollIntoView({ block: 'center' });
                    }
                    return;
                }
                if (r.fonte === 'ai' && r.struttura) {
                    try {
                        await caricaMotoreStudio();
                        const c = Copertura.analizza(r.piano.unita, r.struttura, { radice: Locale.radice, espandi: Locale.espandi });
                        if (c.avvisi.length)
                            r.piano.avvisiCopertura = c.avvisi;
                    }
                    catch (e) {
                        console.warn('Copertura non calcolata:', e);
                    }
                }
                const mc = v.materiaCodice, mn = nomi.get(mc);
                if (mn && !Stato.prendi('mat-' + mc))
                    Stato.salva({ id: 'mat-' + mc, type: 'materia', updatedAt: 0, codice: mc, nome: mn, colore: coloreMateria(mc) });
                A.conAvvisi(r.piano);
                PianiAI.salvaPiano(r.piano);
                annuncia(r);
                sh.chiudi();
                vaiStudio('piano', { piano: r.piano.id });
            }
            catch (e) {
                esito.textContent = 'Piano non creato: ' + IA.leggibile(e) + '.';
            }
            finally {
                inCorso = false;
            }
        };
        const stima = h('div.tenue.piccolo', null, senza ? 'Modalità 100% senza AI: mappa dall\'indice locale, 0 token.' : 'Con l\'AI: ~3.200 tok per blocco · 1–3 chiamate (catena genera). L\'indice resta la mappa; se l\'AI fallisce: indice locale, 0 token.');
        const sh = foglio({ titolo: '✨ Crea Piano Intelligente', etichettaSalva: 'Crea',
            corpo: h('div.modulo', null, h('div.gruppo.pai-base', null, libro ? riga('Libro', h('span', { style: { display: 'flex', gap: '6px' } }, libro, scegliLibri)) : h('div', null, indice, h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => scegliLibri.click() }, '📚 Aggiungi un libro'))), programma, riga('Materia', materia.el), riga('Data esame', data), riga('Ore al giorno', oreMax), riga('Giorni', h('span', null, ...giorni.map(c => h('label', { style: { marginRight: '6px' } }, c, GIORNI[c._g])))), rigaProfilo, boxAvvisi), h('details.pai-avanzate', null, h('summary', null, 'Avanzate (facoltative)'), h('div.gruppo', null, riga('Intensità', intensita), riga('Partenza', partenza), riga('Obiettivo', obiettivo)), h('div.gruppo', null, riga('Dalle', oraDa), riga('Alle', oraA), sera.el, riga('Leggi Google Calendar', h('label', null, primary, ' impegni di «primary» (solo lettura)'))), h('details.pai-indice', null, sommAI, libro ? indice : null, fonti, riga('Unità dall’indice', profondita), h('label', null, usaAI, ' Mappa gli argomenti con l\'AI'), stima)), esito, h('div.tenue.piccolo', null, 'Prima si calcola la fattibilità senza AI; se il piano è critico ti propongo i rimedi e non spendo token.')),
            salva: () => { crea(sh); return false; } });
        if (dalLibro && !l0) {
            for (let d = indice.closest('details'); d; d = d.parentElement.closest('details'))
                d.open = true;
            esito.textContent = 'Nessun libro nella Biblioteca: incolla l’indice qui sotto o aggiungi il libro con 📚 Biblioteca.';
        }
        avvisiBio();
        if (!navigator.webdriver || window.__aiutiAuto)
            setTimeout(() => conAiuti(() => Aiuti.uno('paiavanzate'), true), 700);
    }
    function descriviLetture(letture) {
        const rng = (p) => p.length > 1 ? p[0] + '–' + p[p.length - 1] : String(p[0]);
        return letture.map(l => '📖 ' + l.nome + ': ' + (l.ocr ? '[OCR ita+eng] ' : '') + (l.esito === 'scansione' ? 'PDF senza testo (scansione' + (l.ocr ? ', nulla di leggibile con l’OCR' : ', OCR non riuscito: serve la connessione la prima volta') + '): incolla l’indice in «Avanzate» per dividerlo in capitoli'
            : l.esito === 'bib' ? 'indice della Biblioteca, ' + l.voci + ' argomenti' + (l.scarto != null ? ', pagine del PDF = pagine del libro ' + (l.scarto >= 0 ? '+' : '') + l.scarto : '')
                : l.esito === 'assente' ? 'indice non trovato, piano sull’intero file: incolla l’indice in «Avanzate» per dividerlo in capitoli'
                    : 'indice ' + (l.esito === 'fine' ? 'in fondo, ' : '') + 'a pag. ' + rng(l.pagine) + ' del PDF, ' + (l.scarto == null ? 'scarto non stimabile (pagine stampate)' : 'scarto ' + (l.scarto >= 0 ? '+' : '') + l.scarto)
                        + ', ' + l.voci + ' voci' + (l.fine ? '; il contenuto finisce a pag. ' + l.fine + ' (' + (l.apparato === 'indice' ? 'poi l’indice' : l.apparato) + ')' : ''))).join(' · ');
    }
    function annuncia(r) {
        if (!r.piano)
            return;
        const pg = r.piano.programma;
        const lett = typeof MappaPiano !== 'undefined' ? descriviLetture(MappaPiano.letture()) : '';
        const testoProg = (pg ? ' · 📋 ' + (pg.applicato ? pg.escluse.length + ' unità fuori programma' : pg.motivo) : '') + (lett ? ' · ' + lett : '');
        avviso('🧠 Piano creato (' + r.piano.statoFattibilita + (r.piano.nota ? ' · ⚠ ' + r.piano.nota.slice(0, 200) : '') + ', fonte ' + (r.fonte === 'ai' ? 'AI · ' + r.chiamate + (r.chiamate > 1 ? ' chiamate' : ' chiamata') : 'indice locale · 0 token') + ')' + (r.segnali.attiva ? ' · +20% per le ipercorrezioni' : '') + (r.errore ? ' · AI non usata (' + IA.leggibile(r.errore) + '): piano dall\'indice locale' : '')
            + (r.piano.vincoliAI.personalizzata ? ' · Personalizzata, parametri L' : ' · L') + (r.piano.livelloIntensita || '?') + (r.piano.avvisiBio ? ' · 🛡 ' + r.piano.avvisiBio.join(' ') : '') + testoProg, lett ? 14000 : 9000);
    }
    return { apri };
})();
