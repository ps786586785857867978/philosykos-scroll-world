/* Each movie starts on an IDR and contains only I/P frames in presentation order.
   frames.js is generated at encode time, so the browser can decode a group of
   six frames as soon as its bytes arrive. The same MP4 works in a video element. */
class FrameTrack {
  constructor(url, wake) {
    this.url = url;
    this.wake = wake;
    this.controller = new AbortController();
    this.cache = new Map();
    this.groups = new Map();
    this.index = window.groveFrames?.[url.split('/').pop()];
    this.reader = null;
    this.received = 0;
    this.fetchedGroups = new Set();
    this.progressive = !!(this.index && window.VideoDecoder && window.EncodedVideoChunk);
    if (location.protocol === 'file:') this.useVideo(url);
    else this.download();
  }

  get closed() { return this.controller.signal.aborted; }

  // A stalled connection is not a fetch error. Stop waiting if the request
  // stops making progress, so a chapter link can still reach its poster.
  watchProgress() {
    clearTimeout(this.stall);
    this.stall = setTimeout(()=>{
      if (this.closed) return;
      this.failed=true;
      this.close();
      this.wake();
    }, 8500);
  }

  async download() {
    try {
      this.watchProgress();
      const response = await fetch(this.url, {signal:this.controller.signal, priority:'low'});
      if (!response.ok) throw new Error('Film missing');
      this.ranges = response.headers.get('accept-ranges') === 'bytes';
      if (!this.progressive && this.ranges) {
        // The native player can seek the original HTTP file directly.
        // Whole-file hosts still need the local blob below.
        response.body?.cancel().catch(()=>{});
        this.useVideo(this.url);
        return;
      }
      if (!response.body || !this.index) {
        this.useVideo(URL.createObjectURL(await response.blob()));
        return;
      }
      const reader = response.body.getReader();
      this.bytes = new Uint8Array(this.index.offsets.at(-1));
      while (!this.closed) {
        const {done, value} = await reader.read();
        if (done) break;
        if (this.closed || this.video) return;
        this.watchProgress();
        // The last MP4 packet can precede container metadata.
        const n = Math.min(value.length,this.bytes.length-this.received);
        this.bytes.set(value.subarray(0,n),this.received);
        this.received += n;
        if (this.waitUntil && this.received >= this.waitUntil) {
          this.waitUntil = 0;
          this.wake();
        }
        if (this.priority && this.received>=this.priority.end) this.cancelPriority();
      }
      clearTimeout(this.stall);
      if (this.closed || this.video) return;
      if (this.received!==this.bytes.length) throw new Error('Film truncated');
      if (!this.progressive) this.playFromBlob();
      this.wake();
    } catch (e) {
      if (!this.closed) {this.failed=true;this.close();this.wake();}
    }
  }

  // The main stream fills the file in order. A scrub that outruns it
  // needs only the target's six samples, starting at an independent IDR.
  // One extra request per track at most. Keep sequential playback intact
  // when the server ignores ranges or the exact bytes are already near.
  cancelPriority() {
    this.priority?.controller.abort();
    this.priority=null;
  }

  async prioritize(n) {
    if (!this.progressive || !this.bytes || this.closed) return;
    const group=n-n%6;
    const offsets=this.index.offsets;
    const start=offsets[group], end=offsets[Math.min(group+6,offsets.length-1)];
    if (this.priority?.group===group) return;
    this.cancelPriority();
    if (end<=this.received || this.fetchedGroups.has(group)) return true;
    if (!this.ranges || start<this.received+65536) return;
    const controller=new AbortController();
    this.priority={controller,group,end};
    const {signal}=controller;
    try {
      const response=await fetch(this.url,{
        headers:{Range:'bytes='+start+'-'+(end-1)}, priority:'high', signal
      });
      if (response.status!==206 ||
          !response.headers.get('content-range')?.startsWith('bytes '+start+'-'+(end-1)+'/')) {
        this.ranges=false;
        controller.abort();
        return;
      }
      const bytes=new Uint8Array(await response.arrayBuffer());
      if (signal.aborted || this.closed || !this.progressive || bytes.length!==end-start) return;
      this.bytes.set(bytes,start);
      this.fetchedGroups.add(group);
      return true;
    } catch {
      // The original stream remains authoritative if a range fails.
      if (!signal.aborted) this.ranges=false;
    } finally {
      if(this.priority?.controller===controller) this.priority=null;
    }
  }

  releaseFrames() {
    for (const f of this.cache.values()) f.close();
    this.cache.clear();
    this.groups.clear();
    if (this.reader && this.reader.state !== 'closed') this.reader.close();
    this.reader = null;
  }

  close() {
    this.controller.abort();
    this.cancelPriority();
    this.releaseFrames();
    clearTimeout(this.timeout);
    clearTimeout(this.stall);
    if (this.video) {
      this.video.removeAttribute('src');
      this.video.load();
    }
    if (this.blob) URL.revokeObjectURL(this.blob);
  }

  fallback() {
    if (this.closed || !this.progressive) return;
    this.cancelPriority();
    this.progressive=false;
    this.releaseFrames();
    clearTimeout(this.timeout);
    if (this.received===this.bytes.length) this.playFromBlob();
    else if (this.ranges) this.useVideo(this.url);
  }

  playFromBlob() {
    // Native seeking needs byte ranges. A local blob also works on hosts
    // that only support whole-file HTTP responses.
    this.useVideo(URL.createObjectURL(new Blob([this.bytes],{type:'video/mp4'})));
    this.bytes=null;
  }

  useVideo(src) {
    if (src.startsWith('blob:')) this.blob=src;
    if (this.closed) { if (this.blob) URL.revokeObjectURL(this.blob); return; }
    this.progressive=false;
    const v=this.video=document.createElement('video');
    v.preload='auto';
    v.muted=v.playsInline=true;
    this.watchProgress();
    v.addEventListener('loadeddata',()=>{clearTimeout(this.stall);this.wake();});
    v.addEventListener('progress',()=>{
      if (!this.closed && (v.readyState<2 || this.seeking!=null)) this.watchProgress();
    });
    v.addEventListener('canplay',()=>{
      if (!this.closed && this.seeking==null) {clearTimeout(this.stall);this.wake();}
    });
    v.addEventListener('error',()=>{if (!this.closed) {this.failed=true;this.close();this.wake();}});
    v.addEventListener('seeked',()=>{
      clearTimeout(this.timeout);
      clearTimeout(this.stall);
      this.available=this.seeking;
      this.seeking=null;
      this.wake();
    });
    v.src=src;
  }

  decode(group) {
    const {offsets,codec,description}=this.index;
    const end=Math.min(group+6,offsets.length-1);
    if (group<0 || group>=end || this.busy) return;
    if (this.groups.has(group)) {
      // Protect the most recently used group when changing direction.
      this.groups.delete(group);
      this.groups.set(group,true);
      return;
    }
    if (offsets[end]>this.received && !this.fetchedGroups.has(group)) {
      this.waitUntil=offsets[end];
      return;
    }
    this.busy=true;
    try {
      if (!this.reader) {
        this.reader=new VideoDecoder({
          output:f=>{
            if (this.closed || !this.progressive) { f.close();return; }
            const n=Math.round(f.timestamp*30/1e6);
            this.cache.get(n)?.close();
            this.cache.set(n,f);
          },
          error:()=>this.fallback()
        });
        this.reader.configure({codec,description:new Uint8Array(description),optimizeForLatency:true});
      }
      // Three groups cover reversals without accumulating an entire decoded film.
      if (this.groups.size>=3) {
        const old=this.groups.keys().next().value;
        this.groups.delete(old);
        for(let i=old;i<old+6;i++){
          this.cache.get(i)?.close();
          this.cache.delete(i);
        }
      }
      for(let i=group;i<end;i++) {
        this.reader.decode(new EncodedVideoChunk({
          type:i===group?'key':'delta',timestamp:Math.round(i*1e6/30),
          data:this.bytes.subarray(offsets[i],offsets[i+1])
        }));
      }
      this.timeout=setTimeout(()=>this.fallback(),1200);
      this.reader.flush().then(()=>{
        clearTimeout(this.timeout);
        if (!this.progressive || this.closed) return;
        this.groups.set(group,true);
        this.busy=false;
        this.wake();
      }).catch(()=>this.fallback());
    } catch { this.fallback(); }
  }

  // Return a decoded sample synchronously or signal via wake when it is ready.
  sample(n,direction) {
    if (this.progressive) {
      const group=n-n%6;
      const frame=this.cache.get(n);
      if (!frame) this.decode(group);
      else {
        this.decode(group);
        if (direction) this.decode(group+6*direction);
      }
      return frame;
    }
    const v=this.video;
    if (!v || v.readyState<2 || this.seeking!=null || v.seeking) return;
    if (n===this.available || (!n && !v.currentTime)) return v;
    this.seeking=n;
    this.watchProgress();
    try { v.currentTime=(n+.25)/30; }
    catch { this.failed=true;this.wake(); }
  }
}
