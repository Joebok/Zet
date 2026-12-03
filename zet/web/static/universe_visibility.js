/* One browser preference for universe navigation and queue presentation. */
(() => {
  const key = "zet:show-nsfw";
  let enabled = false;
  try { enabled = localStorage.getItem(key) === "true"; } catch { /* Keep the default. */ }
  window.ZetUniverseVisibility = {
    get enabled() { return enabled; },
    set(value) {
      enabled = Boolean(value);
      try { localStorage.setItem(key, String(enabled)); } catch { /* Keep this visit usable. */ }
      window.dispatchEvent(new Event("zet-universe-visibility"));
    },
    async load(requested = "") {
      const params = new URLSearchParams({show_nsfw: String(enabled)});
      if (requested) params.set("requested_universe_id", requested);
      const response = await fetch(`/api/universes?${params}`);
      if (!response.ok) throw new Error(`Unable to load universes (${response.status}).`);
      const payload = await response.json();
      const candidate = requested || payload.selected_universe_id;
      return {...payload, all_universes: payload.universes,
        universes: payload.visible_universes, selected_universe_id: payload.available_universe_id,
        fallback: candidate !== payload.available_universe_id};
    },
  };
})();
