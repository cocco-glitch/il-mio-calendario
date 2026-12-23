// 07-svolti.ts — 23/12/2026. Sta nel chunk piano-schede.js solo finché non c'è ricalcola.js (passo 2): app.js e i chunk del piano sono al tetto.
/** 23/12: il lavoro svolto nei materiali di studio (Materiali), per «Ricalcola» (passa a ricalcola.js col passo 2: app.js è al tetto). Risposte e carte valgono dal loro ultimo giorno, non da modifiche dopo. */
function svolti(l: { t: string; id: string; u: string }[]): Svolto[] {
  const quando = (g: string | undefined, r: Rec) => g ? Math.min(r.updatedAt, daYmd(g).getTime() + 864e5 - 1) : 0, per = new Map<string, { tt: number[]; due?: string }>();
  for (const v of Carte.voci()) { const m = Carte.mem(v), c = per.get(v.c.mazzo) || { tt: [] }; c.tt.push(m ? quando(m.ultimo, m) : 0); if (m && !(c.due! < m.due)) c.due = m.due; per.set(v.c.mazzo, c); }
  return l.filter(m => m.u && m.t !== 'app').map(({ t, id, u }) => {
    const c = per.get(id), tt = t === 'lez' ? partiViste(Stato.prendi<LezioneRec>(id)!) : c ? c.tt : (ArchivioQuiz.quiz(id)?.domande || []).map(d => { const s = Stato.prendi<StatQ>('sq-' + d.id); return s?.n ? quando(s.ultima, s) : 0; });
    return { t, u, tt: tt.filter(Boolean), tot: tt.length, due: c?.due };
  });
}
