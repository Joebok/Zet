(() => {
  const dialog = document.querySelector("#general-chat-dialog");
  if (!dialog) return;
  const query = selector => dialog.querySelector(selector);
  const prompt = query("[data-chat-prompt]");
  const file = query("[data-chat-file]");
  const model = query("[data-chat-model]");
  const basis = query("[data-chat-context]");
  const section = query("[data-chat-section]");
  const status = query("[data-chat-status]");
  const notice = query("[data-chat-limit]");
  const send = query("[data-chat-send]");
  const messages = query("[data-chat-messages]");
  const summary = query("[data-chat-context-summary]");
  let session, state, snapshot, attachment, timer;
  let images = [];
  let captureVersion = 0;
  let sending = false;

  async function api(path = "", body, owner = session?.owner) {
    const response = await fetch("/api/general-chat" + path, {
      headers: {"Content-Type": "application/json", "X-Zet-Universe": owner},
      ...(body === undefined ? {} : {method: "POST", body: JSON.stringify(body)})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Ask request failed.");
    return result;
  }

  function button(label, action) {
    const control = document.createElement("button");
    control.type = "button";
    control.textContent = label;
    control.onclick = action;
    return control;
  }

  function updateComposer() {
    if (!state || !session) return;
    const limits = state.limits;
    const imageCount = limits.images + images.length + Number(Boolean(attachment));
    const characterCount = limits.characters + prompt.value.length;
    const reason = limits.exchanges >= limits.max_exchanges ? "Clear the conversation to ask another question."
      : characterCount > limits.max_characters ? "Shorten the question or clear the conversation."
      : imageCount > limits.max_images ? "This conversation allows two images."
      : !state.local_chat_configured && !state.model.startsWith("codex:") ? "Configure AI_Proxy to use this model."
      : "";
    const usage = `${limits.exchanges}/${limits.max_exchanges} replies · ${characterCount}/${limits.max_characters} characters · ${imageCount}/${limits.max_images} images`;
    query("[data-chat-usage]").textContent = limits.estimated_context === null ? usage :
      `${usage} · Local context estimate ${limits.estimated_context}/${limits.max_context}`;
    notice.textContent = reason;
    send.disabled = Boolean(reason || sending || state.active || !prompt.value.trim() || (session.mode && !snapshot));
  }

  function render(next) {
    if (state && next.revision < state.revision) return;
    state = next;
    const distance = messages.scrollHeight - messages.scrollTop - messages.clientHeight;
    const top = messages.scrollTop;
    messages.replaceChildren();
    for (const turn of next.messages) {
      const article = document.createElement("article");
      article.className = "chat-" + turn.role;
      const text = document.createElement("p");
      text.className = "chat-message-content";
      text.textContent = turn.content;
      article.append(text);
      if (turn.context_summary) {
        const scope = document.createElement("small");
        const {scope: scopeLabel, section: sectionLabel, basis: basisLabel} = turn.context_summary;
        scope.textContent = [scopeLabel, sectionLabel, {editor: "Editor draft", saved: "Saved values",
          story: "Includes later scenes and restricted facts"}[basisLabel]].filter(Boolean).join(" · ");
        article.append(scope);
      }
      for (const image of turn.images || []) {
        const preview = document.createElement("img");
        preview.src = `/api/general-chat/image/${image.id}?universe_id=${encodeURIComponent(next.universe_id)}`;
        preview.alt = image.name;
        article.append(preview);
      }
      if (turn.role === "assistant" && turn.status === "COMPLETE") {
        const copy = button("Copy", async () => {
          try { await window.writeClipboardText(turn.content); copy.textContent = "Copied"; }
          catch (error) { notice.textContent = error.message; }
        });
        article.append(copy);
      }
      if (turn.status === "FAILED") {
        const error = document.createElement("p");
        error.textContent = turn.error || "The request failed.";
        article.append(error, button("Retry", () => void change("/retry/" + turn.id, {})));
      }
      messages.append(article);
    }
    messages.scrollTop = distance < 40 ? messages.scrollHeight : top;
    model.title = "Chat model · " + next.model;
    status.textContent = next.active ? "Waiting for reply…" : "";
    updateComposer();
    clearTimeout(timer);
    if (next.active && !document.hidden) timer = setTimeout(refresh, 1800);
  }

  async function refresh() {
    const current = session;
    if (!current || !dialog.open || document.hidden) return;
    if (!hostCurrent(current)) return void dialog.close();
    try {
      const next = await api();
      if (session === current) render(next);
    } catch (error) {
      if (session === current) {
        status.textContent = error.message;
        if (state?.active) timer = setTimeout(refresh, 3000);
      }
    }
  }

  async function change(path, body) {
    const current = session;
    try {
      const next = await api(path, body);
      if (session === current) render(next);
    } catch (error) {
      if (session === current) notice.textContent = error.message;
    }
  }

  function offer(current = session) {
    return current?.capture?.(basis.value, current.owner, section.value);
  }

  function hostCurrent(current) {
    return document.querySelector("#universe-select")?.value === current.owner &&
      (!current.mode || (current.mount.isConnected && !current.mount.closest("[hidden]")));
  }

  function showAttachments() {
    query("[data-chat-image-input]").hidden = session?.mode === "template" || images.length > 0;
    const container = query("[data-chat-attachments]");
    container.replaceChildren();
    const items = attachment ? [{label: attachment.name, url: attachment.url}] : images;
    for (const item of items) {
      const chip = button(item.label + " ×", () => {
        if (attachment) clearUpload();
        else {
          URL.revokeObjectURL(item.url);
          images = images.filter(entry => entry !== item);
        }
        showAttachments();
        updateComposer();
      });
      const preview = document.createElement("img");
      preview.src = item.url;
      preview.alt = "";
      chip.prepend(preview);
      container.append(chip);
    }
  }

  function clearUpload() {
    if (attachment) URL.revokeObjectURL(attachment.url);
    attachment = null;
    file.value = "";
  }

  function invalidate() {
    ++captureVersion;
    snapshot = null;
    for (const image of images) URL.revokeObjectURL(image.url);
    images = [];
    query("[data-chat-image-choices]").replaceChildren();
    showAttachments();
    updateComposer();
  }

  function renderImageChoices(data, captured) {
    const choices = query("[data-chat-image-choices]");
    if (!data.image_choices.length) {
      if (session.mode === "template") choices.textContent = "No renders in this workspace.";
      return;
    }
    for (const item of data.image_choices) choices.append(button(item.label, async () => {
      if (images.some(image => image.asset_id === item.asset_id)) return;
      const current = session;
      if (attachment || (state?.limits.images || 0) + images.length >= 2) {
        notice.textContent = "Remove an attachment or clear the conversation to make room.";
        return;
      }
      try {
        const response = await fetch("/api/general-chat/context-image", {
          method: "POST",
          headers: {"Content-Type": "application/json", "X-Zet-Universe": current.owner},
          body: JSON.stringify({offer: captured, digest: data.digest, asset_id: item.asset_id, checksum: item.checksum})
        });
        if (!response.ok) throw new Error((await response.json()).detail || "This image is unavailable.");
        const blob = await response.blob();
        if (session !== current || snapshot?.digest !== data.digest || attachment ||
            (state?.limits.images || 0) + images.length >= 2 ||
            images.some(image => image.asset_id === item.asset_id)) return;
        images.push({...item, url: URL.createObjectURL(blob)});
        showAttachments();
        updateComposer();
      } catch (error) {
        if (session === current) notice.textContent = error.message;
      }
    }));
  }

  async function capture() {
    if (!session?.mode) return;
    invalidate();
    const current = session;
    const version = captureVersion;
    const isCurrent = () => session === current && version === captureVersion && hostCurrent(current);
    summary.textContent = "Loading workspace context…";
    query("[data-chat-context-preview]").textContent = "";
    try {
      let captured = offer(current);
      if (!captured || captured.kind === "none") throw new Error("Select an item in this workspace to ask about.");
      if (current.mode === "template") {
        const selected = section.value;
        const result = await api("/sections", captured);
        if (!isCurrent()) return;
        section.replaceChildren(new Option("Whole template", ""), ...result.sections.map(name => new Option(name, name)));
        if (selected && !result.sections.includes(selected)) {
          const stale = new Option(selected + " (unavailable)", selected);
          stale.disabled = true;
          section.append(stale);
          section.value = selected;
          throw new Error("The selected section changed. Choose another section.");
        }
        section.value = selected;
        captured = offer(current);
      }
      const data = await api("/context", captured);
      if (!isCurrent()) return;
      snapshot = {offer: captured, digest: data.digest};
      summary.textContent = [data.summary.scope, captured.section, captured.basis === "editor" ? "Editor draft" : ""].filter(Boolean).join(" · ");
      if (captured.kind === "narrative_story") summary.textContent += " · Includes later scenes and restricted facts";
      query("[data-chat-context-preview]").textContent = JSON.stringify(data.context, null, 2);
      renderImageChoices(data, captured);
      updateComposer();
    } catch (error) {
      if (isCurrent()) summary.textContent = error.message;
    }
  }

  function cleanup(restoreFocus = true) {
    const current = session;
    if (!current) return;
    current.events.abort();
    session = null;
    state = null;
    clearTimeout(timer);
    clearUpload();
    invalidate();
    current.mount?.classList.remove("chat-workspace-layout");
    current.invoker?.setAttribute("aria-expanded", "false");
    if (restoreFocus) current.invoker?.focus();
  }

  async function open(options = {}) {
    if (session) {
      const toggle = options.mode && options.invoker && options.invoker === session.invoker;
      dialog.close();
      cleanup(false);
      if (toggle) return;
    }
    const owner = document.querySelector("#universe-select")?.value;
    if (!owner) return;
    const current = session = {...options, owner, events: new AbortController()};
    if (["workspace", "study"].includes(options.mode)) {
      const onEdit = event => {
        if (!dialog.contains(event.target) && (options.mode === "study" || basis.value === "editor")) {
          window.ZetAsk.invalidate();
        }
      };
      for (const type of ["input", "change"]) options.mount.addEventListener(type, onEdit, {signal: current.events.signal});
    }
    const template = options.mode === "template";
    const side = Boolean(options.mount) && matchMedia("(min-width: 1361px)").matches;
    query("[data-chat-context-menu]").hidden = !options.mode;
    query("[data-chat-basis]").hidden = !["workspace", "template"].includes(options.mode);
    query("[data-chat-section-label]").hidden = !template;
    query("[data-chat-help]").hidden = !template;
    query("[data-chat-image-input]").hidden = template;
    summary.hidden = !options.mode;
    basis.value = template ? "editor" : "saved";
    section.replaceChildren(new Option("Whole template", ""));
    prompt.value = "";
    messages.replaceChildren();
    status.textContent = "";
    notice.textContent = "";
    send.disabled = true;
    for (const details of dialog.querySelectorAll("details")) details.open = false;
    dialog.classList.toggle("chat-workspace-pane", side);
    (side ? options.mount : document.body).append(dialog);
    if (side) {
      options.mount.classList.add("chat-workspace-layout");
      dialog.show();
    } else dialog.showModal();
    options.invoker?.setAttribute("aria-expanded", "true");
    prompt.focus();
    void refresh();
    void capture();
  }

  window.ZetAsk = {open, close() { if (dialog.open) { dialog.close(); cleanup(); } },
    closeWorkspace(mount) { if (session?.mount === mount) window.ZetAsk.close(); },
    invalidate() {
      if (!session?.mode) return;
      invalidate();
      summary.textContent = "Workspace changed. Refresh context before sending.";
    }};
  document.querySelector("#general-chat-open")?.addEventListener("click", event => void open({invoker: event.currentTarget}));
  query("[data-chat-close]").onclick = () => window.ZetAsk.close();
  query("[data-chat-clear]").onclick = () => {
    if (confirm("Clear the conversation for this universe?")) void change("/clear", {});
  };
  query("[data-chat-help]").onclick = () => {
    window.ZetAsk.close();
    document.querySelector("#help-menu-button")?.click();
  };
  query("[data-chat-context-refresh]").onclick = capture;
  basis.onchange = capture;
  section.onchange = capture;
  query(".chat-tools").addEventListener("click", event => {
    if (event.target.closest(".chat-tools > button")) {
      const expanded = query(".chat-tools > details[open]");
      if (expanded) expanded.open = false;
    }
  }, {capture: true});
  model.onclick = async () => {
    const current = session;
    const value = await window.ZetModelPicker?.open({value: state?.model,
      required: [attachment || images.length ? "vision" : "text"]});
    if (value && session === current) await change("/model", {model: value});
  };
  prompt.oninput = () => updateComposer();
  dialog.addEventListener("close", () => { if (!dialog.open) cleanup(); });
  window.addEventListener("focus", () => void refresh());
  document.addEventListener("visibilitychange", () => {
    clearTimeout(timer);
    if (!document.hidden) void refresh();
  });
  window.addEventListener("zet:source-editor-draft-changed", () => {
    if (session?.mode === "template") window.ZetAsk.invalidate();
  });
  window.addEventListener("zet:source-editor-changed", () => {
    if (session?.mode === "template") window.ZetAsk.invalidate();
  });
  file.onchange = () => {
    if (!session || session.mode === "template" || images.length) { file.value = ""; return; }
    const selected = file.files[0];
    if (attachment) URL.revokeObjectURL(attachment.url);
    attachment = selected && {file: selected, name: selected.name, url: URL.createObjectURL(selected)};
    showAttachments();
    updateComposer();
  };
  window.ZetImageInput?.attach(query("[data-chat-image-input]"), file, {
    inventoryContext: () => {
      const current = session;
      return {universeId: current?.owner, isCurrent: () => session === current && Boolean(current)};
    },
    onInventory: async item => {
      const current = session;
      if (!current || current.mode === "template" || images.length) return;
      const selected = await window.ZetInventory.create(current.owner, () => current === session).imageFile(item);
      if (current !== session) return;
      const transfer = new DataTransfer();
      transfer.items.add(selected);
      file.files = transfer.files;
      file.dispatchEvent(new Event("change"));
    }
  });

  send.onclick = async () => {
    const current = session;
    if (!current || send.disabled) return;
    const captured = snapshot;
    const upload = attachment;
    const selected = images.map(({asset_id, checksum}) => ({asset_id, checksum}));
    sending = true;
    updateComposer();
    try {
      const image = upload ? await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]);
        reader.onerror = reject;
        reader.readAsDataURL(upload.file);
      }) : "";
      if (session !== current || !hostCurrent(current)) return;
      if (current.mode && (!captured || captured !== snapshot ||
          (!current.fixed && JSON.stringify(offer(current)) !== JSON.stringify(captured.offer)))) {
        window.ZetAsk.invalidate();
        throw new Error("Workspace changed. Refresh context before sending.");
      }
      const next = await api("/send", {text: prompt.value, image, image_name: upload?.name,
                                      context: captured, context_images: selected});
      if (session !== current) return;
      prompt.value = "";
      clearUpload();
      render(next);
      await capture();
    } catch (error) {
      if (session === current) notice.textContent = error.message;
    } finally {
      sending = false;
      const error = notice.textContent;
      updateComposer();
      if (session === current && error) notice.textContent = error;
    }
  };
})();
