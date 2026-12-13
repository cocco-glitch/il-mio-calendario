#!/bin/bash
# Misura U-082 intervento 2: A/B appaiato prima (senza livello) / dopo (--livello 4), stessa build congelata.
# 13/12: i due bracci dello stesso libro girano IN PARALLELO, così vedono le stesse quote nello stesso momento
# (il 13/12 il braccio «dopo», partito dopo, ha trovato esauriti 2 revisori su 3: confronto non valido).
# Uso: test/corpus/giudici_u082/giri.sh ETICHETTA DIST LOG   (chiavi da IMC_CHIAVI, per difetto groq,gemini)
cd "$(dirname "$0")/../../.."
E=${1:-u082b}; export IMC_TEST_DIST=${2:?cartella dist congelata}; LOG=${3:?log}; export IMC_CHIAVI=${IMC_CHIAVI:-groq,gemini}
echo "=== $(date -u +%H:%M) inizio $E (build $(cat $IMC_TEST_DIST/.commit 2>/dev/null), chiavi $IMC_CHIAVI)" >> $LOG
for g in "57:chimica-it:--testo test/artifacts/chimica-it-intero.json" "26:fisica:--libro fisica"; do
  IFS=: read seme nome src <<< "$g"
  echo "=== $(date -u +%H:%M) $nome: prima e dopo in parallelo" >> $LOG
  IMC_TETTO_MIN=45 timeout 3300 python3 test/corpus/coda_vera.py --seme $seme --unita 3 --q 12 --etichetta $E-prima-$nome $src > $LOG.$nome-prima 2>&1 & p1=$!
  sleep 20   # sfasamento minimo: la prima lettura del PDF non si contende il disco
  IMC_TETTO_MIN=45 timeout 3300 python3 test/corpus/coda_vera.py --seme $seme --unita 3 --q 12 --etichetta $E-dopo-$nome --livello 4 $src > $LOG.$nome-dopo 2>&1 & p2=$!
  wait $p1; e1=$?; wait $p2; e2=$?
  echo "=== $(date -u +%H:%M) fine $nome (prima exit $e1, dopo exit $e2)" >> $LOG
done
echo "=== fine $(date -u +%H:%M)" >> $LOG
