/** Browser-only lyric timing dialog. Persistence belongs to the animation service. */
export function editAnimationLyrics({track, audioId, audioUrl, duration, signal, apply}) {
  const dialog=document.createElement('dialog');
  dialog.className='animation-lyrics-dialog';
  dialog.innerHTML=`<h3>Lyrics</h3><p>Paste one phrase per line, with blank lines between verses. Apply text before marking. Play the song, then mark each line as it starts. End verse after its last sung word.</p><label>Lyric text<textarea rows="8" aria-label="Lyric text"></textarea></label><button data-parse>Apply text</button><label><input data-enabled type="checkbox"> Show lyrics</label><audio controls></audio><p data-next aria-live="polite"></p><button data-mark>Mark line (Space)</button><button data-end>End verse</button><button data-undo>Undo last mark</button><label>Shift all times (seconds)<input data-shift type="number" step="0.1" value="0"></label><button data-shift-apply>Shift times</button><div data-rows></div><p role="status"></p><button data-save>Save lyrics</button><button data-close>Cancel</button>`;
  document.body.append(dialog);
  const q=s=>dialog.querySelector(s),audio=q('audio');
  audio.src=audioUrl||'';
  let value=structuredClone(track||{enabled:false,audio_asset_id:audioId,verses:[]}),selected=0,history=[];
  q('textarea').value=value.verses.map(v=>v.lines.map(l=>l.text).join('\n')).join('\n\n');
  q('[data-enabled]').checked=value.enabled;
  const marks=()=>value.verses.flatMap(v=>[...v.lines.map(l=>({object:l,key:'start_ms',text:l.text})),{object:v,key:'end_ms',text:'End verse'}]);
  const error=text=>{q('[role="status"]').textContent=text;};
  function render(){
    const list=marks();selected=Math.min(selected,list.length);
    q('[data-next]').textContent=selected<list.length?`Next: ${list[selected].text}`:'All marks recorded.';
    q('[data-mark]').disabled=!audioId||!list[selected]||list[selected].key!=='start_ms';
    q('[data-end]').disabled=!audioId||!list[selected]||list[selected].key!=='end_ms';
    q('[data-undo]').disabled=!history.length;
    const rows=q('[data-rows]');rows.replaceChildren();
    list.forEach((m,i)=>{const row=document.createElement('div'),label=document.createElement('label'),input=document.createElement('input'),resume=document.createElement('button');
      label.textContent=m.text+' (seconds) ';input.type='number';input.min='0';input.step='.1';input.value=m.object[m.key]===null?'':m.object[m.key]/1000;
      input.onchange=()=>{history.push(structuredClone(value));m.object[m.key]=input.value===''?null:Math.round(Number(input.value)*1000);render();};
      resume.textContent='Mark from here';resume.onclick=()=>{selected=i;if(m.object[m.key]!==null)audio.currentTime=m.object[m.key]/1000;render();};
      label.append(input);row.append(label,resume);rows.append(row);
    });
    const times=list.map(m=>m.object[m.key]);
    error(times.some(t=>t!==null&&t>duration)?'Some lyric marks are beyond the animation endpoint.':value.audio_asset_id!==audioId?'Soundtrack changed. Check lyric timing before saving. Saving adopts this soundtrack.':'');
  }
  q('[data-parse]').onclick=()=>{
    history.push(structuredClone(value));
    const old=value.verses;
    value.verses=q('textarea').value.trim().split(/\n\s*\n/).filter(s=>s.trim()).map((v,vi)=>{
      const texts=v.split('\n').map(s=>s.trim()).filter(Boolean),prior=old[vi];
      return {lines:texts.map((text,i)=>prior?.lines[i]?.text===text?prior.lines[i]:{id:crypto.randomUUID(),text,start_ms:null}),end_ms:prior&&prior.lines.map(l=>l.text).join('\n')===texts.join('\n')?prior.end_ms:null};
    });selected=0;render();
  };
  function mark(){const m=marks()[selected];if(!m||!audioId)return;if(audio.paused){error('Play the soundtrack before marking.');return;}history.push(structuredClone(value));m.object[m.key]=Math.round(audio.currentTime*1000);selected++;render();}
  q('[data-mark]').onclick=mark;q('[data-end]').onclick=mark;
  dialog.addEventListener('keydown',e=>{if(e.code==='Space'&&!e.target.matches('input,textarea,audio,button')){e.preventDefault();mark();}});
  // Keep the mark button focused for consecutive Space taps; native button activation handles it.
  q('[data-undo]').onclick=()=>{if(history.length){value=history.pop();selected=Math.max(0,selected-1);render();}};
  q('[data-shift-apply]').onclick=()=>{const amount=Math.round(Number(q('[data-shift]').value)*1000),list=marks();if(!Number.isFinite(amount)||list.some(m=>m.object[m.key]!==null&&m.object[m.key]+amount<0)){error('Shift would produce an invalid time.');return;}history.push(structuredClone(value));for(const m of list)if(m.object[m.key]!==null)m.object[m.key]+=amount;render();};
  q('[data-save]').onclick=async()=>{try{if(q('textarea').value.trim()!==value.verses.map(v=>v.lines.map(l=>l.text).join('\n')).join('\n\n'))throw Error('Apply text before saving edited lyrics.');value.enabled=q('[data-enabled]').checked;if(audioId)value.audio_asset_id=audioId;if(!value.audio_asset_id)throw Error('Attach a soundtrack before creating lyrics.');await apply(value);dialog.close();}catch(e){error(e.message);}};
  q('[data-close]').onclick=()=>dialog.close();
  const visibility=()=>{if(document.hidden)audio.pause();};
  const close=()=>{document.removeEventListener('visibilitychange',visibility);audio.pause();audio.removeAttribute('src');audio.load();dialog.remove();signal?.removeEventListener('abort',close);};
  signal?.addEventListener('abort',close,{once:true});dialog.addEventListener('close',close,{once:true});
  document.addEventListener('visibilitychange',visibility,{signal});
  render();dialog.showModal();q('[data-mark]').focus();
}
