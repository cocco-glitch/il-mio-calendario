#!/bin/bash
# 24/12/2026: in CI il checkout ha un commit solo, e prestazioni.py confronta i tempi con origin/main (test/comune_base.py). Il passo dei test ha la rete chiusa
# apposta (rete_chiusa.py), quindi la base si scarica prima, da un passo suo. Due commit: su main stesso la base è il commit precedente.
# Quattro tentativi, con attese di 2, 5 e 10 secondi. Se non riesce il passo è rosso e dice perché. Prova: test/tempi_verdetto.py
for attesa in ${ATTESE:-2 5 10} fine; do
  if motivo=$(git fetch --no-tags --depth=2 origin +refs/heads/main:refs/remotes/origin/main 2>&1); then echo "base dei tempi: origin/main $(git rev-parse --short refs/remotes/origin/main)"; exit 0; fi
  echo "base non scaricata: $motivo"
  [ "$attesa" = fine ] || { echo "riprovo fra $attesa s"; sleep "$attesa"; }
done
echo "::error::La base per la prova dei tempi non si scarica: $(echo "$motivo" | tail -1)"; exit 1
