/* Cold visit and exact stops on a range-capable server. Also shared by the
   gesture, recovery and range tests so every draw is checked, even in motion. */
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';

async function monitor(page) {
  const width=page.viewportSize().width<page.viewportSize().height ? 720 : 1600;
  const suffix=width===720 ? '-p' : '';
  const movies=[], errors=[];
  page.on('pageerror',err=>errors.push(String(err)));
  page.on('request',req=>{
    const file=new URL(req.url()).pathname.split('/').pop();
    if (!/\.mp4$/i.test(file)) return;
    if (![1,2,3,4].some(i=>file===i+suffix+'.mp4')) errors.push('Unexpected movie '+file);
    movies.push({file,range:req.headers().range});
  });
  await page.addInitScript(({width,suffix})=>{
    const audit=window.audit={errors:[],draws:0,video:0,frames:[]};
    const fail=msg=>{if(audit.errors.length<8)audit.errors.push(msg);};
    const stops=[0,218,391,632,899];
    // Downsample the actual canvas into a separate readback buffer. The
    // main canvas keeps its normal GPU path. A stale good image can stay
    // visible during buffering, but a transparent or blank draw cannot.
    const probe=document.createElement('canvas');
    probe.width=12;probe.height=8;
    const ctx=probe.getContext('2d',{willReadFrequently:true});
    const draw=CanvasRenderingContext2D.prototype.drawImage;
    const clear=CanvasRenderingContext2D.prototype.clearRect;
    CanvasRenderingContext2D.prototype.clearRect=function(...args){
      if(this.canvas.id==='view' && audit.draws)fail('Cleared the visible canvas');
      return clear.apply(this,args);
    };
    CanvasRenderingContext2D.prototype.drawImage=function(image,...args){
      draw.call(this,image,...args);
      const canvas=this.canvas;
      if(canvas.id!=='view')return;
      const w=image.displayWidth||image.videoWidth||image.naturalWidth;
      const h=image.displayHeight||image.videoHeight||image.naturalHeight;
      if(w!==width||h!==900||canvas.width!==width||canvas.height!==900)
        fail('Wrong source/canvas size '+w+'x'+h+' / '+canvas.width+'x'+canvas.height);
      const still=image instanceof HTMLImageElement;
      const name=still?new URL(image.currentSrc||image.src).pathname.split('/').pop():null;
      const n=still?null:image instanceof HTMLVideoElement
        ?Math.floor(image.currentTime*30):Math.round(image.timestamp*30/1e6);
      if(!still)audit.video++;
      clear.call(ctx,0,0,12,8);
      draw.call(ctx,canvas,0,0,12,8);
      const px=ctx.getImageData(0,0,12,8).data;
      let total=0,min=255,max=0;
      for(let j=0;j<px.length;j+=4){
        const y=(px[j]+2*px[j+1]+px[j+2])/4;
        if(px[j+3]!==255)fail('Transparent frame');
        min=Math.min(min,y);max=Math.max(max,y);total+=y;
      }
      const mean=total/96;
      if(mean<6||mean>249||max-min<8)fail('Blank frame');
      const serial=++audit.draws;
      queueMicrotask(()=>{
        if(audit.draws!==serial)return;
        const f=Number(canvas.dataset.frame);
        if(canvas.dataset.quality!=='original')fail('Unexpected quality at '+f);
        const prev=audit.last;
        if(prev && Math.abs(f-prev.f)<=1 && Math.abs(mean-prev.mean)>28)
          fail('Exposure flash at '+prev.f+' to '+f);
        if(still) {
          if(!stops.includes(f)||name!==String(stops.indexOf(f)+1)+suffix+'.webp')
            fail('Wrong still '+name+' at '+f);
        } else {
          const times=window.groveFrames.times, pos=times.indexOf(f);
          const exact=stops.slice(0,4).some((start,i)=>f>=start && f<=stops[i+1] &&
            n===pos-times.indexOf(start));
          if(pos<0||!exact)fail('Unexpected decoded sample '+n+' at '+f);
        }
        audit.last={f,n,mean};
        audit.frames.push(f);
      });
    };
  },{width,suffix});
  return {movies,async check(){
    const audit=await page.evaluate(()=>window.audit);
    assert.deepEqual([...errors,...audit.errors],[]);
    assert(movies.length && audit.video,'No original video drawn');
    return audit;
  }};
}

async function seek(page,target) {
  await page.evaluate(f=>{
    const route=groveRoute(innerWidth/innerHeight,groveMotion);
    scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*route.distance(f)/899);
  },target);
}

async function held(page,target,timeout=20000) {
  await page.waitForFunction(f=>{
    const view=document.querySelector('#view.resting[data-quality="original"]');
    return +view?.dataset.frame===f && window.audit.last?.f===f;
  },target,{timeout});
}

async function stopAt({target,timeout}) {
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
    if (+view.dataset.frame===target && view.matches('.resting[data-quality=original]') &&
        window.audit.last?.f===target)
      return {ms:Math.round(performance.now()-last),sample:window.audit.last.n};
  } while (performance.now()-last<timeout);
  throw Error('Missing sharp original at '+target+', last visible '+view.dataset.frame);
}

async function main(){
  const mbps=Number(process.env.MBPS||5);
  assert(mbps>0 && Number.isFinite(mbps),'MBPS must be positive');
  const phone=process.env.PHONE==='1';
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const viewport=phone?{width:390,height:844}:{width:1440,height:900};
    const page=await browser.newPage({viewport,isMobile:phone,hasTouch:phone,deviceScaleFactor:phone?2:1});
    const guard=await monitor(page);
    const cdp=await page.context().newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});
    await cdp.send('Network.emulateNetworkConditions',{
      offline:false,latency:40,downloadThroughput:mbps*125000,uploadThroughput:125000
    });
    await page.goto(site,{waitUntil:'domcontentloaded'});
    await held(page,0);
    const delays=[], timeout=Math.max(20000,32000/mbps);
    for(const target of [45,46,47,289,457,614,821,457,218]){
      const row=await page.evaluate(stopAt,{target,timeout});
      if(target!==218)assert.notEqual(row.sample,null,'Unexpected still at '+target);
      console.log(target,row.ms,'ms');
      delays.push(row.ms);
    }
    await guard.check();
    const ranges=guard.movies.filter(m=>m.range).length;
    assert(guard.movies.some(m=>!m.range),'Missing initial full stream');
    console.log(viewport.width,mbps,'Mbps, median',delays.sort((a,b)=>a-b)[4],'ms,',ranges,'ranges');
  } finally {await browser.close();}
}
module.exports={monitor,seek,held};
if(require.main===module)main().catch(err=>{console.error(err);process.exitCode=1;});
