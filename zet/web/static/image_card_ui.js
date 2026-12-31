/** Image-card presentation only. Workflow handlers and eligibility stay with callers. */
(() => {
  const paths = {
    back: '<path d="m11 5-7 7 7 7M4 12h16"/>',
    review: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    select: '<circle cx="12" cy="12" r="9"/><path d="m7 12 3 3 7-7"/>',
    unselect: '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="m9 9 6 6m0-6-6 6"/>',
    regenerate: '<path d="M20 7v5h-5M4 17v-5h5M6 6a8 8 0 0 1 13 2M18 18a8 8 0 0 1-13-2"/>',
    retry: '<path d="M3 4v6h6M4 9a8 8 0 1 1 0 7"/>',
    clear: '<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7M14 10v7"/>',
    lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V6a4 4 0 0 1 8 0v4M12 14v3"/>',
    mirror: '<path d="M4 7h5m-5 0 3-3M4 7l3 3m13-3h-5m5 0-3-3m3 3-3 3M12 3v18"/>',
    unlock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V6a4 4 0 0 1 7-2M12 14v3"/>',
    download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
    copy: '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M16 8V3H3v13h5"/>',
    save: '<path d="M4 3h13l4 4v14H3V3h1ZM7 3v6h10V3M7 21v-8h10v8"/>',
    previous: '<path d="m15 5-7 7 7 7"/>',
    next: '<path d="m9 5 7 7-7 7"/>',
    up: '<path d="m5 15 7-7 7 7"/>',
    upscale: '<path d="M12 21V3m-7 7 7-7 7 7"/>',
    down: '<path d="m5 9 7 7 7-7"/>',
    close: '<path d="m6 6 12 12M6 18 18 6"/>',
    generate: '<path d="M12 3v18M3 12h18"/>',
    refine: '<path d="m4 20 4-1L20 7l-3-3L5 16l-1 4ZM14 7l3 3"/>',
    task: '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V2h6v2M9 10h6M9 14h6M9 18h3"/>',
    chat: '<path d="M4 5h16v11H9l-5 4V5Z"/><path d="M8 9h8M8 12h5"/>',
    import: '<path d="M12 3v12m-5-5 5 5 5-5M3 14v7h18v-7M17 5h4M19 3v4"/>',
    inventory: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="9" r="1.5"/><path d="m3 17 5-4 3 2 5-5 5 5"/>',
    paste: '<path d="M9 4H6a1 1 0 0 0-1 1v15a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V5a1 1 0 0 0-1-1h-3"/><rect x="9" y="2" width="6" height="5" rx="1"/><path d="M9 12h6m-6 4h6"/>',
    choose: '<path d="M12 16V3m-5 5 5-5 5 5M4 16v5h16v-5"/>',
    details: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7v1"/>',
    'zoom-in': '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6M10 7v6"/>',
    'zoom-out': '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6"/>',
    'zoom-reset': '<path d="M8 3H3v5M16 3h5v5M3 16v5h5M21 16v5h-5"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
  };
  const actions = Object.freeze({
    review: { role: 'secondary', order: 10 }, select: { role: 'primary', order: 20 },
    unselect: { role: 'secondary', order: 30 }, lock: { role: 'primary', order: 40 },
    unlock: { role: 'secondary', order: 50 }, generate: { role: 'primary', order: 60 },
    regenerate: { role: 'secondary', order: 70 }, upscale: { role: 'secondary', order: 80 },
    retry: { role: 'secondary', order: 90 }, import: { role: 'secondary', order: 100 },
    refine: { role: 'secondary', order: 110 }, save: { role: 'primary', order: 120 },
    copy: { role: 'secondary', order: 130 }, download: { role: 'secondary', order: 140 },
    task: { role: 'secondary', order: 150 }, inventory: { role: 'secondary', order: 160 },
    details: { role: 'secondary', order: 170 }, clear: { role: 'destructive', order: 180 },
    previous: { role: 'secondary', order: 190 }, next: { role: 'secondary', order: 200 },
    up: { role: 'secondary', order: 210 }, down: { role: 'secondary', order: 220 },
    close: { role: 'secondary', order: 230 }, paste: { role: 'secondary', order: 240 },
    choose: { role: 'secondary', order: 250 },
    'zoom-in': { role: 'secondary', order: 260 },
    'zoom-out': { role: 'secondary', order: 270 },
    'zoom-reset': { role: 'secondary', order: 280 },
  });
  const scopes = [
    '.local-pipeline-candidate', '.local-pipeline-selected-card',
    '.local-pipeline-review-dialog', '.image-generation-result', '.image-generation-review',
    '.image-generation-reference-controls', '.mc-slot-actions', '.mc-reference',
    '.narrative-slot', '#image-dialog', '.inventory-card-actions', '.fullscreen-image-overlay',
    '#character-phone-viewer', '.character-refinement .refinement-layout > section:first-child',
    '.image-card-actions', '.render-image-viewer', '.image-catalog-managed-buttons',
    '#entity-library-preview-actions', '#turnaround-aux-table',
  ].join(',');
  const standaloneControls = [
    '#phase-comparison-prev', '#phase-comparison-next', '#turnaround-save-partial',
    '#entity-library-modify-generated', '#entity-library-replace', '#entity-library-delete',
    '#image-generation-review-import', '#image-generation-review-update',
  ].join(',');
  function actionFor(label) {
    const value = label.toLowerCase();
    if (/^paste (image|source)$/.test(value)) return 'paste';
    if (/^(choose|upload) (image|source)$/.test(value)) return 'choose';
    if (/^(image inventory|choose.*inventory.*)$/.test(value)) return 'inventory';
    if (/deselect|unselect/.test(value)) return 'unselect';
    if (/selected|select|use this image/.test(value)) return 'select';
    if (/unlock/.test(value)) return 'unlock';
    if (/lock/.test(value)) return 'lock';
    if (/regenerat|regen/.test(value)) return 'regenerate';
    if (/retry/.test(value)) return 'retry';
    if (/clear|delete|remove|discard|archive/.test(value)) return 'clear';
    if (/download/.test(value)) return 'download';
    if (/copied/.test(value)) return 'select';
    if (/copy/.test(value)) return 'copy';
    if (/save/.test(value)) return 'save';
    if (/close|cancel/.test(value)) return 'close';
    if (/rank up/.test(value)) return 'up';
    if (/^upscale/.test(value)) return 'upscale';
    if (/rank down/.test(value)) return 'down';
    if (/prev|^‹$|^<$/.test(value)) return 'previous';
    if (/next|^›$|^>$/.test(value)) return 'next';
    if (/create task/.test(value)) return 'task';
    if (/refine|edit|modify|replace|partial/.test(value)) return 'refine';
    if (/add to|update.*inventory|import/.test(value)) return 'import';
    if (/generate|add renders/.test(value)) return 'generate';
    if (/review|inspect|compare|full.size/.test(value)) return 'review';
    return 'details';
  }
  function iconMarkup(action) {
    return `<svg data-card-icon aria-hidden="true" focusable="false" viewBox="0 0 24 24">${paths[action] || paths.details}</svg>`;
  }
  function decorate(control, action, label) {
    if (!control || control.classList.contains('image-card-text-control')) return control;
    label = label || control.getAttribute('aria-label') || control.textContent.trim();
    action = action || actionFor(label);
    const definition = actions[action] || actions.details;
    const current = control.querySelector(':scope > svg[data-card-icon]');
    const reason = control.title !== control.dataset.imageTitle ? control.title : control.dataset.imageReason || '';
    const title = reason && reason !== label ? `${label} · ${reason}` : label;
    if (control.title !== title) control.title = title;
    control.dataset.imageTitle = title;
    control.dataset.imageReason = reason;
    if (current && control.dataset.imageAction === action && control.dataset.imageLabel === label) return control;
    control.classList.add('image-icon-action');
    control.dataset.imageAction = action;
    control.dataset.imageRole = definition.role;
    control.dataset.imageLabel = label;
    control.setAttribute('aria-label', label);
    control.innerHTML = iconMarkup(action);
    const text = document.createElement('span');
    text.className = 'image-action-label'; text.textContent = label;
    control.append(text);
    return control;
  }
  function scan(root = document) {
    const controls = root.querySelectorAll(`${scopes.split(',').map(scope => `${scope.trim()} button, ${scope.trim()} a`).join(',')},${standaloneControls}`);
    for (const control of controls) {
      if (control.querySelector('img,input') || control.closest('.character-phone-links') || control.classList.contains('image-card-text-control')) continue;
      const current = control.querySelector(':scope > svg[data-card-icon]');
      // Callers may replace text when a dynamic action changes. Read that new label.
      const label = current ? control.dataset.imageLabel : control.dataset.imageAction
        ? control.textContent.trim() || control.getAttribute('aria-label')
        : control.getAttribute('aria-label') || control.textContent.trim();
      if (label) decorate(control, current ? control.dataset.imageAction : undefined, label);
    }
  }
  function previewUrl(source, size = "card") {
    if (!source || /^(blob:|data:)/.test(source)) return source;
    const url = new URL(source, window.location.href);
    url.searchParams.set("preview", size);
    return url.pathname + url.search;
  }
  async function copyImage(source) {
    if (!navigator.clipboard?.write || !window.ClipboardItem) {
      throw new Error("Image copying requires a supported browser using HTTPS or localhost.");
    }
    const blob = fetch(source).then(response => {
      if (!response.ok) throw new Error("The full image is unavailable.");
      return response.blob();
    }).then(async original => {
      if (original.type === "image/png") return original;
      const bitmap = await createImageBitmap(original);
      try {
        const canvas = document.createElement("canvas");
        canvas.width = bitmap.width;
        canvas.height = bitmap.height;
        canvas.getContext("2d").drawImage(bitmap, 0, 0);
        return await new Promise((resolve, reject) => canvas.toBlob(
          result => result ? resolve(result) : reject(new Error("Unable to prepare the image.")), "image/png"));
      } finally { bitmap.close(); }
    });
    await navigator.clipboard.write([new ClipboardItem({"image/png": blob})]);
  }
  function copyControl(source) {
    const button = document.createElement("button");
    button.type = "button";
    decorate(button, "copy", "Copy full image");
    button.setAttribute("aria-live", "polite");
    button.addEventListener("click", async event => {
      event.preventDefault();
      event.stopPropagation();
      button.disabled = true;
      try {
        await copyImage(source);
        button.title = "Image copied.";
        button.querySelector(".image-action-label").textContent = "Copied";
      } catch (error) {
        button.title = error.message;
        button.querySelector(".image-action-label").textContent = "Copy failed";
      } finally {
        button.setAttribute("aria-label", button.title);
        button.disabled = false;
        window.setTimeout(() => {
          button.querySelector(".image-action-label").textContent = "Copy full image";
          button.setAttribute("aria-label", "Copy full image");
        }, 1800);
      }
    });
    return button;
  }
  window.ZetImageCardUI = { decorate, scan, iconMarkup, actions, previewUrl, copyImage, copyControl };
  let scheduled = false;
  const observer = new MutationObserver(records => {
    if (!records.some(record => record.type === 'childList' || ['title', 'aria-label'].includes(record.attributeName))) return;
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => { scheduled = false; scan(); });
  });
  observer.observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['title', 'aria-label'] });
  scan();
})();
