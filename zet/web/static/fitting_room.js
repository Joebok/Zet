(() => {
  const $ = (id) => document.getElementById(id);
  const state = {context: null, scopeKey: "", generation: 0, outfitScopeKey: "", outfitGeneration: 0, improveGeneration: 0, details: new Map(), improvementDirections: new Map(), detail: null, original: null, timer: null, improveTimer: null, selected: new Set(), compareIndex: 0, compareSides: []};
  const views = ["FRONT", "FRONT_LEFT_3_4", "FRONT_RIGHT_3_4", "LEFT_PROFILE", "RIGHT_PROFILE", "BACK_LEFT_3_4", "BACK_RIGHT_3_4", "BACK"];
  const dressingModes = [["doll-dressing-ref", "Doll-dressing with reference"],
    ["doll-dressing-no-ref", "Doll-dressing without reference"], ["rotate", "Rotate"]];

  function requiredViews(roots, recipe) {
    const required = new Set();
    const visit = (view, path = new Set()) => {
      if (path.has(view)) throw new Error("The Dressing reference settings contain a cycle.");
      if (required.has(view)) return;
      required.add(view);
      if (view === "FRONT") return;
      const setting = recipe[view] || {};
      const reference = setting.mode === "doll-dressing-no-ref" ? "" : setting.costume_reference_view || "FRONT";
      if (reference) visit(reference, new Set([...path, view]));
    };
    roots.forEach(view => visit(view));
    return views.filter(view => required.has(view));
  }

  function dependsOn(view, target, recipe, visited = new Set()) {
    if (view === target) return true;
    if (visited.has(view) || view === "FRONT") return false;
    visited.add(view);
    const setting = recipe[view] || {};
    const reference = setting.mode === "doll-dressing-no-ref" ? "" : setting.costume_reference_view || "FRONT";
    return Boolean(reference && dependsOn(reference, target, recipe, visited));
  }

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

  function outfitValue(costume, outerwear = "") {
    return JSON.stringify([costume, outerwear]);
  }

  async function loadOutfitChoices(context) {
    const key = JSON.stringify([context.universeId, context.character, context.phase]);
    if (state.outfitScopeKey === key) return;
    state.outfitScopeKey = key;
    const generation = ++state.outfitGeneration;
    const select = $("fitting-room-outfit");
    const status = $("fitting-room-outfit-status");
    select.disabled = true;
    status.textContent = "Loading outfits…";
    try {
      const params = new URLSearchParams({character: context.character, phase: context.phase,
        universe_id: context.universeId, choices_only: "true"});
      const data = await context.fetchJson(`/api/costumes?${params}`);
      if (generation !== state.outfitGeneration || state.context !== context) return;
      const bases = data.costumes.filter(item => item.costume_type !== "outerwear");
      const layers = data.costumes.filter(item => item.costume_type === "outerwear");
      const options = [new Option("Choose an outfit", "")];
      for (const base of bases) {
        const group = document.createElement("optgroup");
        group.label = base.name;
        group.append(new Option(base.name, outfitValue(base.slug)));
        for (const layer of layers) {
          group.append(new Option(`${base.name} + ${layer.name}`, outfitValue(base.slug, layer.slug)));
        }
        options.push(group);
      }
      const current = outfitValue(context.costume, context.outerwear);
      if (!options.some(option => option.value === current || [...(option.children || [])].some(child => child.value === current))) {
        options.push(new Option(`${context.costume}${context.outerwear ? ` + ${context.outerwear}` : ""} (current)`, current));
      }
      select.replaceChildren(...options);
      select.value = current;
      select.disabled = false;
      status.textContent = bases.length ? "" : "No costume templates found for this phase.";
    } catch (error) {
      if (generation !== state.outfitGeneration) return;
      select.replaceChildren(new Option("Retry loading outfits", "__retry__"));
      select.disabled = false;
      status.textContent = error.message;
    }
  }

  $("fitting-room-outfit").addEventListener("change", event => {
    if (!state.context) return;
    if (event.target.value === "__retry__") {
      state.outfitScopeKey = "";
      void loadOutfitChoices(state.context);
      return;
    }
    if (!event.target.value) return;
    const [costume, outerwear] = JSON.parse(event.target.value);
    if (!costume) return;
    location.assign(route({...state.context, costume, outerwear}, "", ""));
  });

  function selectedImages(context, fit) {
    return views.flatMap(view => {
      const board = fit.container.boards[view];
      if (!board?.candidates[board.selected_id]?.image_path) return [];
      return [{
        view,
        src: `/api/fitting-rooms/fits/${encodeURIComponent(fit.fit_id)}/image/${encodeURIComponent(view)}?${query(context)}`,
        thumbnail: `/api/fitting-rooms/fits/${encodeURIComponent(fit.fit_id)}/candidates/${encodeURIComponent(board.selected_id)}/thumbnail?view=${encodeURIComponent(view)}&${query(context)}`,
        alt: `${fit.name} ${view}`,
      }];
    });
  }

  function openSelectedImage(context, entry, images) {
    context.openImage?.(entry.src, entry.alt, {images, wrapViews: true});
  }

  function fitEvidenceChoices(fit) {
    return views.flatMap(view => {
      const board = fit.container.boards[view];
      return (board?.slots || []).flatMap((candidateId, index) => {
        const candidate = board.candidates[candidateId];
        if (!candidate || candidate.status !== "COMPLETE" || !candidate.image_path) return [];
        return [{view, candidate, label: view.replaceAll("_", " ") + " · slot " + (index + 1)}];
      });
    });
  }

  function mountDesignReferences(context, fit, active, analyze) {
    const detail = $("fitting-room-design-references");
    const host = $("fitting-room-design-slots");
    const status = $("fitting-room-design-status");
    const modelButton = $("fitting-room-design-model");
    const endpoint = "/api/fitting-rooms/fits/" + encodeURIComponent(fit.fit_id) + "/references";
    const scope = query(context);
    const slots = [];
    let saved = null;
    let dirty = false;
    let busy = true;
    let saveTimer;
    let pendingSave = null;
    let saveFailed = false;
    let model = "";
    let submittedReferences = null;
    let submittedLabel = null;
    detail.open = false;
    host.replaceChildren();
    status.textContent = "Loading saved references…";

    function refreshControls() {
      const count = slots.filter(slot => slot.item).length;
      $("fitting-room-design-count").textContent = "(" + count + "/3)";
      analyze.disabled = busy || !saved;
      host.disabled = busy || !saved;
      modelButton.hidden = !count;
      modelButton.disabled = busy || !saved;
      if (submittedLabel && saved) {
        const earlier = JSON.stringify(submittedReferences) !== JSON.stringify(saved.references);
        submittedLabel.textContent = earlier ? "Design references from an earlier saved set" : "Design references used";
      }
    }

    function replace(slot, item) {
      if (slot.objectUrl) URL.revokeObjectURL(slot.objectUrl);
      slot.objectUrl = item?.file ? URL.createObjectURL(item.file) : "";
      slot.item = item;
      slot.caption.value = item?.caption || "";
      slot.caption.disabled = !item;
      slot.remove.disabled = !item;
      slot.preview.hidden = !item;
      if (item) {
        slot.preview.src = slot.objectUrl || endpoint + "/" + encodeURIComponent(item.id) + "?" + scope;
      } else {
        slot.preview.removeAttribute("src");
      }
    }

    function changed({debounce = false} = {}) {
      dirty = true;
      saveFailed = false;
      status.textContent = "Saving references…";
      refreshControls();
      clearTimeout(saveTimer);
      if (debounce) saveTimer = setTimeout(() => void saveChanges(), 350);
      else void saveChanges();
    }

    for (let index = 1; index <= 3; index++) {
      const row = document.createElement("section");
      row.className = "fitting-room-design-slot";
      const label = "Design reference " + index;
      const zone = document.createElement("div");
      zone.className = "wizard-image-input";
      zone.setAttribute("aria-label", label);
      const input = document.createElement("input");
      input.type = "file";
      input.accept = "image/*";
      input.setAttribute("aria-label", label);
      const preview = document.createElement("img");
      preview.alt = label + " preview";
      const captionLabel = document.createElement("label");
      captionLabel.textContent = label + " caption";
      const caption = document.createElement("input");
      caption.maxLength = 500;
      caption.placeholder = "What should this image guide?";
      captionLabel.append(caption);
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", "Remove " + label.toLowerCase());
      row.append(zone, input, preview, captionLabel, remove);
      host.append(row);
      const slot = {item: null, label, preview, caption, remove, objectUrl: ""};
      slots.push(slot);
      replace(slot, null);
      const isCurrent = () => active() && zone.isConnected && !busy;
      function choose(file, initialCaption = "") {
        if (!file || !isCurrent()) return;
        replace(slot, {file, caption: initialCaption});
        changed();
      }
      window.ZetImageInput.attach(zone, input, {
        inventoryContext: () => ({universeId: context.universeId, isCurrent}),
        onInventory: async item => {
          const file = await window.ZetInventory.create(context.universeId, isCurrent).imageFile(item);
          choose(file, String(item.label || item.tag || "").slice(0, 500));
        }
      });
      input.onchange = () => {
        choose(input.files?.[0]);
        input.value = "";
      };
      caption.oninput = () => {
        slot.item.caption = caption.value;
        changed({debounce: true});
      };
      remove.onclick = () => { replace(slot, null); changed(); };
    }

    function load(value) {
      saved = value;
      dirty = false;
      slots.forEach((slot, index) => replace(slot, value.references[index] ? {...value.references[index]} : null));
      refreshControls();
    }

    async function persistChanges() {
      while (dirty && active()) {
        dirty = false;
        const entries = slots.filter(slot => slot.item).map(slot => ({item: slot.item, caption: slot.item.caption.trim() || slot.label}));
        const form = new FormData();
        form.append("expected_revision", saved.revision);
        form.append("references", JSON.stringify(entries.map(({item, caption}) => ({id: item.id, caption}))));
        entries.forEach(({item}, index) => { if (item.file) form.append("image_" + (index + 1), item.file); });
        try {
          saved = await context.fetchJson(endpoint + "?" + scope, {method: "PUT", body: form});
        } catch (error) {
          if (dirty && active()) continue;
          dirty = true;
          saveFailed = true;
          if (active()) {
            detail.open = true;
            status.textContent = error.message;
          }
          return false;
        }
        entries.forEach(({item}, index) => {
          item.id = saved.references[index].id;
          delete item.file;
        });
        if (active()) refreshControls();
      }
      if (active() && !dirty) status.textContent = "Design references saved.";
      return !dirty;
    }

    function saveChanges() {
      clearTimeout(saveTimer);
      if (!pendingSave && dirty) {
        saveFailed = false;
        pendingSave = persistChanges().finally(() => { pendingSave = null; });
      }
      return pendingSave;
    }

    modelButton.textContent = "Choose vision model";
    modelButton.onclick = async () => {
      const selected = await window.ZetModelPicker.open({value: model, required: ["vision"]});
      if (!active() || !selected) return;
      model = selected;
      modelButton.textContent = selected;
    };

    refreshControls();
    void context.fetchJson(endpoint + "?" + scope).then(value => {
      if (!active()) return;
      load(value);
      status.textContent = "";
    }).catch(error => {
      if (active()) { detail.open = true; status.textContent = error.message; }
    }).finally(() => {
      if (active()) { busy = false; refreshControls(); }
    });

    return {
      flush: async () => (await saveChanges()) !== false,
      saveFailed: () => saveFailed,
      payload: () => ({expected_reference_revision: saved.revision, ...(model && saved.references.length ? {model} : {})}),
      showSubmitted: (label, items) => {
        submittedLabel = label;
        submittedReferences = items;
        refreshControls();
      },
      lock: value => { busy = value; refreshControls(); },
      dispose: () => {
        clearTimeout(saveTimer);
        slots.forEach(slot => { if (slot.objectUrl) URL.revokeObjectURL(slot.objectUrl); });
        host.replaceChildren();
      }
    };
  }

  function improveFit(context, fit, evidence = null) {
    const dialog = $("fitting-room-improve-dialog");
    const generation = ++state.improveGeneration;
    const active = () => dialog.open && generation === state.improveGeneration;
    let started = false;
    let requestVersion = 0;
    const direction = $("fitting-room-improve-direction");
    const draftKey = JSON.stringify([context.universeId, context.character, context.phase, context.costume, context.outerwear, fit.fit_id]);
    direction.value = state.improvementDirections.get(draftKey) || "";
    direction.oninput = () => state.improvementDirections.set(draftKey, direction.value);
    clearTimeout(state.improveTimer);
    const picker = $("fitting-room-improve-candidate");
    const choices = fitEvidenceChoices(fit);
    picker.replaceChildren(new Option("No fit candidate", ""),
      ...choices.map((item, index) => new Option(item.label, String(index))));
    const selectedEvidence = evidence ? choices.findIndex(item =>
      item.view === evidence.view && item.candidate.candidate_id === evidence.candidateId) : -1;
    picker.value = selectedEvidence >= 0 ? String(selectedEvidence) : "";
    $("fitting-room-improve-proposal").replaceChildren();
    const analyze = $("fitting-room-improve-analyze");
    analyze.disabled = false;
    $("fitting-room-improve-title").textContent = "Improve " + fit.name + " template";
    dialog.showModal();
    const references = mountDesignReferences(context, fit, active, analyze);
    async function closeImprove() {
      if (!references.saveFailed() && !await references.flush()) return;
      if (active()) dialog.close();
    }
    $("fitting-room-improve-close").onclick = closeImprove;
    dialog.oncancel = event => { event.preventDefault(); void closeImprove(); };
    dialog.onclose = () => {
      clearTimeout(state.improveTimer);
      references.dispose();
    };
    const render = proposal => {
      if (!active()) return;
      const host = $("fitting-room-improve-proposal"); host.replaceChildren();
      const heading = document.createElement("h3"); heading.textContent = "Template review · " + proposal.status; host.append(heading);
      if (proposal.summary) { const p=document.createElement("p"); p.textContent=proposal.summary; host.append(p); }
      if (proposal.design_references?.length) {
        const label = document.createElement("p");
        label.textContent = "Design references used";
        references.showSubmitted(label, proposal.design_references);
        const captions = document.createElement("ol");
        for (const image of proposal.design_references) {
          const caption = document.createElement("li");
          caption.textContent = image.caption;
          captions.append(caption);
        }
        host.append(label, captions);
      }
      if (proposal.error) {
        const error = document.createElement("p");
        error.textContent = proposal.error;
        host.append(error);
      }
      if (proposal.status === "PROPOSING" && proposal.progress?.status === "FAILED") {
        const error = document.createElement("p");
        error.textContent = proposal.progress.message || "Review stopped. Analyze again to retry.";
        host.append(error);
      } else if (proposal.status === "PROPOSING") {
        const p=document.createElement("p"); p.textContent=proposal.progress?.message || "Review in progress"; host.append(p);
        clearTimeout(state.improveTimer);
        const version = requestVersion;
        state.improveTimer = setTimeout(async () => {
          if (!active() || version !== requestVersion) return;
          try {
            const next = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "/template-proposals/" + proposal.proposal_id + "?" + query(context));
            if (version === requestVersion) render(next);
          } catch (error) {
            if (active() && version === requestVersion) {
              p.textContent = "Status unavailable. Retrying. " + error.message;
              state.improveTimer = setTimeout(() => render(proposal), 2500);
            }
          }
        }, 2500);
      }
      for (const rejected of proposal.rejected_findings || []) {
        const reason = document.createElement("p");
        reason.textContent = (rejected.source_id || "Correction") + " · " + (rejected.reasons || []).join(" ");
        host.append(reason);
        for (const [caption, value] of [["Before", rejected.before], ["Proposed", rejected.after]]) {
          if (value) { const pre = document.createElement("pre"); pre.textContent = `${caption}\n${value}`; host.append(pre); }
        }
      }
      const findings=proposal.findings||[];
      for (const finding of findings) {
        const label=document.createElement("label"), check=document.createElement("input"); check.type="checkbox"; check.value=finding.id;
        check.checked=(proposal.selected_ids||[]).includes(finding.id); check.disabled=proposal.status!=="REVIEW_READY";
        label.append(check,document.createTextNode(finding.source_id+" · "+finding.views.join(", ")+" · "+finding.rationale)); host.append(label);
        if (finding.review_note) { const note = document.createElement("p"); note.textContent = finding.review_note; host.append(note); }
        const before = document.createElement("pre");
        before.className = "template-finding-before";
        before.textContent = "Before\n" + finding.before;
        const after = document.createElement("pre");
        after.textContent = "After\n" + finding.after;
        host.append(before, after);
      }
      if (proposal.status === "REVIEW_READY" && findings.length) {
        const preview=document.createElement("button"); preview.type="button"; preview.textContent="Preview selected corrections";
        preview.disabled=!host.querySelector("input:checked");
        host.addEventListener("change",()=>preview.disabled=!host.querySelector("input:checked"));
        preview.addEventListener("click", async () => {
          preview.disabled = true;
          const version = requestVersion;
          try {
            const selected_ids = [...host.querySelectorAll("input:checked")].map(item => item.value);
            const next = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "/template-proposals/" + proposal.proposal_id + "/decisions?" + query(context), {
              method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify({selected_ids}),
            });
            if (version === requestVersion) render(next);
          } catch (error) {
            if (version !== requestVersion) return;
            const notice = document.createElement("p"); notice.textContent = error.message; host.append(notice);
            preview.disabled = false;
          }
        });
        host.append(preview);
      }
      if (proposal.previews) {
        const details=document.createElement("details"), summary=document.createElement("summary");summary.textContent="Compiled prompt previews";details.append(summary);
        for(const item of proposal.previews){const pre=document.createElement("pre");pre.textContent=item.view+"\n"+item.prompt;details.append(pre);} host.append(details);
        if(proposal.status==="REVIEW_READY"&&(proposal.diffs||[]).some(diff=>(diff.rows||[]).some(row=>row.kind!=="equal"&&row.kind!=="gap"))){
          const accept=document.createElement("button");accept.type="button";accept.textContent="Save selected changes to this fit";
          host.addEventListener("change", () => { accept.disabled = true; }, {once: true});
          accept.addEventListener("click", async () => {
            accept.disabled = true;
            const endpoint = "/api/fitting-rooms/fits/" + fit.fit_id + "/template-proposals/" + proposal.proposal_id;
            try {
              const next = await context.fetchJson(endpoint + "/accept?" + query(context), {
                method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({confirm: true}),
              });
              render(next);
            } catch (error) {
              const notice = document.createElement("p"); notice.textContent = error.message; host.append(notice);
              const reload = document.createElement("button"); reload.textContent = "Reload saved review";
              reload.onclick = async () => {
                try { render(await context.fetchJson(endpoint + "?" + query(context))); }
                catch (failure) { notice.textContent = failure.message; }
              };
              host.append(reload);
            }
          });
          host.append(accept);
        } else if (proposal.status === "REVIEW_READY" && proposal.selected_ids?.length) {
          const notice = document.createElement("p");
          notice.textContent = "The preview produced no source changes to save.";
          host.append(notice);
        }
      }
    };
    analyze.onclick = async () => {
      const selected = picker.value === "" ? null : choices[Number(picker.value)];
      const payload = {
        mode: selected ? "candidate" : "text",
        direction: $("fitting-room-improve-direction").value,
        source_ids: ["private-template.md"],
        expected_revision: fit.container.revision,
      };
      if (selected) {
        payload.view = selected.view;
        payload.candidate_id = selected.candidate.candidate_id;
      }
      started = true;
      requestVersion += 1;
      clearTimeout(state.improveTimer);
      references.lock(true);
      try {
        if (!await references.flush() || !active()) return;
        Object.assign(payload, references.payload());
        const current = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "?" + query(context));
        if (!active()) return;
        payload.expected_revision = current.container.revision;
        const proposal = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "/template-reviews?" + query(context), {
          method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
        });
        render(proposal);
      } catch (error) {
        if (active()) $("fitting-room-improve-proposal").textContent = error.message;
      } finally {
        if (active()) references.lock(false);
      }
    };
    void context.fetchJson("/api/fitting-rooms/fits/"+fit.fit_id+"/template-proposals?"+query(context))
      .then(saved=>{
        if (!active() || started || !saved.proposal) return;
        const proposal = saved.proposal;
        if (!state.improvementDirections.has(draftKey) && !direction.value) direction.value = proposal.direction || "";
        let missingEvidence = false;
        if (!evidence && proposal.mode === "candidate") {
          const index = choices.findIndex(item => item.view === proposal.view && item.candidate.candidate_id === proposal.candidate_id);
          if (index >= 0) picker.value = String(index);
          else {
            picker.value = "";
            missingEvidence = true;
          }
        }
        render(proposal);
        if (missingEvidence) {
          const notice = document.createElement("p");
          notice.textContent = "Previous image evidence is unavailable. Choose evidence or template only before analyzing.";
          $("fitting-room-improve-proposal").append(notice);
        }
      })
      .catch(error=>{if(active() && !started)$("fitting-room-improve-proposal").textContent=error.message;});
  }

  function fitTemplateActions(context, fit) {
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = context.outerwear ? "Edit outerwear template" : "Edit costume template";
    edit.addEventListener("click", () => window.ZetSourceEditor?.open({
      source_path: fit.template_path, source_label: `${fit.name} template`, editable: true,
      fitting_room: {name: fit.name, outerwear: Boolean(context.outerwear), href: route(context, fit.fit_id)},
    }, message => { $("fitting-room-status").textContent = message; }));
    const improve = document.createElement("button");
    improve.type = "button";
    improve.textContent = "Improve Template";
    improve.addEventListener("click", () => improveFit(context, fit));
    return [edit, improve];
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
      fit.promotion?.status === "COMPLETE" && fit.promotion_history?.some(item => !item.outdated) ? "Template promoted" : "";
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
    const actions = document.createElement("div");
    actions.className = "fitting-room-fit-actions";
    actions.append(...fitTemplateActions(context, fit));
    const tryOn = document.createElement("button");
    tryOn.type = "button";
    tryOn.textContent = "Try it on";
    tryOn.className = "fitting-room-primary";
    tryOn.disabled = fit.status === "RUNNING";
    tryOn.addEventListener("click", () => openRunDialog(context, fit));
    const resume = document.createElement("button");
    resume.type = "button";
    resume.textContent = "Resume";
    resume.hidden = !["INTERRUPTED", "FAILED"].includes(fit.status) || Boolean(fit.resume_unavailable);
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
    stop.hidden = !fit.stop_available;
    stop.disabled = Boolean(fit.attempt?.stop_requested);
    stop.addEventListener("click", async () => {
      try {
        await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}/stop?${query(context)}`, {
          method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({...context, expected_attempt_id: fit.attempt?.id || ""}),
        });
        await activate(context);
      } catch (error) { $("fitting-room-status").textContent = error.message; }
    });
    const template = edit;
    const improve = document.createElement("button"); improve.type="button"; improve.textContent="Improve Template";
    improve.addEventListener("click",()=>improveFit(context,fit));
    const promote = document.createElement("button"); promote.type = "button"; promote.textContent = "Promote template";
    promote.addEventListener("click", async () => {
      const dialog = $("fitting-room-promote-dialog");
      const form = $("fitting-room-promote-form");
      const host = $("fitting-room-promote-effects");
      const clear = $("fitting-room-promote-clear");
      const preserve = $("fitting-room-promote-preserve");
      const status = $("fitting-room-promote-status");
      const progress = $("fitting-room-promote-progress");
      const refresh = $("fitting-room-promote-refresh");
      const submit = form.querySelector('button[value="confirm"]');
      const cancel = form.querySelector('button[value="cancel"]');
      let preview = null;
      let generation = 0;
      let busy = false;
      let imageFailures = 0;
      let submittedToken = "";
      clear.checked = true;
      preserve.checked = true;
      progress.hidden = true;
      dialog.oncancel = event => { if (busy) event.preventDefault(); };
      dialog.onclose = () => {
        generation++;
        clear.onchange = preserve.onchange = refresh.onclick = form.onsubmit = null;
        promote.focus();
      };
      const load = async () => {
        if (submittedToken) return;
        const current = ++generation;
        preview = null;
        imageFailures = 0;
        host.replaceChildren();
        preserve.disabled = !clear.checked;
        submit.disabled = true;
        refresh.hidden = true;
        status.textContent = "Loading promotion review…";
        $("fitting-room-promote-explanation").textContent = "";
        const params = query(context);
        params.set("clear_original", String(clear.checked));
        params.set("preserve_locked", String(preserve.checked));
        try {
          const result = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "/promotion-preview?" + params);
          if (current !== generation || !dialog.open) return;
          preview = result;
          $("fitting-room-promote-target").textContent = "Copy to " + result.target +
            (result.shared_outerwear ? " · Shared outerwear master used by other combinations." : "") +
            " Dressing settings and clearing apply to this Original combination.";
          const settings = $("fitting-room-promote-settings");
          settings.replaceChildren();
          for (const view of views) {
            const setting = result.dressing_settings[view];
            if (!setting) continue;
            const row = document.createElement("li");
            const mode = dressingModes.find(([id]) => id === setting.mode)?.[1] || setting.mode;
            row.textContent = view.replaceAll("_", " ") + " · " + mode +
              (setting.costume_reference_view ? " from " + setting.costume_reference_view.replaceAll("_", " ") : "");
            settings.append(row);
          }
          const plan = result.clear_plan;
          const explanation = $("fitting-room-promote-explanation");
          const count = plan.removals.length;
          const extra = count - result.effects.length;
          explanation.textContent = !clear.checked
            ? "Copy the template and Dressing settings. Original images stay."
            : "Clear images from this Original combination. " +
              (preserve.checked ? "Locked images stay. " : "Removed locks are unbound and their Inventory entries archived where bound. ") +
              (result.effects.length ? "Check each image you approve removing. " : "No protected images require approval. ") +
              (extra ? extra + " other occupied slots will be cleared. " : "") +
              (plan.active_count ? plan.active_count + " active renders will be cancelled or superseded." : "");
          for (const effect of result.effects) {
            const card = document.createElement("label");
            card.className = "fitting-room-promote-effect";
            const check = document.createElement("input");
            check.type = "checkbox";
            check.value = effect.id;
            const action = effect.locked ? "Remove locked image" : "Remove selected image";
            check.setAttribute("aria-label", action + " " + effect.view.replaceAll("_", " ") + ", slot " + effect.slot);
            const image = document.createElement("img");
            image.alt = "";
            check.disabled = true;
            image.onload = () => { if (current === generation) check.disabled = false; };
            image.onerror = () => {
              if (current !== generation) return;
              imageFailures++;
              check.checked = false;
              check.disabled = true;
              status.textContent = "An image could not be loaded. Refresh the review to try again.";
              refresh.hidden = false;
              submit.disabled = true;
            };
            const params = query(context);
            params.set("preview", "card");
            image.src = "/api/character-containers/costume-dressing/views/" + encodeURIComponent(effect.view) +
              "/candidates/" + encodeURIComponent(effect.candidate_id) + "/image?" + params;
            card.append(check, image);
            if (effect.locked) {
              const icon = document.createElement("span");
              icon.className = "fitting-room-promote-lock";
              icon.innerHTML = window.ZetImageCardUI.iconMarkup("lock");
              icon.setAttribute("aria-hidden", "true");
              card.append(icon);
            }
            host.append(card);
          }
          status.textContent = "";
          submit.disabled = false;
        } catch (error) {
          if (current !== generation) return;
          status.textContent = error.message;
          refresh.hidden = false;
        }
      };
      clear.onchange = preserve.onchange = load;
      refresh.onclick = async () => {
        if (submittedToken) {
          refresh.disabled = true;
          try {
            const detail = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "?" + query(context));
            const outcome = detail.promotion;
            if (outcome?.confirmation_token === submittedToken && outcome.status === "COMPLETE") {
              dialog.close();
              $("fitting-room-status").textContent = "Template promoted.";
              await activate(context);
              return;
            }
            if (outcome?.confirmation_token === submittedToken && ["APPLYING", "TEMPLATE_SAVED", "RECIPE_SAVED"].includes(outcome.status)) {
              status.textContent = "Promotion is still in progress or interrupted. Refresh its status before continuing.";
              return;
            }
            const partial = outcome?.confirmation_token === submittedToken && outcome.status?.includes("INCOMPLETE");
            submittedToken = "";
            clear.disabled = false;
            preserve.disabled = !clear.checked;
            await load();
            if (partial) status.textContent = "Previous promotion partially completed (" + outcome.status + "). " + (outcome.error || "");
            return;
          } catch (error) {
            status.textContent = "Promotion outcome could not be confirmed. " + error.message;
            return;
          } finally { refresh.disabled = false; }
        }
        await load();
      };
      form.onsubmit = async event => {
        if (event.submitter?.value !== "confirm") return;
        event.preventDefault();
        if (busy || !preview || imageFailures) return;
        const approved = [...host.querySelectorAll("input:checked")].map(item => item.value);
        if (approved.length !== preview.effects.length) {
          status.textContent = "Check every affected image before promoting.";
          host.querySelector("input:not(:checked):not(:disabled)")?.focus();
          return;
        }
        submittedToken = preview.confirmation_token;
        busy = true;
        submit.disabled = cancel.disabled = clear.disabled = preserve.disabled = refresh.disabled = true;
        host.querySelectorAll("input").forEach(item => { item.disabled = true; });
        progress.hidden = false;
        status.textContent = "Promoting the template and settings…";
        try {
          await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "/promote?universe_id=" + encodeURIComponent(context.universeId), {
            method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({...context,
              confirmation_token: preview.confirmation_token, approved_effects: approved,
              clear_original: clear.checked, preserve_locked: preserve.checked})
          });
          busy = false;
          dialog.close();
          $("fitting-room-status").textContent = "Template promoted.";
          await activate(context);
        } catch (error) {
          status.textContent = error.message + " Refresh the review to check the saved promotion status before retrying.";
          preview = null;
          refresh.hidden = false;
          submit.disabled = true;
          try {
            const detail = await context.fetchJson("/api/fitting-rooms/fits/" + fit.fit_id + "?" + query(context));
            if (detail.promotion?.confirmation_token === submittedToken && detail.promotion?.status === "COMPLETE") {
              dialog.close();
              $("fitting-room-status").textContent = "Template promoted.";
              await activate(context);
            } else if (detail.promotion?.status?.includes("INCOMPLETE")) {
              status.textContent = "Promotion partially completed (" + detail.promotion.status + "). " +
                (detail.promotion.error || "") + " Refresh the review before continuing.";
            }
          } catch { status.textContent = "Promotion outcome could not be confirmed. Refresh the review before continuing."; }
        } finally {
          busy = false;
          progress.hidden = true;
          cancel.disabled = refresh.disabled = false;
          clear.disabled = Boolean(submittedToken);
          preserve.disabled = Boolean(submittedToken) || !clear.checked;
        }
      };
      dialog.showModal();
      await load();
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
    if (["INTERRUPTED", "FAILED"].includes(fit.status)) {
      const explanation = document.createElement("p");
      explanation.className = "muted";
      explanation.textContent = fit.resume_unavailable || "Resume keeps completed views and uses the template saved when this run started.";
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
        const imageSource = images.find(item => item.view === view);
        image.src = imageSource.thumbnail;
        image.alt = `Open ${fit.name} ${view} full screen`;
        image.loading = "lazy";
        button.append(image);
        button.addEventListener("click", () => openSelectedImage(context, imageSource, images));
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
    const selectAll = $("fitting-room-run-select-all");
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
      checkbox.disabled = view === "FRONT" && !fit.front_available;
      const title = document.createElement("span");
      title.className = "fitting-room-run-tile-title";
      title.append(checkbox, document.createTextNode(view.replaceAll("_", " ")));
      label.append(title);
      if (view !== "FRONT") {
        const saved = fit.dressing_settings?.[view] || {};
        const mode = document.createElement("select");
        mode.setAttribute("aria-label", `${view} Dressing mode for this run`);
        for (const [value, name] of dressingModes) {
          mode.add(new Option(name, value));
        }
        mode.value = saved.mode || "doll-dressing-ref";
        mode.dataset.view = view;
        const reference = document.createElement("select");
        reference.setAttribute("aria-label", `${view} Dressing reference view for this run`);
        for (const referenceView of views.filter(item => item !== view)) reference.add(new Option(referenceView.replaceAll("_", " "), referenceView));
        reference.value = saved.costume_reference_view || "FRONT";
        reference.disabled = mode.value === "doll-dressing-no-ref";
        reference.dataset.view = view;
        mode.addEventListener("change", () => { reference.disabled = mode.value === "doll-dressing-no-ref"; refreshRunViews(); });
        reference.addEventListener("change", refreshRunViews);
        const modeRow = document.createElement("span");
        modeRow.className = "fitting-room-run-tile-mode";
        modeRow.append(mode, reference);
        label.append(modeRow);
      }
      const body = document.createElement("span");
      body.className = "fitting-room-run-tile-body";
      const board = fit.container.boards[view];
      const selected = board.candidates[board.selected_id];
      if (selected?.image_path) {
        const image = document.createElement("img");
        image.src = `/api/fitting-rooms/fits/${encodeURIComponent(fit.fit_id)}/candidates/${encodeURIComponent(board.selected_id)}/thumbnail?view=${encodeURIComponent(view)}&${query(context)}`;
        image.alt = `Selected ${view} image to be replaced`;
        const preview = document.createElement("span");
        preview.className = "fitting-room-run-tile-preview";
        preview.append(image);
        body.append(preview);
      }
      if (view !== "FRONT") body.append(label.querySelector(".fitting-room-run-tile-mode"));
      label.append(body);
      checkbox.addEventListener("change", refreshRunViews);
      host.append(label);
    }
    selectAll.checked = true;
    selectAll.indeterminate = false;
    selectAll.onchange = () => {
      for (const input of host.querySelectorAll("input[type=checkbox]")) {
        if (!input.disabled) input.checked = selectAll.checked;
      }
      refreshRunViews();
    };
    function refreshRunViews(event) {
      const recipe = {...fit.dressing_settings};
      for (const mode of host.querySelectorAll("select[data-view]:first-child")) {
        const reference = host.querySelector(`select[data-view="${mode.dataset.view}"]:last-child`);
        recipe[mode.dataset.view] = {mode: mode.value,
          costume_reference_view: mode.value === "doll-dressing-no-ref" ? "" : reference.value};
      }
      try {
        const inputs = [...host.querySelectorAll("input[type=checkbox]")];
        if (event?.target?.type === "checkbox" && !event.target.checked) {
          for (const input of inputs) {
            if (input.checked && dependsOn(input.value, event.target.value, recipe)) input.checked = false;
          }
        }
        const roots = inputs.filter(item => item.checked).map(item => item.value);
        if (!fit.front_available && !roots.includes("FRONT")) roots.unshift("FRONT");
        const planned = requiredViews(roots, recipe);
        const checked = new Set(roots);
        for (const view of planned) checked.add(view);
        for (const input of inputs) input.checked = checked.has(input.value);
        $("fitting-room-run-confirm").disabled = planned.length === 0;
        selectAll.checked = inputs.every(input => input.checked);
        selectAll.indeterminate = !selectAll.checked && inputs.some(input => input.checked);
        $("fitting-room-run-feedback").textContent = planned.length ? `This run includes ${planned.map(view => view.replaceAll("_", " ")).join(", ")}.` : "Select one or more views.";
      } catch (error) {
        $("fitting-room-run-confirm").disabled = true;
        $("fitting-room-run-feedback").textContent = error.message;
      }
    }
    for (const input of host.querySelectorAll("input[type=checkbox]")) input.addEventListener("change", refreshRunViews);
    refreshRunViews();
    $("fitting-room-run-form").onsubmit = async event => {
      if (event.submitter?.value !== "confirm") return;
      event.preventDefault();
      const selected = [...host.querySelectorAll("input:checked")].map(item => item.value);
      const approvedEffects = selected.flatMap(view => {
        const board = fit.container.boards[view];
        if (Object.values(board.candidates).some(candidate => candidate.locked)) {
          $("fitting-room-status").textContent = `Unlock ${view.replaceAll("_", " ")} before replacing its images.`;
          return [null];
        }
        return board.selected_id ? [`select:${board.selected_id}`] : [];
      });
      if (approvedEffects.includes(null)) return;
      if (approvedEffects.length && !window.confirm(`This run will replace ${approvedEffects.length} selected image${approvedEffects.length === 1 ? "" : "s"}. Continue?`)) return;
      const modes = Object.fromEntries([...host.querySelectorAll("select[data-view]")].filter(item => item.matches(":first-child"))
        .map(item => [item.dataset.view, {mode: item.value,
          costume_reference_view: host.querySelector(`select[data-view="${item.dataset.view}"]:last-child`).value}]));
      try {
        await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}/try-on?universe_id=${encodeURIComponent(context.universeId)}`, {
          method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({...context, views: selected, modes, aspect_ratio: aspect.value,
            approved_effects: approvedEffects,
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
        $("fitting-room-outfit-control").hidden = true;
        $("fitting-room-return").hidden = false;
        $("fitting-room-create-controls").hidden = true;
        $("fitting-room-workspace-controls").hidden = true;
        const detail = await context.fetchJson(`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}?${query(context)}`);
        if (generation !== state.generation) return;
        $("fitting-room-status").textContent = "";
        $("fitting-room-title").textContent = `${detail.name} · ${context.view.replaceAll("_", " ")}`;
        $("fitting-room-create").hidden = true;
        $("fitting-room-new-name").hidden = true;
        const board = detail.container.boards[context.view];
        const cards = Object.entries(board.candidates).filter(([, candidate]) => board.slots.includes(candidate.candidate_id));
        const grid = document.createElement("div");
        grid.className = "character-hub-grid";
        const fitActions = document.createElement("div");
        fitActions.className = "fitting-room-fit-actions";
        fitActions.append(...fitTemplateActions(context, detail));
        const images = cards.filter(([, candidate])=>candidate.image_path).map(([id,candidate])=>({
          id,
          src:`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/candidates/${encodeURIComponent(id)}/image?view=${encodeURIComponent(context.view)}&${query(context)}`,
          alt:`${detail.name} ${context.view} slot ${candidate.slot}`}));
        const selectedViews = selectedImages(context, detail);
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
            imageButton.append(image);
            imageButton.addEventListener("click", () => {
              if (id === board.selected_id) {
                openSelectedImage(context, selectedViews.find(item => item.view === context.view), selectedViews);
              } else {
                const entry = images.find(item => item.id === id);
                context.openImage?.(entry.src, entry.alt, {images});
              }
            });
            card.append(imageButton);
          }
          const action=document.createElement("button"); action.type="button";
          if(["SUBMITTING","QUEUED","RUNNING","DISPATCHING"].includes(candidate.status)){action.textContent="Cancel render";action.disabled=false;}
          else {action.textContent=board.selected_id===id?"Selected":"Select";action.disabled=board.selected_id===id||candidate.status!=="COMPLETE";}
          action.addEventListener("click",async()=>{try{await context.fetchJson(`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/views/${encodeURIComponent(context.view)}/candidates/${encodeURIComponent(id)}/action?universe_id=${encodeURIComponent(context.universeId)}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...context,action:["SUBMITTING","QUEUED","RUNNING","DISPATCHING"].includes(candidate.status)?"cancel":"select",expected_revision:detail.container.revision,expected_candidate_id:id,expected_attempt_id:candidate.attempt_id||""})});await activate(context);}catch(error){$("fitting-room-status").textContent=error.message;}}); card.append(action);
          if (candidate.status === "COMPLETE" && candidate.image_path && board.slots.includes(id)) {
            const improve = document.createElement("button");
            improve.type = "button";
            improve.textContent = "Improve";
            improve.addEventListener("click", () => improveFit(context, detail, {view: context.view, candidateId: id}));
            card.append(improve);
          }
          grid.append(card);
        }
        const promptSection = document.createElement("section");
        promptSection.className = "fitting-room-render-prompt";
        const promptHeading = document.createElement("h2");
        promptHeading.textContent = "Render prompt";
        promptSection.append(promptHeading);
        const prompts = new Map();
        const missingSlots = [];
        for (const [, candidate] of cards.sort((left, right) => left[1].slot - right[1].slot)) {
          const promptText = candidate.render_request?.prompt ?? candidate.prompt;
          if (typeof promptText !== "string" || !promptText) {
            missingSlots.push(candidate.slot);
            continue;
          }
          const inputs = candidate.render_request?.inputs || [];
          const bindings = inputs.map(input => [input.sha256, input.role, input.label, input.view, input.source_view, input.render_mode]);
          const key = JSON.stringify([promptText, bindings, inputs.some(input => !input.sha256) ? candidate.candidate_id : ""]);
          const group = prompts.get(key) || {promptText, inputs, candidates: []};
          group.candidates.push(candidate);
          prompts.set(key, group);
        }
        if (!prompts.size && !missingSlots.length) {
          const empty = document.createElement("p");
          empty.className = "muted";
          empty.textContent = "No submitted prompt is recorded for this view yet.";
          promptSection.append(empty);
        }
        for (const {promptText, inputs, candidates} of prompts.values()) {
          const attribution = document.createElement("p");
          attribution.textContent = `Slots ${candidates.map(candidate => candidate.slot).join(", ")}`;
          const pre = document.createElement("pre");
          pre.textContent = promptText;
          promptSection.append(attribution, pre);
          if (inputs.length) {
            const strip = document.createElement("div");
            strip.className = "fitting-room-reference-strip";
            inputs.forEach((input, index) => {
              const figure = document.createElement("figure");
              const caption = document.createElement("figcaption");
              const label = [input.label || input.role || "Reference", input.view || input.source_view].filter(Boolean).join(" · ");
              caption.textContent = `${index + 1}. ${label}`;
              const image = document.createElement("img");
              image.alt = caption.textContent;
              image.loading = "lazy";
              let candidateIndex = 0;
              const load = () => {
                if (candidateIndex >= candidates.length) {
                  const unavailable = document.createElement("span");
                  unavailable.textContent = "Reference unavailable";
                  image.replaceWith(unavailable);
                  return;
                }
                const candidate = candidates[candidateIndex++];
                image.src = `/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/views/${encodeURIComponent(context.view)}/candidates/${encodeURIComponent(candidate.candidate_id)}/inputs/${index + 1}?${query(context)}`;
              };
              image.addEventListener("error", load);
              figure.append(image, caption);
              strip.append(figure);
              load();
            });
            promptSection.append(strip);
          }
        }
        if (missingSlots.length) {
          const missing = document.createElement("p");
          missing.className = "muted";
          missing.textContent = `No prompt recorded for slots ${missingSlots.join(", ")}.`;
          promptSection.append(missing);
        }
        const host = $("fitting-room-fits");
        const settingsPanel = document.createElement("section");
        settingsPanel.className = "fitting-room-render-prompt";
        const settingsTitle = document.createElement("h2");
        settingsTitle.textContent = "Dressing settings";
        const savedSettings = detail.dressing_settings?.[context.view] || {mode: "doll-dressing-ref", costume_reference_view: "FRONT"};
        const mode = document.createElement("select");
        mode.setAttribute("aria-label", "Dressing mode");
        for (const [value, label] of dressingModes) mode.add(new Option(label, value));
        mode.value = savedSettings.mode;
        const reference = document.createElement("select");
        reference.setAttribute("aria-label", "Dressing reference view");
        for (const view of views.filter(item => item !== context.view)) reference.add(new Option(view.replaceAll("_", " "), view));
        reference.value = savedSettings.costume_reference_view || "FRONT";
        reference.disabled = mode.value === "doll-dressing-no-ref";
        mode.addEventListener("change", () => { reference.disabled = mode.value === "doll-dressing-no-ref"; });
        const saveSettings = document.createElement("button");
        saveSettings.type = "button";
        saveSettings.textContent = "Save settings and clear this view";
        saveSettings.addEventListener("click", async () => {
          const selectedId = board.selected_id;
          const selected = selectedId ? board.candidates[selectedId] : null;
          if (Object.values(board.candidates).some(candidate => candidate.locked)) {
            $("fitting-room-status").textContent = `Unlock ${context.view.replaceAll("_", " ")} before changing its settings.`;
            return;
          }
          if (selected && !window.confirm(`Changing this view's settings clears its selected image in slot ${selected.slot}. Continue?`)) return;
          try {
            await context.fetchJson(`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/views/${encodeURIComponent(context.view)}/settings?universe_id=${encodeURIComponent(context.universeId)}`, {
              method: "PUT", headers: {"Content-Type": "application/json"},
              body: JSON.stringify({...context, settings: {mode: mode.value, costume_reference_view: mode.value === "doll-dressing-no-ref" ? "" : reference.value},
                approved_effects: selectedId ? [`select:${selectedId}`] : [], expected_revision: detail.container.revision}),
            });
            await activate(context);
          } catch (error) { $("fitting-room-status").textContent = error.message; }
        });
        settingsPanel.append(settingsTitle, mode, reference, saveSettings);
        const runControls = document.createElement("div");
        runControls.className = "fitting-room-fit-actions";
        const stop = document.createElement("button");
        stop.type = "button";
        stop.textContent = "Stop Try it on";
        stop.hidden = !detail.stop_available;
        stop.disabled = Boolean(detail.attempt?.stop_requested);
        stop.addEventListener("click", async () => {
          stop.disabled = true;
          try {
            await context.fetchJson(`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/stop?${query(context)}`, {
              method: "POST", headers: {"Content-Type": "application/json"},
              body: JSON.stringify({...context, expected_attempt_id: detail.attempt?.id || ""}),
            });
            await activate(context);
          } catch (error) { $("fitting-room-status").textContent = error.message; stop.disabled = false; }
        });
        const resume = document.createElement("button");
        resume.type = "button";
        resume.textContent = "Resume Try it on";
        resume.hidden = !["INTERRUPTED", "FAILED"].includes(detail.status) || Boolean(detail.resume_unavailable);
        resume.addEventListener("click", async () => {
          resume.disabled = true;
          try {
            await context.fetchJson(`/api/fitting-rooms/fits/${encodeURIComponent(context.fitId)}/resume?${query(context)}`, {
              method: "POST", headers: {"Content-Type": "application/json"},
              body: JSON.stringify({...context, expected_attempt_id: detail.attempt?.id || ""}),
            });
            await activate(context);
          } catch (error) { $("fitting-room-status").textContent = error.message; }
          finally { resume.disabled = false; }
        });
        runControls.append(resume, stop);
        host.replaceChildren(fitActions, runControls, settingsPanel, grid, promptSection);
        if (detail.status === "RUNNING" && !document.hidden) {
          clearTimeout(state.timer);
          state.timer = setTimeout(() => void activate(context), 2500);
        }
        return;
      }
      $("fitting-room-return").hidden = true;
      $("fitting-room-outfit-control").hidden = false;
      await loadOutfitChoices(context);
      if (generation !== state.generation) return;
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
        try {
          const detail = await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}?${query(context)}`);
          state.details.set(fit.fit_id, detail);
          return renderFit(context, detail);
        } catch (error) {
          const prior = state.details.get(fit.fit_id);
          if (prior) return renderFit(context, prior);
          const panel = document.createElement("section");
          panel.className = "fitting-room-fit character-hub-group";
          panel.dataset.fitId = fit.fit_id;
          const message = document.createElement("p");
          message.className = "action-message error";
          message.textContent = error.message;
          const stop = document.createElement("button");
          stop.type = "button";
          stop.textContent = "Stop";
          stop.hidden = !fit.stop_available;
          stop.addEventListener("click", async () => {
            try {
              await context.fetchJson(`/api/fitting-rooms/fits/${fit.fit_id}/stop?${query(context)}`, {
                method: "POST", headers: {"Content-Type": "application/json"},
                body: JSON.stringify({...context, expected_attempt_id: fit.attempt?.id || ""}),
              });
              await activate(context);
            } catch (stopError) { message.textContent = stopError.message; }
          });
          panel.append(message, stop);
          return panel;
        }
      }));
      if (generation !== state.generation) return;
      host.replaceChildren(...panels);
      const priorHistory = $("fitting-room-promotion-history");
      const wasExpanded = priorHistory?.open ?? false;
      const history = data.fits.flatMap(fit => (state.details.get(fit.fit_id)?.promotion_history || [])
        .map(item => ({...item, fit_id: fit.fit_id})))
        .sort((left, right) => right.promoted_at.localeCompare(left.promoted_at));
      const historySection = document.createElement("details");
      historySection.id = "fitting-room-promotion-history";
      historySection.open = wasExpanded;
      const summary = document.createElement("summary");
      summary.textContent = "Promotion history";
      historySection.append(summary);
      for (const item of history) {
        const row = document.createElement("p");
        const date = new Date(item.promoted_at);
        const timestamp = Number.isNaN(date.getTime()) ? item.promoted_at : date.toLocaleString();
        row.textContent = `${item.fit_name} · Promoted ${timestamp}${item.outdated ? " · fit template outdated" : ""}`;
        historySection.append(row);
      }
      $("fitting-room-fits").append(historySection);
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
    } catch (error) {
      if (generation === state.generation) {
        $("fitting-room-status").textContent = error.message;
        if (context.fitId && context.view && !document.hidden) {
          clearTimeout(state.timer);
          state.timer = setTimeout(() => void activate(context), 2500);
        }
      }
    }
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
      const context = state.context;
      const images = side.fit ? selectedImages(context, side.fit) : views.flatMap(originalView =>
        state.original?.boards?.[originalView]?.selected_id ? [{
          view: originalView,
          src: `/api/fitting-rooms/original-image/${encodeURIComponent(originalView)}?${query(context)}`,
          alt: `Original ${originalView}`,
        }] : []);
      const entry = images.find(item => item.view === view);
      const image = document.createElement("img");
      if (!entry) {
        image.hidden = true;
        const empty=document.createElement("p"); empty.textContent="No selected image"; box.append(label,empty); return box;
      }
      image.src = entry.src;
      image.alt = entry.alt;
      image.addEventListener("click", () => openSelectedImage(context, entry, images));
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

  window.ZetFittingRoom = {activate, route, deactivate() { state.generation += 1; clearTimeout(state.timer); clearTimeout(state.improveTimer); $("fitting-room-improve-dialog").close(); }};
})();
