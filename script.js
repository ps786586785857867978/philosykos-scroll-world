(() => {
  'use strict';
  const $ = sel => document.querySelector(sel);
  const links = [...document.querySelectorAll('nav a')];
  const chapters = [...document.querySelectorAll('#copy section')];
  const stops = [0, 218, 391, 632, 899];
  const cuts = stops.slice(1).map((end,i) => Math.round((end+stops[i])/2));
  const last = stops.at(-1);
  const canvas = $('#view'), ctx = canvas.getContext('2d');
  const dialog = $('#details');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const portrait = matchMedia('(aspect-ratio <= 1/1)');
  const clamp = n => Math.min(1, Math.max(0, n));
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
    painted = actual;
    const leg=legAt(actual);
    $('nav').style.setProperty('--progress', (leg + (actual-stops[leg])/(stops[leg+1]-stops[leg]))/4);
    $('#prev').disabled = actual===0;
    $('#next').disabled = actual===last;
    $('#hint').classList.toggle('restart',actual===last);
    const hint = actual===last ? 'Walk again' : actual===0 ? 'Scroll to explore' : 'Keep walking';
    if ($('#hint-text').textContent !== hint) $('#hint-text').textContent=hint;
    canvas.dataset.frame = actual;
    $('#opening').hidden=true;
    const u=clamp((actual-680)/130);
    const reveal=u*u*(3-2*u);
    $('.stage').style.setProperty('--reveal',reveal);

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
    const opacity = reduced.matches ? 1 : clamp(((i === 4 ? 38 : 78) - distance) / 30);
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
    if (img.complete && img.naturalWidth) show(img,stops[i]);
    else if (!reduced.matches && img.complete) {
      const leg=legAt(stops[i]);
      load(leg);
      const movie=clips[leg].sample(stops[i]-stops[leg],0);
      if (movie) show(movie,stops[i]);
    }
  }

  function load(i) {
    if (i<0 || i>=4 || reduced.matches || clips[i]) return;
    clips[i]=new FrameTrack(src(i,'mp4'),queue);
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
    return Math.round(position);
  }

  function render(now) {
    pending=0;
    const height=dist();
    if (Math.abs(height-travelHeight)>travelHeight*.05 && !flight) {
      scrollTo(0,height*(requested===null ? frame : stops[requested])/last);
    }
    travelHeight=height;
    frame=frameAt();
    if (reduced.matches) { poster(nearest(frame));return; }

    const dest=legAt(frame);
    load(dest);
    if(frame-stops[dest]>32) load(dest+1);
    if(frame-stops[dest]<80) load(dest-1);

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
      if (flight || painted<0) {
        settle();
        waiting=frame;
      } else {
        waiting=followInput(now,direction);
        if (waiting===painted) {waiting=null;queue();return;}
      }
    }
    const leg=legAt(waiting);
    load(leg);
    const clip=clips[leg];
    if (clip.failed) {
      waiting=null;
      buffering(false);
      poster(nearest(frame));
      return;
    }
    const image=clip.sample(waiting-stops[leg],direction);
    if (!image) {buffering(true);return;}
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
      if(gap<=18 && j===leg+direction) {
        const n=direction>0?0:stops[j+1]-stops[j]-1;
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
  let flight = 0;
  function cancelFlight() {
    cancelAnimationFrame(flight);
    flight = 0;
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

  function travelTo(i,walk=false) {
    if (i<0 || i>=links.length) return;
    if (dialog.open) dialog.close();
    if(reduced.matches || painted<0) return go(i);
    const f=painted,target=stops[i];
    if(f===target) return go(i);
    cancelFlight();
    const distance=Math.abs(target-f);
    const cruise=walk ? Math.max(260,distance*24) : Math.min(4900,Math.max(260,distance*15));
    const ease=Math.min(walk ? 1080 : 860,cruise*.43);
    const duration=cruise+ease;
    requested=null;
    direct=false;
    waiting=null;
    let elapsed=0,previous=performance.now();
    const advance=now=>{
      // Pause guided navigation when a slow connection has not delivered the
      // next frames. Otherwise the view would jump ahead when loading finishes.
      if (clips[legAt(frameAt())]?.failed) return go(i);
      if (Math.abs(frameAt()-painted)<9) elapsed+=Math.max(0,Math.min(45,now-previous));
      previous=now;
      const t=clamp(elapsed/duration);
      const progress=travelFraction(t,ease/duration);
      if(t>=1 || distance*(1-progress)<.52) return go(i,true,false);
      scrollTo(0,dist()*(f+(target-f)*progress)/last);
      flight=requestAnimationFrame(advance);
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
  reduced.addEventListener('change',()=>{const f=frame;reset();scrollTo(0,dist()*f/last);});
  reset();
  followHash();
})();
