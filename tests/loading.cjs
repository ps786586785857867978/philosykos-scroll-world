/* Hold back almost the entire full-size MP4. The preview can move, but
   the original byte ranges must supply each intermediate resting frame. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
const media=path.join(__dirname,'..','public','grove');

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    for(const [width,height] of [[1440,900],[390,844]]){
      const page=await browser.newPage({viewport:{width,height}});
      const errors=[];
      page.on('pageerror',e=>errors.push(String(e)));
      // Pause the stream after one group, then repeat with a safe lead.
      await page.addInitScript(()=>{
        const request=window.fetch;
        window.movies=[];
        window.ranges=[];
        window.previewFrames=0;
        window.fetch=async (url,options={})=>{
          // Simulate a host that doesn't advertise ranges on the previews.
          // This exercises the sequential fallback on a range server too.
          if (url.endsWith('-lite.mp4')) {
            const response=await request(url,options);
            return new Response(response.body,{headers:{'content-type':'video/mp4'}});
          }
          if (!String(url).endsWith('.mp4')) return request(url,options);
          const file=url.split('/').pop();
          const offsets=groveFrames[file].offsets;
          const range=options.headers?.Range;
          if (range) {
            ranges.push([file,range]);
            // Let the smaller film reach the canvas before the original
            // samples arrive, even on a very fast development server.
            if (ranges.length===1) await new Promise(resolve=>setTimeout(resolve,450));
            return request(url,options);
          }
          movies.push(file);
          const lead=sessionStorage.getItem('buffered') ? 162 : 6;
          const data=await request(url,{headers:{Range:'bytes=0-'+(offsets[lead]-1)}});
          const bytes=new Uint8Array(await data.arrayBuffer());
          return new Response(new ReadableStream({
            start(controller){controller.enqueue(bytes);}
          }),{headers:{'accept-ranges':'bytes','content-type':'video/mp4'}});
        };
        const draw=CanvasRenderingContext2D.prototype.drawImage;
        CanvasRenderingContext2D.prototype.drawImage=function(image,...rest){
          draw.call(this,image,...rest);
          if (image.displayWidth===640 || image.displayWidth===384) previewFrames++;
          window.sample=image instanceof VideoFrame ? Math.round(image.timestamp*30/1e6) : null;
        };
      });
      // Serve ranges locally even on a plain Python development server.
      await page.route('**/*.mp4',async route=>{
        const file=path.basename(new URL(route.request().url()).pathname);
        if (file.endsWith('-lite.mp4')) return route.continue();
        const bytes=fs.readFileSync(path.join(media,file));
        const match=/^bytes=(\d+)-(\d+)$/.exec(route.request().headers().range);
        assert(match);
        const [,start,end]=match.map(Number);
        await route.fulfill({status:206,headers:{
          'Content-Type':'video/mp4','Accept-Ranges':'bytes',
          'Content-Range':'bytes '+start+'-'+end+'/'+bytes.length
        },body:bytes.subarray(start,end+1)});
      });
      await page.goto(site);
      const held=n=>page.waitForFunction(n=>document.querySelector('#view.resting')?.dataset.frame==n,n,{timeout:5000});
      await held(0);
      const suffix=width<height?'-p.mp4':'.mp4';
      for(const frame of [7,68,45,46,47,218,391,458,632,819,899,632,218,0]){
        const [file,n,range]=await page.evaluate(([frame,suffix])=>{
          const leg=[0,218,391,632].findLastIndex(stop=>stop<=frame);
          const file=(leg+1)+suffix;
          const {times}=groveFrames, offsets=groveFrames[file].offsets;
          const n=times.indexOf(frame)-times.indexOf([0,218,391,632][leg]);
          // Frames 45, 46 and 47 share a group. The second and third
          // requests must not transfer the keyframe again.
          const start=(frame===46 || frame===47) ? n : n-n%6;
          const range='bytes='+offsets[start]+'-'+(offsets[n+1]-1);
          const distance=groveRoute(innerWidth/innerHeight,groveMotion).distance(frame);
          scrollTo(0,distance*(document.documentElement.scrollHeight-innerHeight)/899);
          return [file,n,range];
        },[frame,suffix]);
        await held(frame);
        const seen=await page.evaluate(()=>({movies,ranges,sample,quality:document.querySelector('#view').dataset.quality}));
        if (frame===68) assert.deepEqual(seen.movies,['1'+suffix],'early neighbour download');
        assert.equal(seen.quality,'original','preview remained at rest');
        if ([0,218,391,632,899].includes(frame) && seen.sample===null) continue;
        assert.equal(seen.sample,n,'wrong video sample at '+frame);
        if(n>=6)assert(seen.ranges.some(([name,bytes])=>name===file&&bytes===range),'wrong byte range');
      }
      assert(await page.evaluate(()=>previewFrames>0),'buffering never showed the lighter film');
      await page.evaluate(()=>sessionStorage.setItem('buffered','1'));
      await page.reload();
      await held(0);
      for (const n of [32,33]) {
        await page.evaluate(n=>{
          const along=groveRoute(innerWidth/innerHeight,groveMotion).distance(n);
          scrollTo(0,along*(document.documentElement.scrollHeight-innerHeight)/899);
        },n);
        await held(n);
        const files=await page.evaluate(()=>movies);
        assert.deepEqual(files,n===32?['1'+suffix]:['1'+suffix,'2'+suffix],
            'start the next film just after 32 poses when the current one is ahead');
      }
      assert.deepEqual(errors,[]);
      console.log(width,'exact samples with suspended streams and early preload with partial buffer');
      await page.close();
    }
  }finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
