import pathlib
D=pathlib.Path('/tmp/claude-0/s/701349882571/scratchpad/mattoncini')
I=dict(
 casa='<path d="M4 11l8-6.5 8 6.5V20h-5.5v-5.5h-5V20H4z"/>',
 studio='<path d="M2.5 9.5L12 5l9.5 4.5L12 14z"/><path d="M6.5 11.8V16c1.5 1.6 3.4 2.4 5.5 2.4s4-.8 5.5-2.4v-4.2"/>',
 libri='<path d="M4.5 4.5h4v15h-4zM10.5 4.5h4v15h-4zM16 5.3l3-.8 3 14.2-3 .8z"/>',
 wind='<circle cx="12" cy="12.6" r="6.6"/><path d="M12 2.4l1.1 2.5L12 6l-1.1-1.1z"/><path d="M8.7 12.2c.5-.8 1.6-.8 2.1 0M13.2 12.2c.5-.8 1.6-.8 2.1 0"/><path d="M10.4 15.2c.9.8 2.3.8 3.2 0"/>',
 ing='<circle cx="12" cy="12" r="3"/><path d="M12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M5.6 18.4l1.8-1.8M16.6 7.4l1.8-1.8"/>',
 libro='<path d="M3.5 5.5H9a3 3 0 0 1 3 3V20a2.5 2.5 0 0 0-2.5-2.5h-6zM20.5 5.5H15a3 3 0 0 0-3 3V20a2.5 2.5 0 0 1 2.5-2.5h6z"/>',
 quiz='<rect x="5" y="4.5" width="14" height="16" rx="2"/><path d="M9 3h6v3H9zM8.5 13l2.3 2.3 4.7-4.8"/>',
 carte='<rect x="3.5" y="6" width="11" height="14" rx="2"/><path d="M9 4.5l9.5 2.3a1.6 1.6 0 0 1 1.2 2l-2.5 10.3"/>',
 app='<path d="M5.5 4h13v16h-13zM8.5 8.5h7M8.5 12h7M8.5 15.5h4"/>',
 dx='<path d="M9.5 6.5L15 12l-5.5 5.5"/>', giu='<path d="M7 10l5 5 5-5"/>', su='<path d="M7 14l5-5 5 5"/>',
 play='<path d="M7.5 5.2v13.6a.8.8 0 0 0 1.2.7l10.6-6.8a.8.8 0 0 0 0-1.4L8.7 4.5a.8.8 0 0 0-1.2.7z" fill="currentColor"/>',
 invia='<path d="M12 20V4M6 10l6-6 6 6"/>', piu='<path d="M12 5v14M5 12h14"/>', ok='<path d="M5 12.5l4.5 4.5L19 7.5"/>')
ic=lambda n,s=22:f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{I[n]}</svg>'
BAR=[('casa','Home'),('studio','Studio'),('libri','Biblioteca'),('wind','Wind'),('ing','Impostazioni')]
def tel(tit,corpo,att,did):
    b=''.join(f'<span class="tb{" on" if n==att else ""}"><i>{ic(i)}</i>{n}</span>' for i,n in BAR)
    return f'<figure><figcaption>{did}</figcaption><div class="tel"><h1>{tit}</h1><div class="corpo">{corpo}</div><nav>{b}</nav></div></figure>'
barra=lambda f,t:f'<span class="av"><b style="width:{round(100*f/t)}%"></b></span>'
def matt(nome,sotto,f,t,ap=False,cls='',dentro=''):
    return f'<div class="m {cls}{" ap" if ap else ""}"><div class="mt"><div><strong>{nome}</strong><small>{sotto}</small></div>{ic("su" if ap else "dx",20)}</div>{barra(f,t) if t else ""}{dentro}</div>'
genit=lambda nome,n:f'<div class="gen">{ic("giu",18)}<strong>{nome}</strong><small>{n}</small></div>'
riga=lambda i,a,b,x='':f'<div class="r">{ic(i,20)}<div><b>{a}</b><small>{b}</small></div>{x or ic("dx",18)}</div>'
cont=lambda t:f'<div class="btn">{ic("play",18)}{t}</div>'
home='''<p class="es"><b>18</b> giorni all’esame di Biologia</p>
<section class="card"><h2>La tua sessione</h2>
<div class="sc"><span>Tempo</span><em>25</em><em class="on">50</em><em>90</em><em>altro</em></div>
<div class="sr"><span>Su che cosa</span><b>Biologia, La cellula</b>'''+ic('dx',18)+'''</div>
<div class="sr"><span>Come</span><b>Lezione, quiz, carte</b>'''+ic('dx',18)+'''</div>
'''+cont('Inizia, 50 minuti')+'''</section>
<section class="card"><h2>Oggi</h2>
<div class="ev"><time>9:00</time><i style="background:#0e9f6e"></i>Biologia, Le membrane</div>
<div class="ev"><time>15:30</time><i style="background:#d97706"></i>Chimica, Le soluzioni</div>
<div class="ev"><time>19:00</time><i style="background:#6d5bd0"></i>Palestra</div>
<a>Apri il calendario</a></section>'''
s1=matt('Biologia','Esame 11 gennaio, 12 argomenti su 31',12,31,cls='bio')+matt('Chimica','Esame 11 gennaio, 9 argomenti su 24',9,24,cls='chi')+matt('Fisica','Esame 11 gennaio, 5 argomenti su 20',5,20,cls='fis')+matt('Da sistemare','4 appunti senza argomento',0,0,cls='ds')+cont('Continua: Le membrane')
s2=matt('Biologia','12 argomenti su 31',12,31,True,'bio','<div class="dentro">'+matt('La cellula','8 argomenti su 12',8,12)+matt('Genetica','3 argomenti su 9',3,9)+matt('Il corpo umano','1 argomento su 10',1,10)+'</div>')+matt('Chimica','9 argomenti su 24',9,24,cls='chi')+matt('Fisica','5 argomenti su 20',5,20,cls='fis')
def arg(n,s,st): return f'<div class="r a">{ {"f":"<i class=pf>"+ic("ok",15)+"</i>","m":"<i class=pm></i>","v":"<i class=pv></i>"}[st]}<div><b>{n}</b><small>{s}</small></div>{ic("dx",18)}</div>'
s3=genit('Biologia','12 su 31')+matt('La cellula','8 argomenti su 12',8,12,True,'bio innest','<div class="dentro lista">'+arg('Cellula procariote ed eucariote','Fatto, ripasso il 28 dicembre','f')+arg('Il nucleo','Fatto, ripasso il 2 gennaio','f')+arg('Le membrane','A metà, 3 domande da rifare','m')+arg('Il citoscheletro','Da iniziare','v')+arg('I mitocondri','Da iniziare','v')+'<a>Mostra gli altri 7</a></div>')
s4=genit('Biologia','12 su 31')+genit('La cellula','8 su 12').replace('gen"','gen g2"')+matt('Le membrane','A metà, 3 domande da rifare',1,2,True,'bio innest i2','<div class="dentro lista">'+riga('libro','Lezione','Sei al paragrafo 6 di 11')+riga('quiz','Quiz, 12 domande','3 da rifare')+riga('carte','Flashcard, 18 carte','6 da ripassare oggi')+riga('app','Appunti, 2','Ultimo ieri')+cont('Riprendi la lezione')+'</div>')+f'<div class="fonti">{ic("libri",20)}<div><b>Wind usa 3 fonti della Biblioteca</b><small>Un libro e 2 dispense</small></div>{ic("dx",18)}</div>'
w='<div class="btn neu">'+ic('piu',18)+'Nuova chat</div><section class="card ch">'+riga('wind','Osmosi e pressione','Biologia, Le membrane · oggi')+riga('wind','Come organizzo gli ultimi 10 giorni?','Piano · ieri')+riga('wind','Differenza tra moli e molalità','Chimica, Le soluzioni · 21 dicembre')+riga('wind','Seconda legge di Newton','Fisica, Dinamica · 19 dicembre')+'</section><div class="ask"><span>Chiedi a Wind…</span><i>'+ic('invia',20)+'</i></div>'
html=f'''<!doctype html><meta charset=utf-8><style>
@font-face{{font-family:A;font-weight:400;src:url(atkinson-hyperlegible-next-latin-400-normal.woff2)}}@font-face{{font-family:A;font-weight:500;src:url(atkinson-hyperlegible-next-latin-500-normal.woff2)}}@font-face{{font-family:A;font-weight:600;src:url(atkinson-hyperlegible-next-latin-600-normal.woff2)}}@font-face{{font-family:N;font-weight:500;src:url(newsreader-latin-500-normal.woff2)}}
*{{box-sizing:border-box;margin:0}}body{{background:#d9d3c7;font:400 16px/1.4 A;color:#1f1b16;padding:28px;width:1200px}}
main{{display:grid;grid-template-columns:repeat(3,360px);gap:30px 32px}}figcaption{{font:600 17px/1.3 A;margin:0 0 10px 4px}}
.tel{{width:360px;height:700px;background:#f7f4ee;border-radius:26px;overflow:hidden;position:relative;box-shadow:0 0 0 1px #c5beb1}}
h1{{font:500 31px/1 N;padding:24px 18px 16px}}.corpo{{padding:0 14px;display:flex;flex-direction:column;gap:10px}}small{{display:block;font-size:13px;color:#5e554a;line-height:1.35}}strong,b{{font-weight:600}}
svg{{flex:none;display:block}}nav{{position:absolute;left:10px;right:10px;bottom:10px;height:60px;background:#fdfbf7;border-radius:26px;box-shadow:0 0 0 1px #dfdcd6,0 8px 24px rgba(20,24,40,.12);display:flex;padding:0 10px 0 4px}}
.tb{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;font:500 11px/1.2 A;letter-spacing:-.1px;color:#5e554a;gap:2px}}.tb i{{padding:2px 12px;border-radius:14px}}.tb.on{{color:#0f6e78}}.tb.on i{{background:#d5e6e5}}
.card{{background:#fdfbf7;border-radius:14px;box-shadow:0 0 0 1px #dfdcd6;padding:14px}}h2{{font:600 16px/1.3 A;margin-bottom:8px}}
.es{{font-size:16px;padding:0 4px 2px;color:#5e554a}}.es b{{font:500 27px/1 N;color:#1f1b16;margin-right:4px}}
.sc{{display:flex;gap:6px;align-items:center;padding:4px 0 10px}}.sc span,.sr span{{color:#5e554a;font-size:14px}}.sc span{{flex:1}}.sc em{{font-style:normal;font-weight:500;background:#efe9df;border-radius:10px;padding:9px 11px;font-size:15px}}.sc em.on{{background:#0f6e78;color:#fff}}
.sr{{display:flex;align-items:center;gap:6px;border-top:1px solid #dfdcd6;min-height:46px}}.sr b{{flex:1;text-align:right;font-weight:500;font-size:15px}}
.btn{{display:flex;align-items:center;justify-content:center;gap:8px;background:#0f6e78;color:#fff;border-radius:10px;height:48px;font-weight:600;margin-top:8px}}.btn.neu{{background:#efe9df;color:#1f1b16;margin:0}}
.ev{{display:flex;align-items:center;gap:10px;min-height:34px;font-size:15px}}.ev time{{width:42px;color:#5e554a;font-size:14px}}.ev i{{width:9px;height:9px;border-radius:50%}}a{{display:block;color:#0f6e78;font-weight:500;font-size:15px;padding-top:9px}}
.m{{--c:#0e9f6e;background:#fdfbf7;border-radius:14px;box-shadow:0 0 0 1px #dfdcd6;padding:12px 14px 14px}}.m.chi{{--c:#d97706}}.m.fis{{--c:#6d5bd0}}.m.ds{{--c:#8b8276;background:transparent;box-shadow:none;border:1.5px dashed #bdb5a7;padding-bottom:12px}}
.mt{{display:flex;align-items:center;justify-content:space-between;gap:8px}}.mt strong{{font-size:17px}}.av{{display:block;height:7px;border-radius:9px;background:#e6dfd3;margin-top:9px;overflow:hidden}}.av b{{display:block;height:100%;background:var(--c);border-radius:9px}}
.m.ap{{box-shadow:0 0 0 2px var(--c)}}.dentro{{display:flex;flex-direction:column;gap:8px;margin-top:12px}}.dentro .m{{--c:inherit;background:#f7f4ee;padding:10px 12px 12px}}.dentro .m .av b{{background:#0e9f6e}}.dentro .mt strong{{font-size:16px}}
.gen{{display:flex;align-items:center;gap:8px;background:#dcefe6;color:#0c4e38;border-radius:12px 12px 0 0;padding:9px 14px 9px 10px;margin-bottom:-10px}}.gen strong{{flex:1}}.gen small{{color:#0c4e38}}.g2{{background:#c6e4d7;border-radius:0}}.innest{{border-radius:0 0 14px 14px;box-shadow:0 0 0 1px #dfdcd6!important}}
.lista{{gap:0}}.r{{display:flex;align-items:center;gap:11px;min-height:54px;border-top:1px solid #e6e0d5;color:#5e554a}}.r>div{{flex:1;color:#1f1b16}}.r b{{font-weight:500;font-size:15.5px;line-height:1.25;display:block}}.lista .btn{{margin-top:6px}}
.a>i{{width:22px;height:22px;border-radius:50%;flex:none;display:grid;place-items:center;border:2px solid #0e9f6e}}.pf{{background:#0e9f6e;color:#fff}}.pm{{background:linear-gradient(90deg,#0e9f6e 50%,transparent 50%)}}.a>i.pv{{border-color:#b9b1a4}}
.fonti{{display:flex;align-items:center;gap:11px;padding:10px 14px;border-radius:14px;background:#e0ecec;color:#0f6e78}}.fonti div{{flex:1;color:#1f1b16}}.fonti b{{font-size:15px;font-weight:500}}
.ch{{padding:2px 14px}}.ch .r{{min-height:66px}}.ch .r:first-child{{border:0}}.ask{{position:absolute;left:14px;right:14px;bottom:82px;height:52px;background:#fdfbf7;border-radius:14px;box-shadow:0 0 0 1px #dfdcd6;display:flex;align-items:center;padding:0 5px 0 14px;color:#5e554a}}.ask span{{flex:1}}.ask i{{width:42px;height:42px;border-radius:10px;background:#0f6e78;color:#fff;display:grid;place-items:center}}
</style><main>{tel('Home',home,'Home','1. Home: decidi la sessione')}{tel('Studio',s1,'Studio','2. Studio: un mattoncino per materia')}{tel('Studio',s2,'Studio','3. Apri Biologia: i suoi blocchi')}{tel('Studio',s3,'Studio','4. Apri La cellula: gli argomenti')}{tel('Studio',s4,'Studio','5. Apri Le membrane: il materiale')}{tel('Wind',w,'Wind','6. Wind: le tue chat')}</main>'''
(D/'schizzo.html').write_text(html)
