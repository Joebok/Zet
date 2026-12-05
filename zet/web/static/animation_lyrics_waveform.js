/** Waveform presentation only. The lyric dialog owns draft edits and history. */
export function createLyricWaveform({host,audio,url,getMarks,select,commit,signal,play}) {
  host.className='lyrics-waveform';
  host.innerHTML='<p data-wave-status role="status">Loading waveform...</p><div data-wave-ui hidden><canvas data-overview height="60" aria-label="Whole song overview"></canvas><div class="lyrics-actions"><button data-pan="-1">Earlier</button><button data-zoom="2">Zoom in</button><button data-zoom="0.5">Zoom out</button><button data-pan="1">Later</button></div><p data-window></p><div class="lyrics-wave-detail"><canvas height="140" aria-label="Soundtrack detail"></canvas><div data-handles></div></div><div class="lyrics-position-row"><label>Position<input aria-label="Playback position in seconds" data-seek type="number" min="0" step="0.001"></label><button data-pause>Pause</button></div><label>Volume<input data-volume type="range" min="0" max="1" step="0.01" value="1"></label></div>';
  const q=s=>host.querySelector(s),overview=q('[data-overview]'),detail=q('.lyrics-wave-detail canvas'),handles=q('[data-handles]');
  const lifetime=new AbortController();
  let total=0,start=0,span=0,peaks=null,disposed=false,frame=0,drag=null,context,pendingCenter=false;
  const time=t=>`${Math.floor(t/60)}:${(t%60).toFixed(3).padStart(6,'0')}`;
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  function waveform(canvas,from,length) {
    const width=Math.max(1,Math.round(canvas.getBoundingClientRect().width));
    canvas.width=width; const ctx=canvas.getContext('2d'),height=canvas.height;
    ctx.clearRect(0,0,width,height);ctx.fillStyle=getComputedStyle(host).getPropertyValue('--primary').trim()||'#4263eb';
    for(let x=0;x<width;x++){
      const a=Math.floor((from+x/width*length)/total*peaks.length),b=Math.max(a+1,Math.ceil((from+(x+1)/width*length)/total*peaks.length));
      let peak=0;for(let i=a;i<Math.min(b,peaks.length);i++)peak=Math.max(peak,peaks[i]);
      ctx.fillRect(x,height*(1-peak)/2,1,Math.max(1,height*peak));
    }
    ctx.fillStyle='#d93838';const x=(audio.currentTime-from)/length*width;ctx.fillRect(x,0,2,height);
    if(canvas===overview){ctx.strokeStyle='#d93838';ctx.strokeRect(start/total*width,1,span/total*width,height-2);}
  }
  function paint(){if(!peaks||disposed)return;waveform(overview,0,total);waveform(detail,start,span);}
  function render(){
    if(!peaks||disposed)return;
    start=clamp(start,0,Math.max(0,total-span));paint();
    q('[data-window]').textContent=`${time(start)} to ${time(start+span)}`;
    handles.replaceChildren();
    getMarks().forEach((m,i)=>{
      if(m.time===null||m.time/1000<start||m.time/1000>start+span)return;
      const button=document.createElement('button');button.type='button';button.className='lyrics-wave-marker';
      button.classList.toggle('is-selected',m.selected);button.classList.toggle('is-end',m.end);
      button.style.left=`${(m.time/1000-start)/span*100}%`;button.style.top='0px';
      button.textContent=`${m.label} ${time(m.time/1000)}`;button.title=m.text;
      button.setAttribute('aria-label',`${m.text}, ${time(m.time/1000)}. Drag to adjust; use saved seconds for keyboard entry.`);
      button.dataset.marker=i;
      button.onclick=()=>{if(!drag)select(i);};
      const line=document.createElement('span');line.className='lyrics-wave-line';line.classList.toggle('is-end',m.end);line.style.left=button.style.left;line.dataset.line=i;line.setAttribute('aria-hidden','true');handles.append(line,button);
    });
  }
  const seek=t=>{audio.currentTime=clamp(t,0,total);paint();};
  function at(event,canvas,from,length){const r=canvas.getBoundingClientRect();return from+clamp((event.clientX-r.left)/r.width,0,1)*length;}
  const surface=q('.lyrics-wave-detail');
  surface.onpointerdown=e=>{
    if(e.button!==0||!peaks)return;
    if(drag)return;surface.focus({preventScroll:true});
    const marker=e.target.closest('[data-marker]');
    if(marker){audio.pause();const index=Number(marker.dataset.marker);select(index);drag={index,time:getMarks()[index].time,pointerId:e.pointerId};}
    else drag={index:null,x:e.clientX,start,span,width:detail.getBoundingClientRect().width,panned:false,pointerId:e.pointerId};
    surface.setPointerCapture(e.pointerId);e.preventDefault();

  };
  surface.onpointermove=e=>{
    if(!drag||e.pointerId!==drag.pointerId)return;
    if(drag.index===null){const dx=e.clientX-drag.x;if(Math.abs(dx)>4)drag.panned=true;if(drag.panned){start=drag.start-dx/drag.width*drag.span;surface.classList.add('is-panning');render();}return;}
    const t=at(e,detail,start,span);
    const list=getMarks(),i=drag.index,before=list.slice(0,i).reverse().find(m=>m.time!==null),after=list.slice(i+1).find(m=>m.time!==null);
    const low=before?before.time+1:0,high=Math.min(Math.round(total*1000),after?after.time-1:Infinity);
    if(low>high)return;
    drag.time=clamp(Math.round(t*1000),low,high);
    const handle=handles.querySelector(`[data-marker="${i}"]`);
    const line=handles.querySelector(`[data-line="${i}"]`);if(line)line.style.left=`${(drag.time/1000-start)/span*100}%`;
    if(handle){handle.style.left=`${(drag.time/1000-start)/span*100}%`;handle.textContent=`${getMarks()[i].label} ${time(drag.time/1000)}`;}
    q('[data-wave-status]').textContent=`Proposed time: ${time(drag.time/1000)} (limited by neighboring marks)`;
  };
  function finish(e,cancel=false){
    if(!drag||e.pointerId!==drag.pointerId)return;const saved=drag;drag=null;
    if(surface.hasPointerCapture(e.pointerId))surface.releasePointerCapture(e.pointerId);
    surface.classList.remove('is-panning');
    if(saved.index===null){if(cancel)start=saved.start;else if(!saved.panned){audio.pause();seek(at(e,detail,start,span));}}
    else if(!cancel)commit(saved.index,saved.time);
    q('[data-wave-status]').textContent='';render();
  }
  surface.tabIndex=0;
  surface.onpointerup=e=>finish(e);surface.onpointercancel=e=>finish(e,true);surface.onlostpointercapture=e=>finish(e,true);
  surface.onkeydown=e=>{if(e.key==='Escape'&&drag){e.preventDefault();e.stopPropagation();finish({pointerId:drag.pointerId},true);}};
  overview.onpointerdown=e=>{if(!peaks)return;start=at(e,overview,0,total)-span/2;render();};
  host.querySelectorAll('[data-zoom]').forEach(b=>b.onclick=()=>{const center=start+span/2;span=clamp(span/Number(b.dataset.zoom),Math.min(1,total),total);start=center-span/2;render();});
  host.querySelectorAll('[data-pan]').forEach(b=>b.onclick=()=>{start+=Number(b.dataset.pan)*span/2;render();});
  q('[data-seek]').onchange=e=>{const t=Number(e.target.value);if(Number.isFinite(t))seek(t);};
  const transport=document.createElement('div');transport.className='lyrics-actions';transport.setAttribute('role','group');transport.setAttribute('aria-label','Playback controls');
  transport.innerHTML='<button type="button" data-previous aria-label="Previous marker" title="Previous marker">⏮</button><button type="button" data-pause aria-label="Pause" title="Pause">⏸</button><button type="button" data-wave-play aria-label="Play" title="Play">▶</button><button type="button" data-next-marker aria-label="Next marker" title="Next marker">⏭</button>';
  q('[data-pause]').replaceWith(transport);
  const target=direction=>getMarks().filter(m=>m.time!==null&& (direction<0?m.time<audio.currentTime*1000:m.time>audio.currentTime*1000)).sort((a,b)=>direction<0?b.time-a.time:a.time-b.time)[0];
  function navigation(){q('[data-previous]').disabled=!target(-1);q('[data-next-marker]').disabled=!target(1);}
  function jump(direction){const mark=target(direction);if(!mark)return;seek(mark.time/1000);if(audio.currentTime<start||audio.currentTime>start+span)start=audio.currentTime-span/2;render();tick();}
  q('[data-previous]').onclick=()=>jump(-1);q('[data-next-marker]').onclick=()=>jump(1);
  q('[data-pause]').onclick=()=>audio.pause();q('[data-wave-play]').onclick=()=>play();q('[data-volume]').oninput=e=>{audio.volume=Number(e.target.value);};
  function tick(){cancelAnimationFrame(frame);frame=0;if(disposed)return;if(document.activeElement!==q('[data-seek]'))q('[data-seek]').value=audio.currentTime.toFixed(3);navigation();paint();if(!audio.paused&&!document.hidden)frame=requestAnimationFrame(tick);}
  for(const event of ['play','pause','seeked','timeupdate'])audio.addEventListener(event,tick,{signal:lifetime.signal});
  const observer=new ResizeObserver(render);observer.observe(host);
  function dispose(){if(disposed)return;signal?.removeEventListener('abort',dispose);if(drag)finish({pointerId:drag.pointerId},true);disposed=true;lifetime.abort();observer.disconnect();cancelAnimationFrame(frame);peaks=null;context?.close().catch(()=>{});}
  signal?.addEventListener('abort',dispose,{once:true});
  (async()=>{try{
    if(!url)throw Error('Attach a soundtrack to display its waveform.');
    const response=await fetch(url,{signal:lifetime.signal});if(!response.ok)throw Error('Unable to load soundtrack.');
    const bytes=await response.arrayBuffer();if(disposed)return;
    context=new AudioContext();const buffer=await context.decodeAudioData(bytes);if(disposed)return;
    total=buffer.duration;start=0;span=Math.min(10,total);
    // One peak per millisecond, capped at one million display samples.
    const count=Math.max(1,Math.min(1000000,Math.ceil(total*1000)));peaks=new Float32Array(count);
    for(let channel=0;channel<buffer.numberOfChannels;channel++){
      const data=buffer.getChannelData(channel);
      for(let i=0;i<data.length;i++){const bucket=Math.min(count-1,Math.floor(i/data.length*count));peaks[bucket]=Math.max(peaks[bucket],Math.abs(data[i]));}
    }
    await context.close();context=null;if(disposed)return;
    q('[data-wave-ui]').hidden=false;q('[data-wave-status]').textContent='';audio.controls=false;if(pendingCenter)centerSelection();render();tick();
  }catch(e){if(!disposed){q('[data-wave-status]').textContent=`Waveform unavailable: ${e.message} Playback and numeric timing remain available.`;context?.close().catch(()=>{});}}})();
  function centerSelection(){const mark=getMarks().find(m=>m.selected&&m.time!==null);if(mark)start=mark.time/1000-span/2;pendingCenter=false;}
  return {update(focus=false){if(focus==='center'){if(peaks)centerSelection();else pendingCenter=true;}else if(focus){const mark=getMarks().find(m=>m.selected&&m.time!==null);if(mark&&(mark.time/1000<start||mark.time/1000>start+span))start=mark.time/1000-span/2;}render();navigation();},dispose};
}
