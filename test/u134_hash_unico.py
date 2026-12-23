"""U-134 (09/12), parte: la stessa funzione di hash (djb2 in base 36) era ricopiata in 10 file. Ora i moduli dell'app
usano `impronta()` di 01-util (calcolo identico: gli id salvati non cambiano). Restano copie solo dove servono:
i moduli «puri» compilati da soli dalla suite (07-neuro, 07-importaquiz) e 06-notifiche (ha una sua `impronta`)."""
import pathlib, sys
src = pathlib.Path(__file__).resolve().parent.parent / 'src'
AMMESSI = {'01-util.ts', '07-neuro.ts', 'su-richiesta/07-importaquiz.ts', '06-notifiche.ts'}
copie = sorted(str(p.relative_to(src)) for p in src.rglob('*.ts') if '5381' in p.read_text(encoding='utf-8') and p.name not in AMMESSI)
print(('  ok  ' if not copie else ' FAIL ') + 'nessuna copia nuova dell\'hash djb2 fuori da 01-util: %s' % copie)
print('TUTTO OK' if not copie else 'FALLITI: 1'); sys.exit(1 if copie else 0)
