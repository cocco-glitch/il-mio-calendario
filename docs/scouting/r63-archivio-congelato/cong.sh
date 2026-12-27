# cong.sh <etichetta> <browser> <giri>    quattro in parallelo, dalla radice del repo. Variabili: DISCHI (cartella con d1…d4, ognuno `mount -t tmpfs -o size=60m`), DIST (build da provare), EXE2 (browser dalla riapertura in poi), R63 (interruttore della patch)
Q=$(cd "$(dirname "$0")" && pwd); R=$PWD; P=$(mktemp -d); cp $Q/browser_da_EXE.py $P/sitecustomize.py
for i in 1 2 3 4; do mountpoint -q $DISCHI/d$i || { echo "$DISCHI/d$i non è un disco a parte"; exit 1; }; done
for i in 1 2 3 4; do rm -rf $DISCHI/d$i/*; TESTA=$R PICCOLO=$DISCHI/d$i EXE=$2 PYTHONPATH=$P:$R/test IMC_TEST_DIST=${DIST:-$R/dist} timeout 560 python3 $Q/congelato.py $3 > $P/$1-$i.txt 2>&1 & done; wait; cat $P/$1-?.txt
