"""Leva 4 del laboratorio a 0 token (13/12/2026): prepara la traduzione EN→IT locale. Solo laboratorio, nessuna dipendenza nell'app.
Scheda: docs/scouting/2026-12-13-laboratorio-0token.md (leva 4, piano punto 4). Decisione dell'utente: voce 66 dell'handoff.

Fonti (scaricate a mano in test/artifacts/lab/scaricati/, cartelle dedicate, file non fidati: si leggono solo con python3 -I):
  OPUS-MT en-it  opus-2019-12-04.zip  https://object.pouta.csc.fi/OPUS-MT-models/en-it/opus-2019-12-04.zip
                 MD5 0123af036051ba58d65645bfe9d7ac4e (= ETag del server)  SHA-256 71089b560928313b2177cfcdd8c9ffe7d4087621d02dd89c4dee1d20c4a8ae30
  OPUS-MT it-en  opus-2019-12-18.zip  https://object.pouta.csc.fi/OPUS-MT-models/it-en/opus-2019-12-18.zip   (solo per il ritorno EN→IT→EN)
                 MD5 98e2a18f3b78297953829e571e3719f3 (= ETag del server)  SHA-256 0f91e273d0c804c211c26f35cdb8baa3a5f32eadbfca4efe3d3340e3a8778df7
  Licenza dei pesi: CC BY 4.0 (file LICENSE nello zip; la scheda HF dice Apache 2.0: vale lo zip). Autori: Tiedemann & Thottingal, OPUS-MT (EAMT 2020).
  Tokenizzatori source.spm / target.spm identici a Helsinki-NLP/opus-mt-{en-it,it-en} su Hugging Face (hash git uguali).
  WikDict en-it  https://download.wikdict.com/dictionaries/sqlite/2/en-it.sqlite3  SHA-256 13cd314df734ff6d3ef27cc01fecbe47bac28bd0e9e88292ae550ccffe1cc17b
                 CC BY-SA 4.0 (Wiktionary); 15,6 MB.
Perché non un pacchetto CT2 già pronto: playto-mt/opus-mt-en-it-ct2 è di un autore senza storia (0 download), gaudi/opus-mt-en-it-ctranslate2 è
privo di model.bin. Si convertono i pesi originali con il convertitore ufficiale di CTranslate2 (numpy, niente pickle, niente torch).

Uso: test/artifacts/lab/.venv/bin/python3 -I test/corpus/lab/leva4_prepara.py
     (venv del laboratorio: ctranslate2 4.9.3, sentencepiece 0.2.3, numpy, pyyaml). Uscita: scaricati/opus-*/ct2-int8/."""
import os, sys, hashlib
import ctranslate2
from ctranslate2.converters import OpusMTConverter

QUI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(QUI, '..', '..', 'artifacts', 'lab', 'scaricati')
for coppia in ('en-it', 'it-en'):
    orig = os.path.join(S, 'opus-' + coppia, 'orig'); out = os.path.join(S, 'opus-' + coppia, 'ct2-int8')
    if not os.path.exists(os.path.join(out, 'model.bin')):
        OpusMTConverter(orig).convert(out, quantization='int8', force=True)
    mb = os.path.getsize(os.path.join(out, 'model.bin')) / 1e6
    h = hashlib.sha256(open(os.path.join(out, 'model.bin'), 'rb').read()).hexdigest()
    print(coppia, f'{mb:.1f} MB', h[:16], 'ctranslate2', ctranslate2.__version__)
