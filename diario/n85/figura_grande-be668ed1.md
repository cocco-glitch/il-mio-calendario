# test/figura_grande.py, diff da 9b1e679f a be668ed1 (F, 31/12, 16:46Z)
````
DIFF INTERO DI test/figura_grande.py, 9b1e679f → be668ed1 (df945c0b..a3800fd4, impronta finale 9f3dea32717d9afb030f79bc9f8dee46ebe744ba33a491f5802bc1adce33b85d).
    
    @@ -5,7 +5,8 @@
     - D6 a tutto schermo «Apri nel libro» sta a sinistra accanto a «p. N»;
    -- D7 didascalia spezzata a fine riga nel PDF: «te- trossido» torna una parola, «cis- trans» tiene il trattino se il libro lo usa, se il libro non lo dice non si tocca, e «pre- e post-» neanche. Cinque materie, italiano e inglese;
    +- D7 didascalia spezzata a fine riga nel PDF: «te- trossido» torna una parola, «cis- trans» tiene il trattino se il libro lo usa, se il libro non lo dice non si tocca, «pre- e post-» neanche
    +  e nemmeno un prefisso davanti a una congiunzione («bi- o tridimensionali»), anche quando la fusione («bio») è una parola che il libro usa. Cinque materie, italiano e inglese;
     - D8 formule con pedici e apici: nella frase sotto la figura restano pedici e apici.
    
    @@ -48,13 +49,23 @@ (dentro D3, dopo la riga `if c['scorre']:` e la riga che prende x, y, su)
    -            for _ in range(12):   # dal basso della frase verso l'alto, più volte
    -                d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    -                for k in range(1, 9): d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y - su * k / 8}]}); pg.evaluate("() => new Promise(requestAnimationFrame)")
    +            for n in range(20):   # 20 volte: su, poi giù, e in fondo di nuovo su
    +                su = -abs(su) if n % 2 and n < 13 else abs(su)
    +                d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y if su > 0 else y + su}]})
    +                for k in range(1, 9): d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': (y if su > 0 else y + su) - su * k / 8}]}); pg.evaluate("() => new Promise(requestAnimationFrame)")
                     d.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); pg.evaluate("async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); }")
                 aspetta(pg, "() => { const s = document.querySelector('.lz-dice'); return !s || s.scrollTop + s.clientHeight >= s.scrollHeight - 1; }")
    Nella riga lunga che segue (la `z = pg.evaluate(...)`) cambia solo il testo del messaggio: «scorre fino in fondo col dito, la figura resta e l ultima riga esce dalla sfumatura» → «20 scorrimenti sulla frase, la figura resta aperta, si arriva in fondo e l ultima riga esce dalla sfumatura». Il codice dentro evaluate è identico.
    
    Blocco NUOVO, subito dopo `ctx.close()` di D3 e prima del commento `# D4`:
    +    for w, hh in ((360, 780), (1180, 820)):   # sulla figura invece chiude, ogni volta, e per quel nome non si riapre da sola
    +        ctx, pg = aperta(IT, w, hh); d = ctx.new_cdp_session(pg); chiuse = 0
    +        for n in range(20):
    +            if n: pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()")
    +            x, y = pg.evaluate("() => { const r = document.querySelector('.lz-foto').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    +            for k in range(1, 6): d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y - 10 * k}]}); pg.evaluate("() => new Promise(requestAnimationFrame)")
    +            d.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); chiuse += pg.evaluate("() => !document.querySelector('.lz-apre')")
    +        pg.evaluate(SILENZIO); pg.evaluate("() => new Promise(ok => setTimeout(ok, 400))"); pg.evaluate('() => __passo()'); r = pg.evaluate("() => !!document.querySelector('.lz-apre')")
    +        ok(chiuse == 20 and not r and pg.evaluate("() => __tts.active()") and not pg.perr, 'D3 %d×%d: scorrere sulla figura la chiude %d volte su 20, alla frase dopo non si riapre (%s) e la voce continua %s' % (w, hh, chiuse, r, pg.perr[:1])); ctx.close()
    
    @@ -85,7 +96,17 @@ (in fondo alla tupla CASI di D7: la riga di Biology prende la virgola e seguono sette righe)
           ('Biology', 'Figure 2.1 Pre-', 'and post-synaptic cells of the junction', 'The two cells never touch each other.', 'Pre- and post-synaptic cells of the junction'),
    +      # (31/12, trovato da D) il prefisso sospeso davanti a una congiunzione non si unisce, nemmeno se la fusione è una parola del libro
    +      ('Radiologia', 'Figura 2.1 Immagini bi-', 'o tridimensionali del distretto', 'Nel bio di laboratorio si vedono le immagini tridimensionali.', 'Immagini bi- o tridimensionali del distretto'),
    +      ('Chimica', 'Figura 2.1 Il di-', 'o trisolfuro nel campione', 'Il dio antico e il trisolfuro non c'entrano fra loro.', 'Il di- o trisolfuro nel campione'),
    +      ('Physics', 'Figure 2.1 The ultra-', 'and infrared bands of the source', 'The ultraand bands are not a thing; infrared is.', 'The ultra- and infrared bands of the source'),
    +      # al contrario: la congiunzione dev'essere una parola intera, se no una parola vera spezzata non si cuce più
    +      ('Microbiologia', 'Figura 2.1 Il micro-', 'organismo nel terreno di coltura', 'Il microorganismo cresce lentamente.', 'Il microorganismo nel terreno di coltura'),
    +      ('Biochimica', 'Figura 2.1 Il co-', 'enzima della reazione descritta', 'Il coenzima si lega al sito.', 'Il coenzima della reazione descritta'),
    +      ('Biology', 'Figure 2.1 The inter-', 'ordinal relations of the groups', 'The interordinal relations are unclear.', 'The interordinal relations of the groups'),
    +      # (31/12, chiesto da B) la parola dopo il trattino comincia per «o» e continua con una lettera accentata: non è una congiunzione, si cuce lo stesso
    +      ('Medicina', 'Figura 2.1 Il micro-', 'oèdema del tessuto osservato', 'Il microoèdema si vede al microscopio.', 'Il microoèdema del tessuto osservato'))
    (l'apostrofo di «c'entrano» nel file è quello tipografico ’, non ')
    Il resto del file non cambia. Il diff di figura_voce_tocchi.py te l'ho già mandato per intero nel messaggio precedente (tre righe di `bordi` più la chiamata con `, 2`), e così le righe di prestazioni.py e CONSTRAINTS.md.
````
