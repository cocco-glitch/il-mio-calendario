// 07-esportamazzo.ts — mazzo di flashcard per Anki e Quizlet, uscito da backup.js il 22/12/2026 (era pieno); ospite di carte-pilota.js. Test: k13_anki_cloze.py.
/** Mazzo di flashcard per Anki/Quizlet (spostato qui dalla Preparazione per il peso dei chunk). K-13: le carte a completamento
 *  vanno in un secondo file per il tipo «Cloze» di Anki, con {{c1::…}} al posto di {{…}} (tutti i buchi in c1: una sola carta
 *  che li nasconde insieme, come nell'app). Nome del file senza caratteri vietati. */
function esportaMazzo(m: Mazzo): number {
  const riga = (a: string[]) => a.map(x => (x || '').replace(/[\t\r\n]+/g, ' ')).join('\t'), carte = Carte.carteDi(m.id);
  const nome = (m.nome || '').replace(/[\\/:*?"<>|\x00-\x1f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80) || 'Mazzo';
  const salva = (righe: string[], file: string) => (h('a', { download: file + '.txt',
    href: URL.createObjectURL(new Blob([righe.join('\n')], { type: 'text/plain' })) }) as HTMLAnchorElement).click();
  const base = carte.filter(c => c.tipo !== 'cloze').map(c => riga([c.f, c.r]));
  const buchi = carte.filter(c => c.tipo === 'cloze').map(c => riga([c.f.replace(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g, '{{c1::$1}}'), c.r]));
  if (base.length || !buchi.length) salva(['#separator:tab', '#html:false', '#columns:Fronte\tRetro', ...base], nome);
  if (buchi.length) salva(['#separator:tab', '#html:false', '#notetype:Cloze', '#columns:Testo\tExtra', ...buchi], nome + ' (completamento)');
  if (base.length && buchi.length) avviso('Scaricati 2 file: «' + nome + '» (carte base) e «' + nome + ' (completamento)» da importare in Anki con il tipo «Cloze».');
  return (base.length || !buchi.length ? 1 : 0) + (buchi.length ? 1 : 0);
}
