/* Measure a cold visit on a server with byte ranges. Time each pause from
   the final scroll input until the exact original is visible with detail. */
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
const mbps=Number(process.env.MBPS||5);
const phone=process.env.PHONE==='1';

async function stopAt(target) {
  const view=document.querySelector('#view');
  const route=groveRoute(innerWidth/innerHeight,groveMotion);
  const height=document.documentElement.scrollHeight-innerHeight;
  const from=scrollY, to=height*route.distance(target)/899;
  const duration=Math.min(265,Math.abs(to-from)*.068);
  const tick=()=>new Promise(requestAnimationFrame);
  const start=performance.now();
  if (duration>17) {
    for (;;) {
      await tick();
      const f=(performance.now()-start)/duration;
      if(f>=1)break;
      scrollTo(0,from+(to-from)*f*f*(3-2*f));
    }
  }
  scrollTo(0,to);
  const last=performance.now();
  do {
    await tick();
    if (+view.dataset.frame===target && view.matches('.resting[data-quality=original]'))
      return {ms:Math.round(performance.now()-last),...window.sample};
  } while (performance.now()-last<16000);
  throw Error('Missing original at '+target);
}

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const viewport=phone?{width:390,height:844}:{width:1440,height:900};
    const page=await browser.newPage({viewport,isMobile:phone,hasTouch:phone,deviceScaleFactor:phone?2:1});
    const errors=[],requests=[];
    page.on('pageerror',e=>errors.push(String(e)));
    page.on('request',r=>{
      if (/\/[1-4](-p)?\.mp4$/.test(r.url())) requests.push(r.headers().range);
    });
    const cdp=await page.context().newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});
    await cdp.send('Network.emulateNetworkConditions',{
      offline:false,latency:40,downloadThroughput:mbps*125000,uploadThroughput:125000
    });
    await page.addInitScript(()=>{
      const draw=CanvasRenderingContext2D.prototype.drawImage;
      CanvasRenderingContext2D.prototype.drawImage=function(image,...rest) {
        draw.call(this,image,...rest);
        if(this.canvas.id==='view' && image instanceof VideoFrame)
          window.sample={width:image.displayWidth,n:Math.round(image.timestamp*30/1e6)};
      };
    });
    await page.goto(site,{waitUntil:'domcontentloaded'});
    await page.waitForSelector('#view.resting[data-quality=original][data-frame="0"]');
    const times=await page.evaluate(()=>groveFrames.times);
    const delays=[];
    for (const target of [45,46,47,289,457,614,821,457,218]) {
      const row=await page.evaluate(stopAt,target);
      const base=[0,218,391,632].findLast(f=>f<=target);
      assert.equal(row.width,phone?720:1600);
      assert.equal(row.n,times.indexOf(target)-times.indexOf(base),'wrong frame at '+target);
      console.log(target,row.ms,'ms');
      delays.push(row.ms);
    }
    assert.deepEqual(errors,[]);
    assert(requests.length && requests.every(range=>range?.startsWith('bytes=')),
      'Expected byte ranges for all original requests. Use a range-capable server.');
    console.log(viewport.width,mbps,'Mbps, median',delays.sort((a,b)=>a-b)[4],'ms');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
