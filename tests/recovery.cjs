/* Let the first original time out while the orchard is visible. On returning,
   hold back the retry until the preview has reached the intended position. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try {
  const page=await browser.newPage({viewport:{width:1440,height:900}});
  const errors=[];
  page.on('pageerror',err=>errors.push(String(err)));
  await page.addInitScript(()=>{
    const request=window.fetch;
    window.tried=0;
    window.dropped=false;
    window.fetch=(url,options={})=>{
      // Exercise the fallback for a host without advertised range support.
      if(url.endsWith('-lite.mp4')) return request(url,options).then(response=>
        new Response(response.body,{headers:{'content-type':'video/mp4'}}));
      if(url.endsWith('/1.mp4') && !options.headers?.Range){
        if(++tried===1) return new Promise((resolve,reject)=>{
          options.signal.addEventListener('abort',()=>{window.dropped=true; reject(options.signal.reason)});
        });
        return new Promise(resolve=>{window.resume=()=>resolve(request(url,options));});
      }
      return request(url,options);
    };
  });
  await page.goto(site);
  const seek=n=>page.evaluate(n=>scrollTo(0,groveRoute(innerWidth/innerHeight,groveMotion).distance(n)*(document.documentElement.scrollHeight-innerHeight)/899),n);
  const held=n=>page.waitForFunction(n=>document.querySelector('#view.resting[data-quality=original]')?.dataset.frame==n,n,{timeout:6000});
  await held(0);
  await page.waitForFunction(()=>window.tried===1);
  await seek(355);
  await held(355);
  await page.waitForFunction(()=>window.dropped,null,{timeout:12500});
  await seek(112);
  await page.waitForFunction(()=>document.querySelector('#view[data-quality=preview]')?.dataset.frame==='112',null,{timeout:2500});
  const result=await page.evaluate(()=>[+document.querySelector('#view').dataset.frame,document.querySelector('#view').dataset.quality,tried]);
  console.log('after timeout',result);
  assert.deepEqual(result,[112,'preview',2]);
  await page.evaluate(()=>window.resume());
  await held(112);
  assert.equal(await page.evaluate(()=>tried),2);
  assert.deepEqual(errors,[]);
  console.log('Original restored at the same pose after one retry');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1;});
