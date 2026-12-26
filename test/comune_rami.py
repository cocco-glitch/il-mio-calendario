"""«Adesso» del layout nuovo (N59, utente 26/12/2026: «l'ordine stabilito dal piano»): l'atteso, calcolato qui dai piani e non da RamiGiorno, per home_rami e studio_rami."""
# {id, ora} dell'attività che deve stare in «Adesso», o null se tocca al motore. Prima di oggi non fatta per orario (senza orario in fondo, nell'ordine dei piani); poi la più vecchia rimasta
# indietro; di un argomento viene prima il livello più basso ancora da fare, se è di oggi o rimasto indietro (chi l'ha rimandato a dopo l'ha deciso: caso di D, 26/12). Ripassi e prove non cambiano argomento.
ATTESO = """() => { const g = ymd(oggi()), attivi = Studio.pianiAttivi().filter(p => !Studio.esamePassato(p)); if (!attivi.length) return null; const l = [];
  for (const p of [...Studio.pianiAttivi(), ...Studio.pianiVirtuali()]) for (const y of p.giorni) for (const v of y.voci) { if (!eStudio(v) || /~(DIP|OFF)~/.test(v.k)) continue;
    const prova = !!v.speciale; if (prova && (!voceAvviabile(v) || eRevisione(v) || Studio.svolta(v, p)) || !prova && Studio.stepFatto(v.k, p)) continue;
    l.push({ id: 'v|' + p.id + '|' + v.k, d: Studio.dataVoce(v, y, p.id), o: Studio.oraVoce(v, p.id) || '', u: !prova && !v.isRipassoFSRS && v.uid ? p.id + '|' + v.uid : '', liv: v.livelloCognitivo || 0, prova, t: v.t }); }
  const cmp = (a, b) => a < b ? -1 : a > b ? 1 : 0, og = l.filter(x => x.d === g).sort((a, b) => cmp(a.o || '99', b.o || '99')), ind = l.filter(x => x.d < g && !x.prova).sort((a, b) => cmp(a.d + (a.o || '99'), b.d + (b.o || '99')));
  const x = og[0] || ind[0]; if (!x) return null; return x.u ? l.filter(y => y.u === x.u && y.d <= g).sort((a, b) => a.liv - b.liv || cmp(a.d, b.d))[0] : x; }"""
# dove lo dicono le schermate: l'identificativo, non il titolo
IN_HOME = "() => document.querySelector('.rm-b.capo > .rm-apri')?.dataset.v || ''"
IN_GIORNO = "() => [...document.querySelectorAll('.rm-gg > .pros .rm-apri, .rm-rg.ora')].map(e => e.dataset.v || '')"


class Raccolta:
    """I difetti di molte schermate in un elenco solo. Un elenco vuoto non prova niente se nessuna schermata è stata guardata (26/12: un commento a metà riga
    annullava la raccolta di calendario_rami, verde a vuoto). Perciò esito() vuole il numero giusto di schermate e, alla fine, un difetto messo apposta: un
    pulsante vero rimpicciolito a 20 px, che deve passare dalla stessa strada degli altri."""
    def __init__(self, js, tieni=lambda x: True): self.js, self.tieni, self.n, self.male = js, tieni, 0, []
    def guarda(self, g, dove): self.n += 1; self.male += [dove + ': ' + x for x in g.evaluate(self.js) if self.tieni(x)]
    def esito(self, g, attese, sel='.rm button'):
        """(va bene, dettagli): `attese` = quante schermate dovevano essere guardate."""
        n, prima = self.n, list(self.male)
        messo = g.evaluate("q => { const e = [...document.querySelectorAll(q)].find(x => x.getBoundingClientRect().width); if (!e) return false; e.setAttribute('style', 'width:20px;min-width:0;max-width:20px;height:20px;min-height:0;max-height:20px;flex:none;padding:0'); return true; }", sel)
        self.guarda(g, 'spia'); visto = any('piccolo' in x for x in self.male[len(prima):]); self.n, self.male = n, prima
        return n == attese and messo and visto and not prima, [n, attese, 'difetto finto ' + ('visto' if visto else 'NON visto'), len(prima), prima[:8]]
# materiale vero per l’attività [id, lezione?, domande?]: senza, «Inizia» apre Studio e non fa partire il timer (D, 26/12)
PRONTO = """async ([id, lez, dom]) => { const [, pid, k] = id.split('|'), p = Studio.pkPiani().find(x => x.id === pid), v = p.giorni.flatMap(g => g.voci).find(x => x.k === k);
  if (lez) Stato.salva({ id: 'l-x', type: 'libro', updatedAt: 0, nome: 'Biologia generale', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ id: 'drv-lx', nome: 'Biologia.pdf', pagine: 10 }] });
  if (lez) Stato.salva({ id: 'lez-prova', type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-x', pagine: [1, 2], piano: k, titolo: 'Lezione pronta', livello: 'media', pos: 0, schermate: [1, 2].map(n => ({ concetto: 'Parte ' + n, pagine: [n], livello: 'media', testo: 'Testo della parte ' + n + ' [p. ' + n + '].', domande: [] })) });
  if (dom) Stato.salva({ id: 'qc-prova', type: 'qcreato', updatedAt: 0, creato: '2027-01-10T10:00:00', titolo: 'Domande pronte', argomento: 'Domande pronte', materia: 'Biologia', pianoId: pid, voceId: k, domande: [1, 2, 3, 4, 5, 6].map(n => ({ id: 'd' + n, t: 'mcq', c: 'Tema', d: 'Domanda ' + n + '?', o: ['Giusta', 'B', 'C', 'D', 'E'], r: 0, e: 'Perché sì.' })) });
  await Stato.scritto(); return v.livelloCognitivo; }"""
