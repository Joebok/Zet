"""Deterministic, self-contained HTML animation player compiler."""
import base64
import html
import json
from dataclasses import asdict


def compile_html(resolved_animation, audio_url=None, volume=1.0, video_export=False, scene_preview=False, endpoint_preview=False, audio_tail_ms=0) -> bytes:
    shots=[]
    for shot in resolved_animation.shots:
        asset=resolved_animation.assets[shot["source_id"]]
        art=asset.get("artwork_data_url")
        if not art: raise ValueError("Resolved artwork is missing.")
        text={} if endpoint_preview else {key:asset["text_data_urls"][key] for key in asset.get("text_layers",{}) if key in asset.get("text_data_urls",{})}
        shots.append({**shot,"art":art,"text_images":text,"text_ids":list(text)})
    data=json.dumps({"lyrics":resolved_animation.lyrics,"audio":audio_url,"volume":volume,"name":resolved_animation.name,"width":resolved_animation.aspect_width,"height":resolved_animation.aspect_height,"duration":resolved_animation.duration_ms+audio_tail_ms,"visualDuration":resolved_animation.duration_ms,"audioTailMs":audio_tail_ms,"shots":shots,"transitions":resolved_animation.transitions},sort_keys=True,separators=(",",":"),ensure_ascii=False).replace("</","<\\/")
    source=r'''<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITLE__</title><style>
*{box-sizing:border-box}body{margin:0;background:#171717;color:#fff;font:16px system-ui,sans-serif;display:grid;min-height:100vh;place-items:center}.player{width:min(96vw,1200px)}canvas{display:block;width:100%;aspect-ratio:__RATIO__;background:#000}.controls{display:flex;gap:.5rem;align-items:center;padding:.5rem 0;flex-wrap:wrap}button,input,select{font:inherit}button{background:#333;color:white;border:1px solid #777;border-radius:.35rem;padding:.35rem .65rem}input[type=range]{flex:1;min-width:150px}output{font-variant-numeric:tabular-nums}.error{color:#ffb0a0}
</style><main class="player"><canvas aria-label="Animation playback"></canvas><div class="controls"><button id="play">Play</button><button id="restart">Restart</button><button id="prev">Previous shot</button><button id="next">Next shot</button><input id="seek" type="range" min="0" max="__DURATION__" value="0" aria-label="Seek"><output id="time">0:00 / 0:00</output><select id="speed" aria-label="Playback speed"><option>0.5</option><option selected>1</option><option>1.5</option><option>2</option></select><label><input id="loop" type="checkbox"> Loop</label><button id="full">Fullscreen</button></div><p id="error" class="error" role="status"></p></main><script>
const A=__DATA__,canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d'),seek=document.querySelector('#seek'),timeOut=document.querySelector('#time'),play=document.querySelector('#play'),err=document.querySelector('#error');let images=new Map(),t=0,playing=false,last=0,raf=0;
function image(url){if(!images.has(url)){const im=new Image();im.src=url;images.set(url,im)}return images.get(url)}
const all=[];for(const s of A.shots){all.push(image(s.art));for(const u of Object.values(s.text_images||{}))all.push(image(u))}
Promise.all(all.map(im=>new Promise((ok,no)=>{if(im.complete&&im.naturalWidth)return ok();im.onload=ok;im.onerror=()=>no(Error('An embedded scene image could not be decoded.'))}))).then(draw).catch(e=>err.textContent=e.message);
function fit(){const dpr=window.devicePixelRatio||1,w=canvas.clientWidth,h=canvas.clientHeight;if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}ctx.setTransform(dpr,0,0,dpr,0,0);return[w,h]}
function state(keys,at,fields,defaults){if(!keys?.length)return defaults;if(at<=keys[0].time_ms)return Object.fromEntries(fields.map(k=>[k,keys[0][k]]));if(at>=keys.at(-1).time_ms)return Object.fromEntries(fields.map(k=>[k,keys.at(-1)[k]]));for(let i=0;i<keys.length-1;i++){let a=keys[i],b=keys[i+1];if(at>=a.time_ms&&at<=b.time_ms){let u=(at-a.time_ms)/(b.time_ms-a.time_ms);if((a.easing||'linear')==='ease-in-out')u=u*u*(3-2*u);if(a.easing==='step')u=0;return Object.fromEntries(fields.map(k=>[k,a[k]+(b[k]-a[k])*u]))}}return defaults}
function opacity(keys,at){return state(keys,at,['opacity'],{opacity:1}).opacity}
function camera(s,at){
 // Clamp keyframe framing before interpolation so each axis follows the same path.
 // Target coordinates include zoom, making translation and scale linear together.
 const keys=s.camera_mode==='target'?(s.camera||[]).map(k=>({...k,x:Math.max(.5,Math.min(k.zoom-.5,k.x*k.zoom)),y:Math.max(.5,Math.min(k.zoom-.5,k.y*k.zoom))})):s.camera;
 return state(keys,at,['x','y','zoom'],{x:.5,y:.5,zoom:1});
}
function paintShot(ctx,s,local,w,h){const im=image(s.art),scale=Math.min(w/im.naturalWidth,h/im.naturalHeight),baseW=im.naturalWidth*scale,baseH=im.naturalHeight*scale,cam=camera(s,local);let dw=baseW*cam.zoom,dh=baseH*cam.zoom,x=(w-dw)/2+(0.5-cam.x)*dw,y=(h-dh)/2+(0.5-cam.y)*dh;if(s.camera_mode==='target'){x=w/2-cam.x*baseW;y=h/2-cam.y*baseH;}ctx.globalAlpha=1;if(s.camera_mode==='target'){ctx.save();ctx.beginPath();ctx.rect((w-baseW)/2,(h-baseH)/2,baseW,baseH);ctx.clip();}ctx.drawImage(im,x,y,dw,dh);for(const id of s.text_ids||[]){const ti=image(s.text_images[id]),op=opacity(s.text?.[id],local);ctx.globalAlpha=op;ctx.drawImage(ti,x,y,dw,dh)}if(s.camera_mode==='target')ctx.restore();ctx.globalAlpha=1}
const shotCanvas=document.createElement('canvas'),shotCtx=shotCanvas.getContext('2d');
function renderShot(s,local,w,h,alpha=1){
 if(alpha<=0)return;
 if(alpha===1){ctx.fillStyle='#000';ctx.fillRect(0,0,w,h);paintShot(ctx,s,local,w,h);return;}
 // Transition the complete scene, including its black bars, as one opaque frame.
 if(shotCanvas.width!==canvas.width||shotCanvas.height!==canvas.height){shotCanvas.width=canvas.width;shotCanvas.height=canvas.height;}
 shotCtx.setTransform(1,0,0,1,0,0);shotCtx.globalAlpha=1;shotCtx.fillStyle='#000';shotCtx.fillRect(0,0,shotCanvas.width,shotCanvas.height);
 const dpr=window.devicePixelRatio||1;shotCtx.setTransform(dpr,0,0,dpr,0,0);
 paintShot(shotCtx,s,local,w,h);
 ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=alpha;ctx.drawImage(shotCanvas,0,0);ctx.restore();
}
function draw(){const[w,h]=fit();ctx.fillStyle='#000';ctx.fillRect(0,0,w,h);if(A.shots.length&&(!A.audioTailMs||t<A.visualDuration)){const first=A.shots[0],lastShot=A.shots.at(-1),opening=A.transitions[0],closing=A.transitions.at(-1);if(t<first.start_ms){const u=opening.duration_ms?t/opening.duration_ms:1;if(opening.type!=='cut'){ctx.fillStyle=opening.type==='fade-through-white'?'#fff':'#000';ctx.fillRect(0,0,w,h)}renderShot(first,0,w,h,opening.type==='cut'?1:u)}else if(t>=lastShot.end_ms){const u=closing.duration_ms?Math.min(1,(t-lastShot.end_ms)/closing.duration_ms):1;if(closing.type!=='cut'){ctx.fillStyle=closing.type==='fade-through-white'?'#fff':'#000';ctx.fillRect(0,0,w,h)}renderShot(lastShot,lastShot.duration_ms,w,h,closing.type==='cut'?1:1-u)}else{let ix=A.shots.findIndex(s=>t>=s.start_ms&&t<s.end_ms);if(ix<0)ix=A.shots.findLastIndex(s=>s.end_ms<=t);let s=A.shots[ix],local=Math.min(s.duration_ms,Math.max(0,t-s.start_ms)),tr=s.transition,d=tr.duration_ms||0,next=A.shots[ix+1];if(next&&tr.type!=='cut'&&d&&t>=s.end_ms-d){let u=(t-(s.end_ms-d))/d;if(tr.type==='dissolve'){renderShot(s,local,w,h,1);renderShot(next,Math.max(0,t-next.start_ms),w,h,u)}else{ctx.fillStyle=tr.type==='fade-through-white'?'#fff':'#000';ctx.fillRect(0,0,w,h);renderShot(s,local,w,h,Math.max(0,1-2*u));renderShot(next,Math.max(0,t-next.start_ms),w,h,Math.max(0,2*u-1))}}else renderShot(s,local,w,h)}}if(!A.audioTailMs||t<A.visualDuration)drawLyrics(w,h);seek.value=t;timeOut.textContent=fmt(t)+' / '+fmt(A.duration)}
function lyricState(at,w,h){
 if(!A.lyrics?.enabled)return null;
 const verses=A.lyrics.verses,size=h*.045,padding=size*.06;
 const fade=u=>{u=Math.max(0,Math.min(1,u));return u*u*(3-2*u)};
 for(let vi=0;vi<verses.length;vi++){
  const v=verses[vi],first=v.lines[0].start_ms,prev=vi?verses[vi-1].end_ms:0,next=verses[vi+1]?.lines[0].start_ms??Infinity;
  const entrance=vi&&first-prev<1000?0:Math.min(300,first,Math.max(0,(first-prev)/2));
  const hold=Number.isFinite(next)&&next-v.end_ms<1000;
  const exit=hold?0:Math.min(250,Math.max(0,(next-v.end_ms)/2),Math.max(0,A.visualDuration-v.end_ms));
  if(at<first-entrance||at>=(hold?next:v.end_ms+exit))continue;
  const index=Math.max(0,v.lines.findLastIndex(l=>l.start_ms<=at)),line=v.lines[index];
  const end=v.lines[index+1]?.start_ms??v.end_ms;
  const progress=Math.max(0,Math.min(1,(at-line.start_ms)/(end-line.start_ms)));
  const alpha=at<first?fade((at-first+entrance)/entrance):at>=v.end_ms&&!hold?1-fade((at-v.end_ms)/exit):1;
  ctx.save();ctx.font=`600 ${size}px system-ui,sans-serif`;
  const width=ctx.measureText(line.text).width;ctx.restore();
  const usable=Math.max(0,w*.95-2*padding);
  return {text:line.text,x:width<=usable?(w-width)/2:w*.025+padding-(width-usable)*progress,alpha,size};
 }return null;
}
function drawLyrics(w,h){
 const lyric=lyricState(t,w,h);if(!lyric)return;
 ctx.save();ctx.globalAlpha=lyric.alpha;ctx.font=`600 ${lyric.size}px system-ui,sans-serif`;
 ctx.beginPath();ctx.rect(w*.025,h*.89,w*.95,h*.095);ctx.clip();ctx.fillStyle='rgba(0,0,0,.5)';ctx.fillRect(0,h*.89,w,h*.095);
 ctx.textAlign='left';ctx.textBaseline='middle';ctx.lineWidth=lyric.size*.12;ctx.strokeStyle='#111';ctx.fillStyle='#fff';
 ctx.strokeText(lyric.text,lyric.x,h*.94);ctx.fillText(lyric.text,lyric.x,h*.94);ctx.restore();
}
function fmt(ms){return Math.floor(ms/60000)+':'+String(Math.floor(ms/1000)%60).padStart(2,'0')}
const audio=A.audio?new Audio(A.audio):null;let ready=!audio,pending=false,generation=0;
if(audio){audio.volume=A.volume;audio.preload='auto';audio.onloadedmetadata=()=>{ready=Number.isFinite(audio.duration);if(ready&&A.audioTailMs){A.duration=Math.max(A.visualDuration,Math.ceil(audio.duration*1000))+A.audioTailMs;seek.max=A.duration;draw();}};audio.onerror=()=>{err.textContent='The soundtrack could not be decoded. Use a playable FLAC (recommended), MP3 or PCM WAV.';stop()};audio.onended=()=>{t=Math.min(A.duration,Math.max(t,audio.duration*1000));last=0};}
const audioMetadata=audio?new Promise(resolve=>{if(audio.readyState>=1||audio.error)resolve();else{audio.addEventListener('loadedmetadata',resolve,{once:true});audio.addEventListener('error',resolve,{once:true});}}):Promise.resolve();
function stop(){generation++;playing=false;pending=false;audio?.pause();cancelAnimationFrame(raf);last=0;play.textContent='Play'}
async function start(){if(pending)return;const token=++generation;pending=true;err.textContent='';try{if(t>=A.duration)t=0;if(audio){if(!ready)throw Error('Soundtrack is still loading or cannot be decoded.');audio.playbackRate=Number(document.querySelector('#speed').value);audio.currentTime=Math.min(t/1000,audio.duration);if(t<audio.duration*1000)await audio.play();}if(token!==generation)return;playing=true;play.textContent='Pause';last=0;raf=requestAnimationFrame(frame);}catch(e){if(token===generation){stop();err.textContent=e.message;}}finally{if(token===generation)pending=false;}}
function jump(value){const resume=playing||pending;stop();t=Math.max(0,Math.min(A.duration,value));if(audio&&ready)audio.currentTime=Math.min(t/1000,audio.duration);draw();if(resume)start()}
function frame(now){if(!playing)return;const rate=Number(document.querySelector('#speed').value);if(audio&&t<audio.duration*1000&&!audio.ended){t=audio.currentTime*1000;}else if(last)t+=(now-last)*rate;last=now;if(t>=A.duration){if(document.querySelector('#loop').checked){jump(0);return;}t=A.duration;stop();}draw();if(playing)raf=requestAnimationFrame(frame)}
play.onclick=()=>{if(playing||pending)stop();else start()};document.querySelector('#restart').onclick=()=>jump(0);seek.oninput=()=>jump(Number(seek.value));document.querySelector('#prev').onclick=()=>{const s=[...A.shots].reverse().find(x=>x.start_ms<t-1);jump(s?.start_ms||0)};document.querySelector('#next').onclick=()=>{const s=A.shots.find(x=>x.start_ms>t);if(s)jump(s.start_ms)};document.querySelector('#speed').onchange=()=>{if(audio)audio.playbackRate=Number(document.querySelector('#speed').value);last=0};
document.querySelector('#full').onclick=()=>canvas.requestFullscreen?.();document.addEventListener('visibilitychange',()=>{if(document.hidden&&(playing||pending))stop()});window.onresize=draw;new ResizeObserver(()=>parent.postMessage({type:'zet-animation-preview-height',height:Math.ceil(document.querySelector('.player').getBoundingClientRect().height)+4},'*')).observe(document.querySelector('.player'));document.onkeydown=e=>{if(e.target.matches('input,select,button'))return;if(e.code==='Space'){e.preventDefault();play.click()}else if(e.code==='ArrowRight'){jump(t+5000)}else if(e.code==='ArrowLeft'){jump(t-5000)}};draw();
</script></html>'''
    source=source.replace("__TITLE__",html.escape(resolved_animation.name)).replace("__RATIO__",f"{resolved_animation.aspect_width:g}/{resolved_animation.aspect_height:g}").replace("__DURATION__",str(resolved_animation.duration_ms+audio_tail_ms)).replace("__DATA__",data)
    if endpoint_preview:
        # Use the production image, keyframe and camera functions without playback.
        script = source.split('<script>', 1)[1].split('const shotCanvas', 1)[0]
        script += """
function draw(){document.querySelectorAll('canvas').forEach((surface,i)=>{
 const w=surface.clientWidth,h=w*A.height/A.width,dpr=window.devicePixelRatio||1;
 surface.style.height=h+'px';surface.width=Math.round(w*dpr);surface.height=Math.round(h*dpr);
 const context=surface.getContext('2d');context.setTransform(dpr,0,0,dpr,0,0);
 context.fillStyle='#000';context.fillRect(0,0,w,h);
 paintShot(context,{...A.shots[0],text_ids:[]},i?A.shots[0].duration_ms:0,w,h);
});parent.postMessage({type:'zet-animation-preview-height',height:Math.ceil(document.body.getBoundingClientRect().height)},'*');}
new ResizeObserver(()=>{if(all.every(im=>im.complete&&im.naturalWidth))draw();}).observe(document.body);
</script></html>"""
        return ("<!doctype html><html><meta charset='utf-8'><style>"
                "*{box-sizing:border-box}body{margin:0;background:transparent;color:#17212b;font:14px system-ui;display:grid;grid-template-columns:1fr 1fr;gap:8px}figure{margin:0;min-width:0}figcaption{text-align:center;margin-bottom:4px}canvas{display:block;width:100%;border:1px solid #86efac}.error{grid-column:1/-1;color:#b42318}"
                "</style><figure><figcaption>Start</figcaption><canvas aria-label='Start crop'></canvas></figure>"
                "<figure><figcaption>End</figcaption><canvas aria-label='End crop'></canvas></figure><p id='error' class='error' role='status'></p><script>"
                + script).encode('utf-8')
    if scene_preview:
        source = source.replace('</style>', '''body{display:block;min-height:0;height:100vh;overflow:hidden}.player{width:100%;height:100%;display:grid;grid-template-rows:minmax(0,1fr) 44px}.scene-viewport{display:grid;place-items:center;overflow:hidden;background:#000}.controls{padding:3px;justify-content:center}.controls>*{display:none}.controls #play,.controls #restart{display:block;font-size:12px}.error{position:absolute;top:0;font-size:12px}canvas{aspect-ratio:auto}</style>''')
        source = source.replace('<canvas aria-label="Animation playback"></canvas>', '<div class="scene-viewport"><canvas aria-label="Scene zoom preview"></canvas></div>')
        source = source.replace("play.textContent='Play'", "play.textContent=t>=A.duration?'Replay':'Play'")
        source = source.replace('</script></html>', '''
const viewport=document.querySelector('.scene-viewport');
function sizeScene(){const ratio=A.width/A.height,w=Math.min(viewport.clientWidth,viewport.clientHeight*ratio);canvas.style.width=w+'px';canvas.style.height=(w/ratio)+'px';draw();}
new ResizeObserver(sizeScene).observe(viewport);sizeScene();
Promise.all(all.map(im=>im.decode())).then(()=>{sizeScene();start();}).catch(e=>err.textContent=e.message);
</script></html>''')
    if video_export:
        source=source.replace("</script></html>", """if(new URLSearchParams(location.search).has('video-export')){
document.querySelector('.player').style.width='1920px';canvas.style.width='1920px';canvas.style.aspectRatio='16/9';document.querySelector('.controls').remove();document.querySelector('.error').remove();window.__zetVideoReady=false;
window.__zetVideoDurationMs=()=>A.duration;
window.__zetRenderFrame=async ms=>{t=ms;draw();await new Promise(requestAnimationFrame);};
Promise.all([Promise.all(all.map(im=>im.decode())),document.fonts.ready,A.audioTailMs?audioMetadata:Promise.resolve()]).then(()=>{if(A.audioTailMs&&audio&&!ready)throw Error('Soundtrack metadata could not be decoded.');window.__zetVideoReady=true;draw();}).catch(e=>{document.body.dataset.videoError=e.message;});
}</script></html>""")
    return source.encode("utf-8")
