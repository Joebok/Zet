(() => {
  const $ = (id) => document.getElementById(id);
  const state = {context: null, scopeKey: "", generation: 0, details: new Map(), detail: null, original: null, timer: null, improveTimer: null, selected: new Set(), compareIndex: 0, compareSides: []};
  const views = ["FRONT", "FRONT_LEFT_3_4", "FRONT_RIGHT_3_4", "LEFT_PROFILE", "RIGHT_PROFILE", "BACK_LEFT_3_4", "BACK_RIGHT_3_4", "BACK"];

  function query(context) {
    const params = new URLSearchParams({character: context.character, phase: context.phase,
      costume: context.costume, outerwear: context.outerwear, universe_id: context.universeId});
    return params;
  }

  function route(context, fitId = "", view = "") {
    const params = query(context);
    params.set("page", view ? "fitting-room-board" : "fitting-room");
    if (fitId) params.set("fit_id", fitId);
    if (view) params.set("view", view);
    return `/?${params}`;
  }

  function selectedImages(context, fit) {
    return Object.entries(fit.container.boards).flatMap(([view, board]) => board.selected_id ? [{
      src: `/api/fitting-rooms/fits/${encodeURIComponent(fit.fit_id)}/image/${encodeURIComponent(view)}?${query(context)}`,
      thumbnail: `/api/fitting-rooms/fits/${encodeURIComponent(fit.fit_id)}/candidates/${encodeURIComponent(board.selected_id)}/thumbnail?view=${encodeURIComponent(view)}&${query(context)}`,
      alt: `${fit.name} ${view}`,
    }] : []);
  }

  function improveFit(context, fit) {
    const picker = $("fitting-room-improve-candidate");
    const choices = [];
    for (const [view, board] of Object.entries(fit.container.boards)) for (const candidate of Object.values(board.candidates)) {
      if (board.slots.includes(candidate.candidate_id) && candidate.status === "COMPLETE") {
        choices.push({view, candidate, label: view.replaceAll("_", " ") + " · slot " + candidate.slot});
      }
    }
    picker.replaceChildren(...choices.map(item => new Option(item.label, JSON.stringify({view:item.view,id:item.candidate.candidate_id}))));
    $("fitting-room-improve-proposal").replaceChildren();
    $("fitting-room-improve-analyze").disabled = !choices.length;
    $("fitting-room-improve-title").textContent = "Improve " + fit.name + " template";
    $("fitting-room-improve-dialog").showModal();
    const render = proposal => {
      const host = $("fitting-room-improve-proposal"); host.replaceChildren();
      const heading = document.createElement("h3"); heading.textContent = "Template review · " + proposal.status; host.append(heading);
      if (proposal.summary) { const p=document.createElement("p"); p.textContent=proposal.summary; host.append(p); }
      if (proposal.status === "PROPOSING") {
        const p=document.createElement("p"); p.textContent=proposal.progress?.message || "Review in progress"; host.append(p);
        clearTimeout(state.improveTimer);
        state.improveTimer=setTimeout(async()=>{try { const next=await context.fetchJson("/api/fitting-rooms/fits/"+fit.fit_id+"/template-proposals/"+proposal.proposal_id+"?"+query(context)); render(next); } catch(error) { host.textContent=error.message; }},2500);
      }
      const findings=proposal.findings||[];
      for (const finding of findings) {
        const label=document.createElement("label"), check=document.createElement("input"); check.type="checkbox"; check.value=finding.id;
        check.checked=(proposal.selected_ids||[]).includes(finding.id); check.disabled=proposal.status!=="REVIEW_READY";
        label.append(check,document.createTextNode(finding.source_id+" · "+finding.views.join(", ")+" · "+finding.rationale)); host.append(label);
        const before=document.createElement("pre"), after=document.createElement("pre"); before.textContent="Before\n"+finding.before; after.textContent="After\n"+finding.after; host.append(before,after);
      }
      if (proposal.status === "REVIEW_READY") {
        const preview=document.createElement("button"); preview.type="button"; preview.textContent="Preview selected corrections";
        preview.disabled=!host.querySelector("input:checked");
        host.addEventListener("change",()=>preview.disabled=!host.querySelector("input:checked"));
        preview.addEventListener("click",async()=>{try {const selected_ids=[...host.querySelectorAll("input:checked")].map(item=>item.value);
          const next=await context.fetchJson("/api/fitting-rooms/fits/"+fit.fit_id+"/template-proposals/"+proposal.proposal_id+"/decisions?"+query(context),{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({selected_ids})});render(next);}catch(error){const p=document.createElement("p");p.textContent=error.message;host.append(p);}});
        host.append(preview);
      }
      if (proposal.previews) {
        const details=document.createElement("details"), summary=document.createElement("summary");summary.textContent="Compiled prompt previews";details.append(summary);
        for(const item of proposal.previews){const pre=document.createElement("pre");pre.textContent=item.view+"\n"+item.prompt;details.append(pre);} host.append(details);
        if(proposal.status==="REVIEW_READY"&&(proposal.diffs||[]).some(diff=>(diff.rows||[]).some(row=>row.kind!=="equal"&&row.kind!=="gap"))){
          const accept=document.createElement("button");accept.type="button";accept.textContent="Save selected changes to this fit";
          accept.addEventListener("click",async()=>{try{const next=await context.fetchJson("/api/fitting-rooms/fits/"+fit.fit_id+"/template-proposals/"+proposal.proposal_id+"/accept?"+query(context),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({confirm:true})});render(next);}catch(error){const p=document.createElement("p");p.textContent=error.message;host.append(p);}});host.append(accept);
        }
      }
    };
    $("fitting-room-improve-analyze").onclick=async()=>{
      try {const selected=JSON.parse(picker.value);const proposal=await context.fetchJson("/api/fitting-rooms/fits/"+fit.fit_id+"/template-reviews?"+query(context),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mode:"candidate",view:selected.view,candidate_id:selected.id,direction:$("fitting-room-improve-direction").value,source_ids:["private-template.md"],expected_revision:fit.container.revision})});render(proposal);}
      catch(error){$("fitting-room-improve-proposal").textContent=error.message;}
    };
    void context.fetchJson("/api/fitting-rooms/fits/"+fit.fit_id+"/template-proposals?"+query(context))
      .then(saved=>{if(saved.proposal)render(saved.proposal);}).catch(error=>{$("fitting-room-improve-proposal").textContent=error.message;});
  }

  function renderFit(context, fit) {
    const panel = document.createElement("section");
    panel.className = "fitting-room-fit character-hub-group";
    panel.dataset.fitId = fit.fit_id;
    const header = document.createElement("header");
    header.className = "character-hub-group-title";
    const title = document.createElement("div");
    title.className = "character-hub-group-heading";
    const heading = document.createElement("h2");
    heading.textContent = fit.name;
    heading.tabIndex = -1;
    const status = document.createElement("span");
    status.className = "fitting-room-fit-status";
    const stateLabel = fit.status === "NOT_STARTED" ? "Not started" : fit.status;
    const promotionLabel = fit.promotion?.status === "CLEAR_INCOMPLETE" ? "Template promoted · workspace clear incomplete" :
      fit.promotion?.status === "COMPLETE" ? "Template promoted" : "";
    status.textContent = [stateLabel, fit.stage, promotionLabel].filter(Boolean).join(" · ");
    title.append(heading, status);
    const compareChoice = document.createElement("input");
    compareChoice.type = "checkbox";
    compareChoice.setAttribute("aria-label", `Select ${fit.name} for comparison`);
    compareChoice.checked = state.selected.has(fit.fit_id);
    compareChoice.addEventListener("change", () => {
      if (compareChoice.checked && state.selected.size >= 2) {
        compareChoice.checked = false;
        $("fitting-room-status").textContent = "Select up to two test fits.";
        return;
      }
      compareChoice.checked ? state.selected.add(fit.fit_id) : state.selected.delete(fit.fit_id);
      $("fitting-room-status").textContent = "";
    });
    title.append(compareChoice);
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = context.outerwear ? "Edit outerwear template" : "Edit costume template";
    edit.addEventListener("click", () => window.ZetSourceEditor?.open({
      source_path: fit.template_path, source_label: `${fit.name} template`, editable: true,
      fitting_room: { name: fit.name, outerwear: Boolean(context.outerwear), href: route(context, fit.fit_id) },
    }, (message) => { $("fitting-room-status").textContent = message; }));
    const actions = document.createElement("div");
    actions.className = "fitting-room-fit-actions";
    const tryOn = document.createElement("button");
    tryOn.type = "button";
    tryOn.textContent = "Try it on";
    tryOn.className = "fitting-room-primary";
    tryOn.disabled = fit.status === "RUNNING";
    tryOn.addEventListener("click", () => openRunDialog(context, fit));
    const resume = document.createElement("button");
    resume.type = "button";
    resume.textContent = "Resume";
    resume.hidden = fit.status !== "INTERRUPTED" || Boolean(fit.resume_unavailable);
    resume.addEventListener("click", async () => {
      resume.disabled = true;
      try {
        await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}/resume?${query(context)}`, {
          method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({...context, expected_attempt_id: fit.attempt.id}),
        });
        await activate(context);
      } catch (error) { $("fitting-room-status").textContent = error.message; }
      finally { resume.disabled = false; }
    });
    const stop = document.createElement("button");
    stop.type = "button";
    stop.textContent = "Stop";
    stop.hidden = fit.status !== "RUNNING";
    stop.disabled = Boolean(fit.attempt?.stop_requested);
    stop.addEventListener("click", async () => {
      try {
        await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}/stop?${query(context)}`, {
          method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(context),
        });
        await activate(context);
      } catch (error) { $("fitting-room-status").textContent = error.message; }
    });
    const template = edit;
    const improve = document.createElement("button"); improve.type="button"; improve.textContent="Improve Template";
    improve.addEventListener("click",()=>improveFit(context,fit));
    const promote = document.createElement("button"); promote.type = "button"; promote.textContent = "Promote template";
    promote.addEventListener("click", async () => {
      try {
        const preview = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "/promotion-preview?" + query(context));
        const dialog = $("fitting-room-promote-dialog"), host = $("fitting-room-promote-effects");
        $("fitting-room-promote-target").textContent = "Copy to " + preview.target +
          (preview.shared_outerwear ? " · Shared outerwear master; other combinations use this template." : "");
        host.replaceChildren();
        for (const effect of preview.effects) {
          const card=document.createElement("label"), check=document.createElement("input"), image=document.createElement("img"), description=document.createElement("span");
          card.className="fitting-room-promote-effect"; check.type="checkbox"; check.value=effect.id;
          check.setAttribute("aria-label","Approve "+effect.label);
          image.src="/api/fitting-rooms/original-image/"+encodeURIComponent(effect.view)+"?"+query(context);
          image.alt=effect.label+(effect.locked?" locked":" selected");
          description.textContent=effect.label+(effect.selected?" · selected":"")+(effect.locked?" · locked":"");
          card.append(check,image,description); host.append(card);
        }
        const form=$("fitting-room-promote-form"), clear=$("fitting-room-promote-clear");
        clear.checked=true; $("fitting-room-promote-preserve").checked=true;
        clear.onchange=()=>host.querySelectorAll("input[type=checkbox]").forEach(item=>{if(!clear.checked)item.checked=false;item.disabled=!clear.checked;});
        form.onsubmit=async event=>{
          if(event.submitter?.value!=="confirm") return;
          event.preventDefault();
          const doClear=clear.checked, approved=[...host.querySelectorAll("input:checked")].map(item=>item.value);
          if(doClear&&approved.length!==preview.effects.length){$("fitting-room-status").textContent="Approve each image effect or cancel.";return;}
          try {
            await context.fetchJson("/api/fitting-rooms/fits/"+fit.fit_id+"/promote?universe_id="+encodeURIComponent(context.universeId),{
              method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...context,confirmation_token:preview.confirmation_token,
                approved_effects:approved,clear_original:doClear,preserve_locked:$("fitting-room-promote-preserve").checked})});
            dialog.close(); $("fitting-room-status").textContent="Template promoted."; await activate(context);
          } catch(error) { $("fitting-room-status").textContent=error.message; }
        };
        dialog.showModal();
      } catch (error) { $("fitting-room-status").textContent = error.message; }
    });
    const rename = document.createElement("button");
    rename.type = "button";
    rename.textContent = "Rename";
    rename.addEventListener("click", async () => {
      const name = window.prompt("Rename test fit", fit.name)?.trim();
      if (!name || name === fit.name) return;
      await mutateFit(context, fit, "PATCH", {name});
    });
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "danger-action";
    remove.textContent = "Delete";
    remove.addEventListener("click", async () => {
      if (!window.confirm(`Delete ${fit.name} and its test images?`)) return;
      await mutateFit(context, fit, "DELETE", {});
    });
    actions.append(tryOn, resume, stop, template, improve, promote, rename, remove);
    header.append(title, actions);
    panel.append(header);
    if (fit.status === "INTERRUPTED") {
      const explanation = document.createElement("p");
      explanation.className = "muted";
      explanation.textContent = fit.resume_unavailable || "Resume keeps your completed views and uses the template saved when this run started.";
      panel.append(explanation);
    }
    if (fit.error) {
      const error = document.createElement("p");
      error.className = "action-message error";
      error.textContent = fit.error;
      panel.append(error);
    }

    const images = selectedImages(context, fit);
    const grid = document.createElement("div");
    grid.className = "character-hub-grid";
    for (const view of fit.container.scope.views) {
      const board = fit.container.boards[view];
      const card = document.createElement("article");
      card.className = "character-hub-card";
      const link = document.createElement("a");
      link.href = route(context, fit.fit_id, view);
      link.textContent = view.replaceAll("_", " ");
      link.setAttribute("aria-label", `Open ${fit.name} ${view} candidate board`);
      card.append(link);
      const candidate = board.candidates[board.selected_id];
      if (candidate?.image_path) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "character-hub-image-button";
        const image = document.createElement("img");
        const imageSource=images.find(item => item.alt.endsWith(view));
        image.src = imageSource?.thumbnail || "";
        image.alt = `Open ${fit.name} ${view} full screen`;
        image.loading = "lazy";
        button.append(image);
        button.addEventListener("click", () => state.context.openImage?.(image.src, image.alt, {images}));
        card.append(button);
      } else {
        const empty = document.createElement("span");
        empty.textContent = "No selected image";
        card.append(empty);
      }
      grid.append(card);
    }
    panel.append(grid);
    return panel;
  }

  function openRunDialog(context, fit) {
    const host = $("fitting-room-run-views");
    const views = fit.container.scope.views;
    const aspect = $("fitting-room-run-aspect");
    const originalRatio = fit.original_recipe?.aspect_ratio || "2:3";
    if (![...aspect.options].some(option => option.value === originalRatio)) aspect.add(new Option(originalRatio, originalRatio));
    aspect.value = originalRatio;
    host.replaceChildren();
    for (const view of views) {
      const label = document.createElement("label");
      label.className = "fitting-room-run-tile";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.value = view;
      checkbox.checked = true;
      checkbox.addEventListener("change", () => {
        const front = [...host.querySelectorAll("input")].find(item => item.value === "FRONT");
        if (front.checked) host.querySelectorAll("input").forEach(item => { item.checked = true; });
        else checkbox.checked = checkbox.checked;
      });
      const title = document.createElement("span");
      title.className = "fitting-room-run-tile-title";
      title.append(checkbox, document.createTextNode(view.replaceAll("_", " ")));
      label.append(title);
      if (view !== "FRONT") {
        const saved = fit.original_recipe?.dressing_settings?.[view] || {};
        const mode = document.createElement("select");
        mode.setAttribute("aria-label", `${view} Dressing mode for this run`);
        for (const [value, name] of [["doll-dressing-ref", "Doll-dressing with FRONT"], ["rotate", "Rotate from FRONT"]]) {
          mode.add(new Option(name, value));
        }
        mode.value = saved.mode === "rotate" ? "rotate" : "doll-dressing-ref";
        mode.dataset.view = view;
        const modeRow = document.createElement("span");
        modeRow.className = "fitting-room-run-tile-mode";
        modeRow.append(mode);
        label.append(modeRow);
      }
      const board = fit.container.boards[view];
      const selected = board.candidates[board.selected_id];
      if (selected?.image_path) {
        const image = document.createElement("img");
        image.src = `/api/fitting-rooms/fits/${encodeURIComponent(fit.fit_id)}/candidates/${encodeURIComponent(board.selected_id)}/thumbnail?view=${encodeURIComponent(view)}&${query(context)}`;
        image.alt = `Selected ${view} image to be replaced`;
        const preview = document.createElement("span");
        preview.className = "fitting-room-run-tile-preview";
        preview.append(image);
        label.append(preview);
      }
      host.append(label);
    }
    $("fitting-room-run-form").onsubmit = async event => {
      if (event.submitter?.value !== "confirm") return;
      event.preventDefault();
      const selected = [...host.querySelectorAll("input:checked")].map(item => item.value);
      const modes = Object.fromEntries([...host.querySelectorAll("select")].map(item => [item.dataset.view, {
        mode: item.value, costume_reference_view: "FRONT",
      }]));
      try {
        await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}/try-on?universe_id=${encodeURIComponent(context.universeId)}`, {
          method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({...context, views: selected, modes, aspect_ratio: aspect.value,
            expected_revision: fit.container.revision}),
        });
        $("fitting-room-run-dialog").close();
        await activate(context);
      } catch (error) { $("fitting-room-status").textContent = error.message; }
    };
    $("fitting-room-run-dialog").showModal();
  }

  async function mutateFit(context, fit, method, body) {
    const params = query(context);
    const path = `/api/fitting-rooms/fits/${encodeURIComponent(fit.fit_id)}?${params}`;
    try {
      await context.fetchJson(path, {method, headers: {"Content-Type": "application/json"}, body: JSON.stringify({...body, ...context})});
      await activate(context);
    } catch (error) { $("fitting-room-status").textContent = error.message; }
  }

  async function activate(context) {
    if (!context?.character || !context.phase || !context.costume) return;
    const scopeKey=JSON.stringify([context.universeId,context.character,context.phase,context.costume,context.outerwear]);
    if(state.scopeKey!==scopeKey){state.scopeKey=scopeKey;state.selected.clear();state.details=new Map();state.original=null;$("fitting-room-comparison").hidden=true;}
    state.context = context;
    const generation = ++state.generation;
    $("fitting-room-context").textContent = `${context.character} · ${context.phase} · ${context.costume}${context.outerwear ? ` + ${context.outerwear}` : ""}`;
    $("fitting-room-return").href = route(context, context.fitId);
    try {
      if (context.fitId && context.view) {
        $("fitting-room-return").hidden = false;
        $("fitting-room-create-controls").hidden = true;
        $("fitting-room-workspace-controls").hidden = true;
        const detail = await context.fetchJson(`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}?${query(context)}`);
        if (generation !== state.generation) return;
        $("fitting-room-title").textContent = `${detail.name} · ${context.view.replaceAll("_", " ")}`;
        $("fitting-room-create").hidden = true;
        $("fitting-room-new-name").hidden = true;
        const board = detail.container.boards[context.view];
        const cards = Object.entries(board.candidates).filter(([, candidate]) => board.slots.includes(candidate.candidate_id));
        const grid = document.createElement("div");
        grid.className = "character-hub-grid";
        const images = cards.filter(([, candidate])=>candidate.image_path).map(([id,candidate])=>({
          src:`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/candidates/${encodeURIComponent(id)}/image?view=${encodeURIComponent(context.view)}&${query(context)}`,
          alt:`${detail.name} ${context.view} slot ${candidate.slot}`}));
        if(!cards.length){const empty=document.createElement("p");empty.className="muted";empty.textContent="No candidates in this view yet.";grid.append(empty);}
        for (const [id, candidate] of cards) {
          const card = document.createElement("article");
          card.className = "character-hub-card";
          const status=document.createElement("p"); status.textContent=`Slot ${candidate.slot} · ${candidate.status}${candidate.locked?" · Locked":""}`; card.append(status);
          if(candidate.image_path){
            const imageButton=document.createElement("button"), image=document.createElement("img");
            imageButton.type="button"; imageButton.className="character-hub-image-button";
            image.src=`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/candidates/${encodeURIComponent(id)}/thumbnail?view=${encodeURIComponent(context.view)}&${query(context)}`;
            image.alt=`Open ${detail.name} ${context.view} slot ${candidate.slot} full screen`; image.loading="lazy";
            imageButton.append(image); imageButton.addEventListener("click",()=>context.openImage?.(images.find(item=>item.alt.endsWith(`slot ${candidate.slot}`))?.src,image.alt,{images})); card.append(imageButton);
          }
          const action=document.createElement("button"); action.type="button";
          if(["SUBMITTING","QUEUED","RUNNING","DISPATCHING"].includes(candidate.status)){action.textContent="Cancel render";action.disabled=false;}
          else {action.textContent=board.selected_id===id?"Selected":"Select";action.disabled=board.selected_id===id||candidate.status!=="COMPLETE";}
          action.addEventListener("click",async()=>{try{await context.fetchJson(`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/views/${encodeURIComponent(context.view)}/candidates/${encodeURIComponent(id)}/action?universe_id=${encodeURIComponent(context.universeId)}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...context,action:["SUBMITTING","QUEUED","RUNNING","DISPATCHING"].includes(candidate.status)?"cancel":"select",expected_revision:detail.container.revision,expected_candidate_id:id,expected_attempt_id:candidate.attempt_id||""})});await activate(context);}catch(error){$("fitting-room-status").textContent=error.message;}}); card.append(action);
          const prompt=document.createElement("details"), summary=document.createElement("summary"), pre=document.createElement("pre"); summary.textContent="Submitted prompt"; pre.textContent=candidate.prompt||"No prompt available."; prompt.append(summary,pre); card.append(prompt);
          grid.append(card);
        }
        const host = $("fitting-room-fits");
        host.replaceChildren(grid);
        return;
      }
      $("fitting-room-return").hidden = true;
      $("fitting-room-create-controls").hidden = false;
      $("fitting-room-workspace-controls").hidden = false;
      $("fitting-room-title").textContent = "Fitting Room";
      $("fitting-room-create").hidden = false;
      $("fitting-room-new-name").hidden = false;
      const data = await context.fetchJson(`/api/fitting-rooms?${query(context)}`);
      if (generation !== state.generation) return;
      const parent = $("fitting-room-parent");
      parent.replaceChildren(new Option("Original", ""), ...data.fits.map(fit => new Option(fit.name, fit.fit_id)));
      const host = $("fitting-room-fits");
      const panels = await Promise.all(data.fits.map(async fit => {
        const detail = await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}?${query(context)}`);
        state.details.set(fit.fit_id, detail);
        return renderFit(context, {...detail, template_path: data.scope.outerwear ? detail.template_path : detail.template_path});
      }));
      if (generation !== state.generation) return;
      host.replaceChildren(...panels);
      const target = panels.find(panel => panel.dataset.fitId === context.fitId);
      $("fitting-room-status").textContent = context.fitId && !target ? "This test fit is unavailable." : "";
      if (target && !context.focusedFit) {
        target.querySelector("h2").focus();
        context.focusedFit = true;
      }
      if (data.fits.some(fit => fit.status === "RUNNING") && !document.hidden) {
        clearTimeout(state.timer);
        state.timer = setTimeout(() => void activate(context), 2500);
      }
    } catch (error) { if (generation === state.generation) $("fitting-room-status").textContent = error.message; }
  }

  $("fitting-room-create").addEventListener("click", async () => {
    const context = state.context;
    const name = $("fitting-room-new-name").value.trim();
    if (!context || !name) return;
    try {
      await context.fetchJson(`/api/fitting-rooms/fits?universe_id=${encodeURIComponent(context.universeId)}`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({...context, name, parent_id: $("fitting-room-parent").value}),
      });
      $("fitting-room-new-name").value = "";
      await activate(context);
    } catch (error) { $("fitting-room-status").textContent = error.message; }
  });

  function renderComparison() {
    const section = $("fitting-room-comparison");
    const host = $("fitting-room-compare-images");
    const view = views[state.compareIndex];
    $("fitting-room-compare-view").textContent = view.replaceAll("_", " ");
    host.replaceChildren(...state.compareSides.map(side => {
      const box = document.createElement("figure");
      const label = document.createElement("figcaption");
      label.textContent = side.label;
      const candidate = side.fit?.container.boards[view]?.candidates[side.fit.container.boards[view].selected_id];
      const image = document.createElement("img");
      if (candidate) {
        image.src = `/api/fitting-rooms/fits/${side.fit.fit_id}/image/${view}?${query(state.context)}`;
        image.alt = `${side.label} ${view}`;
      } else if (side.original && state.original?.boards?.[view]?.selected_id) {
        const params = new URLSearchParams({character: state.context.character, phase: state.context.phase,
          universe_id: state.context.universeId, costume: state.context.costume, outerwear: state.context.outerwear, view});
        image.src = `/api/fitting-rooms/original-image/${view}?${params}`;
        image.alt = `Original ${view}`;
      } else {
        image.hidden = true;
        const empty=document.createElement("p"); empty.textContent="No selected image"; box.append(label,empty); return box;
      }
      image.addEventListener("click", () => state.context.openImage?.(image.src, image.alt));
      box.append(label, image);
      return box;
    }));
    section.hidden = false;
  }

  $("fitting-room-compare").addEventListener("click", async () => {
    if (!state.selected.size) { $("fitting-room-status").textContent = "Select one or two test fits to compare."; return; }
    const fits = [...state.selected].map(id => state.details?.get(id)).filter(Boolean);
    if (fits.length === 2) state.compareSides = fits.map(fit => ({fit, label: fit.name}));
    else {
      try { state.original = await state.context.fetchJson(`/api/fitting-rooms/original?${query(state.context)}`); }
      catch(error) { $("fitting-room-status").textContent=error.message; return; }
      state.compareSides = [{fit: fits[0], label: fits[0].name}, {original: true, label: "Original"}];
    }
    state.compareIndex = 0;
    renderComparison();
  });
  $("fitting-room-compare-prev").addEventListener("click", () => { state.compareIndex = (state.compareIndex + views.length - 1) % views.length; renderComparison(); });
  $("fitting-room-compare-next").addEventListener("click", () => { state.compareIndex = (state.compareIndex + 1) % views.length; renderComparison(); });
  $("fitting-room-compare-close").addEventListener("click", () => { $("fitting-room-comparison").hidden = true; });

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && document.querySelector("#fitting-room-page").classList.contains("active") && state.context) {
      void activate(state.context);
    }
  });

  window.ZetFittingRoom = {activate, route, deactivate() { state.generation += 1; clearTimeout(state.timer); clearTimeout(state.improveTimer); }};
})();
