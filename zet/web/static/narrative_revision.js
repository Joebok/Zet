export function mountNarrativeRevision(host, story, detail, api, beforeCapture = async () => {}) {
  const abort = new AbortController();
  let revision = null;
  let timer = null;
  let closed = false;
  const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const pretty = value => typeof value === 'string' ? value : JSON.stringify(value, null, 2);
  const root = host.querySelector('#narrative-revision-root');
  if (!root) return () => {};
  root.innerHTML = `<section class="narrative-card"><h2>Revise this story with a proposal</h2>
    <label>Saved revision<select id="revision-history"><option value="">Start a new revision</option></select></label>
    <label>Scope<select id="revision-scope"><option value="story">Whole story</option><option value="scene">One scene</option><option value="target">One interaction</option></select></label>
    <label>Scene<select id="revision-scene">${detail.scenes.map(x=>`<option value="${esc(x.id)}">${esc(x.title)}</option>`).join('')}</select></label>
    <label>Interaction<select id="revision-target"></select></label>
    <label>Direction<textarea id="revision-direction" maxlength="8192" placeholder="Add a scene after the arrival, or revise the lantern interaction."></textarea></label>
    <button type="button" id="revision-generate" class="primary">Prepare proposal</button><button type="button" id="revision-cancel" hidden>Cancel active request</button><button type="button" id="revision-retry" hidden>Retry failed request</button>
    <div id="revision-state" role="status"></div><div id="revision-review"></div>
  </section>`;
  const q = selector => root.querySelector(selector);
  async function loadHistory() {
    const rows=await api(`/api/narrative/stories/${story}/revisions`);
    const select=q('#revision-history');
    select.innerHTML='<option value="">Start a new revision</option>'+rows.map(row=>`<option value="${esc(row.id)}">${row.active?'Active recovery · ':''}${esc(row.scope)} · ${esc(row.status)} · ${esc(row.created_at)}</option>`).join('');
    const active=rows.find(row=>row.active);
    if(active&&!revision){revision=active.id;select.value=revision;const current=await refresh();if(current?.session?.status==='running')poll();}
  }
  const updateScope = async () => {
    const scope = q('#revision-scope').value;
    q('#revision-scene').disabled = scope === 'story';
    q('#revision-target').disabled = scope !== 'target';
    if(scope==='target'&&q('#revision-scene').value){const targets=await api(`/api/narrative/stories/${story}/scenes/${q('#revision-scene').value}/targets`);q('#revision-target').innerHTML=targets.filter(x=>x.kind==='subscene').map(x=>`<option value="${esc(x.id)}">${esc(x.title)}</option>`).join('');}
  };
  void updateScope();
  q('#revision-scope').addEventListener('change', () => void updateScope(), {signal:abort.signal});
  q('#revision-scene').addEventListener('change', () => void updateScope(), {signal:abort.signal});
  q('#revision-history').addEventListener('change', async () => {
    revision=q('#revision-history').value||null;
    if(!revision){q('#revision-review').replaceChildren();q('#revision-state').textContent='';return;}
    try{await refresh();}catch(error){q('#revision-state').textContent=error.message;}
  }, {signal:abort.signal});
  q('#revision-generate').addEventListener('click', async () => {
    try {
      if(revision){revision=null;q('#revision-history').value='';q('#revision-review').replaceChildren();}
      await beforeCapture();
      const scope=q('#revision-scope').value;
      const created=await api(`/api/narrative/stories/${story}/revisions`,'POST',{
        universe_id:document.body.dataset.universeId || new URLSearchParams(location.search).get('universe_id') || '',
        scope, scene_id:q('#revision-scene').value || '', target_id:q('#revision-target').value || '', direction:q('#revision-direction').value});
      revision=created.id;
      const running=await api(`/api/narrative/stories/${story}/revisions/${revision}/generate`,'POST',{revision:created.revision});
      await loadHistory();q('#revision-history').value=revision;
      q('#revision-state').textContent='Preparing a scoped proposal…';
      render(running);
      poll();
    } catch(error) { q('#revision-state').textContent=error.message; }
  }, {signal:abort.signal});
  async function refresh(){
    if(!revision||closed)return;
    const result=await api(`/api/narrative/stories/${story}/revisions/${revision}`);
    const session=result.session;
    q('#revision-scope').value=session.scope;
    q('#revision-scene').value=session.scene_id||q('#revision-scene').value;
    q('#revision-direction').value=session.direction||'';
    await updateScope();
    if(session.target_id)q('#revision-target').value=session.target_id;
    render(result);
    return result;
  }
  async function loadBindingChoices(rows,box,query=''){
    const universe=document.body.dataset.universeId||new URLSearchParams(location.search).get('universe_id')||'';
    const [assets,studyResult]=await Promise.all([api(`/api/narrative/library?q=${encodeURIComponent(query)}`),api(`/api/narrative-studies?universe_id=${encodeURIComponent(universe)}`)]);
    const studies=studyResult.studies||[];
    const host=box.querySelector('#revision-binding-rows');
    host.innerHTML=rows.map(row=>`<fieldset><legend>${esc(row.new.name||row.old.name||row.record_id)}</legend><label>Reference image or logical reference<select data-binding-source="${esc(row.id)}"><option value="">No image reference</option>${assets.map(asset=>`${asset.reference_key?`<option value="reference:${esc(asset.reference_key)}">Logical: ${esc(asset.label||asset.reference_key)} · ${esc(asset.reference_key)}</option>`:''}<option value="asset:${esc(asset.asset_id)}">Image: ${esc(asset.label||asset.asset_id)} · ${esc(asset.asset_id)}</option>`).join('')}</select></label><label>Reusable study<select data-binding-study="${esc(row.id)}"><option value="">No linked study</option>${studies.map(study=>`<option value="${esc(study.id)}">${esc(study.title)} · ${esc(study.kind)}</option>`).join('')}</select></label><label>Reference role<select data-binding-role="${esc(row.id)}">${['appearance','costume','object shape','environment','style'].map(role=>`<option value="${esc(role)}">${esc(role)}</option>`).join('')}</select></label></fieldset>`).join('');
    for(const row of rows){
      const sourceSelect=host.querySelector(`[data-binding-source="${CSS.escape(row.id)}"]`);
      const studySelect=host.querySelector(`[data-binding-study="${CSS.escape(row.id)}"]`);
      const roleSelect=host.querySelector(`[data-binding-role="${CSS.escape(row.id)}"]`);
      const source=row.new.reference_key?`reference:${row.new.reference_key}`:row.new.asset_id?`asset:${row.new.asset_id}`:row.old.reference_key?`reference:${row.old.reference_key}`:row.old.asset_id?`asset:${row.old.asset_id}`:'';
      if(source&&!Array.from(sourceSelect.options).some(option=>option.value===source))sourceSelect.add(new Option(`Saved source unavailable: ${source.slice(source.indexOf(':')+1)}`,source));
      sourceSelect.value=source;
      const study=row.new.study_id??row.old.study_id??'';
      if(study&&!Array.from(studySelect.options).some(option=>option.value===study))studySelect.add(new Option(`Saved study unavailable: ${study}`,study));
      studySelect.value=study;
      roleSelect.value=row.new.reference_role??row.old.reference_role??'appearance';
    }
    box.querySelector('#revision-binding-status').textContent=assets.length?'Choose explicit sources for changed or new elements.':'No matching Inventory images; elements can remain unbound.';
  }
  function render(result){
    if(closed||!result)return;
    const session=result.session || result;
    const state=q('#revision-state');
    state.textContent=result.active||['applying','recovery_required'].includes(result.apply?.status)||session.status==='recovery_required'?'Apply needs recovery.':session.status==='running'?'Preparing a scoped proposal…':session.status==='questions'?'More detail is needed.':session.status==='failed'?(session.error||'Proposal failed.'):session.status==='complete'?'Revision applied.':session.status==='rejected'?'All change groups were rejected.':'Review the proposed changes.';
    q('#revision-cancel').hidden=session.status!=='running';
    q('#revision-retry').hidden=session.status!=='failed';
    const box=q('#revision-review');
    if(result.apply?.status==='recovery_required'||result.apply?.status==='applying'||result.active){
      box.innerHTML=`<button type="button" id="revision-resume">Resume apply</button><button type="button" id="revision-keep">Keep applied work</button>`;
      box.querySelector('#revision-resume').onclick=async()=>{try{const choices=result.apply.choices;await api(`/api/narrative/stories/${story}/revisions/${revision}/apply`,'POST',{revision:session.revision,choices,digest:result.apply.digest});location.reload();}catch(error){state.textContent=error.message;}};
      box.querySelector('#revision-keep').onclick=async()=>{try{await api(`/api/narrative/stories/${story}/revisions/${revision}/keep-applied`,'POST',{});location.reload();}catch(error){state.textContent=error.message;}};
    } else if(session.status==='questions'){
      box.innerHTML=`<p>${(session.questions||[]).map(esc).join('<br>')}</p><label>Answer<textarea id="revision-answer"></textarea></label><button type="button" id="revision-answer-send">Send answer</button>`;
      box.querySelector('#revision-answer-send').onclick=async()=>{try{const value=await api(`/api/narrative/stories/${story}/revisions/${revision}/generate`,'POST',{revision:session.revision,answer:box.querySelector('#revision-answer').value});render(value);poll();}catch(error){state.textContent=error.message;}};
    } else if(session.status==='review'){
      const elementOps=session.proposal.filter(row=>row.kind==='element'||row.kind==='create_element');
      box.innerHTML=`<div>${session.proposal.map(row=>`<section class="narrative-card"><h3>${esc(row.group)}</h3><p>${esc(row.kind)} · ${esc(row.record_id)}</p>${Object.keys(row.new).map(key=>`<div class="narrative-proposal-comparison"><section><h4>${esc(key)} before</h4><pre>${esc(pretty(row.old[key] ?? null))}</pre></section><section><h4>${esc(key)} proposed</h4><pre>${esc(pretty(row.new[key]))}</pre></section></div>`).join('')}</section>`).join('')}</div><section id="revision-bindings" class="narrative-card" ${elementOps.length?'':'hidden'}><h3>Review element sources</h3><p>Choose an available Inventory image or reusable study. These choices are validated again before Apply.</p><label>Search Inventory<input id="revision-binding-search" type="search"></label><button type="button" id="revision-binding-search-button">Search images</button><div id="revision-binding-rows"></div><button type="button" id="revision-binding-save">Save source choices</button><p id="revision-binding-status" role="status"></p></section><fieldset><legend>Choose dependent change groups</legend>${[...new Set(session.proposal.map(x=>x.group))].map(g=>`<label>${esc(g)} <select data-revision-group="${esc(g)}"><option value="">Choose</option><option value="accept">Accept this group</option><option value="reject">Reject this group</option></select></label>`).join('')}</fieldset><div class="narrative-actions"><button type="button" id="revision-preview">Preview selected changes</button><button type="button" id="revision-apply" disabled>Apply reviewed changes</button></div><pre id="revision-impact"></pre>`;
      let digest='';
      if(elementOps.length) void loadBindingChoices(elementOps,box).catch(error=>{q('#revision-binding-status').textContent=error.message;});
      box.querySelector('#revision-binding-search-button')?.addEventListener('click',()=>void loadBindingChoices(elementOps,box,q('#revision-binding-search').value).catch(error=>{q('#revision-binding-status').textContent=error.message;}));
      box.querySelector('#revision-binding-save')?.addEventListener('click',async()=>{try{const operations=session.proposal.map(row=>({kind:row.kind,record_id:row.record_id,group:row.group,fields:{...row.new}}));for(const row of elementOps){const source=box.querySelector(`[data-binding-source="${CSS.escape(row.id)}"]`).value;const study=box.querySelector(`[data-binding-study="${CSS.escape(row.id)}"]`).value;const role=box.querySelector(`[data-binding-role="${CSS.escape(row.id)}"]`).value;const op=operations.find(item=>item.record_id===row.record_id&&item.kind===row.kind);const oldSource=row.old.reference_key?`reference:${row.old.reference_key}`:row.old.asset_id?`asset:${row.old.asset_id}`:'';const newSource=row.new.reference_key?`reference:${row.new.reference_key}`:row.new.asset_id?`asset:${row.new.asset_id}`:oldSource;if(source!==newSource){op.fields.asset_id=source.startsWith('asset:')?source.slice(6):'';op.fields.reference_key=source.startsWith('reference:')?source.slice(10):'';}if(study!==(row.new.study_id??row.old.study_id??''))op.fields.study_id=study;if(role!==(row.new.reference_role??row.old.reference_role??'appearance'))op.fields.reference_role=role;}const updated=await api(`/api/narrative/stories/${story}/revisions/${revision}/proposal`,'PUT',{revision:session.revision,operations});q('#revision-binding-status').textContent='Source choices saved. Review the refreshed proposal and preview again.';render(updated);}catch(error){q('#revision-binding-status').textContent=error.message;}});
      const choices=()=>Object.fromEntries([...new Set(session.proposal.map(x=>x.group))].map(g=>[g,box.querySelector(`[data-revision-group="${CSS.escape(g)}"]`).value]));
      box.querySelector('#revision-preview').onclick=async()=>{try{if(Object.values(choices()).some(value=>!value))throw new Error('Choose accept or reject for every change group.');const view=await api(`/api/narrative/stories/${story}/revisions/${revision}/preview`,'POST',{revision:session.revision,choices:choices()});if(view.conflicts.length)throw new Error(`Changed fields require a new proposal: ${view.conflicts.join(', ')}`);digest=view.digest;box.querySelector('#revision-impact').textContent=JSON.stringify({selected:view.operations.filter(x=>x.choice==='accept').map(x=>({kind:x.kind,group:x.group,record_key:x.record_id,assigned_id:x.new_id||x.scene_id,insert_after:x.new.after_scene_id||undefined,fields:x.resolved_new||x.new})),effects:view.effects},null,2);box.querySelector('#revision-apply').disabled=false;}catch(error){state.textContent=error.message;}};
      box.querySelector('#revision-apply').onclick=async()=>{try{await beforeCapture();await api(`/api/narrative/stories/${story}/revisions/${revision}/apply`,'POST',{revision:session.revision,choices:choices(),digest});location.reload();}catch(error){state.textContent=error.message;}};
    } else if(session.status==='complete'){
      const applied=(result.apply?.operations||[]).filter(op=>op.choice==='accept'&&op.new_id||op.choice==='accept'&&op.scene_id);
      box.innerHTML=`<p>Reviewed changes were applied.</p>${applied.map(op=>{const scene=op.kind==='create_scene'?op.scene_id:op.kind==='create_fact'?'':session.scene_id,target=op.kind==='create_subscene'?`&target=${encodeURIComponent(op.new_id)}`:'';const label=op.kind==='create_fact'?`Continuity fact: ${op.new.key}`:op.new.title||op.new.name;return `<p>${esc(label)}: <a href="/?page=narrative&workspace=story&universe_id=${encodeURIComponent(session.universe_id)}&story=${encodeURIComponent(story)}${scene?`&scene=${encodeURIComponent(scene)}`:''}${target}">Open in Narrative</a></p>`;}).join('')}<a href="/?page=narrative&workspace=story&universe_id=${encodeURIComponent(session.universe_id)}&story=${encodeURIComponent(story)}">Return to story</a>`;
    } else if(session.status==='rejected') box.innerHTML='<p>No proposed changes were applied.</p>';
    else box.replaceChildren();
  }
  async function poll(){
    if(closed||!revision)return;
    try{await refresh();const current=await api(`/api/narrative/stories/${story}/revisions/${revision}`);if(current?.session?.status==='running')timer=setTimeout(poll,1200);}catch(error){q('#revision-state').textContent=error.message;}
  }
  q('#revision-cancel').addEventListener('click', async()=>{try{const current=await api(`/api/narrative/stories/${story}/revisions/${revision}`);await api(`/api/narrative/stories/${story}/revisions/${revision}/cancel`,'POST',{revision:current.session.revision,attempt_id:current.session.pending.attempt_id});await refresh();await loadHistory();}catch(error){q('#revision-state').textContent=error.message;}},{signal:abort.signal});
  q('#revision-retry').addEventListener('click', async()=>{try{const current=await api(`/api/narrative/stories/${story}/revisions/${revision}`);render(await api(`/api/narrative/stories/${story}/revisions/${revision}/retry`,'POST',{revision:current.session.revision}));poll();await loadHistory();}catch(error){q('#revision-state').textContent=error.message;}},{signal:abort.signal});
  void loadHistory().catch(error=>{q('#revision-state').textContent=error.message;});
  return () => {closed=true;abort.abort();if(timer)clearTimeout(timer);root.replaceChildren();};
}
