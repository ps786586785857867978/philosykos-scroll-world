/* One continuous cold scroll on a range-capable host. Count the gaps between
   original frames, including the delay from first input and the final landing. */
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {monitor,held}=require('./stops.cjs');

const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
const mbps=Number(process.env.MBPS ?? 12);
const phone=process.env.PHONE==='1';
assert(Number.isFinite(mbps) && mbps>=0);
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const viewport=phone ? {width:390,height:844} : {width:1440,height:900};
    const page=await browser.newPage({viewport,isMobile:phone,hasTouch:phone});
    const cdp=await page.context().newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});
    if (mbps) await cdp.send('Network.emulateNetworkConditions',{
      offline:false,latency:60,downloadThroughput:mbps*125000,uploadThroughput:125000
    });
    const guard=await monitor(page);
    await page.goto(site,{waitUntil:'domcontentloaded'});
    await held(page,0);
    const stats=await page.evaluate(async ()=>{
      const view=document.querySelector('#view');
      const height=document.documentElement.scrollHeight-innerHeight;
      const start=performance.now(),gaps=[];
      let previous=start;
      const observer=new MutationObserver(()=>{
        const now=performance.now();
        gaps.push(Math.round(now-previous));
        previous=now;
      });
      observer.observe(view,{attributes:true,attributeFilter:['data-frame']});
      const tick=()=>new Promise(requestAnimationFrame);
      for (;;) {
        const t=Math.max(0,Math.min(1,((await tick())-start)/20000));
        scrollTo(0,height*t);
        if(t===1)break;
      }
      const stop=performance.now();
      while (+view.dataset.frame!==899 && performance.now()-stop<20000) await tick();
      observer.disconnect();
      const first=gaps[0];
      gaps.sort((a,b)=>a-b);
      return {openingMs:Math.round(start),firstMotionMs:first,changes:gaps.length,
        p95Ms:gaps[Math.floor(gaps.length*.95)],maxMs:gaps.at(-1),
        over160ms:gaps.filter(g=>g>160).length,landingMs:Math.round(previous-stop)};
    });
    await held(page,899);
    const audit=await guard.check();
    assert(audit.video>1 && audit.last.n!==null,'Expected original video through the end');
    assert(audit.frames.every((f,i)=>!i || f>audit.frames[i-1]),'Unexpected reversal');
    console.log(viewport.width,mbps || 'unthrottled',stats);
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
