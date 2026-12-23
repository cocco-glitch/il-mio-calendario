#!/bin/bash
# Esegue la build e tutti i test. Uso: bash test/tutti.sh   (codice di uscita 1 se un test fallisce)
# R15 U-038 (06/12), variabili facoltative; senza nessuna il comportamento è quello di prima:
#   GRUPPO=k/N    solo il gruppo k di N, bilanciati per durata con test/durate-ci.txt (la CI usa 1/6 … 6/6 dal 16/12)
#   SOLO="a b"    solo le voci nominate, come le stampa ELENCO (es. «e2e csp» o «centro.mjs»)
#   ELENCO=1      stampa le voci scelte senza build e senza eseguirle
#   TEMPO_MAX=s   ferma un test che supera s secondi (timeout di coreutils) e lo conta fallito
#   DURATE=file   aggiunge «voce secondi» per ogni test eseguito (per aggiornare test/durate-ci.txt)
#   SENZA_BUILD=1 non rifà la build (la fa una volta scripts/prepush.py, che lancia due istanze)
#   DETTAGLI=n    per un test Python fallito stampa anche le sue ultime n righe (diagnosi in CI, dove non si rilancia a mano)
export PYTHONUTF8=1   # Windows: accenti nei print dei test
cd "$(dirname "$0")/.." || exit 1
# RAMO DI PROVA, mai su main: ogni gruppo ripete solo ripresi_errori per trovare la causa del rosso intermittente
if [ -n "$GRUPPO" ] && [ -z "$ELENCO" ]; then node build.mjs > /dev/null; r=0; for i in 1 2 3 4 5 6 7 8; do echo "== giro $i"; python3 test/ripresi_errori.py > giro.txt 2>&1 || { r=1; grep -vE "^  ok" giro.txt | cut -c1-3000; }; done; exit $r; fi
# 06/12: i test Node di test/ (contratto.mjs falliva da v0.75.1 senza che la suite lo vedesse); analizza_indice e pilota-pagine sono strumenti, non test
MJS="ripresi correggi problemi centro testo_drive concetti contratto mappe_revisione archiviounico quizlivello copertura dossier finequiz fontidrive fontistudio motore profiliai qualitafontestudio quizsessione sessionestudio unita finestra cricchetti cantiere distrattori artefatto_build artefatto_motore artefatto_nuvola pacchetti_data ponte chunk_guardie chunk_guardie_casi piano_logiche fedele testo_wind pronuncia orologi unione_parti taratura"
PY="ripresi_errori piano_unico chiudi_uguale cambio_domanda quiz_problemi lezione_correggi e2e rifinitura sync studio fase4 versatile f1 f2 f3 ripianifica simulazioni deboli chiusura freddo studiaora sessione_operazioni sessione_metodi sessione_ripresa_quiz finequiz carte_richiesta quizsessione quiz_ambiente quiz_pilota oggi_pilota carte_pilota cal_pilota bib_pilota bib_indice mappa_pagine lettore blocco_app appunti_pilota crea_pilota quiz_piano prog_pilota set_pilota dialoghi_testo quiz_usabilita esame_strumenti formati_esame quiz_libro studio_verifica coda_studio componiquiz microstep_centro fonti_intervalli fonti_percorso fonti_multifile fonti_drive fonti_indice matrice preparazione statistiche_quiz cerca_studio archivio_unico aspetto aiuti file_multipli domande carte carte_ripasso appunti_selezione generatore vetro spiegazioni quizapp editor regole secondo aigen appunti penne calcoli gesti assistente memoria zerotoken chiavi v045_json v046_gateway v047_router v048_statq v049_versione v050_aggiorna v051_quote v052_multidominio neuro_certezza csp v057_bp6 importadrive importaparti v061_contratto v062_dossier v063_centro v064_ai v0642_codaquiz v065_router v065_qualita v065_ecosistema v065_collaudo v066_generatore v067_pianificazionequiz v0645_onboarding v0585_hud v0586_vicoli v059_coda collaudo_filiera inventario inventario_casi metriche_css mascotte_novita quiz_venti e1_rotazione prova_chiave prepara_esame lotto_adattivo distrattori_quota misura_quiz router_sovraccarico riparazione_quiz fonte_per_lotto rigenera_finestra router_limiti tetto_lotti revisore_pavimento guida_chiavi claude_chiave mascotte chiavi_uniche pdfjs_locale coda_prosegue avanzamento_esame rapido_bozza sicurezza_contenuti dati_danneggiati ondata0_dati ondata0_quiz allineamento_0751 registro_errori strato_dati r1_archivio r16_feedback pronta calibrazione r16_azioni r6_contenuti r15_buchi r15_ospite cricchetto_attese cricchetto_deboli r2_modali r14_serie_ics k02_audio u210_cors u209_ripianifica_ore u036_libro_diviso u027_minuti_voci u027_deboli_qc u202_versione_annulla u031_quiz_ricalcola u032_chiave_altra k08_editor_corso k08_wizard_materia u193_seconda_pausa u079_riduci_annulla u196_calcolatrice k10_liste_lunghe u066_mezzanotte u017_trascina_settimana k03_promemoria_silenzio k04_notifiche_spente u078_chiudi_quiz u151_elenco_quiz u139_timer_avviso u177_plurali u203_quiz_senza_locks u086_quiz_capitolo u060_promemoria_oggi u063_due_richieste u094_appunti_conflitto u062_assistente_biblioteca u156_indice_argomento qp_argomento_biblioteca u165_biblioteca_cerca u166_correggi_pagina u164_lettore_vai u145_agenda_data u143_campo_rapido u161_avvisi_evento u163_carta_appunto u199_richiamo_appunto u107_stato_esposto u169_soglia u071_aiuti_ovunque u096_piu_testata u064_sera_chiusura u072_percorsi_altro u109_contrasto_campi u106_nomi_accessibili u102_fascia_toccabile u148_lungo_orari k14_stampa u195_calcolatrice_telefono u025_bottoni_stretti u172_testi_due_righe u152_sessione_striscia u140_preparazione_quieta k13_anki_cloze k15_ios_opzioni u200_studia_restringi u055_ripassi_conta u082_nuove_sbagliate u082_livello u092_appunti_tetto u131_accesso_privato u035_materia_scelta u095_libro_panoramica u204_versione_indice u189_libro_senza_file u026_prompt_neutri u104_avviso_certezza u114_campione_accento u009_cancella_qui u134_hash_unico u050_pdf_altrove u144_indietro u146_ics_fuso u018_specchio k19_pacchetti_drive u149_editor_evento u090_appunti_simboli u159_calcolo_in_riga u176_testata_colonna u188_piano_avanzate u115_barra_interruttori u197_mano_riempimento u198_mano_elimina_pagina u173_nomi_doppi u158_modelli_unici u098_ripassa_ora preparazione_avvio u077_rifare_modifica u029_riprendi_quiz u061_cerca k18_dati_account u053_annulla_file u015_cambio_ora studiaora_avvio u088_annulla_barra u089_righe_carta u054_esame_piano_ai u124_drive_ridisegni u075_scarica_reimporta u075_formati u052_selettore_libri u052_fonti_biblioteca u052_mappa_unica u204_mappa_vecchia u204_lettore_misura appunti_asse appunti_riordino piano_ricalcola_avvio u070_settimana_sovrapposti coda_priorita coda_parallela voto_giudici quiz_numeri quiz_forme quiz_gemelle coda_riprova quiz_autonome quiz_precisione revisore_coppie ripara_quiz u178_bib_stella_selezione u101_stato_vuoto u080_quiz_strumenti u051_pdf_drive u024_contrasto u175_testo_minimo d10_note_appunti penna_mattonelle penna_tratto penna_dito penna_barra penna_pf u068_personalizza quiz_citnum quiz_schema revisione_ripresa router_attesa_tpm router_pausa_giorno router_gemini_pensiero router_blocco_e_quota revisione_mancante router_attesa_sovraccarico router_coda_continua coda_non_si_ferma schermo_acceso quiz_fatti nb2_mappa nb2_allinea mappe_editor mappe_appunti mappe_mano mappe_partenza mappe_revisione nb3_ascolta ascolta_velocita revisore_rilassato revisore_indizi finestra_revisori perche_quiz variante_l appunto_ricarica agenda_elimina scorrimento_ridisegno r3_ridisegno r3_accessibilita ocr_locale tasti_lunghi profilo_studio quiz_completamenti pillola_parziale zero_pronte distrattori_pronte coda_verifica hud_mancanti sw_versione sw_statici salvataggi_lotto ridisegno_visore serie_veloci avvio_avvisi sync_firma sync_bloccata memo_derivati agenda_corta agenda_voci u019_piano_impegni u187_deload intensita_personalizzata allinea_piani_ai u186_sera u186_allinea u194_vuoto u058_studio u056_riga piano_redesign u056_sim_piano u056_bib_indice u057_etichette u083_pagine u142_adesso u153_ripianifica u073_freddo_locale u073_simulazione_locale u073_scheda_quiz u073_padronanza u030_cerca_domande u030_allinea u074_ingressi u074_leggero avvio_leggero banca_scheda spazio_dispositivo copia_pdf_drive carte_auto carte_risposta taratura_ricordo richiamo_carta quiz_perche quiz_categoria rituali ripassi_memoria fine_passo_ics testo_drive_app lettore_testo_drive pdf_pezzi sync_tocco pdf_wind figura_vera tutorial_wind voci_volo fonti_testo_salvato artefatto_scheda_drive ponte_dati proteggi_dati quiz_redesign quiz_orizzontale centro_redesign studio_redesign segnaposto_360 altro_redesign prep_redesign finequiz_redesign mascotte_dettatura rapido_comandi promemoria_ai lezione lezione_schermate lezione_domande lezione_ripara lezione_ingressi lezione_figure figure_ritagliate figure_allineate quiz_foto didascalie_colonne lezione_parole lezione_contorno lezione_piano piano_ricetta p0_wind_fab p0_agenda_memoria p0_sync_ancora p0_record_opachi p0_copie_locali p0_chip_mese p144_movimento piano_indice_biblioteca indice_segnalibri programma_verifica p156_wizard p156_appunti_docx p156_ricalcola piani_equita tetto_persona lezione_ascolta voce_claude voce_unica voce_sistema genera_giornata coda_piano_indice giornata_pdf_grande prepara_claude stima_coda coda_piano_claude creaquiz_pdf_grande strumentiquiz_pdf_grande quizpiano_pdf_grande centro_appunti_pdf_grande idb_riapre lezione_dividi uso_registro tempo_lezioni colori_materia calendario_orizzontale andamento mascotte_arrivo mascotte_redesign carte_redesign studiaora_redesign bib_redesign progressi_redesign appunti_redesign suoni_matita a11y prestazioni richiamo_lezione u035_materie_sorgente qp_appunto studio_tre_viste ricordo_materia settimana_tutto_il_giorno liste_blocchi scout_b1_quiz_senza_chiave studia_ora_vuoto scout_b2_settimana_finale avvisi_liberi cursori_accento b4_capitolo_indice wind_spazio wind_schede sync_prima_sync sync_lezione aiuti_dopo_sync lezione_orizzontale artefatto_anteprima ponte_prima_sync b2_data_esame indice_ultimo r3_indice_segnalibri tasto_audio_host lezione_lunga lezione_lettore lezione_ferma lezione_rispiega_voce tasto_audio_quiz voce_host rilettura_suono r8_lettore_senza_mappa r8_quiz_indice wind_carattere piano_annota_righe cricchetto_popup ricalcola_ordine ricalcola_esame lezione_invarianza lezione_allinea lezioni_biblioteca trasferimento_file pillola_anello p8_lapidi_magre mazzi_piani cambio_giorno quiz_tipi quiz_annullata wind_quiz quiz_collega esito_esame memoria_unione backup_mancanti libro_unione legami_voce studio_minuzie materiali_unici wind_leggio studio_nuovo studio_materiali studio_piano studio_oggi ricalcola_minuti riparo_calcoli riparo_robustezza riparo_minori studio_accensione studio_decisioni studio_materie nuvola_leggera vecchie_schede quiz_rinumerati togli_importati campi_unione moduli_mancanti lezione_frasi riparo_account scollega_dispositivo blocco_accesso riparo_drive_doppi riparo_appunto_aperto unione_parti riparo_copie riparo_import riparo_interfaccia riparo_schede forma_dati forma_sync avvio_sicuro spesa_ai azioni_livelli cestino_schede altro_account varco_account condividi_mazzo"
VOCI="suite-node"; for t in $MJS; do VOCI="$VOCI $t.mjs"; done; VOCI="$VOCI $PY"
scelte=" $VOCI "
if [ -n "$GRUPPO" ]; then
  k=${GRUPPO%/*}; n=${GRUPPO#*/}
  case "$k/$n" in *[!0-9/]*|/*|*/) echo "GRUPPO=$GRUPPO: atteso k/N, es. 2/4"; exit 2;; esac
  if [ "$k" -lt 1 ] || [ "$k" -gt "$n" ]; then echo "GRUPPO=$GRUPPO: k fuori da 1…$n"; exit 2; fi
  # la voce più lunga va al gruppo più scarico (LPT); a parità vince l'ordine di VOCI: stesso risultato su ogni macchina
  scelte=" $(awk -v k="$k" -v n="$n" -v voci="$VOCI" '
    /^#/ || NF < 2 { next } { d[$1] = $2 + 0 }
    END {
      m = split(voci, v, " ")
      for (i = 1; i <= m; i++) { w[i] = (v[i] in d) ? d[v[i]] : 20; fatto[i] = 0 }
      for (g = 1; g <= n; g++) carico[g] = 0
      for (r = 1; r <= m; r++) {
        b = 0; for (i = 1; i <= m; i++) if (!fatto[i] && (b == 0 || w[i] > w[b])) b = i
        fatto[b] = 1; mg = 1; for (g = 2; g <= n; g++) if (carico[g] < carico[mg]) mg = g
        carico[mg] += w[b]; gruppo[b] = mg
      }
      for (i = 1; i <= m; i++) if (gruppo[i] == k) printf "%s ", v[i]
    }' test/durate-ci.txt)"
fi
if [ -n "$SOLO" ]; then
  f=""; for v in $SOLO; do case "$scelte" in *" $v "*) f="$f $v";; *) echo "SOLO: «$v» non è una voce di tutti.sh"; exit 2;; esac; done; scelte="$f "
fi
scelta() { case "$scelte" in *" $1 "*) return 0;; esac; return 1; }
if [ -n "$ELENCO" ]; then echo $scelte; exit 0; fi
# 15/12/2026 (decisione dell'utente): il motore AI gratuito della PWA è RIMANDATO, l'AI si usa solo nell'artefatto con Claude.
# Questi test del motore gratuito girano ancora e il loro rosso si vede (riga «FAIL … non bloccante» e avviso in GitHub), ma non conta tra i
# falliti: non ferma «Pubblica». Diagnosi e patch in docs/rimandati/MOTORE-GRATUITO.md. Togliere una voce da qui quando torna verde; aggiungerne solo con ok dell'utente.
# 21/12 (voce 2 di A, via di B): rigenera_finestra ed e1_rotazione verdi 3 volte di fila dopo la riserva 20b, tolti (e1 dura ~153 s, ora con TEMPO_MAX pieno).
# 21/12 (voce 4 di A): fonte_per_lotto verde 3 volte di fila con l'attesa di Gemini in proporzione (105 s), tolto: l'elenco è vuoto.
NON_BLOCCANTI=""
non_bloccante() { case " $NON_BLOCCANTI " in *" $1 "*) return 0;; esac; return 1; }
esegui() { if [ -n "$TEMPO_MAX" ]; then timeout -k 10 "$TEMPO_MAX" "$@"; else "$@"; fi; }
tempo() { [ -n "$DURATE" ] && echo "$1 $(( SECONDS - t0 ))" >> "$DURATE"; [ -n "$GRUPPO$SOLO$DURATE" ] && echo " ($(( SECONDS - t0 )) s)"; }
[ -n "$SENZA_BUILD" ] || node build.mjs > /dev/null || exit 1   # SENZA_BUILD=1: dist/ già fatta (scripts/prepush.py)
ok=0; ko=0; sk=0; nb=0
# stessa suite Node che blocca il deploy in CI (.github/workflows/deploy-pages.yml)
if scelta suite-node; then t0=$SECONDS
if out=$(esegui node 07-SUITE-TEST-FUNZIONALI-E-REGRESSIONE.mjs 2>&1); then echo "  ok  suite-node$(tempo suite-node)"; ok=$((ok+1))
else echo " FAIL suite-node$(tempo suite-node)"; echo "$out" | grep -E "^  ✗" | head -n 5 | sed "s/^/        /"; ko=$((ko+1)); fi
fi
for t in $MJS; do scelta $t.mjs || continue; t0=$SECONDS
  if out=$(esegui node test/$t.mjs 2>&1); then echo "  ok  $t.mjs$(tempo $t.mjs)"; ok=$((ok+1))
  else echo " FAIL $t.mjs$(tempo $t.mjs)"; echo "$out" | grep -E "✗|Error" | head -n 5 | sed "s/^/        /"; ko=$((ko+1)); fi
done
# 15/12 (CI lenta, misura del run 49618826130): un non bloccante rosso arrivava al limite (e1_rotazione 600 s, fonte_per_lotto 248 s:
# 848 s su 1.244 del gruppo 3, che da solo fissava i 22 min del run). Con TEMPO_MAX ha 90 s: verdi duravano 13–50 s, rossi falliscono presto.
TEMPO_NB=90
for t in $PY; do scelta $t || continue; t0=$SECONDS; tm=$TEMPO_MAX
  [ -n "$TEMPO_MAX" ] && non_bloccante $t && [ "$TEMPO_MAX" -gt $TEMPO_NB ] && TEMPO_MAX=$TEMPO_NB
  out=$(esegui python3 test/$t.py 2>&1); rc=$?; TEMPO_MAX=$tm
  if echo "$out" | grep -q "TUTTO OK"; then echo "  ok  $t$(tempo $t)"; ok=$((ok+1))
  elif echo "$out" | grep -q "^SALTATO"; then echo " skip $t ($(echo "$out" | grep -m1 '^SALTATO'))$(tempo $t)"; sk=$((sk+1))
  elif non_bloccante $t; then echo " FAIL $t$(tempo $t) — non bloccante (motore gratuito rimandato, docs/rimandati/MOTORE-GRATUITO.md)"; nb=$((nb+1))
    [ -n "$GITHUB_ACTIONS" ] && echo "::warning title=Motore gratuito rimandato::$t rosso, non blocca Pubblica (docs/rimandati/MOTORE-GRATUITO.md)"
  else echo " FAIL $t$(tempo $t)"; [ $rc -eq 124 ] && [ -n "$TEMPO_MAX" ] && echo "        tempo scaduto ($TEMPO_MAX s)"
    echo "$out" | grep -E "FAIL|Error|rror:" | head -n 3 | sed "s/^/        /"; ko=$((ko+1))
    [ -n "$DETTAGLI" ] && echo "$out" | tail -n "$DETTAGLI" | sed "s/^/        | /"; fi
done
echo "$ok ok, $ko falliti, $sk saltati$([ $nb -gt 0 ] && echo ", $nb rossi non bloccanti (motore gratuito rimandato)")"; [ $ko -eq 0 ]
