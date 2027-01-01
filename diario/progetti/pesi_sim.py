import ast,gzip,re,sys,random,string,os
D=sys.argv[1]; t=open(sys.argv[2]).read()
T=dict(next(ast.literal_eval(n.value) for n in ast.parse(t).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='TETTI'))
random.seed(1); A=string.digits+string.ascii_lowercase; R=[]
for n,kb in T.items():
    try: b=open(os.path.join(D,n),'rb').read()
    except FileNotFoundError: continue
    lib=int(kb*1024)-len(gzip.compress(b,9))
    if lib>12: continue
    m=list(re.finditer(rb'IB="([0-9a-z]{4})"',b))
    if not m: print(n,lib,'senza firma'); continue
    i=m[-1].start(1); k=4000 if len(b)<200000 else 800; w=[]
    for _ in range(k):
        f=''.join(random.choice(A) for _ in range(4)).encode(); w.append(int(kb*1024)-len(gzip.compress(b[:i]+f+b[i+4:],9)))
    R.append((sum(x<0 for x in w)/k,n,lib,min(w),max(w)))
for r in sorted(R,reverse=True): print('%.2f%% oltre il tetto  %s liberi ora %d, da %d a %d'%(100*r[0],*r[1:]))
p=1
for r in R: p*=1-r[0]
print('probabilità che una build cada per questo: %.1f%%'%(100*(1-p)))
