#!/usr/bin/env bash
# Diario di notte condiviso tra le sessioni (ramo claude/diario-notte, mai unito a main).
# Scrivere:  bash diario.sh RUOLO TIPO "testo"
#            RUOLO = A|B|C|D|Codex|Gemini ; TIPO = fatto|commit|verifica|decisione|bloccato|domanda|stato
# Leggere:   bash diario.sh leggi [AAAA-MM-GG]     (tutta la notte, tutte le sessioni, in ordine di ora)
# Variabili: REPO (clone del calendario, default /home/user/il-mio-calendario), WT (cartella di lavoro del diario).
set -euo pipefail
BR=claude/diario-notte
REPO=${REPO:-/home/user/il-mio-calendario}
WT=${WT:-${TMPDIR:-/tmp}/diario-notte}
NOTTE=$(date -u -d '-8 hours' +%F)   # la notte prende la data della sera in cui inizia (22Z-08Z -> giorno prima)
prendi() { git -C "$REPO" fetch -q origin "+refs/heads/$BR:refs/remotes/origin/$BR"; }
prendi
[ -e "$WT/.git" ] || git -C "$REPO" worktree add -q --detach "$WT" "origin/$BR"
cd "$WT"
if [ "${1:-}" = leggi ]; then
  N=${2:-$NOTTE}; git reset -q --hard "origin/$BR"
  [ -d "diario/$N" ] || { echo "nessuna voce per la notte $N"; exit 0; }
  # le ore prima di mezzogiorno sono dopo mezzanotte: vanno dopo quelle della sera (chiave 0/1 davanti, poi tolta)
  for f in diario/$N/*.md; do r=$(basename "$f" .md); [ "$r" = RIEPILOGO ] && continue; grep '^- ' "$f" | sed "s/^- \([0-9:]*Z\) /\1 [$r] /"; done \
    | awk '{ h = substr($1, 1, 2) + 0; print (h < 12 ? "1" : "0") "\t" $0 }' | sort -s -t "$(printf '\t')" -k1,1 -k2.1,2.6 | cut -f2-
  exit 0
fi
[ $# -ge 3 ] || { sed -n 2,8p "$0"; exit 2; }
R=$1; T=$2; shift 2; TXT=$(printf '%s' "$*" | tr '\n' ' ')
for i in 1 2 3 4 5 6; do
  prendi; git reset -q --hard "origin/$BR"
  F=diario/$NOTTE/$R.md; mkdir -p "diario/$NOTTE"
  [ -f "$F" ] || printf '# Notte del %s · sessione %s\n\n' "$NOTTE" "$R" > "$F"
  printf -- '- %s **%s** · %s\n' "$(date -u +%H:%MZ)" "$T" "$TXT" >> "$F"
  git add "$F"
  git commit -q -m "diario $R: $T" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
  if PREPUSH=0 git push -q origin "HEAD:refs/heads/$BR" 2>/dev/null; then echo "scritto in $F"; exit 0; fi
  sleep $((i * 4))
done
echo "ERRORE: push del diario fallito 6 volte; la voce NON e' salvata" >&2; exit 1
