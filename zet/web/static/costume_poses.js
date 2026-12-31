"use strict";

(() => {
  let state;
  const title = view => view.replaceAll("_", " ");
  const esc = value => String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[char]);

  async function activate(options) {
    deactivate();
    state = {options, epoch: 1};
    await refresh();
    if (state) document.querySelector("#costume-poses-page").hidden = false;
  }

  function deactivate() {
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
    document.querySelector("#costume-poses-context").textContent =
      `${data.scope.character} · ${data.scope.phase} · ${data.scope.costume}${data.scope.outerwear ? ` + ${data.scope.outerwear}` : ""}`;
    document.querySelector("#costume-poses-groups").innerHTML = data.groups.map(group => `
      <section class="costume-pose-group"><h2>${esc(title(group.body_view))}</h2>
        ${group.aligned.available ? `<p>Aligned source · ${esc(group.aligned.quality)} · Head ${esc(title(group.body_view))}</p>` :
          `<p>Costume Dressing ${esc(title(group.body_view))} is missing. Open Dressing to publish it.</p>`}
        <div class="costume-pose-pairs">${group.pairs.map(pair => `
          <article class="costume-pose-pair"><h3>Body ${esc(title(pair.body_view))} / Head ${esc(title(pair.head_view))}</h3>
            ${pair.reference_changed ? '<p class="status-badge review">Ref image changed</p>' : ""}
            ${pair.available ? `<p>${pair.candidates.length} pose candidates · ${pair.selected_id ? "Selection saved" : "No selection"}</p>` :
              `<p>${pair.missing.map(source => `${esc(source.pipeline)} ${esc(title(source.view))} is missing`).join(" · ")}</p>`}
            ${pair.missing.map(source => `<a href="/?page=character-asset-container&amp;pipeline=${encodeURIComponent(source.pipeline)}&amp;character=${encodeURIComponent(data.scope.character)}&amp;phase=${encodeURIComponent(data.scope.phase)}&amp;view=${encodeURIComponent(source.view)}&amp;costume=${encodeURIComponent(data.scope.costume)}&amp;outerwear=${encodeURIComponent(data.scope.outerwear || "")}">Open ${esc(source.pipeline)} ${esc(title(source.view))}</a>`).join(" ")}
          </article>`).join("")}</div></section>`).join("");
  }

  window.ZetCostumePoses = {activate, deactivate};
})();
