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
    const wait=n=>page.waitForFunction(n=>+document.querySelector('#view').dataset.frame===n,n,{timeout:12000});
    await wait(0);
    if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+(phone?'/opening-phone.jpg':'/opening.jpg'),quality:95});
    await page.evaluate(()=>{
      const view=document.querySelector('#view');
      window.historyOfFrames=[];
      new MutationObserver(()=>historyOfFrames.push([+view.dataset.frame,performance.now()]))
        .observe(view,{attributes:true,attributeFilter:['data-frame']});
    });
    let from=0;
    for(const i of [1,2,3,4,0]){
      const target=stops[i],sign=Math.sign(target-from);
      await page.evaluate(()=>historyOfFrames.length=0);
      if(i===2)await page.locator('#hint').click();
      else await page.locator('nav a').nth(i).click();
      await wait(target);
      await page.waitForTimeout(380);
      const points=await page.evaluate(()=>historyOfFrames);
      assert.equal(points.at(-1)[0],target);
      assert(points.every(([f],j)=>sign*(f-(j?points[j-1][0]:from))>0),'reversal or movement after reaching the target');
      const length=Math.abs(target-from);
      const when=p=>points.find(([f])=>sign*(f-from)>=length*p)[1];
      const rate=(a,b)=>Math.round(1000*length*(b-a)/(when(b)-when(a)));
      const begin=rate(0,.05),middle=rate(.4,.6),end=rate(.95,1);
      console.log(from,'to',target,'frames/sec',begin,middle,end);
      assert(begin<middle*.85 && end<middle*.85,'expected ease into and out of the selected chapter');
      from=target;
    }
    // A user can still scroll a single frame on either side of a chapter.
    for(const target of [218,219,218,217,218,391,390,392,632,633,631,899,898,0]){
      await page.evaluate(n=>scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*n/899),target);
      await wait(target);
    }
    assert.deepEqual(errors,[]);
    console.log('Exact landings and single-frame reversal passed');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1});
