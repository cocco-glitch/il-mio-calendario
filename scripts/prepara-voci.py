"""python scripts/prepara-voci.py file.tgz · origine e licenza in public/voci/README.md"""
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

dest = Path(__file__).resolve().parents[1] / 'public/voci'
tgz = Path(sys.argv[1])
digest = base64.b64encode(hashlib.sha512(tgz.read_bytes()).digest()).decode()
if digest != 'Izbkm7NWccwb//RKgOp1/0k21StKN1DFIn+K7GU1XN7n6pmSi4bsk/0tYUsgQbysC4GVyrVompNmLInU/BFE+A==':
    sys.exit('Pacchetto inatteso')
with tarfile.open(tgz) as tar:
    js = tar.extractfile('package/espeak-ng.js').read().decode()
    data = tar.extractfile('package/espeak-ng.data').read()
    (dest / 'COPYING.txt').write_bytes(tar.extractfile('package/COPYING').read())

# Solo i dizionari usati da VoceStudio e le varianti offerte nel selettore.
keep = {'en_dict', 'intonations', 'it_dict', 'lang/gmw/en', 'lang/gmw/en-US',
        'lang/roa/it', 'phondata', 'phonindex', 'phontab'}
keep.update('voices/!v/' + v for v in ('f2', 'f3', 'f5', 'm1', 'm3'))
root = '/usr/share/espeak-ng-data/'
files, payload = [], bytearray()
for name, start, end in re.findall(r'filename:"' + root + r'([^"]+)",start:(\d+),end:(\d+)', js):
    if name in keep:
        keep.remove(name)
        pos = len(payload)
        payload.extend(data[int(start):int(end)])
        files.append(dict(filename=root + name, start=pos, end=len(payload)))
if keep:
    sys.exit(str(keep))
pack = json.dumps(dict(files=files, remote_package_size=len(payload)))
js, count = re.subn(r'loadPackage\(\{files:\[.*?\],remote_package_size:\d+\}\)', 'loadPackage(' + pack + ')', js)
if count != 1:
    sys.exit('Indice non trovato')
worker = """
// eSpeak NG + Echogarden 0.3.5, GPL-3.0. Modificato il 16/12/2026, vedi README.md.
let pronto;
self.onmessage = async ({data:{id,voce,lingua,testo,ritmo}}) => {
  try {
    pronto ??= Module({getPreloadedPackage:()=>Uint8Array.from(atob('DATI'), c=>c.charCodeAt(0)).buffer})
      .then(m=>new m.eSpeakNGWorker());
    const v = await pronto;
    // Un secondo argomento non vuoto sostituirebbe la variante col timbro base.
    if (v.set_voice(lingua+'+'+voce, '') !== 0) throw Error();
    v.set_rate(Math.round(165 * ritmo));
    const parti = [];
    v.synthesize(testo, a => { parti.push(a.slice()); return false; });
    const pcm = new Int16Array(parti.reduce((n,a)=>n+a.length,0));
    let pos = 0;
    for (const a of parti) { pcm.set(a,pos); pos+=a.length; }
    self.postMessage({id,pcm,hz:v.samplerate},[pcm.buffer]);
  } catch { self.postMessage({id,errore:true}); }
};
"""
(dest / 'espeak-worker.js').write_text(js + worker.replace('DATI', base64.b64encode(payload).decode()))
