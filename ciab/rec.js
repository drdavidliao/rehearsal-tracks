// Record, on the player and the board: the server does the recording, so it goes on if this page is closed or changed.
(()=>{const $=i=>document.getElementById(i),box=$('demo'),btn=$('rec');
box.innerHTML='<span id="lev" hidden><i></i></span><span id="recSay" role="status"></span><audio id="back" controls hidden></audio>';
const css=document.createElement('style');css.textContent='#demo{flex-basis:100%;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}#demo[hidden]{display:none}#back{height:34px;max-width:100%}#rec.on{border-color:var(--hot);color:var(--hot);font-weight:600}#lev{width:110px;height:8px;border-radius:4px;background:#8884;overflow:hidden}#lev i{display:block;height:100%;width:0;background:var(--hot)}#lev[hidden],#back[hidden]{display:none}';document.head.append(css);
let on=false,shown=null,here=false,timer;const send=b=>fetch('/rec',{method:'POST',body:JSON.stringify(b)}).then(r=>r.json()),clock=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
function show(s){on=s.on;if(s.sing){on=false;btn.disabled=true;return}btn.disabled=false;btn.textContent=on?'Stop recording':'Record talking';btn.className=on?'on':'';$('lev').hidden=!on;
  if(on){here=true;box.hidden=false;$('back').pause();$('back').hidden=true;$('lev').firstChild.style.width=Math.max(0,100+32*Math.log10(s.level+1e-6))+'%';
    $('recSay').textContent=s.waiting?'Starting the microphone. If the Mac asks, allow it.':`Recording ${clock(s.seconds)} from ${s.device}${s.silent?'. The microphone is hearing nothing: check it before you go on.':''}`}
  else if(s.error){box.hidden=false;$('recSay').textContent=s.error}
  else if(s.saved&&here&&shown!==s.saved.name){shown=s.saved.name;box.hidden=false;$('recSay').textContent=`Saved, ${clock(s.saved.seconds)}.`;$('back').src='/rec/last?'+encodeURIComponent(shown);$('back').hidden=false}}
async function poll(){clearTimeout(timer);try{show(await(await fetch('/rec')).json())}catch(e){if(on)$('recSay').textContent='The server is not answering. What was recorded so far is on disk.'}timer=setTimeout(poll,on?150:2000)}
btn.onclick=async()=>{btn.blur();btn.disabled=true;try{show(await send({do:on?'stop':'start'}))}catch(e){box.hidden=false;$('recSay').textContent='The server is not answering. Ask Claude to start it again.'}btn.disabled=false;poll()};
window.recNote=n=>{if(on)send({note:n}).catch(()=>{})};poll()})();
