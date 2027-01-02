// 07-studiaora.ts — "Studia ora": in app.js restano solo tipi, agganci e il riquadro di Oggi.
// Blocco 4 (motore unificato): composizione (MotoreStudio, livelli 1–6), fogli e preferenze stanno nel chunk
// strumenti-quiz.js (07-motorestudio.ts, 07-studiaoraui.ts). La sessione è un record 'sessioneora' sincronizzato ('sessione' è del Timer).

interface AmbitoSessione { materia: string; step?: string; micro?: string; concetto?: string; }
interface VoceSessione { tipo: 'ripasso' | 'carte' | 'quiz' | 'appunto' | 'piano' | 'freddo' | 'scheda' | 'errore' | 'pausa' | 'richiamo' | 'concetti';
  con?: string[]; ids?: string[]; titolo: string; sotto: string; min: number; k?: string; id?: string; fatto?: boolean;
  /** blocco 4: metodo, livello e motivo reale; avviata (ms) e secondi impiegati per imparare le durate */ metodo?: MetodoS; livello?: number; motivo?: string; avviata?: number; sec?: number;
  scelta?: string; esclusa?: string; minPrevisti?: number; quizSessione?: string; esitoQuiz?: string; richiamo?: string; budgetVoce?: number; secondiIniziali?: number; }
interface SessioneRec extends Rec { type: 'sessioneora'; inizio: number; minuti: number; obiettivo: string; voci: VoceSessione[]; esclusi?: { titolo: string; perche: string }[]; pref?: PrefMetodi; chiusa?: number;
  pausaDal?: number; attiva?: number; focus?: number; minutiRimanenti?: number; differite?: VoceSessione[]; ambito?: AmbitoSessione; }
/** Sessione aperta (la più recente non chiusa). */
function sessioneAperta(): SessioneRec | undefined { return Stato.tutti<SessioneRec>('sessioneora').filter(s => !s.chiusa).sort((a, b) => b.inizio - a.inizio)[0]; }
function voceDaRiprendere(s:SessioneRec):number {const i=s.attiva,v=i===undefined?undefined:s.voci[i];return v && !v.fatto && !v.esclusa?i!:s.voci.findIndex(v=>!v.fatto && !v.esclusa);}
function apriStudiaOra(): void { void Studio.pronto().then(() => conMotoreStudio(() => StudiaOraUI.scegli())); }
function apriSessione(): void { conMotoreStudio(() => StudiaOraUI.sessione()); }
function apriPreparazione(p?: PkPiano): void {
  conMotoreStudio(() => { void Promise.all([caricaChunk('preparazione.js', () => typeof Preparazione !== 'undefined'), Studio.pronto()]).then(() => Preparazione.apri(p)).catch(e => avviso(String(e))); });
}
function statoOggi(el: HTMLElement): HTMLElement {
  void caricaChunk('preparazione.js', () => typeof Preparazione !== 'undefined').then(() => Preparazione.riempiOggi(el)).catch(e => console.warn('Preparazione', e)); return el;
}

let iniziata = -1e9;   // quando si è toccato «Inizia» (performance.now)
/** Riquadro in cima a Oggi. */
function widgetStudiaOra(): HTMLElement {
  const s = sessioneAperta();
  if (s) {
    const prossima = s.voci[voceDaRiprendere(s)], fatte = s.voci.filter(v => v.fatto && !v.esclusa).length;
    const c = h('section.card.adesso', null, h('button.btn.studia-ora', { onclick: apriSessione }, '▶ Sessione in '+(s.pausaDal!==undefined?'pausa':'corso')+' · ' + fatte + '/' + s.voci.filter(v=>!v.esclusa).length),
      prossima ? h('div.tenue.piccolo', { style: { marginTop: '6px' } }, 'Prossima: ' + prossima.titolo) : null,
      quizDaRiprendere(), h('button.btn-testo', { onclick: () => apriPreparazione() }, 'Preparazione'));
    if (performance.now() - iniziata < 1000) riposa(c);   // 24/12: nata sotto il dito da «Inizia»: il secondo tocco apriva «Preparazione»
    return statoOggi(c);
  }
  // v0.58: card «Adesso» — cosa fare ora in una riga, durata stimata e [Inizia] che avvia subito la sessione (2 tocchi da app chiusa)
  // Il riassunto (2 composizioni della sessione) si calcola dopo il disegno: Oggi resta nel budget dei tempi (prestazioni.py).
  const durata = h('span'), riassunto = h('div.tenue.piccolo.adesso-riassunto', null, '…');   // 19/12 sera: una riga (Oggi ≤ 719 px), il testo intero in title
  const inizia = () => { iniziata = performance.now(); return conMotoreStudio(() => StudiaOraUI.studia()); };
  const btn = h('button.btn.studia-ora', { onclick: inizia }, '▶ Inizia');
  caricaMotoreStudio().then(() => setTimeout(() => {   // dopo il disegno: Oggi resta nel budget dei tempi
    if (!riassunto.isConnected) return;
    const a = StudiaOraUI.adesso(), vuoto = !a.minuti && !a.prova;
    const scrivi = (): void => {
      riassunto.textContent = riassunto.title = a.riassunto; if (vuoto) { riassunto.remove(); btn.textContent = '▶ Studio libero'; }   // 19/12: «Niente in scadenza…» non portava a nessuna azione; una riga a 375 px (il timer parte comunque)
      else if (a.minuti) durata.textContent = ' · ' + a.minuti + ' min';
    };
    // 28/12: vuoto per il motore non è «niente da fare»: le lezioni dei piani AI non passano da lì (test/lezioni_da_fare.py)
    if (vuoto) caricaControlliSessione().then(() => SessioneStudioUI.adesso(btn, riassunto) || scrivi()).catch(scrivi); else scrivi();
  }, 0), (e: Error) => { riassunto.textContent = '⚠️ ' + e.message; });
  // 19/12 (Oggi ≤ 719 px): «Inizia/Chiudi la giornata» sta nella riga del titolo; l'intenzione del mattino resta una riga sua
  const rit = rigaRituali(), inTesta = rit?.classList.contains('rituale');
  return h('section.card.adesso', null,
    h('div.adesso-testa', null, h('b', null, 'Adesso'), durata, inTesta ? rit : null),   // esame e ritardo stanno nelle tessere del riepilogo (19/12)
    riassunto, quizDaRiprendere(), inTesta ? null : rit,
    h('div.bottoni', null, lungo(btn, () => [
      { t: 'Scegli quanto tempo hai', ic: 'cronometro', f: () => apriStudiaOra() },
      { t: 'Ripassa le flashcard', ic: 'carte', f: () => vaiStudio('carte') },
      { t: 'Rivedi gli errori', ic: 'avvertenza', f: () => vaiStudio('errori') },
      { t: 'Studio libero con timer', ic: 'cronometro', f: () => Timer.avvia({ titolo: 'Studio libero' }) },
      { t: 'Simulazione d\'esame', ic: 'quiz', f: () => nuovaSimulazione() },
      { t: 'Richiamo serale', ic: 'luna', f: () => conRituali(R => R.apriSerale()) }], 'Studia ora'),
      h('button.btn-testo', { onclick: apriStudiaOra }, 'Altra durata')));   // 19/12: «Preparazione» dalla tessera dell'esame (e dal Piano)
}

/** v0.58: esame più vicino (oggi compreso) e stato rispetto al piano. */
/** v0.60: giorni al prossimo esame se la «Modalità esame» è attiva (≤ 21 giorni, non spenta), altrimenti null. */
/** F4 (S9): esami noti = record 'esame' + data d'esame dei piani generati attivi (letta dal piano, nessun record nuovo). */
function esamiNoti(): { id?: string; nome: string; data: string; materie?: string[] }[] {
  const es: { id?: string; nome: string; data: string; materie?: string[] }[] = Stato.tutti<Esame>('esame').filter(x => !x.deleted).map(x => ({ id: x.id, nome: x.nome || 'Esame', data: x.data, materie: x.materie }));
  for (const p of Studio.pianiAttivi() as (PkPiano & { generato?: { esame?: string } })[]) {
    const d = p.generato && p.generato.esame; if (d && !es.some(e => e.data === d)) es.push({ nome: p.titolo || 'Esame del piano', data: d });
    // U-054: anche la data d'esame di un piano AI (prima non valeva per Oggi, modalità esame e ritenzione dei ripassi)
    const v = (p as { origine?: string; vincoliAI?: { dataTarget?: string; materiaCodice?: string } }).origine === 'ai_neuro' ? (p as { vincoliAI?: { dataTarget?: string; materiaCodice?: string } }).vincoliAI : undefined;
    if (v && v.dataTarget && !es.some(e => e.data === v.dataTarget)) es.push({ nome: v.materiaCodice ? nomeMateria(v.materiaCodice) : p.titolo || 'Esame del piano', data: v.dataTarget, materie: v.materiaCodice ? [v.materiaCodice] : undefined });
  }
  return es;
}
function modalitaEsame(): number | null {
  if ((imp() || {} as Impostazioni).modoEsame === 'no') return null;
  const gg = esamiNoti().map(x => giorniA(x.data)).filter(n => n >= 0);
  const m = gg.length ? Math.min(...gg) : Infinity;
  return m <= 21 ? m : null;
}
