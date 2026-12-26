(() => {
  'use strict';
  const $ = sel => document.querySelector(sel);
  const links = [...document.querySelectorAll('nav a')];
  const chapters = [...document.querySelectorAll('#copy section')];
  const stops = [0, 100, 200, 300, 450];
  const cuts = [50, 150, 250, 353];
  const last = stops.at(-1), fps = 30;
  const canvas = $('#view'), ctx = canvas.getContext('2d');
  const dialog = $('#details');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const portrait = matchMedia('(aspect-ratio < 4/5)');
  const clamp = n => Math.min(1, Math.max(0, n));
  const nearest = f => cuts.filter(c => f >= c).length;
  const legAt = f => Math.min(3, stops.filter(n => n <= f).length - 1);
  const dist = () => Math.max(1, document.documentElement.scrollHeight - innerHeight);
  const frameAt = () => Math.round(clamp(scrollY / dist()) * last);
  let travelHeight = dist();
  let frame = 0, active = -1, painted = -1, pending = 0, version = 0;
  let stills = [], clips = [], requested = null;
  let mediaSuffix = '';
  const src = (i,ext) => 'public/grove/' + (i+1) + mediaSuffix + '.' + ext;
  const queue = () => { if (!pending) pending = requestAnimationFrame(render); };

  // Commit a frame and its caption together. Never clear a good frame to wait for media.
  function show(image, actual) {
    if (actual === painted) return;
    const w = image.videoWidth || image.naturalWidth;
    const h = image.videoHeight || image.naturalHeight;
    if (!w || !h) return;
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    ctx.drawImage(image, 0, 0, w, h);
    painted = actual;
    canvas.dataset.frame = actual;
    $('#opening').hidden=true;
    const reveal=clamp((actual-335)/42);
    canvas.style.setProperty('--reveal',reveal);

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
    const opacity = reduced.matches ? 1 : clamp((i === 4 ? 34 : 43) / 20 - distance / 20);
    $('#copy').style.opacity = opacity;
    $('#copy').inert = opacity < .45;
  }

  function poster(i) {
    const img = stills[i];
    if (img?.complete && img.naturalWidth) show(img,stops[i]);
  }

  function load(i) {
    if (i<0 || i>=4 || reduced.matches || clips[i]) return;
    const gen = version, v = document.createElement('video');
    const clip = clips[i] = {v, url:null, controller:new AbortController(), failed:false, seeking:null};
    v.muted = v.playsInline = true;
    v.preload = 'auto';
    const fail = () => {
      if (gen!==version) return;
      clearTimeout(clip.timeout);
      clip.failed = true;
      queue();
    };
    v.addEventListener('error', fail);
    v.addEventListener('loadeddata', queue);
    v.addEventListener('canplay', queue);
    v.addEventListener('seeked', () => {
      // Keep exactly one seek in flight. If a gesture reversed, discard its old result.
      if (gen !== version) return;
      clearTimeout(clip.timeout);
      const done = clip.seeking;
      clip.seeking = null;
      if (done !== null && legAt(frame) === i && !stops.includes(frame) &&
          (done===frame || (Math.abs(done-frame)<14 && (done-painted)*(frame-done)>=0))) {
        show(v,done);
      }
      queue();
    });
    // file:// previews cannot fetch local blobs. Direct media URLs work there.
    if (location.protocol==='file:') { v.src = src(i,'mp4'); return; }
    fetch(src(i,'mp4'),{signal:clip.controller.signal}).then(response => {
      if (!response.ok) throw Error(response.status);
      return response.blob();
    }).then(blob => {
      if (gen!==version) return;
      clip.url=URL.createObjectURL(blob);
      v.src=clip.url;
    }).catch(fail);
  }

  function render() {
    pending=0;
    // Rotation can clamp scrollY before the resize event. Keep the last timeline
    // position even between chapters, without fighting small browser toolbar changes.
    const height=dist();
    if (Math.abs(height-travelHeight)>travelHeight*.05 && !flight) {
      scrollTo(0,height*(requested===null ? frame : stops[requested])/last);
    }
    travelHeight=height;
    const previous=frame;
    frame=frameAt();
    const i=nearest(frame), leg=legAt(frame);
    const done = frame===last;
    $('nav').style.setProperty('--progress', (leg + (frame-stops[leg])/(stops[leg+1]-stops[leg]))/4);
    $('#prev').disabled = frame===0;
    $('#next').disabled = done;
    $('#hint').classList.toggle('restart',done);
    const hint = done ? 'Walk again' : frame === 0 ? 'Scroll to explore' : 'Keep walking';
    if ($('#hint-text').textContent !== hint) $('#hint-text').textContent=hint;
    if (reduced.matches) { poster(i); return; }
    load(leg);
    if (frame-stops[leg] > 28) load(leg+1);
    if (frame-stops[leg] < 68) load(leg-1);
    const clip=clips[leg], v=clip.v;
    if (stops.includes(frame) || clip.failed || v.readyState<2 && clip.seeking===null) {
      poster(i);
      return;
    }
    if (painted===frame || clip.seeking!==null || v.seeking) return;
    if (Math.abs(frame-previous)>40 && nearest(painted)!==i) poster(i);
    // Seek inside the frame interval, away from a floating-point boundary.
    const time=(frame-stops[leg]+.25)/fps;
    if (Math.abs(v.currentTime-time)<.0001) {show(v,frame);return;}
    clip.seeking=frame;
    // A stalled platform decoder must never strand a chapter on another shot.
    clip.timeout=setTimeout(()=>{
      if (clips[leg]!==clip || clip.seeking===null) return;
      clip.failed=true;
      clip.seeking=null;
      queue();
    },1800);
    try { v.currentTime=time; }
    catch { clip.seeking=null; clip.failed=true; poster(i); }
  }

  function reset() {
    version++;
    for (const clip of clips) {
      if (!clip) continue;
      clearTimeout(clip.timeout);
      clip.controller.abort();
      clip.v.removeAttribute('src');
      clip.v.load();
      if (clip.url) URL.revokeObjectURL(clip.url);
    }
    clips=[];
    painted=-1;
    mediaSuffix=portrait.matches?'-p':'';
    stills=stops.map((_,i) => {
      const img=new Image();
      img.onload=queue;
      img.src=src(i,'webp');
      return img;
    });
    queue();
  }

  // Only an explicit step animates the page. A wheel, touch or keyboard input immediately takes over.
  let flight = 0;
  function cancelFlight() {
    cancelAnimationFrame(flight);
    flight = 0;
  }
  for(const name of ['wheel','touchstart','pointerdown','keydown']) {
    addEventListener(name,cancelFlight,{passive:true});
  }
  function go(i,record=true) {
    cancelFlight();
    if (i<0 || i>=links.length) return;
    if (dialog.open) dialog.close();
    if (record && location.hash!==links[i].hash) history.pushState(null,'',links[i].hash);
    requested=i;
    scrollTo({top:dist()*stops[i]/last,behavior:'instant'});
    queue();
  }
  function followHash() {
    const i=links.findIndex(a=>a.hash===location.hash);
    go(i<0?0:i,false);
  }
  function step(direction,travel=false) {
    const f=frameAt();
    const i=direction>0?stops.findIndex(s=>s>f):stops.findLastIndex(s=>s<f);
    if(i<0) return;
    if(!travel || reduced.matches) return go(i);
    const start=performance.now(), target=stops[i];
    const duration=Math.max(280,Math.abs(target-f)*18);
    requested=null;
    const advance=now=>{
      const t=clamp((now-start)/duration);
      if(t>=1) return go(i);
      scrollTo(0,dist()*(f+(target-f)*t*t*(3-2*t))/last);
      flight=requestAnimationFrame(advance);
    };
    flight=requestAnimationFrame(advance);
  }
  document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',e=>{
    if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey) return;
    const i=links.findIndex(l=>l.hash===a.hash);
    if (i>=0) {e.preventDefault();go(i);}
  }));
  $('#prev').onclick=()=>step(-1,true);
  $('#next').onclick=()=>step(1,true);
  $('#hint').onclick=()=>frameAt()===last?go(0):step(1,true);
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
