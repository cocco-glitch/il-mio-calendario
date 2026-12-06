#!/bin/bash
# Esegue la build e tutti i test. Uso: bash test/tutti.sh
export PYTHONUTF8=1   # Windows: accenti nei print dei test
cd "$(dirname "$0")/.." && node build.mjs > /dev/null || exit 1
ok=0; ko=0; sk=0
# stessa suite Node che blocca il deploy in CI (.github/workflows/deploy-pages.yml)
if out=$(node 07-SUITE-TEST-FUNZIONALI-E-REGRESSIONE.mjs 2>&1); then echo "  ok  suite-node"; ok=$((ok+1))
else echo " FAIL suite-node"; echo "$out" | grep -E "^  ✗" | head -n 5 | sed "s/^/        /"; ko=$((ko+1)); fi
# 06/12: i test Node di test/ (contratto.mjs falliva da v0.75.1 senza che la suite lo vedesse); analizza_indice e pilota-pagine sono strumenti, non test
for t in centro concetti contratto copertura dossier finequiz fontidrive fontistudio motore profiliai qualitafontestudio quizsessione sessionestudio unita; do
  if out=$(node test/$t.mjs 2>&1); then echo "  ok  $t.mjs"; ok=$((ok+1))
  else echo " FAIL $t.mjs"; echo "$out" | grep -E "✗|Error" | head -n 5 | sed "s/^/        /"; ko=$((ko+1)); fi
done
for t in e2e sync studio fase4 versatile f1 f2 f3 ripianifica simulazioni deboli chiusura freddo studiaora sessione_operazioni sessione_metodi sessione_ripresa_quiz finequiz quizsessione quiz_ambiente quiz_pilota oggi_pilota carte_pilota cal_pilota bib_pilota bib_indice mappa_pagine lettore blocco_app appunti_pilota crea_pilota quiz_piano prog_pilota set_pilota dialoghi_testo quiz_usabilita esame_strumenti formati_esame quiz_libro studio_verifica coda_studio componiquiz microstep_centro fonti_intervalli fonti_percorso fonti_multifile fonti_drive fonti_indice matrice preparazione statistiche_quiz cerca_studio aspetto aiuti file_multipli domande carte carte_ripasso appunti_selezione generatore vetro spiegazioni quizapp editor generatori regole secondo aigen appunti penne calcoli gesti assistente memoria zerotoken chiavi v045_json v046_gateway v047_router v048_statq v049_versione v050_aggiorna v051_quote v052_multidominio neuro_certezza csp v057_bp6 importadrive importaparti v061_contratto v062_dossier v063_centro v064_ai v0642_codaquiz v065_router v065_qualita v065_ecosistema v065_collaudo v066_generatore v067_pianificazionequiz v0645_onboarding v0585_hud v0586_vicoli v059_coda collaudo_filiera inventario metriche_css quiz_venti e1_rotazione prova_chiave prepara_esame lotto_adattivo distrattori_quota guida_chiavi chiavi_uniche pdfjs_locale coda_prosegue avanzamento_esame rapido_bozza sicurezza_contenuti dati_danneggiati ondata0_dati ondata0_quiz allineamento_0751 registro_errori strato_dati r1_archivio r16_feedback pronta calibrazione r16_azioni r6_contenuti r15_buchi r15_ospite cricchetto_attese r2_modali a11y prestazioni; do
  out=$(python3 test/$t.py 2>&1)
  if echo "$out" | grep -q "TUTTO OK"; then echo "  ok  $t"; ok=$((ok+1))
  elif echo "$out" | grep -q "^SALTATO"; then echo " skip $t ($(echo "$out" | grep -m1 '^SALTATO'))"; sk=$((sk+1))
  else echo " FAIL $t"; echo "$out" | grep -E "FAIL|Error|rror:" | head -n 3 | sed "s/^/        /"; ko=$((ko+1)); fi
done
echo "$ok ok, $ko falliti, $sk saltati"; [ $ko -eq 0 ]
