import re,pathlib
src=open('genera.py').read(); g={}
exec(src[:src.index("home='''")],g)
D=g['D']; I=g['I']; ic=g['ic']; matt=g['matt']; cont=g['cont']; genit=g['genit']; barra=g['barra']
FACCIA='<path d="M45 87.6V101l5-4 5 4V87.6"/><path d="M42.6 29A29 29 0 0 0 21.7 51.3M21.7 62.7A29 29 0 0 0 78.3 62.7M78.3 51.3A29 29 0 0 0 57.4 29"/><path d="M50 14Q51.8 25.5 58.5 28.6 52.8 31 50 36.6 47.2 31 41.5 28.6 48.2 25.5 50 14Z"/><path d="M14.5 57 21 52.6 27 57 21 61.4ZM85.5 57 79 52.6 73 57 79 61.4Z"/><path d="M33.5 61.5Q40 50.5 46.2 61.5M53.8 61.5Q60 50.5 66.5 61.5" stroke-width="6.4"/>'
_ic=ic
def ic(n,s=22):
    if n!='wind': return _ic(n,s)
    d=round(s*1.18); w=5.6 if s<40 else 4.4
    return f'<svg width="{d}" height="{d}" viewBox="4 10 92 95" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" style="margin:{-(d-s)/2}px" aria-hidden="true">{FACCIA}</svg>'
g['ic']=ic
I['cal']='<rect x="4" y="5.5" width="16" height="14.5" rx="2.5"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/>'
g['BAR'][:]=[('casa','Home'),('cal','Calendario'),('studio','Studio'),('libri','Biblioteca'),('wind','Wind')]
tel=g['tel']; ing=f'<i class="gear">{ic("ing",24)}</i>'
def albero(tronco,foglie,c='#0e9f6e',h=60,gap=8,cls=''):
    """tronco = HTML del blocchetto; foglie = (ora, titolo, sotto, stato, colore) — stato: f fatto, o adesso, d da fare, p rimasto indietro, t fonte"""
    p='';o='';y0=0
    for i,(ora,t,s,st,cc) in enumerate(foglie):
        y=i*(h+gap)+h/2+10
        stile={'f':f'stroke="{cc}" stroke-width="2.4"','o':f'stroke="{cc}" stroke-width="2.4"','d':'stroke="#bfb7a9" stroke-width="2"','p':'stroke="#b98a3a" stroke-width="2" stroke-dasharray="4 4"','t':'stroke="#0f6e78" stroke-width="2" stroke-dasharray="2 4"'}[st]
        p=f'<path d="M20 {y-16} Q20 {y} 36 {y} H50" {stile} fill="none" stroke-linecap="round"/>'+p
        seg={'f':f'<i class="pf" style="background:{cc};border-color:{cc}">{ic("ok",13)}</i>','o':f'<i style="border-color:{cc};background:radial-gradient(circle,{cc} 38%,transparent 42%)"></i>','d':'<i></i>','p':'<i class="pp"></i>','t':ic('libri',20)}[st]
        o+=f'<div class="fo s{st}" style="height:{h}px;margin-top:{gap if i else 10}px">{seg}<div><b>{t}</b><small>{s}</small></div><time>{ora}</time></div>'
    H=len(foglie)*(h+gap)+10; yu=(len(foglie)-1)*(h+gap)+h/2+10-16
    p=f'<path d="M20 0 V{yu}" stroke="#cfc7b8" stroke-width="2" fill="none"/>'+p
    return f'<div class="alb {cls}" style="--o:{next((x[4] for x in foglie if x[3]=="o"),"#d97706")}">{tronco}<div class="rami"><svg class="sv" width="52" height="{H}" viewBox="0 0 52 {H}">{p}</svg><div class="fg">{o}</div></div></div>'
B,C,F='#0e9f6e','#d97706','#6d5bd0'
tr=lambda a,b,c='#1f1b16':f'<div class="tr" style="background:{c}"><strong>{a}</strong><span>{b}</span></div>'
home=ing+'''<p class="es"><b>18</b> giorni all’esame di Biologia</p>
<section class="card ses"><h2>La tua sessione</h2><div class="sc"><span>Tempo</span><em>25</em><em class="on">50</em><em>90</em><em>altro</em></div><div class="sr"><span>Su che cosa</span><b>Chimica, Le soluzioni</b>'''+ic('dx',18)+'</div>'+cont('Inizia, 50 minuti')+'</section>'+albero(tr('Oggi','2 fatte, 2 da fare'),[('9:00','Le membrane','Lezione, 50 min','f',B),('11:00','Quiz, Le membrane','20 min','f',B),('15:30','Le soluzioni','Lezione, 50 min','o',C),('18:00','Ripasso, 12 carte','Biologia, 10 min','d',B)],h=52,gap=6)
def giorno(n,l,f,t,sel=False,oggi=False,passato=False):
    r=f/t if t else 0; c='#c8442f' if r<.4 else '#d9a400' if r<.75 else '#0e9f6e'
    if passato: c='transparent'
    pieno=' style="background:#0e9f6e;color:#fff"' if t and f==t else ''
    return f'<div class="g{" sel" if sel else ""}"><small class="{"og" if oggi else ""}">{"oggi" if oggi else l}</small><span class="{'trat' if passato else ''}" style="background:{'none' if passato else f'conic-gradient({c} {r*360}deg,#dcd5c8 0)'}"><u{pieno}>{n}</u></span></div>'
calen=ing+'<div class="mese"><strong>Dicembre 2026</strong><em>Mese</em><em class="on">Settimana</em></div><div class="sett">'+giorno(21,'lun',0,3,passato=True)+giorno(22,'mar',4,4)+giorno(23,'mer',3,4,True)+giorno(24,'gio',2,4,oggi=True)+giorno(25,'ven',0,2)+giorno(26,'sab',0,5)+giorno(27,'dom',0,3)+'</div>'+albero(tr('Mercoledì 23','3 fatte su 4'),[('9:00','Il nucleo','Lezione, fatta alle 9:20','f',B),('11:30','Dinamica','Quiz, 9 su 12','f',F),('15:00','I legami chimici','Rimasta indietro','p',C),('18:30','Ripasso, 20 carte','Fatto','f',B)],h=58)+'<div class="nota"><span>1 cosa rimasta indietro</span><a>Sposta a domani</a></div>'
pieno=ing+'<div class="mese"><strong>Dicembre 2026</strong><em>Mese</em><em class="on">Settimana</em></div>'+'<div class="sett">'+giorno(28,'lun',5,11,True)+giorno(29,'mar',0,6)+giorno(30,'mer',0,5)+giorno(31,'gio',0,3)+giorno(1,'ven',0,0)+giorno(2,'sab',0,7)+giorno(3,'dom',0,4)+'</div>'+albero(tr('Lunedì 28','5 fatte su 11'),[('','5 fatte','Tocca per vederle','f',B),('14:00','Il ciclo cellulare','Lezione, 50 min','o',B),('15:30','Le soluzioni','Quiz, 12 domande','d',C),('16:30','Dinamica','Lezione, 50 min','d',F),('18:00','3 ripassi','40 carte, 25 min','d',B)],h=58)+''
studio=matt('Biologia','12 argomenti su 31, in pari',12,31,True,'bio','<div class="dentro">'+matt('La cellula','8 su 12, prossimo oggi alle 18:00',8,12)+matt('Genetica','3 su 9, prossimo il 26',3,9)+matt('Il corpo umano','1 su 10, comincia il 29',1,10)+'</div>')+matt('Chimica','9 su 24, 1 cosa indietro',9,24,cls='chi')+matt('Fisica','5 su 20, in pari',5,20,cls='fis')
def arg(n,s,st,d):
    i={'f':f'<i class="pf">{ic("ok",15)}</i>','m':'<i class="pm"></i>','v':'<i class="pv"></i>'}[st]
    return f'<div class="r a">{i}<div><b>{n}</b><small>{s}</small></div><time>{d}</time></div>'
gruppo=lambda t:f'<div class="gr">{t}</div>'
def chiuso(n,s_): return f'<div class="r a"><i class="pf">{ic("ok",15)}</i><div><b>{n}</b><small>{s_}</small></div>{ic("dx",18)}</div>'
lista=genit('Biologia','12 su 31')+matt('La cellula','8 argomenti su 12',8,12,True,'bio innest','<div class="dentro lista">'+gruppo('Adesso')+arg('Le membrane','3 domande da rifare','m','oggi')+gruppo('Prossimi')+arg('Il citoscheletro','50 min','v','sab 9:00')+arg('I mitocondri','50 min','v','sab 11:00')+arg('Il ciclo cellulare','50 min','v','lun 14:00')+gruppo('Fatti')+chiuso('8 argomenti','Prossimo ripasso il 28')+'</div>')
av=lambda k=36:f'<i class="wa"><img src="wind-vero.png" style="height:{k}px" alt=""></i>'
chat='<div class="cw">'+av(56)+'<div><b>Le membrane</b><small>Chat di oggi, 3 fonti</small></div></div><div class="io">Perché il potassio esce dalla cellula?</div><div class="lui">'+av()+'<p>Perché dentro ce n’è di più che fuori, e i canali del potassio sono aperti a riposo.<small>Bettelheim, pag. 412</small></p></div><div class="io">E il sodio?</div><div class="lui">'+av()+'<p>Fa il contrario: fuori ce n’è di più, quindi tende a entrare.</p></div>'
leg=lambda i,t,s:f'<div class="lg">{i}<div><b>{t}</b><small>{s}</small></div></div>'
chip=lambda k:''.join(f'<span style="--sf:{b};background:{b};color:{c}">{ic(k,30)}</span>' for b,c in (('#fdfbf7','#5e554a'),('#d5e6e5','#0f6e78'),('#1c1a18','#efe9de')))
riga=lambda k,t:f'<div class="ico"><div style="--sf:#f7f4ee">{ic(k,92)}</div><div><b>{t}</b><div class="due">{chip(k)}</div></div></div>'
css=re.search(r"<style>(.*?)</style>",src,re.S).group(1).replace('{{','{').replace('}}','}')
css+='''.gear{position:absolute;right:18px;top:26px;color:#5e554a}.tel h1{padding-bottom:12px}.tb{font-size:11px}.ses{padding:12px 14px}.ses .sc{padding:0 0 8px}.ses .btn{height:44px;margin-top:4px}
.alb{padding-top:2px}.tr{display:inline-flex;align-items:baseline;gap:9px;color:#fff;border-radius:12px;padding:9px 14px}.tr strong{font-size:16px}.tr span{font-size:13px;opacity:.86}
.rami{position:relative}.sv{position:absolute;left:0;top:0}.fg{margin-left:50px;display:flex;flex-direction:column}
.fo{display:flex;align-items:center;gap:10px;background:#fdfbf7;border-radius:12px;box-shadow:0 0 0 1px #dfdcd6;padding:0 12px}.fo>div{flex:1;min-width:0}.fo b{display:block;font-weight:500;font-size:15.5px;line-height:1.25}.fo time,.r time{font-size:13px;color:#5e554a;white-space:nowrap}
.fo>i,.lg>i{width:19px;height:19px;border-radius:50%;border:2px solid #bfb7a9;flex:none;display:grid;place-items:center;color:#fff}.lg>i.pf{background:#0e9f6e;border-color:#0e9f6e}i.pp{border:2px dashed #b98a3a!important}
.sf{background:transparent;box-shadow:none}.sf b{color:#5e554a;font-weight:400}.so{box-shadow:0 0 0 2px var(--o)}.sotto .so{box-shadow:0 0 0 2px #0e9f6e}.st{background:#e0ecec;box-shadow:none;color:#0f6e78}.st b{color:#1f1b16}
.mese{display:flex;align-items:center;gap:6px;padding:0 4px}.mese strong{flex:1;font-size:17px}.mese em{font-style:normal;font-size:14px;padding:7px 10px;border-radius:9px;color:#5e554a}.mese em.on{background:#efe9df;color:#1f1b16;font-weight:500}
.sett{display:flex;justify-content:space-between;padding:2px 2px 8px}.g{text-align:center;padding:6px 3px;border-radius:12px}.g small{padding-bottom:4px}.g span{display:grid;place-items:center;width:38px;height:38px;border-radius:50%}.g u{display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:#f7f4ee;text-decoration:none;font-weight:500;font-size:15px}.g.sel{background:#e6dfd3}.g.sel u{background:#fdfbf7}.g u.og{background:#0f6e78;color:#fff}
.g small.og{color:#0f6e78;font-weight:600}.gr{font-size:13px;font-weight:500;color:#5e554a;padding:12px 0 4px}.gr:first-child{padding-top:0}.gr+.r{border-top:0}
.cw{display:flex;align-items:center;gap:14px;padding:0 4px 8px}.wa{display:grid;place-items:center;flex:none}.cw .wa{width:52px;height:52px}.lui .wa{width:36px;height:36px}
.io{align-self:flex-end;background:#d5e6e5;border-radius:16px 16px 4px 16px;padding:10px 14px;max-width:250px}.lui{display:flex;gap:10px;align-items:flex-start}.lui p{background:#fdfbf7;border-radius:4px 16px 16px 16px;box-shadow:0 0 0 1px #dfdcd6;padding:10px 14px;flex:1}.lui small{padding-top:4px}
.scuro .tel{background:#171513;color:#f4efe6;box-shadow:0 0 0 1px #3a3530}.scuro small,.scuro .tb{color:#b9b0a2}.scuro nav{background:#24211e;box-shadow:0 0 0 1px #3a3530}.scuro .tb.on{color:#fff}.scuro .tb.on i{background:#3b3631}.scuro .lui p{background:#24211e;box-shadow:0 0 0 1px #3a3530}.scuro .io{background:#1d4a4e}
.trat{border:2px dashed #b98a3a}
.nota{display:flex;align-items:center;justify-content:space-between;padding:4px 4px 0;font-size:14px;color:#5e554a}.nota a{padding:0}
.sotto{background:#fdfbf7;border-radius:0 0 14px 14px;box-shadow:0 0 0 1px #dfdcd6;padding:16px 12px 12px}.sotto .fo{background:#f7f4ee}.sotto .sf{background:transparent}.sotto .st{background:#e0ecec}
.ico{display:flex;align-items:center;gap:22px;padding:4px 6px 8px}.ico b{display:block;font-weight:500;padding-bottom:8px}.ico svg{stroke-width:1.35}.due{display:flex;gap:10px}.due span{width:58px;height:50px;border-radius:16px;display:grid;place-items:center}.due svg{stroke-width:1.6}.lg{display:flex;align-items:center;gap:12px;min-height:50px;border-top:1px solid #e6e0d5}.lg:nth-child(2){border:0}.lg b{font-weight:500;font-size:15.5px;display:block}'''
T=lambda *a:tel(*a)
html='<!doctype html><meta charset=utf-8><style>'+css+'</style><main>'+T('Calendario',calen,'Calendario','1. Tratteggiato = giorno passato, zero fatte')+T('Calendario',pieno,'Calendario','2. Giorno pieno: 11 voci, 5 rami')+T('Studio',lista,'Studio','3. Argomenti: lista a gruppi')+T('Wind',chat,'Wind','4. Chat: Wind com’è adesso')+'<div class="scuro">'+T('Wind',chat,'Wind','5. Lo stesso, tema scuro')+'</div>'+T('Home',home,'Home','6. Home, con Wind nella barra')+'</main>'
(D/'schizzo3.html').write_text(html)
