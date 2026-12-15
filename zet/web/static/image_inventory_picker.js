(() => {
  let dialog, search, status, results, resolveSelection, onSelection, requestGeneration = 0;
  let purpose, universeId, inventory, offset = 0, total = 0;
  const escape = value => String(value ?? "").replace(/[&<>"']/g, character =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[character]);

  function ensureDialog() {
    if (dialog) return;
    dialog = document.createElement("dialog");
    dialog.className = "image-inventory-picker";
    dialog.setAttribute("aria-labelledby", "image-inventory-picker-title");
    dialog.innerHTML = `<header><h2 id="image-inventory-picker-title">Choose from Image Inventory</h2><button type="button" data-close>Close</button></header>
      <form data-search><label>Search inventory<input type="search" data-query></label><button type="submit">Search</button></form>
      <p data-status role="status" aria-live="polite"></p><div data-results class="image-inventory-picker-results"></div>
      <nav data-pages class="button-row" aria-label="Inventory result pages" hidden><button type="button" data-previous>Previous</button><button type="button" data-next>Next</button></nav>`;
    document.body.append(dialog);
    search = dialog.querySelector("[data-search]");
    status = dialog.querySelector("[data-status]");
    results = dialog.querySelector("[data-results]");
    search.addEventListener("submit", event => { event.preventDefault(); offset = 0; void load(); });
    dialog.querySelector("[data-previous]").addEventListener("click", () => { offset = Math.max(0, offset - 10); void load(); });
    dialog.querySelector("[data-next]").addEventListener("click", () => { offset += 10; void load(); });
    dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", () => { ++requestGeneration; resolveSelection?.(null); resolveSelection = null; onSelection = null; });
  }

  async function load() {
    const generation = ++requestGeneration;
    const client = inventory, select = onSelection;
    const replacing = purpose === "replacement";
    const params = new URLSearchParams({q:dialog.querySelector("[data-query]").value.trim(), limit:replacing ? "10" : "50"});
    if (replacing) { params.set("replacement_only", "true"); params.set("offset", offset); }
    if (universeId) params.set("universe_id", universeId);
    status.textContent = "Searching Image Inventory…";
    results.replaceChildren();
    try {
      const response = await client.request(`${replacing ? "/api/entity-library/assets" : "/api/image-catalog"}?${params}`);
      const payload = await response.json();
      if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : "Unable to search Image Inventory.");
      if (generation !== requestGeneration) return;
      const items = (replacing ? payload.assets : payload.items) || [];
      total = payload.total ?? items.length;
      status.textContent = replacing ? `${items.length ? offset + 1 : 0}-${offset + items.length} of ${total} images shown.`
        : `${items.length} of ${total} images shown.`;
      dialog.querySelector("[data-previous]").disabled = offset === 0;
      dialog.querySelector("[data-next]").disabled = offset + items.length >= total;
      if (!items.length) { results.textContent = "No images match. Try another search."; return; }
      const fragment = document.createDocumentFragment();
      for (const item of items) {
        const card = document.createElement("article");
        const image = document.createElement("img");
        const imagePath = item.thumbnail_path || item.image_path;
        if (imagePath && item.image_available !== false) {
          image.src = window.ZetImageCardUI.previewUrl(client.fileUrl(imagePath));
        }
        image.alt = ""; image.loading = "lazy";
        const title = document.createElement("strong"); title.textContent = item.label || item.tag || "Untitled image";
        const detail = document.createElement("small");
        detail.textContent = [item.source_type, item.character, item.phase, item.costume, item.tag].filter(Boolean).join(" · ");
        const choose = document.createElement("button"); choose.type = "button"; choose.textContent = replacing ? "Replace this image" : "Choose image";
        if (replacing && !item.replacement?.allowed) {
          choose.disabled = true;
          detail.textContent = item.replacement?.reason || "This image cannot be replaced.";
        }
        choose.addEventListener("click", async () => {
          choose.disabled = true;
          try {
            if (generation !== requestGeneration || !dialog.open) return;
            client.check();
            await select(item);
            if (generation !== requestGeneration || !dialog.open) return;
            resolveSelection?.(item); resolveSelection = null; dialog.close();
          } catch (error) {
            if (generation === requestGeneration) status.textContent = `Image was not chosen: ${error.message}`;
          } finally { choose.disabled = false; }
        });
        card.append(image, title, detail, choose); fragment.append(card);
        if (item.image_path && item.image_available !== false) {
          card.append(window.ZetImageCardUI.copyControl(client.fileUrl(item.image_path)));
        }
      }
      results.replaceChildren(fragment);
    } catch (error) {
      if (generation !== requestGeneration) return;
      status.textContent = `Image Inventory unavailable: ${error.message}`;
    }
  }

  async function open({onSelect, purpose:nextPurpose, universeId:nextUniverse, isCurrent = () => true} = {}) {
    const client = window.ZetInventory.create(nextUniverse, isCurrent);
    ensureDialog();
    if (dialog.open) throw new Error("Close the current Inventory picker first.");
    if (typeof onSelect !== "function") throw new TypeError("Image Inventory selection needs a workflow handler.");
    onSelection = onSelect;
    purpose = nextPurpose;
    universeId = nextUniverse;
    inventory = client;
    offset = 0;
    dialog.querySelector("h2").textContent = purpose === "replacement" ? "Choose an Inventory image to replace" : "Choose from Image Inventory";
    dialog.querySelector("[data-pages]").hidden = purpose !== "replacement";
    dialog.querySelector("[data-query]").value = "";
    const selection = new Promise(resolve => { resolveSelection = resolve; });
    dialog.showModal();
    dialog.querySelector("[data-query]").focus();
    void load();
    return selection;
  }

  async function reviewReplacement({request, fileUrl, universeId, initialAssetId, replacementUrl,
                                    chooseTarget = true, isCurrent, onCommit, inventoryPrompts}) {
    const review = document.createElement("dialog");
    review.className = "inventory-replacement-dialog";
    review.setAttribute("aria-labelledby", "inventory-replacement-title");
    review.innerHTML = `<h2 id="inventory-replacement-title">Replace Inventory image</h2>
      <div class="button-row"><button type="button" data-choose>Choose another Inventory image</button><button type="button" data-refresh hidden>Refresh target preview</button></div>
      <p data-target></p><p data-key></p>
      <div class="inventory-replacement-images"><figure><figcaption>Current image</figcaption><img data-current alt="Current Inventory image" hidden></figure>
      <figure><figcaption>Replacement image</figcaption><img data-new alt="Chosen replacement image"></figure></div>
      <p>The Inventory item keeps its name, reference keys, and tags. Future references use the new image. Saved scene snapshots and completed renders stay unchanged.</p>
      <p data-message class="status-text" role="status" aria-live="polite"></p>
      <div class="button-row"><button type="button" data-confirm class="primary-action" disabled>Replace image</button><button type="button" data-cancel>Cancel</button></div>`;
    if (inventoryPrompts) {
      for (const [key, label] of [["prompt", "Prompt"], ["negative_prompt", "Negative prompt"]]) {
        const field = document.createElement("label");
        field.textContent = label;
        const input = document.createElement("textarea");
        input.name = key;
        input.value = inventoryPrompts[key] || "";
        field.append(input);
        review.insertBefore(field, review.querySelector("[data-message]"));
      }
      const notice = document.createElement("p");
      notice.textContent = inventoryPrompts.notice || "";
      review.insertBefore(notice, review.querySelector("[data-message]"));
    }
    document.body.append(review);
    const find = key => review.querySelector(`[data-${key}]`);
    let target, submitting = false, loading = 0, operationId = crypto.randomUUID(), outcome = null;
    const current = () => review.open && isCurrent();
    find("new").src = replacementUrl;
    find("choose").hidden = !chooseTarget;
    const completion = new Promise(resolve => review.addEventListener("close", () => {
      ++loading; review.remove(); resolve(outcome);
    }, {once:true}));
    review.addEventListener("cancel", event => { if (submitting) event.preventDefault(); });
    find("cancel").addEventListener("click", () => review.close());
    async function loadTarget(assetId) {
      const generation = ++loading;
      find("confirm").disabled = true;
      find("message").textContent = "Loading the current target image...";
      try {
        const params = new URLSearchParams({universe_id:universeId});
        const payload = await request(`/api/entity-library/assets/${encodeURIComponent(assetId)}?${params}`);
        if (!current() || generation !== loading) return;
        target = payload.asset;
        operationId = crypto.randomUUID();
        find("choose").textContent = "Choose another Inventory image";
        find("target").textContent = `Keep name: ${target.label || target.file_name}`;
        find("key").textContent = `Keep preferred reference key: ${target.logical_reference?.reference_key || "None"}`;
        find("current").src = fileUrl(target.image_path, target.checksum);
        find("current").hidden = false;
        find("refresh").hidden = false;
        find("confirm").disabled = !target.replacement?.allowed;
        find("message").textContent = target.replacement?.allowed
          ? "Review both images, then confirm the replacement." : target.replacement?.reason || "Choose another target.";
      } catch (error) {
        if (current() && generation === loading) {
          find("message").textContent = error.message;
          find("refresh").hidden = false;
        }
      }
    }
    find("refresh").addEventListener("click", () => {
      if (!current()) { review.close(); return; }
      void loadTarget(target?.asset_id || initialAssetId);
    });
    find("choose").addEventListener("click", async () => {
      if (!current()) { review.close(); return; }
      await open({purpose:"replacement", universeId, isCurrent:current, onSelect:async item => {
        if (!current()) throw new Error("The workspace changed. Reopen replacement from the current image.");
        await loadTarget(item.asset_id);
      }});
    });
    find("confirm").addEventListener("click", async () => {
      if (!current()) { review.close(); return; }
      if (submitting || !target?.replacement?.allowed) return;
      submitting = true;
      review.querySelectorAll("button").forEach(button => { button.disabled = true; });
      find("message").textContent = "Replacing image...";
      try {
        const prompts = inventoryPrompts ? Object.fromEntries([...review.querySelectorAll("textarea")].map(input => [input.name, input.value])) : {};
        const result = await onCommit({...prompts, target_asset_id:target.asset_id,
          expected_version:target.replacement.version, operation_id:operationId});
        if (!current()) { review.close(); return; }
        outcome = result.asset || result;
        review.close();
      } catch (error) {
        if (current()) {
          find("message").textContent = `${error.message} Retry the same replacement, or refresh the target preview and review again.`;
          find("refresh").hidden = false;
        } else review.close();
      } finally {
        submitting = false;
        review.querySelectorAll("button").forEach(button => { button.disabled = false; });
        find("confirm").disabled = !target?.replacement?.allowed;
      }
    });
    review.showModal();
    if (!initialAssetId) find("choose").textContent = "Choose Inventory image";
    if (initialAssetId) void loadTarget(initialAssetId);
    else find("message").textContent = "Choose the Inventory image to replace.";
    return completion;
  }

  window.ZetImageInventoryPicker = {open, reviewReplacement};
})();
