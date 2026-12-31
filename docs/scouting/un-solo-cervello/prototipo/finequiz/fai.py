import base64
OGGI='data:image/jpeg;base64,'+base64.b64encode(open('oggi.jpg','rb').read()).decode()
P='../'
s=open(P+'scomponi.html').read()
stile=s[s.index('<style>')+7:s.index('</style>')]
r=s.splitlines(); ic=[x for x in r if x.startswith('const IC =')][0]; i=r.index(ic); icone='\n'.join(r[i:i+3])+'\n'+[x for x in r if x.startswith('const FACCIA')][0]+'\n'+[x for x in r if x.startswith('const ic =')][0]
css=''.join(open(P+f).read() for f in ('giorno/giorno.css','calendario/calendario.css','biblioteca/biblioteca.css','finequiz/fq.css'))
open('fq.html','w').write('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Fine del quiz, schizzo</title><meta name="claude:search" content="Schizzo da toccare della schermata di fine quiz di un\'app di studio: in alto il punteggio con il pulsante per rifare gli errori, sotto quattro rami per rivedere, consolidare, rifare ed esportare. In fondo la foto della schermata di oggi. Dati di esempio, niente si salva."><style>'+stile+css+'</style></head><body><div id="app"></div><div class="oggi"><details><summary>Com’è oggi: 10 pulsanti in una pagina lunga</summary><img alt="La fine del quiz di oggi: punteggio, livelli, illusioni, Consolida con quattro scelte, due domande da rivedere, tre pulsanti di esportazione, Rifai solo gli errori, Rifai tutto e Aggiungi una domanda" src="'+OGGI+'"></details></div><script>(()=>{'+icone+'\n'+open('fq.js').read()+'})()</script></body></html>')
