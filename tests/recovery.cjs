/* Interrupt the first film, visit another chapter, then release the retry.
   Keep the last good picture visible while the network is unavailable. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {monitor,seek,held}=require('./stops.cjs');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:900}});
    const guard=await monitor(page);
    await page.addInitScript(()=>{
      const request=window.fetch;
      window.tried=0;
      window.dropped=false;
      window.retries=0;
      let released=false;
      const gate=new Promise(resolve=>{
        window.resume=()=>{released=true;resolve();};
      });
      window.fetch=async (url,options={})=>{
        if(!String(url).endsWith('/1.mp4')||released)return request(url,options);
        const range=new Headers(options.headers).get('range');
        if(!range && ++window.tried===1){
          return new Promise((resolve,reject)=>{
            options.signal.addEventListener('abort',()=>{
              window.dropped=true;
              reject(options.signal.reason);
            },{once:true});
          });
        }
        // A recovery can be either another whole stream or a precise range.
        window.retries++;
        await gate;
        return request(url,options);
      };
    });
    await page.goto(site);
    await held(page,0);
    await page.waitForFunction(()=>window.tried===1);
    await seek(page,355);
    await held(page,355);
    await page.waitForFunction(()=>window.dropped,null,{timeout:20000});
    await seek(page,112);
    await page.waitForFunction(()=>window.retries>0);
    const before=await page.evaluate(async ()=>{
      for(let i=0;i<3;i++)await new Promise(requestAnimationFrame);
      const view=document.querySelector('#view');
      return {pose:+view.dataset.frame,quality:view.dataset.quality,drawn:audit.last.f};
    });
    assert.equal(before.quality,'original');
    assert.equal(before.pose,before.drawn,'Unpainted pose while retrying');
    assert.notEqual(before.pose,112,'Reported the target before its bytes arrived');
    await page.evaluate(()=>window.resume());
    await held(page,112);
    await seek(page,114);
    await held(page,114);
    await guard.check();
    const counts=await page.evaluate(()=>({streams:tried,retries}));
    assert(counts.streams<=2,'Repeated full transfers during the same failure');
    console.log('Original recovered after interrupted transfer',counts);
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
