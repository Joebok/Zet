/** Inventory actions retain their workspace owner across asynchronous work. */
(() => {
  function create(universeId, isCurrent = () => true) {
    if (typeof universeId !== "string" || !universeId.trim()) throw new Error("Choose a universe before using Image Inventory.");
    const check = () => {
      if (!isCurrent()) throw new Error("The workspace changed. Reopen the Inventory action.");
    };
    const url = path => {
      const value = new URL(path, location.origin);
      if (value.origin !== location.origin) throw new Error("Inventory requests must use this server.");
      const existing = value.searchParams.get("universe_id");
      if (existing && existing !== universeId) throw new Error("Inventory universe does not match the workspace.");
      value.searchParams.set("universe_id", universeId);
      return value.pathname + value.search;
    };
    async function request(path, options = {}) {
      check();
      const headers = new Headers(options.headers);
      headers.set("X-Zet-Universe", universeId);
      const response = await fetch(url(path), {...options, headers});
      check();
      return response;
    }
    async function json(path, options) {
      const response = await request(path, options);
      const payload = await response.json();
      check();
      if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : "Inventory request failed.");
      return payload;
    }
    const fileUrl = (path, version = "") => url(`/api/file?${new URLSearchParams({path, v:version})}`);
    async function imageFile(item) {
      const path = item.image_path || item.path;
      if (!path) throw new Error("This Inventory image has no available image file.");
      const response = await request(fileUrl(path, item.checksum || ""));
      if (!response.ok) throw new Error("The Inventory image could not be read.");
      const blob = await response.blob();
      check();
      if (!blob.type.startsWith("image/")) throw new Error("The Inventory file is not an image.");
      return new File([blob], `${item.label || item.tag || "inventory-image"}.${blob.type.split("/")[1] || "png"}`, {type:blob.type});
    }
    return {universeId, check, url, request, json, fileUrl, imageFile,
      importImage:(label, file) => json(`/api/entity-library/assets?${new URLSearchParams({label})}`,
        {method:"POST", headers:{"Content-Type":file.type}, body:file})};
  }
  window.ZetInventory = {create};
})();
