/* Each knot gives the amount of scroll needed to reach a camera pose.
   The final knot is frame 899. Interpolate the two crops for this layout.
   Using the inverse of the same table for seeking keeps the path reversible. */
function groveRoute(aspect, profiles, last=899) {
  if (!profiles) return {distance:f=>f, pose:d=>d};
  const tall=aspect<=1;
  const from=tall ? profiles.phone : profiles.squareWide;
  const to=tall ? profiles.tablet : profiles.wide;
  const t=Math.max(0,Math.min(1,tall ? (aspect-.46)/.34 : (aspect-1.1)/(16/9-1.1)));
  const knots=from.map((x,i)=>x+t*(to[i]-x));
  function distance(f) {
    if (f<=0 || f>=last) return f;
    const i=Math.floor(f);
    return knots[i]+(knots[i+1]-knots[i])*(f-i);
  }
  function pose(d) {
    if (d<=0 || d>=last) return d;
    let lo=0, hi=knots.length-1;
    while(lo+1<hi) {
      const i=(hi+lo)>>1;
      if(knots[i]<=d) lo=i;
      else hi=i;
    }
    return lo+(d-knots[lo])/(knots[hi]-knots[lo]);
  }
  return {distance,pose};
}

(() => {
  'use strict';
  const $ = sel => document.querySelector(sel);
  const links = [...document.querySelectorAll('nav a')];
  const chapters = [...document.querySelectorAll('#copy section')];
  const stops = [0, 218, 391, 632, 899];
  const last = stops.at(-1);
  // Movie indices are denser near the stops. The scroll scale, chapter
  // markers, captions and camera still share the original 0…899 clock.
  const times = window.groveFrames?.times || [];
  const base = stops.map(f=>times.indexOf(f));
  // Falling back to integer sample indices would put every join in the wrong place.
  const indexed = base.every(n=>n>=0) && typeof FrameTrack==='function';
  function indexAt(f,samples=times) {
    let lo=0, hi=samples.length-1;
    while (lo+1<hi) {
      const m=(lo+hi)>>1;
      if (samples[m]<=f) lo=m;
      else hi=m;
    }
    return f-samples[lo] < samples[hi]-f ? lo : hi;
  }
  const canvas = $('#view'), ctx = canvas.getContext('2d');
  const dialog = $('#details');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const portrait = matchMedia('(aspect-ratio <= 1/1)');
  const clamp = n => Math.min(1, Math.max(0, n));
  const smooth = n => {const t=clamp(n); return t*t*(3-2*t);};
  const stillMode = () => reduced.matches || !indexed;
  const makeRoute = () => groveRoute(innerWidth/innerHeight,stillMode() ? null : window.groveMotion,last);
  let route=makeRoute();
  const fraction = f => route.distance(f)/last;
  const segmentProgress = (f,i) => {
    const start=route.distance(stops[i]);
    return (route.distance(f)-start)/(route.distance(stops[i+1])-start);
  };
  const legAt = f => Math.min(3, stops.filter(n => n <= f).length - 1);
  function nearest(f) {
    const i=legAt(f);
    return segmentProgress(f,i)<.5 ? i : i+1;
  }
  const dist = () => Math.max(1, document.documentElement.scrollHeight - innerHeight);
  function frameAt() {
    const height=dist();
    const pose=route.pose(clamp(scrollY / height)*last);
    const whole=Math.round(pose);
    // A programmatic chapter landing may round by half a CSS pixel.
    // Between whole positions retain all the finer samples near a stop.
    if (stillMode() || Math.abs(scrollY-height*fraction(whole))<=.51) return whole;
    return times[indexAt(pose)];
  }
  let travelHeight = dist();
  let frame = 0, active = -1, painted = -1, pending = 0, waiting = null, direct = true;
  let stills = [], clips = [], requested = null;
  const streaming=location.protocol!=='file:';
  let mediaSuffix = '';
  const src = (i,ext) => 'public/grove/' + (i+1) + mediaSuffix + '.' + ext;
  const queue = () => { if (!pending) pending = requestAnimationFrame(render); };

  // Commit a frame and its caption together. Never clear a good frame to wait for media.
  function show(image, actual) {
    if (actual === painted) return;
    const w = image.displayWidth || image.videoWidth || image.naturalWidth;
    const h = image.displayHeight || image.videoHeight || image.naturalHeight;
    if (!w || !h) return;
    const width=portrait.matches ? 720 : 1600;
    if (canvas.width !== width || canvas.height !== 900) {
      canvas.width = width;
      canvas.height = 900;
    }
    ctx.drawImage(image, 0, 0, width, 900);
    canvas.dataset.quality='original';
    $('#opening').hidden=true;
    updateStory(actual);
  }

  // Keep the exact decoded image. A small edge correction offsets browser
  // scaling when stationary, without crossfading or replacing the frame.
  let detailTimer, targetChanged=0;
  function scheduleDetail() {
    clearTimeout(detailTimer);
    if (flight || canvas.classList.contains('resting')) return;
    if (stillMode() || requested!==null) canvas.classList.add('resting');
    else detailTimer=setTimeout(()=>{
      if (!flight && waiting===null && painted===frame)
        canvas.classList.add('resting');
    },Math.max(0,90-(performance.now()-targetChanged)));
  }
  function updateStory(actual) {
    canvas.classList.remove('resting');
    scheduleDetail();
    painted = actual;
    const leg=legAt(actual);
    $('nav').style.setProperty('--progress', (leg + segmentProgress(actual,leg))/4);
    $('#prev').disabled = actual===0;
    $('#next').disabled = actual===last;
    $('#hint').classList.toggle('restart',actual===last);
    const hint = actual===last ? 'Walk again' : actual===0 ? 'Scroll to explore' : 'Keep walking';
    if ($('#hint-text').textContent !== hint) $('#hint-text').textContent=hint;
    canvas.dataset.frame = actual;
    // Keep the opening fruit in a narrow crop until it splits. A function
    // of the painted pose keeps both directions and direct entry identical.
    const split = portrait.matches ? 44 : 52;
    const track = smooth(actual/split) * (1-smooth((actual-split-5)/110));
    canvas.style.setProperty('--focus', (50 + 50*track)+'%');
    $('.stage').style.setProperty('--reveal',smooth((actual-680)/130));

    const i = nearest(actual);
    if (active !== i) {
      active = i;
      $('.stage').dataset.chapter = i + 1;
      chapters.forEach((s,j) => {
        s.hidden = j !== i;
        if (j === i) links[j].setAttribute('aria-current','step');
        else links[j].removeAttribute('aria-current');
      });
      $('#number').textContent = '0'+(i+1);
      $('#announce').textContent = links[i].getAttribute('aria-label');
    }
    const offset=Math.abs(actual-stops[i]);
    const distance=i===0 || i===4 ? offset :
      Math.max(offset,Math.abs(route.distance(actual)-route.distance(stops[i])));
    const opacity = stillMode() ? 1 : clamp(((i === 4 ? 38 : i === 0 ? 56 : 78) - distance) / 30);
    $('#copy').style.opacity = opacity;
    $('#copy').inert = opacity < .45;
  }

  function warmPoster(i) {
    if (!stills[i]) {
      const img=stills[i]=new Image();
      img.onload=img.onerror=queue;
      img.fetchPriority='high';
      img.src=src(i,'webp');
    }
    return stills[i];
  }

  function poster(i) {
    const img=warmPoster(i);
    if (!img.complete) return;
    if (img.naturalWidth) return show(img,stops[i]);
    if (!stillMode()) {
      const leg=legAt(stops[i]);
      load(leg);
      if (!clips[leg].failed) {
        const movie=clips[leg].sample(base[i]-base[leg],0);
        if (movie) show(movie,stops[i]);
        return;
      }
    }
    // Preserve the last good picture and keep the story and CTA usable offline.
    if (painted!==stops[i]) updateStory(stops[i]);
  }

  function load(i,background=false,distant=false) {
    if (i<0 || i>=4 || stillMode()) return;
    const tracks=clips;
    const retry=!flight && !background && tracks[i]?.stalled && !tracks[i].retried;
    if (tracks[i] && !retry) {
      if (background || flight || !distant || tracks[i].ranges===false)
        tracks[i].resume(0,background);
      return;
    }
    const wake=()=>{
      if (clips!==tracks || tracks[i]!==clip) return;
      if (waiting!==null && legAt(waiting)===i && clip.progressive) {
        if(pending)cancelAnimationFrame(pending);
        render(performance.now());
      } else queue();
    };
    const url=src(i,'mp4');
    let clip=FrameTrack.opening;
    FrameTrack.opening=null;
    if (clip?.url===url) clip.wake=wake;
    else {
      clip?.close();
      clip=new FrameTrack(url,wake,background,distant);
    }
    clip.retried=!!retry;
    tracks[i]=clip;
  }

  function prepare(index) {
    const leg=legAt(times[index]), clip=clips[leg];
    const n=index-base[leg];
    if(clip?.progressive && !clip.failed) clip.decode(n-n%clip.span);
  }

  // Seek directly to a missing pose once input settles. Small adjustments
  // inside the same group reuse any packets already delivered.
  let seekTimer=0, seekTarget=null;
  function cancelSeek() {
    clearTimeout(seekTimer);
    seekTarget=null;
  }
  function seekOnPause() {
    if (flight || seekTarget===frame) return;
    const target=seekTarget=frame;
    seekTimer=setTimeout(()=>{
      if (flight || target!==frame || painted===frame) return;
      if (performance.now()-inputTime<48) {
        seekTarget=null;
        seekOnPause();
        return;
      }
      const dest=legAt(target), clip=clips[dest], n=indexAt(target)-base[dest];
      if (!clip || clip.failed) return;
      if (clip.ready(n)) {
        waiting=target;
        settle();
        queue();
      } else if (clip.progressive && clip.ranges) {
        fetchPosition(clip,n,0);
      } else if (clip.ranges===undefined) {
        seekTarget=null;
        seekOnPause();
      } else if (clip.video && clip.ranges) {
        waiting=target;
        settle();
        queue();
      }
    },55);
  }

  // Give original samples on this gesture priority over background transfers. If
  // input changes, only paint frames that are still on the way to the target.
  function fetchPosition(clip,n,groups) {
    if (!clip.progressive || !clip.ranges || clip.ready(n) || clip.closed) return;
    const offsets=clip.index.offsets;
    const first=n-n%clip.span;
    for (const range of [clip.priority,clip.finishing]) {
      if (range && range.group<=first && range.end>=offsets[n+1] &&
          (groups || offsets[first]-range.pos<131072)) return;
    }
    if (!groups) clip.cancelPriority();
    if (!clip.paused && offsets[first]<clip.received+65536 && performance.now()-clip.lastProgress<300) return;
    clip.pause();
    clip.prioritize(n,groups,speed).then(()=>{
      if (clip.closed) return;
      if (clips[legAt(frame)]===clip) clip.resume(450);
      queue();
    });
  }

  // Measure manual movement in the same units as the camera curve. While a
  // swipe is sustained, aim a request at the group due when its bytes arrive.
  // Predictions only affect downloads, never the pose drawn on the canvas.
  let speed=0, inputTime=0, lastDraw=0, inputPosition=0;
  function observeInput(now) {
    const position=clamp(scrollY/dist())*last;
    const dt=now-inputTime;
    const change=position-inputPosition;
    if (flight || requested!==null || !inputTime || dt>140 || change*speed<0) speed=0;
    else if (dt>=4) speed=.68*speed+.32*Math.max(-.35,Math.min(.35,change/dt));
    inputTime=now;
    inputPosition=position;
  }

  function supply(clip,leg,n,now) {
    if (!clip.progressive || !clip.ranges || clip.failed || clip.complete) return;
    const offsets=clip.index.offsets, span=clip.span, count=offsets.length-1;
    const group=n-n%span;
    const rate=FrameTrack.rate;
    const cost=(offsets[Math.min(count,group+span)]-offsets[group])/rate;
    const moving=now-inputTime<55;
    const loading=clip.priority;
    const overlap=moving && !clip.finishing && loading?.ahead===1 && loading.next &&
      (loading.end-loading.pos)/rate<85;
    if (!moving) {
      if (!clip.ready(n)) fetchPosition(clip,n,0);
      return;
    }
    if (loading && !overlap) {
      // Drop obsolete predictions on a reversal. Keep the active group if
      // the gesture is still headed toward it.
      const reversed=(loading.group-n)*speed<0 && loading.direction*speed<0 && Math.abs(loading.group-n)>span;
      const passed=loading.ahead>1 && loading.next && n-loading.next>span*2 && speed>0;
      if (!reversed && !passed) return;
      clip.cancelPriority();
    }
    // A continuous response has no extra network round trips. Don't trade
    // it for short requests when it is on track to deliver the next group.
    if (!clip.paused && now-clip.lastProgress<300 &&
        (offsets[group]-clip.received<Math.max(180000,rate*185) ||
         (now-clip.started<165 && n<60))) return;
    const origin=base[leg];
    const distance=route.distance(frame);
    const project=ms=>indexAt(route.pose(distance+speed*ms))-origin;
    // Bound a prediction by travel distance too. A flick can otherwise
    // request the bottle while the visitor is still looking at the tree.
    const step=Math.min(720,Math.max(70,cost+25)+(overlap?75:0),
      72/Math.max(.001,Math.abs(speed)));
    // When this group would arrive beyond a join, spend that request on
    // the incoming film. The outgoing film stays available for reversals.
    const expected=route.pose(Math.max(0,Math.min(last,distance+speed*step*.8)));
    const future=legAt(expected);
    if (speed && future!==leg && FrameTrack.canSeek) {
      const next=indexAt(expected)-base[future];
      load(future,false,true);
      const incoming=clips[future];
      if (!incoming.ready(next)) {
        if (!incoming.priority) fetchPosition(incoming,next,1);
        return;
      }
    }
    let aim=Math.min(count-1,Math.max(0,project(step*.86)));
    if (!speed || Math.abs(n-aim)<span/2) aim=n;
    const continuous=speed>=0 && project(step)-n<=span;
    if (continuous && !clip.ready(n) && !overlap) aim=n;
    if (overlap && aim-aim%span===loading.group) {
      aim=loading.group+(speed<0?-span:span);
      if (aim<0 || aim>=count) return;
    }
    if (aim===count-1 && speed>0 && !clip.ready(aim)) return fetchPosition(clip,aim,1);
    if (clip.ready(aim)) {
      if (!clip.ready(n)) aim=n;
      else {
        const d=speed<0 ? -1 : 1;
        aim=aim-aim%span+d*span;
        if (aim<0 || aim>=count || clip.ready(aim)) return;
      }
    }
    fetchPosition(clip,aim,continuous && !overlap ? 8 : 1);
  }

  let loadNotice=0;
  function buffering(pause) {
    if (!pause) {
      clearTimeout(loadNotice);
      loadNotice=0;
      $('.stage').classList.remove('waiting');
    } else if (!loadNotice) {
      loadNotice=setTimeout(()=>$('.stage').classList.add('waiting'),350);
    }
  }

  // Dampen in scroll distance. A fast camera turn needs more pixels of
  // input than a quiet section to cover the same number of video samples.
  let position=0, velocity=0, clock=0;
  function settle() {
    position=route.distance(painted);
    velocity=clock=0;
  }
  function followInput(now, direction) {
    if (!clock || direction*velocity<0) settle();
    const here=route.distance(painted), target=route.distance(frame);
    const dt=clock ? Math.max(1,Math.min(34,now-clock)) : 1000/60;
    clock=now;
    // Critically damped response. No snapping, overshoot or extra scroll distance.
    const tau=30;
    const dx=position-target;
    const decay=Math.exp(-dt/tau);
    const v=velocity+dx/tau;
    const next=target+(dx+v*dt)*decay;
    velocity=(velocity-v*dt/tau)*decay;
    // Keep fast gestures independent of the screen's refresh rate.
    const step=Math.max(0,Math.min(dt*1.1,(next-here)*direction,Math.abs(target-here)));
    position=here+direction*step;
    if (step>=dt*1.1) velocity=direction*1.1;
    // An interrupted flight can leave a fractional pose. Don't round back
    // across it for one draw when the next wheel gesture reverses direction.
    const pose=route.pose(position);
    const sample=times[indexAt(pose)];
    return (sample-painted)*direction<0 ? painted : sample;
  }

  function render(now) {
    pending=0;
    const height=dist();
    if (Math.abs(height-travelHeight)>travelHeight*.05 && !flight) {
      scrollTo(0,height*fraction(requested===null ? frame : stops[requested]));
    }
    travelHeight=height;
    const nextFrame=guidedFrame ?? frameAt();
    if (frame!==nextFrame) targetChanged=performance.now();
    frame=nextFrame;
    if (seekTarget!==null && (flight || frame!==seekTarget || painted===frame)) cancelSeek();
    if (stillMode()) {poster(nearest(frame));return;}
    const dest=legAt(frame);
    const local=indexAt(frame)-base[dest];
    const manual=!flight && requested===null && streaming;
    load(dest,false,manual && local>=6);
    const activeClip=clips[dest];
    const offset=frame-stops[dest];
    const lead=Math.min(local+36,base[dest+1]-base[dest]);
    // Start the neighboring stream when we have a contiguous lead. Reopen
    // preloads paused during a fast gesture as soon as the lead recovers.
    const buffered=activeClip.progressive ?
      activeClip.received>=activeClip.index.offsets[lead+1] : activeClip.ready(lead);
    if (activeClip.complete || buffered) {
      if (offset>32 || (activeClip.complete && !navigator.connection?.saveData)) load(dest+1,true);
      if (offset<80) load(dest-1,true);
    } else {
      for (const clip of clips) {
        if (clip && clip!==activeClip) {
          // Leave a running preload alone until the lead falls below two
          // groups. Using separate start/stop thresholds avoids churn.
          if (activeClip.progressive && activeClip.received>=
              activeClip.index.offsets[Math.min(local+12,lead)+1]) continue;
          const i=clips.indexOf(clip);
          if (manual && performance.now()-inputTime<55 && clip.priority && (i-dest)*speed>0 &&
              Math.abs(route.distance(stops[Math.max(i,dest)])-route.distance(frame))<Math.abs(speed)*700)
            continue;
          clip.cancelPriority();
          clip.pause();
        }
      }
      if (activeClip.progressive) {
        activeClip.wakeAt=activeClip.index.offsets[lead+1];
        if (manual) supply(activeClip,dest,local,performance.now());
      }
    }
    // The animation may still be waiting for an earlier sample when the
    // destination arrives. Wake for either one, including on a reversal.
    if (activeClip.progressive) activeClip.targetEnd=activeClip.index.offsets[local+1];
    if (!flight && streaming && requested===null && !activeClip.failed &&
        !activeClip.ready(local)) seekOnPause();
    // At rest prepare the first group in each possible direction, including
    // on a cold entry via a chapter URL. Don't put a decoder start on click.
    const stop=stops.indexOf(frame);
    if(stop>=0 && !flight) {
      for (const j of [stop-1,stop]) {
        const c=clips[j];
        if(!c?.progressive || c.failed) continue;
        const n=j===stop ? 0 : base[stop]-base[j]-1;
        c.decode(n-n%6,n);
      }
    }

    // Stills are only for entry, explicit instant jumps or unavailable movies.
    // Never insert a poster on the way through a chapter boundary.
    if (direct || painted<0) {
      direct=false;
      waiting=null;
      buffering(false);
      if (stops.includes(frame)) {
        poster(nearest(frame));
        if (painted!==frame) direct=true;
        return;
      }
    }
    if (painted===frame) {
      // Reversing to the current picture can cancel a pending decode
      // without another draw to restore detail.
      if (waiting!==null) scheduleDetail();
      waiting=null;
      settle();
      buffering(false);
      return;
    }
    // Use the full-size landing still when a chapter button arrives
    // before the next film. Manual travel always uses the original MP4.
    if (!flight && requested===stop && stop>=0 && streaming && !activeClip.ready(local)) {
      waiting=null;
      cancelSeek();
      buffering(false);
      poster(stop);
      return;
    }
    const direction=Math.sign(frame-painted);
    // Keep an outstanding request while it still lies between here and the
    // target. A reversal invalidates it immediately. Never queue stale gestures.
    if (direction && (waiting===null || (waiting-painted)*direction<=0 || (frame-waiting)*direction<0)) {
      if (flight || painted<0 || (requested!==null && stops[requested]===frame)) {
        settle();
        waiting=frame;
      } else {
        waiting=followInput(now,direction);
        if (waiting===painted) {waiting=null;queue();return;}
      }
    }
    let leg=legAt(waiting);
    if (leg!==dest && manual && !clips[leg]?.ready(indexAt(waiting)-base[leg])) {
      waiting=frame;
      leg=dest;
    }
    if (!clips[leg]) load(leg,leg!==dest);
    // With limited bandwidth, spread a newly available group over several
    // paints. Only use real samples on the path from the display to the
    // requested pose. A reversal or an exact stop bypasses this pacing.
    const runway=local+direction*activeClip.span;
    if (manual && activeClip.progressive && !activeClip.failed && performance.now()-inputTime<55 &&
        (!activeClip.ready(local) || ((activeClip.priority || activeClip.paused) &&
          runway>=0 && runway<=base[dest+1]-base[dest] && !activeClip.ready(runway)))) {
      const from=indexAt(painted), to=base[dest]+local;
      // Near a join, even a short scroll covers many closely spaced
      // samples. Limit catch-up in scroll distance rather than frame count.
      const edge=indexAt(route.pose(route.distance(frame)-direction*90));
      let k=direction>0 ? Math.max(from+1,edge) : Math.min(from-1,edge);
      for (; (to-k)*direction>=0; k+=direction) {
        const j=legAt(times[k]), track=clips[j], localK=k-base[j];
        if (!track?.progressive || !track.ready(localK)) continue;
        const offsets=track.index.offsets, first=localK-localK%track.span;
        const size=offsets[Math.min(first+track.span,offsets.length-1)]-offsets[first];
        // Drain more quickly when another group is buffered or input has
        // raced ahead. Never impose the network cadence on a warm film.
        const late=Math.abs(route.distance(frame)-route.distance(times[k]))>33;
        const more=localK+direction*track.span;
        const queued=more>=0 && more<offsets.length-1 && track.ready(more);
        const interval=Math.min(late || queued ? 32 : 132,Math.max(16,size/FrameTrack.rate/track.span));
        if (performance.now()-lastDraw<interval-3) {waiting=null;queue();return;}
        waiting=times[k];
        leg=j;
        break;
      }
    }
    if (!flight && !activeClip.failed && !clips[leg].ready(indexAt(waiting)-base[leg]) &&
        (clips[leg].failed || activeClip.ready(local))) {
      waiting=frame;
      leg=dest;
    }
    const clip=clips[leg];
    if (clip.failed) {
      waiting=null;
      buffering(false);
      poster(nearest(frame));
      return;
    }
    const index=indexAt(waiting);
    // A quick native scroll can also skip whole groups of subframes.
    // Look ahead at the current stride without changing the displayed pose.
    const ahead=!flight && painted>=0 ?
      indexAt(route.pose(2*route.distance(waiting)-route.distance(painted))) : index;
    const skip=Math.abs(ahead-index)>6;
    const n=index-base[leg];
    const image=clip.sample(n,flight || skip ? 0 : direction);
    if (!image) {
      if (flight && clip.progressive && !clip.ready(n) && !clip.priority) {
        // A guided move started midway through an unbuffered chapter.
        fetchPosition(clip,n,direction<0 ? 1 : 4);
      }
      buffering(true);
      return;
    }
    if(skip) prepare(ahead);
    buffering(false);
    show(image,waiting);
    lastDraw=performance.now();
    waiting=null;
    if (painted!==frame) queue();
    else {settle();cancelSeek();}
    // Warm the next six samples before crossing a file boundary. Keep the
    // outgoing group for a short reversal, then free its decoded surfaces.
    clips.forEach((c,j)=>{
      if(j===leg || !c.progressive || c.failed || c.busy) return;
      const gap=Math.max(stops[j]-painted,painted-stops[j+1]);
      if(gap>24 && c.cache.size) c.releaseFrames();
      if(gap<=18 && j===leg+direction) {
        const n=direction>0?0:base[j+1]-base[j]-1;
        c.decode(n-n%6);
      }
    });
  }

  function reset() {
    cancelSeek();
    clearTimeout(detailTimer);
    for (const clip of clips) clip?.close();
    clips=[];
    route=makeRoute();
    waiting=null;
    buffering(false);
    painted=-1;
    settle();
    direct=true;
    speed=inputTime=lastDraw=0;
    mediaSuffix=portrait.matches?'-p':'';
    stills=[];
    queue();
  }

  // Only explicit navigation animates the page. A wheel, touch or keyboard input immediately takes over.
  let flight = 0, guidedFrame=null;
  function cancelFlight(event) {
    if (!flight) return;
    cancelAnimationFrame(flight);
    flight = 0;
    guidedFrame=waiting=null;
    if (event && location.hash) history.replaceState(null,'',location.pathname+location.search);
    settle();
    scheduleDetail();
    queue();
  }
  for(const name of ['wheel','touchstart','pointerdown','keydown']) {
    addEventListener(name,cancelFlight,{passive:true});
  }
  function go(i,record=true,instant=true) {
    cancelFlight();
    if (i<0 || i>=links.length) return;
    if (dialog.open) dialog.close();
    if (record && location.hash!==links[i].hash) history.pushState(null,'',links[i].hash);
    settle();
    direct=instant;
    requested=i;
    scrollTo({top:dist()*fraction(stops[i]),behavior:'instant'});
    queue();
  }
  function followHash() {
    const i=links.findIndex(a=>a.hash===location.hash);
    go(i<0?0:i,false);
  }
  // Integrate smoothstep velocity. Both acceleration and velocity match
  // at the joins with the cruise and the stationary endpoints.
  function travelFraction(t,ramp) {
    const edge=Math.min(t,1-t);
    const x=edge/ramp;
    const area=edge<ramp ? ramp*x*x*x*(1-.5*x) : edge-ramp/2;
    const travelled=area/(1-ramp);
    return t<.5 ? travelled : 1-travelled;
  }

  function travelTo(i) {
    if (i<0 || i>=links.length) return;
    if (dialog.open) dialog.close();
    if(stillMode() || painted<0) return go(i);
    const f=painted,target=stops[i];
    if(f===target) return go(i);
    cancelFlight();
    const course=route;
    cancelSeek();
    const needsPoster=streaming && !clips[legAt(target)]?.ready(indexAt(target)-base[legAt(target)]);
    const start=course.distance(f), delta=course.distance(target)-start;
    // All four adjacent walks use the same pace, regardless of the control.
    // Only long shortcuts accelerate, continuously instead of in speed tiers.
    const rate=48 + 38*smooth((Math.abs(delta)-460)/(last-460));
    const cruise=Math.max(260,Math.abs(delta)*1000/rate);
    const ease=Math.min(660,cruise*.43);
    const duration=cruise+ease;
    const poseAt=ms=>course.pose(start+delta*travelFraction(clamp(ms/duration),ease/duration));
    requested=null;
    direct=false;
    waiting=null;
    guidedFrame=f;
    let elapsed=0,previous=performance.now(),interval=1000/60,first=true;
    const advance=now=>{
      // Pause guided navigation when a slow connection has not delivered the
      // next frames. Otherwise the view would jump ahead when loading finishes.
      if (clips[legAt(guidedFrame)]?.failed) return go(i);
      // HTML video completes an asynchronous seek per sample. Present the
      // result before deciding whether the clock can advance, so the next
      // seek can start on this very refresh.
      if (waiting!==null && clips[legAt(waiting)]?.video) {
        if(pending)cancelAnimationFrame(pending);
        render(now);
      }
      const step=Math.max(0,Math.min(45,now-previous));
      if (!first && step>5 && step<40) interval=step;
      if (waiting===null) elapsed+=first ? Math.round(step*60/1000)*1000/60 : step;
      first=false;
      previous=now;
      const pose=poseAt(elapsed);
      if (needsPoster && elapsed>=duration*.55 && !stills[i]) warmPoster(i);
      guidedFrame=times[indexAt(pose)];
      // Scroll coordinates are integer pixels. Drive the canvas from the
      // continuous curve even when two consecutive poses round to one pixel.
      scrollTo(0,dist()*fraction(pose));
      if (guidedFrame===target) {
        go(i,true,false);
      } else {
        flight=requestAnimationFrame(advance);
      }
      if(pending)cancelAnimationFrame(pending);
      render(now);
      if (!flight || waiting!==null) return;
      // A long leap can cross more than a group of six in one refresh
      // near an intermediate chapter. Decode the group we'll actually use.
      prepare(indexAt(poseAt(elapsed+interval)));
    };
    flight=requestAnimationFrame(advance);
  }
  function step(direction) {
    const f=painted<0 ? frameAt() : painted;
    const i=direction>0?stops.findIndex(s=>s>f):stops.findLastIndex(s=>s<f);
    travelTo(i);
  }
  document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',e=>{
    if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey) return;
    const i=links.findIndex(l=>l.hash===a.hash);
    if (i>=0) {e.preventDefault();travelTo(i);}
  }));
  $('#prev').onclick=()=>step(-1);
  $('#next').onclick=()=>step(1);
  $('#hint').onclick=()=>painted===last?travelTo(0):step(1);
  for(const name of ['notes','credits']){
    $('#'+name).onclick=()=>{
      $('#notes-page').hidden=name!=='notes';
      $('#credits-page').hidden=name!=='credits';
      dialog.setAttribute('aria-labelledby',name==='notes'?'dialog-title':'credits-title');
      dialog.showModal();
      dialog.scrollTop=0;
    };
  }
  dialog.addEventListener('click',e=>{
    const r=dialog.getBoundingClientRect();
    if(e.target===dialog && (e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))dialog.close();
  });
  addEventListener('keydown',e=>{
    if(dialog.open||e.altKey||e.metaKey||e.ctrlKey) return;
    if(['ArrowRight','ArrowLeft','Home','End'].includes(e.key)) {
      e.preventDefault();
      if(e.key==='Home') go(0);
      else if(e.key==='End') go(4);
      else step(e.key==='ArrowRight'?1:-1);
    }
  });
  history.scrollRestoration='manual';
  addEventListener('popstate',followHash);
  addEventListener('scroll',()=>{
    observeInput(performance.now());
    if(!flight && requested!==null && dist()===travelHeight && frameAt()!==stops[requested]) {
      requested=null;
      if(location.hash)history.replaceState(null,'',location.pathname+location.search);
    }
    queue();
  },{passive:true});
  let layoutWidth=innerWidth;
  addEventListener('resize',()=>{
    // Hiding mobile browser controls changes viewport height mid-gesture.
    // Keep the existing route and scroll target during those small changes.
    if (innerWidth===layoutWidth && Math.abs(dist()-travelHeight)<travelHeight*.02 &&
        portrait.matches===(mediaSuffix==='-p')) return;
    layoutWidth=innerWidth;
    const keep=requested===null ? frame : stops[requested];
    route=makeRoute();
    if (!flight) {
      settle();
      scrollTo(0,dist()*fraction(keep));
    }
    queue();
  });
  portrait.addEventListener('change',reset);
  reduced.addEventListener('change',()=>{
    const f=painted<0 ? frame : painted;
    cancelFlight();
    reset();
    frame=Math.round(f);
    scrollTo(0,dist()*fraction(frame));
  });
  reset();
  followHash();
})();
