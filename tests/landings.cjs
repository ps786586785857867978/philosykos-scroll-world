/* Measure displayed frames, including the time spent stationary at a chapter. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const stops=[0,218,391,632,899];
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const phone=process.env.PHONE==='1';
    const page=await browser.newPage({viewport:phone ? {width:390,height:844} : {width:889,height:828}, isMobile:phone,hasTouch:phone});
    const errors=[];
    page.on('pageerror',err=>errors.push(String(err)));
    await page.goto(process.env.SITE_URL || 'http://127.0.0.1:4189/');
    const wait=n=>page.waitForFunction(n=>document.querySelector('#view').dataset.frame==n,n,{timeout:16000});
    await wait(0);
    if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+(phone?'/opening-phone.jpg':'/opening.jpg'),quality:95});
    await page.evaluate(()=>{
      const view=document.querySelector('#view');
      window.historyOfFrames=[];
      document.addEventListener('click',()=>{
        window.started=performance.now();
        historyOfFrames.length=0;
      },true);
      new MutationObserver(()=>historyOfFrames.push([+view.dataset.frame,performance.now()]))
        .observe(view,{attributes:true,attributeFilter:['data-frame']});
    });
    const along=await page.evaluate(()=>{
      const course=groveRoute(innerWidth/innerHeight,groveMotion);
      return Object.fromEntries(groveFrames.times.map(f=>[f,course.distance(f)]));
    });
    let from=0;
    for(const i of [1,2,3,4,3,2,1,0,4,0]){
      const target=stops[i],sign=Math.sign(target-from);
      const link=page.locator('nav a').nth(i);
      if(phone || sign<0) {
        const bounds=await link.boundingBox();
        await link.click({position:phone ? {x:bounds.width/2,y:18} : {x:bounds.width-22,y:bounds.height/2}});
      } else await link.locator('span').click();
      await wait(target);
      await page.waitForTimeout(380);
      const points=await page.evaluate(()=>historyOfFrames.map(([f,t])=>[f,t-window.started]));
      assert.equal(points.at(-1)[0],target);
      assert(points.every(([f],j)=>sign*(f-(j?points[j-1][0]:from))>0),'reversal or movement after reaching the target');
      const length=Math.abs(along[target]-along[from]);
      const when=p=>p===0 ? 0 : points.find(([f])=>sign*(along[f]-along[from])>=length*p)[1];
      const rate=(a,b)=>Math.round(1000*length*(b-a)/(when(b)-when(a)));
      const begin=rate(0,.05),middle=rate(.4,.6),end=rate(.95,1);
      const gaps=points.map(([,t],j)=>Math.round(t-(points[j-1]?.[1]??0)));
      const edgeMax=Math.max(...gaps.slice(0,8),...gaps.slice(-8));
      console.log(from,'to',target,'distance/sec',begin,middle,end,
        'ms to first draw',gaps[0],'last gap',gaps.at(-1),'max edge',edgeMax,'max overall',Math.max(...gaps));
      assert(Math.abs(points[0][0]-from)<1 && Math.abs(points.at(-2)[0]-target)<1,
        'missing approach or departure camera samples');
      assert(edgeMax<125,'unexpected hold while easing on localhost');
      assert(begin<middle*.85 && end<middle*.85,'expected ease into and out of the selected chapter');
      if (Math.abs(stops.indexOf(from)-i)===1) {
        assert(Math.abs(middle-48)<5,'adjacent guided walks must have a consistent cruise speed');
        if (from===0 || target===0) {
          const at=n=>points.find(([f])=>sign*(f-n)>=0)[1];
          const ripening=Math.abs(at(60)-at(20));
          // The portrait render tracks past the fruit ten positions earlier.
          const split=phone ? Math.abs(at(47)-at(38)) : Math.abs(at(57)-at(48));
          console.log('fig ripening',Math.round(ripening),'ms, split',Math.round(split),'ms');
          assert(ripening>1450 && ripening<2050 && split>=330,'fig should open visibly in either direction');
        }
      }
      assert(await page.locator('#view').evaluate(c=>c.classList.contains('resting')),'missing crisp hold');
      from=target;
    }
    // A user can still scroll a single frame on either side of a chapter.
    for(const target of [218,219,218,217,218,391,390,392,632,633,631,899,898,0]){
      await page.evaluate(n=>scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*groveRoute(innerWidth/innerHeight,window.groveMotion).distance(n)/899),target);
      await wait(target);
    }
    assert.deepEqual(errors,[]);
    console.log('Exact landings and single-frame reversal passed');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1});
