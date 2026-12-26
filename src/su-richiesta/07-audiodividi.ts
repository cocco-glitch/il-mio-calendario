// 07-audiodividi.ts — 24/12/2026 (chunk audio-dividi.js, uscito da lezioni-audio.js): divide un audio lungo in parti sotto il limite di Groq (25 MB)
// senza aprirlo tutto in memoria. Si carica solo per i file oltre 24 MB e per riascoltare i soli punti dubbi.
// Vale per la forma del file, non per chi l'ha fatto: webm e mp4 a gruppi (registrazioni dell'app), m4a e mp4 con un indice unico (registratori,
// video), mp3. Gli altri (wav, flac, ogg, aac) si decodificano, finché la memoria basta. Conta il contenuto, non il nome del file.
const DividiAudio = (() => {
  const PARTE = 8 * 1024 * 1024;   // una parte: ~35 minuti a 32 kbit/s
  const leggi = async (b: Blob, a: number, z: number) => new Uint8Array(await b.slice(a, z).arrayBuffer());
  const num = (u: Uint8Array, i: number, n: number) => { let x = 0; for (n += i; i < n; i++) x = x * 256 + u[i]; return x; };
  const sigla = (u: Uint8Array, i: number) => String.fromCharCode(...u.subarray(i, i + 4));
  type Box = { t: string; a: number; z: number };
  const dentro = (m: Uint8Array, x: Box) => { const o: Box[] = []; for (let a = x.a + 8, n = 0; a + 8 <= x.z && (n = num(m, a, 4)) >= 8; a += n) o.push({ t: sigla(m, a + 4), a, z: a + n }); return o; };
  const giu = (m: Uint8Array, x: Box | undefined, v: string) => { for (const t of v.split(' ')) x = x && dentro(m, x).find(y => y.t === t); return x; };
  /** Le scatole di primo livello di un mp4 (nessuna se non lo è) e il suo indice. */
  async function scatole(b: Blob): Promise<{ l: Box[]; m: Uint8Array; moov: Box }> {
    const l: Box[] = []; let m = new Uint8Array();
    for (let a = 0; a + 8 <= b.size;) {
      const v = await leggi(b, a, a + 16), n = num(v, 0, 4) === 1 ? num(v, 8, 8) : num(v, 0, 4) || b.size, t = sigla(v, 4); if (n < 8 || !a && t !== 'ftyp') { l.length = 0; break; }
      l.push({ t, a, z: a + n }); if (t === 'moov') m = await leggi(b, a, a + n); a += n;
    }
    return { l, m, moov: { t: 'moov', a: 0, z: m.length } };
  }
  /** Unità al secondo della traccia. */
  const passoDi = (m: Uint8Array, trak: Box | undefined) => { const q = giu(m, trak, 'mdia mdhd'); return q ? num(m, q.a + (m[q.a + 8] ? 28 : 20), 4) : 0; };
  /** 24/12: i gruppi autonomi di una registrazione (webm: Cluster; mp4: moof + mdat): dove comincia ognuno, a che secondo, e dove sta scritto il suo orario.
   *  `u` = unità al secondo dell'orario. null = il file non è fatto a gruppi. */
  type Gruppo = { a: number; t: number; p: number; n: number; f?: number };   // f = la forma dei telai mp3: dove cambia (due file incollati) comincia una parte nuova
  async function gruppi(b: Blob): Promise<{ u: number; g: Gruppo[]; testa: number; e: string; b: Blob } | null> {
    const g: Gruppo[] = [], capo = await leggi(b, 0, 12), esito = (u: number, e: string, testa = g[0]?.a) => u && g.length > 1 ? { u, g, testa, e, b } : null;
    if (num(capo, 0, 4) === 0x1A45DFA3) {
      for (let da = 0, F = 4 << 20; da < b.size; da += F) {   // a finestre: mai tutto il file in memoria
        const v = await leggi(b, da, da + F + 32);
        for (let i = v.indexOf(0x1F); i >= 0 && i < F; i = v.indexOf(0x1F, i + 1)) {
          if (num(v, i, 4) !== 0x1F43B675) continue;
          const p = Math.clz32(v[i + 4]) - 19, n = v[i + p + 1] & 127; if (v[i + p] !== 0xE7 || n < 1 || n > 8) continue;   // dopo la misura viene l'orario: se no erano byte dell'audio
          g.push({ a: da + i, t: num(v, i + p + 2, n), p: p + 2, n });
        }
      }
      return esito(1000, 'webm');
    }
    const { l, m, moov } = await scatole(b), tk = dentro(m, moov).filter(x => x.t === 'trak'), u = tk.length === 1 ? passoDi(m, tk[0]) : 0;
    if (u) for (const x of l) if (x.t === 'moof') { const f = await leggi(b, x.a, x.z), q = giu(f, { t: '', a: 0, z: f.length }, 'traf tfdt'); if (!q) return null; const n = f[q.a + 8] ? 8 : 4; g.push({ a: x.a, t: num(f, q.a + 12, n), p: q.a + 12, n }); }
    return l.length ? esito(u, 'mp4') : (b = await telai(b, g), esito(1, 'mpeg', 0));
  }
  /** mp3: telai da 26 ms, ognuno con la sua misura in testa e nessuna intestazione del file. Due byte che somigliano a un telaio ci sono in ogni file:
   *  vale solo se ne seguono altri tre uguali per versione e frequenza, entro 64 KB dall'inizio. Un pezzo rovinato si toglie, e l'orario ne tiene conto;
   *  se si perde più del 2% del file non si taglia: si decodifica. Ma con forme diverse (file incollati) si taglia sempre: la decodifica si ferma al primo.
   *  L'etichetta ID3 di un file incollato (titolo, copertina) si salta: non è audio perso e non ha durata.
   *  Rende i soli pezzi buoni: gli inizi in `g` si contano lì. */
  async function telai(b: Blob, g: Gruppo[]): Promise<Blob> {
    const pz: Blob[] = [];
    let a = 0, salto = 0, t = 0, v = new Uint8Array(), da = 0, perso = 0, firma = 0, sec = 0, buono = 0, via = 0, capo0 = 0;
    const segno = (q: number) => { const x = num(v, q - da, 4); return x & 0x1E0C00 | +((x & 0xC0) > 0x80); };   // versione, frequenza, mono o no
    const misura = (q: number) => {
      const x = num(v, q - da, 4), ver = x >>> 19 & 3, k = x >>> 12 & 15, f = x >>> 10 & 3;
      if ((x >>> 17 & 0x7FF3) !== 0x7FF1 || ver === 1 || k % 15 < 1 || f > 2 || firma && segno(q) !== firma) return firma = 0;
      const uno = ver > 2, hz = [44100, 48000, 32000][f] >> (ver ? 3 - ver : 2), camp = uno ? 1152 : 576;
      const kbit = uno ? 4 + (k - 1 & 3) << 3 + (k - 1 >> 2) : k < 9 ? 8 * k : 16 * k - 64;
      sec = camp / hz; return (camp * 125 * kbit / hz | 0) + (x >>> 9 & 1);
    };
    for (; a + 4 <= b.size;) {
      if (a - da + 8192 > v.length && da + v.length < b.size) { v = await leggi(b, a, a + (4 << 20)); da = a; }
      if (!firma || !misura(a)) { firma = segno(a); for (let k = 0, q = a; k < 4 && firma && q + 4 <= b.size; k++) q += misura(q); }
      if (!firma) {
        const q = v.slice(a - da + 6, a - da + 10), n = q.reduce((s, x) => s * 128 + x, 0) + 10;
        if (/^ID3/.test(sigla(v, a - da)) && q.every(x => x < 128) && a + n < b.size) { a += n; salto += n; continue; }
        a++; if (perso++ > 65536 && !t) break; continue;
      }
      if (!t) buono = via = capo0 = a; else if (perso + salto) { const n = perso + salto; pz.push(b.slice(buono, a - n)); t += perso * t / (a - n - via); via += n; capo0 += salto; buono = a; }
      g.push({ a: a - via, t, p: 0, n: 0, f: firma }); a += misura(a); t += sec; perso = salto = 0;
    }
    if ((via - capo0 + perso) * 50 > b.size && g.every(x => x.f === g[0].f)) g.length = 0;
    return new Blob([...pz, b.slice(buono, a - perso - salto)]);
  }
  /** m4a di un registratore (Memo Vocali) o video: un indice unico dice dove sta ogni campione. Ogni parte ha i suoi campioni e l'indice rifatto; solo la traccia audio. */
  async function daIndice(b: Blob, max: number): Promise<Pezzo[] | null> {
    const { l, m, moov } = await scatole(b), trak = dentro(m, moov).find(x => { const q = giu(m, x, 'mdia hdlr'); return q && sigla(m, q.a + 16) === 'soun'; }), u = passoDi(m, trak);
    const stbl = giu(m, trak, 'mdia minf stbl'), T = (t: string) => (giu(m, stbl, t)?.a ?? -1) + 12;
    if (!stbl || T('stsz') < 12 || T('stts') < 12 || T('stsc') < 12) return null;
    const capo = l[0].z, z = T('stsz'), fissa = num(m, z, 4), lung = (i: number) => fissa || num(m, z + 8 + i * 4, 4);
    let n = num(m, z + 4, 4); const ore = new Float64Array(n + 1), dove = new Float64Array(n), c8 = giu(m, stbl, 'stco') ? 4 : 8, co = T(c8 === 4 ? 'stco' : 'co64'), sc = T('stsc'); if (!n || !u || co < 12) return null;
    for (let i = 0, q = T('stts') + 4; i < n; q += 8) { const k = num(m, q, 4); if (!k) return null; for (let j = 0; j < k && i < n; j++, i++) ore[i + 1] = ore[i] + num(m, q + 4, 4); }
    for (let i = 0, c = 0, e = 0; i < n && c < num(m, co, 4); c++) {
      if (e + 1 < num(m, sc, 4) && num(m, sc + 4 + (e + 1) * 12, 4) === c + 1) e++;
      for (let a = num(m, co + 4 + c * c8, c8), j = num(m, sc + 8 + e * 12, 4); j && i < n; j--, i++) { dove[i] = a; a += lung(i); }
    }
    while (n && dove[n - 1] + lung(n - 1) > b.size) n--; if (!n) return null;   // file troncato
    const q4 = (x: number) => [x >>> 24, x >>> 16, x >>> 8, x], cima = (t: string, n: number) => Uint8Array.from([...q4(n + 8), ...new TextEncoder().encode(t)]);   // un byte tiene solo le ultime 8 cifre binarie
    const box = (t: string, ...p: Uint8Array[]) => { const n = p.reduce((s, x) => s + x.length, 0), o = new Uint8Array(n + 8); let a = 8; o.set(cima(t, n)); for (const x of p) { o.set(x, a); a += x.length; } return o; };
    const tab = (t: string, v: number[]) => box(t, Uint8Array.from([0, ...v].flatMap(q4)));
    const rifai = (x: Box, nuovo: Record<string, Uint8Array>): Uint8Array => nuovo[x.t] || (/^(moov|trak|mdia|minf|stbl)$/.test(x.t) ? box(x.t, ...dentro(m, x).filter(y => !/^(edts|udta|meta|sgpd|sbgp|mvex)$/.test(y.t) && (y.t !== 'trak' || y.a === trak!.a)).map(y => rifai(y, nuovo))) : m.subarray(x.a, x.z));
    const o: Pezzo[] = [];
    for (let i = 0; ;) {
      let j = i, peso = 0; while (j < n && (j === i || peso + lung(j) <= max)) peso += lung(j++);
      const durate: number[] = [], misure: number[] = [], pz: Blob[] = [];
      for (let k = i, a = dove[i]; k < j; k++) {
        const d = ore[k + 1] - ore[k], q = durate.length; if (q && durate[q - 1] === d) durate[q - 2]++; else durate.push(1, d);
        misure.push(lung(k)); if (k + 1 === j || dove[k + 1] !== dove[k] + lung(k)) { pz.push(b.slice(a, dove[k] + lung(k))); a = dove[k + 1]; }
      }
      const indice = (a: number) => { const co = tab('stco', [1, a]); return rifai(moov, { stts: tab('stts', [durate.length / 2, ...durate]), stsc: tab('stsc', [1, 1, j - i, 1]), stsz: tab('stsz', [0, j - i].concat(misure)), stco: co, co64: co }); };
      o.push({ b: new Blob([b.slice(0, capo), indice(capo + indice(0).length + 8), cima('mdat', peso), ...pz], { type: 'audio/mp4' }), da: ore[i] / u, nome: 'parte' + (o.length + 1) + '.m4a' });
      if (j >= n) return o;
      let k = j; while (k > (i + j) / 2 && ore[j] - ore[k] < Lezioni.SOPRA * u) k--; i = k;
    }
  }
  /** Divide senza decodificare: ogni parte è l'intestazione del file più gruppi interi, con gli orari che ripartono da zero. */
  async function dividi(b: Blob, max = PARTE): Promise<Pezzo[] | null> {
    const x = await gruppi(b); if (!x) return daIndice(b, max);
    b = x.b; const { u, g } = x, testa = b.slice(0, x.testa), o: Pezzo[] = [], via = (k: number) => k < g.length ? g[k].a : b.size;
    for (let i = 0; ;) {
      let j = i + 1; while (j < g.length && g[j].f === g[i].f && via(j + 1) - g[i].a <= max) j++;
      const v = await leggi(b, g[i].a, via(j));
      for (let k = i; k < j; k++) for (let t = g[k].t - g[i].t, c = g[k].a - g[i].a + g[k].p, z = g[k].n - 1; z >= 0; z--) { v[c + z] = t % 256; t = Math.floor(t / 256); }
      const y = new Blob([testa, v], { type: 'audio/' + x.e }); o.push({ b: y, da: g[i].t / u, nome: 'parte' + (o.length + 1) + '.' + Lezioni.estensione(y) });
      if (j >= g.length) return o;
      let k = j; while (g[j].f === g[i].f && k > i + 1 && k > (i + j) / 2 && g[j].t - g[k].t < Lezioni.SOPRA * u) k--; i = k;
    }
  }
  /** Riserva per gli altri formati: decodifica a 16 kHz mono, in WAV da 10 minuti (< 25 MB). Due ore non stanno in memoria. */
  async function decodifica(b: Blob): Promise<Pezzo[]> {
    /* PEZZO: 600 s × 16.000 campioni */ const buf = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await b.arrayBuffer());   // decodificato già a 16 kHz: un terzo della memoria. Se non riesce lo dice Lezioni.pezzi
    const x0 = buf.getChannelData(0), PEZZO = 96e5, o: Pezzo[] = []; if (buf.numberOfChannels > 1) buf.getChannelData(1).forEach((y, i) => { x0[i] = (x0[i] + y) / 2; });
    for (let i = 0, a = 0; i < x0.length; i += PEZZO, a = i - Lezioni.SOPRA * 16000) o.push({ b: Lezioni.wav(x0.subarray(a, i + PEZZO)), da: a / 16000, nome: 'parte' + (o.length + 1) + '.wav' });
    return o;
  }
  return { dividi, decodifica };
})();
