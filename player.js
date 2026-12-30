/* Each movie starts on an IDR and contains only I/P frames in presentation order.
   The packet indexes let the browser decode groups independently, six samples
   for originals and 24 for the temporary, smaller copies. */
class FrameTrack {
  constructor(url, wake, defer=false, background=false) {
    this.url = url;
    this.wake = wake;
    this.controller = new AbortController();
    this.cache = new Map();
    this.groups = new Map();
    const file=url.split('/').pop();
    this.index = window.groveFrames?.[file] || window.grovePreviews?.[file];
    this.span = this.index?.group || 6;
    this.preview = !!window.grovePreviews?.[file];
    this.reader = null;
    this.received = 0;
    this.fetchedThrough = new Map();
    this.progressive = !!(this.index && window.VideoDecoder && window.EncodedVideoChunk);
    if (location.protocol === 'file:') this.useVideo(url);
    else if (defer) {
      // Allow exact holds while the motion tracks take priority. Allocate
      // the original buffer only on the first range or full download.
      this.deferred=true;
      this.ranges=true;
    } else this.download(background);
  }

  get closed() { return this.controller.signal.aborted; }

  // A stalled connection is not a fetch error. Stop waiting if the request
  // stops making progress, so a chapter link can still reach its poster.
  watchProgress() {
    clearTimeout(this.stall);
    this.stall = setTimeout(()=>{
      if (this.closed) return;
      this.stalled=true;
      this.failed=true;
      this.close();
      this.wake();
    }, 8500);
  }

  async download(background=false) {
    this.deferred=false;
    this.lastProgress=performance.now();
    try {
      this.watchProgress();
      const priority=this.preview ? (background?'auto':'high') : 'low';
      const response = await fetch(this.url, {signal:this.controller.signal, priority});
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
        this.complete=true;
        this.wake();
        return;
      }
      const reader = response.body.getReader();
      this.bytes ??= new Uint8Array(this.index.offsets.at(-1));
      while (!this.closed) {
        const {done, value} = await reader.read();
        if (done) break;
        if (this.closed || this.video) return;
        this.watchProgress();
        // The last MP4 packet can precede container metadata.
        const n = Math.min(value.length,this.bytes.length-this.received);
        this.bytes.set(value.subarray(0,n),this.received);
        this.received += n;
        this.lastProgress=performance.now();
        // Start the following request before the last bytes arrive so network
        // round trips do not add a pause at every file boundary.
        if (this.preview && !this.nearlyDone && this.received>=this.bytes.length*.75) {
          this.nearlyDone=true;
          this.wake();
        }
        if (this.waitUntil && this.received >= this.waitUntil) {
          this.waitUntil = 0;
          this.wake();
        }
        if (this.priority && this.received>=this.priority.end) this.cancelPriority();
      }
      clearTimeout(this.stall);
      if (this.closed || this.video) return;
      if (this.received!==this.bytes.length) throw new Error('Film truncated');
      this.complete=true;
      if (!this.progressive) this.playFromBlob();
      this.wake();
    } catch (e) {
      if (!this.closed) {this.failed=true;this.close();this.wake();}
    }
  }

  // The main stream fills the file in order. A scrub that outruns it
  // needs only the samples from the independent IDR through the target.
  // One extra request per track at most. Keep sequential playback intact
  // when the server ignores ranges or the exact bytes are already near.
  cancelPriority() {
    this.priority?.controller.abort();
    this.priority=null;
  }

  async prioritize(n) {
    if (this.deferred && !this.closed) {
      if (!this.progressive) { this.download(); return; }
      this.bytes ??= new Uint8Array(this.index.offsets.at(-1));
    }
    if (!this.progressive || !this.bytes || this.closed) return;
    const group=n-n%this.span;
    const offsets=this.index.offsets;
    const through=this.preview ? Math.min(group+this.span,offsets.length-1) : n+1;
    const start=offsets[group], end=offsets[through];
    if (this.priority?.group===group) return;
    this.cancelPriority();
    if (this.fetchedThrough.get(group)>=through) return true;
    if (end<=this.received) {
      this.fetchedThrough.set(group,through);
      return true;
    }
    const arriving=performance.now()-this.lastProgress<300;
    if (!this.ranges || (!this.deferred && arriving && start<this.received+65536)) return;
    const controller=new AbortController();
    this.priority={controller,group,end};
    const {signal}=controller;
    // Give a larger original frame time to arrive alongside a preview on
    // a 1 Mbps connection. A new scroll target still cancels it immediately.
    const deadline=this.preview ? 5000 : Math.min(15000,Math.max(5000,1500+(end-start)/52));
    const timeout=setTimeout(()=>{
      if (this.priority?.controller===controller) {
        this.ranges=false;
        controller.abort();
      }
    },deadline);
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
      this.fetchedThrough.set(group,through);
      if (!this.deferred && this.received<this.bytes.length) this.watchProgress();
      return true;
    } catch {
      // The original stream remains authoritative if a range fails.
      if (!signal.aborted) this.ranges=false;
    } finally {
      clearTimeout(timeout);
      if(this.priority?.controller===controller) this.priority=null;
      if (this.deferred && !this.closed && (!this.ranges ||
          (!signal.aborted && !(this.fetchedThrough.get(group)>=through)))) this.download();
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
    this.deferred=false;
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
    // Let native browsers start at the first playable frame too. The
    // element owns the stream on a range host, so follow its buffer.
    const coverage=()=>{
      if (this.closed || !this.preview || this.complete || !v.buffered.length || !v.duration) return;
      const end=v.buffered.end(v.buffered.length-1);
      if (end>=v.duration-.05) this.complete=true;
      if (end>=v.duration*.75 && !this.nearlyDone) {
        this.nearlyDone=true;
        this.wake();
      } else if (this.complete) this.wake();
    };
    v.addEventListener('loadeddata',()=>{clearTimeout(this.stall);coverage();this.wake();});
    v.addEventListener('progress',()=>{
      coverage();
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

  ready(n) {
    if (this.failed || this.closed) return false;
    if (!this.progressive) {
      const v=this.video, t=(n+.25)/30;
      if (!v || v.readyState<2) return false;
      for (let i=0;i<v.buffered.length;i++)
        if (v.buffered.start(i)<=t && t<=v.buffered.end(i)) return true;
      return false;
    }
    const group=n-n%this.span, offsets=this.index.offsets;
    return this.cache.has(n) || this.fetchedThrough.get(group)>n ||
      offsets[this.preview ? n+1 : Math.min(group+this.span,offsets.length-1)]<=this.received;
  }

  decode(group, wanted) {
    const {offsets,codec,description}=this.index;
    const fullEnd=Math.min(group+this.span,offsets.length-1);
    // At rest a range may end inside the group. All frames are I/P, so
    // the decoder never needs a later sample to reconstruct this one.
    let end=offsets[fullEnd]<=this.received ? fullEnd : this.fetchedThrough.get(group) ?? group;
    if (group>=0 && group<fullEnd && end<fullEnd) {
      // Motion clips have long groups. Draw the requested sample as soon
      // as it arrives instead of waiting for up to 23 later samples.
      if (this.preview && wanted!==undefined) {
        if (offsets[wanted+1]>this.received) this.waitUntil=offsets[wanted+1];
        else while (end<fullEnd && offsets[end+1]<=this.received) end++;
      } else this.waitUntil=offsets[fullEnd];
    }
    if (group<0 || group>=end || this.busy) return;
    if (this.groups.get(group)>=end) {
      // Protect the most recently used group when changing direction.
      this.groups.delete(group);
      this.groups.set(group,end);
      return;
    }
    this.groups.delete(group);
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
        for(let i=old;i<old+this.span;i++){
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
        this.groups.set(group,end);
        this.busy=false;
        this.wake();
      }).catch(()=>this.fallback());
    } catch { this.fallback(); }
  }

  // Return a decoded sample synchronously or signal via wake when it is ready.
  sample(n,direction,allowRange=true) {
    if (this.progressive) {
      const group=n-n%this.span;
      const frame=this.cache.get(n);
      // Entering a chapter from its far end should not require waiting
      // for the whole preview. Read one group at a time during reversal.
      if (allowRange && this.preview && !this.index.poses && this.ranges && !this.priority) {
        const next=frame && direction<0 ? group-this.span : group;
        if (next>=0 && this.index.offsets[next]>this.received+160000 && !this.ready(next))
          this.prioritize(next).then(ready=>{if(ready && !this.closed)this.wake();});
      }
      if (!frame) this.decode(group,n);
      else {
        this.decode(group);
        if (direction) this.decode(group+this.span*direction);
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
