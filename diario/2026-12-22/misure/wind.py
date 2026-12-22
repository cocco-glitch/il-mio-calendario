import sys, os, re
sys.path.insert(0,'/tmp/claude-0/s/701349882571/scratchpad/a_notte/test')
S='/tmp/claude-0/s/701349882571/scratchpad'; D=sys.argv[1]; n=os.path.basename(D); W,H=int(sys.argv[2]),int(sys.argv[3])
os.environ['IMC_LEGGIO_DIST']=D; os.chdir(S+'/a_notte')
src=open('test/wind_leggio.py').read(); src=src[:src.index('with sync_playwright() as pw:')].replace("os.path.abspath(__file__)","'"+S+"/a_notte/test/x.py'")
exec(src)
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx,pg=apri(b,W,H,color_scheme='dark',device_scale_factor=2); pg.wait_for_timeout(800)
    cd=ctx.new_cdp_session(pg); cd.send('Performance.enable'); cd.send('Emulation.setCPUThrottlingRate',{'rate':4})
    met=lambda:{x['name']:x['value'] for x in cd.send('Performance.getMetrics')['metrics']}
    passo(pg); a=met(); pg.wait_for_timeout(500)
    for k in range(5): pg.wait_for_timeout(450); (W==1180) and pg.screenshot(path=f'{S}/lag/{n}_{k}.png',clip={'x':0,'y':0,'width':760,'height':240}) if len(sys.argv)>4 else None
    pg.wait_for_timeout(1500); z=met(); dt=z['Timestamp']-a['Timestamp']
    print(n,W,H,'%.1fs'%dt,{k:'%.1f%%'%((z[k]-a[k])/dt*100) for k in('TaskDuration','ScriptDuration','RecalcStyleDuration','LayoutDuration')},'stili/s',round((z['RecalcStyleCount']-a['RecalcStyleCount'])/dt),flush=True)
    b.close()
