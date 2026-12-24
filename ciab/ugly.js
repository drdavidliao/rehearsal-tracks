// Purple squiggles under chords that are rougher in this register than the same chord would be near middle C. Click one: the spectrum, what to try, and the rule.
// Only listens and draws: it never changes a note. Uses the player's cur, cols, bars, place, spb, au, sel. ROUGH SPOTS.md says what it counts, and what it leaves out.
(()=>{const $=i=>document.getElementById(i),paper=$('paper'),NS='http://www.w3.org/2000/svg',COLS=['#5aa9ff','#ff7d6b','#f2c14e','#5fd08f','#e58bd0','#b9b9c4','#8fd3e8','#d6a26b'],PURPLE='#cf6bff';
const NAMES='C C♯ D E♭ E F F♯ G A♭ A B♭ B'.split(' '),nm=m=>NAMES[m%12]+(Math.floor(m/12)-1),pc=m=>NAMES[m%12],hz=m=>440*2**((m-69)/12),H=8,REF=60;
const get=(k,d)=>{try{return JSON.parse(localStorage.getItem('ugly.'+k))??d}catch{return d}},put=(k,v)=>{try{localStorage.setItem('ugly.'+k,JSON.stringify(v))}catch{}};
// --- the rule. pairs: every harmonic of one note against every harmonic of another (Sethares' curve)
const pr=(f,a,g,b)=>{const s=.24/(.0207*Math.min(f,g)+18.96),d=Math.abs(f-g);return Math.min(a,b)*(Math.exp(-3.51*s*d)-Math.exp(-5.75*s*d))};
const pairs=(a,b)=>{const o=[];for(let i=1;i<=H;i++)for(let j=1;j<=H;j++)o.push([pr(i*hz(a),1/i,j*hz(b),1/j),i,j]);return o};
const raw=(a,b)=>pairs(a,b).reduce((s,p)=>s+p[0],0),UNIT=raw(57,61),memo=new Map(),two=(a,b)=>{const k=a*128+b;if(!memo.has(k))memo.set(k,raw(a,b)/UNIT);return memo.get(k)}; // A3 with C#4 = 1
const uniq=n=>[...new Set(n)].sort((a,b)=>a-b),rough=n=>{n=uniq(n);let s=0;for(let i=0;i<n.length;i++)for(let j=0;j<i;j++)s+=two(n[j],n[i]);return s};
const moved=n=>{n=uniq(n);return n.map(m=>m+REF-n[0])},cost=n=>n.length<2?0:rough(n)-rough(moved(n)),band=f=>25+75*(1+1.4*(f/1000)**2)**.69; // one Bark, in Hz
const LIM={voices:.5,piano:2.5},FULL={voices:1.2,piano:7},lim=k=>get('lim',{})[k]??LIM[k];
// --- which notes are heard against which: two voices together, or one piano by itself
let R=null,spots=[],openAt=null,layer=null,shown=null;
function groups(r){const v=r.picks,staves=v?v.staves.map((s,i)=>({i,name:s.name,part:s.part,piano:s.piano,to:s.to,palette:s.palette,notes:s.ev.flatMap(e=>Array.isArray(e[3])?e[3].map(n=>({id:n[0],m:n[1],a:e[0]/24,b:(e[0]+e[1])/24,st:i})):[])})):plain(r);
  const G=[],P=new Map();for(const s of staves)if(s.piano&&!s.palette)P.set(s.part,[...(P.get(s.part)||[]),s]);                                                  // held chords to pick from are a palette, not a part
  const voice=staves.filter(s=>!s.piano&&!s.palette),tune=v?staves[v.tune]:voice[0],mine=voice.filter(s=>s.to);
  if(v){for(const s of voice)if(s!==tune&&!s.to)G.push({k:'voices',st:[tune,s],own:[s.i],tune});if(mine.length>1)G.push({k:'voices',st:mine,own:mine.map(s=>s.i),tune:mine[0]})}
  else if(voice.length>1)G.push({k:'voices',st:voice,own:voice.map(s=>s.i),tune});
  for(const st of P.values())G.push({k:'piano',st,own:st.map(s=>s.i),sung:mine.length?mine:tune?[tune]:[]});return G}
function plain(r){const on=new Map(),off=new Map();for(const e of r.map){for(const i of e.on||[])on.set(i,e.qstamp);for(const i of e.off||[])off.set(i,e.qstamp)}
  const st=[];for(const p of r.notes.parts)for(let k=0;k<p.staves;k++)st.push({i:st.length,name:p.name,part:p.name,piano:p.staves>1,notes:[]});
  for(const[i,m]of Object.entries(r.notes.pitch)){const g=$(i)?.closest('g.staff'),k=g?[...g.parentNode.children].filter(x=>x.matches('g.staff')).indexOf(g):-1;if(st[k]&&off.has(i))st[k].notes.push({id:i,m,a:on.get(i),b:off.get(i),st:k})}return st}
function find(r){const out=[],starts=bars.map(b=>b.q);
  groups(r).forEach((g,gi)=>{const N=g.st.flatMap(s=>s.notes).sort((a,b)=>a.a-b.a),ts=[...new Set([...N.flatMap(n=>[n.a,n.b]),...starts])].sort((a,b)=>a-b);let i=0,live=[];
    for(let t=0;t<ts.length-1;t++){const a=ts[t],b=ts[t+1];live=live.filter(n=>n.b>a+1e-6);while(i<N.length&&N[i].a<=a+1e-6){if(N[i].b>a+1e-6)live.push(N[i]);i++}
      const ns=uniq(live.map(n=>n.m));if(ns.length<2)continue;const own=live.filter(n=>g.own.includes(n.st));if(!own.length)continue;const c=cost(ns);if(c<=0)continue;
      out.push({g,a,b,ns,live:[...live],low:own.reduce((x,y)=>y.m<x.m?y:x),c,key:[cur.score||cur.id,g.st.map(s=>s.name).join('+'),a.toFixed(3),ns.join(' ')].join('|')})}});return out}
// --- on the score
function drawn(r){R=r;close();spots=find(r);paint()}
function paint(){if(!layer){layer=document.createElementNS(NS,'svg');layer.id='ugly'}paper.append(layer);const on=get('on',true),o=paper.getBoundingClientRect(),meant=new Set(get('meant',[]));layer.replaceChildren();cache.clear();let n=0,prev=null;const yours=R.picks?.staves.some(x=>x.to);$('uglyOn').checked=on;if(!on||!cols.length){count(0);return}
  const f=document.createDocumentFragment();
  for(const s of spots){const L=lim(s.g.k);if(s.c<L)continue;const A=place(s.a+1e-4),B=place(s.b-1e-3),el=$(s.low.id);if(!A||!B||!el)continue;
    const h=(el.querySelector('g.notehead')||el).getBoundingClientRect(),home=place(s.low.a+1e-4).b.sys;let y=h.bottom-o.top-home.st[s.low.st][0]+A.b.sys.st[s.low.st][0]+5;const x0=A.x-6,x1=Math.max(x0+12,B.x-7),t=Math.min(1,(s.c-L)/(FULL[s.g.k]-L)),ok=meant.has(s.key),g=document.createElementNS(NS,'g');
    for(const w of words(A.b.sys,s.low.st))if(w.x<x1+2&&w.r>x0-2&&w.t<y+5&&w.b>y-5)y=Math.max(y,w.b+2);                                                        // never through the words: under them
    if(ok)g.innerHTML=`<circle cx="${x0+6}" cy="${y+1}" r="2.2" fill="${PURPLE}" opacity=".6"/>`;                                                               // "I meant that": only a dot stays
    else{if((!yours||s.g.st[0].to)&&!(prev&&prev.g===s.g&&prev.ns.join()===s.ns.join()&&s.a-prev.b<1.01))n++;prev=s;const w=6,h2=1.5+1.8*t;let d=`M${x0} ${y}`;for(let x=x0,k=0;x<x1-.5;x+=w/2,k++)d+=`q${w/4} ${k%2?-h2*2:h2*2} ${Math.min(w/2,x1-x)} 0`;g.innerHTML=`<path d="${d}" fill="none" stroke="${PURPLE}" stroke-width="${1.5+.9*t}" opacity="${.8+.2*t}"/>`}
    g.insertAdjacentHTML('beforeend',`<rect x="${x0-2}" y="${y-5}" width="${ok?16:x1-x0+4}" height="12" fill="transparent"/>`);g.dataset.k=s.key;const T=document.createElementNS(NS,'title');T.textContent=`${ok?'You meant this: ':'Rough: '}${s.ns.map(nm).join(' ')}`;g.append(T);
    g.onpointerdown=e=>{if(!window.picker?.active()&&!window.singAlong?.on())e.stopPropagation()};g.onclick=e=>{if(!window.picker?.active()&&!window.singAlong?.on())show(s,e)};f.append(g)}
  layer.append(f);count(n)}
const cache=new Map();function words(sys,st){const k=sys.i+'/'+st;if(!cache.has(k)){const o=paper.getBoundingClientRect(),v=[];document.querySelectorAll('#svg g.system')[sys.i]?.querySelectorAll('g.measure').forEach(m=>[...m.children].filter(x=>x.matches('g.staff'))[st]?.querySelectorAll('g.verse text').forEach(t=>{const b=t.getBoundingClientRect(),h=b.height;if(b.width)v.push({x:b.left-o.left,r:b.right-o.left,t:b.top-o.top+h*.2,b:b.bottom-o.top})}));cache.set(k,v)}return cache.get(k)}
const count=n=>$('uglyN').textContent=get('on',true)?R?.picks?.staves.some(x=>x.to)?`${n} in my arrangement`:`${n} here`:''; // the same chord again within a beat counts once
// --- what to try: one or two notes moved an octave or left out. The tune and the bass of a piano stay.
const word=d=>({0:'unison',12:'octave',15:'minor tenth',16:'major tenth',7:'fifth',8:'minor sixth',9:'major sixth',10:'minor seventh',11:'major seventh',3:'minor third',4:'major third',5:'fourth',19:'octave and a fifth',17:'octave and a fourth',20:'octave and a minor sixth',21:'octave and a major sixth'})[d];
function tries(s){const L=lim(s.g.k),o=[];
  if(s.g.k==='voices'){const tune=s.live.filter(n=>n.st===s.g.tune.i),rest=s.live.filter(n=>n.st!==s.g.tune.i);if(tune.length!==1||rest.length!==1)return[];const t=tune[0].m,m=rest[0].m,bare=v=>v.name.replace(/^\d+ /,''),who=bare(s.g.st.find(x=>x.i===rest[0].st)),T=bare(s.g.tune);
    for(const[x,w]of[[m+12,'up an octave'],[m-12,'down an octave'],[t,`on ${T}’s note`]])if(x>=40&&x<=69&&x!==m){const d=Math.abs(x-t),i=word(d);o.push({say:`${who} ${w}${d&&i?`: ${/^o/.test(i)?'an':'a'} ${i} ${x>t?'above':'below'} ${T}`:''}`,ns:uniq([t,x])})}}
  else{const n=s.ns.slice(1),ops=n.flatMap(m=>[{m,to:null},...(m+12<=84?[{m,to:m+12}]:[])]),sung=new Set(s.g.sung.flatMap(v=>v.notes.filter(x=>x.a<s.b-1e-6&&x.b>s.a+1e-6).map(x=>x.m%12)));
    const make=q=>{const left=s.ns.filter(m=>!q.some(x=>x.m===m)),ns=uniq([...left,...q.filter(x=>x.to).map(x=>x.to)]),lost=q.filter(x=>!x.to&&!ns.some(m=>m%12===x.m%12)).map(x=>x.m);
      return{ns,lost,n:q.length,say:q.map(x=>x.to?`${nm(x.m)} up to ${nm(x.to)}`:`leave out ${nm(x.m)}`).join(', ').replace(/^l/,'L'),note:lost.map(m=>sung.has(m%12)?`${pc(m)} is still sung`:`no ${pc(m)} left in the piano or the voices`).join('; '),bad:lost.filter(m=>!sung.has(m%12)).length}};
    for(let i=0;i<ops.length;i++){o.push(make([ops[i]]));for(let j=0;j<i;j++)if(ops[i].m!==ops[j].m)o.push(make([ops[j],ops[i]]))}}
  const seen=new Set([s.ns.join()]);
  return o.map(x=>({...x,c:cost(x.ns),r:rough(x.ns)})).filter(x=>x.c<s.c-.05&&!seen.has(x.ns.join())&&seen.add(x.ns.join())).sort((a,b)=>(a.c>=L)-(b.c>=L)||(a.bad||0)-(b.bad||0)||(a.n||0)-(b.n||0)||a.c-b.c).slice(0,3)}
// --- the spectrum: the same numbers as the rule and the sound
function plot(ns,was,s){const W=440,B0=128,f0=hz(ns[0]),b=band(f0),max=Math.max(hz(Math.max(...ns,...was))*1.18,f0*4.3,f0+b*1.3),X=f=>14+f/max*(W-28),y=a=>B0-a*88,col=m=>COLS[Math.max(0,s.all.indexOf(m))%COLS.length];
  let g=`<rect x="${X(f0)}" y="22" width="${X(f0+b)-X(f0)}" height="${B0-22}" fill="#ffe98a" opacity=".26"/><path d="M${X(f0+b/4)} 22V${B0}" stroke="#ffe98a" stroke-dasharray="2 3"/><text x="${X(f0+b/4)}" y="17" fill="#ffe98a" text-anchor="middle">¼</text>`;
  const cl=[];for(let i=0;i<ns.length;i++)for(let j=0;j<i;j++)for(const[v,p,q]of pairs(ns[j],ns[i]))cl.push([v/UNIT,p*hz(ns[j]),q*hz(ns[i]),Math.min(1/p,1/q)]);
  for(const[v,a,c,h]of cl)if(v>.08&&Math.max(a,c)<max)g+=`<rect x="${X(Math.min(a,c))}" y="${y(h)}" width="${Math.max(1,X(Math.max(a,c))-X(Math.min(a,c)))}" height="${B0-y(h)}" fill="${PURPLE}" opacity="${Math.min(.6,v*.55)}"/>`; // purple: two harmonics that clash, darker for more
  if(was.join()!==ns.join())for(const m of was)for(let k=1;k<=H&&k*hz(m)<max;k++)g+=`<rect x="${X(k*hz(m))-2.5}" y="${y(1/k)}" width="5" height="${B0-y(1/k)}" fill="none" stroke="#8b8b95" stroke-width=".8" stroke-dasharray="2 2"/>`;            // dashed outline: the chord as written
  for(const m of ns)for(let k=1;k<=H&&k*hz(m)<max;k++)g+=`<rect x="${X(k*hz(m))-1.5}" y="${y(1/k)}" width="3" height="${B0-y(1/k)}" fill="${col(m)}"/>`;
  const step=[20,50,100,200,500].find(t=>max/t<9)||1000;for(let f=0;f<=max;f+=step)g+=`<path d="M${X(f)} ${B0}v4" stroke="#9b9ba3"/><text x="${X(f)}" y="${B0+16}" fill="#9b9ba3" text-anchor="middle">${f}</text>`;
  return`<svg viewBox="0 0 ${W} ${B0+20}" role="img" aria-label="Spectrum of ${ns.map(nm).join(' ')}"><path d="M14 ${B0}H${W-14}" stroke="#9b9ba3"/>${g}<text x="${W-2}" y="${B0-5}" fill="#9b9ba3" text-anchor="end">Hz</text></svg>`}
let ac,src;function hush(){try{src?.stop()}catch{}src=null}
async function sound(ns){hush();if(window.singAlong?.on())return;if(!au.paused)au.pause();ac=ac||new AudioContext();await ac.resume();hush();const sr=ac.sampleRate,d=tone(ns,sr,2),b=ac.createBuffer(1,d.length,sr);b.copyToChannel(d,0);src=ac.createBufferSource();src.buffer=b;src.connect(ac.destination);src.start()}
function tone(ns,sr,len){const n=Math.floor(sr*len),o=new Float32Array(n);for(const m of ns)for(let k=1;k<=H;k++){const w=2*Math.PI*k*hz(m)/sr;for(let i=0;i<n;i++)o[i]+=Math.sin(w*i)/k}for(let i=0;i<n;i++)o[i]*=.09*Math.min(1,i/(sr*.03),(n-i)/(sr*.12));return o} // one loudness per note, never evened out
// --- the popup
const beat=s=>{const p=place(s.a+1e-4).b,v=+(s.a-p.q+1).toFixed(2);return`Bar ${p.n}, beat ${v}`},n2=x=>Math.max(0,x).toFixed(2);
function show(s,e){openAt=s;const t=tries(s),up=moved(s.ns),here=rough(s.ns),there=rough(up),L=lim(s.g.k),meant=get('meant',[]).includes(s.key);
  const C=[{say:'As written',ns:s.ns,r:here,c:s.c},{say:`Same chord from ${nm(REF)}, to compare`,ns:up,r:there,c:0,ref:1},...t];s.all=uniq([...s.ns,...C.flatMap(x=>x.ns)]);
  const x=hz(s.ns[1])-hz(s.ns[0]),b=band(hz(s.ns[0])),worst=[];for(let i=0;i<s.ns.length;i++)for(let j=0;j<i;j++)for(const[v,p,q]of pairs(s.ns[j],s.ns[i]))worst.push([v/UNIT,s.ns[j],p,s.ns[i],q]);worst.sort((a,c)=>c[0]-a[0]);
  box.innerHTML=`<div class="uh"><b>${beat(s)}: ${s.ns.map(m=>`<i style="color:${COLS[s.all.indexOf(m)%COLS.length]}">${nm(m)}</i>`).join(' ')}</b><small>${s.g.k==='voices'?s.g.st.map(v=>v.name.replace(/^\d+ /,'')).join(' with '):s.g.st[0].name.replace(/^\d+ /,'')+' alone'}</small><button class="ux" aria-label="Close">✕</button></div>
  <div id="uPlot"></div><small class="cap2">Yellow: one ear band from the lowest note. Dotted: a quarter of it, the roughest place. Purple: harmonics that clash, darker for more. Dashed outlines: the chord as written.</small>
  <div class="ul"><span></span><small>roughness</small><small>extra from<br>sitting low</small>${C.map((c,i)=>`<button data-i="${i}">▶ ${c.say}${c.note?` <small>(${c.note})</small>`:''}</button><span>${n2(c.r)}</span><span class="${c.c<L?'':'hi'}">${n2(c.c)}</span>`).join('')}</div>
  ${t.length?`<small>Trying only plays it. Nothing in the score changes. ${s.g.k==='piano'?'The bass note always stays.':`${s.g.tune.name.replace(/^\d+ /,'')} always stays.`}</small>`:'<small>No simple change (an octave, a unison, or leaving a note out) helps here.</small>'}
  <div class="uf"><button id="uMeant">${meant?'Show the squiggle again':'I meant that'}</button></div>
  <details ${get('dots',false)?'open':''}><summary>⋯ The exact rule</summary>
  <p><b>Squiggle:</b> extra roughness from sitting low ≥ <input id="uLim" type="number" step="${s.g.k==='voices'?.1:.5}" min="0" value="${L}" aria-label="Threshold"> for ${s.g.k==='voices'?'voices':'pianos'}. This number is a choice, not science.</p>
  <p><b>Extra</b> = <i>R</i>(this chord) − <i>R</i>(same chord with ${nm(REF)} as its lowest note)<br>= ${here.toFixed(2)} − ${there.toFixed(2)} = <b>${s.c.toFixed(2)}</b></p>
  <p><b>Roughness</b> <i>R</i> = the sum, over every two harmonics from different notes, of<br>min(<i>a</i>₁, <i>a</i>₂) · (e<sup>−3.51 <i>s d</i></sup> − e<sup>−5.75 <i>s d</i></sup>)<br><i>d</i> = the gap in Hz, <i>s</i> = 0.24 / (0.0207 · lower Hz + 18.96), <i>a</i> = 1/<i>n</i> for harmonic <i>n</i>, ${H} harmonics a note. Unit: A3 with C♯4 = 1. (Sethares)</p>
  <p><b>Worst pairs here:</b> ${worst.slice(0,3).map(w=>`${nm(w[1])} H${w[2]} with ${nm(w[3])} H${w[4]}: ${w[0].toFixed(2)}`).join('; ')}</p>
  <p><b>Lowest two notes:</b> <i>x</i> = gap ÷ band = ${x.toFixed(0)} Hz ÷ ${b.toFixed(0)} Hz = ${(x/b).toFixed(2)}. Roughest near ¼.</p>
  <p><b>Music Theory 1:</b> wide spacing at the bottom of a chord, close spacing at the top.</p>
  <p><b>Leaves out:</b> how long the notes last (the squiggle is as long as they are), the pedal, loudness, vowels, voices against piano, and how anyone really sounds. The sounds are plain tones.</p></details>`;
  box.hidden=false;const pick=(i,play)=>{shown=C[i];$('uPlot').innerHTML=plot(C[i].ns,s.ns,s);box.querySelectorAll('[data-i]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.i===i));if(play)sound(C[i].ns)};pick(0);
  box.querySelectorAll('[data-i]').forEach(b=>b.onclick=()=>pick(+b.dataset.i,true));box.querySelector('.ux').onclick=close;
  $('uMeant').onclick=()=>{const m=new Set(get('meant',[]));meant?m.delete(s.key):m.add(s.key);put('meant',[...m]);close();paint()};
  box.querySelector('details').ontoggle=e=>{put('dots',e.target.open);fit()};$('uLim').onchange=e=>{const v=+e.target.value;if(!(v>=0)||e.target.value==='')return;put('lim',{...get('lim',{}),[s.g.k]:v});paint()};
  const at={x:e.clientX,y:e.clientY};fit=()=>{const w=box.offsetWidth,h=box.offsetHeight;box.style.left=Math.max(6,Math.min(innerWidth-w-6,at.x-w/2))+'px';box.style.top=Math.max(6,at.y+16+h<innerHeight?at.y+16:at.y-h-16>6?at.y-h-16:innerHeight-h-6)+'px'};fit()}
let fit=()=>{};function close(){hush();box.hidden=true;openAt=null}
const css=document.createElement('style');css.textContent=`#paper #ugly{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;overflow:visible}#ugly g{pointer-events:auto;cursor:pointer}#ugly g:hover path{stroke:#fff}.picking #ugly g{cursor:inherit}
#uglyBox{position:fixed;z-index:20;width:min(470px,calc(100vw - 12px));max-height:calc(100vh - 12px);overflow:auto;background:#26262a;border:1px solid ${PURPLE};border-radius:12px;padding:10px 12px;box-shadow:0 8px 30px #000a;font-size:14px;cursor:default}#uglyBox small{color:var(--dim)}#uglyBox i{font-style:normal}#uglyBox p i{font-style:italic}
.uh{display:flex;gap:8px;align-items:baseline}.uh b{font-size:16px}.uh small{flex:1}.ux{border:0;padding:2px 6px}#uPlot svg{display:block;width:100%;height:auto;font:11px -apple-system,sans-serif}.cap2{display:block;margin-bottom:6px}
.ul{display:grid;grid-template-columns:1fr auto auto;gap:4px 10px;align-items:center;margin-bottom:4px}.ul button{text-align:left}.ul button[aria-pressed=true]{border-color:#fff}.ul small{text-align:right;line-height:1.15}.ul button small{text-align:left}.ul span{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}.ul .hi{color:${PURPLE}}.uf{margin:8px 0 4px}#uglyBox details p{margin:7px 0}#uglyBox summary{cursor:pointer;color:var(--dim)}#uglyBox input{width:64px;padding:1px 6px}
#uglyL{white-space:nowrap;display:inline-flex;gap:6px;align-items:center}#uglyL input{width:auto;margin:0;accent-color:${PURPLE}}#uglyN{display:block;line-height:1.1;color:${PURPLE};font-variant-numeric:tabular-nums}`;document.head.append(css);
const box=document.createElement('div');box.id='uglyBox';box.hidden=true;box.setAttribute('role','dialog');box.setAttribute('aria-label','Why this is rough');document.body.append(box);
const lab=document.createElement('label');lab.id='uglyL';lab.title='Purple squiggles under chords that are rough because they sit low. Click one to see why.';lab.innerHTML='<input type="checkbox" id="uglyOn"><span>Rough spots<small id="uglyN"></small></span>';document.querySelector('header').insertBefore(lab,$('board'));
$('uglyOn').onchange=e=>{put('on',e.target.checked);e.target.blur();close();paint()};
addEventListener('keydown',e=>{if(box.hidden)return;if(e.key==='Escape'){e.stopImmediatePropagation();close()}else if(box.contains(e.target)&&e.target.id==='uLim')e.stopImmediatePropagation()},true);
addEventListener('pointerdown',e=>{if(!box.hidden&&!box.contains(e.target)&&!layer.contains(e.target))close()},true);
window.ugly={drawn,spots:()=>spots,cost,rough,tries,show,tone,shown:()=>shown}})();
