/* Suspend each original after six samples. Exercise byte-range recovery,
   adjacent forward and reverse seeks, then repeat with a safe preload lead. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright');
const {monitor,seek,held}=require('./stops.cjs');
const site=process.env.SITE_URL || 'http://127.0.0.1:4189/';
const media=path.join(__dirname,'..','public','grove');

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    for(const [width,height] of [[1440,900],[390,844]]){
      const page=await browser.newPage({viewport:{width,height}});
      const guard=await monitor(page);
      await page.addInitScript(()=>{
        const request=window.fetch;
        window.movies=[];
        window.ranges=[];
        window.resumes=[];
        window.fetch=async (url,options={})=>{
          if (!String(url).endsWith('.mp4')) return request(url,options);
          const file=url.split('/').pop();
          const offsets=groveFrames[file].offsets;
          const range=new Headers(options.headers).get('range');
          if (range && !range.endsWith('-')) {
            // Delay the first jump so that the last image has to survive a wait.
            if (!ranges.length) await new Promise(resolve=>setTimeout(resolve,300));
            const response=await request(url,options);
            if(response.status===206)ranges.push([file,...range.slice(6).split('-').map(Number)]);
            return response;
          }
          // A resumed whole download must continue from its actual prefix.
          // Keep this stream open but do not deliver any more samples.
          const lead=sessionStorage.getItem('buffered') ? 162 : 6;
          const end=offsets[lead];
          const headers={'accept-ranges':'bytes','content-type':'video/mp4'};
          let bytes;
          if(range){
            resumes.push([file,range,'bytes='+end+'-']);
            headers['content-range']='bytes '+end+'-'+(offsets.at(-1)-1)+'/'+offsets.at(-1);
          }else{
            movies.push(file);
            const first=await request(url,{headers:{Range:'bytes=0-'+(end-1)},signal:options.signal});
            bytes=new Uint8Array(await first.arrayBuffer());
          }
          return new Response(new ReadableStream({
            start(controller){
              if(bytes)controller.enqueue(bytes);
              options.signal?.addEventListener('abort',()=>controller.error(options.signal.reason),{once:true});
            }
          }),{status:range?206:200,headers});
        };
      });
      // Supply the actual encoded packets even on a development server
      // that does not support ranges.
      const files=new Map();
      await page.route('**/*.mp4',async route=>{
        const file=path.basename(new URL(route.request().url()).pathname);
        const match=/^bytes=(\d+)-(\d+)$/.exec(route.request().headers().range);
        if (!match||!/^[1-4](-p)?\.mp4$/.test(file))return route.abort();
        if (!files.has(file)) files.set(file,fs.readFileSync(path.join(media,file)));
        const bytes=files.get(file);
        const [,start,end]=match.map(Number);
        if(start>end||end>=bytes.length)return route.fulfill({status:416});
        await route.fulfill({status:206,headers:{
          'Content-Type':'video/mp4','Accept-Ranges':'bytes',
          'Content-Range':'bytes '+start+'-'+end+'/'+bytes.length
        },body:bytes.subarray(start,end+1)});
      });
      await page.goto(site);
      await held(page,0);
      const suffix=width<height?'-p.mp4':'.mp4';
      for(const frame of [7,68,45,46,47,46,45,218,391,458,632,819,899,632,218,0]){
        await seek(page,frame);
        await held(page,frame);
        const seen=await page.evaluate(([frame,suffix])=>{
          const leg=[0,218,391,632].findLastIndex(stop=>stop<=frame);
          const file=(leg+1)+suffix;
          const {times}=groveFrames, offsets=groveFrames[file].offsets;
          const n=times.indexOf(frame)-times.indexOf([0,218,391,632][leg]);
          const served=ranges.some(([name,a,b])=>name===file&&a<=offsets[n]&&b>=offsets[n+1]-1);
          const key=offsets[times.indexOf(45)];
          const repeats=ranges.filter(([name,a,b])=>name===file && a<=key && b>=key).length;
          return {n,served,repeats,sample:audit.last.n};
        },[frame,suffix]);
        assert.equal(seen.sample,seen.n,'Wrong original sample at '+frame);
        if(seen.n>=6)assert(seen.served,'Missing original byte range at '+frame);
        // A single group may be fetched up front or extended one packet at a time.
        if(frame>=45&&frame<=47)assert.equal(seen.repeats,1,'Redownloaded the shared keyframe');
      }
      const {resumes,ranges}=await page.evaluate(()=>({resumes,ranges}));
      for(const [name,actual,expected] of resumes)assert.equal(actual,expected,'Resume offset for '+name);
      assert(ranges.length>0,'Expected at least one original range');
      await guard.check();
      await page.evaluate(()=>sessionStorage.setItem('buffered','1'));
      await page.reload();
      await held(page,0);
      for(const n of [32,33]){
        await seek(page,n);
        await held(page,n);
        const names=await page.evaluate(()=>movies);
        assert.deepEqual(names,n===32?['1'+suffix]:['1'+suffix,'2'+suffix],
          'Start the next original just after 32 poses when the current film is ahead');
      }
      await guard.check();
      console.log(width,'original samples, seamless reversals,',ranges.length,'ranges,',resumes.length,'resumes and early preload passed');
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
