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
  let previews=[], showingPreview=false, motionReady=false, motionStart=0, limited=false;
  let scrub=null, gestureTime=0, gestureStart=0;
  const streaming=location.protocol!=='file:' && !!window.grovePreviews;
  // If even the small page resources arrived late, give a cold visit the
  // shortest path to every scene before requesting individual chapters.
  const slowStart=streaming && performance.now()>1200 && !!window.VideoDecoder && !!window.EncodedVideoChunk;
  let mediaSuffix = '';
  const src = (i,ext) => 'public/grove/' + (i+1) + mediaSuffix + '.' + ext;
  const queue = () => { if (!pending) pending = requestAnimationFrame(render); };

  // Commit a frame and its caption together. Never clear a good frame to wait for media.
  function show(image, actual, temporary=false) {
    if (actual === painted && (!showingPreview || temporary)) return;
    const w = image.displayWidth || image.videoWidth || image.naturalWidth;
    const h = image.displayHeight || image.videoHeight || image.naturalHeight;
    if (!w || !h) return;
    const width=portrait.matches ? 720 : 1600;
    if (canvas.width !== width || canvas.height !== 900) {
      canvas.width = width;
      canvas.height = 900;
    }
    ctx.drawImage(image, 0, 0, width, 900);
    showingPreview=temporary;
    canvas.dataset.quality=temporary?'preview':'original';
    $('#opening').hidden=true;
    updateStory(actual);
  }

  // Keep the exact decoded image. A small edge correction offsets browser
  // scaling when stationary, without crossfading or replacing the frame.
  let detailTimer, targetChanged=0;
  function scheduleDetail() {
    clearTimeout(detailTimer);
    if (flight || showingPreview || canvas.classList.contains('resting')) return;
    if (stillMode() || requested!==null) canvas.classList.add('resting');
    else detailTimer=setTimeout(()=>{
      if (!flight && waiting===null && painted===frame && !showingPreview)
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
        // A missing still must not leave the landing waiting on a deferred film.
        if (clips[leg].deferred) clips[leg].download();
        const movie=clips[leg].sample(base[i]-base[leg],0);
        if (movie) show(movie,stops[i]);
        return;
      }
    }
    // Preserve the last good picture and keep the story and CTA usable offline.
    if (painted!==stops[i]) updateStory(stops[i]);
  }

  function load(i,preview=false,background=false) {
    const tracks=preview ? previews : clips;
    if (i<0 || i>=4 || stillMode()) return;
    // On range hosts, keep the full films on the server. Bring in just the
    // original samples needed at this position and a short look-ahead.
    const ranged=previews[i]?.progressive && previews[i].ranges;
    const defer=!preview && streaming && !previews[i]?.failed && (ranged || !motionReady ||
      (limited && clips.some(c=>c?.progressive && !c.deferred && !c.complete && !c.closed)));
    // A background film may have timed out while another chapter was
    // visible. Keep its buffered preview usable on return and retry once.
    const retry=!preview && i===legAt(frame) && previews[i]?.complete &&
      tracks[i]?.stalled && !tracks[i].retried;
    if (tracks[i] && !retry) {
      if (tracks[i].deferred && !defer) tracks[i].download(background);
      return;
    }
    // The compact route already covers reversals. Keep bandwidth available
    // for the original frame when scrolling stops on a slow connection.
    if (preview && pausedFor!==null) return;
    if (preview && slowStart && !flight && scrub?.complete &&
        previews.some(c=>c && !c.failed && !c.complete)) return;
    const file=preview ? src(i,'mp4').replace('.mp4','-lite.mp4') : src(i,'mp4');
    if (preview && !window.grovePreviews?.[file.split('/').pop()]) return;
    tracks[i]=new FrameTrack(file,()=>{
      if (tracks!==(preview?previews:clips)) return;
      // The decoder may finish well before the next refresh. Complete an
      // outstanding draw now rather than losing a refresh to the wake-up.
      if (waiting!==null && legAt(waiting)===i && tracks[i]?.progressive) {
        if(pending)cancelAnimationFrame(pending);
        render(performance.now());
      } else queue();
    },defer,background);
    tracks[i].retried=retry;
  }

  function startScrub() {
    const file='scrub'+mediaSuffix+'-lite.mp4';
    if (window.grovePreviews[file]) scrub=new FrameTrack('public/grove/'+file,queue);
  }

  // Give the whole route a chance to buffer before any large movie can
  // occupy the connection. Start at the current chapter, then work outwards
  // in the direction of travel. A jump immediately promotes its destination.
  function primeMotion(dest) {
    if (!streaming || motionReady || pausedFor!==null) return;
    if (!motionStart) {
      motionStart=performance.now();
      if (slowStart) startScrub();
    }
    const direction=frame<painted ? -1 : 1;
    // A very fast swipe can outrun the full sequence even at preview size.
    // In that case fetch a few real samples from every part of the walk.
    if (!scrub && !flight && !direct && painted>=0 && frame!==painted) {
      const now=performance.now(), elapsed=now-gestureTime;
      const distance=route.distance(frame);
      if (!gestureTime || elapsed>170) {
        gestureStart=route.distance(painted);
        gestureTime=now;
      }
      const speed=Math.abs(distance-gestureStart)/Math.max(60,now-gestureTime);
      if (speed>.16 && !previews[dest]?.complete) startScrub();
      if (now-gestureTime>=100) {gestureStart=distance;gestureTime=now;}
    }
    if (scrub && !scrub.complete && !scrub.failed) return;
    load(dest,true);
    const order=[dest];
    for (let d=1;d<4;d++) {
      for (const i of [dest+direction*d,dest-direction*d])
        if (i>=0 && i<4) order.push(i);
    }
    motionReady=order.every(i=>previews[i]?.complete || previews[i]?.failed);
    if (motionReady) {
      limited=performance.now()-motionStart>1800;
      return;
    }
    // A single download at a time with a short overlap for the next one.
    if (previews.some(c=>c && !c.failed && !c.complete && !c.nearlyDone)) return;
    const next=order.find(i=>!previews[i]);
    if (next!==undefined) load(next,true,true);
  }

  function drawWhileCatchingUp(direction) {
    if (flight || !direction || !scrub || scrub.failed) return false;
    const poses=scrub.index.poses;
    let n=indexAt(frame,poses);
    // Never pass the requested pose, regress, or use a sparse image as a hold.
    if ((poses[n]-frame)*direction>0) n-=direction;
    if (direction>0 && scrub.progressive && !scrub.ready(n)) {
      const wanted=n;
      while (n>=0 && !scrub.ready(n)) n--;
      scrub.waitUntil=scrub.index.offsets[Math.min(wanted,n+1)+1];
    }
    if (n<0 || n>=poses.length || (poses[n]-painted)*direction<=0) return false;
    const image=scrub.sample(n,direction);
    if (!image) return false;
    show(image,poses[n],true);
    waiting=null;
    settle();
    buffering(false);
    queue();
    return true;
  }

  function prepare(index) {
    const leg=legAt(times[index]);
    const n=index-base[leg];
    const c=previews[leg] && !clips[leg]?.ready(n) ? previews[leg] : clips[leg];
    if(c?.progressive && !c.failed) c.decode(n-n%c.span);
  }

  // Keep original detail around the camera without downloading every
  // intervening chapter. A fast flick uses the already buffered motion.
  let travelDirection=1, idleWarm=0, stride=0;
  function warmNearby(clip,n) {
    if (!motionReady || !clip.deferred || !clip.progressive || !clip.ranges ||
        clip.priority || clip.failed || clip.closed) return;
    const now=performance.now();
    const resting=!flight && painted===frame && !showingPreview;
    if (resting && now-targetChanged<300) {
      if (!idleWarm) idleWarm=setTimeout(()=>{idleWarm=0;queue();},310-(now-targetChanged));
      return;
    }
    if (!resting && !flight && (stride>(limited ? .025 : .13) || now-targetChanged>60)) return;
    const span=clip.span, count=clip.index.offsets.length-1;
    // A small head start on slower connections, up to 30 samples on fast ones.
    const groups=limited ? 2 : 5;
    const current=n-n%span, back=travelDirection<0 || frame===last;
    const start=back ? Math.max(0,current-(groups-1)*span) : current;
    const end=Math.min(count,back ? current+span : current+groups*span);
    for (let k=start;k<end;k+=span) {
      if (clip.ready(Math.min(count,k+span)-1)) continue;
      clip.prioritize(k,Math.ceil((end-k)/span)).then(ok=>{if(ok && !clip.closed) queue();});
      return;
    }
  }

  // When the user has stopped on an unloaded frame, give its original
  // keyframe group priority over the intervening download. A normal
  // decode, a continuous scroll or a chapter animation keeps its easing.
  let seekTimer=0, seekTarget=null, seekID=0, resumeTimer=0;
  let pausedFor=null;
  function resumeMotion() {
    if (pausedFor===null) return;
    pausedFor=null;
    clearTimeout(resumeTimer);
    for (const track of [...previews,scrub]) track?.resumePreview();
  }
  function cancelSeek(next) {
    seekID++;
    clearTimeout(seekTimer);
    resumeMotion();
    if (seekTarget!==null) {
      const dest=legAt(seekTarget), clip=clips[dest];
      const n=next==null || legAt(next)!==dest ? -1 : indexAt(next)-base[dest];
      if (clip?.priority && !clip.priority.ahead &&
          (n<0 || clip.priority.group!==n-n%clip.span)) clip.cancelPriority();
    }
    seekTarget=null;
  }
  function seekOnPause() {
    if (flight || seekTarget===frame) return;
    const target=seekTarget=frame, id=++seekID;
    seekTimer=setTimeout(async ()=>{
      if (flight || target!==frame || (painted===frame && !showingPreview)) return;
      const dest=legAt(frame), clip=clips[dest];
      if (!clip || clip.failed) return;
      const n=indexAt(frame)-base[dest];
      if (clip.ready(n)) {queue();return;}
      // Draw any arriving intermediate poses while the range is in
      // flight. Ignore stale results after reversing or changing layout.
      const group=n-n%clip.span;
      if (!motionReady && clip.deferred && clip.progressive && clip.ranges &&
          !clip.fetchedThrough.has(group)) {
        pausedFor=id;
        for (const track of [...previews,scrub]) track?.pausePreview();
        // Avoid starving a moving fallback if the server doesn't respond.
        resumeTimer=setTimeout(function checkProgress(){
          if (pausedFor!==id) return;
          const req=clip.priority;
          if (!req || req.pos===req.start || performance.now()-req.progress>400) resumeMotion();
          else resumeTimer=setTimeout(checkProgress,450);
        },450);
      }
      const available=await clip.prioritize(n);
      if (pausedFor===id) resumeMotion();
      if (id!==seekID || flight || frame!==target || seekTarget!==target || (painted===frame && !showingPreview) || clip.closed) return;
      if (available || (clip.video && clip.ranges && clip.video.readyState<2)) {
        if (painted===frame || performance.now()-targetChanged>190 || !previews[dest]?.ready(n)) {
          waiting=frame;
          settle();
        }
        queue();
      } else if (clip.ranges===undefined || (clip.progressive && !available)) {
        // The destination may be close to the head of the new stream
        // while the player is still waiting on an earlier file.
        seekTarget=null;
        seekOnPause();
      }
    },clips[legAt(target)]?.progressive ? 65 : 240);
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
    if (frame!==nextFrame) {
      const time=performance.now();
      const step=indexAt(nextFrame)-indexAt(frame);
      travelDirection=step<0 ? -1 : 1;
      stride=Math.abs(step)/Math.max(8,Math.min(80,time-targetChanged));
      targetChanged=time;
      clearTimeout(idleWarm);
      idleWarm=0;
    }
    frame=nextFrame;
    if (seekTarget!==null && (flight || frame!==seekTarget || (painted===frame && !showingPreview))) cancelSeek(frame);
    if (stillMode()) { poster(nearest(frame));return; }

    const dest=legAt(frame);
    primeMotion(dest);
    load(dest);
    // Warm the next leg after 32 poses, and the previous one inside the
    // first 80. Leave the bandwidth to the active film if it is catching up.
    const activeClip=clips[dest];
    const local=indexAt(frame)-base[dest];
    if (motionReady && activeClip.deferred) {
      for (const other of clips) {
        if (other!==activeClip && other?.priority?.ahead) other.cancelPriority();
      }
      warmNearby(activeClip,local);
    }
    // Start the network request while the camera is easing into the stop.
    if (!flight && streaming && requested===null && activeClip.progressive &&
        !activeClip.failed && !activeClip.ready(local)) seekOnPause();
    const loaded=activeClip.bytes && activeClip.received===activeClip.bytes.length;
    const offset=frame-stops[dest];
    const lead=Math.min(indexAt(frame)+36,base[dest+1])-base[dest];
    if (loaded || ((!streaming || motionReady) && activeClip.ready(lead))) {
      if (offset>32) load(dest+1,false,true);
      if (offset<80) load(dest-1,false,true);
    }
    // At rest prepare the first group in each possible direction, including
    // on a cold entry via a chapter URL. Don't put a decoder start on click.
    const stop=stops.indexOf(frame);
    if(stop>=0 && !flight) {
      for (const j of [stop-1,stop]) {
        const c=clips[j];
        if(!c?.progressive || c.failed) continue;
        const n=j===stop ? 0 : base[stop]-base[j]-1;
        c.decode(n-n%6);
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
    if (painted===frame && !showingPreview) {
      // Reversing to the current picture can cancel a pending decode
      // without another draw to restore detail.
      if (waiting!==null) scheduleDetail();
      waiting=null;
      settle();
      buffering(false);
      return;
    }
    // At a guided landing we already have a full-size still. At a manual
    // pause replace the temporary picture with the same original sample.
    const atRest=!flight && (painted===frame || (stop>=0 && requested===stop));
    if (atRest && streaming && stop>=0 && !activeClip.ready(local) &&
        (requested===stop || stills[stop]?.naturalWidth || !activeClip.progressive)) {
      waiting=null;
      cancelSeek();
      buffering(false);
      poster(stop);
      return;
    }
    if (painted===frame && showingPreview) {
      if (flight) {waiting=null;return;}
      waiting=frame;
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
    load(leg);
    // An unavailable intermediate clip must not strand a fast scroll in a
    // preceding chapter when the requested frame itself is available.
    if (clips[leg].failed && !flight && !clips[dest].failed) {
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
    const usePreview=streaming && !atRest && !clip.ready(n);
    if (usePreview && (flight || !scrub || scrub.complete || scrub.failed)) load(leg,true);
    const lite=previews[leg];
    const moving=usePreview && lite && !lite.failed;
    let image=(!moving || clip.progressive) && clip.sample(n,flight || skip ? 0 : direction);
    const temporary=!image && moving;
    if (temporary) image=lite.sample(n,direction,!!flight || !scrub?.complete);
    if (!image) {
      if (usePreview && !lite?.ready(n) && drawWhileCatchingUp(direction)) return;
      if (!flight && (clip.deferred || clip.waitUntil>clip.received || (clip.video && clip.ranges))) seekOnPause();
      if (painted!==frame) buffering(true);
      return;
    }
    if(skip) prepare(ahead);
    buffering(false);
    show(image,waiting,temporary);
    waiting=null;
    if (temporary && !flight && painted===frame) {settle();queue();}
    if (painted!==frame) queue();
    else if (!temporary) {
      settle();
      cancelSeek();
      if (!flight && clip.deferred && motionReady) queue();
    }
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
    previews.forEach((c,j)=>{
      if (j!==leg && !c.busy && c.cache.size &&
          Math.max(stops[j]-painted,painted-stops[j+1])>24) c.releaseFrames();
    });
  }

  function reset() {
    cancelSeek();
    clearTimeout(idleWarm);
    idleWarm=0;
    travelDirection=1;
    clearTimeout(detailTimer);
    route=makeRoute();
    for (const clip of [...clips,...previews]) clip?.close();
    scrub?.close();
    scrub=null;
    clips=[];
    previews=[];
    motionReady=showingPreview=limited=false;
    gestureTime=motionStart=0;
    waiting=null;
    buffering(false);
    painted=-1;
    settle();
    direct=true;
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
    // A chapter button needs consecutive frames. Give that clip priority
    // if the visitor starts the guided walk before the manual track arrives.
    if (slowStart && scrub?.progressive && !scrub.complete && !scrub.nearlyDone) {
      scrub.close();
      scrub=null;
    }
    const needsPoster=streaming && !clips[legAt(target)]?.ready(indexAt(target)-base[legAt(target)]);
    if (needsPoster && !slowStart) warmPoster(i);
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
      if (needsPoster && slowStart && elapsed>=duration*.55 && !stills[i]) warmPoster(i);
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
