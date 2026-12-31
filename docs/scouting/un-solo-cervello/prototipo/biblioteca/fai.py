import re
P='../'
s=open(P+'scomponi.html').read()
stile=s[s.index('<style>')+7:s.index('</style>')]
r=s.splitlines(); ic=[x for x in r if x.startswith('const IC =')][0]; i=r.index(ic); icone='\n'.join(r[i:i+3])+'\n'+[x for x in r if x.startswith('const FACCIA')][0]+'\n'+[x for x in r if x.startswith('const ic =')][0]
css=open('../giorno/giorno.css').read()+open('../calendario/calendario.css').read()+open('biblioteca.css').read(); js=open('biblioteca.js').read()
open('biblioteca.html','w').write('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Biblioteca, dalle cartelle al libro</title><style>'+stile+css+'</style></head><body><div id="app"></div><script>(()=>{'+icone+'\n'+js+'})()</script></body></html>')
