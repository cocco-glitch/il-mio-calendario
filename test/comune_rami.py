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


# «La pagina scorre di lato», una misura sola per le sei prove del layout (condizioni di D, 27/12). scrollWidth e clientWidth sono interi: in WebKit a 414 px e testo 1,3 la pagina è larga 318,46
# e dice 319 su 318 anche se niente si sposta. Perciò 1) si prova a spostarla, soglia mezzo pixel; 2) a parte, nessun elemento passa il bordo destro di main di più di 1 px, fuorché
# dentro una striscia che scorre apposta: questa vede anche ciò che un contenitore taglia (overflow clip o hidden), dove la prima non può accorgersene.
LATO = """() => { const o = [], m = document.querySelector('main'), bordo = m.getBoundingClientRect().right;
  for (const [n, e] of [['la pagina', document.scrollingElement], ['main', m]]) { const p = e.scrollLeft; e.scrollTo({ left: 9999, behavior: 'instant' }); const x = e.scrollLeft; e.scrollTo({ left: p, behavior: 'instant' }); if (x >= .5) o.push(n + ' scorre di lato di ' + x + ' px: ' + e.scrollWidth + ' su ' + e.clientWidth); }
  const striscia = e => { for (let q = e.parentElement; q && q !== m; q = q.parentElement) if (/auto|scroll/.test(getComputedStyle(q).overflowX) && q.scrollWidth > q.clientWidth) return true; return false; };
  for (const e of m.querySelectorAll('*')) { const b = e.getBoundingClientRect(); if (b.width && b.height && b.right > bordo + 1 && !striscia(e)) o.push('oltre il bordo di ' + (b.right - bordo).toFixed(2) + ' px: ' + (e.getAttribute('class') || e.id || e.tagName) + ' ' + e.textContent.slice(0, 20)); }
  return o; }"""
NUMERI = """() => { const m = document.querySelector('main'), p = m.scrollLeft, L = m.getBoundingClientRect(); m.scrollTo({ left: 9999, behavior: 'instant' }); const x = m.scrollLeft; m.scrollTo({ left: p, behavior: 'instant' });
  let d = null; for (const e of m.querySelectorAll('*')) { const b = e.getBoundingClientRect(); if (b.width && b.height && !e.closest('.rm-str') && (!d || b.right > d[0])) d = [b.right, e.getAttribute('class') || e.tagName]; }
  return { scrollWidth: m.scrollWidth, clientWidth: m.clientWidth, scrollLeft: x, main: +L.width.toFixed(2), piuADestra: d && [+(d[0] - L.right).toFixed(2), d[1]] }; }"""
FINTO = """x => { const m = document.querySelector('main'), e = document.createElement('div'); e.id = 'finto'; m.append(e); const z = m.getBoundingClientRect().width / m.clientWidth, sx = (e.getBoundingClientRect().left - m.getBoundingClientRect().left) / z; e.style.cssText = 'flex:none;max-width:none;height:1px;width:' + (m.clientWidth - sx + x) + 'px'; }"""


def con_lato(js):
    """I difetti di una schermata più le due misure di LATO."""
    return '() => [...(%s)(), ...(%s)()]' % (js, LATO)


def di_lato(g, viste, larghezze=((414, 1.3),), temi=('chiaro', 'scuro')):
    """(va bene, righe). Per ogni vista (nome, funzione che la apre) stampa i numeri ANCHE se va tutto bene, poi mette un elemento finto di 2 e di 20 px di troppo: le due misure devono vederlo."""
    righe, bene = [], True
    for w, sc in larghezze:
        for tema in temi:
            g.set_viewport_size({'width': w, 'height': 896}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, sc])
            for nome, apri in viste:
                apri(); male = g.evaluate(LATO); num = g.evaluate(NUMERI); visti = []
                for x in (2, 20): g.evaluate(FINTO, x); t = g.evaluate(LATO); visti.append([x, any('main scorre' in q for q in t), any('oltre il bordo' in q and 'finto' in q for q in t)]); g.evaluate("() => document.getElementById('finto').remove()")
                ok = not male and all(a and b for _, a, b in visti); bene = bene and ok; righe.append([w, sc, tema, nome, num, visti, male])
                print('  misura di lato %d x%s %s %s: %s, finti visti %s%s' % (w, sc, tema, nome, num, visti, '' if ok else ' <-- ' + str(male)))
    return bene, [r for r in righe if r[6] or not all(a and b for _, a, b in r[5])]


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
