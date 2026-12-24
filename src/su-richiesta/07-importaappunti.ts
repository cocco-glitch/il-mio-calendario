// 07-importaappunti.ts — import degli appunti da Drive, uscito da 07-appunti.ts il 22/12/2026 (app.js era pieno); ospite di biblioteca-appunti.js.
// Test: appunti.py, u094_appunti_conflitto.py.
/** Importa file .md/.txt da Drive (o una cartella, ricorsiva): un file = un appunto; reimportare aggiorna lo stesso.
 *  U-094: se l'appunto è stato modificato nell'app dopo l'ultimo import, prima si salva la versione dell'app come appunto a sé
 *  («… (modifiche nell'app, data)»), poi l'originale prende il testo di Drive. `conflitti[0]` conta queste copie. */
async function appuntiDaDrive(voci: { id: string; name: string; mimeType?: string }[], percorso = '', conflitti = [0], D = Drive.per()): Promise<number> {
  let n = 0;
  for (const v of voci) {
    if (v.mimeType === 'application/vnd.google-apps.folder') { n += await appuntiDaDrive(await D.elencaCompleti(v.id), percorso + ' ' + v.name, conflitti, D); continue; }
    if (!/\.(md|markdown|txt)$/i.test(v.name)) continue;
    let testo = (await D.scaricaTesto(v.id)).replace(/^\uFEFF/, '').replace(/\r/g, '');
    let titolo = v.name.replace(/\.(md|markdown|txt)$/i, '');
    const t1 = /^#\s+(.+)\n+/.exec(testo); if (t1) { titolo = t1[1].trim(); testo = testo.slice(t1[0].length); }
    let a = Appunti.tutti().find(x => x.fonte && x.fonte.id === v.id) || Appunti.nuovo({ fonte: { id: v.id } });
    if (a.testo === testo && a.titolo === titolo) continue;
    const f = a.fonte!, mio = a.testo.trim() !== '' && (f.h ? f.h !== Appunti.firma(a.titolo, a.testo) : !!f.agg && a.updatedAt > daYmd(f.agg).getTime() + 864e5);
    const c = mio ? Appunti.nuovo({ alt: a.id, titolo: a.titolo + ' (modifiche nell’app, ' + dataBreve(new Date()) + ')', testo: a.testo, riassunto: a.riassunto, sub: a.sub, micro: a.micro, subMano: a.subMano }) : null;
    a = { ...a, titolo, testo, fonte: { id: v.id, agg: ymd(new Date()), h: Appunti.firma(titolo, testo) } };
    const col = Carte.collega(titolo, percorso).sub ? Carte.collega(titolo, percorso) : Carte.collega(v.name.replace(/\.(md|markdown|txt)$/i, ''), percorso); if (col.sub) { a.sub = col.sub; a.micro = col.micro; }
    Stato.salva(a); Appunti.sincronizzaCarte(a); n++;
    if (c) { Stato.salva(c); Appunti.sincronizzaCarte(c); conflitti[0]++; }   // dopo: 24/12, le righe che il file non ha più passano di qua con i loro ripassi, le altre non si doppiano
  }
  return n;
}
