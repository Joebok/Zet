window.mountManualCharacterSetup = function ({fetchJson, created}) {
  const dialog = document.querySelector("#manual-character-dialog");
  const form = document.querySelector("#manual-character-form");
  const status = dialog.querySelector("[data-manual-status]");
  let generation = 0;
  let universe = "";

  async function open(values = {}) {
    const token = ++generation;
    universe = values.universe || "";
    form.reset();
    status.textContent = "Loading Character.md template…";
    dialog.showModal();
    form.elements.character.value = values.character || "";
    form.elements.phase.value = values.phase || "Adult";
    try {
      const data = await fetchJson("/api/onboarding/manual-character");
      if (token !== generation || !dialog.open || universe !== values.universe) return;
      form.elements.template.value = data.template;
      form.elements.species_id.replaceChildren(new Option("Choose Species", ""), ...data.species.map(item => new Option(item.label, item.id)));
      form.elements.gender_presentation.replaceChildren(new Option("Choose Gender Presentation", ""), ...data.gender_options.map(item => new Option(item, item)));
      form.elements.species_id.value = values.species_id || "";
      form.elements.gender_presentation.value = values.gender_presentation || "";
      status.textContent = "Edit the template or load a Character.md file, then create the character.";
    } catch (error) {
      if (token === generation) status.textContent = error.message;
    }
  }

  dialog.querySelector("[data-manual-close]").addEventListener("click", () => dialog.close());
  dialog.querySelector("[data-manual-cancel]").addEventListener("click", () => dialog.close());
  form.elements.file.addEventListener("change", async () => {
    const file = form.elements.file.files?.[0];
    if (!file) return;
    const text = await file.text();
    if (form.elements.template.value.trim() && !window.confirm("Replace the current Character.md draft with this file?")) return;
    form.elements.template.value = text;
    status.textContent = `Loaded ${file.name}. Review the template before creating the character.`;
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const token = generation;
    const button = form.querySelector('[type="submit"]');
    button.disabled = true;
    status.textContent = "Creating character…";
    try {
      const result = await fetchJson("/api/onboarding/manual-character", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({character: form.elements.character.value, phase: form.elements.phase.value, species_id: form.elements.species_id.value, gender_presentation: form.elements.gender_presentation.value, template: form.elements.template.value})});
      if (token !== generation || universe !== (window.ZetManualCharacterUniverse?.() || universe)) return;
      dialog.close();
      await created(result.status);
    } catch (error) {
      if (token === generation) status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
  dialog.addEventListener("close", () => { generation += 1; });
  return {open};
};
