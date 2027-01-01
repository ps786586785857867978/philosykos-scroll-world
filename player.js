/* The original MP4 files use groups of six I/P samples in presentation
   order. Each group can be decoded independently from its keyframe. */
class FrameTrack {
  // Estimate the cost of the next GOP from completed transfers. The rate
  // is shared across clips because they all come from the same origin.
  static rate = 2200; // bytes/ms until we measure the current connection
  static canSeek = false;
  static measure(bytes,ms) {
    if (ms<40 || bytes<32768) return;
    const rate=Math.min(30000,bytes/ms);
    FrameTrack.rate=FrameTrack.measured ? .65*FrameTrack.rate+.35*rate : rate;
    FrameTrack.measured=true;
  }

  constructor(url, wake, background=false, distant=false) {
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
    if (location.protocol === 'file:') return this.useVideo(url);
    if (FrameTrack.canSeek && this.progressive) {
      // The films share a host. Don't wait for a fresh set of headers to
      // seek if a later chapter's sequential request is slow to start.
      this.bytes=new Uint8Array(this.index.offsets.at(-1));
      this.ranges=true;
      this.paused=distant;
      this.lastProgress=-Infinity;
    }
    if (!this.paused) this.download(background);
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

  resume(delay=0,background=false) {
    if (!this.paused || this.closed || this.resumeTimer || this.priority || this.finishing) return;
    if (!delay) return this.download(background);
    // Let consecutive seeks share the same pause instead of restarting
    // a large transfer between individual wheel events.
    this.resumeTimer=setTimeout(()=>{
      this.resumeTimer=0;
      this.resume(0,background);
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
      // Some hosts advertise byte ranges but reply with the complete film.
      // Keep using that stream after a rejected seek.
      this.ranges = this.ranges!==false && (!resume || response.status===206) &&
        (response.status===206 || response.headers.get('accept-ranges')==='bytes');
      if (this.ranges) FrameTrack.canSeek=true;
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
      this.lastProgress=this.started=performance.now();
      let sampleStart=this.started, sampleOffset=this.received;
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
        if (this.lastProgress-sampleStart>=145) {
          FrameTrack.measure(this.received-sampleOffset,this.lastProgress-sampleStart);
          sampleStart=this.lastProgress;
          sampleOffset=this.received;
        }
        const reachedTarget=this.targetEnd>this.received-n && this.received>=this.targetEnd;
        if (reachedTarget || this.received>=this.wakeAt ||
            (this.waitUntil && this.received >= this.waitUntil)) {
          this.wakeAt=Infinity;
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
    this.finishing?.controller.abort();
    this.finishing=this.priority=null;
  }

  async prioritize(n,ahead=0,direction=0) {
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
    const started=performance.now();
    if (!this.ranges) return;
    if (this.priority) {
      // Start the next request while the last few packets are in transit.
      // Keep at most one such overlap and never fetch the same bytes twice.
      if (this.finishing || !ahead || this.priority.ahead!==1 ||
          (start<this.priority.end && end>offsets[this.priority.group])) return;
      this.finishing=this.priority;
    }
    const controller=new AbortController();
    const request=this.priority={controller,group,end,ahead,direction,pos:start};
    const {signal}=controller;
    // A large group can take several seconds on a constrained connection.
    const deadline=Math.min(15000,Math.max(5000,1500+(end-start)/52));
    const timeout=setTimeout(()=>{
      if (this.priority===request || this.finishing===request) {
        if (!ahead) this.ranges=false;
        controller.abort();
      }
    },deadline);
    // A cold CDN connection can stop producing data for seconds. Allow a
    // single early retry for a silent request, never restart a flowing one.
    let idle;
    const watch=()=>{
      clearTimeout(idle);
      if (this.retriedRange===group) return;
      idle=setTimeout(()=>{
        this.retriedRange=group;
        controller.abort();
      },1450);
    };
    try {
      watch();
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
        watch();
        this.bytes.set(value,pos);
        pos+=value.length;
        request.pos=pos;
        const before=next;
        while (next<through && offsets[next+1]<=pos) {
          const first=next-next%this.span;
          this.fetchedThrough.set(first,++next);
        }
        if (next!==before && next<through) {
          request.next=next;
          this.wake();
        }
      }
      FrameTrack.measure(end-start,performance.now()-started);
      if (!this.paused && this.received<this.bytes.length) this.watchProgress();
      return true;
    } catch {
      // The original stream remains authoritative if a range fails.
      if (!signal.aborted && !ahead) this.ranges=false;
    } finally {
      clearTimeout(idle);
      clearTimeout(timeout);
      if (this.priority===request) this.priority=null;
      if (this.finishing===request) this.finishing=null;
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
      } else {
        this.waitUntil=offsets[fullEnd];
        return;
      }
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
            if (this.wanted===n) {
              this.wanted=null;
              this.wake();
            }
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
      this.wanted=frame ? null : n;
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

// Start the first transfer as soon as the packet index is available. The
// page adopts this same stream, including bytes received before first paint.
if (window.groveFrames && window.VideoDecoder && window.EncodedVideoChunk &&
    location.protocol!=='file:' && !location.hash &&
    !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const suffix=matchMedia('(aspect-ratio <= 1/1)').matches ? '-p' : '';
  FrameTrack.opening=new FrameTrack('public/grove/1'+suffix+'.mp4',()=>{},true);
}
