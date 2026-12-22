import sys
D='file://'+sys.argv[1]+'/l2wt/dist/'
I={'oggi':'<path d="M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z"/>','cal':'<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>','studio':'<path d="M3 8.5l9-4.5 9 4.5-9 4.5z"/><path d="M7 11v5c1.5 1.6 3.2 2.3 5 2.3s3.5-.7 5-2.3v-5M21 8.5V14"/>','libri':'<path d="M4.5 4.5h4v15h-4zM10.5 4.5h4v15h-4zM16 5.3l3-.8 3 14.2-3 .8z"/>','grafico':'<path d="M5 19.5v-8M10 19.5v-14M15 19.5v-6M20 19.5v-10M3 19.5h18"/>','altro':'<path d="M6 12h.01M12 12h.01M18 12h.01" stroke-width="3"/>','quiz':'<rect x="5" y="4.5" width="14" height="16" rx="2"/><path d="M9 3h6v3H9zM8.5 13l2.3 2.3 4.7-4.8"/>','carte':'<rect x="3.5" y="6" width="11" height="14" rx="2"/><path d="M9 4.5l9.5 2.3a1.6 1.6 0 0 1 1.2 2l-2.5 10.3"/>','appunti':'<path d="M5 4.5h11.5l2.5 2.5v12.5H5z"/><path d="M8.5 9h7M8.5 12.5h7M8.5 16h4"/>','dx':'<path d="M9.5 5l7 7-7 7"/>','sx':'<path d="M14.5 5l-7 7 7 7"/>','play':'<path d="M7.5 5.2v13.6a.8.8 0 0 0 1.2.7l10.6-6.8a.8.8 0 0 0 0-1.4L8.7 4.5a.8.8 0 0 0-1.2.7z" fill="currentColor"/>','lez':'<path d="M4 5.5h7a2 2 0 0 1 2 2V20a2 2 0 0 0-2-2H4zM20 5.5h-5a2 2 0 0 0-2 2V20a2 2 0 0 1 2-2h5z"/>','ok':'<path d="M5 12.5l4.5 4.5L19 7"/>','cerca':'<circle cx="11" cy="11" r="6"/><path d="M15.5 15.5L20 20"/>','piu':'<path d="M12 5v14M5 12h14"/>'}
ic=lambda n,s=20:f'<svg class=ic width={s} height={s} viewBox="0 0 24 24">{I[n]}</svg>'
def wind(s,b='o',occhi='su'):
    bocca={'o':'<ellipse class=mp cx="50" cy="69.5" rx="4.6" ry="4.2"/>','a':'<path class=mp d="M43 66.5h14q-1 9-7 9t-7-9z"/>','-':'<path class=ml d="M44.5 68.5Q50 73.5 55.5 68.5"/>'}[b]
    oc={'su':'<path class=ml d="M32 60Q39 50 46 60M54 60Q61 50 68 60"/>','giu':'<path class=mp d="M34.5 60a4.5 4.5 0 0 0 9 0a4.5 4.5 0 0 0-9 0m22 0a4.5 4.5 0 0 0 9 0a4.5 4.5 0 0 0-9 0"/>'}[occhi]
    return f'<span class=wind style="width:{s}px;height:{s}px"><svg viewBox="-2 -3 104 108"><path class=mg d="M43 76h14v28l-7-5.5-7 5.5Z"/><circle class=mb cx=50 cy=57 r=29 /><circle class=ma cx=50 cy=57 r=29 />{oc}{bocca}</svg><img src="{D}wind-anello.png"></span>'
def tel(tit,nota,corpo,att=None,w=360,h=780):
    voci=[('oggi','Oggi'),('cal','Calendario'),('studio','Studio'),('libri','Biblioteca'),('grafico','Progressi'),('altro','Altro')]
    tab='' if att is None else '<nav>'+''.join(f'<span class="{"on" if v==att else ""}">{ic(i,21)}<b>{v}</b></span>' for i,v in voci)+'</nav>'
    return f'<figure><figcaption><b>{tit}</b><br>{nota}</figcaption><div class=tel style="width:{w}px;height:{h}px">{corpo}{tab}</div></figure>'
rig=lambda i,t,s,d='',cl='':f'<div class="riga {cl}">{ic(i) if i in I else i}<div class=c><b>{t}</b><small>{s}</small></div><span class=d>{d}</span></div>'
tool=lambda i,n,s,d,on:f'<div class="riga {"sel" if on else ""}"><i class=ck>{ic("ok",14) if on else ""}</i>{ic(i)}<div class=c><b>{n}</b><small>{s}</small></div><span class=d>{d}</span></div>'
seg=lambda l,a:'<div class=seg>'+''.join(f'<span class="{"on" if x==a else ""}">{x}</span>' for x in l)+'</div>'
freccia=ic('dx',16)
CSS=open('stile2.css').read().replace('@D@',D)
def pag(f,corpo,w): open(f,'w').write(f'<!doctype html><meta charset=utf-8><style>{CSS}body{{width:{w}px}}</style><main>{corpo}</main>')
oggi=f'''<h1>Oggi</h1><p class=ten>Martedì 22 dicembre</p>
<section class=forte><div class=riga0><b>Sessione</b><span class=ten>45 min</span></div>
<p class=prop>Potenziale d’azione</p><p class=ten>Lezione · 12 domande · 8 carte</p>
<div class=bot><span class=btn>{ic('play',18)} Inizia</span><span class=link>Cambia</span></div></section>
<section><div class=riga0><b>Ripassi</b><span class=ten>18 min</span></div>
{rig('carte','14 flashcard','Fisiologia, Biochimica','8 min')}{rig('quiz','6 domande da rifare','sbagliate negli ultimi 7 giorni','6 min')}{rig('appunti','1 appunto','Copri e ricorda','4 min')}
<span class="btn neu">Ripassa tutto</span></section>
<section><div class=riga0><b>Agenda</b></div>{rig('<i class=tr></i>','Lezione di anatomia','14:00 – 16:00')}</section>'''
comp=f'''<div class=testa><span class=link>Annulla</span><b>Nuova sessione</b><span></span></div>
<h3>Quanto tempo hai?</h3>{seg(['25','45','60','90','Altro'],'45')}
<h3>Su cosa? <small>dal piano di Fisiologia</small></h3>
<div class=lista><div class="riga sel"><i class=ck>{ic('ok',14)}</i><div class=c><b>Oggi, tutta la giornata</b><small>2 argomenti</small></div></div>
<div class="riga rie sel"><i class=ck>{ic('ok',14)}</i><div class=c><b>Potenziale d’azione</b><small>pp. 142–151</small></div></div>
<div class="riga rie"><i class=ck></i><div class=c><b>Conduzione saltatoria</b><small>pp. 152–158</small></div></div>
<div class=riga><i class=ck></i><div class=c><b>Scegli un altro giorno</b></div><span class=d>{freccia}</span></div></div>
<h3>Con che cosa? <small>già pronti</small></h3>
<div class=lista>{tool('lez','Lezione con Wind','mai aperta','20 min',1)}{tool('quiz','Quiz, 12 domande','ultimo: 7 giuste su 12','14 min',1)}{tool('carte','8 flashcard','in scadenza oggi','6 min',1)}{tool('appunti','I tuoi appunti','2 pagine','5 min',0)}</div>
<div class=fondo><p class=ten>40 min di attività · 5 di richiamo finale</p><span class="btn largo">{ic('play',18)} Inizia, 45 min</span></div>'''
g=lambda n,s,cl,r:f'<div class="gio {cl}"><div class=gd><b>{n}</b><small>{s}</small></div><div class=gv>{r}</div></div>'
v=lambda t,p,seg:f'<div class=voce><div class=c><b>{t}</b><small>{p}</small></div><span class=pal>{"".join(f"<i class={x}></i>" for x in seg)}</span></div>'
studio=f'''<div class=riga0><h1>Studio</h1><span class=tondo>{ic('piu',20)}</span></div>{seg(['Piano','Materiali'],'Piano')}
<div class=riga0><b class=pn>Fisiologia</b><span class=ten>esame l’11/01</span></div>
<div class=righello><i style="width:46%"></i></div><p class=ten>46% del programma · in pari</p>
{g('lun 21','fatto','fat',v('Membrana e trasporto','pp. 128–141',['p','p','p','p']))}
{g('mar 22','oggi','ogg',v('Potenziale d’azione','pp. 142–151',['p','m','v','v'])+v('Conduzione saltatoria','pp. 152–158',['v','v','v','v']))}
{g('mer 23','55 min','',v('Sinapsi chimica','pp. 159–170',['v','v','v','v']))}
{g('gio 24','40 min','',v('Ripasso della settimana','4 argomenti',['v','v']))}
<p class="ten leg"><span class=pal><i class=p></i></span> fatto <span class=pal><i class=m></i></span> iniziato <span class=pal><i class=v></i></span> da fare: lezione, quiz, carte, appunti</p>'''
voce=f'''<div class=velo></div><div class=foglio><div class=man></div><div class=riga0><h2>Potenziale d’azione</h2></div><p class=ten>oggi · pp. 142–151 · ricordo medio</p>
<section class=forte><b>Prossimo passo</b><p class=prop>Rifai le 5 domande sbagliate</p><p class=ten>Le hai sbagliate ieri: riprenderle oggi rende più della rilettura.</p><div class=bot><span class=btn>{ic('play',18)} Inizia, 6 min</span></div></section>
<div class=lista>{rig('lez','Lezione','ascoltata fino a 4 di 7',freccia)}{rig('quiz','Quiz','2 quiz · 24 domande',freccia)}{rig('carte','Flashcard','18 carte · 8 in scadenza',freccia)}{rig('appunti','Appunti','2 pagine · 1 mappa',freccia)}{rig('libri','Libro','Fisiologia, p. 142',freccia)}</div>
<div class=bot><span class="btn neu">Crea altro</span><span class=link>Studia tutto il giorno</span></div></div>'''
mat=f'''<div class=riga0><h1>Studio</h1><span class=tondo>{ic('piu',20)}</span></div>{seg(['Piano','Materiali'],'Materiali')}
<div class=cerca>{ic('cerca',18)} Cerca in quiz, carte, lezioni, appunti</div>
<div class=chips><span class=on>Tutto</span><span>Quiz</span><span>Carte</span><span>Lezioni</span><span>Appunti</span></div>
<div class=riga0><b>Potenziale d’azione</b><span class=ten>4</span></div><div class=lista>{rig('quiz','Quiz 1','12 domande · 7 giuste','ieri')}{rig('carte','Mazzo','18 carte · 8 in scadenza','oggi')}{rig('lez','Lezione','7 concetti · fino al 4','ieri')}{rig('appunti','Fasi del potenziale','appunto · 2 pagine','19/12')}</div>
<div class=riga0><b>Membrana e trasporto</b><span class=ten>6</span></div><div class=lista>{rig('quiz','Quiz di verifica','10 domande · 9 giuste','18/12')}{rig('appunti','Pompe e canali','mappa','17/12')}</div>
<div class=riga0><b>Senza argomento</b><span class=ten>3</span></div><div class=lista>{rig('appunti','Domande per il tutor','appunto libero','16/12')}</div>'''
prog=f'''<h1>Progressi</h1>{seg(['Ora','Memoria','Esami'],'Ora')}
<section class=forte><b>Che cosa cambia nel tuo piano</b><p class=prop>Più domande applicative in Fisiologia</p><p class=ten>Ne sbagli 6 su 10, contro 2 su 10 di quelle a memoria. Dati: 48 risposte in 14 giorni.</p><div class=bot><span class=btn>Applica</span><span class=link>Perché?</span></div></section>
<section><div class=riga0><b>Fisiologia</b><span class=ten>esame tra 20 giorni</span></div>
<div class=num><div><strong>medio</strong><small>ricordo oggi</small></div><div><strong>46%</strong><small>programma</small></div><div><strong>3</strong><small>lacune</small></div></div>
{rig('<i class="pun r"></i>','Conduzione saltatoria','2 giuste su 8',freccia)}{rig('<i class="pun a"></i>','Canali voltaggio-dipendenti','5 giuste su 9',freccia)}</section>
<section><div class=riga0><b>Com’è andato l’esame?</b><span class=ten>Biochimica, ieri</span></div><p class=ten>Voto e 4 domande, 2 minuti. Serve a capire dove il piano ha funzionato.</p><span class="btn neu">Racconta l’esame</span></section>'''
par='<p>Quando la membrana supera la soglia, <mark>i canali del sodio si aprono</mark> e il potenziale sale in meno di un millisecondo. <u>p. 143</u></p><p class=poi>Subito dopo si aprono i canali del potassio, più lenti: la cellula torna negativa. <u>p. 144</u></p>'
testa='<div class="testa vis"><span class=link>Chiudi</span><b>Lezione · Potenziale d’azione</b><span></span></div>'
liv='<h3 class=con>Concetto 3 di 7 · depolarizzazione</h3>'+seg(['Semplice','Medio','Dettagliato'],'Medio')
tratti='<div class=tratti><i class=p></i><i class=m></i><i></i><i></i></div>'
com=f'<div class=com><span>{ic("sx",18)}</span><span class=pau>Pausa</span><span>{ic("dx",18)}</span><span>1,25×</span></div>'
fine='<div class="bot inf"><span class="btn neu">Indietro</span><span class="btn">Avanti</span></div>'
A=testa+f'<div class=legg>{wind(76,"a")}<div class=c><small>Wind spiega · 2 di 4</small>{com}{tratti}</div></div>{liv}<div class=txt>{par}</div>{fine}'

def ori(tit,nota,corpo,w=1024,h=768,cl=''): return f'<figure><figcaption><b>{tit}</b><br>{nota}</figcaption><div class="tel ori {cl}" style="width:{w}px;height:{h}px">{corpo}</div></figure>'
lat=lambda att:'<div class=lat>'+''.join(f'<span class="{"on" if v==att else ""}">{ic(i,23)}{v}</span>' for i,v in [('oggi','Oggi'),('cal','Calendario'),('studio','Studio'),('libri','Biblioteca'),('grafico','Progressi'),('altro','Altro')])+'</div>'
legg=lambda s,cl='':f'<div class="legg {cl}">{wind(s,"a")}<div class=c><small>Wind spiega · 2 di 4</small>{com}{tratti}</div></div>'
ver='<h3 class=con style="margin-top:0">Verifica</h3><p style="font-size:17px;font-weight:600;margin-bottom:12px">Quali canali si aprono per primi quando si supera la soglia?</p>'+''.join(f'<div class=op><i>{a}</i>{b}</div>' for a,b in zip('ABCD',['Quelli del potassio','Quelli del sodio','Quelli del cloro','Tutti insieme']))
fig='<div style="margin-top:22px;background:#fff;border-radius:6px;box-shadow:0 0 0 1px var(--li);padding:12px"><svg viewBox="0 0 330 120" width="100%"><path d="M10 95h70C95 95 100 88 108 60S124 12 132 12s14 40 24 80 22 12 40 6h124" fill="none" stroke="#0f6e78" stroke-width="3"/><path d="M10 78h310" stroke="#b3261e" stroke-dasharray="5 5"/></svg><small><b style="display:inline">Figura 5.4</b> Potenziale d’azione. La linea tratteggiata è la soglia.</small></div>'
les=f'<div class=les style="width:100%">{testa}<div class=due><div class=col>{legg(104,"gr")}{liv}<div class=txt>{par}</div>{fine.replace("bot inf","bot inf")}</div><div class=col>{ver}{fig}</div></div></div>'
tl=f'<div class=binario>{wind(96,"a")}{com.replace("<span>1,25×</span>","")}{tratti}<small>2 di 4 · 1,25×</small></div><div class=col style="flex:1;position:relative"><div class=riga0><b class=con>Concetto 3 di 7 · depolarizzazione</b><span class=link>Chiudi</span></div><div class=txt style="margin-top:14px">{par}</div>{fine}</div>'
nov=voce[voce.index('<div class=riga0><h2>'):]; nov=nov[:nov.rindex('</div>')]
stu=lat('Studio')+f'<div class=due style="grid-template-columns:1fr 1.05fr"><div class=col>{studio.replace("<div class=voce><div class=c><b>Potenziale","<div class=\"voce at\"><div class=c><b>Potenziale")}</div><div class=col>{nov}</div></div>'
c1=comp[comp.index('<h3>Quanto'):comp.index('<h3>Con che')]; c2=comp[comp.index('<h3>Con che'):comp.index('<div class=fondo>')]; fo=comp[comp.index('<div class=fondo>'):]
ses=f'<div class=les style="width:100%"><div class="testa vis"><span class=link>Annulla</span><b>Nuova sessione</b><span></span></div><div class=due style="grid-template-columns:1fr 1fr"><div class=col>{c1}</div><div class=col>{c2}{fo}</div></div></div>'
pag('orizz.html',''.join(['<div class=lim>',ori('Lezione su iPad in orizzontale','Wind al leggio sopra il testo, verifica e figura a destra',les),'<div>',tel('A · Verticale','Faccia vuota: prende il colore sotto',A),'</div>',tel('A · Tema scuro','Stesso disegno',A).replace('class=tel','class="tel scuro"'),'</div><div class=lim>',ori('Studio in orizzontale','Piano a sinistra, strumenti a destra: niente foglio sopra',stu),'<div>',ori('Lezione, telefono in orizzontale','Wind e comandi in un binario, il testo ha il resto',tl,780,360),'</div></div><div class=lim>',ori('Nuova sessione in orizzontale','Su cosa a sinistra, con che cosa a destra',ses),'</div>']),1900)
