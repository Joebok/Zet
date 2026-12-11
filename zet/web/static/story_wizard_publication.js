const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, character =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[character]);

export function mountStoryWizardPublication({root, scenes, studies, api}) {
  const host = root.querySelector("#wizard-publication-visual-review");
  const serialized = root.querySelector("#wizard-publication-mappings");
  if (!host || !serialized) return;
  let mappings;
  try { mappings = JSON.parse(serialized.value); } catch { mappings = []; }
  const byElement = new Map((Array.isArray(mappings) ? mappings : []).map(row =>
    [`${row.scene_key}\u0000${row.element_key}`, {...row}]));
  const studyOptions = `<option value="">No study link</option>${studies.map(row =>
    `<option value="${escapeHtml(row.id)}">${escapeHtml(row.title)} · rev ${escapeHtml(row.revision)}</option>`).join("")}`;

  function persist() {
    serialized.value = JSON.stringify([...byElement.values()].filter(row => row.asset_id || row.reference_key || row.study_id));
    serialized.dispatchEvent(new Event("change", {bubbles:true}));
  }

  function render() {
    host.replaceChildren();
    for (const scene of scenes) {
      const section = document.createElement("section");
      section.className = "wizard-publication-scene";
      section.innerHTML = `<h3>${escapeHtml(scene.title || scene.key)}</h3>`;
      for (const element of scene.elements || []) {
        const key = `${scene.key}\u0000${element.key}`;
        const row = byElement.get(key) || {scene_key:scene.key, element_key:element.key, asset_id:"", reference_key:"", study_id:""};
        byElement.set(key, row);
        const card = document.createElement("article");
        card.className = "wizard-publication-element";
        card.innerHTML = `<div class="wizard-publication-element-heading"><strong>${escapeHtml(element.name || element.key)}</strong><small>${escapeHtml(element.kind || "Element")}</small></div>
          <p data-current>${row.reference_key ? `Logical reference: ${escapeHtml(row.reference_key)}` : row.asset_id ? `Inventory asset: ${escapeHtml(row.asset_id)}` : "No visual reference selected"}</p>
          <div class="wizard-publication-picker"><label>Search approved Inventory<input type="search" data-search placeholder="Search labels or entities"></label><button type="button" data-search-button>Search</button><div data-results role="list" aria-live="polite"></div></div>
          <label>Study link<select data-study>${studyOptions}</select></label>`;
        const study = card.querySelector("[data-study]"); study.value = row.study_id || "";
        study.addEventListener("change", () => { row.study_id = study.value; persist(); });
        const search = card.querySelector("[data-search]");
        const results = card.querySelector("[data-results]");
        const searchImages = async () => {
          const button = card.querySelector("[data-search-button]"); button.disabled = true;
          results.textContent = "Searching approved Image Inventory…";
          try {
            const items = await api(`/api/narrative/library?q=${encodeURIComponent(search.value.trim())}`);
            results.replaceChildren();
            if (!items.length) { results.textContent = "No approved images matched. The element can remain unassigned."; return; }
            for (const item of items) {
              const option = document.createElement("div"); option.className = "wizard-publication-image-option";
              const details = [item.asset_id, ...(item.entities || [])].filter(Boolean).join(" · ");
              option.innerHTML = `<div><strong>${escapeHtml(item.label || item.asset_id)}</strong><small>${escapeHtml(details)}</small></div><div class="narrative-actions"><button type="button" data-exact>Use this image</button>${item.reference_key ? '<button type="button" data-logical>Use logical reference</button>' : ""}</div>`;
              option.querySelector("[data-exact]").addEventListener("click", () => {
                row.asset_id = item.asset_id; row.reference_key = ""; card.querySelector("[data-current]").textContent = `Inventory asset: ${item.asset_id}`; persist();
              });
              option.querySelector("[data-logical]")?.addEventListener("click", () => {
                row.asset_id = ""; row.reference_key = item.reference_key; card.querySelector("[data-current]").textContent = `Logical reference: ${item.reference_key}`; persist();
              });
              results.append(option);
            }
          } catch (error) { results.textContent = `Image Inventory unavailable: ${error.message}`; }
          finally { button.disabled = false; }
        };
        card.querySelector("[data-search-button]").addEventListener("click", searchImages);
        search.addEventListener("keydown", event => {
          if (event.key === "Enter") { event.preventDefault(); void searchImages(); }
        });
        section.append(card);
      }
      host.append(section);
    }
    persist();
  }
  render();
  root.querySelector("#wizard-publication-clear").addEventListener("click", () => {
    byElement.clear(); render();
  });
}
