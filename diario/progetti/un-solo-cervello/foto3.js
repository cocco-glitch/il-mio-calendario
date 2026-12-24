const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1200,height:900},deviceScaleFactor:2});
await p.goto('file:///tmp/claude-0/s/701349882571/scratchpad/mattoncini/schizzo3.html');await p.evaluate(()=>document.fonts.ready);
console.log(await p.evaluate(()=>[...document.querySelectorAll('.tel')].map(t=>{const c=t.querySelector('.corpo').getBoundingClientRect(),n=t.querySelector('nav').getBoundingClientRect();return Math.round(n.top-c.bottom)+' '+[...t.querySelectorAll('*')].filter(e=>e.scrollWidth>e.clientWidth+1&&e.clientWidth).length}).join(' | ')));
await p.screenshot({path:process.argv[2],fullPage:true});await b.close()})()
