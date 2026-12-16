// =====================================================================
// 07-quizestrai.ts — chunk quiz-estrai.js (R5, 16/12/2026: spazio in app.js per la foto della pagina nei quiz).
// Estrae le domande di un quiz HTML del motore (qualsiasi versione) in un iframe isolato; Banca.estraiDaHtml lo carica al primo uso.
// =====================================================================
/** Estrae le domande da un quiz HTML (qualsiasi versione del motore) in un iframe isolato. */
function estraiQuizHtml(html: string, sk: string): Promise<{ domande: DomB[]; immagini: Record<string, string> }> {
  return new Promise((ok, ko) => {
    if (!/var q\s*=\s*\{\s*questions/.test(html)) { ko(new Error('Formato del quiz non riconosciuto.')); return; }
    const spia = '<script>setTimeout(function(){try{var q=window.__q,I=window.__img||{};parent.postMessage({imc:"banca-estratta",q:JSON.parse(JSON.stringify(q)),img:JSON.parse(JSON.stringify(I))},"*")}catch(e){parent.postMessage({imc:"banca-estratta",errore:String(e)},"*")}},50)<\/script>';
    const src = html.replace(/var q\s*=\s*\{\s*questions/, 'var q=window.__q={questions').replace(/var IMG\s*=/, 'var IMG=window.__img=')
      .replace(/<\/body>(?![\s\S]*<\/body>)/i, spia + '</body>');
    const fr = iframeQuiz('iframe', { sandbox: 'allow-scripts', style: { display: 'none' } }, /<\/body>/i.test(html) ? src : src + spia);   // U-040
    const t = setTimeout(() => { fine(); ko(new Error('Estrazione non riuscita (tempo scaduto).')); }, 8000);
    const ascolta = (e: MessageEvent) => {
      if (e.source !== fr.contentWindow || !e.data || e.data.imc !== 'banca-estratta') return;
      fine();
      if (e.data.errore || !e.data.q || !e.data.q.questions) { ko(new Error('Estrazione non riuscita.')); return; }
      const imm: Record<string, string> = {};
      const visti = new Set<string>();
      const domande: DomB[] = e.data.q.questions.map((q: any, i: number) => {
        let id = 'q-' + impronta(sk + '|' + String(q.q).replace(/\s+/g, ' ').trim().toLowerCase()); if (visti.has(id)) id += '-' + i; visti.add(id);
        const x = q.x || {};
        const d: DomB = { id, sk, t: q.t, lv: q.lv, q: q.q, e: q.e };
        if (q.t === 'mcq') { const c = q.c || 0; d.o = [q.o[c]].concat(q.o.filter((_: string, k: number) => k !== c)); if (q.ew) d.ew = q.ew; }
        else { d.a = q.a; d.show = q.show; if (q.ew) d.ew = q.ew; }
        if (q.r) d.r = q.r;
        if (x.cit) d.cit = x.cit; if (x.cl) d.cl = x.cl;
        if (q.img && e.data.img) d.img = q.img.map((g: any) => { const svg = e.data.img[g.s]; if (!svg) return null; const k = 'i-' + impronta(svg); imm[k] = svg; return { i: k, cap: g.cap, f: g.f }; }).filter(Boolean);
        return d;
      });
      ok({ domande, immagini: imm });
    };
    const fine = () => { clearTimeout(t); window.removeEventListener('message', ascolta); fr.remove(); };
    window.addEventListener('message', ascolta);
    document.body.appendChild(fr);
  });
}

