const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const url=process.env.SITE_URL || 'http://127.0.0.1:4189/';
const stops=[0,218,391,632,899];
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try {
 for (const [mode,width,height] of [['desktop',1440,900],['phone',390,844],['short',844,390],['reduced',375,667],['blocked',1200,800]]){
  if (process.env.MODES && !process.env.MODES.split(',').includes(mode)) continue;
  const small=width<500;
  const p=await browser.newPage({viewport:{width,height},isMobile:small,hasTouch:small,reducedMotion:mode==='reduced'?'reduce':'no-preference'});
  const errors=[],movies=[];
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',r=>{if(r.url().endsWith('.mp4'))movies.push(r.url())});
  if(mode==='short')await p.addInitScript(()=>{window.VideoDecoder=undefined;});
  if (mode==='blocked') await p.route('**/*.mp4',r=>r.abort());
  p.on('requestfailed',r=>{if(mode!=='blocked')console.log(r.url(),r.failure())});
  await p.goto(url);
  const wait=async n=>p.waitForFunction(n=>+document.querySelector('#view').dataset.frame===n,n,{timeout:12000});
  const snap=async label=>{if(process.env.SHOTS){await p.waitForTimeout(300);await p.screenshot({path:process.env.SHOTS+'/'+mode+label+'.jpg',quality:90})}};
  const jump=async i=>{
    await p.locator('nav a').nth(i).click();
    await wait(stops[i]);
    assert.equal(await p.locator('nav [aria-current]').getAttribute('href'),await p.locator('nav a').nth(i).getAttribute('href'));
  };
  await wait(0);
  await p.evaluate(()=>document.fonts.ready);
  await snap(0);
  await p.locator('#notes').click();await snap('notes');
  await p.locator('#notes-page ol a').nth(1).click();await wait(391);
  await snap(2);
  if (process.env.PREVIEW) {await jump(1); await snap(1);await p.close();continue;}
  for(const i of [1,3,4]){await jump(i);await snap(i)}
  await p.locator('#hint').click(); await wait(0);
  if(mode==='desktop'){
    await p.locator('#next').click();
    await p.waitForTimeout(475);
    await p.mouse.wheel(0,-95);
    await p.waitForTimeout(450);
    const y=await p.evaluate(()=>scrollY);
    await p.waitForTimeout(300);
    assert.equal(await p.evaluate(()=>scrollY),y);
    await jump(3);
    await p.evaluate(()=>{window.seen=[]; new MutationObserver(()=>seen.push(+document.querySelector('#view').dataset.frame)).observe(document.querySelector('#view'),{attributes:true,attributeFilter:['data-frame']})});
    await p.locator('#next').click();await wait(899);
    const during=await p.evaluate(()=>seen.filter(f=>f>822&&f<859));
    assert(during.length>=5,'rolling frames must be visible while travelling to the bottle');
    const progression=await p.evaluate(()=>seen);
    assert(progression.length>65 && progression.every((x,i)=>!i || x>progression[i-1]),'guided walk must move through the actual frames');
    console.log(during.length,'distinct roll updates');
  }
  await p.locator('#credits').click();await p.keyboard.press('Escape');
  await p.keyboard.press('End');await wait(899);
  await p.keyboard.press('ArrowLeft');await wait(632);
  if (mode==='reduced')assert.equal(movies.length,0);
  if (mode==='desktop'||mode==='phone') {
    const scroll=async n=>p.evaluate(n=>window.scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*groveRoute(innerWidth/innerHeight,window.groveMotion).distance(n)/899),n);
    for(const n of [17,45,79,138,284,352,810,837,853,885,423,381,321,242,113,67,4]){
      await scroll(n);await wait(n);
      if([45,810,837,853,885].includes(n))await snap('f'+n);
    }
    await p.evaluate(async()=>{for(const n of [134,260,5,404,120,350,27,370,145,32]){scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*groveRoute(innerWidth/innerHeight,window.groveMotion).distance(n)/899);await new Promise(requestAnimationFrame)}});
    await wait(32);
    await jump(4);await jump(1);await p.goBack();await wait(899);
    if(mode==='desktop')await p.route('**/5-p.webp',r=>r.abort());
    await p.setViewportSize({width:height,height:width});await wait(899);
    await p.waitForFunction(w=>document.querySelector('canvas').width===w,height/width<=1?720:1600);
    await scroll(837);await wait(837);
    await p.setViewportSize({width,height});
    await p.waitForFunction(w=>document.querySelector('canvas').width===w,width/height<=1?720:1600);
    await wait(837);
  }
  if(mode==='blocked'){
    await p.evaluate(()=>scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*.43));
    await wait(391);
  }
  assert.deepEqual(errors,[]);
  console.log(mode,'passed',movies.length,'movie requests');
  await p.close();
 }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
