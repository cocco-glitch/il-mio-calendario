"""Lezione ad alta voce, tocchi a caso (23/12/2026, revisione 3.3): comandi della voce, risposte, livelli, concetti, cambio voce, audio
dell'app spento e domanda a Wind in ordine casuale (semi fissi: lo stesso seme rifà gli stessi tocchi). Dopo OGNI tocco:
- «Pausa» solo se qualcuno parla; «Riprendi» e «Riascolta» solo se tace; «Finito» e «Riascolta» sempre insieme;
- LezioneVoce.parla (lo leggono sync e ripresa degli errori) dice il vero; mai due letture insieme;
- mentre parla un paragrafo ne è evidenziato uno solo, a lettura finita nessuno; in pausa Wind è fermo;
- senza un salto dello studente nessun paragrafo è saltato o ripetuto: dopo un'interruzione si riparte da quello.
I semi pari sono su iPad simulato, con paragrafi di più frasi e «per frase» acceso e spento a caso (A10).
Lezione chiusa: non parla nessuno. Sul codice di 4c7e68a8 cadevano 23 giri su 25: ripresa dal paragrafo saltato, occhi in moto a voce ferma.
Più giri a mano: GIRI=95 SEME=1 python3 test/lezione_caso.py. Voce e AI simulate, Chromium 360×780 su dist-artefatto."""
import os, sys, random, json
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_rispiega_voce.py')
exec(open(_p).read().split('with sync_playwright() as pw:')[0].replace('__file__','_p'))
TTS=TTS.replace("window.__tts = { speak","window.__spegni = () => { S.suono = false; fuori('sound', { drawn: true, on: false }); ferma('viewer_stopped'); };\n  window.__tts = { speak"); assert '__spegni' in TTS
SPIA = """(() => { const t = window.__tts; window.__r = []; window.__pau = false; window.__sovr = 0;
  const sp = t.speak.bind(t), pa = t.pause, re = t.resume, st = t.stop; let gen = 0;
  t.speak = (r, o) => { __pau = false; if (t.active()) __sovr++; return sp(r, o); };
  t.pause = async () => { if (t.active()) __pau = true; return pa(); }; t.resume = async () => { __pau = false; return re(); }; t.stop = async () => { __pau = false; return st(); };
  t.onLine(e => { const l = __s.letture.at(-1).r.find(x => x.id === e.id); __r.push([__s.letture.length, e.id, l ? l.text : '?', Lezione.tutte()[0].pos, Lezione.tutte()[0].livello]); }); })()"""
STATO = """() => { const q = s => document.querySelector(s), v = q('.lz-voce'); const lz = Lezione.tutte()[0];
  return { on: !!v, tasto: q('.lz-voce [data-az=pausa]')?.textContent, scritta: q('.lz-voce-n')?.textContent, attiva: __tts.active(), dice: LezioneVoce.parla, pausa: __pau, suono: __s.suono, ora: [...document.querySelectorAll('.lz p.ora')].map(p => p.textContent.slice(0, 18)),
    riga: __r.at(-1), righe: __r.length, sovr: __sovr, tratti: document.querySelectorAll('.lz-traccia span.ora').length, now: q('.lz-traccia')?.getAttribute('aria-valuenow'), max: q('.lz-traccia')?.getAttribute('aria-valuemax'), pos: lz.pos, liv: lz.livello,
    scheletro: !!q('.lz-testo .scheletro') || !lz.schermate[lz.pos].testo, qualimoto: [...(q('.lg')?.getAnimations({ subtree: true }) || []), ...(q('.lgo')?.getAnimations({ subtree: true }) || [])].filter(a => a.playState === 'running').map(a => [a.effect.target.getAttribute('class'), a.effect.getTiming().duration, a.currentTime, a.playbackRate, a.pending, JSON.stringify(a.effect.getKeyframes()[1].transform)].join(' ')), moto: [...(q('.lg')?.getAnimations({ subtree: true }) || []), ...(q('.lgo')?.getAnimations({ subtree: true }) || [])].filter(a => a.playState === 'running').length }; }"""
CLIC = "s => { const e = document.querySelector(s); if (!e || e.disabled || e.getAttribute('aria-disabled') === 'true') return false; e.click(); return true; }"
AZ = ['passo'] * 9 + ['pausa']*3 + ['avanti','avanti','indietro','riga','destra','sinistra','Home','End','livello','conc+','conc-','sbaglia','ritmo','voce','suono','spegni','scrivi','annulla','rapido']
# iPad: solo lì c'è «per frase» (Ascolta.puoFrasi)
IPAD = "(() => { const s = CSS.supports.bind(CSS); CSS.supports = (...a) => a[0] === '-webkit-touch-callout' || s(...a); })(); localStorage.setItem('imc-voce-frasi', '%d')"
AZ_IPAD, SAMPLE_IPAD = AZ + ['frasi'] + ['passo'] * 12, SAMPLE
for x, y in (('dai gradienti degli ioni [p. 1].', 'dai gradienti degli ioni [p. 1]. Gli ioni sono cariche in moto [p. 1]. La membrana li separa [p. 1].'), ('lo rendono negativo [p. 2].', 'lo rendono negativo [p. 2]. Restano aperti a riposo [p. 2].'), ('crea la carica [p. 1].', 'crea la carica [p. 1]. Poi qualcuno esce [p. 1].')):
    assert x in SAMPLE, x; SAMPLE_IPAD = SAMPLE_IPAD.replace(x, y)
def calma(pg): pg.evaluate("() => new Promise(r => setTimeout(() => requestAnimationFrame(() => setTimeout(r, 0)), 60))")
def fa(pg, a, rnd):
    if a=='passo': return pg.evaluate("() => !__pau && __passo()")
    if a in ('pausa','avanti','indietro','ritmo'): return pg.evaluate(CLIC, '.lz-voce [data-az=%s]'%a)
    if a=='riga': k=rnd.random(); return pg.evaluate("k => { const t = document.querySelector('.lz-traccia'); if (!t || !t.children.length) return false; t.scrollIntoView({block:'nearest'}); const r = t.getBoundingClientRect(), o = { clientX: r.x + r.width * k, clientY: r.y + r.height / 2, bubbles: true, pointerId: 1 }; t.setPointerCapture = () => {}; t.dispatchEvent(new PointerEvent('pointerdown', o)); t.dispatchEvent(new PointerEvent('pointerup', o)); return true; }", k)
    if a in ('destra','sinistra','Home','End'): return pg.evaluate("k => { const t = document.querySelector('.lz-traccia'); if (!t) return false; t.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true })); return true; }", {'destra':'ArrowRight','sinistra':'ArrowLeft'}.get(a,a))
    if a=='livello': return pg.evaluate("k => { const b = [...document.querySelectorAll('.lz button')].filter(x => /^(Semplice|Medio|Dettagliato)$/.test(x.textContent)); if (!b.length) return false; b[k].click(); return true; }", rnd.randrange(3))
    if a in ('conc+','conc-'): return pg.evaluate("t => { const b = [...document.querySelectorAll('.lz-nav .btn')].find(x => x.textContent.includes(t)); if (!b || b.disabled) return false; b.click(); return true; }", 'Avanti' if a=='conc+' else 'Indietro')
    if a=='sbaglia': return pg.evaluate("() => { const o = [...document.querySelectorAll('.lz-dom .lz-q .qz-opz-b')].filter(b => !b.disabled && /Dal colore|Quattro|Calcio|La luce/.test(b.textContent)); if (!o.length) return false; o[0].click(); return true; }")
    if a=='frasi': return pg.evaluate("() => { if (!Ascolta.puoFrasi()) return false; Ascolta.mettiFrasi(!Ascolta.frasi()); return true; }")
    if a=='voce': return pg.evaluate("() => { const f = LezioneVoce.sospendi(); f?.(); return !!f; }")
    if a=='suono': return pg.evaluate("() => { if (__s.suono) __spegni(); else __accendi(); return true; }")
    if a=='spegni': r=pg.evaluate(CLIC,'[data-az=ascolta]'); calma(pg); pg.evaluate(CLIC,'[data-az=ascolta]'); return r
    if a=='scrivi': return pg.evaluate("() => { const i = document.querySelector('.lz-chiedi input'); if (!i) return false; i.focus(); i.value = 'Quanti'; i.dispatchEvent(new InputEvent('input', { bubbles: true, data: 'Q' })); return true; }")
    if a=='annulla': return pg.evaluate("() => { const b = document.querySelector('.lz-azioni .btn'); if (!b) return false; b.click(); return true; }")
    if a=='rapido': return pg.evaluate("s => { const e = document.querySelector(s); if (!e) return false; e.click(); e.click(); return true; }", '.lz-voce [data-az=pausa]')
SALTI={'avanti','indietro','riga','destra','sinistra','Home','End','livello','conc+','conc-','sbaglia','spegni'}
def controlla(s, prima, a):
    g=[]
    if not s['on']: 
        if s['attiva']: g.append('voce spenta ma parla')
        return g
    if s['scheletro']: return g
    t=s['tasto']; parla=s['attiva'] and not s['pausa']
    if t=='Pausa' and s['suono'] and not parla: g.append('dice «Pausa» ma non parla nessuno')
    if t!='Pausa' and parla: g.append('dice «%s» ma parla'%t)
    if (s['scritta']=='Finito')!=(t=='Riascolta'): g.append('«Finito» e «Riascolta» non insieme')
    if t=='Riascolta' and (s['ora'] or s['tratti']): g.append('finito ma un paragrafo è evidenziato')
    if s['dice']!=parla: g.append('LezioneVoce.parla=%s ma parla=%s'%(s['dice'],parla))
    if s['sovr']: g.append('due letture insieme')
    if parla and s['riga'][1][0]=='p':
        if len(s['ora'])!=1: g.append('parla un paragrafo ma ne sono evidenziati %d'%len(s['ora']))
    if not parla and s['moto'] and t=='Riprendi': g.append('non parla ma %d animazioni'%s['moto'])
    return g
FRASI = []
def giro(b, seme, passi=45, mascotte=True):
    ipad = seme % 2 == 0; rnd=random.Random(seme); ctx=b.new_context(viewport={'width':360,'height':780},locale='it-IT',timezone_id='Europe/Rome',service_workers='block')
    for x in (*([IPAD % 1, SAMPLE_IPAD] if ipad else [SAMPLE]),TTS,SPIA,"localStorage.setItem('imc-mascotte', '%d'); localStorage.setItem('imc-ascolta', '1')"%mascotte): ctx.add_init_script(x)
    pg=ctx.new_page(); er=[]; pg.on('pageerror',lambda e: er.append(str(e))); pg.goto(base+'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO,['lz-bio','Fisiologia','Fisiologia',BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }))")
    pg.wait_for_selector('.lz-dom .lz-q',timeout=15000); aspetta(pg,"() => !!document.querySelector('.lz-voce')"); pg.evaluate("() => __accendi()"); aspetta(pg,"() => __tts.active()")
    salto=False; storia=[]; guai=[]; prima=pg.evaluate(STATO)
    for i in range(passi):
        a=rnd.choice(AZ_IPAD if ipad else AZ)
        if ipad and not prima['suono'] and rnd.random() < .3: a = 'suono'   # se no metà giro passa ad audio spento
        if ipad and prima['tasto'] != 'Pausa' and rnd.random() < .3: a = 'pausa'
        r=fa(pg,a,rnd); storia.append(a if r else '('+a+')'); calma(pg); s=pg.evaluate(STATO); g=controlla(s,prima,a)
        for _ in range(8):   # un gesto già partito finisce entro 280 ms: si riguarda finché le proprietà tornano vere, al più ~0,8 s
            if not g: break
            calma(pg); s = pg.evaluate(STATO); g = controlla(s, prima, a)
        nuove=pg.evaluate("n => __r.slice(n)",prima['righe'])
        if r and a in SALTI or a in('pausa','rapido') and prima['tasto']=='Riascolta': salto=True
        if r and nuove and not salto and a not in SALTI and not (a in('pausa','rapido') and prima['tasto']=='Riascolta') and prima['riga']:
            u,v=prima['riga'],nuove[0]; stesso=u[3:]==v[3:] and (u[2].startswith('Immagina')or u[2].startswith('Se gli'))==(v[2].startswith('Immagina')or v[2].startswith('Se gli'))
            f=lambda x:(-1,0) if x=='t' else tuple(int(y) for y in (x[1:].split('.')+['0'])[:2])
            if stesso:
                A,B=f(u[1]),f(v[1])
                if a=='passo' and not (B>A and B[0]-A[0]<=1): g.append('dopo %s viene %s'%(u[1],v[1]))
                if a!='passo' and B[0]!=A[0]: g.append('ripreso da %s invece che da %s (%s)'%(v[1],u[1],a))
        if g: guai.append((i,a,g,{k:s[k] for k in('tasto','scritta','attiva','pausa','suono','riga','ora','now','max','moto','qualimoto','pos','liv')},storia[-7:])); break
        if nuove: salto=False
        prima=s
    ch=0
    pg.evaluate("() => document.querySelector('.lz-nav').closest('.visore').querySelector('button').click()"); calma(pg)
    if pg.evaluate("() => __tts.active()"): guai.append(('chiusa','parla ancora',storia[-7:]))
    if er: guai.append(('errori',er[:2],storia[-7:]))
    FRASI.extend(pg.evaluate("() => __r.filter(x => x[1].includes('.')).map(x => x[1])")); ctx.close(); return guai,storia

with sync_playwright() as pw:
    b = pw.chromium.launch(); da, n = int(os.environ.get('SEME', 1)), int(os.environ.get('GIRI', 8)); fatti = set()
    for k in range(da, da + n):
        g, st = giro(b, k, 45 if k % 2 else 90); fatti |= set(st); ok(not g, 'seme %d: %d tocchi, tutte le proprietà vere%s' % (k, len(st), ' — ' + json.dumps(g, ensure_ascii=False)[:900] if g else ''))
    manca = {'pausa', 'avanti', 'indietro', 'riga', 'destra', 'End', 'livello', 'sbaglia', 'voce', 'suono', 'spegni', 'scrivi', 'rapido', 'frasi'} - fatti
    ok(not manca, 'i comandi sono stati provati davvero (mancano: %s)' % sorted(manca)); ok(len(FRASI) >= 15, 'su iPad si è letto davvero una frase alla volta (%d frasi dopo la prima)' % len(FRASI)); b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
