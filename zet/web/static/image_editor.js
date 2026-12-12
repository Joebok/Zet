/* Reusable whole-image adjustments; workflow-specific saving remains with its adapter. */
(() => {
  const neutral = () => ({rotation:0, flip_horizontal:false, flip_vertical:false, saturation:1, blur:0, opacity:1, crop:null});

  async function open({universe, source, label, isCurrent = () => true, onSaved = () => {}}) {
    if (!window.ZetImageCropEditor) throw Error("Image crop controls are unavailable.");
    const dialog = document.createElement("dialog");
    dialog.className = "image-editor-dialog";
    dialog.setAttribute("aria-labelledby", "image-editor-title");
    dialog.innerHTML = `<header class="image-editor-header"><div><h2 id="image-editor-title">Image editor</h2><p id="image-editor-source-label"></p></div><label>Edited copy label<input id="image-editor-label" maxlength="200" required></label></header>
      <div class="image-editor-main"><section class="image-editor-stage"><div id="image-editor-crop"></div><div id="image-editor-crop-preview"></div></section>
      <section class="image-editor-controls" aria-label="Image adjustments">
        <label>Rotate <span><input data-control="rotation" type="range" min="-180" max="180" step="0.1" value="0"><input data-value="rotation" type="number" min="-180" max="180" step="0.1" value="0" aria-label="Rotation in degrees"><span>°</span></span></label>
        <fieldset><legend>Flip</legend><button type="button" data-flip="flip_horizontal" aria-pressed="false">↔ Horizontal</button><button type="button" data-flip="flip_vertical" aria-pressed="false">↕ Vertical</button></fieldset>
        <label>Saturation <span><input data-control="saturation" type="range" min="0" max="200" step="1" value="100"><input data-value="saturation" type="number" min="0" max="200" step="1" value="100" aria-label="Saturation percent"><span>%</span></span></label>
        <label>Blur <span><input data-control="blur" type="range" min="0" max="20" step="0.1" value="0"><input data-value="blur" type="number" min="0" max="20" step="0.1" value="0" aria-label="Blur radius in pixels"><span>px</span></span></label>
        <label>Opacity <span><input data-control="opacity" type="range" min="0" max="100" step="1" value="100"><input data-value="opacity" type="number" min="0" max="100" step="1" value="100" aria-label="Opacity percent"><span>%</span></span></label>
      </section></div><p id="image-editor-status" role="status" aria-live="polite"></p>
      <footer class="image-editor-actions"><button type="button" data-action="cancel">Cancel</button><button type="button" data-action="reset">Reset</button><button class="primary" type="button" data-action="save" disabled>Save edited copy</button></footer>`;
    document.body.append(dialog);
    const controls = dialog.querySelector(".image-editor-controls");
    const status = dialog.querySelector("#image-editor-status");
    const saveButton = dialog.querySelector('[data-action="save"]');
    const srcLabel = dialog.querySelector("#image-editor-source-label");
    const labelInput = dialog.querySelector("#image-editor-label");
    const cropHost = dialog.querySelector("#image-editor-crop");
    const cropPreview = dialog.querySelector("#image-editor-crop-preview");
    const cancel = dialog.querySelector('[data-action="cancel"]');
    const reset = dialog.querySelector('[data-action="reset"]');
    const setEditingDisabled = disabled => {
      labelInput.disabled = disabled;
      reset.disabled = disabled;
      controls.querySelectorAll("input,button").forEach(control => { control.disabled = disabled; });
      cropHost.querySelectorAll("input,button").forEach(control => { control.disabled = disabled; });
      cropHost.style.pointerEvents = disabled ? "none" : "";
    };
    const previousFocus = document.activeElement;
    let recipe = neutral(), sourceRecord, cropEditor, previewUrl = "", previewAbort,
      timer, generation = 0, disposed = false, shown = false, saving = false, saveId = crypto.randomUUID();
    const ownerAlive = () => !disposed && (!shown || dialog.open) && isCurrent();
    const post = async (endpoint, body, signal) => {
      const response = await fetch(`${endpoint}?universe_id=${encodeURIComponent(universe)}`, {
        method:"POST", headers:{"Content-Type":"application/json", "X-Zet-Universe":universe},
        body:JSON.stringify(body), signal,
      });
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw Error(result.detail || `Image editor request failed (${response.status}).`);
      }
      return response;
    };
    const cropBox = () => cropEditor?.getBox() || null;
    function recipeForRequest() { return {...recipe, crop:null}; }
    function mountCrop(url, box) {
      cropEditor?.dispose();
      cropHost.replaceChildren(); cropPreview.replaceChildren();
      cropEditor = window.ZetImageCropEditor.mount({host:cropHost, preview:cropPreview, src:url,
        cropBox:box, altText:`${sourceRecord.label} image. Draw or adjust a crop rectangle.`,
        onChange:next=>{ if (next) recipe.crop=next; saveButton.disabled=!next || saving || !labelInput.value.trim(); },
        onError:message => { status.textContent = message; saveButton.disabled = true; }});
    }
    async function refresh({resetCrop = false, notice = ""} = {}) {
      clearTimeout(timer); previewAbort?.abort();
      const requestId = ++generation, prior = resetCrop ? null : cropBox();
      recipe.crop = null;
      saveButton.disabled = true; status.textContent = notice || "Updating preview…";
      const controller = new AbortController(); previewAbort = controller;
      try {
        const response = await post("/api/entity-library/image-editor/preview", {source:sourceRecord, recipe:recipeForRequest()}, controller.signal);
        if (!ownerAlive() || requestId !== generation) return;
        const blob = await response.blob();
        const width = Number(response.headers.get("X-Image-Width")), height = Number(response.headers.get("X-Image-Height"));
        const box = prior && prior[2] <= width && prior[3] <= height ? prior : null;
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        previewUrl = URL.createObjectURL(blob);
        mountCrop(previewUrl, box);
        if (!box && prior) status.textContent = "Image geometry changed. Crop reset to the full image.";
        else status.textContent = sourceRecord.animated ? "Previewing the first frame of this animated image." : `${width} × ${height} pixels`;
        saveButton.disabled = !cropBox() || saving;
      } catch (error) {
        if (error.name !== "AbortError" && ownerAlive() && requestId === generation) status.textContent = error.message;
      }
    }
    function queuePreview({geometry = false} = {}) {
      saveId = crypto.randomUUID();
      const oldBox = cropBox();
      if (geometry) recipe.crop = null;
      else recipe.crop = oldBox;
      saveButton.disabled = true;
      status.textContent = geometry && oldBox ? "Image geometry changed. Updating preview and resetting the crop…" : "Updating preview…";
      clearTimeout(timer);
      timer = setTimeout(() => refresh({resetCrop:geometry, notice:geometry && oldBox ? "Image geometry changed. Crop will reset." : "Updating preview…"}), 200);
    }
    function setValue(key, displayed) {
      const value = Number(displayed);
      recipe[key] = key === "saturation" ? value / 100 : key === "opacity" ? value / 100 : value;
      dialog.querySelector(`[data-control="${key}"]`).value = displayed;
      dialog.querySelector(`[data-value="${key}"]`).value = displayed;
      queuePreview({geometry:key === "rotation"});
    }
    controls.addEventListener("input", event => {
      if (event.target.matches("[data-control]")) setValue(event.target.dataset.control, event.target.value);
      if (event.target.matches("[data-value]")) setValue(event.target.dataset.value, event.target.value);
    });
    controls.addEventListener("change", event => {
      if (event.target.matches("[data-value]")) setValue(event.target.dataset.value, event.target.value);
    });
    controls.addEventListener("click", event => {
      const button = event.target.closest("[data-flip]"); if (!button) return;
      const key = button.dataset.flip; recipe[key] = !recipe[key];
      button.setAttribute("aria-pressed", String(recipe[key]));
      queuePreview({geometry:true});
    });
    reset.addEventListener("click", () => {
      recipe = neutral(); saveId = crypto.randomUUID();
      dialog.querySelectorAll("[data-control]").forEach(input => input.value = input.dataset.control === "saturation" ? 100 : input.dataset.control === "opacity" ? 100 : 0);
      dialog.querySelectorAll("[data-value]").forEach(input => input.value = input.dataset.value === "saturation" ? 100 : input.dataset.value === "opacity" ? 100 : 0);
      dialog.querySelectorAll("[data-flip]").forEach(button => button.setAttribute("aria-pressed", "false"));
      refresh({resetCrop:true, notice:"Resetting adjustments…"});
    });
    labelInput.addEventListener("input", () => {
      saveId = crypto.randomUUID();
      saveButton.disabled = saving || !cropBox() || !labelInput.value.trim();
    });
    saveButton.addEventListener("click", async () => {
      if (saving || !ownerAlive() || !labelInput.value.trim() || !cropBox()) return;
      saving = true; saveButton.disabled = true; cancel.disabled = true; setEditingDisabled(true);
      status.textContent = "Saving edited copy to Inventory…";
      try {
        const body = {source:sourceRecord, recipe:{...recipe, crop:cropBox()}, label:labelInput.value.trim(), save_id:saveId};
        const response = await post("/api/entity-library/image-editor/copies", body);
        const result = await response.json();
        if (!ownerAlive()) return;
        onSaved(result.asset, result);
        dialog.close("saved");
      } catch (error) {
        if (ownerAlive()) status.textContent = `${error.message} Retry keeps this save safe.`;
      } finally {
        saving = false; cancel.disabled = false;
        setEditingDisabled(false);
        saveButton.disabled = !cropBox() || !labelInput.value.trim();
      }
    });
    cancel.addEventListener("click", () => { if (!saving) dialog.close("cancel"); });
    dialog.addEventListener("cancel", event => {
      event.preventDefault(); if (!saving) dialog.close("cancel");
    });
    dialog.addEventListener("close", () => {
      disposed = true; clearTimeout(timer); previewAbort?.abort(); cropEditor?.dispose();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      dialog.remove(); if (previousFocus?.isConnected) previousFocus.focus();
    }, {once:true});
    try {
      const response = await post("/api/entity-library/image-editor/source", source);
      sourceRecord = await response.json();
      if (!ownerAlive()) { dialog.remove(); disposed = true; return; }
      srcLabel.textContent = `${sourceRecord.label} · ${sourceRecord.source_width} × ${sourceRecord.source_height}`;
      labelInput.value = label || `${sourceRecord.label} - edited`;
      saveButton.disabled = true;
      dialog.showModal(); shown = true; labelInput.focus();
      const closed = new Promise(resolve => dialog.addEventListener("close", () => resolve(dialog.returnValue === "saved"), {once:true}));
      await refresh();
      return await closed;
    } catch (error) {
      if (!disposed) { dialog.remove(); disposed = true; if (previousFocus?.isConnected) previousFocus.focus(); }
      throw error;
    }
  }

  window.ZetImageEditor = {open};
})();
