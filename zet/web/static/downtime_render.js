/** Enrollment UI. There is no browser timer or render orchestration here. */
async function request(universe, identity, update) {
  const params = new URLSearchParams({universe_id:universe});
  if (!update) params.set("identity", JSON.stringify(identity));
  const response = await fetch("/api/downtime-boards/enrollment?" + params, update ? {
    method:"PUT", headers:{"Content-Type":"application/json"}, body:JSON.stringify({identity, ...update}),
  } : {});
  const value = await response.json();
  if (!response.ok) throw new Error(value.detail || "Could not update downtime filling.");
  return value;
}

export function mountDowntimeToggle(host) {
  const group = document.createElement("div");
  group.className = "zcb-downtime";
  const control = document.createElement("button");
  control.type = "button";
  control.textContent = "Fill in downtime";
  control.setAttribute("aria-pressed", "false");
  const status = document.createElement("span");
  status.setAttribute("role", "status");
  group.append(control, status);
  host.append(group);
  let scope, key, enabled = false, wasActive = false, disposed = false, pending = false;
  let sequence = 0;
  function show() { control.setAttribute("aria-pressed", String(enabled)); }
  async function refresh() {
    if (!scope || pending) return;
    const token = ++sequence, captured = scope;
    try {
      const result = await request(captured.universe_id, captured.identity);
      if (disposed || token !== sequence) return;
      enabled = result.enabled;
      control.disabled = false;
      status.textContent = "";
      show();
    } catch (error) {
      if (!disposed && token === sequence) { control.disabled = true; status.textContent = error.message; }
    }
  }
  control.addEventListener("click", async () => {
    const captured = scope, token = ++sequence;
    pending = true;
    control.disabled = true;
    status.textContent = "Saving...";
    try {
      const result = await request(captured.universe_id, captured.identity, {enabled:!enabled, label:captured.label});
      if (disposed || token !== sequence) return;
      enabled = result.enabled;
      show();
      status.textContent = enabled ? "Enabled for the next downtime fill." : "Downtime filling off.";
    } catch (error) {
      if (!disposed && token === sequence) status.textContent = error.message;
    } finally {
      pending = false;
      if (!disposed && token === sequence) control.disabled = false;
      else if (!disposed) void refresh();
    }
  });
  const visible = () => { if (!document.hidden && group.closest(".page")?.classList.contains("active")) void refresh(); };
  document.addEventListener("zet:downtime-refresh", visible);
  return {
    update(next, active) {
      group.hidden = !next;
      const nextKey = JSON.stringify(next);
      const changed = key !== nextKey;
      if (changed) { key = nextKey; scope = next; enabled = false; sequence++; control.disabled = true; status.textContent = ""; show(); }
      if (changed || wasActive !== active) void refresh();
      wasActive = active;
    },
    dispose() { disposed = true; sequence++; document.removeEventListener("zet:downtime-refresh", visible); },
  };
}

let listSequence = 0;
export async function loadDowntimeBoards() {
  const token = ++listSequence;
  const host = document.querySelector("#downtime-rendering-page");
  const status = host.querySelector("#downtime-list-status");
  const nextRun = host.querySelector("#downtime-next-run");
  const list = host.querySelector("ul");
  status.textContent = "Loading enabled boards...";
  nextRun.textContent = "Next Downtime Run: Loading...";
  try {
    const response = await fetch("/api/downtime-boards?" + new URLSearchParams({show_nsfw:window.ZetUniverseVisibility.enabled}));
    const data = await response.json();
    if (token !== listSequence) return;
    if (!response.ok) throw new Error(data.detail || "Could not load enabled boards.");
    list.replaceChildren();
    const estimate = data.next_run || {state:"unavailable"};
    const estimateText = {
      busy:"Images running...",
      blocked:"Local execution is blocked.",
      unavailable:"Status unavailable.",
      disabled:"Downtime scheduling is disabled in this session.",
      empty:"No downtime work is queued.",
      episode_claimed:"This idle period has already been used.",
      outside_budget:"No image slots fit the current downtime budget.",
      waiting:"Waiting for downtime.",
      eligible:"Ready for the next downtime check.",
    }[estimate.state] || "Status unavailable.";
    const localTime = estimate.at ? new Intl.DateTimeFormat(undefined, {dateStyle:"medium", timeStyle:"short"}).format(new Date(estimate.at)) : estimateText;
    nextRun.textContent = `Next Downtime Run: ${estimate.at ? `${localTime} (estimated, assuming no new jobs)` : localTime}`;
    const workflows = {character:'Character', minor:'Minor Character', narrative:'Narrative', image:'Image Generation'};
    for (const row of data.boards) {
      const item = document.createElement("li"), link = document.createElement("a"), off = document.createElement("button");
      link.href = row.url;
      link.textContent = `${row.universe_id} · ${workflows[row.identity.kind] || row.identity.kind} · ${row.display_label || row.label || ''} · Open board`;
      off.type = "button"; off.textContent = "Turn off";
      off.addEventListener("click", async () => {
        off.disabled = true;
        try { await request(row.universe_id, row.identity, {enabled:false}); await loadDowntimeBoards(); }
        catch (error) { status.textContent = error.message; off.disabled = false; }
      });
      item.append(link, " ", off); list.append(item);
    }
    for (const row of data.exports || []) {
      const item=document.createElement('li'),link=document.createElement('a'),off=document.createElement('button');
      link.href=row.url;link.textContent=`${row.universe_id} · MP4 · ${row.label} · ${row.error||'Waiting for downtime'}`;
      off.type='button';off.textContent='Cancel scheduled export';
      off.onclick=async()=>{off.disabled=true;try{
        const response=await fetch(`/api/narrative/stories/${encodeURIComponent(row.story)}/animations/${encodeURIComponent(row.animation)}/video/schedule?`+new URLSearchParams({universe_id:row.universe_id}),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:false,enrollment_id:row.id})});
        if(!response.ok)throw Error((await response.json()).detail);await loadDowntimeBoards();
      }catch(error){status.textContent=error.message;off.disabled=false;}};
      item.append(link,' ',off);list.append(item);
    }
    status.textContent = `${data.boards.length} board(s), ${(data.exports||[]).length} scheduled MP4 export(s).`;
  } catch (error) {
    if (token === listSequence) {
      status.textContent = error.message;
      nextRun.textContent = "Next Downtime Run: Status unavailable.";
    }
  }
}

document.querySelector('#downtime-refresh')?.addEventListener('click', () => void loadDowntimeBoards());
