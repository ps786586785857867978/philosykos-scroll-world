/* Compare rendered detail with and without the stationary correction. This
   measures the final browser composite, including any scaling to fit the screen. */
const assert=require('node:assert/strict');
const {chromium}=require('playwright');

async function measure(page) {
  const {width,height}=page.viewportSize();
  const png=await page.screenshot({clip:{
    x:Math.floor(width*.24),y:Math.floor(height*.17),
    width:Math.floor(width*.56),height:Math.floor(height*.63)
  }});
  return page.evaluate(async data=>{
    const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0));
    const image=await createImageBitmap(new Blob([bytes],{type:'image/png'}));
    const {width:w,height:h}=image;
    const ctx=new OffscreenCanvas(w,h).getContext('2d');
    ctx.drawImage(image,0,0);
    image.close();
    const rgba=ctx.getImageData(0,0,w,h).data;
    const luma=new Float32Array(w*h);
    for(let i=0;i<luma.length;i++){
      luma[i]=.2126*rgba[4*i]+.7152*rgba[4*i+1]+.0722*rgba[4*i+2];
    }
    let edges=0,light=0;
    for(let y=1;y<h-1;y++) for(let x=1;x<w-1;x++){
      const i=y*w+x;
      const lap=4*luma[i]-luma[i-1]-luma[i+1]-luma[i-w]-luma[i+w];
      edges+=lap*lap;
      light+=luma[i];
    }
    const size=(w-2)*(h-2);
    return {detail:Math.sqrt(edges/size),brightness:light/size};
  },png.toString('base64'));
}

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    for(const [width,height,deviceScaleFactor] of [[1440,900,1],[390,844,2]]){
      const page=await browser.newPage({viewport:{width,height},deviceScaleFactor});
      const errors=[];
      page.on('pageerror',err=>errors.push(String(err)));
      await page.goto(process.env.SITE_URL || 'http://127.0.0.1:4189/');
      await page.evaluate(()=>document.fonts.ready);
      for(const f of [0,45,218,391,458,613,632,819,899]){
        await page.evaluate(n=>{
          const route=groveRoute(innerWidth/innerHeight,groveMotion);
          scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*route.distance(n)/899);
        },f);
        await page.waitForFunction(n=>document.querySelector('#view.resting')?.dataset.frame==n,f);
        await page.waitForTimeout(300);
        const held=await measure(page);
        const plain=await page.addStyleTag({content:'#view{filter:none!important}'});
        const control=await measure(page);
        await plain.evaluate(el=>el.remove());
        assert.equal(await page.locator('#view').getAttribute('data-frame'),String(f));
        assert(control.detail>1 && held.detail>control.detail,'stop should retain fine edges');
        assert(Math.abs(held.brightness-control.brightness)<1,'brightness shift on stopping');
        console.log(width,f,'edge contrast ratio',(held.detail/control.detail).toFixed(2));
      }
      assert.deepEqual(errors,[]);
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
