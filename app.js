(function(){
  var root=document.documentElement;
  // theme
  var t=localStorage.getItem('theme');
  if(t)root.dataset.theme=t;
  var tb=document.getElementById('theme');
  if(tb)tb.onclick=function(){var n=root.dataset.theme==='light'?'dark':'light';root.dataset.theme=n;localStorage.setItem('theme',n)};

  // font size control
  var fs=parseFloat(localStorage.getItem('fs'))||1.45;
  function setfs(v){fs=Math.max(.9,Math.min(3,v));root.style.setProperty('--fs',fs+'rem');localStorage.setItem('fs',fs)}
  setfs(fs);
  document.querySelectorAll('[data-fs]').forEach(function(b){b.onclick=function(){setfs(fs+(+b.dataset.fs)*.1)}});

  // book picker + keyboard chapter nav
  var bp=document.getElementById('bookpick');
  if(bp)bp.onchange=function(){location.href=bp.value};
  document.addEventListener('keydown',function(e){
    if(e.target.tagName==='SELECT'||e.metaKey||e.ctrlKey||e.altKey)return;
    var l=document.querySelector(e.key==='ArrowLeft'?'a[rel=prev]':e.key==='ArrowRight'?'a[rel=next]':'#none');
    if(l)location.href=l.href;
  });

  // ---- slow auto-scroll: middle mouse button (or press "A") ----
  var el=document.getElementById('ascroll'),on=false,mode='',ay=0,my=0,vel=0,last=0,raf=0,kspeed=15,mult=parseFloat(localStorage.getItem('asm'))||1;
  function stop(){if(!on)return;on=false;el.hidden=true;document.body.classList.remove('autoscrolling');cancelAnimationFrame(raf)}
  function start(m,x,y){on=true;mode=m;ay=my=y;vel=0;last=performance.now();
    if(m==='mouse'){el.style.left=x+'px';el.style.top=y+'px';el.hidden=false}
    document.body.classList.add('autoscrolling');raf=requestAnimationFrame(tick)}
  function tick(now){
    if(!on)return;
    var dt=Math.min(now-last,50)/1000;last=now;
    var target;
    if(mode==='mouse'){
      var d=my-ay,dz=14,a=Math.max(0,Math.abs(d)-dz);
      target=Math.sign(d)*a*0.3*mult;   // linear: ~14 px/s at a short pull, reading pace   // px/s: gentle near centre, grows with distance
    }else target=kspeed;
    vel+=(target-vel)*Math.min(1,dt*5);              // ease in/out so it never jerks
    window.scrollBy(0,vel*dt);
    if(mode==='key'&&(window.innerHeight+scrollY>=document.documentElement.scrollHeight-2))stop();
    raf=requestAnimationFrame(tick);
  }
  addEventListener('mousedown',function(e){
    if(e.button===1){e.preventDefault();on?stop():start('mouse',e.clientX,e.clientY);return}
    stop();
  },true);
  addEventListener('auxclick',function(e){if(e.button===1)e.preventDefault()});
  addEventListener('mousemove',function(e){my=e.clientY});
  addEventListener('wheel',stop,{passive:true});
  addEventListener('blur',stop);
  addEventListener('keydown',function(e){
    if(e.key==='Escape'){stop();return}
    if(e.target.tagName==='SELECT')return;
    if(e.key==='a'||e.key==='A'){on&&mode==='key'?stop():(stop(),start('key',0,0));return}
    if(on&&mode==='mouse'&&(e.key==='+'||e.key==='='||e.key==='-')){mult=Math.max(.25,Math.min(4,mult*(e.key==='-'?.8:1.25)));localStorage.setItem('asm',mult);return}
    if(on&&mode==='key'){
      if(e.key==='ArrowDown'||e.key==='+'){kspeed=Math.min(300,kspeed+15);e.preventDefault()}
      else if(e.key==='ArrowUp'||e.key==='-'){kspeed=Math.max(10,kspeed-15);e.preventDefault()}
      else stop();
    }
  });
})();
