"""Rete finta dei fornitori AI per i test E2E del quiz (07/12, estratta da test/fonte_per_lotto.py per test/rigenera_finestra.py).
Gemini: 503 «high demand», 429 o muto secondo window._gemini. Groq e Cohere: rispondono come i modelli veri (mockCervello) e dichiarano i token.
Ogni chiamata di chat lascia una traccia in window._rete: fornitore, fase, caratteri delle FONTI, inizio della finestra, citazione window._cit dentro."""
from mock_cervello import MOCK_CERVELLO

RETE = MOCK_CERVELLO + r"""
(() => {
  const MODELLI = { gemini: ['gemini-3.5-flash-lite', 'gemini-3.5-flash'], groq: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], cohere: ['command-a-03-2025'] };
  const prov = u => /generativelanguage/.test(u) ? 'gemini' : /groq\.com/.test(u) ? 'groq' : /cohere/.test(u) ? 'cohere' : '';
  window._rete = []; window._attive = 0; window._ultimo = 0; const vero = window.fetch.bind(window);
  // _attive/_ultimo: chiamate di chat in corso e ora dell'ultima attività (per aspettare la rete ferma)
  window.fetch = async (u, o) => { u = String(u); const p = prov(u); if (!p) return vero(u, o);
    window._attive++; window._ultimo = Date.now();
    try { return await chat(u, o, p); } finally { window._attive--; window._ultimo = Date.now(); } };
  const chat = async (u, o, p) => {
    if (/\/models/.test(u)) return new Response(JSON.stringify({ data: MODELLI[p].map(id => ({ id })) }), { status: 200 });
    const b = JSON.parse(o.body), m = b.messages, sys = m[0].content, us = m[m.length - 1].content;
    const fonti = (us.split('FONTI:\n')[1] || ''), corpo = fonti.replace(/^\[\[[^\]]+\]\]\s*/, '');
    const fase = /revisore delle correzioni/.test(sys) ? 'correzioni' : /revisore/.test(sys) ? 'revisiona' : 'genera';
    const x = { p, modello: b.model, fase, caratteri: m.reduce((t, y) => t + String(y.content).length, 0), fonti: corpo.length, inizio: corpo.replace(/⟨\d+⟩\s*/g, '').replace(/\s+/g, ' ').slice(0, 60), accorciato: /testo accorciato/.test(us),
      // 11/12 (variante L, B): frasi lette, senza intestazioni [[…]], «…» e numeri ⟨n⟩: il revisore deve leggere solo frasi della finestra del generatore
      righe: fonti.split('\n').map(r => r.replace(/⟨\d+⟩\s*/g, '').replace(/\s+/g, ' ').trim()).filter(r => r && r !== '…' && !/^\[\[[^\]]*\]\]$/.test(r)),
      cit: window._cit ? corpo.replace(/\s+/g, ' ').includes(window._cit) : null };   // la finestra contiene la citazione cercata (test/rigenera_finestra.py)
    window._rete.push(x);
    if (p === 'gemini') { const modo = window._gemini || '503'; x.esito = modo;
      if (modo === 'muto') return new Promise((_, no) => o.signal && o.signal.addEventListener('abort', () => no(new DOMException('annullata', 'AbortError'))));   // come il fetch vero: il timeout del router lo annulla
      if (modo === '429') return new Response(JSON.stringify({ error: { code: 429, message: 'Quota exceeded', status: 'RESOURCE_EXHAUSTED' } }), { status: 429 });
      return new Response(JSON.stringify({ error: { code: 503, message: 'The model is overloaded due to high demand. Please try again later.', status: 'UNAVAILABLE' } }), { status: 503 }); }
    // facoltativi (test/rigenera_finestra.py): _boccia = il revisore boccia tutto (giri 2–3 con «correggi questi problemi»);
    // _applicazioni = ogni domanda copia la prima applicazione chiesta dal prompt («Usa queste applicazioni…»)
    const r = await window.mockCervello({ prov: p, modello: b.model, sbaglia: window._boccia ? () => true : undefined })(m.map(y => ({ role: y.role, content: String(y.content) })), {});
    const app = window._applicazioni && (us.match(/copiando il nome esatto in ogni domanda: (\[.*?\])/) || [])[1];
    if (app && r.j && r.j.domande) for (const d of r.j.domande) d.applicazione = JSON.parse(app)[0];
    x.esito = 200;
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(r.j) } }], usage: { prompt_tokens: Math.ceil(x.caratteri / 3.5), completion_tokens: 800 } }),
      // Groq dichiara un tetto di 6.000 token/minuto (il router lo legge): il budget più piccolo della catena scende sotto FONTE_LOTTO
      { status: 200, headers: p === 'groq' ? { 'x-ratelimit-limit-tokens': '6000' } : {} });
  };
})();
"""
