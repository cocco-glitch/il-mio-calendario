#!/usr/bin/env bash
# SessionStart «compact»: lo stdout entra nel contesto dopo la compattazione. Stato letto dal disco, non dal riassunto.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
echo "=== STATO OPERATIVO REALE dopo la compattazione (hook .claude/hooks/sessionstart-compact.sh) ==="
echo "Ramo: $(git branch --show-current) · versione: $(grep -o "VERSIONE = '[^']*'" src/09-main.ts | cut -d"'" -f2)"
echo "Ultimi commit:"; git log --oneline -5 | sed 's/^/  /'
echo "Commit non su origin/main: $(git rev-list --count origin/main..HEAD 2>/dev/null || echo '?')"
echo "File modificati: $(git status --short | wc -l)"; git status --short | head -10 | sed 's/^/  /'
U=$(ls -t .claude/compattazioni/*.md 2>/dev/null | head -1); [ -n "$U" ] && echo "Riassunto precedente archiviato: $U (leggilo se il riassunto in contesto è incompleto)"
SP=$(ls -d /tmp/claude-*/s/*/scratchpad 2>/dev/null | head -1)
cat <<'TESTO'
Comandi che funzionano (dalla radice del repo):
  build:  PATH=$PWD/node_modules/.bin:$PATH node build.mjs && git checkout -q studio/pacchetti
  tipi:   PATH=$PWD/node_modules/.bin:$PATH tsc -p tsconfig.json --noEmit
  suite:  export PATH=$PWD/node_modules/.bin:$PATH; node 07-SUITE-TEST-FUNZIONALI-E-REGRESSIONE.mjs; bash test/tutti.sh
          (tutti.sh ricompila: senza node_modules/.bin nel PATH non trova tsc)
  un test E2E: PYTHONPATH=<hook>:test python3 test/<nome>.py   (mock_cervello sta in test/)
  test in serie, mai in parallelo alla suite (flake da carico). Dopo ogni build: git checkout -q studio/pacchetti.
TESTO
if [ -n "$SP" ] && [ -f "$SP/hook/sitecustomize.py" ]; then echo "  ambiente pdf.js: PYTHONPATH=$SP/hook PDFJS_DIR=$SP/pdfjs/package/build"
else echo "  ambiente pdf.js: hook assente in questo container (copia locale di pdfjs-dist 3.11.174 + sitecustomize.py da ricreare se servono i test PDF)"; fi
echo "Regole: AGENTS.md (ricaricato) · handoff su Drive «00 - HANDOFF-ATTIVO.md» · piano: docs/architettura/piano-spedizione.md"
