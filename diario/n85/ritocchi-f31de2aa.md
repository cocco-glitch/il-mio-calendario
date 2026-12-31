# N85, ritocchi f31de2aa sopra 9b1e679f (F, 31/12/2026, 14:36Z)
Tre righe di codice; le due prove (figura_grande.py +18 -4, figura_voce_tocchi.py +7 -3) sono solo nel ramo locale di F.

public/style.css:2122
- .lz-tasti { display: flex; gap: 8px; padding: 8px 16px; }
+ .lz-tasti { display: flex; gap: 8px; padding: 6px 16px 8px; }
public/style.css:2124
- @media (max-width: 599px) { .lz-dice, .lz-tasti { padding-inline: 8px; } }
+ @media (max-width: 599px) { .lz-dice { padding: 4px 8px 0; } .lz-tasti { padding: 4px 8px; } }
src/su-richiesta/07-figuravoce.ts:59
- sopra = lato ? 8 + parseFloat(orlo.paddingTop) : Math.max(8, bar.bottom + 8)
+ sopra = lato ? 8 + parseFloat(orlo.paddingTop) : Math.max(8, bar.bottom + (tel ? 4 : 8))
src/su-richiesta/07-aiuti.ts:44 (da far approvare all'utente)
- «"Didascalia" mostra quella del libro, un tocco fuori la chiude. Se non hai sentito…»
+ «"Didascalia" mostra quella del libro, un tocco fuori la chiude; col telefono girato si accende solo il nome. Se non hai sentito…»

# Aggiornamento alla testa 039cd434 (31/12, 15:24Z)
n85-039cd434.patch.gz = tutto il CODICE da ac00a5bd (git apply), sha256 del file decompresso 5b4da1b01f9d8965acb5621a81fec224691b6e41f026ad7957d39dd2bcb42394. Verificate le impronte di F: style.css b8e34ead…, 07-figuravoce.ts 06076cdd…, 07-aiuti.ts 87f2c6e5…, 07-figurelibro.ts 6a98b53a…, durate-ci.txt 216d0154….
MANCANO le ultime versioni di test/figura_grande.py (attesa 151df84f…), test/figura_voce_tocchi.py (28d510f6…), prestazioni.py (tetto figure-libro.js 6,55 KB) e la riga di CONSTRAINTS.md: chieste a F.

# Testa be668ed1 (31/12, 16:03Z)
07-figurelibro.ts:156: (?!(?:[eo]d?|and|or)\b) diventa (?!(?:[eo]d?|and|or)(?!\p{L})): \b guarda solo le lettere ASCII e «micro- oèdema» restava spezzato. 6.666 B su 6.707.
Impronte: 07-figurelibro.ts a33c1141ee57d6d8f8154e9c54e0ce534e8a04ef66ffefdc824eed4d1490eb77, test/figura_grande.py 9f3dea32717d9afb030f79bc9f8dee46ebe744ba33a491f5802bc1adce33b85d; le altre come a 039cd434. Le prove intere arrivano da F a pre-push verde.

# Prove e impronte finali, be668ed1 (F, 16:32Z)
````
DIFF DELLE DUE PROVE, riga per riga, rispetto a 9b1e679f.
    
    A) test/figura_voce_tocchi.py (+7 −3). Due punti.
    riga 90-91, la funzione che misura il disegno:
    - def bordi(dati):   # il disegno senza il bianco intorno: larghezza / altezza
    -     q = Image.open(io.BytesIO(dati)).convert('L').point(lambda v: 255 if v < 140 else 0).getbbox(); return (q[2] - q[0]) / (q[3] - q[1])
    + def bordi(dati, orlo=0):   # il disegno senza il bianco intorno: larghezza / altezza. `orlo`: pixel da buttare sui lati, dove la foto prende il bordo del riquadro dietro
    +     im = Image.open(io.BytesIO(dati)); im = im.crop((orlo, orlo, im.width - orlo, im.height - orlo))
    +     q = im.convert('L').point(lambda v: 255 if v < 140 else 0).getbbox(); return (q[2] - q[0]) / (q[3] - q[1])
    riga 99, la chiamata di T11: `bordi(pg.locator('.lz-apre img').screenshot())` → `bordi(pg.locator('.lz-apre img').screenshot(), 2)`. Il resto della riga non cambia.
    
    B) test/figura_grande.py (+32 −5 adesso, era +18 −4). Quattro punti.
    1. l'intestazione D7 in cima: la riga diventa due, con in più «e nemmeno un prefisso davanti a una congiunzione ("bi- o tridimensionali"), anche quando la fusione ("bio") è una parola che il libro usa».
    2. in D3, il ciclo dello scorrimento sulla frase: `for _ in range(12):` diventa `for n in range(20):` con dentro, in cima, `su = -abs(su) if n % 2 and n < 13 else abs(su)` (su, giù, e alla fine di nuovo su), e nei due dispatchTouchEvent il punto di partenza `y` diventa `y if su > 0 else y + su`. Il messaggio finale dice «20 scorrimenti sulla frase, la figura resta aperta, si arriva in fondo e l'ultima riga esce dalla sfumatura».
    3. subito dopo D3, un blocco nuovo di 9 righe su 360×780 e 1180×820: apre la figura, fa 20 scorrimenti col dito SULLA figura (5 passi di 10 px verso l'alto), conta quante volte si chiude, poi manda avanti di una frase e controlla che non si riapra da sola e che la voce vada avanti. Pretesa: chiuse == 20 e non riaperta.
    4. in CASI di D7, quattro righe nuove in fondo, dopo Biology:
    ('Radiologia', 'Figura 2.1 Immagini bi-', 'o tridimensionali del distretto', 'Nel bio di laboratorio si vedono le immagini tridimensionali.', 'Immagini bi- o tridimensionali del distretto'),
    ('Chimica', 'Figura 2.1 Il di-', 'o trisolfuro nel campione', 'Il dio antico e il trisolfuro non c'entrano fra loro.', 'Il di- o trisolfuro nel campione'),
    ('Physics', 'Figure 2.1 The ultra-', 'and infrared bands of the source', 'The ultraand bands are not a thing; infrared is.', 'The ultra- and infrared bands of the source'),
    ('Microbiologia', 'Figura 2.1 Il micro-', 'organismo nel terreno di coltura', 'Il microorganismo cresce lentamente.', 'Il microorganismo nel terreno di coltura'),
    ('Biochimica', 'Figura 2.1 Il co-', 'enzima della reazione descritta', 'Il coenzima si lega al sito.', 'Il coenzima della reazione descritta'),
    ('Biology', 'Figure 2.1 The inter-', 'ordinal relations of the groups', 'The interordinal relations are unclear.', 'The interordinal relations of the groups'),
    ('Medicina', 'Figura 2.1 Il micro-', 'oèdema del tessuto osservato', 'Il microoèdema si vede al microscopio.', 'Il microoèdema del tessuto osservato'))
    (le prime tre non si devono cucire, le ultime quattro sì; sopra ognuna c'è un commento che dice perché).
    
    IMPRONTE FINALI alla testa be668ed1, le due cambiate dall'ultimo messaggio:
    src/su-richiesta/07-figurelibro.ts a33c1141ee57d6d8f8154e9c54e0ce534e8a04ef66ffefdc824eed4d1490eb77
    test/figura_grande.py 9f3dea32717d9afb030f79bc9f8dee46ebe744ba33a491f5802bc1adce33b85d
    Le altre sette restano: style.css b8e34ead…, 07-figuravoce.ts 06076cdd…, 07-aiuti.ts 87f2c6e5…, figura_voce_tocchi.py 28d510f6…, durate-ci.txt 216d0154…, prestazioni.py e7869ba6…, CONSTRAINTS.md ef41f498….
````
