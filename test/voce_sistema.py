"""155 V0 (18/12/2026, scheda docs/scouting/2026-12-17-voci-naturali-offline.md): la voce del sistema si sceglie per qualità nota,
non per ordine d'elenco. Prima VoceStudio prendeva la prima voce `localService` della lingua: su iPad spesso una Eloquence
(«Eddy», «Flo»…), la più robotica. Regola sulla piattaforma, non sui contenuti (universale): Eloquence, voci «effetti» di Apple e
voci eSpeak del sistema scartate (filtri di Readium, json/filters/novelty.json e veryLowQuality.json, letti il 18/12); poi prima le
voci del dispositivo (funzionano senza rete), poi quelle segnate naturali/migliorate, poi le voci note in ordine di qualità
(Readium json/it.json, en.json). Una voce scelta nella tendina «Voce» vale per la sua lingua; se sparisce si torna ad Automatica.
- A iPad IT: Eddy ed Flo prima nell'elenco → vince Federica (nota, del dispositivo), non Eddy.
- B iPad EN: Albert, Eddy, Fred prima → vince Samantha; «Google US English» (in rete) non vince su una voce del dispositivo.
- C lettura vera (VoceStudio.dici): domanda di fisiologia IT con Federica, domanda di economia EN con Samantha, una voce per lettura.
- D voce scelta (Luca) rispettata per l'italiano; la lettura inglese usa la migliore inglese; voce scelta sparita → Automatica.
- E desktop tipo Edge: «Microsoft Elsa Online (Natural)» in rete e «Microsoft Elsa» locale → la locale; senza voci locali → Natural.
- F solo voci robotiche: una voce c'è comunque (meglio di nessuna).
- G tendina (Altro › Aspetto › Voce): Automatica e il gruppo «Voci del dispositivo» (IT poi EN, senza robotiche, «· in rete» se serve
  la rete); niente più gruppo eSpeak (V1, 20/12); riga diagnostica con i conteggi; scegliere una voce la salva, Automatica la toglie.
- J V1 regola C (SCOUT 2026-12-20 voci): su iOS la qualità sta nell'identificativo (com.apple.voice.premium|enhanced|compact), non nel
  nome: premium > enhanced > voci note > compact; due «Alice» (compact ed enhanced) → l'enhanced. Prima contava solo il nome.
- K V1 «Prova la voce» con una voce inglese scelta (Samantha): la frase di prova è in inglese e la dice Samantha (prima sempre
  in italiano, quindi con la migliore italiana: sull'iPad dell'utente «tutte uguali ad Alice»).
- L tutorial voci (21/12): «Come avere una voce migliore» nel foglio apre il fumetto con i passi di iOS («Leggi selezione», voce
  Migliorata) e di Android (dati vocali di Google), dentro 360×780; la riga «Automatica sceglie…» è passata nel tutorial.
- M (21/12) u.lang segue la lingua della voce usata (Daniel → en-GB, non en-US fisso; it_IT di Android → it-IT).
- H voci che arrivano dopo (Chrome: getVoices() vuoto fino a voiceschanged): la tendina si riempie.
- I 360 px senza scorrimento laterale, nessun errore JS.
Servizi simulati: speechSynthesis (getVoices con voci di iPad o di Edge, speak, voiceschanged)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, base = servi(os.path.join(QUI, '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def v(nome, lang, uri, loc=True, dft=False):
    return {'name': nome, 'lang': lang, 'voiceURI': uri, 'localService': loc, 'default': dft}
IPAD = [v('Eddy (Italiano (Italia))', 'it-IT', 'com.apple.eloquence.it-IT.Eddy', dft=True), v('Flo (Italiano (Italia))', 'it-IT', 'com.apple.eloquence.it-IT.Flo'),
        v('Luca', 'it-IT', 'com.apple.voice.compact.it-IT.Luca'), v('Federica', 'it-IT', 'com.apple.voice.compact.it-IT.Federica'),
        v('Alice', 'it-IT', 'com.apple.voice.compact.it-IT.Alice'),
        v('Albert', 'en-US', 'com.apple.speech.synthesis.voice.Albert'), v('Eddy (English (US))', 'en-US', 'com.apple.eloquence.en-US.Eddy'),
        v('Fred', 'en-US', 'com.apple.speech.synthesis.voice.Fred'), v('Brutte notizie', 'en-US', 'com.apple.speech.synthesis.voice.BadNews'),
        v('Google US English', 'en-US', 'Google US English', loc=False), v('Daniel', 'en-GB', 'com.apple.voice.compact.en-GB.Daniel'),
        v('Samantha', 'en-US', 'com.apple.voice.compact.en-US.Samantha'), v('Thomas', 'fr-FR', 'com.apple.voice.compact.fr-FR.Thomas')]
EDGE = [v('Microsoft Elsa Online (Natural) - Italian (Italy)', 'it-IT', 'Microsoft Elsa Online (Natural) - Italian (Italy)', loc=False),
        v('Microsoft Elsa - Italian (Italy)', 'it-IT', 'Microsoft Elsa - Italian (Italy)'),
        v('Microsoft Aria Online (Natural) - English (United States)', 'en-US', 'Microsoft Aria Online (Natural) - English (United States)', loc=False),
        v('Google UK English Male', 'en-GB', 'Google UK English Male', loc=False)]
ROBOT = [v('Eddy (Italiano (Italia))', 'it-IT', 'com.apple.eloquence.it-IT.Eddy'), v('Reed (English (US))', 'en-US', 'com.apple.eloquence.en-US.Reed')]

FINTO = """voci => { window.__sis = []; window.__voci = voci;
  class U { constructor(t) { this.text = t; this.lang = ''; this.voice = null; } }
  const ss = new EventTarget(); Object.assign(ss, { speaking: false, cancel() {}, getVoices: () => window.__voci,
    speak(u) { __sis.push({ t: u.text, l: u.lang, v: u.voice && u.voice.name, r: u.rate }); setTimeout(() => u.onend && u.onend(), 0); } });
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: ss });
  window.SpeechSynthesisUtterance = U; }"""
VS = "() => caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined').then(() => caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'))"
SCEGLI = "l => { const x = typeof VociLocali !== 'undefined' && VociLocali.sistema ? VociLocali.sistema(l) : null; return x && x.name; }"
LEGGI = """async ([q, o]) => { __sis.length = 0; await VoceStudio.dici(VoceStudio.domanda(q, o)); return __sis.map(x => x.v); }"""
IT = ['Quale proteina trasporta l’ossigeno nel sangue dei mammiferi?', ['L’emoglobina', 'La mioglobina', 'Il glucosio']]
EN = ['Which curve shifts to the right when the income of consumers rises?', ['The demand curve', 'The supply curve', 'The cost curve']]

with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(voci):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('(' + FINTO + ')(' + __import__('json').dumps(voci) + ')')
        pg.add_init_script("localStorage.setItem('imc-onboarding-saltato', '1'); window.__mascotteAuto = true;")
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(VS)
        return pg, errs

    pg, errs = apri(IPAD)
    ok(pg.evaluate(SCEGLI, 'it') == 'Federica', 'A iPad IT: vince Federica, non Eddy primo in elenco (%s)' % pg.evaluate(SCEGLI, 'it'))
    ok(pg.evaluate(SCEGLI, 'en') == 'Samantha', 'B iPad EN: vince Samantha, non Albert/Eddy/Fred né Google in rete (%s)' % pg.evaluate(SCEGLI, 'en'))
    it, en = pg.evaluate(LEGGI, IT), pg.evaluate(LEGGI, EN)
    ok(len(it) == 4 and set(it) == {'Federica'}, 'C lettura IT (fisiologia) tutta con Federica (%s)' % it)
    ok(len(en) == 4 and set(en) == {'Samantha'}, 'C lettura EN (economia) tutta con Samantha (%s)' % en)
    pg.evaluate("localStorage.setItem('imc-voce-sistema', 'com.apple.voice.compact.it-IT.Luca')")
    it, en = pg.evaluate(LEGGI, IT), pg.evaluate(LEGGI, EN)
    ok(set(it) == {'Luca'} and set(en) == {'Samantha'}, 'D voce scelta (Luca) per l\'italiano, la migliore inglese per l\'inglese (%s / %s)' % (set(it), set(en)))
    # M (21/12): u.lang segue la lingua della voce usata: Daniel (en-GB) legge in en-GB, non in en-US fisso; Luca resta it-IT
    pg.evaluate("localStorage.setItem('imc-voce-sistema', 'com.apple.voice.compact.en-GB.Daniel')"); pg.evaluate(LEGGI, EN)
    lg = pg.evaluate("__sis.map(x => [x.v, x.l])")
    ok(lg and all(x == ['Daniel', 'en-GB'] for x in lg), 'M voce Daniel scelta: u.lang en-GB, non en-US (%s)' % lg[:2])
    pg.evaluate("localStorage.setItem('imc-voce-sistema', 'com.apple.voice.compact.it-IT.Luca')"); pg.evaluate(LEGGI, IT)
    lg = pg.evaluate("__sis.map(x => [x.v, x.l])")
    ok(lg and all(x == ['Luca', 'it-IT'] for x in lg), 'M voce Luca: u.lang it-IT (%s)' % lg[:2])
    # M2: la velocità scelta resta applicata con la voce di sistema (il commento del 21/12 l'aveva inghiottita)
    pg.evaluate("localStorage.setItem('imc-voce-ritmo', '1.3')"); pg.evaluate(LEGGI, IT)
    rr = pg.evaluate("__sis.map(x => x.r)"); pg.evaluate("localStorage.removeItem('imc-voce-ritmo')")
    ok(rr and all(x is not None and abs(x - 1.3) < 1e-6 for x in rr), 'M2 velocità 1,3 applicata a ogni frase (%s)' % rr[:3])
    pg.evaluate("localStorage.setItem('imc-voce-sistema', 'voce-sparita')")
    ok(pg.evaluate(SCEGLI, 'it') == 'Federica', 'D voce scelta sparita → Automatica (%s)' % pg.evaluate(SCEGLI, 'it'))

    # G tendina
    pg.evaluate("localStorage.removeItem('imc-voce-sistema'); UI.altroSez = 'aspetto'; vai('altro')")
    pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click(); pg.locator('.foglio button', has_text='Scegli e prova').click()   # 19/12: dentro il foglio «Suoni e voce»
    sel = pg.get_by_label('Voce per Ascolta'); sel.wait_for(timeout=5000)
    gruppi = pg.evaluate("""() => { const s = document.querySelector('select[aria-label="Voce per Ascolta"]');
      return { primo: s.options[0].text, val: s.value, g: [...s.querySelectorAll('optgroup')].map(g => [g.label, [...g.children].map(o => o.text)]) }; }""")
    print('   tendina:', gruppi)
    g = gruppi['g']
    sis = g[0][1] if g else []
    ok(gruppi['primo'] == 'Automatica' and gruppi['val'] == '', 'G Automatica in cima e scelta (%s)' % gruppi['primo'])
    ok(len(g) == 1 and sis[:3] == ['Federica · italiano', 'Alice · italiano', 'Luca · italiano'] and 'Samantha · inglese' in sis and 'Daniel · inglese' in sis
       and 'Google US English · inglese · in rete' in sis and not any(x.startswith(('Eddy', 'Flo', 'Albert', 'Fred', 'Brutte', 'Thomas')) for x in sis),
       'G gruppo «Voci del dispositivo»: IT poi EN in ordine di qualità, senza robotiche né altre lingue (%s)' % sis)
    ok(not pg.locator('select[aria-label="Voce per Ascolta"] optgroup[label*="eSpeak"]').count(), 'G V1: nessun gruppo eSpeak (%s)' % [x[0] for x in g])
    diag = pg.locator('.foglio').get_by_text('Voci del dispositivo:')
    t = diag.inner_text() if diag.count() else ''
    ok('3 italiane' in t and '3 inglesi' in t and '6 robotiche escluse' in t, 'G riga diagnostica con i conteggi (%s)' % t)
    def metti(x):
        if pg.evaluate("x => [...document.querySelector('select[aria-label=\"Voce per Ascolta\"]').options].some(o => o.value === x)", x): sel.select_option(x)
    metti('s:com.apple.voice.compact.it-IT.Alice')
    ok(pg.evaluate("[localStorage.getItem('imc-voce-sistema'), localStorage.getItem('imc-voce-locale')]") == ['com.apple.voice.compact.it-IT.Alice', None],
       'G scegliere Alice la salva come voce del sistema (%s)' % pg.evaluate("[localStorage.getItem('imc-voce-sistema'), localStorage.getItem('imc-voce-locale')]"))
    metti('')
    ok(pg.evaluate("[localStorage.getItem('imc-voce-sistema'), localStorage.getItem('imc-voce-locale')]") == [None, None], 'G Automatica toglie la voce scelta')
    # K: «Prova la voce» con Samantha → frase inglese detta da Samantha
    metti('s:com.apple.voice.compact.en-US.Samantha'); pg.evaluate("__sis.length = 0")
    pg.locator('.foglio button', has_text='Prova la voce').click()
    pg.wait_for_function("() => __sis.length > 0", timeout=5000); k = pg.evaluate("__sis[0]")
    ok(k['v'] == 'Samantha' and k['l'] == 'en-US' and 'Which topic' in k['t'], 'K Prova con Samantha: frase inglese, voce Samantha (%s)' % k)
    metti('s:com.apple.voice.compact.it-IT.Luca'); pg.evaluate("__sis.length = 0")
    pg.wait_for_function("() => document.querySelector('.foglio button.btn') && /Prova la voce/.test([...document.querySelectorAll('.foglio button')].map(b => b.textContent).join())")
    pg.locator('.foglio button', has_text='Prova la voce').click()
    pg.wait_for_function("() => __sis.length > 0", timeout=5000); k = pg.evaluate("__sis[0]")
    ok(k['v'] == 'Luca' and k['l'] == 'it-IT' and 'Quale argomento' in k['t'], 'K Prova con Luca: frase italiana, voce Luca (%s)' % k)
    metti('')
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, 'I foglio della voce a 360 px senza scorrimento laterale')
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'voce-sistema-360.png'))
    # L tutorial voci (21/12, SCOUT 16 punto c): «Come avere una voce migliore» apre il fumetto con i passi di iOS e Android;
    # la riga «Automatica sceglie…» è passata nel tutorial (una riga in meno nel foglio)
    ok('Automatica sceglie' not in pg.locator('.foglio').last.inner_text(), 'L la riga «Automatica sceglie…» non è più nel foglio')
    pg.locator('.foglio .voce-migliore').filter(has_text='Come avere una voce migliore').click()
    a = pg.locator('.aiuto[data-aiuto="vocemigliore"]'); a.wait_for(timeout=5000)
    t = a.inner_text()
    ok(all(x in t for x in ('Automatica', 'Leggi selezione', 'Migliorata', 'Pronuncia', 'Android', 'Installa dati vocali')), 'L fumetto con Automatica, passi di iOS e di Android (%s…)' % t[:60])
    bb = a.bounding_box()
    ok(bb and bb['x'] >= 0 and bb['x'] + bb['width'] <= 360 and bb['y'] >= 0 and bb['y'] + bb['height'] <= 780, 'L fumetto tutto dentro 360×780 (%s)' % bb)
    ok(pg.evaluate("!!document.querySelector('dialog .aiuto[data-aiuto=\"vocemigliore\"]')"), 'L fumetto dentro il foglio (non inerte sotto il dialogo)')
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, 'L 360 px senza scorrimento laterale col fumetto aperto')
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'voce-migliore-360.png'))
    a.get_by_role('button', name='Ho capito').click()
    ok(not a.count() and pg.evaluate("(imp().aiutiVisti || []).includes('vocemigliore')"), 'L «Ho capito» chiude e lo segna come visto')
    ok(not errs, 'I iPad: nessun errore JS (%s)' % errs[:2])

    pg, errs = apri(EDGE)
    ok(pg.evaluate(SCEGLI, 'it') == 'Microsoft Elsa - Italian (Italy)', 'E Edge IT: la voce del dispositivo prima di quella in rete (%s)' % pg.evaluate(SCEGLI, 'it'))
    ok(pg.evaluate(SCEGLI, 'en') == 'Microsoft Aria Online (Natural) - English (United States)', 'E Edge EN senza voci locali: la Natural (%s)' % pg.evaluate(SCEGLI, 'en'))
    ok(not errs, 'I Edge: nessun errore JS (%s)' % errs[:2])

    # J: regola C sull'identificativo (iOS); prima della V1 l'enhanced perdeva contro la Federica compact (nota) e le due Alice pareggiavano
    pg, errs = apri([v('Alice', 'it-IT', 'com.apple.voice.compact.it-IT.Alice'), v('Federica', 'it-IT', 'com.apple.voice.compact.it-IT.Federica'),
                     v('Alice', 'it-IT', 'com.apple.voice.enhanced.it-IT.Alice'), v('Daniel', 'en-GB', 'com.apple.voice.compact.en-GB.Daniel'),
                     v('Ava', 'en-US', 'com.apple.voice.enhanced.en-US.Ava'), v('Zoe', 'en-US', 'com.apple.voice.premium.en-US.Zoe')])
    ok(pg.evaluate("l => { const x = VociLocali.sistema(l); return x && x.voiceURI; }", 'it') == 'com.apple.voice.enhanced.it-IT.Alice',
       'J IT: Alice enhanced prima di Federica compact e di Alice compact (%s)' % pg.evaluate("l => VociLocali.sistema(l).voiceURI", 'it'))
    ok(pg.evaluate("l => VociLocali.sistema(l).voiceURI", 'en') == 'com.apple.voice.premium.en-US.Zoe', 'J EN: premium (Zoe) > enhanced (Ava) > compact (Daniel) (%s)' % pg.evaluate("l => VociLocali.sistema(l).voiceURI", 'en'))
    ok(not errs, 'J: nessun errore JS (%s)' % errs[:2])

    pg, errs = apri(ROBOT)
    ok(pg.evaluate(SCEGLI, 'it') == 'Eddy (Italiano (Italia))' and pg.evaluate(SCEGLI, 'en') == 'Reed (English (US))', 'F solo voci robotiche: una voce c\'è comunque')

    pg, errs = apri([])
    pg.evaluate("UI.altroSez = 'aspetto'; vai('altro')")
    pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click(); pg.locator('.foglio button', has_text='Scegli e prova').click()   # 19/12: dentro il foglio «Suoni e voce»
    pg.get_by_label('Voce per Ascolta').wait_for(timeout=5000)
    pg.evaluate("v => { window.__voci = v; speechSynthesis.onvoiceschanged && speechSynthesis.onvoiceschanged(new Event('voiceschanged')); }", IPAD)
    n = pg.evaluate("() => [...document.querySelectorAll('select[aria-label=\"Voce per Ascolta\"] optgroup')].map(g => g.children.length)")
    ok(n[:1] == [6], 'H voci arrivate dopo (voiceschanged): la tendina si riempie (%s)' % n)
    ok(not errs, 'I voci tardive: nessun errore JS (%s)' % errs[:2])
    br.close()
srv.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
