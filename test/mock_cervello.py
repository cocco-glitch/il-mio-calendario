# 04/12 motore unico B3: mock condiviso del «cervello» (Crea quiz e coda dei piani) per i test E2E.
# window.mockCervello(opz) restituisce una funzione chiama(messaggi, opzioni) compatibile con CodaQuizRunner.avanza({ chiama })
# e risponde come i modelli veri a ciascuna fase: scrittura (5 opzioni, corretta per prima e più corta, 4 «ew», passo-passo,
# citazione copiata dalle FONTI del prompt), revisore cieco (sceglie l'opzione «Giusta») e revisore delle correzioni.
# opz: { modello, prov, lunga (corretta di poco più lunga), meno: n (domande in meno per lotto, minimo 1), sbaglia: i => bool (il revisore sbaglia la i-esima),
#        genera: n => void (registro delle richieste), budget: m => void (controllo dei caratteri su ogni chiamata),
#        doppione (07/12: tutte le domande con lo stesso testo), vietata (07/12: la patch di forma cambia anche «q», campo non autorizzato) }
# 07/12 (riparazione mirata, fase A): risponde anche alla patch di forma («Correggi solo la forma»): accorcia la corretta «lunga».
MOCK_CERVELLO = r"""
window.mockCervello = (opz = {}) => async (m, o) => {
  if (opz.budget) opz.budget(m, o);
  const sys = m[0].content, us = m[1].content, risposta = j => ({ prov: opz.prov || 'mock', modello: opz.modello || 'mock', j });
  if (sys.includes('Correggi solo la forma')) return risposta({ patch: JSON.parse(us.split('DOMANDE:\n')[1].split('\n\nFONTI:')[0]).map(d =>
    ({ id: d.id, ...(d.campi.includes('o') ? { o: d.o.map((x, j) => j ? x : x.replace(' più lunga di poco', '')) } : {}), ...(opz.vietata ? { q: 'Domanda cambiata dalla patch' } : {}) })) });
  // opz.inglese (07/12): Cohere command-a risponde con le chiavi tradotte («corrections», «issue»)
  if (sys.includes('revisore delle correzioni')) { const v = JSON.parse(us.split('\n')[1]); return risposta(opz.inglese ? { corrections: v.map(d => ({ i: d.i, issue: '' })) } : { correzioni: v.map(d => ({ i: d.i, problema: '' })) }); }
  if (sys.includes('revisore')) {
    const blocchi = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\n\n(?=\d+\))/);
    return risposta({ esiti: blocchi.map(bl => { const i = +bl.match(/^(\d+)\)/)[1], g = (bl.match(/\n\s+([A-E])\) Giusta/) || [0, 'A'])[1];
      return { i, applicazione_verificata: true, risposta: opz.sbaglia && opz.sbaglia(i) ? (g === 'A' ? 'B' : 'A') : g, ambigua: false, errori_contenuto: '', errori_italiano: '' }; }) });
  }
  const n = +((us.match(/Scrivi (\d+) domande a risposta multipla/) || [])[1] || 0);
  if (opz.genera) opz.genera(n);
  const fonti = us.split('\n\nFONTI:\n')[1] || '', blocco = fonti.split(/(?=\[\[)/).find(b => b.trim()) || '';
  const f = (blocco.match(/^\[\[([^\]]+)\]\]/) || [0, 'Fonte, p. 1'])[1], corpo = blocco.replace(/^\[\[[^\]]+\]\]\s*/, '');
  const frase = (corpo.split(/(?<=[.!?])\s+/).find(x => x.trim().length > 25) || corpo).trim().slice(0, 200);
  let k = +(localStorage.getItem('_mockCervello') || 0);
  const domande = Array.from({ length: Math.max(1, n - (opz.meno || 0)) }, () => { k++;
    return { lv: ['Sbarramento', 'Applicativo', 'Trabocchetto', 'Problema'][k % 4], q: opz.doppione ? 'Quale affermazione sul brano risulta corretta secondo la fonte?' : 'Quale affermazione su tok' + k + 'a tok' + k + 'b tok' + k + 'c tok' + k + 'd risulta corretta nel brano?',
      // opz.lunga (05/12, intervento 5): corretta di poco più lunga dei distrattori (non «marcatamente»)
      o: opz.lunga ? ['Giusta ' + k + ' più lunga di poco', 'Sbagliata A' + k + ' più lunga', 'Sbagliata B' + k + ' più lunga', 'Sbagliata C' + k + ' più lunga', 'Sbagliata D' + k + ' più lunga']
        : ['Giusta ' + k, 'Sbagliata A' + k + ' più lunga', 'Sbagliata B' + k + ' più lunga', 'Sbagliata C' + k + ' più lunga', 'Sbagliata D' + k + ' più lunga'],
      e: ['Cosa chiede: il punto del brano', 'Il concetto: quello citato', 'Passaggio 1: confronta le opzioni', 'In sintesi: vale la citazione'],
      ew: ['A errata', 'B errata', 'C errata', 'D errata'], r: f, cit: [{ t: frase, f }] }; });
  localStorage.setItem('_mockCervello', String(k));
  return risposta({ domande });
};
"""
