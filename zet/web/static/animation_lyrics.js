import {createLyricWaveform} from './animation_lyrics_waveform.js';
/** Browser-only lyric timing dialog. Persistence belongs to the animation service. */
export function editAnimationLyrics({track, audioId, audioUrl, duration, signal, apply}) {
  const dialog=document.createElement('dialog');
  dialog.className='animation-lyrics-dialog';
  dialog.innerHTML=`<h3>Lyrics</h3><div class="lyrics-workspace"><section class="lyrics-list-pane" aria-label="Lyric timing steps"><h4>Lyrics and marks</h4><div data-rows tabindex="0" aria-label="Lyrics and timestamps"></div></section><section class="lyrics-controls" aria-label="Playback and marking"><p data-next aria-live="polite" aria-atomic="true"></p><audio controls></audio><p data-playback aria-live="polite"></p><div class="lyrics-actions"><button data-play>Play (Right Arrow)</button><button data-rewind>Rewind 3 seconds and play (Left Arrow)</button><button data-mark>Mark line (Space)</button><button data-end>End verse (Space)</button></div><p>Space marks, pauses, and advances Next. At &lt;end verse&gt;, mark after the last sung word.</p><p role="status"></p><p data-warning></p><details data-text><summary>Paste or edit lyrics</summary><p>One phrase per line, with blank lines between verses. Apply text before marking.</p><label>Lyric text<textarea rows="6" aria-label="Lyric text"></textarea></label><button data-parse>Apply text</button></details><details><summary>Timing corrections</summary><button data-undo>Undo last mark</button><label>Shift all times (seconds)<input data-shift type="number" step="0.1" value="0"></label><button data-shift-apply>Shift times</button></details><label><input data-enabled type="checkbox"> Show lyrics</label><div class="lyrics-actions"><button data-save>Save lyrics</button><button data-close>Cancel</button></div></section></div>`;
  document.body.append(dialog);
  const q=s=>dialog.querySelector(s),audio=q('audio');
  const position=document.createElement('p');position.dataset.position='';audio.after(position);
  const corrections=document.createElement('div');corrections.className='lyrics-actions';
  corrections.innerHTML='<button data-clear-from>Clear marks from Next</button><button data-reset>Reset all marks</button><button data-undo>Undo last change</button>';
  q('[data-undo]').remove();q('[role="status"]').before(corrections);
  audio.src=audioUrl||'';
  let value=structuredClone(track||{enabled:false,audio_asset_id:audioId,verses:[]}),selected=0,history=[],saving=false;
  q('textarea').value=value.verses.map(v=>v.lines.map(l=>l.text).join('\n')).join('\n\n');
  q('[data-enabled]').checked=value.enabled;
  q('[data-text]').open=!value.verses.length;
  const marks=()=>value.verses.flatMap(v=>[...v.lines.map(l=>({object:l,key:'start_ms',text:l.text})),{object:v,key:'end_ms',text:'<end verse>'}]);
  const markerLabel=(m,i)=>m.key==='end_ms'?'End':'L'+(i+1);
  const error=text=>{q('.lyrics-controls > [role="status"]').textContent=text;};
  const remember=()=>history.push({value:structuredClone(value),selected});
  const formatTime=time=>`${Math.floor(time/60000)}:${(time%60000/1000).toFixed(3).padStart(6,'0')}`;
  function validTime(list,index,time){
    if(time===null)return true;
    const before=list.slice(0,index).reverse().find(m=>m.object[m.key]!==null),after=list.slice(index+1).find(m=>m.object[m.key]!==null);
    if(!Number.isSafeInteger(time)||time<0||(before&&time<=before.object[before.key])||(after&&time>=after.object[after.key])){
      error(`Time must be nonnegative${before?`, after the preceding mark (${formatTime(before.object[before.key])})`:''}${after?`, before the following mark (${formatTime(after.object[after.key])})`:''}. Existing marks were kept. If the old times are wrong, use Clear marks from Next or Reset all marks, then mark again.`);return false;
    }
    return true;
  }
  let waveform;
  function render(center=false){
    const list=marks();selected=Math.min(selected,list.length);
    q('[data-next]').textContent=selected<list.length?`Next: ${list[selected].text}`:'All marks recorded.';
    q('[data-mark]').disabled=!audioId||!list[selected]||list[selected].key!=='start_ms';
    q('[data-end]').disabled=!audioId||!list[selected]||list[selected].key!=='end_ms';
    q('[data-place]').disabled=!audioId||!list[selected];
    q('[data-undo]').disabled=!history.length;
    q('[data-clear-from]').disabled=!list.slice(selected).some(m=>m.object[m.key]!==null);
    q('[data-reset]').disabled=!list.some(m=>m.object[m.key]!==null);
    q('[data-play]').disabled=q('[data-rewind]').disabled=!audioId;
    const rows=q('[data-rows]'),scroll=rows.scrollTop,focused=document.activeElement?.dataset.timeIndex;
    rows.replaceChildren();
    let previousLine=null;
    list.forEach((m,i)=>{const row=document.createElement('div'),label=document.createElement('label'),input=document.createElement('input'),resume=document.createElement('button');
      const preceding=m.key==='end_ms'?list[i-1]:previousLine,eligible=!preceding||preceding.object[preceding.key]!==null;
      const seek=preceding?preceding.object[preceding.key]/1000:0;
      row.className='lyrics-row';row.classList.toggle('is-next',i===selected);row.classList.toggle('is-marked',m.object[m.key]!==null);
      if(i===selected)row.setAttribute('aria-current','step');
      const state=document.createElement('span');state.className='lyrics-row-state';state.textContent=m.object[m.key]!==null?'✓':'';state.setAttribute('aria-label',m.object[m.key]!==null?'Marked':'Unmarked');
      const caption=document.createElement('span');caption.className='lyrics-row-caption';caption.textContent=markerLabel(m,i);
      resume.setAttribute('aria-label',`${markerLabel(m,i)} ${m.text}`);resume.textContent=m.text;resume.className='lyrics-row-select';resume.disabled=!audioId||!eligible;
      resume.title=eligible?'Mark from here':'Mark the preceding lyric line first.';
      resume.onclick=()=>{audio.pause();audio.currentTime=seek;selected=i;error('');render('center');q(q('[data-mark]').disabled?'[data-end]':'[data-mark]').focus({preventScroll:true});q('.lyrics-controls').scrollTop=0;dialog.scrollTop=0;};
      label.textContent=m.object[m.key]===null?'Saved seconds ':`Saved seconds (${formatTime(m.object[m.key])}) `;input.type='number';input.min='0';input.step='.001';input.dataset.timeIndex=i;input.setAttribute('aria-label',m.text+(m.key==='end_ms'?' time in seconds':' start in seconds'));input.value=m.object[m.key]===null?'':m.object[m.key]/1000;
      input.onchange=()=>{const time=input.value===''?null:Math.round(Number(input.value)*1000);if(!validTime(list,i,time)){input.value=m.object[m.key]===null?'':m.object[m.key]/1000;return;}remember();m.object[m.key]=time;error('');render();};
      label.append(input);const heading=document.createElement('div');heading.className='lyrics-row-heading';heading.append(state,caption,resume);row.append(heading,label);
      if(!eligible){const reason=document.createElement('small');reason.textContent='Mark the preceding lyric line first.';row.append(reason);}
      rows.append(row);if(m.key==='start_ms')previousLine=m;
    });
    rows.scrollTop=scroll;
    if(focused!==undefined)rows.querySelector(`[data-time-index="${focused}"]`)?.focus({preventScroll:true});
    if(center){const row=rows.children[selected];if(row)rows.scrollTop=row.offsetTop-(rows.clientHeight-row.offsetHeight)/2;}
    waveform?.update(center);
    const times=list.map(m=>m.object[m.key]);
    q('[data-warning]').textContent=times.some(t=>t!==null&&t>duration)?'Some lyric marks are beyond the animation endpoint.':value.audio_asset_id!==audioId?'Soundtrack changed. Check lyric timing before saving. Saving adopts this soundtrack.':'';
  }
  q('[data-parse]').onclick=()=>{
    audio.pause();remember();
    const old=value.verses;
    value.verses=q('textarea').value.trim().split(/\n\s*\n/).filter(s=>s.trim()).map((v,vi)=>{
      const texts=v.split('\n').map(s=>s.trim()).filter(Boolean),prior=old[vi];
      return {lines:texts.map((text,i)=>prior?.lines[i]?.text===text?prior.lines[i]:{id:crypto.randomUUID(),text,start_ms:null}),end_ms:prior&&prior.lines.map(l=>l.text).join('\n')===texts.join('\n')?prior.end_ms:null};
    });selected=0;error('');render(true);q('[data-mark]').focus();
  };
  function mark(paused=false){
    const list=marks(),m=list[selected];
    if(!m||!audioId)return;
    if(audio.paused&&!paused){error('Press Right Arrow to play, or Left Arrow to rewind and play, before marking.');return;}
    const time=Math.round(audio.currentTime*1000);audio.pause();
    if(!validTime(list,selected,time))return;
    remember();m.object[m.key]=time;selected++;error('');render(true);
    (selected===list.length?q('[data-play]'):q(list[selected].key==='end_ms'?'[data-end]':'[data-mark]')).focus({preventScroll:true});
  }
  q('[data-mark]').onclick=()=>mark();q('[data-end]').onclick=()=>mark();
  function clearMarks(all=false){
    const list=marks(),start=all?0:selected;
    if(!list.slice(start).some(m=>m.object[m.key]!==null))return;
    audio.pause();remember();
    for(const m of list.slice(start))m.object[m.key]=null;
    selected=start;
    const before=list.slice(0,start).reverse().find(m=>m.object[m.key]!==null);
    audio.currentTime=before?before.object[before.key]/1000:0;
    error('Marks cleared in this draft. Undo last change restores them. Save lyrics to keep the reset.');render(true);
    q(list[selected].key==='end_ms'?'[data-end]':'[data-mark]').focus({preventScroll:true});
  }
  q('[data-clear-from]').onclick=()=>clearMarks();q('[data-reset]').onclick=()=>clearMarks(true);
  async function play(rewind=false){
    if(!audioId)return;
    try{if(rewind)audio.currentTime=Math.max(0,audio.currentTime-3);error('');await audio.play();}
    catch(e){if(dialog.isConnected&&e.name!=='AbortError')error('Unable to play soundtrack: '+e.message);}
  }
  q('[data-play]').onclick=()=>play();q('[data-rewind]').onclick=()=>play(true);
  const playback=()=>{q('[data-playback]').textContent=audio.paused?'Paused':'Playing';};
  for(const event of ['play','pause','ended'])audio.addEventListener(event,playback);
  audio.addEventListener('waiting',()=>{q('[data-playback]').textContent='Loading soundtrack...';});
  audio.addEventListener('playing',playback);
  const showPosition=()=>{const time=Math.round(audio.currentTime*1000);position.textContent=`Player position: ${formatTime(time)} (${(time/1000).toFixed(3)} seconds). Left-hand boxes are saved marks.`;};
  for(const event of ['timeupdate','seeking','seeked','loadedmetadata'])audio.addEventListener(event,showPosition);
  showPosition();
  audio.addEventListener('error',()=>error('Unable to load soundtrack. Check the attached audio.'));
  const shortcut=e=>!e.altKey&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.isComposing&&!e.target.closest('.lyrics-waveform,input,textarea,select,[contenteditable]:not([contenteditable="false"])')&&['Space','ArrowRight','ArrowLeft'].includes(e.code);
  dialog.addEventListener('keydown',e=>{if(!shortcut(e))return;e.preventDefault();e.stopPropagation();if(e.repeat)return;if(e.code==='Space')mark();else play(e.code==='ArrowLeft');},true);
  dialog.addEventListener('keyup',e=>{if(shortcut(e)){e.preventDefault();e.stopPropagation();}},true);
  q('[data-undo]').onclick=()=>{if(history.length){audio.pause();({value,selected}=history.pop());error('');render(true);}};
  q('[data-shift-apply]').onclick=()=>{const amount=Math.round(Number(q('[data-shift]').value)*1000),list=marks();if(!Number.isSafeInteger(amount)||list.some(m=>m.object[m.key]!==null&&(!Number.isSafeInteger(m.object[m.key]+amount)||m.object[m.key]+amount<0))){error('Shift would produce an invalid time.');return;}remember();for(const m of list)if(m.object[m.key]!==null)m.object[m.key]+=amount;error('');render();};
  const saveStatus=document.createElement('span');saveStatus.dataset.saveStatus='';saveStatus.setAttribute('role','status');saveStatus.setAttribute('aria-live','polite');q('[data-save]').after(saveStatus);
  q('[data-save]').onclick=async()=>{
    if(saving)return;
    try{
      if(q('textarea').value.trim()!==value.verses.map(v=>v.lines.map(l=>l.text).join('\n')).join('\n\n'))throw Error('Apply text before saving edited lyrics.');
      value.enabled=q('[data-enabled]').checked;if(audioId)value.audio_asset_id=audioId;if(!value.audio_asset_id)throw Error('Attach a soundtrack before creating lyrics.');
      saving=true;q('[data-save]').disabled=true;saveStatus.textContent='Saving lyrics...';
      await apply(value);dialog.close();
    }catch(e){saveStatus.textContent='';error(e.message);}
    finally{saving=false;q('[data-save]').disabled=false;}
  };
  const place=document.createElement('button');place.dataset.place='';place.textContent='Set selected mark here';place.onclick=()=>mark(true);q('[data-mark]').after(place);
  const waveHost=document.createElement('div');audio.after(waveHost);
  waveform=createLyricWaveform({host:waveHost,audio,url:audioUrl,signal,play:()=>play(),
    getMarks:()=>marks().map((m,i)=>({time:m.object[m.key],text:m.text,label:markerLabel(m,i),end:m.key==='end_ms',selected:i===selected})),
    select:i=>{selected=i;audio.pause();render();},
    commit:(i,time)=>{const list=marks(),m=list[i];if(m&&time!==m.object[m.key]&&validTime(list,i,time)){remember();m.object[m.key]=time;error('');render();}}
  });
  q('[data-close]').onclick=()=>dialog.close();
  const visibility=()=>{if(document.hidden)audio.pause();};
  const close=()=>{waveform?.dispose();document.removeEventListener('visibilitychange',visibility);audio.pause();audio.removeAttribute('src');audio.load();dialog.remove();signal?.removeEventListener('abort',close);};
  signal?.addEventListener('abort',close,{once:true});dialog.addEventListener('close',close,{once:true});
  document.addEventListener('visibilitychange',visibility,{signal});
  render();dialog.showModal();render(true);playback();if(value.verses.length)q('[data-mark]').focus();else q('textarea').focus();
}
