// Aspetto di Wind scelto dallo studente (wind-aspetto.js, a richiesta; bozza approvata il 23/12/2026). Standard e Carta usano le stesse forme; Pixel
// ha disegni suoi su 30 × 31 quadretti (2 px alla misura vera di Wind). La faccia resta vuota.
type AspettoWind = { stile?: string; anello?: string; luce?: string; cosa?: string; faccia?: string; testa?: string; viso?: string[]; lati?: string; collo?: string };

const WindAspetto = (() => {
  type Pezzo = { d: string; f: string; w?: number; m?: 1; b?: 1; r?: 1; k?: 1 };   // f colore, w tratto (k: col bordo), m specchiato, b senza bordo, r anello (evenodd)
  type Voce = [Pezzo[], string];   // forme vettoriali, sprite Pixel
  const F = (d: string, f: string, x?: Partial<Pezzo>): Pezzo => ({ d, f, ...x }), W = (d: string, w: number, f = 't', x?: Partial<Pezzo>): Pezzo => ({ d, w, f, ...x });
  const o = (x: number, y: number, r: number) => `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;
  const ARCHI = 'M33 60Q39.5 50.5 46 60M54 60Q60.5 50.5 67 60', SORRISO = W('M45 68.5Q50 73 55 68.5', 4.2), P: Partial<Pezzo> = { b: 1 }, S: Partial<Pezzo> = { m: 1 }, K: Partial<Pezzo> = { k: 1 };
  // Sprite: figure divise da «|», righe da «/», una lettera = un colore. «riga:» metà sinistra, specchiata; «x,riga:» intera; «x,riga,m:» intera e specchiata;
  // «!» senza contorno.
  const OCCHI = '!15:t.../t.t..', BOCCA = '|!19:t../tt';
  const FACCE: Record<string, Voce> = {
    Dolce: [[W(ARCHI, 4.2), SORRISO], OCCHI + BOCCA],
    Attenta: [[F(o(39.5, 57, 4.6) + o(60.5, 57, 4.6), 't', P), W('M46.5 69.5h7', 4)], '!15:tt../tt../tt..///tt'],
    Furba: [[W('M33 57h13', 4.2), F(o(60.5, 56.5, 4.6), 't', P), W('M45 68.5Q51 73 56.5 66.5', 4)], '!10,15:.......tt/ttt....tt/.......tt//.......t/...tttt'],
    Assonnata: [[W('M33 56.5Q39.5 63 46 56.5M54 56.5Q60.5 63 67 56.5', 4.2), W('M47.5 70h5', 4)], '!16:t.t../t...///t'],
    Stupita: [[F(o(39.5, 55.5, 5.6) + o(60.5, 55.5, 5.6), 't', P), F(o(50, 69.5, 3.4), 't', P)], '!14:t.../ttt../ttt../t...//t/t./t'],
    Seria: [[W('M34 55.5h11M55 55.5h11', 4.2), W('M45 69h10', 4)], '!16:ttt..////ttt'],
    Innamorata: [[F('M39.5 63C31 57 32 50.5 36.5 50.5 39 50.5 39.5 53 39.5 53S40 50.5 42.5 50.5C47 50.5 48 57 39.5 63Z', 'c', { b: 1, m: 1 }), SORRISO], '!14:c.c../ccccc./ccc../c...' + BOCCA],
    Linguaccia: [[W(ARCHI, 4.2), F('M46 68h8v3.5a4 4 0 0 1-8 0Z', 'c', P), W('M43.5 67.5h13', 3.6)], OCCHI + '|!19:ttt/cc/c'],
  };
  const TESTA: Record<string, Voce> = {
    Stella: [[F('M50 9Q52.4 28 66.4 31 54 32.5 50 38.2 46 32.5 33.6 31 47.6 28 50 9Z', 'l')], '2:l/l/ll/ll/lll/lllllll/llll/ll/l'],
    Cuore: [[F('M50 38C38 30 35 25 36.5 19.5 38.5 13.5 46.5 13 50 19.5 53.5 13 61.5 13.5 63.5 19.5 65 25 62 30 50 38Z', 'l')], '3:lll./lllll/lllll/lllll/llll/lll/ll/l'],
    Foglia: [[F('M50 38Q34 32 38 20 42 12 50 7 58 12 62 20 66 32 50 38Z', 'l'), W('M50 35V18', 2, 'd')], '1:l/ll/lll/llls/llls/llls/llls/lls/ls'],
    Goccia: [[F('M50 8Q63 23 61.5 29 59 38 50 38 41 38 38.5 29 37 23 50 8Z', 'l')], '1:l/l/ll/ll/lll/llll/llll/llll/lll'],
    Fulmine: [[F('M55 8 37 26h10l-3 13 19-19H53Z', 'l')], '11,1:....llll/...lll/..lll/.lllllll/llllll/...lll/..lll/..ll/..l'],
    Luna: [[F('M54 8A14 14 0 1 0 63.5 32 15 15 0 0 1 54 8Z', 'l')], '10,1:...llll/..lll/.lll/.lll/.lll/.llll....l/..llllllll/...llllll'],
    Laurea: [[F('M36 20v9.5q14 6 28 0V20L50 25Z', 'n'), F('M50 7 79 17 50 26.5 21 17Z', 'n'), W('M75 18v12', 2.6, 'l'), F(o(75, 31, 2.8), 'l')], '6:nnnnn/nnnnn/nnnnn/nnnn|1:nn/nnnnn/nnnnnnnn/nnnnnnnn/nnnnn/nn|21,5:l/l/l/l'],
    Corona: [[F('M33 30 30 11 41 19 50 6 59 19 70 11 67 30Q50 35 33 30Z', 'l'), F(o(50, 25, 2.8), 'c', P)], '2:l/l.....l/l....ll/ll..lll/lllllll/llllllc/lllllll'],
    Berretto: [[F(o(50, 9, 5), 'b'), F('M31 30Q30 11 50 11 70 11 69 30Z', 'c'), F('M28 25h44v8H28Z', 'b')], '2:ccc/ccccc/cccccc/cccccc|7:bbbbbbbb/bbbbbbbb|1:b/b'],
    Natale: [[F('M31 29Q34 8 60 7 76 9 75 22 70 16 65 17 69 23 69 29Z', 'c'), F('M28 26h44v7.5H28Z', 'b'), F(o(75, 23, 4.6), 'b')], '9,1:.....cccccc/...cccccccccc/..cccccccccccc/.ccccccccccccc/cccccccccccc/cccccccccccc|7:bbbbbbb/bbbbbbb|21,5:bb/bb'],
    Cilindro: [[F('M37 28V7h26v21Z', 'n'), F('M37 19h26v6H37Z', 'c'), F('M28 25.5h44v5.5H28Z', 'n')], '1:nnnn/nnnn/nnnn/nnnn/cccc/cccc|7:nnnnnnnn'],
    Fiocco: [[F('M50 24 33 13v20Z', 'c', S), F(o(50, 23.5, 4.4), 'c')], '3:cc.../cccc./ccccc/cccc./cc...|4:c/c/c'],
    Festa: [[F('M50 5 66 31Q50 36 34 31Z', 'c'), W('M42 21l12 9M46 13l13 10', 2.6, 'b'), F(o(50, 6, 4), 'l')], '3:c/bb/cc/ccc/bbb/cccc/cccc|1:l/l'],
    Niente: [[], ''],
  };
  const LATI: Record<string, Voce> = {
    Rombi: [[F('M10.8 57 21 50.4 29.2 57 21 63.6Z', 'a', S)], '3,15,m:...a/.aaaa/.aaaa/...a'],
    Cuffie: [[W('M20 50Q20 20 50 20 80 20 80 50', 4.2, 'c', K), F('M13 47q0-3 3-3h5q3 0 3 3v20q0 3-3 3h-5q-3 0-3-3Z', 'c', S)], '6:ccccc/cccc.../cc......./cc......../c........../c........../c.........../c...........|3,14,m:.ccc/cccc/cccc/cccc/cccc/.ccc'],
    Ali: [[F('M22 62Q12 68 5 62 8 60.5 8.5 58 3 58 1.5 52 5 52 6.5 50 2.5 48 3 41 14 44 22 52Z', 'b', S)], '1,12,m:bb/bbbb/bbbbb/.bbbb/.bbbb/..bbb/..bbb'],
    Foglie: [[F('M23 58Q8 62 4 48 17 44 23 58Z', 'l', S)], '1,13,m:lll/lllll/lsslll/.llssl/..llll'],
    Niente: [[], ''],
  };
  const VISO: Record<string, Voce> = {
    'Occhiali tondi': [[W(o(39, 57, 8.8) + o(61, 57, 8.8) + 'M47.8 56h4.4', 2.6)], '!13:ccc../c...c./c...cc/c...c./c...c./ccc..'],
    'Occhiali quadrati': [[W('M30 50h17v13H30ZM53 50h17v13H53ZM47 55h6', 2.6)], '!13:ccccc./c...c./c...cc/c...c./ccccc.'],
    'Da sole': [[F('M28.5 50.5h19v5q0 8.5-9.5 8.5t-9.5-8.5Z', 'n', S), W('M46 53h8', 3, 'n')], '!14:nnnnnn/nwnnn./wnnnn./nnn..'],
    Monocolo: [[W('M68 63Q73 72 68 80', 1.8, 'l', K), W(o(60.5, 57, 9), 2.4, 'l', K)], '!15,13:.ssss/s....s/s....s/s....s/s....s/.ssss/.....s/.....s'],
    Baffi: [[F('M50 66.5Q43 60.5 34.5 68 42 72.5 50 68.5 58 72.5 65.5 68 57 60.5 50 66.5Z', 't', P)], '!18:ttt./ttttt/t.....'],
    Guance: [[F(o(33.5, 66, 3.4), 'p', { m: 1, b: 1 })], '!18:pp..../pp....'],
    Lentiggini: [[F(o(33, 64.5, 1.3) + o(36.5, 66.5, 1.3) + o(33.5, 68.5, 1.3), 'f', { m: 1, b: 1 })], '!18:f...../f....'],
  };
  const COLLO: Record<string, Voce> = {
    Nastro: [[F('M43 84h14v20l-7-5.5-7 5.5Z', 'l')], '26:ll/ll/ll/l.'],
    Papillon: [[F('M50 91 34 82.5v17Z', 'c', S), F(o(50, 91, 4), 'c')], '26:cc.../cccc./cccc./cc...|27:c/c'],
    Cravatta: [[F('M45.5 86.5h9l-1.8 5.5 4.3 9-7 6.5-7-6.5 4.3-9Z', 'c')], '26:cc/c/cc/cc/c'],
    Sciarpa: [[F('M60 90l9-3 5 16-9 2.5Z', 'c'), F('M24 77Q50 98 76 77l4 8Q50 108 20 85Z', 'c')], '22:cc........./ccc......../ccc......./cccc....../cccccccc/cccccc|19,25:ccc/ccc/bbb/ccc'],
    Medaglia: [[F('M42 86h5l3 8 3-8h5l-5 12h-6Z', 'c'), F(o(50, 100, 5.6), 'l')], '26:cc/cc|28:l/ll/l'],
    Stetoscopio: [[W('M33 82Q35 98 50 98 65 98 67 82', 2.8, 'c', K), F(o(50, 100, 5.4), 'g')], '25:c...../cc..../cccc./ccc|28:g/g'],
    Campanella: [[F(o(50, 95, 7), 'l'), W('M44 95h12M50 96v4', 1.8, 'd')], '26:l/ll/lll/ddd/l'],
    Niente: [[], ''],
  };
  const TINTE: Record<string, [string, string][]> = {   // la prima è lo standard; ogni pieno si legge sul fondo scuro (≥ 3:1), sul chiaro ci pensa il bordo
    anello: [['Petrolio', '#0f6e78'], ['Blu', '#3d62bd'], ['Prugna', '#955086'], ['Mattone', '#b5472f'], ['Verde', '#3f7038'], ['Grafite', '#686a72']],
    luce: [['Giallo', '#ffd84a'], ['Corallo', '#ff9b7a'], ['Menta', '#8fe0b4'], ['Cielo', '#9fd0ff'], ['Lilla', '#d0b8ff'], ['Avorio', '#fff3d6']],
    cosa: [['Rosso', '#d6453d'], ['Arancio', '#e88b1a'], ['Smeraldo', '#2e8b6f'], ['Azzurro', '#2f74c0'], ['Viola', '#8a4fc4'], ['Rosa', '#e36fa0']],
  };
  const STILI = ['Standard', 'Carta', 'Pixel'], VOCI = { faccia: FACCE, testa: TESTA, lati: LATI, collo: COLLO };
  type Pieno = Required<AspettoWind>;

  const rgb = (c: string) => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
  const mescola = (c: string, con: number, q: number) => '#' + rgb(c).map(v => Math.round(v + (con - v) * q).toString(16).padStart(2, '0')).join('');
  const luma = (c: string) => rgb(c).map(v => v / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((s, v, i) => s + v * [.2126, .7152, .0722][i], 0);
  /** Un colore libero troppo scuro sparirebbe nel tema scuro: si schiarisce fino a 3:1 sul fondo #161513. */
  const leggibile = (c: string) => { while (luma(c) < .124) c = mescola(c, 255, .06); return c; };

  /** Da ciò che è salvato (o rovinato, o di una versione futura) a un aspetto sempre valido: ogni valore sconosciuto torna allo standard. */
  function pieno(a: unknown): Pieno {
    const x = (a && typeof a === 'object' ? a : {}) as Record<string, unknown>, da = (k: string, l: string[]) => l.includes(x[k] as string) ? x[k] as string : l[0];
    const tinta = (k: string) => /^#[0-9a-f]{6}$/i.test(String(x[k])) ? leggibile(String(x[k]).toLowerCase()) : TINTE[k][0][1];
    return { stile: da('stile', STILI), anello: tinta('anello'), luce: tinta('luce'), cosa: tinta('cosa'), faccia: da('faccia', Object.keys(FACCE)), testa: da('testa', Object.keys(TESTA)),
      viso: Array.isArray(x.viso) ? Object.keys(VISO).filter(k => (x.viso as unknown[]).includes(k)) : [], lati: da('lati', Object.keys(LATI)), collo: da('collo', Object.keys(COLLO)) };
  }

  const TE = 'var(--testo)', BORDO = 'var(--wind-bordo)', NERO = '#69677f', BIANCO = '#fffaf0';
  const tavola = (a: Pieno): Record<string, string> => ({ a: a.anello, l: a.luce, s: mescola(a.luce, 0, .32), c: a.cosa, n: NERO, b: BIANCO, g: '#cfd3d8', w: '#dfe6ee', p: '#ff9a94', f: '#c77b4a', t: TE, d: BORDO });
  /** `lato`: 0 = pezzi interi e metà sinistra, 1 = solo la metà destra. */
  function vettore(pp: Pezzo[], a: Pieno, lato?: number): string {
    const carta = a.stile === 'Carta', T = tavola(a);
    return pp.map(p => {
      const c = T[p.f], orlo = carta ? mescola(p.f === 't' || p.f === 'd' ? '#000000' : c, 0, .42) : BORDO, giu = '" stroke-linecap="round" stroke-linejoin="round"/>', tratto = (k: string, w: number) => `<path d="${p.d}" fill="none" stroke="${k}" stroke-width="${w}${giu}`;
      const via = `<path d="${p.d}"${p.r ? ' fill-rule="evenodd"' : ''} `;
      const x = p.w ? (p.k ? tratto(orlo, p.w + 2.6) : '') + tratto(c, p.w)
        : (carta && !p.b ? via + 'transform="translate(1.6 2.2)" fill="#000" fill-opacity=".22"/>' : '') + via + `fill="${c}` + (p.b ? '"/>' : `" stroke="${orlo}" stroke-width="${carta ? 1 : 1.7}${giu}`);
      return (lato === 1 ? '' : x) + (p.m && lato !== 0 ? `<g transform="matrix(-1 0 0 1 100 0)">${x}</g>` : '');
    }).join('');
  }

  // ---------- Pixel ----------
  const N = 30, LATO = 104 / N;
  /** Quadretti pieni, contorno attorno, luce in alto a sinistra, ombra in basso a destra; `tondo` (anello): conta il lato, non il bordo interno. */
  function figura(q: Map<number, string>, a: Pieno, bordo: boolean, tondo = 0): string {
    const T = tavola(a);
    const per: Record<string, number[]> = {}, metti = (c: string, k: number) => (per[c] ||= []).push(k);
    q.forEach((c, k) => {
      const t = T[c], ombra = bordo && /[alcnbg]/.test(c);
      const verso = (k & 63) + (k >> 6) - 47;
      metti(ombra && !q.has(k + 65) && (!tondo || verso >= tondo) ? mescola(t, 0, .24) : ombra && !q.has(k - 65) && (!tondo || verso <= -tondo) ? mescola(t, 255, .34) : t, k);
      if (bordo) for (const v of [k - 1, k + 1, k - 64, k + 64]) if (!q.has(v)) metti(BORDO, v);
    });
    return Object.entries(per).map(([c, kk]) => {
      let d = ''; const l = [...new Set(kk)].sort((x, y) => x - y);
      for (let i = 0, j; i < l.length; i = j) { for (j = i + 1; l[j] === l[j - 1] + 1; j++); d += `M${l[i] % 64 - 8} ${(l[i] >> 6) - 8}h${j - i}v1h${i - j}z`; }
      return `<path fill="${c}" d="${d}"/>`;
    }).join('');
  }
  const cella = (x: number, y: number) => (y + 8 << 6) + x + 8;
  function sprite(s: string, a: Pieno, lato?: number): string {
    return s ? s.split('|').map(f => {
      const [, nudo, pos, righe] = /^(!?)([\d,m]+):(.*)$/.exec(f)!, n = pos.split(','), q = new Map<number, string>(), meta = n.length < 2, y0 = +n[meta ? 0 : 1];
      righe.split('/').forEach((r, y) => [...r].forEach((c, i) => {
        if (c === '.') return; const x = meta ? N / 2 - r.length + i : +n[0] + i;
        if (lato !== 1) q.set(cella(x, y0 + y), c); if (meta ? lato !== 1 : n[2] && lato !== 0) q.set(cella(N - 1 - x, y0 + y), c);
      }));
      return figura(q, a, !nudo);
    }).join('') : '';
  }
  function anelloPixel(a: Pieno): string {
    const q = new Map<number, string>();
    for (let y = 7; y < 27; y++) for (let x = 5; x < 25; x++) { const d = Math.hypot(x - 14.5, y - 16.5); if (d > 7 && d < 9.4) q.set(cella(x, y), 'a'); }
    return figura(q, a, true, 7);
  }
  const avvolgi = (s: string) => `<g shape-rendering="crispEdges" transform="translate(-2 -3) scale(${LATO.toFixed(4)})">${s}</g>`;

  function parti(a: Pieno) {
    const px = a.stile === 'Pixel', v = ([d, s]: Voce, lato?: number) => px ? s && avvolgi(sprite(s, a, lato)) : vettore(d, a, lato);
    return { collo: v(COLLO[a.collo]), anello: px ? avvolgi(anelloPixel(a)) : vettore([F(o(50, 57, 32.8) + o(50, 57, 25.4), 'a', { r: 1 })], a),
      lati: v(LATI[a.lati]), sx: v(LATI[a.lati], 0), dx: v(LATI[a.lati], 1), testa: v(TESTA[a.testa]), faccia: v(FACCE[a.faccia]), viso: a.viso.map(k => v(VISO[k])).join('') };
  }
  const SVG = (s: string) => '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -3 104 108" aria-hidden="true">' + s + '</svg>', wa = (s: string) => '<g class="wa">' + s + '</g>';
  function disegno(x: unknown): string {
    const p = parti(pieno(x));
    return SVG(p.collo + p.anello + p.lati + p.testa + p.faccia + p.viso);
  }

  // ---------- il Wind vero ----------
  const scelto = (): AspettoWind => imp()?.aspettoWind || {};
  const originale = new WeakMap<Element, string>();
  /** Pixel: le facce degli stati automatici. */
  const STATI: [string, string][] = [['felice', 'Dolce'], ['ascolto legge', 'Attenta'], ['confusa', 'Furba'], ['pensa', 'Seria'], ['errore', 'Stupita']];
  /** Veste un span.masc in pagina. Anello, lati e testa vanno nell'immagine che c'è già (stesso elemento: giri e volo non cambiano). */
  function vesti(m: Element): void {
    const svg = m.querySelector(':scope > svg:not(.lg)'), img = m.querySelector<HTMLImageElement>('img.m-anello'), lg = m.querySelector('.lg'), x = scelto(), std = !Object.keys(x).length;
    if (!svg || !img) return;
    const o = lg?.previousElementSibling;
    for (const e of lg && o ? [svg, lg, o] : [svg]) if (originale.has(e)) e.innerHTML = originale.get(e)!; else originale.set(e, e.innerHTML);
    if (std) { if (!/wind-anello/.test(img.src)) img.src = 'wind-anello.png'; return; }
    const a = pieno(x), p = parti(a), px = a.stile === 'Pixel';
    img.src = 'data:image/svg+xml,' + encodeURIComponent(SVG(p.anello + p.lati + p.testa).split(BORDO).join('#1f1b16'));
    svg.querySelector('.m-g')!.outerHTML = wa(p.collo);
    const occhi = svg.querySelector('.m-o')!;
    if (px) svg.querySelectorAll('.m-t [data-v]').forEach(e => e.remove());
    else svg.querySelectorAll('[data-v~=neutra]').forEach(e => e.setAttribute('data-v', e.getAttribute('data-v')!.replace('neutra', '')));
    occhi.insertAdjacentHTML('beforeend', '<g data-v="neutra">' + wa(p.faccia) + '</g>' + (px ? STATI.map(([v, f]) => '<g data-v="' + v + '">' + wa(parti({ ...a, faccia: f }).faccia) + '</g>').join('') : ''));
    occhi.insertAdjacentHTML('afterend', wa(p.viso));
    if (lg) vestiLeggio(lg, a, p);
  }
  /** Al leggio ogni pezzo tiene la sua classe lg-…: i gesti non cambiano. */
  function vestiLeggio(lg: Element, a: Pieno, p: ReturnType<typeof parti>): void {
    const nome = (c: string, s: string, qui: Element = lg) => { const e = qui.querySelector('.' + c)!; e.outerHTML = '<g class="' + (c === 'm-b' ? '' : c) + '">' + wa(s) + '</g>'; }, o = lg.previousElementSibling!;
    nome('m-b', p.anello); lg.querySelector('.m-a')?.remove();
    nome('lg-sx', p.sx); nome('lg-dx', p.dx); nome('lg-stella', p.testa); lg.querySelector('.lg-viso')!.insertAdjacentHTML('beforeend', wa(p.viso));
    if (a.stile === 'Pixel') for (const [c, s] of LEGGE) nome(c, avvolgi(sprite(s, a)), c === 'lg-occhi' ? o : lg);
  }
  const LEGGE: [string, string][] = [['lg-archi', OCCHI], ['lg-occhi', '!15:tt../tt..'], ['lg-b0', '!19:t../tt'], ['lg-b1', '!19:tt/t'], ['lg-b2', '!19:ttt/tt/t'], ['lg-b3', '!19:tt/t..'], ['lg-cigli', ''], ['lg-libro', '24:.bbbbbbbb./bbnnnnnbbg/bbbbbbbbbbg/bbnnnnnnbbg/bbbbbbbbbbg/ffffffffffff']];
  const vestiTutti = () => document.querySelectorAll('.masc').forEach(vesti);
  function salva(x: AspettoWind): void {
    const i = imp(); if (Object.keys(x).length) i.aspettoWind = x; else delete i.aspettoWind;
    Stato.salva(i); vestiTutti();
  }

  // ---------- «Il tuo Wind» ----------
  const RIGHE: [string, string][] = [['stile', 'Stile'], ['colori', 'Colori'], ['faccia', 'Espressione'], ['testa', 'In testa'], ['viso', 'Sul viso'], ['lati', 'Ai lati'], ['collo', 'Al collo']];
  const PARTI: [string, string][] = [['anello', 'Anello'], ['luce', 'Segno e nastro'], ['cosa', 'Accessori']];
  function apri(): void {
    const IOS = CSS.supports('-webkit-touch-callout', 'none');
    let x: AspettoWind = { ...scelto() };
    const std = pieno({}) as Record<string, unknown>, val = (k: string) => (pieno(x) as Record<string, unknown>)[k];
    /** Si salva solo ciò che è diverso dallo standard. */
    const cambia = (k: string, v: string | string[]) => {
      const n = { ...x, [k]: v } as Record<string, unknown>;
      for (const c of Object.keys(n)) if (JSON.stringify((pieno(n) as Record<string, unknown>)[c]) === JSON.stringify(std[c])) delete n[c];
      x = n as AspettoWind; salva(x); aggiorna();
    };
    const nomeTinta = (k: string) => TINTE[k].find(t => t[1] === val(k))?.[0] || 'Un altro';
    const valore = (k: string) => k === 'colori' ? PARTI.map(p => nomeTinta(p[0])).join(', ') : k === 'viso' ? (val(k) as string[]).join(', ') || 'Niente' : String(val(k));
    const grande = h('div.wind-vista', { role: 'img', 'aria-label': 'Anteprima del tuo Wind' }), piccolo = h('div.wind-vista.mini', { 'aria-hidden': 'true' });
    const base = h('button.btn.neutro.piccolo', { type: 'button', onclick: () => { x = {}; salva(x); aggiorna(); } }, 'Torna allo standard') as HTMLButtonElement;
    const aggiornate: (() => void)[] = [], aggiorna = () => { grande.innerHTML = piccolo.innerHTML = disegno(x); base.disabled = !Object.keys(x).length; aggiornate.forEach(f => f()); };
    const scelta = (k: string, v: string): HTMLElement => {
      const piu = k === 'viso', dis = h('span.wind-vista', { 'aria-hidden': 'true' });
      const b = h('button.acc-scelta', { type: 'button', role: piu ? 'checkbox' : 'radio', onclick: () => { const l = val('viso') as string[]; cambia(k, !piu ? v : l.includes(v) ? l.filter(y => y !== v) : [...l, v]); } }, dis, h('span', null, v));
      aggiornate.push(() => { b.setAttribute('aria-checked', String(piu ? (val(k) as string[]).includes(v) : val(k) === v)); if (b.closest('details')!.open) dis.innerHTML = disegno({ ...x, [k]: piu ? [v] : v }); });
      return b;
    };
    const tinte = ([k, t]: [string, string]): HTMLElement => {
      const nome = h('span.tenue', null), altro = h('input', { type: 'color', 'aria-label': t + ': un altro colore', onchange: (e: Event) => cambia(k, (e.target as HTMLInputElement).value) }) as HTMLInputElement;
      const l = TINTE[k].map(([n, c]) => { const b = h('button', { type: 'button', role: 'radio', 'aria-label': n, onclick: () => cambia(k, c) }, h('span.campione', { style: { background: c } })); aggiornate.push(() => { const si = val(k) === c; b.setAttribute('aria-checked', String(si)); b.firstElementChild!.classList.toggle('attivo', si); }); return b; });
      aggiornate.push(() => { nome.textContent = nomeTinta(k); altro.value = String(val(k)); });
      return h('div', null, h('div.wind-tinta', null, h('b', null, t), nome), h('div.wind-tinte', { role: 'radiogroup', 'aria-label': t }, l, altro));
    };
    const righe = RIGHE.map(([k, t]) => {
      const v = h('span.tenue.piccolo', null); aggiornate.push(() => { v.textContent = valore(k); });
      return h('details.personalizza', { name: 'wind-aspetto', ontoggle: () => aggiorna() }, h('summary', null, h('span', null, t), v, icona('dx', 16)),
        k === 'colori' ? h('div', null, PARTI.map(tinte)) : h('div.acc-scelte', { role: k === 'viso' ? 'group' : 'radiogroup', 'aria-label': t },
          (k === 'stile' ? STILI : k === 'viso' ? Object.keys(VISO) : Object.keys(VOCI[k as 'faccia'])).map(o => scelta(k, o))),
        // al leggio (07-leggio.ts, `muoveOcchi`: stessa chiave e stessa partenza). Del dispositivo, non sincronizzato: il rischio per la voce è di iPhone e iPad
        k === 'faccia' ? rigaSi('Occhi che leggono, in lezione', (localStorage.getItem('imc-wind-occhi') || (IOS ? '0' : '1')) === '1', v => localStorage.setItem('imc-wind-occhi', v ? '1' : '0'), undefined,
          IOS ? 'Solo su questo dispositivo. Se la voce salta, spegnilo.' : 'Solo su questo dispositivo.') : null);
    });
    righe.forEach(r => r.querySelectorAll<HTMLElement>('[role=radiogroup]').forEach(g => aggiornate.push(frecce(g))));
    const corpo = h('div.modulo', null, h('div.wind-palco', null, grande, piccolo, base), righe);
    aggiorna(); foglio({ titolo: 'Il tuo Wind', corpo, senzaBozza: true, allaChiusura: () => disegna() });
  }
  return { pieno, disegno, vesti, vestiTutti, apri, STILI, VOCI: { ...VOCI, viso: VISO } };
})();
