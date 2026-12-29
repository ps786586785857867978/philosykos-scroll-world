(() => {
  'use strict';
  const $ = sel => document.querySelector(sel);
  const links = [...document.querySelectorAll('nav a')];
  const chapters = [...document.querySelectorAll('#copy section')];
  const stops = [0, 218, 391, 632, 899];
  const cuts = stops.slice(1).map((end,i) => Math.round((end+stops[i])/2));
  const last = stops.at(-1);
  // Movie indices are denser near the stops. The scroll scale, chapter
  // markers, captions and camera still share the original 0…899 clock.
  const times = window.groveFrames?.times || [];
  const base = stops.map(f=>times.indexOf(f));
  // Falling back to integer sample indices would put every join in the wrong place.
  const indexed = base.every(n=>n>=0) && typeof FrameTrack==='function';
  function indexAt(f) {
    let lo=0, hi=times.length-1;
    while (lo+1<hi) {
      const m=(lo+hi)>>1;
      if (times[m]<=f) lo=m;
      else hi=m;
    }
    return f-times[lo] < times[hi]-f ? lo : hi;
  }
  const canvas = $('#view'), ctx = canvas.getContext('2d');
  const dialog = $('#details');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const portrait = matchMedia('(aspect-ratio <= 1/1)');
  const clamp = n => Math.min(1, Math.max(0, n));
  const smooth = n => {const t=clamp(n); return t*t*(3-2*t);};
  const stillMode = () => reduced.matches || !indexed;
  const nearest = f => cuts.filter(c => f >= c).length;
  const legAt = f => Math.min(3, stops.filter(n => n <= f).length - 1);
  const dist = () => Math.max(1, document.documentElement.scrollHeight - innerHeight);
  const frameAt = () => Math.round(clamp(scrollY / dist()) * last);
  let travelHeight = dist();
  let frame = 0, active = -1, painted = -1, pending = 0, waiting = null, direct = true;
  let stills = [], clips = [], requested = null;
  let mediaSuffix = '';
  const src = (i,ext) => 'public/grove/' + (i+1) + mediaSuffix + '.' + ext;
  const queue = () => { if (!pending) pending = requestAnimationFrame(render); };

  // Commit a frame and its caption together. Never clear a good frame to wait for media.
  function show(image, actual) {
    if (actual === painted) return;
    const w = image.displayWidth || image.videoWidth || image.naturalWidth;
    const h = image.displayHeight || image.videoHeight || image.naturalHeight;
    if (!w || !h) return;
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    ctx.drawImage(image, 0, 0, w, h);
    $('#opening').hidden=true;
    updateStory(actual);
  }

  function updateStory(actual) {
    painted = actual;
    const leg=legAt(actual);
    $('nav').style.setProperty('--progress', (leg + (actual-stops[leg])/(stops[leg+1]-stops[leg]))/4);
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
    const distance = Math.abs(actual - stops[i]);
    const opacity = stillMode() ? 1 : clamp(((i === 4 ? 38 : i === 0 ? 56 : 78) - distance) / 30);
    $('#copy').style.opacity = opacity;
    $('#copy').inert = opacity < .45;
  }

  function poster(i) {
    if (!stills[i]) {
      const img=stills[i]=new Image();
      img.onload=img.onerror=queue;
      img.src=src(i,'webp');
    }
    const img=stills[i];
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

  function load(i) {
    if (i<0 || i>=4 || stillMode() || clips[i]) return;
    clips[i]=new FrameTrack(src(i,'mp4'),()=>{
      // The decoder may finish well before the next refresh. Complete an
      // outstanding draw now rather than losing a refresh to the wake-up.
      if (waiting!==null && legAt(waiting)===i && clips[i]?.progressive) {
        if(pending)cancelAnimationFrame(pending);
        render(performance.now());
      } else queue();
    });
  }

  function prepare(index) {
    const leg=legAt(times[index]);
    const c=clips[leg];
    const n=index-base[leg];
    if(c?.progressive && !c.failed) c.decode(n-n%6);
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

  // Native input stays proportional to the document, including tiny movements
  // through a landmark. Smooth the response in continuous frame coordinates.
  let position=0, velocity=0, clock=0;
  function settle() {
    position=painted;
    velocity=clock=0;
  }
  function followInput(now, direction) {
    if (!clock || direction*velocity<0 || direction*(position-painted)<-.5) settle();
    const dt=clock ? Math.max(1,Math.min(34,now-clock)) : 1000/60;
    clock=now;
    // Critically damped response. No snapping, overshoot or extra scroll distance.
    const tau=42;
    const dx=position-frame;
    const decay=Math.exp(-dt/tau);
    const v=velocity+dx/tau;
    const next=frame+(dx+v*dt)*decay;
    velocity=(velocity-v*dt/tau)*decay;
    const step=Math.max(0,Math.min(24,(next-painted)*direction,Math.abs(frame-painted)));
    position=painted+direction*step;
    // An interrupted flight can leave a fractional pose. Don't round back
    // across it for one draw when the next wheel gesture reverses direction.
    const rounded=Math.round(position);
    return (rounded-painted)*direction<0 ? painted : rounded;
  }

  function render(now) {
    pending=0;
    const height=dist();
    if (Math.abs(height-travelHeight)>travelHeight*.05 && !flight) {
      scrollTo(0,height*(requested===null ? frame : stops[requested])/last);
    }
    travelHeight=height;
    frame=guidedFrame ?? frameAt();
    if (stillMode()) { poster(nearest(frame));return; }

    const dest=legAt(frame);
    load(dest);
    if(frame-stops[dest]>32) load(dest+1);
    if(frame-stops[dest]<80) load(dest-1);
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
    if (painted===frame) {waiting=null;settle();buffering(false);return;}
    const direction=Math.sign(frame-painted);
    // Keep an outstanding request while it still lies between here and the
    // target. A reversal invalidates it immediately. Never queue stale gestures.
    if (waiting===null || (waiting-painted)*direction<=0 || (frame-waiting)*direction<0) {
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
    const ahead=!flight && painted>=0 ? indexAt(waiting+(waiting-painted)) : index;
    const skip=Math.abs(ahead-index)>6;
    const image=clip.sample(index-base[leg],flight || skip ? 0 : direction);
    if (!image) {buffering(true);return;}
    if(skip) prepare(ahead);
    buffering(false);
    show(image,waiting);
    waiting=null;
    if (painted!==frame) queue();
    else settle();
    // Warm the next six samples before crossing a file boundary. Keep the
    // outgoing group for a short reversal, then free its decoded surfaces.
    clips.forEach((c,j)=>{
      if(j===leg || !c.progressive || c.failed || c.busy) return;
      const gap=Math.max(stops[j]-painted,painted-stops[j+1]);
      if(gap>24 && c.cache.size) c.releaseFrames();
      if(!flight && gap<=18 && j===leg+direction) {
        const n=direction>0?0:base[j+1]-base[j]-1;
        c.decode(n-n%6);
      }
    });
  }

  function reset() {
    for (const clip of clips) clip?.close();
    clips=[];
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
    scrollTo({top:dist()*stops[i]/last,behavior:'instant'});
    queue();
  }
  function followHash() {
    const i=links.findIndex(a=>a.hash===location.hash);
    go(i<0?0:i,false);
  }
  // Integrate an eased velocity ramp. Velocity joins the cruise smoothly
  // and reaches zero at the exact requested frame in either direction.
  function travelFraction(t,ramp) {
    const edge=Math.min(t,1-t);
    const x=edge/ramp;
    const area=edge<ramp ? ramp*x*x*(.25+x*(.5-.25*x)) : edge-ramp/2;
    const travelled=area/(1-ramp);
    return t<.5 ? travelled : 1-travelled;
  }

  // Give the opening split and the sharp turn toward the old tree more
  // viewing time on guided journeys. Native scroll still maps 1:1 to poses.
  const pathLength = f => f + 24*smooth((f-24)/36) + 52*smooth((f-568)/82);
  function pathPose(d) {
    let lo=0, hi=last;
    for(let i=0;i<20;i++) {
      const mid=(lo+hi)/2;
      if(pathLength(mid)<d) lo=mid;
      else hi=mid;
    }
    return (lo+hi)/2;
  }

  function travelTo(i,walk=false) {
    if (i<0 || i>=links.length) return;
    if (dialog.open) dialog.close();
    if(stillMode() || painted<0) return go(i);
    const f=painted,target=stops[i];
    if(f===target) return go(i);
    cancelFlight();
    const distance=Math.abs(target-f);
    const rate=walk ? 1000/24 : distance>750 ? 120 : distance>480 ? 90 : 60;
    const start=pathLength(f), delta=pathLength(target)-start;
    const cruise=Math.max(260,Math.abs(delta)*1000/rate);
    const ease=Math.min(walk ? 900 : 800,cruise*.43);
    const duration=cruise+ease;
    const poseAt=ms=>pathPose(start+delta*travelFraction(clamp(ms/duration),ease/duration));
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
      guidedFrame=times[indexAt(pose)];
      // Scroll coordinates are integer pixels. Drive the canvas from the
      // continuous curve even when two consecutive poses round to one pixel.
      scrollTo(0,dist()*pose/last);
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
  function step(direction,walk=false) {
    const f=painted<0 ? frameAt() : painted;
    const i=direction>0?stops.findIndex(s=>s>f):stops.findLastIndex(s=>s<f);
    travelTo(i,walk);
  }
  document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',e=>{
    if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey) return;
    const i=links.findIndex(l=>l.hash===a.hash);
    if (i>=0) {e.preventDefault();travelTo(i);}
  }));
  $('#prev').onclick=()=>step(-1,true);
  $('#next').onclick=()=>step(1,true);
  $('#hint').onclick=()=>painted===last?travelTo(0):step(1,true);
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
  addEventListener('resize',()=>{
    if(requested!==null)go(requested,false);
    queue();
  });
  portrait.addEventListener('change',reset);
  reduced.addEventListener('change',()=>{
    const f=painted<0 ? frame : painted;
    cancelFlight();
    reset();
    scrollTo(0,dist()*f/last);
  });
  reset();
  followHash();
})();
