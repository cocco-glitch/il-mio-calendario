P='../'
s=open(P+'scomponi.html').read()
stile=s[s.index('<style>')+7:s.index('</style>')]
r=s.splitlines(); ic=[x for x in r if x.startswith('const IC =')][0]; i=r.index(ic); icone='\n'.join(r[i:i+3])+'\n'+[x for x in r if x.startswith('const FACCIA')][0]+'\n'+[x for x in r if x.startswith('const ic =')][0]
css=''.join(open(P+f).read() for f in ('giorno/giorno.css','calendario/calendario.css','biblioteca/biblioteca.css','impostazioni/imp.css'))
open('imp.html','w').write('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Impostazioni nuove, schizzo</title><meta name="claude:search" content="Schizzo da toccare delle Impostazioni di un calendario di studio: in alto si sceglie chiaro, scuro o automatico, sotto cinque rami portano ad aspetto, studio, AI, avvisi e dati. Ogni ramo apre un elenco di poche righe con interruttori e valori. Dati inventati, niente si salva."><style>'+stile+css+'</style></head><body><div id="app"></div><script>(()=>{'+icone+'\n'+open('imp.js').read()+'})()</script></body></html>')
