/* Pixel-coordinate rectangle editing. Persistence belongs to the owning workflow. */
(() => {
  function mount({host, preview, src, cropBox = null, requireCrop = false, readOnly = false,
    altText = "Image crop area. Draw or adjust a crop rectangle.", onChange = () => {}, onError = () => {}}) {
    const controller = new AbortController(), {signal} = controller;
    const root = document.createElement("div"); root.className = "image-crop-editor";
    const tools = document.createElement("div"); tools.className = "button-row";
    const draw = document.createElement("button"); draw.type = "button"; draw.textContent = "Draw new crop";
    const reset = document.createElement("button"); reset.type = "button"; reset.textContent = "Use full image";
    tools.append(draw, reset);
    const stage = document.createElement("div"); stage.className = "image-crop-stage";
    const image = document.createElement("img"); image.alt = altText;
    image.draggable = false;
    const selection = document.createElement("div"); selection.className = "image-crop-selection";
    for (const side of ["nw", "n", "ne", "e", "se", "s", "sw", "w"]) {
      const handle = document.createElement("span"); handle.dataset.cropHandle = side;
      handle.className = `image-crop-handle image-crop-${side}`; selection.append(handle);
    }
    stage.append(image, selection);
    const fields = document.createElement("div"); fields.className = "image-crop-coordinates";
    const inputs = ["Left", "Top", "Width", "Height"].map((name, index) => {
      const label = document.createElement("label"); label.textContent = `${name} (px)`;
      const input = document.createElement("input"); input.type = "number"; input.step = "1";
      input.min = index < 2 ? "0" : "1"; input.setAttribute("aria-label", `Crop ${name.toLowerCase()} in pixels`);
      label.append(input); fields.append(label); return input;
    });
    const message = document.createElement("p"); message.className = "status-text"; message.setAttribute("role", "status");
    root.append(tools, stage, fields, message); host.replaceChildren(root);
    const canvas = document.createElement("canvas"); canvas.className = "image-crop-preview";
    canvas.setAttribute("aria-label", "Exact crop preview"); canvas.setAttribute("role", "img");
    preview.replaceChildren(canvas);
    let box = null, drag = null, loaded = false, disposed = false, drawing = !cropBox, valid = false;
    const clamp = (n, min, max) => Math.max(min, Math.min(max, n));
    const validBox = candidate => Array.isArray(candidate) && candidate.length === 4
      && candidate.every(Number.isInteger) && candidate[0] >= 0 && candidate[1] >= 0
      && candidate[2] > candidate[0] && candidate[3] > candidate[1]
      && candidate[2] <= image.naturalWidth && candidate[3] <= image.naturalHeight;
    function mode() {
      draw.setAttribute("aria-pressed", String(drawing));
      stage.classList.toggle("image-crop-drawing", drawing);
      stage.classList.toggle("image-crop-readonly", readOnly);
      draw.disabled = reset.disabled = !loaded || readOnly;
      inputs.forEach(input => { input.disabled = !loaded || readOnly; });
    }
    function render(notify = true) {
      valid = loaded && validBox(box);
      selection.hidden = !valid;
      if (valid) {
        if (!readOnly && !canvas.isConnected) preview.replaceChildren(canvas);
        const [left, top, right, bottom] = box, w = image.naturalWidth, h = image.naturalHeight;
        Object.assign(selection.style, {left: `${left / w * 100}%`, top: `${top / h * 100}%`,
          width: `${(right - left) / w * 100}%`, height: `${(bottom - top) / h * 100}%`});
        [left, top, right - left, bottom - top].forEach((value, i) => { inputs[i].value = value; });
        canvas.width = right - left; canvas.height = bottom - top;
        const context = canvas.getContext("2d");
        context.drawImage(image, left, top, canvas.width, canvas.height, 0, 0, canvas.width, canvas.height);
        message.textContent = `${canvas.width} × ${canvas.height} pixels${readOnly ? " - unlock to edit" : ""}`;
      }
      mode();
      if (notify) onChange(valid ? [...box] : null, loaded ? [image.naturalWidth, image.naturalHeight] : null);
    }
    const point = event => {
      const bounds = image.getBoundingClientRect();
      return [clamp(Math.round((event.clientX - bounds.left) * image.naturalWidth / bounds.width), 0, image.naturalWidth),
        clamp(Math.round((event.clientY - bounds.top) * image.naturalHeight / bounds.height), 0, image.naturalHeight)];
    };
    stage.addEventListener("pointerdown", event => {
      if (!loaded || readOnly || (event.pointerType === "mouse" && event.button !== 0)) return;
      event.preventDefault();
      const p = point(event), handle = event.target.dataset.cropHandle;
      drag = {id: event.pointerId, start: p, before: box ? [...box] : null,
        kind: drawing || !event.target.closest(".image-crop-selection") ? "draw" : handle || "move"};
      stage.setPointerCapture(event.pointerId);
    }, {signal});
    stage.addEventListener("pointermove", event => {
      if (!drag || drag.id !== event.pointerId) return;
      const [x, y] = point(event), [sx, sy] = drag.start;
      if (drag.kind === "draw") box = [Math.min(x, sx), Math.min(y, sy), Math.max(x, sx), Math.max(y, sy)];
      else {
        const b = drag.before;
        if (drag.kind === "move") {
          const dx = clamp(x - sx, -b[0], image.naturalWidth - b[2]);
          const dy = clamp(y - sy, -b[1], image.naturalHeight - b[3]);
          box = [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy];
        } else {
          box = [...b];
          if (drag.kind.includes("w")) box[0] = clamp(x, 0, b[2] - 1);
          if (drag.kind.includes("e")) box[2] = clamp(x, b[0] + 1, image.naturalWidth);
          if (drag.kind.includes("n")) box[1] = clamp(y, 0, b[3] - 1);
          if (drag.kind.includes("s")) box[3] = clamp(y, b[1] + 1, image.naturalHeight);
        }
      }
      render();
    }, {signal});
    function finish(event) {
      if (!drag || drag.id !== event.pointerId) return;
      if (event.type === "pointercancel" || !validBox(box)) box = drag.before;
      drag = null; drawing = false; render();
    }
    stage.addEventListener("pointerup", finish, {signal});
    stage.addEventListener("pointercancel", finish, {signal});
    draw.addEventListener("click", () => { drawing = !drawing; mode(); }, {signal});
    reset.addEventListener("click", () => { box = [0, 0, image.naturalWidth, image.naturalHeight]; drawing = true; render(); }, {signal});
    inputs.forEach(input => input.addEventListener("input", () => {
      const [left, top, width, height] = inputs.map(field => field.value === "" ? NaN : Number(field.value));
      const next = [left, top, left + width, top + height];
      if (!validBox(next)) {
        valid = false; message.textContent = "Enter whole-pixel bounds inside the source image."; onChange(null, [image.naturalWidth, image.naturalHeight]); return;
      }
      box = next; render();
    }, {signal}));
    image.addEventListener("load", () => {
      if (disposed) return;
      loaded = true; box = cropBox ? [...cropBox] : requireCrop ? null : [0, 0, image.naturalWidth, image.naturalHeight];
      if (requireCrop && !box) message.textContent = "Draw a new rectangle or choose Use full image to replace the unavailable crop bounds.";
      render();
    }, {signal});
    image.addEventListener("error", () => {
      if (disposed) return;
      loaded = valid = false; mode(); selection.hidden = true;
      message.textContent = "Source image could not be loaded. Choose a replacement source.";
      onChange(null, null); onError(message.textContent);
    }, {signal});
    mode(); image.src = src;
    return {
      getBox: () => valid ? [...box] : null,
      setReadOnly(value) { if (readOnly !== value) { readOnly = value; drag = null; render(false); } },
      dispose() { disposed = true; controller.abort(); drag = null; root.remove(); canvas.remove(); },
    };
  }
  window.ZetImageCropEditor = {mount};
})();
