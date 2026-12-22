// Sing along, on the player: a take plays (from the server's small app, not from this page) while you are recorded, and the try is
// heard back in line with it. Uses the player's own cur, bars, sel, au, T, Q, barAt, spb, tick, point.
(()=>{const el=i=>document.getElementById(i),row=el('along');
row.innerHTML=`<button id="sing">Sing along</button><button id="again" hidden>Again (A)</button><label>with <select id="hear"></select></label><span id="sLev" hidden><i></i></span><span id="sSay" role="status"></span>
<span id="tryRow" hidden><button id="tPrev" aria-label="The try before">◀</button><span id="tName"></span><button id="tNext" aria-label="The next try">▶</button><button id="tPlay">Play my try</button><label>You <input id="tBal" type="range" min="0" max="1" step=".02" value=".5" aria-label="Balance, you to Paul"> Paul</label></span>`;
let sing=null,tries=[],at=-1,play=null,ctx=null,note='',timer,kept='all';const sounds=new Map();
const send=b=>fetch('/rec',{method:'POST',body:JSON.stringify(b)}).then(r=>r.json()),many=['','One bar','Two bars'];
const lead=p=>p.clicks*p.beat/p.speed,toTake=(p,w)=>w<lead(p)?p.a:p.a+(w-lead(p))*p.speed;                      // a moment of what is heard -> where in the take
const heard=()=>sing?(sing.start?Date.now()/1000-sing.start:-1):play?ctx.currentTime-(ctx.outputLatency||0)-play.t0:null;
function plan(){const i=sel?sel[0]:barAt(Q(au.currentTime)).i,m=Math.min(2,i),per=Math.round(bars[0].end-bars[0].q)||4,b=bars[i];                        // two bars of lead-in: the take's own, clicks for those it has not got
  return{take:cur.id,hear:el('hear').value||'all',speed:+el('speed').value,clicks:(2-m)*per,per,beat:spb(),a:T(bars[i-m].q),s:T(b.q),z:sel?Math.min(au.duration,T(bars[sel[1]].end)+spb()):au.duration,bars:[b.n,sel?bars[sel[1]].n:null]}}
const say=p=>p.clicks>=2*p.per?`Two bars of clicks, then bar ${p.bars[0]}.`:p.clicks?`One bar of clicks, bar ${p.bars[0]-1}, then bar ${p.bars[0]}.`:`Two bars, then bar ${p.bars[0]}. Pickups are kept.`;
function lock(x){['speed','go','takes','play','hear','new','clear','tPrev','tNext','tPlay'].forEach(i=>el(i).disabled=x);el('sing').textContent=x?'Stop':'Sing along';el('sing').className=x?'on':'';el('again').hidden=!x}
function idle(){if(sing||!cur||!bars.length)return;const p=sel?`From bar ${bars[sel[0]].n}, stops after bar ${bars[sel[1]].n}.`:`From bar ${barAt(Q(au.currentTime)).n}, runs until you stop.`,t=(note?note+' ':'')+p;if(el('sSay').textContent!==t)el('sSay').textContent=t}
async function start(p){stopTry();note='';p={...p,id:Date.now()+'-'+Math.random().toString(36).slice(2,7)};sing={p,start:null};lock(true);au.pause();au.currentTime=p.s;tick();
  let first='';try{if(!localStorage.sang)first='Wear headphones, and turn on direct monitoring on your interface to hear yourself. '}catch(e){}
  el('sSay').textContent='Getting ready. '+first+say(p);try{const s=await send({do:'sing',spec:p});if(s.error)throw Error(s.error);if(!s.sing||s.sing.id!==p.id)throw Error('Something else is being recorded.')}catch(e){return done('It did not start: '+e.message)}
  sing.first=first;clearTimeout(timer);watch()}
async function watch(){if(!sing)return;const me=sing;try{const s=await(await fetch('/rec')).json();if(sing!==me)return;
    if(s.tried&&s.tried.id===me.p.id&&!s.on)return done(s.tried.why,s.tried.name);
    if(s.sing&&s.sing.id===me.p.id){me.start=s.sing.start;me.dev=s.sing.output&&s.sing.output!==s.device?` Sound goes to ${s.sing.output} but the microphone is ${s.device}, so the timing may be a little off.`:'';
      if(me.over)el('sSay').textContent='Saving.';else{el('sLev').hidden=!me.start;el('sLev').firstChild.style.width=Math.max(0,100+32*Math.log10(s.level+1e-6))+'%';const w=heard(),p=me.p,go=lead(p)+(p.s-p.a)/p.speed;
      if(me.start){try{localStorage.sang=1}catch(e){}const t=w<0?say(p):w<lead(p)?`${Math.floor(w/(p.beat/p.speed))%p.per+1}   ${say(p)}`:w<go?say(p):`Recording you, bar ${barAt(Q(toTake(p,w))).n}.`;
        el('sSay').textContent=(w<go?me.first:'')+t+(w>go+p.per*p.beat/p.speed&&!s.sing.heard?' The microphone is hearing nothing.':'')+me.dev}}}
    else if(!s.on)return done(s.error||'It stopped, and nothing was kept.')}
  catch(e){if(sing===me)el('sSay').textContent='The player’s server is not answering. Ask Claude to start it again.'}timer=setTimeout(watch,100)}
async function done(why,name){const p=sing?.p;sing=null;clearTimeout(timer);el('sLev').hidden=true;lock(false);if(p)au.currentTime=p.s;note=why||'';const again=done.again;done.again=null;await load(name);tick();idle();if(again&&!sing)start(again)}
async function stop(){if(sing&&!sing.over){sing.over=true;el('sSay').textContent='Saving.';send({do:'stop'}).catch(()=>{})}}
async function load(name){if(!cur)return;const id=cur.id;try{const t=await(await fetch('/tries?take='+encodeURIComponent(id))).json();if(cur.id!==id)return;tries=Array.isArray(t)?t:[]}catch(e){tries=[]}
  const i=tries.findIndex(t=>t.name===name);at=i>=0?i:Math.min(at<0?tries.length:at,tries.length-1);if(!name)at=tries.length-1;show()}
function show(){const t=tries[at];el('tryRow').hidden=!t;if(t){el('tName').textContent=`Your try ${at+1} of ${tries.length}, bar${t.bars[1]&&t.bars[1]!==t.bars[0]?`s ${t.bars[0]}–${t.bars[1]}`:t.bars[1]?' '+t.bars[0]:` ${t.bars[0]} on`}${t.speed<1?`, ${t.speed*100}%`:''}`;el('tPrev').disabled=at<1;el('tNext').disabled=at>=tries.length-1}point()}
const get=async n=>{if(!sounds.has(n)){const f=async w=>ctx.decodeAudioData(await(await fetch(`/try/${w}?name=${encodeURIComponent(n)}`)).arrayBuffer());sounds.set(n,await Promise.all([f('voice'),f('backing')]));if(sounds.size>4)sounds.delete(sounds.keys().next().value)}return sounds.get(n)};
const balance=()=>{if(!play)return;const b=+el('tBal').value;play.you.gain.value=play.t.gain*Math.min(1,2*(1-b));play.paul.gain.value=.8*Math.min(1,2*b)};
async function playTry(){const t=tries[at];if(!t||sing)return;stopTry();au.pause();ctx??=new AudioContext();await ctx.resume();const want=playTry.n=(playTry.n||0)+1;el('tPlay').textContent='Getting it';let s;
  try{s=await get(t.name)}catch(e){el('tPlay').textContent='Play my try';note='The try did not load.';return idle()}if(want!==playTry.n||sing)return;
  const g=()=>{const x=ctx.createGain();x.connect(ctx.destination);return x},t0=ctx.currentTime+.12;play={t,t0,you:g(),paul:g()};balance();play.src=s.map((b,i)=>{const x=ctx.createBufferSource();x.buffer=b;x.connect(i?play.paul:play.you);x.start(t0);return x});
  const me=play;play.src[1].onended=()=>{if(play===me)stopTry()};el('tPlay').textContent='Stop'}
function stopTry(){playTry.n=(playTry.n||0)+1;if(play){play.src.forEach(x=>{x.onended=null;try{x.stop()}catch(e){}});au.currentTime=play.t.s;play=null;tick()}el('tPlay').textContent='Play my try'}
el('sing').onclick=()=>{el('sing').blur();sing?stop():cur&&bars.length&&start(plan())};
el('again').onclick=()=>{el('again').blur();again()};function again(){if(sing&&!sing.over){done.again=sing.p;stop()}}
el('tPlay').onclick=()=>{el('tPlay').blur();play||el('tPlay').textContent==='Getting it'?stopTry():playTry()};
el('tPrev').onclick=()=>{stopTry();at--;show()};el('tNext').onclick=()=>{stopTry();at++;show()};el('tBal').oninput=balance;el('tBal').onchange=e=>e.target.blur();
el('hear').onchange=e=>{kept=e.target.value;e.target.blur()};au.addEventListener('play',()=>{if(play)stopTry()});
addEventListener('pagehide',()=>{if(sing)navigator.sendBeacon('/rec',JSON.stringify({do:'stop'}))});
window.singAlong={on:()=>!!(sing||play),busy:()=>!!sing,t:()=>{const w=heard();return w===null?null:toTake((sing||play).p||play.t,Math.max(0,w))},idle,showing:()=>tries[at]?.name||null,
  key(e){const box=e.target.id==='go',k=e.key.toLowerCase();if(sing){if(k===' '||(k==='s'&&!box)){e.preventDefault();stop()}else if(k==='a'&&!box){e.preventDefault();again()}return true}
    if(k==='s'&&!box&&cur&&bars.length){e.preventDefault();start(plan());return true}
    if(play&&k===' '){e.preventDefault();stopTry();return true}
    if(k==='home'&&!box){e.preventDefault();stopTry();sel=null;au.currentTime=0;marks();point();look();return true}return false},
  opened(){stopTry();at=-1;const v=(cur.stems||[]).filter(s=>s!=='piano'),h=el('hear'),has=(cur.stems||[]).includes('piano');h.replaceChildren(new Option(cur.stems?'everything':'everything (this version has no separate parts)','all'),...(v.length>1?v.map(s=>new Option(has?(cur.as?.[s]||s)+' and piano':s,s)):[]),...(has?[new Option('piano only','piano')]:[]));
    h.value=[...h.options].some(o=>o.value===kept)?kept:'all';row.hidden=false;note='';load();idle()}};
if(cur&&bars.length)window.singAlong.opened()})();
