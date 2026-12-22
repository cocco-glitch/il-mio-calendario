// 07-chiusura.ts — Chiusura serale della giornata in 2 minuti (v0.13, tattica T28).
//
// Dalle 19:00 compare in cima a Oggi il riquadro "Chiudi la giornata" (finché non la chiudi).
// Tre tocchi: step di oggi (fatti / da spostare a domani), ripasso serale fatto, concentrazione 1–5
// e ore di sonno della notte scorsa. Si salva nel record 'giorno' (id 'g-YYYY-MM-DD').
// Gli step lasciati indietro si spostano con Studio.sposta (i progressi restano).

interface Giorno extends Rec {
  type: 'giorno';
  data: string;
  sonno?: number;           // ore dormite la notte prima
  focus?: number;           // concentrazione 1–5
  ripassoSerale?: boolean;
  chiuso?: boolean;
  spostati?: string[];      // step spostati a domani dalla chiusura
  nota?: string;
  // fusione F5a (rituali del mattino)
  mattino?: boolean; energia?: number; ora?: string; dove?: string; intenzione?: string;
}

const Giornata = {
  rec(k = ymd(new Date())): Giorno { return Stato.prendi<Giorno>('g-' + k) || { id: 'g-' + k, type: 'giorno', updatedAt: 0, data: k }; },
  /** Il giorno che si chiude adesso: tra le 00:00 e le 04:59 quello prima, se non è già chiuso (22/12: chiudeva quello appena iniziato). */
  daChiudere(): Date { const ieri = piuGiorni(oggi(), -1); return new Date().getHours() < 5 && !Giornata.rec(ymd(ieri)).chiuso ? ieri : oggi(); },
  oraDiChiudere(): boolean { const d = Giornata.daChiudere(); return (new Date().getHours() >= 19 || !stessoGiorno(d, oggi())) && !Giornata.rec(ymd(d)).chiuso; },
};


/** Fusione F5a: il foglio della chiusura sta nel chunk rituali.js (Rituali.chiusura), insieme al mattino e al richiamo serale. */
function apriChiusura(): void { conRituali(R => R.chiusura()); }
function conRituali(f: (r: typeof Rituali) => void, zitto = false): void {
  caricaChunk('rituali.js', () => typeof Rituali !== 'undefined').then(() => f(Rituali), (e: Error) => { if (!zitto) avviso('Rituali non disponibili: ' + e.message); });
}
/** Rituale del mattino dentro «Adesso» (niente riquadro in più: Studia ora e Ripassa restano in cima, v0.59): la mattina (5–12), finché
 *  non fai il punto, «Inizia la giornata»; dopo, fino alle 20, l'intenzione del giorno. */
function rigaRituali(): HTMLElement | null {
  const g = Giornata.rec(), o = new Date().getHours();
  // 19/12 (unslop, testi): una riga sola, il tasto dice cosa e quanto; il resto lo spiega il foglio che apre
  const riga = (testo: string, ic: string, aria: string, f: () => void) => h('div.rituale', null,
    h('button.btn-testo', { type: 'button', 'aria-label': aria, onclick: f }, icona(ic, 18), ' ' + testo));   // «2 minuti» nell'etichetta e nel foglio (19/12: la riga sta nel titolo di «Adesso»)
  if (o >= 5 && o < 12 && !g.mattino) return riga('Inizia la giornata', 'tazza', 'Inizia la giornata: sonno, energia, quando e dove studi (2 minuti)', () => conRituali(R => R.apriMattino()));
  // dalle 19, finché non la chiudi, «Chiudi la giornata» sta qui (prima un riquadro a parte, nascosto di serie)
  if (Giornata.oraDiChiudere()) return riga('Chiudi la giornata', 'luna', 'Chiudi la giornata: cosa hai fatto, cosa slitta, come stai (2 minuti)', apriChiusura);
  return g.intenzione && o < 20 ? h('p.tenue.piccolo.intenzione', null, g.intenzione) : null;
}

/** Statistiche: sonno e concentrazione rispetto ai punteggi dei quiz fatti lo stesso giorno. */
function sezioneSonno(): HTMLElement | null {
  const giorni = Stato.tutti<Giorno>('giorno').filter(g => g.sonno || g.focus);
  if (giorni.length < 3) return null;
  const punteggi: Record<string, number[]> = {};
  for (const p of Stato.tutti<Progresso>('progresso')) if (p.data && p.punteggio != null) (punteggi[p.data] = punteggi[p.data] || []).push(p.punteggio);
  const media = (l: number[]) => l.length ? Math.round(l.reduce((a, b) => a + b, 0) / l.length) : null;
  const gruppo = (f: (g: Giorno) => boolean) => media(giorni.filter(f).flatMap(g => punteggi[g.data] || []));
  const pocoSonno = gruppo(g => !!g.sonno && g.sonno < 7), sonnoOk = gruppo(g => !!g.sonno && g.sonno >= 7);
  const focusAlto = gruppo(g => !!g.focus && g.focus >= 4), focusBasso = gruppo(g => !!g.focus && g.focus <= 2);
  return h('section.card', null, h('h2.card-titolo', null, 'Sonno, concentrazione e risultati'),
    h('div.numeri', null, numero(pocoSonno != null ? pocoSonno + '%' : '—', 'con < 7 h di sonno'), numero(sonnoOk != null ? sonnoOk + '%' : '—', 'con ≥ 7 h')),
    h('div.numeri', null, numero(focusBasso != null ? focusBasso + '%' : '—', 'concentrazione 1–2'), numero(focusAlto != null ? focusAlto + '%' : '—', 'concentrazione 4–5')),
    h('div.tenue.piccolo', null, 'Media dei punteggi dei quiz fatti in quei giorni (' + giorni.length + ' giornate chiuse). È una correlazione sui tuoi dati, non una prova: più giornate chiudi, più è affidabile.'));
}
