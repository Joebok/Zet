(() => {
  const dialog = document.querySelector("#general-chat-dialog"), opener = document.querySelector("#general-chat-open");
  if (!dialog || !opener) return;
  const $ = selector => dialog.querySelector(selector);
  const prompt = $("[data-chat-prompt]"), model = $("[data-chat-model]"), file = $("[data-chat-file]");
  let owner = "", state = null, selectedFile = null, pollTimer = null, contextOffer = {kind:"none"}, capturedContext = null, lifecycle = 0, captureSerial = 0;
  const contextName = basis => ({none:"No workspace context",saved:"Saved values",editor:"Editor snapshot",study:"Selected narrative study",story:"Narrative story continuity",current:"Current Narrative inputs",candidate:"Captured Narrative candidate"}[basis]||"Saved values");
  const api = async (path, options = {}) => {
    const response = await fetch(path, {...options, headers:{"Content-Type":"application/json", "X-Zet-Universe":owner, ...(options.headers || {})}});
    const data=await response.json(); if(!response.ok)throw new Error(data.detail||"Chat request failed."); return data;
  };
  function render(data) {
    state=data; $("[data-chat-universe]").textContent=data.universe_id;
    $("[data-chat-config]").hidden=data.local_chat_configured||data.model.startsWith("codex:");
    if(model.value!==data.model)model.value=data.model;
    const list=$("[data-chat-messages]"); list.replaceChildren();
    const scrollTop=list.scrollTop, wasAtBottom=list.scrollHeight-list.scrollTop-list.clientHeight<40;
    for(const message of data.messages){const article=document.createElement("article");article.className=`chat-${message.role}`;const heading=document.createElement("strong");heading.textContent=message.role==="assistant"?"Answer":"You";const body=document.createElement("p");body.className="chat-message-content";body.textContent=message.content;article.append(heading,body);if(message.role==="assistant"&&message.status==="COMPLETE"){const actions=document.createElement("div");actions.className="chat-answer-actions";const copy=document.createElement("button");copy.type="button";copy.setAttribute("aria-label","Copy answer");copy.title="Copy answer";window.ZetImageCardUI?.decorate(copy,"copy");copy.onclick=async()=>{try{await window.writeClipboardText(message.content);actions.querySelector("[role=status]").textContent="Copied";}catch{actions.querySelector("[role=status]").textContent="Could not copy answer. Check clipboard permissions.";}};const status=document.createElement("span");status.setAttribute("role","status");actions.append(copy,status);article.append(actions);}if(message.role==="user"&&message.context_summary){const context=document.createElement("small");context.className="chat-context-summary status-badge review";context.textContent=message.context_summary.basis==="none"?"No new workspace context · prior chat history may remain":`${contextName(message.context_summary.basis)} · ${message.context_summary.scope}${message.context_summary.partial?" · selected source range":""}${message.context_summary.basis==="story"?" · whole-story view includes later scenes and restricted facts; earlier chat turns excluded":""}`;article.append(context);}for(const image of message.images||[]){const img=document.createElement("img");img.src=`/api/general-chat/image/${image.id}?universe_id=${encodeURIComponent(owner)}`;img.alt=image.name;article.append(img);}if(message.status==="FAILED"){const error=document.createElement("p");error.className="status-badge missing";error.textContent=message.error||"The request failed.";article.append(error);const retry=document.createElement("button");retry.textContent="Retry";retry.disabled=!data.local_chat_configured&&!data.model.startsWith("codex:");retry.onclick=async()=>{const token=lifecycle;try{const reply=await api(`/api/general-chat/retry/${message.id}`,{method:"POST",body:"{}"});if(token===lifecycle)render(reply);}catch(e){if(token===lifecycle)$("[data-chat-limit]").textContent=e.message;}};article.append(retry);}list.append(article);}
    list.scrollTop=wasAtBottom?list.scrollHeight:scrollTop;
    updatePreview(data);
    $("[data-chat-status]").textContent=data.active?(data.active.status==="SUBMITTING"?"Submitting to AI Queue…":"Waiting for AI…"):"";
    if(data.active&&!pollTimer){const token=lifecycle,capturedOwner=owner;pollTimer=setInterval(async()=>{try{if(dialog.open&&token===lifecycle&&capturedOwner===owner){const d=await api(`/api/general-chat?universe_id=${encodeURIComponent(capturedOwner)}&draft=${encodeURIComponent(prompt.value)}&image_count=${Number(Boolean(selectedFile))}`);if(token!==lifecycle||capturedOwner!==owner)return;render(d);if(!d.active){clearInterval(pollTimer);pollTimer=null;}}}catch{}},1800);}
    if(!data.active&&pollTimer){clearInterval(pollTimer);pollTimer=null;}
  }
  function updatePreview(data=state){if(!data)return;const l=data.limits, chars=l.characters+prompt.value.length, imgs=l.images+Number(Boolean(selectedFile)), contextBytes=capturedContext?.context?new TextEncoder().encode(JSON.stringify(capturedContext.context)).length+48:0, estimate=l.estimated_context===null?null:l.estimated_context+new TextEncoder().encode(prompt.value).length+contextBytes+(selectedFile?2048:0), contextPending=contextChoice.value!=="none"&&!capturedContext;const textBlocked=chars>l.max_characters||imgs>l.max_images,blocked=Boolean(l.reason)||textBlocked||contextPending||(estimate!==null&&estimate>l.max_context);const b=l.estimate_breakdown||{};$("[data-chat-usage]").textContent=`${l.exchanges}/${l.max_exchanges} replies · ${chars.toLocaleString()}/${l.max_characters.toLocaleString()} characters · ${imgs}/${l.max_images} images${estimate===null?"":` · ~${estimate.toLocaleString()}/${l.max_context.toLocaleString()} local context estimate (instructions ${b.instructions||0}, conversation/context ${b.messages_and_workspace||0}, images ${b.images||0}, output/safety ${((b.output||0)+(b.safety||0)).toLocaleString()})`}`;const warning=l.exchanges>=5||chars>=6000||(estimate!==null&&estimate>=6144),near=chars>=7200||(estimate!==null&&estimate>=7373);$("[data-chat-limit]").className=near?"chat-near-limit":warning?"chat-warning":"";$("[data-chat-limit]").textContent=!data.local_chat_configured&&!data.model.startsWith("codex:")?"Configure the AI_Proxy HTTP address in Config to use this local model.":blocked?(l.reason||(contextPending?"Refresh or remove the selected workspace context before sending.":imgs>l.max_images?"This chat already has two images. Remove the new attachment.":"Chat text exceeds 8,000 characters. Shorten the question or clear chat.")):near?"This chat is nearly at its limit. Clear chat to start fresh.":warning?"This chat is getting long. Finish up or clear chat to start fresh.":"";$("[data-chat-send]").disabled=Boolean(data.active)||blocked||!prompt.value.trim()||(!data.local_chat_configured&&!data.model.startsWith("codex:"));}
  async function openChat(contextMode="saved") {
    if (window.ZetNarrativeAskContext && !contextChoice.querySelector('option[value="story"]')) {
      const option = document.createElement('option'); option.value = 'story'; option.textContent = 'Narrative story continuity'; contextChoice.append(option);
    }
    if (window.ZetNarrativeAskContext && !contextChoice.querySelector('option[value="diagnostic"]')) { const option=document.createElement("option"); option.value="diagnostic"; option.textContent="Narrative prompt evidence"; contextChoice.append(option); }
    owner=document.querySelector("#universe-select")?.value||""; if(!owner)return;
    const token=++lifecycle; dialog.showModal(); contextChoice.value=contextMode;
    $("[data-chat-source-start]").value=""; $("[data-chat-source-end]").value="";
    contextOffer={kind:"none",universe_id:owner}; capturedContext=null;
    $('[data-chat-context-summary]').textContent="Capturing current workspace…";
    try { const data=await api(`/api/general-chat?universe_id=${encodeURIComponent(owner)}`); if(token!==lifecycle)return; render(data); }
    catch(e) { if(token===lifecycle)$("[data-chat-status]").textContent=e.message; }
    const catalog=await fetch("/api/ai/models").then(r=>r.json()).catch(()=>({models:[]})); if(token!==lifecycle)return;
    model.replaceChildren(...(catalog.models||[]).filter(x=>["codex","ollama"].includes(x.provider)).map(x=>new Option(x.id,x.id)));
    model.value=state?.model||""; window.ZetModelPicker?.attach(model,{required:[]}); window.ZetModelPicker?.sync(model);
    await captureContext();
  }
  opener.addEventListener("click",()=>openChat());
  window.ZetOpenGeneralChat=openChat;
  const contextChoice = $("[data-chat-context]");
  if (window.ZetNarrativeAskContext && !contextChoice.querySelector('option[value="story"]')) {
    const option = document.createElement('option'); option.value = 'story'; option.textContent = 'Narrative story continuity'; contextChoice.append(option);
  }
  async function captureContext() {
    const token=++captureSerial, session=lifecycle, capturedOwner=owner;
    capturedContext=null;
    $('[data-chat-context-summary]').textContent="Capturing current workspace…";
    $('[data-chat-context-detail]').hidden=true;
    updatePreview();
    try {
      const offer=await (window.ZetAskContext?.capture?.(contextChoice.value,capturedOwner)
        || Promise.resolve({kind:"none",universe_id:capturedOwner}));
      if(token!==captureSerial||session!==lifecycle||capturedOwner!==owner)return;
      $("[data-chat-source-range]").hidden=offer.kind!=="source_document";
      const captured=await api("/api/general-chat/context",{method:"POST",body:JSON.stringify(offer)});
      if(token!==captureSerial||session!==lifecycle||capturedOwner!==owner)return;
      contextOffer=offer;
      capturedContext=captured;
      const summary=captured.summary;
      const explanation={
        saved:"Latest saved values in this workspace are attached.",
        editor:"Current unsaved editor values in this workspace are attached.",
        study:"Only the established fields selected for this study are attached.",
        story:"Whole-story author view: later scenes and restricted facts can be included. Earlier chat turns are excluded. This is not a spoiler-safe scene or target view."
      }[summary.basis]|| (captured.context?.kind==="narrative_diagnostic"?"Evidence is read-only; missing history remains unavailable.":"");
      $('[data-chat-context-summary]').className="chat-context-summary status-badge review";
      $('[data-chat-context-summary]').textContent=summary.basis==="none"
        ?"No new workspace context is attached. Earlier chat history remains until you Clear chat."
        :`${contextName(summary.basis)} · ${summary.scope}${summary.partial?" · selected source range":""}. ${explanation}${summary.basis==="story"?"":" Reference pixels are not attached."}`;
      const details=$('[data-chat-context-detail]');
      details.hidden=summary.basis==="none";
      $("[data-chat-context-preview]").textContent=summary.basis==="none"?"":JSON.stringify(captured.context,null,2);
      const imageChoices=captured.image_choices||[];const imageButton=$("[data-chat-context-image]");
      imageButton.hidden=!imageChoices.length;imageButton.textContent=imageChoices.length===1?`Attach ${imageChoices[0].label}`:"Choose context image";
      imageButton.onclick=async()=>{const choice=imageChoices.length===1?imageChoices[0]:imageChoices[Number(prompt("Choose image number:\n"+imageChoices.map((item,index)=>`${index+1}. ${item.label}`).join("\n"))-1)];if(!choice)return;if(selectedFile&&!confirm("Replace the current attachment?"))return;const serial=++captureSerial,session=lifecycle;try{const response=await fetch("/api/general-chat/context-image",{method:"POST",headers:{"Content-Type":"application/json","X-Zet-Universe":owner},body:JSON.stringify({offer:contextOffer,digest:capturedContext.digest,asset_id:choice.asset_id,checksum:choice.checksum})});if(!response.ok)throw Error((await response.json()).detail||"Unable to attach this image.");const blob=await response.blob();if(serial!==captureSerial||session!==lifecycle)return;const transfer=new DataTransfer();transfer.items.add(new File([blob],choice.label,{type:blob.type||"image/png"}));file.files=transfer.files;file.dispatchEvent(new Event("change",{bubbles:true}));}catch(error){if(session===lifecycle)$('[data-chat-limit]').textContent=error.message;}};
      updatePreview();
    } catch(e) {
      if(token!==captureSerial||session!==lifecycle)return;
      capturedContext=null;
      $('[data-chat-context-summary]').className="chat-context-summary status-badge missing";
      $('[data-chat-context-summary]').textContent=e.message;
      $("[data-chat-context-detail]").hidden=true;
      updatePreview();
    }
  }
  contextChoice.addEventListener("change",captureContext);$('[data-chat-context-refresh]').addEventListener("click",captureContext);
  $('[data-chat-source-range]').addEventListener("input",()=>{capturedContext=null;$('[data-chat-context-summary]').textContent="Source range changed. Refresh context before sending.";$('[data-chat-context-detail]').hidden=true;updatePreview();});
  window.addEventListener("zet:source-editor-changed",()=>{if(dialog.open&&contextChoice.value!=="none")void captureContext();});
  window.addEventListener("zet:source-editor-draft-changed",()=>{if(dialog.open&&contextChoice.value!=="none"){captureSerial++;capturedContext=null;$('[data-chat-context-summary]').textContent="The editor changed. Refresh context before sending.";$('[data-chat-context-detail]').hidden=true;updatePreview();}});
  $("[data-chat-close]").onclick=()=>dialog.close();dialog.addEventListener("close",()=>{lifecycle++;captureSerial++;if(pollTimer){clearInterval(pollTimer);pollTimer=null;}opener.focus();});
  $("[data-open-chat-config]").onclick=()=>{dialog.close();document.querySelector('[data-page="ai-controls"]')?.click();};
  prompt.addEventListener("input",()=>updatePreview());
  window.ZetImageInput?.attach($("[data-chat-image-input]"),file,{inventoryContext:()=>{const captured=owner;return{universeId:captured,isCurrent:()=>owner===captured&&dialog.open};},onInventory:async item=>{const client=window.ZetInventory.create(owner,()=>dialog.open&&owner===state?.universe_id);selectedFile=await client.imageFile(item);const transfer=new DataTransfer();transfer.items.add(selectedFile);file.files=transfer.files;file.dispatchEvent(new Event("change",{bubbles:true}));}});
  let previewUrl="";
  function clearPreview(){if(previewUrl)URL.revokeObjectURL(previewUrl);previewUrl="";const img=$("[data-chat-preview]");img.removeAttribute("src");img.hidden=true;}
  file.addEventListener("change",()=>{selectedFile=file.files?.[0]||null;clearPreview();if(selectedFile){previewUrl=URL.createObjectURL(selectedFile);$("[data-chat-preview]").src=previewUrl;$("[data-chat-preview]").hidden=false;}$("[data-chat-remove-image]").hidden=!selectedFile;updatePreview();});
  $("[data-chat-remove-image]").onclick=()=>{selectedFile=null;file.value="";clearPreview();$("[data-chat-remove-image]").hidden=true;updatePreview();};
  model.addEventListener("change",async()=>{const token=lifecycle;if(owner&&model.value)try{const data=await api("/api/general-chat/model",{method:"POST",body:JSON.stringify({model:model.value})});if(token===lifecycle)render(data);}catch(e){if(token===lifecycle)$("[data-chat-limit]").textContent=e.message;}});
  $("[data-chat-send]").onclick=async()=>{const token=lifecycle;try{let image="";if(selectedFile)image=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(",")[1]);reader.onerror=reject;reader.readAsDataURL(selectedFile);});if(token!==lifecycle)return;if(contextChoice.value!=="none"&&!capturedContext)throw Error("Refresh or remove the selected workspace context before sending.");const context=capturedContext?{offer:contextOffer,digest:capturedContext.digest}:null;const data=await api("/api/general-chat/send",{method:"POST",body:JSON.stringify({text:prompt.value,image,image_name:selectedFile?.name||"",context})});if(token!==lifecycle)return;prompt.value="";selectedFile=null;file.value="";clearPreview();$("[data-chat-remove-image]").hidden=true;render(data);}catch(e){if(token===lifecycle)$("[data-chat-limit]").textContent=e.message;}};
  $("[data-chat-clear]").onclick=async()=>{const token=lifecycle;try{const data=await api("/api/general-chat/clear",{method:"POST",body:"{}"});if(token!==lifecycle)return;render(data);prompt.value="";selectedFile=null;file.value="";$("[data-chat-preview]").hidden=true;updatePreview();}catch(e){if(token===lifecycle)$("[data-chat-status]").textContent=e.message;}};
  window.addEventListener("focus",()=>{const token=lifecycle,capturedOwner=owner;if(dialog.open&&capturedOwner)api(`/api/general-chat?universe_id=${encodeURIComponent(capturedOwner)}`).then(data=>{if(token===lifecycle&&capturedOwner===owner)render(data);}).catch(()=>{});});
  document.addEventListener("change",e=>{if(e.target.id==="universe-select"&&dialog.open)dialog.close();});
})();
