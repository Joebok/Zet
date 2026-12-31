"use strict";

(() => {
  let state;
  const title = view => view.replaceAll("_", " ");
  const esc = value => String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[char]);

  async function activate(options) {
    deactivate();
    state = {options, epoch: 1};
    document.querySelector("#costume-poses-status").textContent = "";
    await refresh();
    if (state) document.querySelector("#costume-poses-page").hidden = false;
  }

  function deactivate() {
    if (state?.timer) clearInterval(state.timer);
    state = null;
    const page = document.querySelector("#costume-poses-page");
    if (page) { page.hidden = true; page.classList.remove("active"); }
  }

  async function refresh() {
    if (!state) return;
    const current = state;
    const query = new URLSearchParams({...current.options, universe_id:current.options.universeId});
    const response = await fetch(`/api/costume-poses?${query}`);
    if (!response.ok) throw new Error(await response.text());
    const data = await response.json();
    if (state !== current) return;
    render(data);
  }

  function render(data) {
    state.revision = data.revision;
    document.querySelector("#costume-poses-context").textContent =
      `${data.scope.character} · ${data.scope.phase} · ${data.scope.costume}${data.scope.outerwear ? ` + ${data.scope.outerwear}` : ""}`;
    document.querySelector("#costume-poses-groups").innerHTML = data.groups.map(group => `
      <section class="costume-pose-group"><h2>${esc(title(group.body_view))}</h2>
        ${group.aligned.available ? `<p>Aligned source · ${esc(group.aligned.quality)} · Head ${esc(title(group.body_view))}</p>` :
          `<p>Costume Dressing ${esc(title(group.body_view))} is missing. Open Dressing to publish it.</p>`}
        <div class="costume-pose-pairs">${group.pairs.map(pair => `
          <article class="costume-pose-pair"><h3>Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))}</h3>
            ${pair.reference_changed ? '<p class="status-badge review">Ref image changed</p>' : ""}
            ${pair.available ? `<p>${pair.candidates.length} pose candidates · ${pair.selected_id ? "Selection saved" : "No selection"}</p>
              <button type="button" data-pose-run="${esc(pair.body_view)}:${esc(pair.head_view)}">Run four candidates</button>
              ${pair.candidates.some(candidate => candidate.status === "COMPLETE") ? `<button type="button" data-pose-review="${esc(pair.body_view)}:${esc(pair.head_view)}">Luna Review · ${esc(pair.review?.status || "Ready")}</button>` : ""}
              ${pair.review?.status === "COMPLETE" ? `<ol>${(pair.review.entries || []).map(entry => `<li>${esc(entry.candidate_id === pair.selected_id ? "Selected · " : "")}${esc(entry.review)}</li>`).join("")}</ol>` : ""}
              ${pair.review?.status === "FAILED" ? `<p role="status">${esc(pair.review.error || "Luna Review failed.")}</p>` : ""}` :
              `<p>${pair.missing.map(source => `${esc(source.pipeline)} ${esc(title(source.view))} is missing`).join(" · ")}</p>`}
            <div class="costume-pose-candidates">${pair.candidates.filter(candidate => candidate.status === "COMPLETE").map(candidate => `
              <article><img loading="lazy" src="/api/costume-poses/pair/image/${encodeURIComponent(candidate.id)}?${new URLSearchParams({...state.options,universe_id:state.options.universeId,body_view:pair.body_view,head_view:pair.head_view,preview:"card"})}" alt="Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))} candidate ${candidate.slot}">
                <p>${esc(candidate.quality)}${candidate.id === pair.selected_id ? " · Selected" : ""}${candidate.locked ? " · Locked" : ""}</p>
                ${candidate.locked ? `<button type="button" data-pose-action="unlock" data-candidate="${esc(candidate.id)}" data-pair="${esc(pair.key)}">Unlock</button>` :
                  `<button type="button" data-pose-action="select" data-candidate="${esc(candidate.id)}" data-pair="${esc(pair.key)}">Select</button>
                   <button type="button" data-pose-action="lock" data-candidate="${esc(candidate.id)}" data-pair="${esc(pair.key)}">Lock</button>`}</article>`).join("")}</div>
            ${pair.missing.map(source => `<a href="/?page=character-asset-container&amp;pipeline=${encodeURIComponent(source.pipeline)}&amp;character=${encodeURIComponent(data.scope.character)}&amp;phase=${encodeURIComponent(data.scope.phase)}&amp;view=${encodeURIComponent(source.view)}&amp;costume=${encodeURIComponent(data.scope.costume)}&amp;outerwear=${encodeURIComponent(data.scope.outerwear || "")}">Open ${esc(source.pipeline)} ${esc(title(source.view))}</a>`).join(" ")}
          </article>`).join("")}</div></section>`).join("");
    if (state.timer) clearInterval(state.timer);
    const active = data.groups.flatMap(group => group.pairs.filter(pair => pair.review?.status === "RUNNING" ||
      pair.candidates.some(candidate => ["SUBMITTING", "QUEUED", "RUNNING"].includes(candidate.status))));
    if (active.length) state.timer = setInterval(() => void poll(active), 2500);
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
      result.candidates.some(candidate => ["SUBMITTING", "QUEUED", "RUNNING"].includes(candidate.status))));
    if (pending.length !== pairs.length) await refresh();
  }

  document.querySelector("#costume-poses-refresh").addEventListener("click", () => void refresh());
  document.querySelector("#costume-poses-groups").addEventListener("click", async event => {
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
    const button = event.target.closest("[data-pose-run]");
    if (!button || !state) return;
    const [body_view, head_view] = button.dataset.poseRun.split(":");
    const current = state;
    const options = current.options;
    const query = new URLSearchParams({...options, universe_id:options.universeId,
      body_view, head_view});
    const status = document.querySelector("#costume-poses-status");
    try {
      const detailsResponse = await fetch(`/api/costume-poses/pair?${query}`);
      const details = await detailsResponse.json();
      if (!detailsResponse.ok) throw new Error(details.detail || "Could not load the pair.");
      const pair = details.pair;
      const approved = pair.selected_id
        ? window.confirmProtectedEffects("Replace the selected pose?", "The existing pose will remain selected until a new candidate is selected.", [`select:${pair.selected_id}`], "Run poses", {individual:true})
        : [];
      if (approved === null || state !== current) return;
      button.disabled = true;
      const response = await fetch(`/api/costume-poses/pair/run?${query}`, {method:"POST",
        headers:{"Content-Type":"application/json"}, body:JSON.stringify({quality:document.querySelector("#costume-poses-quality").value,
          expected_revision:details.revision, approved_effects:approved})});
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Could not start pose renders.");
      status.textContent = "Four pose candidates submitted. Refresh for current status.";
      await refresh();
    } catch (error) {
      if (state === current) status.textContent = error.message;
    } finally {
      if (state === current) button.disabled = false;
    }
  });

  window.ZetCostumePoses = {activate, deactivate};
})();
