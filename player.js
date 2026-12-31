/* The original MP4 files use groups of six I/P samples in presentation
   order. Each group can be decoded independently from its keyframe. */
class FrameTrack {
  constructor(url, wake, background=false) {
    this.url = url;
    this.wake = wake;
    this.controller = new AbortController();
    this.cache = new Map();
    this.groups = new Map();
    const file=url.split('/').pop();
    this.index = window.groveFrames?.[file];
    this.span = 6;
    this.reader = null;
    this.received = 0;
    this.fetchedThrough = new Map();
    this.progressive = !!(this.index && window.VideoDecoder && window.EncodedVideoChunk);
    if (location.protocol === 'file:') this.useVideo(url);
    else this.download(background);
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

  // A distant seek can use the connection first. Resume the sequential
  // stream at its next byte, including any partial packet in the buffer.
  pause() {
    clearTimeout(this.resumeTimer);
    this.resumeTimer=0;
    if (!this.progressive || !this.ranges || this.complete || this.closed ||
        this.paused || !this.bytes || this.bytes.length-this.received<49152) return;
    this.paused=true;
    clearTimeout(this.stall);
    this.transfer.abort();
  }

  resume(delay=0) {
    if (!this.paused || this.closed || this.resumeTimer || this.priority) return;
    if (!delay) return this.download();
    // Let consecutive seeks share the same pause instead of restarting
    // a large transfer between individual wheel events.
    this.resumeTimer=setTimeout(()=>{
      this.resumeTimer=0;
      this.resume();
    },delay);
  }

  async download(background=false) {
    this.paused=false;
    const transfer=this.transfer=new AbortController();
    const {signal}=transfer;
    this.lastProgress=performance.now();
    try {
      this.watchProgress();
      const priority=background?'low':'auto';
      const resume=this.received;
      const headers=resume ? {Range:'bytes='+resume+'-'} : {};
      const response = await fetch(this.url, {signal,priority,headers});
      if (signal.aborted) return;
      if (!response.ok) throw new Error('Film missing');
      if (resume && response.status===206 &&
          !response.headers.get('content-range')?.startsWith('bytes '+resume+'-'))
        throw new Error('Incorrect resume offset');
      if (resume && response.status===200) this.received=0;
      this.ranges = response.status===206 || (!resume && response.headers.get('accept-ranges') === 'bytes');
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
      // A seek can precede the response headers on a cold chapter. As soon
      // as range support is known, let it bypass the sequential download.
      if (this.ranges && (this.waitUntil>this.received || this.targetEnd>this.received)) this.wake();
      while (!this.closed) {
        const {done, value} = await reader.read();
        if (signal.aborted) return;
        if (done) break;
        if (this.closed || this.video) return;
        this.watchProgress();
        // The last MP4 packet can precede container metadata.
        const n = Math.min(value.length,this.bytes.length-this.received);
        this.bytes.set(value.subarray(0,n),this.received);
        this.received += n;
        this.lastProgress=performance.now();
        const reachedTarget=this.targetEnd>this.received-n && this.received>=this.targetEnd;
        if (reachedTarget || (this.waitUntil && this.received >= this.waitUntil)) {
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
      if (!this.closed && !signal.aborted) {this.failed=true;this.close();this.wake();}
    }
  }

  // Store the first missing sample of each independently fetched group.
  // This lets small forward steps reuse the same keyframe.
  cancelPriority() {
    this.priority?.controller.abort();
    this.priority=null;
  }

  async prioritize(n, ahead=0) {
    if (!this.progressive || !this.bytes || this.closed) return;
    const group=n-n%this.span;
    const offsets=this.index.offsets;
    let through=n+1;
    if (ahead) {
      through=Math.min(group+ahead*this.span,offsets.length-1);
      // Stop before a previously visited group. Reversals reuse its bytes.
      for (let k=group+this.span;k<through;k+=this.span)
        if (this.fetchedThrough.has(k)) {through=k;break;}
    }
    const end=offsets[through];
    if (this.fetchedThrough.get(group)>=through) return true;
    if (end<=this.received) {
      this.fetchedThrough.set(group,through);
      return true;
    }
    // Adjacent stops often share a keyframe. Fetch only the missing tail.
    const start=Math.max(this.received,offsets[this.fetchedThrough.get(group) ?? group]);
    const pending=this.priority;
    if (pending) {
      const covered=pending.group<=group && pending.end>=end;
      const arriving=pending.pos>=start && performance.now()-pending.progress<350;
      if (ahead || (covered && (!pending.ahead || arriving))) return;
    }
    this.cancelPriority();
    const arriving=performance.now()-this.lastProgress<300;
    if (!this.ranges || (arriving && offsets[group]<this.received+65536)) return;
    const controller=new AbortController();
    const request=this.priority={controller,group,end,ahead,start,pos:start,progress:performance.now()};
    const {signal}=controller;
    // A large group can take several seconds on a constrained connection.
    const deadline=Math.min(15000,Math.max(5000,1500+(end-start)/52));
    const timeout=setTimeout(()=>{
      if (this.priority?.controller===controller) {
        if (!ahead) this.ranges=false;
        controller.abort();
      }
    },deadline);
    try {
      const response=await fetch(this.url,{
        headers:{Range:'bytes='+start+'-'+(end-1)}, priority:'high', signal
      });
      if (signal.aborted || this.closed) return;
      if (response.status!==206 ||
          !response.headers.get('content-range')?.startsWith('bytes '+start+'-'+(end-1)+'/')) {
        this.ranges=false;
        controller.abort();
        return;
      }
      const reader=response.body.getReader();
      let pos=start, next=this.fetchedThrough.get(group) ?? group;
      while (pos<end) {
        const {done,value}=await reader.read();
        if (done || signal.aborted || this.closed || !this.progressive || pos+value.length>end) return;
        this.bytes.set(value,pos);
        pos+=value.length;
        request.pos=pos;
        request.progress=performance.now();
        const before=next;
        while (next<through && offsets[next+1]<=pos) {
          const first=next-next%this.span;
          this.fetchedThrough.set(first,++next);
        }
        if (next!==before && next<through) this.wake();
      }
      if (!this.paused && this.received<this.bytes.length) this.watchProgress();
      return true;
    } catch {
      // The original stream remains authoritative if a range fails.
      if (!signal.aborted && !ahead) this.ranges=false;
    } finally {
      clearTimeout(timeout);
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
    clearTimeout(this.resumeTimer);
    this.transfer?.abort();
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
    // Let native browsers start at the first playable frame too. The
    // element owns the stream on a range host, so follow its buffer.
    const coverage=()=>{
      if (this.closed || this.complete || !v.buffered.length || !v.duration) return;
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
    return this.cache.has(n) || this.fetchedThrough.get(group)>n || offsets[n+1]<=this.received;
  }

  decode(group, wanted) {
    const {offsets,codec,description}=this.index;
    const fullEnd=Math.min(group+this.span,offsets.length-1);
    // At rest a range may end inside the group. All frames are I/P, so
    // the decoder never needs a later sample to reconstruct this one.
    let end=offsets[fullEnd]<=this.received ? fullEnd : this.fetchedThrough.get(group) ?? group;
    if (group>=0 && group<fullEnd && end<fullEnd) {
      // Draw the requested sample as soon as its final byte arrives.
      if (wanted!==undefined) {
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
  sample(n,direction) {
    if (this.progressive) {
      const group=n-n%this.span;
      const frame=this.cache.get(n);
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
