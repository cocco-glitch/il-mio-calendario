"use strict";
const QuizCreato = (() => {
    function scheda(r, ritorno) {
        const MAX_TENTATIVI = CreaQuiz.interni.MAX_TENTATIVI;
        if (r.ripresa) {
            const v = visore(r.titolo);
            v.corpo.append(h('p', null, r.domande.length + ' pronte · ' + (r.daRivedere?.length || 0) + ' in coda'), h('button.btn', { onclick: () => { v.chiudi(); CreaQuiz.avvia(r.ripresa, r); } }, 'Riprendi generazione'));
            return;
        }
        if (r.minuti || r.applicazioni?.length || r.daRivedere?.length) {
            const v = visore(r.titolo);
            let occupato = false;
            const stato = h('p.tenue', { role: 'status' });
            const generaDomanda = async (nome, originale) => {
                if (occupato)
                    return;
                occupato = true;
                stato.textContent = 'Leggo le fonti…';
                try {
                    const fonti = await CreaQuiz.interni.fontiDi(r);
                    const tipo = originale && tipoQuiz(originale.domanda), altro = !!tipo && tipo !== 'mcq';
                    const extra = originale ? [nome, 'Riscrivi questa domanda: ' + originale.domanda.q, 'Problema da correggere: ' + originale.motivo].filter(Boolean).join('\n') : nome || '';
                    const aggiornato = await CreaQuiz.crea({ ...r, scheda: originale?.domanda.schedaQuiz ?? (nome && r.pianoSchede ? r.pianoSchede.findIndex(s => s.copertura === nome) : undefined), fonti, extra, nMcq: altro ? 0 : 1, nFill: tipo === 'fill' ? 1 : 0, nAbb: tipo === 'abbinamento' ? 1 : 0, nNum: tipo === 'num' ? 1 : 0 }, t => { stato.textContent = t; }, { quiz: r, applicazione: nome, sostituisci: originale?.domanda.id });
                    if (v.corpo.isConnected) {
                        v.chiudi();
                        CreaQuiz.apri(aggiornato);
                    }
                }
                catch (errore) {
                    stato.textContent = maiuscola(IA.leggibile(errore));
                }
                finally {
                    occupato = false;
                }
            };
            const codaRivedere = () => {
                const tutte = r.daRivedere || [];
                if (!tutte.length)
                    return [];
                const coda = tutte.filter(x => (x.tentativi || 0) < MAX_TENTATIVI), mano = tutte.filter(x => (x.tentativi || 0) >= MAX_TENTATIVI);
                const salva = (via, nuova) => {
                    const attuale = ArchivioQuiz.quiz(r.id);
                    if (!attuale || attuale.updatedAt !== r.updatedAt) {
                        avviso('Riapri il quiz aggiornato.');
                        return;
                    }
                    const aggiornato = { ...attuale, domande: nuova ? attuale.domande.concat(nuova) : attuale.domande, daRivedere: (attuale.daRivedere || []).filter(x => x.domanda.id !== via) };
                    void ArchivioQuiz.salvaQuiz(aggiornato);
                    v.chiudi();
                    CreaQuiz.apri(aggiornato);
                };
                const rigenera = async (b) => {
                    if (occupato)
                        return;
                    occupato = true;
                    b.disabled = true;
                    try {
                        const nuovo = await CreaQuiz.rigeneraTutte(r, t => { stato.textContent = t; });
                        if (v.corpo.isConnected) {
                            v.chiudi();
                            CreaQuiz.apri(nuovo, ritorno);
                        }
                    }
                    catch (e) {
                        stato.textContent = maiuscola(IA.leggibile(e));
                    }
                    finally {
                        occupato = false;
                        b.disabled = false;
                    }
                };
                return [
                    h('p.cq-coda', null, r.domande.length + '/' + (r.domande.length + tutte.length) + ' pronte' + (coda.length ? ' · ' + coda.length + ' in coda' : '') + (mano.length ? ' · ' + mano.length + ' da rigenerare o scrivere a mano' : '')),
                    tutte.length ? h('button.btn', { onclick: (e) => void rigenera(e.currentTarget) }, 'Rigenera tutte (' + tutte.length + ')') : null,
                    coda.length ? h('details', null, h('summary.piccolo', null, 'Perché sono in coda'), ...coda.map(x => h('p.piccolo', null, x.domanda.q + ' — ' + x.motivo + (x.tentativi ? ' · tentativo ' + x.tentativi + '/' + MAX_TENTATIVI : '')))) : null,
                    ...mano.map(x => h('div.gruppo', null, h('p', null, x.domanda.q), h('p.piccolo.tenue', null, 'Dopo ' + MAX_TENTATIVI + ' tentativi: ' + x.motivo), h('div.bottoni', null, x.domanda.coppieOk ? null : h('button.chip', { onclick: () => Editor.apri(x.domanda, r.id, nuova => { if (nuova)
                            salva(x.domanda.id, nuova); }, true) }, 'Scrivila tu'), h('button.chip', { onclick: () => salva(x.domanda.id) }, 'Elimina')))),
                ];
            };
            const modalita = selettore([['neuro', 'Allenamento'], ['esame', 'Simulazione esame']], 'neuro');
            const sessioni = [['0', 'Quiz intero']];
            const perSessione = Math.max(1, Math.floor((r.minuti || 10) / 2));
            if (r.domande.length > perSessione)
                for (let i = 0; i < r.domande.length; i += perSessione)
                    sessioni.push([String(i + 1), 'Domande ' + (i + 1) + '–' + Math.min(r.domande.length, i + perSessione)]);
            const sessione = selettore(sessioni, '0');
            const kc = CategoriaQuiz.conta(r.domande), filtroCat = selettore([['', 'Tutte (' + r.domande.length + ')'], ['P', 'Solo prioritarie (' + (kc.P + kc.senza) + ')'], ['R', 'Solo raffinamento (' + kc.R + ')']], '');
            const modifica = (d) => Editor.apri(d, r.id, nuova => {
                if (!nuova)
                    return;
                if (Stato.prendi(r.id)?.updatedAt !== r.updatedAt) {
                    avviso('Riapri il quiz aggiornato.');
                    return;
                }
                const aggiornato = { ...r, domande: r.domande.filter(x => x.id !== d.id),
                    daRivedere: [...(r.daRivedere || []), { domanda: nuova, motivo: 'Contenuto modificato manualmente.' }] };
                void ArchivioQuiz.salvaQuiz(aggiornato);
                v.chiudi();
                CreaQuiz.apri(aggiornato);
            }, true);
            v.corpo.append(h('div.pagina', null, stato, r.misure?.length ? h('details', null, h('summary', null, 'Richieste AI · ' + r.misure.reduce((n, m) => n + m.caratteri, 0) + ' caratteri totali · circa ' + r.misure.reduce((n, m) => n + Math.ceil(m.caratteri / 4), 0) + ' token'), ...r.misure.map((m, i) => h('p', null, (i + 1) + '. ' + m.fase + ' · ' + m.caratteri + ' caratteri · circa ' + Math.ceil(m.caratteri / 4) + ' token'))) : null, r.pianoSchede?.length ? h('section', null, h('h3', null, 'Piano confermato'), ...r.pianoSchede.map((s, i) => h('p', null, s.micro + ' · ' + s.priorita + ' · ' + s.copertura + ' · ' + r.domande.filter(d => d.schedaQuiz === i).length + '/' + (s.multiple + s.completamenti) + ' pronte'))) : null, r.applicazioni?.length ? h('section', null, h('h3', null, 'Mappa delle applicazioni'), ...r.applicazioni.map(nome => {
                const pronte = r.domande.filter(d => d.applicazione === nome);
                const sospese = (r.daRivedere || []).filter(x => x.domanda.applicazione === nome);
                return h('details', null, h('summary', null, nome + ' · ' + (pronte.length ? 'Coperta' : 'Scoperta')), h('p', null, pronte.length + ' pronte · ' + sospese.length + ' in coda'), pronte.length ? null : h('button.btn', { onclick: () => generaDomanda(nome) }, 'Aggiungi una domanda su questa applicazione'), ...pronte.map(d => h('p', null, d.q)), ...sospese.map(x => h('p', null, x.domanda.q + ' · ' + x.motivo)));
            })) : null, ...codaRivedere(), r.domande.length ? h('details', null, h('summary', null, 'Anteprima e banca delle domande'), ...r.domande.map(d => h('details', null, h('summary', null, CategoriaQuiz.chip(d, true), ' ', d.q), h('p', null, d.coppieOk ? d.show : (d.o || d.a || []).join(' · ')), h('p', null, Array.isArray(d.e) ? d.e.join(' ') : d.e), h('p', null, d.r), d.coppieOk ? null : h('button.chip', { onclick: () => modifica(d) }, 'Modifica domanda'), h('button.chip', { onclick: () => generaDomanda(d.applicazione, { domanda: d, motivo: 'Genera una variante dello stesso livello.' }) }, 'Rigenera domanda pronta'))), h('button.chip', { onclick: () => QuizApp.esporta(r.domande, 'tutti', r.titolo, Dominio.archetipoMateria(r.materia)) }, 'Esporta quiz')) : null, r.domande.length ? h('label', null, 'Modalità', modalita) : null, sessioni.length > 1 ? h('label', null, 'Sessione', sessione) : null, kc.R && kc.P + kc.senza ? h('label', null, 'Categoria', filtroCat) : null, r.domande.length ? h('button.btn', { onclick: () => {
                    v.chiudi();
                    const inizio = Number(sessione.value), scelte = filtroCat.value ? CategoriaQuiz.filtra(r.domande, filtroCat.value) : r.domande;
                    CreaQuiz.tentativo(r, inizio ? scelte.slice(inizio - 1, inizio - 1 + perSessione) : scelte, modalita.value === 'esame' ? 'esame' : 'neuro', ritorno);
                } }, 'Inizia con ' + r.domande.length + ' domande pronte') : null));
        }
    }
    return { scheda };
})();
