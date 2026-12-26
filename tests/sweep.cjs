/* Exercise the native scroll path independently of the guided chapter controls. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const phone=process.env.PHONE==='1';
    const viewport=phone ? {width:390,height:844} : {width:1440,height:900};
    const p=await browser.newPage({viewport,isMobile:phone,hasTouch:phone});
    const errors=[];
    p.on('pageerror',e=>errors.push(String(e)));
    const url=process.env.SITE_URL || 'http://127.0.0.1:4189/';
    await p.goto(url);
    await p.waitForFunction(()=>document.querySelector('#view').dataset.frame==='0');
    assert.equal(await p.locator('#view').evaluate(canvas=>canvas.width),phone?720:1600);
    for (const reverse of [false,true]) {
      const shown=await p.evaluate(async reverse=>{
        const events=[],canvas=document.querySelector('#view');
        const original=CanvasRenderingContext2D.prototype.drawImage;
        CanvasRenderingContext2D.prototype.drawImage=function(image,...rest){
          original.call(this,image,...rest);
          queueMicrotask(()=>events.push([+canvas.dataset.frame,image.constructor.name,performance.now()]));
        };
        try {
          const max=document.documentElement.scrollHeight-innerHeight;
          const start=performance.now();
          for(;;) {
            const now=await new Promise(requestAnimationFrame);
            const t=Math.min(1,Math.max(0,(now-start)/6500));
            scrollTo(0,(reverse?1-t:t)*max);
            if(t===1)break;
          }
          await new Promise(resolve=>setTimeout(resolve,950));
          return events;
        } finally {CanvasRenderingContext2D.prototype.drawImage=original;}
      },reverse);
      assert(shown.length>110,'insufficient frames during native scroll');
      assert(shown.every(([n,name],i)=>name!=='HTMLImageElement'&&(!i||(reverse?n<shown[i-1][0]:n>shown[i-1][0]))),'unexpected still or direction change');
      assert.equal(shown.at(-1)[0],reverse?0:899);
      const gaps=shown.slice(1).map(([n,name,time],i)=>time-shown[i][2]);
      const longest=gaps.indexOf(Math.max(...gaps));
      console.log('longest interval between frames',shown[longest][0],shown[longest+1][0],'p95',Math.round(gaps.slice().sort((a,b)=>a-b)[Math.floor(gaps.length*.95)]),'ms');
      console.log(reverse?'reverse':'forward',shown.length,'frames',shown[0][1],'max gap',Math.round(Math.max(...gaps)),'ms');
    }
    assert.deepEqual(errors,[]);
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
