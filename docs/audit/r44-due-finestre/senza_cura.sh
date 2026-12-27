#!/bin/bash
# Controllo negativo (27/12): la prova di oggi sulle versioni senza cura, costruite qui. Uso: senza_cura.sh [giri di volo] [giri liberi]
# «volo» forza il segno prima del messaggio; «libero» lascia l'ordine vero del browser. Esce sempre 0: si legge l'esito.
N=${1:-8}; M=${2:-24}; O=$(mktemp -d); QUI=$PWD; export O
for v in 98b75a8eefb6ee592430aa65bccceda76e87139e 463fae0f6402084a41c11cea9c64adc46e99206b; do
  git cat-file -e $v 2>/dev/null || git fetch -q --depth=1 origin $v
  git worktree add -q --detach $O/$v $v && ln -s $QUI/node_modules $O/$v/node_modules
  (cd $O/$v && PATH=$QUI/node_modules/.bin:$PATH node build.mjs | tail -1)
  [ -s $O/$v/dist/app.js ] || echo "COSTRUZIONE FALLITA $v: i giri qui sotto non valgono"
done
gira() { # etichetta, build, caso, giri
  mkdir -p $O/r; export B=$2 C=$3 E=$1; seq $4 | xargs -P 4 -I{} sh -c 'IMC_TEST_DIST=$B timeout 240 python3 test/due_finestre.py $C > $O/r/$E-$C-{}.txt 2>&1; echo "uscita $?" >> $O/r/$E-$C-{}.txt'; }
for x in "98b75a8e $O/98b75a8eefb6ee592430aa65bccceda76e87139e/dist" "463fae0f $O/463fae0f6402084a41c11cea9c64adc46e99206b/dist" "con-cura $QUI/dist"; do
  set -- $x
  gira $1 $2 volo $N; echo "== $1, volo forzato, segno prima: rossi $(grep -L 'uscita 0' $O/r/$1-volo-*.txt | wc -l) su $N"
  # due difetti diversi: la modifica in volo (senza «dove», o cestino vuoto) e quella fatta durante la ricarica (promessa e non ritrovata). La causa in WebKit riguarda solo la prima
  echo "   persa quella IN VOLO: $(grep -l 'FAIL M in volo' $O/r/$1-volo-*.txt | wc -l); solo quella DURANTE LA RICARICA: $(grep -L 'FAIL M in volo' $O/r/$1-volo-*.txt | xargs -r grep -l 'FAIL M e le riprende' | wc -l)"
  grep -h 'FAIL M in volo' $O/r/$1-volo-*.txt | head -3 | cut -c1-700
  gira $1 $2 libero $M; echo "== $1, ordine libero, $M giri"; cat $O/r/$1-libero-*.txt | grep '^LIBERO' | cut -d'|' -f1-3 | sort | uniq -c; echo "  senza esito: $(grep -L LIBERO $O/r/$1-libero-*.txt | wc -l)"
  grep -h 'LIBERO' $O/r/$1-libero-*.txt | grep 'primo SEGNO\|NIENTE\|cestino \[\]' | head -6 | cut -c1-800
done
for v in $O/*/; do git worktree remove --force $v 2>/dev/null; done; rm -rf $O; exit 0
