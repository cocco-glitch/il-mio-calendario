# Voci offline

[eSpeak NG](https://github.com/espeak-ng/espeak-ng) ed Echogarden, GPL-3.0 (COPYING.txt).
Il 16 dicembre 2026 abbiamo mantenuto italiano, inglese e i cinque modelli
a formanti f2, f3, f5, m1 e m3, incorporato i dati e aggiunto un adattatore
per Web Worker. La sintesi avviene sul dispositivo.

* [Pacchetto Echogarden 0.3.5](https://registry.npmjs.org/@echogarden/espeak-ng-emscripten/-/espeak-ng-emscripten-0.3.5.tgz)
* [Sorgenti e dizionari](https://github.com/echogarden-project/espeak-ng/tree/fork)
* [Istruzioni di compilazione](https://github.com/echogarden-project/espeak-ng-emscripten) con build-emscripten.sh
* [Modifiche e generatore](https://github.com/cocco-glitch/il-mio-calendario/blob/main/scripts/prepara-voci.py)

Dalla radice del progetto, eseguire `python scripts/prepara-voci.py percorso-del-pacchetto.tgz`.
Lo script verifica SHA-512 prima di elaborare il pacchetto.
