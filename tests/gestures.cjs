/* Exercise a first visit with repeated scroll gestures. No waiting at the
   chapter boundaries or for the original frame between changes of direction. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {monitor,seek,held}=require('./stops.cjs');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
const fast=process.env.FAST==='1';
const slow=process.env.SLOW==='1';
const gestures=fast ? [
  [310,1300,90],[708,1400,0],[899,1100,250],[425,1600,200],
  [48,1500,100],[870,2400,0],[457,1700,0]
] : [
  // Target pose, gesture duration in ms, pause before the next gesture.
  [100,1750,250],[245,1350,120],[355,1200,120],[545,1700,80],
  [640,1650,120],[833,1400,120],[899,850,300],[519,2000,110],
  [685,1450,60],[123,3000,70],[457,1600,0]
];

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    for(const [width,height] of [[1440,900],[390,844]]){
      const phone=width<height;
      const page=await browser.newPage({viewport:{width,height},isMobile:phone,hasTouch:phone});
      const cdp=await page.context().newCDPSession(page);
      await cdp.send('Network.enable');
      await cdp.send('Network.emulateNetworkConditions',{
        offline:false,latency:80,downloadThroughput:slow ? 125000 : 625000,uploadThroughput:125000
      });
      const guard=await monitor(page);
      await page.goto(site,{waitUntil:'domcontentloaded'});
      await held(page,0);
      const stats=await page.evaluate(async gestures=>{
        const route=groveRoute(innerWidth/innerHeight,groveMotion);
        const view=document.querySelector('#view');
        const height=document.documentElement.scrollHeight-innerHeight;
        let from=0,total=0,behind=0,maxGap=0,previous=performance.now();
        const observer=new MutationObserver(()=>{
          const time=performance.now();
          maxGap=Math.max(maxGap,time-previous);
          previous=time;
        });
        observer.observe(view,{attributes:true,attributeFilter:['data-frame']});
        for(const [to,ms,pause] of gestures){
          const start=previous=performance.now();
          for(;;){
            const now=await new Promise(requestAnimationFrame);
            const t=Math.max(0,Math.min(1,(now-start)/ms));
            const position=route.distance(from)*(1-t)+route.distance(to)*t;
            scrollTo(0,height*position/899);
            total++;
            if(Math.abs(position-route.distance(+view.dataset.frame))>899*.05) behind++;
            if(t===1)break;
          }
          maxGap=Math.max(maxGap,performance.now()-previous);
          if(pause) await new Promise(resolve=>setTimeout(resolve,pause));
          from=to;
        }
        observer.disconnect();
        return {total,behind,maxGap:Math.round(maxGap)};
      },gestures);
      // A slow connection can keep a previously decoded frame on screen
      // while more bytes arrive. Report latency, verify what was drawn.
      await held(page,457,slow?45000:25000);
      const during=await guard.check();
      assert(during.video>1,'No visible travel during repeated gestures');
      console.log(width,stats,'video draws',during.video,'requests',guard.movies.length);

      // Reverse twice around the precise pause. No late completion may
      // pull the picture back toward a superseded scroll target.
      let from=457;
      for(const to of [448,459,457]){
        const count=await page.evaluate(()=>audit.frames.length);
        await seek(page,to);
        await held(page,to,slow?45000:25000);
        const shown=await page.evaluate(i=>audit.frames.slice(i),count);
        const sign=Math.sign(to-from);
        assert.equal(shown.at(-1),to);
        assert(shown.every((f,j)=>sign*(f-(j?shown[j-1]:from))>=0),'wrong direction on reversal');
        from=to;
      }
      await guard.check();
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
