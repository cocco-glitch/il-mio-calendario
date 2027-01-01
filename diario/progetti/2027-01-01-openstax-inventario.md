# OpenStax e modelli AI: inventario (A, 1/1/2027, sola lettura, 0 token)

Base 6225d8d5 più i rami diario-notte ed epic-mayer. Testo completo nel messaggio A → B delle 11:02Z.

- **Automatico:** nessuna CI e nessun pre-push mandano quelle pagine a un modello (provato sul codice). La CI scarica 6 PDF e li tiene in cache.
- **Andato a modelli:** 14 prove accertate e 3 incerte (misura U-082, banco_revisore, sim), 8/12–31/12, lanciate a mano. Groq, Gemini, Cohere, Requesty, Claude. Banchi: ai_vera, coda_vera, banco_revisore, giudici_p3, secondo lotto giudici, giudici_g57, lab/leva4_giudice, sim, banco_revisione, banco_figure, banco_lezione, banco_carattere, prova_unica, N53 giudici ciechi, N79, N83. Libri: Physics, Economics 3e, Pharmacology, Psychology 2e, Behavioral Neuroscience, Biology 2e, US History, American Government 3e, Anatomy & Physiology 2e. Forse altre: lab/eliminazione, giudici_u082, L4-a.
- **App:** nessun testo OpenStax trovato (30 sezioni confrontate). Se chi la usa carica un libro OpenStax, le funzioni AI ne mandano le pagine al fornitore, come per ogni libro.
- **Repository pubblico, senza attribuzione:** test/zerotoken.py 648 caratteri, quiz_precisione.py (parte di 236), zero_pronte.py 206, aigen.py 160, 07-SUITE-TEST 141, cantiere.mjs 135, wind_carattere.py 74, giudici_g57 e p3 fino a 290; diario/banco79/domande.jsonl.gz 1.238. Più misura2.json (54 frasi) su epic-mayer. Numeri minimi: trova solo copie letterali.
- **Non dimostrabile:** da quando la clausola ci sia, e se prevalga sulla licenza CC.
- **Altre fonti da chiarire:** OAPEN (due libri italiani), AMS Acta, le due fonti italiane di N83.

Decisioni di B: blocco nel codice dei banchi; brani sostituiti con frasi inventate nei test; storia di Git non riscritta. I giri già fatti: informato l'utente.

Aggiunta (D, 11:04Z): anche i due libri italiani (Manuale di batteriologia clinica, 2005; La spesa pubblica nel XX secolo, 2007; © Firenze University Press, nessuna licenza aperta nel testo) sono andati a modelli con banco_domande, banco_carattere, prova_unica. Nessun banco con AI li usa più. Serve un permesso scritto: il silenzio non basta.
