import {mountCandidateBoard, confirmCandidateDeletion} from "./candidate_board_component.js?v=20261218-mirror-lock-style";

"use strict";

(() => {
  const BODY_VIEWS = ["FRONT", "FRONT_LEFT_3_4", "FRONT_RIGHT_3_4", "LEFT_PROFILE", "RIGHT_PROFILE", "BACK_LEFT_3_4", "BACK_RIGHT_3_4", "BACK"];
  const PAIR_VIEW_ORDER = ["FRONT", "FRONT_LEFT_3_4", "LEFT_PROFILE", "BACK_LEFT_3_4", "BACK", "BACK_RIGHT_3_4", "RIGHT_PROFILE", "FRONT_RIGHT_3_4"];
  const HEAD_OFFSETS = [2, 1, -1, -2];
  let state;
  let sharedBoard;
  const boardHost = document.querySelector("#costume-poses-board-host");
  const dialogHost = document.querySelector("#costume-poses-dialog-host");
  const title = view => view.replaceAll("_", " ");
  const headViewsFor = bodyView => {
    const index = PAIR_VIEW_ORDER.indexOf(bodyView);
    return index < 0 ? [] : HEAD_OFFSETS.map(offset => PAIR_VIEW_ORDER[(index + offset + PAIR_VIEW_ORDER.length) % PAIR_VIEW_ORDER.length]);
  };
  function route(options, board = null) {
    const params = new URLSearchParams({page:board ? "costume-poses-board" : "costume-poses",
      character:options.character, phase:options.phase, costume:options.costume,
      outerwear:options.outerwear || "", universe_id:options.universeId || options.universe_id});
    if (board) { params.set("body_view", board.body_view); params.set("head_view", board.head_view); }
    return `/?${params}`;
  }
  const esc = value => String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[char]);

  async function activate(options) {
    deactivate();
    const {board, confirmProtectedEffects, ...scope} = options;
    const current = state = {options:scope, board, confirmProtectedEffects};
    document.querySelector("#costume-poses-status").textContent = "";
    try {
      await refresh();
    } catch (error) {
      if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
    }
    if (state === current) {
      const page = document.querySelector("#costume-poses-page");
      page.hidden = false;
      page.classList.add("active");
    }
  }

  function deactivate() {
    sharedBoard?.dispose(); sharedBoard = null;
    if (state?.timer) clearInterval(state.timer);
    if (state?.proposalTimer) clearInterval(state.proposalTimer);
    document.querySelectorAll("dialog[data-pose-run-dialog]").forEach(dialog => dialog.close());
    state = null;
    const page = document.querySelector("#costume-poses-page");
    if (page) { page.hidden = true; page.classList.remove("active"); }
  }

  async function refresh() {
    if (!state) return;
    const current = state;
    const query = new URLSearchParams({...current.options, universe_id:current.options.universeId});
    const endpoint = current.board ? `/api/costume-poses/pair?${new URLSearchParams({...current.options, universe_id:current.options.universeId, ...current.board})}`
      : `/api/costume-poses?${query}`;
    const response = await fetch(endpoint);
    if (!response.ok) throw new Error(await response.text());
    const data = await response.json();
    if (state !== current) return;
    if (current.board) renderPair(data.pair, data.revision);
    else render(data);
    try {
      await loadGuidance();
    } catch (error) {
      if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
    }
  }

  function guidanceQuery(scope) {
    const current = state;
    const [body_view = "", head_view = ""] = document.querySelector("#costume-poses-guidance-pair").value.split(":");
    return new URLSearchParams({...current.options, universe_id:current.options.universeId, scope,
      character:current.options.character, phase:current.options.phase, costume:current.options.costume,
      outerwear:current.options.outerwear || "", body_view, head_view});
  }

  async function loadGuidance() {
    const current = state;
    if (!current) return;
    const scope = document.querySelector("#costume-poses-guidance-scope").value;
    const query = guidanceQuery(scope).toString();
    const key = scope + ":" + query;
    current.guidanceKey = key;
    const guidanceText = document.querySelector("#costume-poses-guidance-text");
    guidanceText.disabled = true;
    document.querySelector("#costume-poses-guidance-pair-fields").hidden = scope !== "pair";
    const response = await fetch(`/api/costume-poses/template?${query}`);
    if (!response.ok) throw new Error(await response.text());
    const value = await response.json();
    if (state !== current || current.guidanceKey !== key) return;
    current.guidanceKey = key;
    current.guidanceScope = scope;
    document.querySelector("#costume-poses-guidance-revision").textContent = `Revision ${value.revision}`;
    current.guidanceRevision = value.revision;
    const drafts = current.guidanceDrafts || (current.guidanceDrafts = new Map());
    const draft = drafts.get(key);
    if (draft) guidanceText.value = draft.text;
    else {
      guidanceText.value = value.text;
    }
    guidanceText.disabled = false;
  }

  function sourceBoardLink(source, bodyView, headView, options) {
    const view = source === "costume-dressing" ? bodyView : headView;
    const params = new URLSearchParams({...options, page:"character-asset-container",
      pipeline:source, view, universe_id:options.universeId || options.universe_id});
    return `/?${params}`;
  }

  function showProposal(record) {
    const root = document.querySelector("#costume-poses-template-proposal");
    if (!record) { root.hidden = true; root.replaceChildren(); return; }
    root.hidden = false;
    const scope = record.scope || {};
    const scopeLabel = [scope.type, scope.character, scope.phase, scope.costume, scope.outerwear,
      scope.body_view, scope.head_view].filter(Boolean).join(" · ");
    const upstream = (record.upstream_findings || []).map(item =>
      `<li>${esc(item.finding)} · <a href="${esc(sourceBoardLink(item.source, scope.body_view, scope.head_view, state.options))}">Open ${esc(item.source)} ${esc(title(item.source === "costume-dressing" ? scope.body_view : scope.head_view))} board</a></li>`).join("");
    root.innerHTML = `<p>${esc(record.status)} · ${esc(record.summary || record.error || "Review is being prepared.")}</p>
      ${record.rationale ? `<p>${esc(record.rationale)}</p>` : ""}
      ${scopeLabel ? `<p>Guidance scope · ${esc(scopeLabel)}</p>` : ""}
      ${upstream ? `<h3>Check the source image</h3><ul>${upstream}</ul>` : ""}
      ${record.status === "READY" ? `<details><summary>Compiled prompt before</summary><pre>${esc(record.before_prompt || "")}</pre></details>
        <details><summary>Compiled prompt after</summary><pre>${esc(record.after_prompt || "")}</pre></details>
        <details><summary>Suggested guidance</summary><pre>${esc(record.replacement || "")}</pre></details>
        <button type="button" data-pose-accept-proposal="${esc(record.proposal_id)}" data-pose-proposal-revision="${esc(record.revision)}">Save this scope</button>` : ""}`;
  }

  async function pollProposal(current) {
    if (state !== current || !current.proposalId) return;
    const response = await fetch(`/api/costume-poses/template/proposals/${encodeURIComponent(current.proposalId)}?universe_id=${encodeURIComponent(current.options.universeId)}`);
    const record = await response.json();
    if (!response.ok) throw new Error(record.detail || "Could not load the guidance proposal.");
    if (state !== current) return;
    showProposal(record);
    if (["READY", "FAILED", "ACCEPTED"].includes(record.status) && current.proposalTimer) {
      clearInterval(current.proposalTimer);
      current.proposalTimer = null;
    }
  }

  async function startProposal(candidateId = "", bodyView = "", headView = "") {
    if (!state) return;
    const current = state;
    const scope = document.querySelector("#costume-poses-guidance-scope").value;
    if (!bodyView || !headView) [bodyView, headView] = document.querySelector("#costume-poses-guidance-pair").value.split(":");
    const response = await fetch(`/api/costume-poses/template/proposals?${guidanceQuery(scope)}`, {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({direction:document.querySelector("#costume-poses-template-direction").value,
        expected_revision:current.guidanceRevision, candidate_id:candidateId})});
    const value = await response.json();
    if (!response.ok) throw new Error(value.detail || "Could not start guidance review.");
    if (state !== current) return;
    current.proposalId = value.proposal_id;
    showProposal(value);
    if (current.proposalTimer) clearInterval(current.proposalTimer);
    current.proposalTimer = setInterval(() => void pollProposal(current).catch(error => {
      if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
    }), 2500);
    void pollProposal(current).catch(error => { document.querySelector("#costume-poses-status").textContent = error.message; });
  }

  function render(data) {
    state.data = data;
    const pairSelect = document.querySelector("#costume-poses-guidance-pair");
    const priorPair = pairSelect.value;
    const pairs = data.groups.flatMap(group => group.pairs);
    pairSelect.innerHTML = pairs.map(pair => `<option value="${esc(pair.key)}">Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))}</option>`).join("");
    if (pairs.some(pair => pair.key === priorPair)) pairSelect.value = priorPair;
    document.querySelector("#costume-poses-run-selected").disabled = false;
    state.revision = data.revision;
    document.querySelector("#costume-poses-context").textContent =
      `${data.scope.character} · ${data.scope.phase} · ${data.scope.costume}${data.scope.outerwear ? ` + ${data.scope.outerwear}` : ""}`;
    document.querySelector("#costume-poses-page-title").textContent = "Poses";
    document.querySelector("#costume-poses-pair-navigation").hidden = !state.board;
    document.querySelector("#costume-poses-return").href = route(state.options);
    document.querySelector("#costume-poses-groups").hidden = Boolean(state.board);
    boardHost.hidden = true;
    sharedBoard?.dispose(); sharedBoard = null;
    const groups = state.board
      ? data.groups.filter(group => group.body_view === state.board.body_view)
        .map(group => ({...group, pairs:group.pairs.filter(pair => pair.head_view === state.board.head_view)}))
      : data.groups;
    if (!state.board) {
      document.querySelector("#costume-poses-groups").innerHTML = data.groups.map(group => `
        <section class="character-hub-group"><h2>${esc(title(group.body_view))}</h2>
        <div class="character-hub-grid">${group.pairs.map(pair => {
          const locked = pair.candidates.find(candidate => candidate.locked);
          const href = route(state.options, pair);
          const image = locked ? `/api/costume-poses/pair/image/${encodeURIComponent(locked.id)}?${new URLSearchParams({...state.options, universe_id:state.options.universeId, body_view:pair.body_view, head_view:pair.head_view, preview:"card"})}` : "";
          return `<article class="character-hub-card"><a href="${esc(href)}">Head ${esc(title(pair.head_view))}</a>
            <a href="${esc(href)}">${image ? `<img src="${esc(image)}" alt="Locked Head ${esc(title(pair.head_view))}" loading="lazy">` : "No locked image"}</a></article>`;
        }).join("")}</div></section>`).join("");
    } else {
      document.querySelector("#costume-poses-groups").innerHTML = groups.map(group => `
        <section class="costume-pose-group"><h2>${esc(title(group.body_view))}</h2>
          ${group.aligned.available ? `<p>Aligned source · ${esc(group.aligned.quality)} · Head ${esc(title(group.body_view))}</p>` :
            `<p>Costume Dressing ${esc(title(group.body_view))} is missing. Open Dressing to publish it.</p>`}
          <div class="costume-pose-pairs">${group.pairs.map(pair => `
            <article class="costume-pose-pair"><h3><a href="${esc(route(state.options, pair))}">Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))}</a></h3>

              ${pair.available ? `<p>${pair.candidates.filter(candidate => candidate.status === "COMPLETE").length} finished · ${pair.candidates.filter(candidate => candidate.status === "FAILED").length} failed · ${pair.selected_id ? "Selection saved" : "No selection"}</p>
                ${pair.candidates.filter(candidate => candidate.status === "FAILED").map(candidate => `<p role="status">Candidate ${candidate.slot} failed · ${esc(candidate.error || "No error detail")}</p>`).join("")}
                <details><summary>Current locked inputs</summary><div class="costume-pose-candidates">
                  <figure><img data-pose-fullscreen role="button" tabindex="0" loading="lazy" src="/api/costume-poses/source/costume-dressing/${encodeURIComponent(pair.body_view)}?${new URLSearchParams({...state.options,universe_id:state.options.universeId,preview:"card"})}" alt="Input 1, current Costume Dressing ${esc(title(pair.body_view))}, ${esc(group.aligned.quality)}"><figcaption>1 · Costume Dressing · ${esc(title(pair.body_view))} · ${esc(group.aligned.quality)}</figcaption></figure>
                  <figure><img data-pose-fullscreen role="button" tabindex="0" loading="lazy" src="/api/costume-poses/source/head-image-edit/${encodeURIComponent(pair.head_view)}?${new URLSearchParams({...state.options,universe_id:state.options.universeId,preview:"card"})}" alt="Input 2, current Head Image Edit ${esc(title(pair.head_view))}, ${esc(pair.head_source.quality)}"><figcaption>2 · Head Image Edit · ${esc(title(pair.head_view))} · ${esc(pair.head_source.quality)}</figcaption></figure>
                </div></details>

                <details><summary>Compiled prompt</summary><button type="button" data-pose-prompt="${esc(pair.body_view)}:${esc(pair.head_view)}">Refresh prompt preview</button><p data-pose-prompt-provenance></p><pre data-pose-prompt-text></pre></details>
                ${pair.candidates.some(candidate => ["PREPARED", "SUBMITTING", "QUEUED", "RUNNING"].includes(candidate.status)) ? `<button type="button" data-pose-stop="${esc(pair.body_view)}:${esc(pair.head_view)}">Stop queued work</button>` : ""}
                ${pair.candidates.some(candidate => candidate.status === "FAILED") ? `<button type="button" data-pose-retry="${esc(pair.body_view)}:${esc(pair.head_view)}">Retry failed candidates</button>` : ""}
                ${pair.candidates.some(candidate => candidate.status === "COMPLETE") ? `<button type="button" data-pose-review="${esc(pair.body_view)}:${esc(pair.head_view)}">Luna Review · ${esc(pair.review?.status || "Ready")}</button>` : ""}
                ${pair.review?.status === "COMPLETE" ? `<ol>${(pair.review.entries || []).map(entry => `<li>${esc(entry.candidate_id === pair.selected_id ? "Selected · " : "")}${esc(entry.review)}</li>`).join("")}</ol>` : ""}
                ${pair.review?.missing_slots?.length ? `<p>Review excluded unavailable candidate slots: ${pair.review.missing_slots.map(item => `${esc(item.slot)} (${esc(item.status)})`).join(", ")}.</p>` : ""}
                ${pair.review?.status === "FAILED" ? `<p role="status">${esc(pair.review.error || "Luna Review failed.")}</p>` : ""}` :
                `<p>${pair.missing.map(source => `${esc(source.pipeline)} ${esc(title(source.view))} is missing`).join(" · ")}</p>`}
              <div class="costume-pose-candidates" data-pose-slot-grid>${pair.candidates.map(candidate => candidate.status !== "COMPLETE" ? `<article class="character-hub-card"><p>Slot ${candidate.slot} · ${esc(candidate.status)}</p></article>` : `
                <article class="character-hub-card"><img data-pose-fullscreen data-pose-ref-changed="${candidate.reference_changed ? "true" : "false"}" role="button" tabindex="0" loading="lazy" src="/api/costume-poses/pair/image/${encodeURIComponent(candidate.id)}?${new URLSearchParams({...state.options,universe_id:state.options.universeId,body_view:pair.body_view,head_view:pair.head_view,preview:"card"})}" alt="Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))} candidate ${candidate.slot}, ${esc(candidate.quality)}">
                  <p>${esc(candidate.quality)}${candidate.id === pair.selected_id ? " · Selected" : ""}${candidate.id === pair.previous_selection_id ? " · Previous selection" : ""}${candidate.locked ? " · Locked" : ""}</p>
                  ${candidate.reference_changed ? '<p class="status-badge review">Ref image changed</p>' : ""}
                  <button type="button" data-pose-improve="${esc(candidate.id)}" data-pair="${esc(pair.key)}">Improve guidance from this image</button>
                  ${candidate.locked ? `<button type="button" data-pose-action="unlock" data-candidate="${esc(candidate.id)}" data-pair="${esc(pair.key)}">Unlock</button>` :
                    `<button type="button" data-pose-action="select" data-candidate="${esc(candidate.id)}" data-pair="${esc(pair.key)}">Select</button>
                     <button type="button" data-pose-action="lock" data-candidate="${esc(candidate.id)}" data-pair="${esc(pair.key)}">Lock</button>`}</article>`).join("")}</div>
              ${pair.history.length ? `<details><summary>Older completed poses (${pair.history.length})</summary><div class="costume-pose-candidates">${pair.history.map(candidate => `
                <article class="character-hub-card"><img data-pose-fullscreen data-pose-ref-changed="${candidate.reference_changed ? "true" : "false"}" role="button" tabindex="0" loading="lazy" src="/api/costume-poses/pair/image/${encodeURIComponent(candidate.id)}?${new URLSearchParams({...state.options,universe_id:state.options.universeId,body_view:pair.body_view,head_view:pair.head_view,preview:"card"})}" alt="Older Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))} pose, ${esc(candidate.quality)}">
                  <p>${esc(candidate.quality)}${candidate.reference_changed ? " · Ref image changed" : ""}</p>
  </article>`).join("")}</div></details>` : ""}
              ${pair.missing.map(source => `<a href="/?page=character-asset-container&amp;pipeline=${encodeURIComponent(source.pipeline)}&amp;character=${encodeURIComponent(data.scope.character)}&amp;phase=${encodeURIComponent(data.scope.phase)}&amp;view=${encodeURIComponent(source.view)}&amp;costume=${encodeURIComponent(data.scope.costume)}&amp;outerwear=${encodeURIComponent(data.scope.outerwear || "")}">Open ${esc(source.pipeline)} ${esc(title(source.view))}</a>`).join(" ")}
            </article>`).join("")}</div></section>`).join("");
      if (state.board) {
        const pair = groups[0]?.pairs[0];
        if (!pair) throw new Error("Choose a supported body and head view.");
        const candidates = document.querySelector("#costume-poses-groups [data-pose-slot-grid]");
        if (candidates && pair.candidates.length < 4) {
          for (let slot = pair.candidates.length + 1; slot <= 4; slot++) {
            const empty = document.createElement("article");
            empty.className = "character-hub-card";
            empty.textContent = `Slot ${slot} · Empty`;
            candidates.append(empty);
          }
        }
      }
    }
    if (state.timer) clearInterval(state.timer);
    const active = groups.flatMap(group => group.pairs.filter(pair => pair.review?.status === "RUNNING" ||
      pair.candidates.some(candidate => ["PREPARED", "SUBMITTING", "QUEUED", "RUNNING"].includes(candidate.status))));
    if (active.length) state.timer = setInterval(() => void poll(active), 2500);
  }

  function renderPair(pair, revision) {
    if (!state || !pair) throw new Error("This Pose pair is unavailable.");
    state.pair = pair;
    state.revision = revision;
    state.data = {scope:{...state.options}, groups:[]};
    document.querySelector("#costume-poses-context").textContent =
      `${state.options.character} · ${state.options.phase} · ${state.options.costume}${state.options.outerwear ? ` + ${state.options.outerwear}` : ""}`;
    document.querySelector("#costume-poses-page-title").textContent =
      `Body ${title(pair.body_view)} / Head ${title(pair.head_view)}`;
    const pairNavigation = document.querySelector("#costume-poses-pair-navigation");
    const bodySelect = document.querySelector("#costume-poses-body-view");
    const headSelect = document.querySelector("#costume-poses-head-view");
    pairNavigation.hidden = false;
    bodySelect.innerHTML = BODY_VIEWS.map(view => `<option value="${view}">${view}</option>`).join("");
    bodySelect.value = pair.body_view;
    headSelect.innerHTML = headViewsFor(pair.body_view)
      .map(view => `<option value="${view}">${title(view)}</option>`).join("");
    headSelect.value = pair.head_view;
    document.querySelector("#costume-poses-return").href = route(state.options);
    document.querySelector("#costume-poses-groups").hidden = true;
    boardHost.hidden = false;
    document.querySelector("#costume-poses-guidance-pair").innerHTML =
      `<option value="${esc(pair.key)}">Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))}</option>`;
    const activeStates = new Set(["PREPARED", "SUBMITTING", "QUEUED", "RUNNING"]);
    const query = new URLSearchParams({...state.options, universe_id:state.options.universeId,
      body_view:pair.body_view, head_view:pair.head_view});
    const candidateUrl = candidate => `/api/costume-poses/pair/image/${encodeURIComponent(candidate.id)}?${query}`;
    const sourceUrl = (pipeline, view) => `/api/costume-poses/source/${pipeline}/${encodeURIComponent(view)}?${query}`;
    const inputUrl = (candidate, input) => `/api/costume-poses/pair/candidates/${encodeURIComponent(candidate.id)}/inputs/${input.index}?${query}`;
    const makeModel = reviewId => {
      pair = state.pair;
      revision = state.revision;
      const bySlot = new Map(pair.candidates
        .filter(candidate => candidate.current_slot !== false)
        .map(candidate => [Number(candidate.slot), candidate]));
      const toolbarSlots = Array.from({length:4}, (_, index) => index + 1)
        .filter(slot => !bySlot.has(slot));
      const lunaEntries = Object.fromEntries((pair.review?.entries || []).map((entry, index) =>
        [entry.candidate_id, {rank:index + 1, assessment:entry.review}]));
      const slots = Array.from({length:4}, (_, index) => {
        const candidate = bySlot.get(index + 1);
        if (!candidate) return {key:String(index + 1)};
        const active = activeStates.has(candidate.status);
        const ready = candidate.status !== "COMPLETE" || !candidate.image_available;
        const actions = [];
        if (candidate.locked) actions.push({key:"unlock", disabledReason:ready ? "Wait for a completed image." : ""});
        else {
          actions.push({key:candidate.id === pair.selected_id ? "unselect" : "select",
            disabledReason:ready ? "Wait for a completed image." : ""});
          actions.push({key:"lock", disabledReason:ready ? "Wait for a completed image." : ""});
        }
        actions.push({key:"clear", label:"Delete candidate", disabledReason:candidate.locked ? "Unlock this image first." :
          active ? "Wait for the render to finish." : ""});
        if (candidate.status === "FAILED") actions.push({key:"retry"});
        if (candidate.status === "COMPLETE" && candidate.image_available) {
          actions.push({key:"template-improve", label:"Improve guidance from this image", placement:["review"]});
        }
        const image = candidate.image_available ? {url:candidateUrl(candidate), label:`Pose slot ${index + 1}`, version:candidate.id} : null;
        const inputs = (candidate.inputs || []).map(input => ({...input,
          marker:(candidate.inputs.length > 1 ? `<image${input.index}>` : ""),
          label:[input.role === "costume_canvas" ? "Costume Dressing" : input.role === "head_reference" ? "Head Image Edit" : input.label,
            title(input.view || ""), input.quality].filter(Boolean).join(" · "), url:inputUrl(candidate, input)}));
        return {key:String(index + 1), candidate:{id:candidate.id, status:candidate.status,
          quality:candidate.quality, image, thumbnail:image ? {...image, url:`${image.url}&preview=card`} : null,
          allowUpscale:candidate.quality === "draft" && !candidate.locked && candidate.id !== pair.selected_id,
          locked:Boolean(candidate.locked), error:candidate.error, reviewable:Boolean(image), prompt:candidate.prompt,
          negativePrompt:candidate.negative_prompt, inputs,
          notices:candidate.reference_changed ? ["Ref image changed"] : []}, actions, renderActive:active};
      });
      const reviewCandidate = pair.candidates.find(item => item.id === reviewId);
      const captured = (reviewCandidate?.inputs || []).map(input => ({
        key:`captured:${reviewCandidate.id}:${input.index}`,
        label:`Captured · ${input.role === "costume_canvas" ? "Costume Dressing" : input.role === "head_reference" ? "Head Image Edit" : input.label}${input.view ? ` · ${title(input.view)}` : ""}`,
        image:{url:inputUrl(reviewCandidate, input), label:"Captured Pose input", version:input.sha256 || input.index},
      }));
      const fallback = reviewCandidate?.inputs?.length ? [] : [
        {key:"current-body",label:`Current Costume Dressing · ${title(pair.body_view)}`,image:{url:sourceUrl("costume-dressing",pair.body_view),label:"Current Costume Dressing source"}},
        {key:"current-head",label:`Current Head Image Edit · ${title(pair.head_view)}`,image:{url:sourceUrl("head-image-edit",pair.head_view),label:"Current Head Image Edit source"}},
      ];
      return {scope:{key:`pose:${state.options.character}:${state.options.phase}:${state.options.costume}:${state.options.outerwear || ""}:${pair.key}`,
        title:`${state.options.character} · ${state.options.costume}`,view:`Body ${title(pair.body_view)} / Head ${title(pair.head_view)}`},
        revision, slots, selectedId:pair.selected_id,
        lunaReview:{status:pair.review?.status,criteria:pair.review?.prompt,error:pair.review?.error,entries:lunaEntries},
        renderControls:{readiness:{draft:toolbarSlots.length ? "" : "No empty Pose slot is available.",
          final:toolbarSlots.length ? "" : "No empty Pose slot is available."},
          promptStatus:"Pose prompts use the saved guidance on this page."},
        actions:[{key:"luna-review",label:"Luna Review",group:"luna",placement:["controls"],
          disabledReason:!pair.candidates.some(item => item.status === "COMPLETE") ? "Wait for a finished candidate." : ""},
          {key:"pose-prompt-preview",label:"Compiled prompt",placement:["controls"]},
          ...((pair.candidates.some(item => activeStates.has(item.status)))
            ? [{key:"pose-stop",label:"Stop queued work",group:"render",placement:["controls"]}] : [])],
        comparisons:[...captured,...fallback], comparisonDefaults:[]};
    };
    const model = makeModel(sharedBoard?.reviewCandidateId);
    if (!sharedBoard) {
      sharedBoard = mountCandidateBoard({boardHost, dialogHost}, model, {
        onEvent:event => {
          if (["review-open", "candidate-change"].includes(event.type)) {
            sharedBoard.reviewCandidateId = event.candidateId;
            sharedBoard.update(makeModel(event.candidateId));
          }
          if (event.type === "review-close") sharedBoard.reviewCandidateId = "";
        },
        onAction:async intent => {
          const current = state;
          if (!current) return {status:"cancelled"};
          if (!intent.key.startsWith("delete-") && intent.revision !== current.revision) {
            return {status:"error",message:"Poses changed. Refresh the board."};
          }
          if (intent.key === "luna-review") {
            const response = await fetch(`/api/costume-poses/pair/review?${query}`, {method:"POST",
              headers:{"Content-Type":"application/json"}, body:JSON.stringify({expected_revision:intent.revision})});
            const value = await response.json();
            if (!response.ok) return {status:"error",message:value.detail || "Could not start Luna Review."};
            await refresh();
            return {status:"success",message:"Luna Review started."};
          }
          if (intent.key === "pose-prompt-preview") {
            const response = await fetch(`/api/costume-poses/template/preview?${query}`);
            const value = await response.json();
            if (!response.ok) return {status:"error",message:value.detail || "Could not compile the Pose prompt."};
            const dialog = document.createElement("dialog");
            const heading = document.createElement("h2");
            heading.textContent = "Compiled Pose prompt";
            const prompt = document.createElement("pre");
            prompt.textContent = value.prompt || "";
            const close = document.createElement("button");
            close.type = "button";
            close.textContent = "Close";
            close.addEventListener("click", () => dialog.close());
            dialog.append(heading, prompt, close);
            dialog.addEventListener("close", () => dialog.remove(), {once:true});
            document.body.append(dialog);
            dialog.showModal();
            return {status:"success"};
          }
          if (intent.key === "template-improve") {
            const pairSelect = document.querySelector("#costume-poses-guidance-pair");
            pairSelect.value = `${pair.body_view}:${pair.head_view}`;
            if (document.querySelector("#costume-poses-guidance-scope").value === "pair") await loadGuidance();
            await startProposal(intent.candidateId, pair.body_view, pair.head_view);
            return {status:"success",message:"Pose guidance review started."};
          }
          if (intent.key.startsWith("regen-") || intent.key.startsWith("render-")) {
            if (!intent.slotKey && intent.count === 4) {
              const quality = intent.mode || (intent.key.includes("final") ? "final" : "draft");
              const response = await fetch(`/api/costume-poses/pair/run?${query}`, {method:"POST",
                headers:{"Content-Type":"application/json"},body:JSON.stringify({quality,expected_revision:intent.revision,approved_effects:[]})});
              const value = await response.json();
              if (!response.ok) return {status:"error",message:value.detail || "Could not queue four Pose candidates."};
              await refresh();
              return {status:"success",message:"Four Pose candidates queued."};
            }
            const occupiedSlots = new Map(current.pair.candidates
              .filter(item => item.current_slot !== false)
              .map(item => [Number(item.slot), item]));
            const requestedSlot = intent.slotKey ? Number(intent.slotKey)
              : [1, 2, 3, 4].find(slot => !occupiedSlots.has(slot)) || 0;
            if (!requestedSlot || requestedSlot > 4) return {status:"error",message:"No empty Pose slot is available."};
            const occupant = occupiedSlots.get(requestedSlot)?.id || "";
            let approved = [];
            if (occupant && occupant === current.pair.selected_id) {
              approved = await current.confirmProtectedEffects("Replace selected Pose candidate",
                "The selected image will be removed from this board.",
                [{id:`select:${occupant}`,label:`Selected Body ${title(pair.body_view)} / Head ${title(pair.head_view)} pose`,
                  preview_url:`${candidateUrl({id:occupant})}&preview=card`}], "Replace candidate", {individual:true});
              if (approved === null || state !== current) return {status:"cancelled"};
            }
            const quality = intent.mode || (intent.key.includes("final") ? "final" : "draft");
            const response = await fetch(`/api/costume-poses/pair/run?${query}`, {method:"POST",
              headers:{"Content-Type":"application/json"}, body:JSON.stringify({quality,slot:requestedSlot,
                expected_candidate_id:occupant || null,expected_revision:intent.revision,approved_effects:approved})});
            const value = await response.json();
            if (!response.ok) return {status:"error",message:value.detail || "Could not queue this Pose slot."};
            await refresh();
            return {status:"success",message:`Pose slot ${requestedSlot} queued.`};
          }
          if (intent.key === "upscale") {
            const response = await fetch(`/api/costume-poses/pair/candidates/${encodeURIComponent(intent.candidateId)}/upscale?${query}`, {
              method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({expected_revision:intent.revision})});
            const value = await response.json();
            if (!response.ok) return {status:"error",message:value.detail || "Could not upscale the Pose Draft."};
            await refresh();
            return {status:"success",message:"Pose Draft upscale queued."};
          }
          if (intent.key === "pose-stop") {
            const response = await fetch(`/api/costume-poses/pair/stop?${query}`, {method:"POST",
              headers:{"Content-Type":"application/json"},body:JSON.stringify({expected_revision:intent.revision})});
            const value = await response.json();
            if (!response.ok) return {status:"error",message:value.detail || "Could not stop Pose work."};
            await refresh();
            return {status:"success",message:"Stop requested for active Pose work."};
          }
          if (intent.key === "retry") {
            const selected = current.pair.selected_id;
            const approved = selected ? await current.confirmProtectedEffects("Retry Pose candidates",
              "If a source lock changed, retry starts a new four-candidate run. The current selection remains available.",
              [{id:`select:${selected}`,label:`Selected Body ${title(pair.body_view)} / Head ${title(pair.head_view)} pose`,
                preview_url:`${candidateUrl({id:selected})}&preview=card`}], "Retry", {individual:true}) : [];
            if (approved === null || state !== current) return {status:"cancelled"};
            const response = await fetch(`/api/costume-poses/pair/retry?${query}`, {method:"POST",
              headers:{"Content-Type":"application/json"},
              body:JSON.stringify({expected_revision:intent.revision, approved_effects:approved})});
            const value = await response.json();
            if (!response.ok) return {status:"error",message:value.detail || "Could not retry Pose candidates."};
            await refresh();
            return {status:"success",message:"Failed Pose candidates queued for retry."};
          }
          if (intent.key === "delete-drafts" || intent.key === "delete-non-selected") {
            const previewResponse = await fetch(`/api/costume-poses/pair/bulk-candidates/${encodeURIComponent(intent.key)}/preview?${query}`, {method:"POST"});
            const preview = await previewResponse.json();
            if (!previewResponse.ok) return {status:"error",message:preview.detail || "Could not prepare Pose deletion."};
            if (state !== current) return {status:"cancelled"};
            const effects = preview.protected_effects.map(effect => ({...effect,
              preview_url:`${candidateUrl({id:effect.candidate_id})}&preview=card`}));
            const approved = await confirmCandidateDeletion(intent.key,
              `Body ${title(pair.body_view)} / Head ${title(pair.head_view)}`,
              preview.targets.map(item => item.slot), preview.active_slots, effects);
            if (approved === null || approved === false || state !== current) return {status:"cancelled"};
            const response = await fetch(`/api/costume-poses/pair/bulk-candidates/${encodeURIComponent(intent.key)}?${query}`, {
              method:"POST",headers:{"Content-Type":"application/json"},
              body:JSON.stringify({expected_revision:preview.revision,approved_effects:approved})});
            const result = await response.json();
            if (!response.ok) return {status:"error",message:result.detail || "Pose deletion failed."};
            await refresh();
            return {status:"success",message:`Deleted ${preview.targets.length} Pose candidate${preview.targets.length === 1 ? "" : "s"}.`};
          }
          if (!intent.candidateId || intent.expectedOccupant !== intent.candidateId) return {status:"error",message:"This slot changed. Refresh the board."};
          if (intent.key === "clear" && intent.candidateId === current.pair.selected_id) {
            const accepted = await current.confirmProtectedEffects("Delete selected Pose candidate?",
              "This removes the selection and deletes this candidate.",
              [{id:`select:${intent.candidateId}`,label:`Selected Body ${title(pair.body_view)} / Head ${title(pair.head_view)} candidate`,
                preview_url:`${candidateUrl({id:intent.candidateId})}&preview=card`}], "Delete candidate", {individual:true});
            if (accepted === null) return {status:"cancelled"};
          }
          const response = await fetch(`/api/costume-poses/pair/candidates/${encodeURIComponent(intent.candidateId)}/${encodeURIComponent(intent.key)}?${query}`,
            {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({expected_revision:intent.revision,
              confirm_selected:intent.key === "clear" && intent.candidateId === current.pair.selected_id})});
          const result = await response.json();
          if (!response.ok) return {status:"error",message:result.detail || "Pose candidate action failed."};
          await refresh();
          return {status:"success",message:intent.key === "clear" ? "Pose candidate deleted." : "Pose candidate updated."};
        },
      });
    } else sharedBoard.update(model);
    if (state.timer) clearInterval(state.timer);
    const active = pair.review?.status === "RUNNING" || pair.candidates.some(candidate => activeStates.has(candidate.status));
    if (active) state.timer = setInterval(() => void poll([{body_view:pair.body_view,head_view:pair.head_view}]), 2500);
  }

  async function poll(pairs) {
    const current = state;
    if (!current || document.hidden) return;
    const options = current.options;
    const results = await Promise.all(pairs.map(async pair => {
      const query = new URLSearchParams({...options, universe_id:options.universeId,
        body_view:pair.body_view, head_view:pair.head_view});
      const response = await fetch(`/api/costume-poses/pair/progress?${query}`);
      if (!response.ok) return null;
      return response.json();
    }));
    if (state !== current) return;
    const pending = results.filter(result => result && (result.review?.status === "RUNNING" ||
      result.candidates.some(candidate => ["PREPARED", "SUBMITTING", "QUEUED", "RUNNING"].includes(candidate.status))));
    if (pending.length !== pairs.length) await refresh();
  }

  document.querySelector("#costume-poses-refresh").addEventListener("click", () => void refresh());
  document.querySelector("#costume-poses-pair-navigation").addEventListener("change", event => {
    if (!state?.board || !["costume-poses-body-view", "costume-poses-head-view"].includes(event.target.id)) return;
    const body_view = document.querySelector("#costume-poses-body-view").value;
    const supportedHeads = headViewsFor(body_view);
    const requestedHead = document.querySelector("#costume-poses-head-view").value;
    const head_view = supportedHeads.includes(requestedHead) ? requestedHead : supportedHeads[0];
    window.location.assign(route(state.options, {body_view, head_view}));
  });
  document.querySelector("#costume-poses-guidance-scope").addEventListener("change", () => {
    void loadGuidance().catch(error => { document.querySelector("#costume-poses-status").textContent = error.message; });
  });
  document.querySelector("#costume-poses-guidance-pair").addEventListener("change", () => {
    if (document.querySelector("#costume-poses-guidance-scope").value === "pair") {
      void loadGuidance().catch(error => { document.querySelector("#costume-poses-status").textContent = error.message; });
    }
  });
  document.querySelector("#costume-poses-guidance-save").addEventListener("click", async () => {
    if (!state) return;
    const current = state;
    const scope = document.querySelector("#costume-poses-guidance-scope").value;
    if (scope !== current.guidanceScope) {
      document.querySelector("#costume-poses-status").textContent = "Wait for the selected guidance scope to load.";
      return;
    }
      const text = document.querySelector("#costume-poses-guidance-text").value;
      const draft = current.guidanceDrafts?.get(current.guidanceKey);
    try {
      const response = await fetch(`/api/costume-poses/template?${guidanceQuery(scope)}`, {method:"PUT",
        headers:{"Content-Type":"application/json"}, body:JSON.stringify({
          text,
          expected_revision:draft?.revision ?? current.guidanceRevision})});
      if (!response.ok) throw new Error(await response.text());
      current.guidanceDrafts?.delete(current.guidanceKey);
      await loadGuidance();
      document.querySelector("#costume-poses-status").textContent = "Pose guidance saved.";
    } catch (error) {
      if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
    }
  });
  document.querySelector("#costume-poses-guidance-text").addEventListener("input", event => {
    if (state?.guidanceKey) {
      const drafts = state.guidanceDrafts || (state.guidanceDrafts = new Map());
      const prior = drafts.get(state.guidanceKey);
      drafts.set(state.guidanceKey, {text:event.currentTarget.value,
        revision:prior?.revision ?? state.guidanceRevision});
    }
  });
  document.querySelector("#costume-poses-template-propose").addEventListener("click", () => {
    void startProposal().catch(error => { document.querySelector("#costume-poses-status").textContent = error.message; });
  });
  document.querySelector("#costume-poses-template-proposal").addEventListener("click", async event => {
    const button = event.target.closest("[data-pose-accept-proposal]");
    if (!button || !state) return;
    const current = state;
    try {
      const response = await fetch(`/api/costume-poses/template/proposals/${encodeURIComponent(button.dataset.poseAcceptProposal)}/accept?universe_id=${encodeURIComponent(current.options.universeId)}`, {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({expected_revision:Number(button.dataset.poseProposalRevision)})});
      const value = await response.json();
      if (!response.ok) throw new Error(value.detail || "Could not save suggested guidance.");
      await loadGuidance();
      document.querySelector("#costume-poses-status").textContent = "Reviewed Pose guidance saved.";
      showProposal({proposal_id:button.dataset.poseAcceptProposal,status:"ACCEPTED",summary:"Saved to the selected guidance scope."});
    } catch (error) {
      if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
    }
  });
  document.querySelector("#costume-poses-run-selected").textContent = "Run Poses";
  document.querySelector("#costume-poses-run-selected").addEventListener("click", () => {
    if (!state) return;
    const current = state;
    const dialog = document.createElement("dialog");
    dialog.className = "protected-effects-dialog";
    dialog.dataset.poseRunDialog = "true";
    dialog.innerHTML = `<h2>Run Poses</h2><form method="dialog">
      <div class="pose-run-views">${(current.data.groups?.length ? current.data.groups.map(group => group.body_view) : BODY_VIEWS).map(bodyView => `<label><input type="checkbox" name="body_view" value="${esc(bodyView)}">${esc(title(bodyView))}</label>`).join("")}</div>
      <label>Render quality<select name="quality"><option value="draft">Draft</option><option value="final">Final</option></select></label>
      <label><input name="clear_locked" type="checkbox">Clear locked images</label>
      <p role="status"></p><div class="button-row"><button value="cancel">Cancel</button><button type="button" data-submit>Run Poses</button></div></form>`;
    document.body.append(dialog);
    dialog.addEventListener("close", () => dialog.remove(), {once:true});
    dialog.querySelector("[data-submit]").onclick = async event => {
      const button = event.currentTarget;
      const body = {body_views:[...dialog.querySelectorAll('[name="body_view"]:checked')].map(input => input.value),
        quality:dialog.querySelector('[name="quality"]').value, clear_locked:dialog.querySelector('[name="clear_locked"]').checked};
      if (!body.body_views.length) return;
      button.disabled = true;
      button.textContent = "Queueing…";
      dialog.querySelector('[role="status"]').textContent = "Preparing selected Pose pairs for the queue…";
      const query = new URLSearchParams({...current.options, universe_id:current.options.universeId});
      const post = async (suffix, payload) => {
        const response = await fetch(`/api/costume-poses/run${suffix}?${query}`, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
        const value = await response.json();
        if (!response.ok) throw new Error(value.detail || "Could not run Poses.");
        return value;
      };
      try {
        const plan = await post("/preview", body);
        dialog.querySelector('[role="status"]').textContent = plan.effects.length
          ? "Review the images that will be cleared before queueing."
          : "Queueing selected Pose pairs…";
        const effects = plan.effects.map(effect => ({...effect,
          label:`Clear selected image and re-run Body ${title(effect.body_view)} / Head ${title(effect.head_view)}`,
          preview_url:`/api/costume-poses/pair/image/${encodeURIComponent(effect.candidate_id)}?${query}&body_view=${encodeURIComponent(effect.body_view)}&head_view=${encodeURIComponent(effect.head_view)}&preview=card`}));
        await Promise.all(effects.map(effect => new Promise((resolve, reject) => {
          const image = new Image(); image.onload = resolve; image.onerror = () => reject(new Error("An affected image could not be loaded.")); image.src = effect.preview_url;
        })));
        const alwaysRun = plan.pairs.filter(pair => !effects.some(effect => effect.body_view === pair.body_view && effect.head_view === pair.head_view));
        const pairLabel = pair => `Body ${title(pair.body_view)} / Head ${title(pair.head_view)}`;
        const approved = effects.length ? await current.confirmProtectedEffects("Clear Pose images",
          "Check poses with a selected image to clear and re-run the pose. Unchecked poses will not be cleared or regenerated.",
          effects, "Run Poses", {individual:true,allowPartial:true,selectionSummary:approvedIds => {
            const selectedRun = effects.filter(effect => approvedIds.includes(effect.id));
            const willRun = [...alwaysRun, ...selectedRun].map(pairLabel);
            const skipped = effects.filter(effect => !approvedIds.includes(effect.id)).map(pairLabel);
            return `Will run: ${willRun.length ? willRun.join(", ") : "None"}.${skipped.length ? ` Skipped: ${skipped.join(", ")}.` : ""}`;
          }}) : [];
        if (approved === null || state !== current || !dialog.open) return;
        dialog.querySelector('[role="status"]').textContent = "Queueing selected Pose pairs…";
        const result = await post("", {...body, expected_revision:plan.revision, approved_effects:approved});
        dialog.close();
        await refresh();
        const accepted = result.results.filter(item => item.status === "ACCEPTED" || item.status === "SUBMITTED");
        const skipped = result.results.filter(item => item.status === "SKIPPED");
        const failed = result.results.filter(item => item.status === "FAILED");
        document.querySelector("#costume-poses-status").textContent = [
          accepted.length ? `${accepted.length} pair${accepted.length === 1 ? "" : "s"} accepted: ${accepted.map(item => item.key).join(", ")}.` : "No pairs were queued.",
          skipped.length ? `Skipped ${skipped.map(item => `${item.key} (${item.reason || "not eligible"})`).join(", ")}.` : "",
          failed.length ? `Failed ${failed.map(item => `${item.key} (${item.error})`).join(", ")}.` : "",
        ].filter(Boolean).join(" ");
      } catch (error) { if (state === current) dialog.querySelector('[role="status"]').textContent = error.message; }
      finally { button.disabled = false; button.textContent = "Run Poses"; }
    };
    dialog.showModal();
  });
  document.querySelector("#costume-poses-groups").addEventListener("click", async event => {
    const poseImage = event.target.closest("[data-pose-fullscreen]");
    if (poseImage) {
      window.ZetOpenFullscreenImage(poseImage.src, poseImage.alt,
        {notice: poseImage.dataset.poseRefChanged === "true" ? "Ref image changed" : ""});
      return;
    }
    const improveButton = event.target.closest("[data-pose-improve]");
    if (improveButton) {
      const [bodyView, headView] = improveButton.dataset.pair.split(":");
      try {
        const pairSelect = document.querySelector("#costume-poses-guidance-pair");
        pairSelect.value = `${bodyView}:${headView}`;
        await loadGuidance();
        await startProposal(improveButton.dataset.poseImprove, bodyView, headView);
      }
      catch (error) { document.querySelector("#costume-poses-status").textContent = error.message; }
      return;
    }
    const promptButton = event.target.closest("[data-pose-prompt]");
    if (promptButton && state) {
      const current = state;
      const [body_view, head_view] = promptButton.dataset.posePrompt.split(":");
      const query = new URLSearchParams({...current.options, universe_id:current.options.universeId,
        body_view, head_view});
      const card = promptButton.closest(".costume-pose-pair");
      try {
        const response = await fetch(`/api/costume-poses/template/preview?${query}`);
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Could not preview the compiled prompt.");
        if (state !== current || !card?.isConnected) return;
        card.querySelector("[data-pose-prompt-text]").textContent = result.prompt;
        const revisions = result.provenance.map(item => `${item.scope} · revision ${item.revision}`);
        const applied = result.provenance.flatMap(item => item.applied_rules || [])
          .map(item => item.feature_key ? `${item.feature_key} from ${item.scope}` : `${item.scope} guidance`);
        card.querySelector("[data-pose-prompt-provenance]").textContent =
          [...revisions, ...applied].join(" / ");
      } catch (error) {
        if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
      }
      return;
    }
    const retryButton = event.target.closest("[data-pose-retry]");
    if (retryButton && state) {
      const current = state;
      const [body_view, head_view] = retryButton.dataset.poseRetry.split(":");
      const pair = current.data.groups.flatMap(group => group.pairs)
        .find(item => item.body_view === body_view && item.head_view === head_view);
      const effects = pair?.selected_id ? [`select:${pair.selected_id}`] : [];
      const accepted = pair?.selected_id ? await current.confirmProtectedEffects("Retry pose candidates",
        "If either source lock changed, retry starts a fresh four-candidate run. The current selection remains available.",
        [{id:`select:${pair.selected_id}`,label:`Selected Body ${title(body_view)} / Head ${title(head_view)} pose`,
          preview_url:`/api/costume-poses/pair/image/${encodeURIComponent(pair.selected_id)}?${new URLSearchParams({...current.options,universe_id:current.options.universeId,body_view,head_view,preview:"card"})}`}],
        "Retry", {individual:true}) : [];
      if (accepted === null || state !== current) return;
      const query = new URLSearchParams({...current.options,universe_id:current.options.universeId,body_view,head_view});
      try {
        retryButton.disabled = true;
        const response = await fetch(`/api/costume-poses/pair/retry?${query}`, {method:"POST",
          headers:{"Content-Type":"application/json"},body:JSON.stringify({expected_revision:current.revision,approved_effects:accepted})});
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Could not retry pose candidates.");
        await refresh();
      } catch (error) {
        if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
      }
      return;
    }
    const stopButton = event.target.closest("[data-pose-stop]");
    if (stopButton && state) {
      const current = state;
      const [body_view, head_view] = stopButton.dataset.poseStop.split(":");
      const query = new URLSearchParams({...current.options,universe_id:current.options.universeId,body_view,head_view});
      try {
        stopButton.disabled = true;
        const response = await fetch(`/api/costume-poses/pair/stop?${query}`, {method:"POST",
          headers:{"Content-Type":"application/json"},body:JSON.stringify({expected_revision:current.revision})});
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Could not stop queued pose work.");
        await refresh();
      } catch (error) {
        if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
      }
      return;
    }
    const actionButton = event.target.closest("[data-pose-action]");
    if (actionButton && state) {
      const current = state;
      const [body_view, head_view] = actionButton.dataset.pair.split(":");
      const query = new URLSearchParams({...current.options,universe_id:current.options.universeId,body_view,head_view});
      try {
        const response = await fetch(`/api/costume-poses/pair/candidates/${encodeURIComponent(actionButton.dataset.candidate)}/${actionButton.dataset.poseAction}?${query}`, {
          method:"POST", headers:{"Content-Type":"application/json"},
          body:JSON.stringify({expected_revision:current.revision})});
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Pose action failed.");
        await refresh();
      } catch (error) {
        if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
      }
      return;
    }
    const reviewButton = event.target.closest("[data-pose-review]");
    if (reviewButton && state) {
      const current = state;
      const [body_view, head_view] = reviewButton.dataset.poseReview.split(":");
      const query = new URLSearchParams({...current.options,universe_id:current.options.universeId,body_view,head_view});
      try {
        const response = await fetch(`/api/costume-poses/pair/review?${query}`, {method:"POST",
          headers:{"Content-Type":"application/json"},body:JSON.stringify({expected_revision:current.revision})});
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Could not start Luna Review.");
        await refresh();
      } catch (error) {
        if (state === current) document.querySelector("#costume-poses-status").textContent = error.message;
      }
      return;
    }
  });
  document.querySelector("#costume-poses-groups").addEventListener("keydown", event => {
    const poseImage = event.target.closest("[data-pose-fullscreen]");
    if (!poseImage || !(event.key === "Enter" || event.key === " ")) return;
    event.preventDefault();
    window.ZetOpenFullscreenImage(poseImage.src, poseImage.alt,
      {notice: poseImage.dataset.poseRefChanged === "true" ? "Ref image changed" : ""});
  });

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && state) void refresh().catch(error => {
      document.querySelector("#costume-poses-status").textContent = error.message;
    });
  });
  window.ZetCostumePoses = {activate, deactivate, route};
})();
