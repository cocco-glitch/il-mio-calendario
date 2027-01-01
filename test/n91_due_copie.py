"""N91 (31/12/2026): le altre versioni di un appunto, con e senza ripassi: righe in comune, due copie insieme, principale o copia eliminati e «Annulla», copia superata.
Una carta mai ripassata non ha una memoria da spostare: qui restavano doppie. Simulati: Google e Drive (test/drive_finto.py). Dai pulsanti: n91_pulsanti.py."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err=[]
def ok(c,m,d=''):
    print(('  ok  ' if c else ' FAIL ')+m+('' if c else '  → '+str(d)[:600]),flush=True)
    if not c: err.append(m)
SALVA="async ([id, testo]) => { const a = Stato.prendi(id); Appunti.salva(a ? { ...a, testo } : Appunti.nuovo({ id, titolo: 'T', testo })); await Stato.scritto(); }"
RIP="async f => { const c = Stato.tutti('carta').find(c => c.f === f); await Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: 5, s: 7, due: '2027-01-04', ultimo: '2026-12-30', n: 1, lapsi: 0, log: [] }); }"
CR="() => Stato.tutti('carta').map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || {}).s || 0]).sort()"
AP="() => Stato.tutti('appunto').map(a => [a.id, a.alt || '', a.testo]).sort()"
DEL="async id => { Appunti.elimina(Stato.prendi(id)); await Stato.scritto(); }"
E1,E2=('What is supply?','willingness to sell'),('Chi dirige il traffico?','il vigile')
A,B,C=('Dove filtra il rene?','nel glomerulo'),('What is demand?','willingness to buy'),('Che cosa regola il pH?','il bicarbonato')
r_=lambda *q:''.join('\n'+' :: '.join(x) for x in q)
with sync_playwright() as p:
    b=p.chromium.launch()
    def nuovi(n=2):
        d=Drive(); D=[dispositivo(b,base,d) for _ in range(n)]; [a_mano(x) for x in D]; D[0].evaluate(SALVA,['ap-x','base']); [sync(x) for x in D]; return D
    def giro(D,k=3):
        for _ in range(k): [sync(x) for x in D]
        return [x.evaluate(CR) for x in D]
    def chiudi(D): ok(not sum([x.errori for x in D],[]),'nessun errore di pagina',[x.errori for x in D]); [x.context.close() for x in D]
    for mem in (True,False):
        s=7 if mem else 0; T='con ripasso' if mem else 'senza ripasso'; att=lambda *q: sorted([x[0],s] for x in q)
        def scontro(testi):
            D=nuovi(len(testi))
            for x,t in zip(D,testi):
                x.evaluate(SALVA,['ap-x','base'+r_(*t)])
                if mem: [x.evaluate(RIP,q[0]) for q in t]
            giro(D); l=D[0].evaluate(AP); return D,[z for z in l if not z[1]][0],[z for z in l if z[1]]
        for salva in (False,True):
            D,m,k=scontro([[A,B],[A,C]]); q=B if B[0] in k[0][2] else C
            if salva: D[0].evaluate(SALVA,[m[0],m[2]+'\nfine']); giro(D)
            D[0].evaluate(DEL,m[0]); r=giro(D); ok(all(x==att(A,q) for x in r),'1 principale eliminato, riga in tutti e due, %s%s'%(T,', dopo un salvataggio' if salva else ''),r)
            D[0].locator('.avviso button',has_text='Annulla').last.click(); D[0].wait_for_function("id => Stato.prendi(id)",arg=m[0]); r=giro(D); ok(all(x==att(A,B,C) for x in r),'1 «Annulla»: tre carte, nessuna doppia, '+T,r); chiudi(D)
        D,m,k=scontro([[A,E1],[B,C],[C,E2]]); 
        if len(k)==2:
            D[0].evaluate(SALVA,[m[0],m[2]+'\nfine']); giro(D); D[0].evaluate(DEL,k[0][0]); r=giro(D); testi=''.join(z[2] for z in D[0].evaluate(AP)); ok(all(x==att(*[q for q in (A,B,C,E1,E2) if q[0] in testi]) for x in r),'1b due copie, eliminata quella che ha la carta in comune, '+T,[r,testi])
            D[0].locator('.avviso button',has_text='Annulla').last.click(); D[0].wait_for_function("id => Stato.prendi(id)",arg=k[0][0]); r=giro(D); ok(all(x==att(A,B,C,E1,E2) for x in r),'1b «Annulla», '+T,r)
            D[0].evaluate(DEL,m[0]); giro(D)
            for z in k: D[0].evaluate(SALVA,[z[0],z[2]+'\nfine'])
            r=giro(D); ok(all(x==att(*[q for q in (A,B,C,E1,E2) if any(q[0] in z[2] for z in k)]) for x in r),'2 principale eliminato, poi salvate le due copie, '+T,r)
        else: ok(False,'1b servono due copie',k)
        chiudi(D)
        # 3 copia superata: il principale salvato (la copia prende la sua carta), poi la riga della copia entra nel principale e un nuovo scontro la toglie
        D,m,k=scontro([[A],[B]]); D[0].evaluate(SALVA,[m[0],m[2]+'\nfine']); giro(D); q=B if B[0] in k[0][2] else A
        D[0].evaluate(SALVA,[m[0],m[2]+'\nfine'+r_(q)]); D[1].evaluate(SALVA,[m[0],m[2]+'\nfine'+r_(q)+'\naltro']); r=giro(D); l=D[0].evaluate(AP); ok(D[0].evaluate("id => !!(Stato.rec.get(id)||{}).superata",k[0][0]),'3 la copia superata è stata tolta dall’app')
        ok(all(x==att(A,B) for x in r),'3 riga della copia portata nel principale, '+T,r)
        z=next(z for z in l if not z[1]); D[1].evaluate(SALVA,[z[0],z[2]+'\nancora']); r=giro(D); ok(all(x==att(A,B) for x in r),'3 e poi salvato di nuovo, '+T,r); chiudi(D)
    b.close()
srv.shutdown(); print('ERRORI: %d'%len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
