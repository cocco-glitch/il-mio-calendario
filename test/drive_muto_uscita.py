"""Drive che non risponde, seconda parte: «Esci e cancella» (G12-G15). Le prove stanno in drive_muto.py: qui girano da sole, in un altro gruppo della CI."""
import os
GRUPPO = 'drive_muto_uscita'; __file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drive_muto.py')
with open(__file__, encoding='utf-8') as x: exec(compile(x.read(), __file__, 'exec'))
