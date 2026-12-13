# 13/12/2026 (idea dell'utente: la fonte come dizionario del motore). Banco a 0 token: le parole di contenuto dei distrattori compaiono nel testo dell'unità?
# Distrattori assurdi citati dal giudice Opus contro distrattori di domande buone (g57 + passo 3). Uso: python3 test/corpus/banco_dizionario.py
# 0 token: le parole di contenuto dei distrattori compaiono nel testo dell'unità? Assurdi (citati dal giudice) contro distrattori di domande buone.
import json, re, unicodedata, collections, os
QUI=os.path.dirname(os.path.abspath(__file__)); A=QUI+'/../artifacts/'; R=QUI+'/'
GIRI={'g57':{'chimica-it':{'BCF':'coda-57-g57-chimica-it.json'},'fisica':{'BCF':'coda-26-g57-fisica.json'}},
 'p3':{'chimica-it':{'A':'coda-23-p2-A-chimica-it.json','BCF':'coda-23-p2-BCF-chimica-it.json','L':'coda-23-p2c-L-chimica-it.json'},
       'fisica':{'A':'coda-26-p2-A-fisica.json','BCF':'coda-26-p2-BCF-fisica.json','L':'coda-26-p2d-L-fisica.json'},
       'farmacologia':{'BCF':'coda-22-p2d-BCF-farmacologia.json','L':'coda-22-p2c-L-farmacologia.json'}}}
LINGUA={'chimica-it':'IT','fisica':'EN','farmacologia':'EN'}
def n(s): return ''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if unicodedata.category(c)!='Mn')
STOP=set('della delle degli dello nella nelle negli sono essere viene vengono quando quindi perche anche molto sempre propria proprio loro questa questo quella quello tutti tutte tutto ogni altra altro altri senza verso dalla dalle sulla sulle'.split())
def contenuto(s): return [w for w in re.findall(r'[a-z]{5,}', n(s)) if w not in STOP]
cache={}
def art(f): 
    if f not in cache: cache[f]=json.load(open(A+f))
    return cache[f]
def testo_unita(d,arg):
    for u in d.get('fonti',[]):
        if u.get('argomento')==arg: return n(' '.join(p.get('testo','') for p in u.get('pagine',[])))
    return ''
st=collections.defaultdict(lambda:[0,0,0])  # gruppo -> [distrattori, con almeno 1 parola assente, con metà o più assenti]
for giro,libri in GIRI.items():
    K=json.load(open(R+'giudici_%s/chiave.json'%giro))
    for fn in os.listdir(R+'giudici_'+giro):
        if not fn.startswith('esito-opus-'): continue
        for l in open(R+'giudici_%s/%s'%(giro,fn)):
            if not l.strip(): continue
            e=json.loads(l); k=K.get(e['id'])
            if not k or k['tipo']!='pronta' or k['fill']: continue
            f=libri.get(k['libro'],{}).get(k['braccio'])
            if not f or not os.path.exists(A+f): continue
            d=art(f); lav=next((x for x in d['lavori'] if x['argomento']==k['argomento']),None)
            if not lav: continue
            x=(lav.get('risultati') or [])[k['i']] if k['i']<len(lav.get('risultati') or []) else None
            if not x or len(x.get('opzioni') or [])!=5: continue
            T=testo_unita(d,k['argomento']); radici=set(w[:5] for w in re.findall(r'[a-z]{5,}',T))
            if not T: continue
            c=x.get('esatta') or 0; nota=n(e.get('nota') or ''); citati=[q.strip(' .') for q in re.findall(r'«([^»]{3,})»',nota)]
            for j,o in enumerate(x['opzioni']):
                if j==c: continue
                w=contenuto(o)
                if not w: continue
                ass=[y for y in w if y[:5] not in radici]
                if e['verdetto']==1: g='buona'
                elif e.get('distrattori')==0 and any(q and (q in n(o) or n(o).strip(' .') in q) for q in citati): g='assurdo (citato)'
                else: continue
                s=st[(LINGUA[k['libro']],g)]; s[0]+=1; s[1]+= bool(ass); s[2]+= len(ass)*2>=len(w)
for (lg,g),(t,a1,a2) in sorted(st.items()): print('%s %-17s distrattori %4d | almeno 1 parola assente %3d (%2.0f%%) | metà o più assenti %3d (%2.0f%%)'%(lg,g,t,a1,100*a1/t,a2,100*a2/t))
