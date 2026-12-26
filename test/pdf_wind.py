"""PDF senza testo fra PWA e Artefatto. PDF da 300 MB con IMC_PDF_GRANDE=1.
Drive simulato in una cache separata. Il connettore rifiuta l'originale e
limita a 40 i risultati. PDF.js reale (blocchi di byte grezzi dal 16/12), Claude sample simulato."""
import os
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from comune import artefatto, chiudi_rete, disco, servi


def scansione(path, pagine):
    # Immagini RGB non compresse, ultima pagina rossa da 12 MB, le altre blu.
    with path.open('wb') as f:
        pos = []
        def obj(dati):
            pos.append(f.tell())
            f.write(f'{len(pos)} 0 obj\n'.encode() + dati + b'\nendobj\n')
        f.write(b'%PDF-1.4\n')
        obj(b'<< /Type /Catalog /Pages 2 0 R >>')
        figli = ' '.join(f'{3+i*3} 0 R' for i in range(pagine))
        obj(f'<< /Type /Pages /Kids [{figli}] /Count {pagine} >>'.encode())
        for i in range(pagine):
            j = 3 + i * 3
            obj((f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 400] /Contents {j+1} 0 R '
                 f'/Resources << /XObject << /Foto {j+2} 0 R >> >> >>').encode())
            comandi = b'q 240 0 0 260 30 70 cm /Foto Do Q'
            obj(b'<< /Length %d >>\nstream\n' % len(comandi) + comandi + b'\nendstream')
            ultima = i == pagine - 1
            h = 2000 if ultima else 1000
            rgb = bytes([212, 35, 40] if ultima else [10, 70, 180]) * (2000*h)
            obj((f'<< /Type /XObject /Subtype /Image /Width 2000 /Height {h} '
                 f'/ColorSpace /DeviceRGB /BitsPerComponent 8 /Length {len(rgb)} >>\nstream\n').encode()
                + rgb + b'\nendstream')
        xref = f.tell()
        f.write(f'xref\n0 {len(pos)+1}\n0000000000 65535 f \n'.encode())
        for n in pos:
            f.write(f'{n:010} 00000 n \n'.encode())
        f.write(f'trailer\n<< /Size {len(pos)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())


PWA = """async () => {
  await caricaFontiDrive();
  const archivio = await caches.open('drive-simulato'), files = [];
  Object.defineProperty(Drive, 'collegato', {get: () => true});
  Drive.api = async () => ({modifiedTime: 'mod2'});
  Drive.cerca = async q => files.filter(x => x.name.startsWith(q)).slice(-40);
  Drive.sottocartella = async n => n;
  Drive.carica = async (name, cart, data, mime, esiste) => {
    const id = esiste || 'parte-' + files.length;
    if (!esiste) files.push({name, id});
    if (data.size > 9e6) throw Error('Parte troppo grande');
    await archivio.put('/drive/' + id, new Response(data));
    return id;
  };
  Drive.scaricaTesto = async id => (await archivio.match('/drive/' + id)).text();
  const file = document.querySelector('#scansione').files[0];
  PdfCache.prendi = async () => new Uint8Array(await file.arrayBuffer());
  localStorage.setItem('imc-pezzi:libro@mod2', '3');
  await FontiStudioDrive.scaricaLibro(new Map([['libro', 'Atlante.pdf']]), document.createElement('button'));
  const indice = files.find(x => x.name.endsWith('.json'));
  if (file.size < 20e6) {
    // Indice a metà (solo il primo blocco) e due preparazioni insieme: un solo lavoro, ogni blocco ricaricato una volta.
    const prima = JSON.parse(await Drive.scaricaTesto(indice.id));
    prima.blocchi = prima.blocchi.slice(0, 1); prima.completo = false;
    await Drive.carica(indice.name, 'Pezzi', JSON.stringify(prima), 'application/json', indice.id);
    await Promise.all([1, 2].map(() => PdfPezzi.prepara({id:'libro', modificato:'mod2'}, file)));
    if (files.filter(x => x.name.endsWith('.b2')).length !== 2) throw Error('Scritture duplicate nel ripristino');
  }
  return {files, indice: JSON.parse(await Drive.scaricaTesto(indice.id))};
}"""

ARTEFATTO = """window.__letture = []; window.__wind = [];
window.__mascotteAuto = true;
window.claude = {use: async nome => {
  if (nome === 'sample') return async (turni, opzioni) => {
    const img = opzioni.images?.[0];
    const c = document.createElement('canvas'), ctx = c.getContext('2d');
    if (img) ctx.drawImage(await createImageBitmap(img), 0, 0, 100, 100);
    const lezione = turni.some(t => t.content.includes('Spiega il concetto'));
    __wind.push({lezione, tipo: img?.type, pixel: Array.from(ctx.getImageData(50,50,1,1).data)});
    if (lezione) return {text:'Il disegno è rosso.',modelTierApplied:opzioni.modelTier};
    if (__wind.length === 3) return {text:JSON.stringify({carte:[{f:'Colore?',r:'Blu'}]}), modelTierApplied:opzioni.modelTier};
    const azioni = __wind.length === 2 ? [{tipo:'carte_pagina',n:1}] : [];
    return {text: JSON.stringify({risposta:'Ricevuto', azioni}), modelTierApplied:opzioni.modelTier};
  };
  if (nome !== 'mcp') return null;
  return {callTool: async (server, tool, a) => {
    if (tool === 'get_file_metadata') return {payload:{id:a.fileId, modifiedTime:'mod2'}};
    if (tool === 'search_files') {
      const q = a.query.match(/title contains '([^']+)'/);
      const files = q ? window.__files.filter(x=>x.name.startsWith(q[1])).slice(-a.pageSize) : [];
      return {payload:{files}};
    }
    if (tool !== 'download_file_content' || a.fileId === 'libro') throw Error('Limite di 10 MB');
    __letture.push(a.fileId);
    const r = await (await caches.open('drive-simulato')).match('/drive/'+a.fileId);
    const blob = await r.blob();
    const data = await new Promise(resolve => {
      const fr = new FileReader(); fr.onload = () => resolve(fr.result.split(',')[1]); fr.readAsDataURL(blob);
    });
    return {payload:{content:data, mimeType:blob.type}};
  }};
}};"""

rad = Path(__file__).resolve().parents[1]
subprocess.run(['node', 'build-artefatto.mjs'], cwd=rad, check=True, capture_output=True)
casa = tempfile.TemporaryDirectory(); [os.symlink(da, os.path.join(casa.name, a)) for a, da in (('dist', rad / 'dist'), ('dist-artefatto', artefatto()))]   # stesso indirizzo per le due build: il PDF in cache è di tutte e due
srv, base = servi(casa.name)
n = 49 if os.getenv('IMC_PDF_GRANDE') else 2
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    path = Path(tmp) / 'Atlante.pdf'
    scansione(path, n)
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, service_workers='block')
    chiudi_rete(ctx)
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(base + 'dist/index.html')
    pg.wait_for_selector('.tabbar')
    pg.evaluate("""() => {const e=document.createElement('input'); e.type='file'; e.id='scansione'; document.body.append(e)}""")
    pg.locator('#scansione').set_input_files(str(path))
    data = pg.evaluate(PWA)
    indice = data['indice']
    assert indice['completo'] and indice['pagine'] == n and indice['formato'] == 'imc-blocchi-1', indice
    assert len(indice['blocchi']) == -(-path.stat().st_size // 9_000_000) and indice['byte'] == path.stat().st_size, indice
    assert not any(x['name'].startswith('testo-') for x in data['files'])
    print(path.stat().st_size, 'byte,', len(data['files']), 'file su Drive simulato', flush=True)
    pg.add_init_script(ARTEFATTO)
    pg.goto(base + 'dist-artefatto/index.html')
    pg.wait_for_selector('.tabbar')
    pg.evaluate("""async ([files,n]) => {
      window.__files=files;
      await caricaChunk('lettore.js',()=>typeof Lettore!=='undefined');
      await Lettore.apri(null,{nome:'Atlante.pdf',id:'locale-abc',drive:'libro',driveModificato:'mod1'}, n);
    }""", [data['files'], n])
    assert pg.locator('.lettore-area canvas').count(), pg.locator('body').inner_text()[-400:]
    pixel = pg.locator('.lettore-area canvas').evaluate('c => Array.from(c.getContext("2d").getImageData(c.width/2,c.height/2,1,1).data)')
    assert pixel[0] > 170 and pixel[2] < 80, pixel
    assert pg.locator('.pdf-num').inner_text().startswith(f'{n} / {n}')
    assert pg.evaluate('Lettore.ora().testo()') == ''
    for pagina in (n, n-1):
        if pagina < n:
            pg.locator('[aria-label="Pagina precedente"]').click()
        pg.locator('dialog.visore .masc-tasto').click()
        pg.get_by_label('Messaggio per la mascotte').fill('Spiegami la pagina' if pagina == n else 'Crea una flashcard')
        pg.keyboard.press('Enter')
        pg.wait_for_function('m => __wind.length === m', arg=n-pagina+1, timeout=10000)
        img = pg.evaluate('__wind.at(-1)')
        assert img['tipo'] == 'image/jpeg', img
        r, g, b, a = img['pixel']
        assert (r > 170 and b < 80) if pagina == n else (b > 140 and r < 60), img
        if pagina < n:
            disco(pg, 'pieno'); pg.locator('.masc-chat').get_by_role('button', name='Avvia').click(timeout=5000)
            pg.wait_for_function('() => __wind.length === 3', timeout=5000)
            pg.locator('.masc-msg.lei', has_text='Non ancora salvato').wait_for(); disco(pg); pg.locator('.masc-msg.lei', has_text='flashcard nel mazzo').wait_for()   # 23/12
            carta = pg.evaluate('__wind[2]')
            assert carta['tipo'] == 'image/jpeg' and carta['pixel'][2] > 140, carta
        pg.keyboard.press('Escape')
        pg.wait_for_selector('.masc-chat', state='detached')
    pg.evaluate("""async n => {
      await Stato.salva({id:'atlante', type:'libro', nome:'Atlante', materia:'Arte', updatedAt:0,
        pdf:[{id:'locale-abc', versione:'abc', drive:'libro', driveModificato:'mod1', nome:'Atlante.pdf'}]});
      await caricaChunk('lezione.js',()=>typeof Lezione!=='undefined');
      await Lezione.apri('atlante',[n]);
    }""", n)
    pg.wait_for_function("() => __wind.some(x=>x.lezione) || document.body.innerText.includes('Non riesco a preparare') || document.body.innerText.includes('Wind non è riuscito')", timeout=10000)
    assert pg.evaluate('__wind.some(x=>x.lezione)'), pg.locator('body').inner_text()[-600:]
    lezione = pg.evaluate('__wind.find(x=>x.lezione)')
    assert lezione['tipo'] == 'image/jpeg' and lezione['pixel'][0] > 170, lezione
    assert not errors, errors
    br.close()
srv.shutdown()
print('TUTTO OK — PDF senza testo, pagina oltre 10 MB, cambio pagina e pixel del JPEG in chat, flashcard e lezione')
