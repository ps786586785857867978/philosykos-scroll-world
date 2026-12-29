/* Check the actual decoded sample as well as the visible chapter.
   Run against localhost with Chrome and Playwright installed. */
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
const local=pathToFileURL(path.resolve(__dirname,'../index.html')).href;
const wait=(page,frame)=>page.waitForFunction(f=>document.querySelector('#view').dataset.frame==f,frame,{timeout:15000});
async function seek(page,frame) {
  await page.evaluate(f=>scrollTo(0,groveRoute(innerWidth/innerHeight,window.groveMotion).distance(f)*(document.documentElement.scrollHeight-innerHeight)/899),frame);
  await wait(page,frame);
}
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  const errors=[];
  try {
    for(const mode of ['file','native','partial','map','reduced','stalled']) {
      const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:mode==='reduced'?'reduce':'no-preference'});
      page.on('pageerror',err=>errors.push(String(err)));
      const movies=[];
      page.on('request',req=>{if(req.url().endsWith('.mp4'))movies.push(req.url());});
      if(mode==='native')await page.addInitScript(()=>{window.VideoDecoder=undefined;});
      if(mode==='partial')await page.route('**/2-p.mp4',r=>r.abort());
      if(mode==='map')await page.route('**/frames.js',r=>r.abort());
      if(mode==='reduced')await page.route('**/5-p.webp',r=>r.abort());
      if(mode==='stalled')await page.route('**/1-p.mp4',()=>{});
      await page.addInitScript(()=>{
        const draw=CanvasRenderingContext2D.prototype.drawImage;
        CanvasRenderingContext2D.prototype.drawImage=function(image,...args){
          draw.call(this,image,...args);
          const file=image.currentSrc?.startsWith('blob:')
            ? Object.keys(groveFrames).find(name=>name.endsWith('-p.mp4') &&
                groveFrames[name].offsets.length===Math.round(image.duration*30)+1)
            : image.currentSrc?.split('/').pop();
          const sample=image instanceof HTMLVideoElement ? Math.floor(image.currentTime*30) : null;
          window.lastDraw={file,sample};
        };
      });
      await page.goto(mode==='file'?local:mode==='partial'?site+'#hill':site);
      await wait(page,mode==='partial'?218:0);
      if(mode==='native'||mode==='file'){
        for(const frame of [45,217,218,219,390,391,392,631,632,633,899,632,391,218,45,0]){
          await seek(page,frame);
          const [image,expected,focus]=await page.evaluate(f=>{
            const leg=[0,218,391,632].filter(start=>start<=f).length;
            const times=window.groveFrames.times;
            const sample=times.indexOf(f)-times.indexOf([0,218,391,632][leg-1]);
            return [lastDraw,{file:leg+'-p.mp4',sample},getComputedStyle(document.querySelector('#view')).objectPosition];
          },frame);
          assert.deepEqual(image,expected,mode+' frame '+frame);
          if(frame===45)assert.match(focus,/^100%/,'portrait fig should remain in view');
          if(frame===0)assert.match(focus,/^50%/,'return crop should be centered');
        }
      } else if(mode==='partial'){
        await seek(page,540);
        await page.locator('nav a').first().click();
        await page.waitForFunction(()=>+document.querySelector('#view').dataset.frame<510);
        await page.mouse.wheel(0,-125);
        assert.equal(new URL(page.url()).hash,'');
      } else {
        if(mode==='stalled'){
          await page.locator('#hint').click();
          await wait(page,218);
        }
        await page.keyboard.press('End');
        await wait(page,899);
        await page.locator('#copy .discover').click({trial:true});
        assert.equal(await page.locator('#hint-text').innerText().then(s=>s.toLowerCase()),'walk again');
        if(mode!=='stalled')assert.equal(movies.length,0);
      }
      assert.deepEqual(errors,[]);
      console.log(mode,'passed');
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
