#!/usr/bin/env python3
"""PostCompact: archivia il riassunto appena scritto in .claude/compattazioni/ (esclusa dai commit) con data, ora e tipo."""
import datetime, json, os, sys
d = json.load(sys.stdin)
radice = os.environ.get('CLAUDE_PROJECT_DIR') or d.get('cwd') or os.getcwd()
cartella = os.path.join(radice, '.claude', 'compattazioni'); os.makedirs(cartella, exist_ok=True)
ora = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
nome = os.path.join(cartella, '%s-%s.md' % (ora, d.get('trigger') or 'nd'))
with open(nome, 'w', encoding='utf-8') as f:
    f.write('# Compattazione %s (%s) · sessione %s\n\n' % (ora, d.get('trigger'), d.get('session_id')))
    f.write(d.get('compact_summary') or '(riassunto assente nel payload)')
    f.write('\n')
