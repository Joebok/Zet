/** Explicit universe binding for test API setup; browser requests are untouched. */
export function fixtureRequest(request, universeId = "Test") {
  return new Proxy(request, {get(target, key) {
    const value = target[key];
    if (!["get", "post", "put", "patch", "delete", "head", "fetch"].includes(key)) {
      return typeof value === "function" ? value.bind(target) : value;
    }
    return (path, options = {}) => {
      const url = new URL(path, "http://127.0.0.1:8765");
      const header = Object.entries(options.headers || {}).find(([name]) => name.toLowerCase() === "x-zet-universe")?.[1];
      if (!header && !url.searchParams.has("universe_id")) url.searchParams.set("universe_id", universeId);
      return value.call(target, /^https?:/.test(path) ? url.href : url.pathname + url.search, options);
    };
  }});
}
