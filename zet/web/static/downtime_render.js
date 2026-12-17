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
  control.textContent = "Downtime Fill OFF";
  control.className = "zcb-downtime-button";
  control.setAttribute("aria-pressed", "false");
  const status = document.createElement("span");
  status.setAttribute("role", "status");
  group.append(control, status);
  host.append(group);
  let scope, key, enabled = false, wasActive = false, disposed = false, pending = false;
  let sequence = 0;
  function show() {
    control.setAttribute("aria-pressed", String(enabled));
    control.textContent = enabled ? "Downtime Fill ON" : "Downtime Fill OFF";
  }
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
      status.textContent = "";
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
    element: group,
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
let pageSnapshot = null, pagePending = false, pageLoading = false;
const pageHost = document.querySelector("#downtime-rendering-page");
const actionStatus = pageHost?.querySelector("#downtime-action-status");
const reasons = {
  busy:"Images running...",
  blocked:"Local execution is blocked.",
  unavailable:"Status unavailable. Refresh before trying again.",
  disabled:"Downtime scheduling is disabled in this session.",
  empty:"No image boards are listed.",
  episode_claimed:"This idle period has already been used.",
  coordinator_busy:"Background processing is still finishing. Downtime Now waited, but the coordinator remained busy. Refresh before trying again.",
  outside_budget:"No image slots fit the current downtime budget.",
  waiting:"Waiting for downtime.",
  eligible:"Ready for the next downtime check.",
};

function updatePageControls() {
  if (!pageHost) return;
  const ready = pageSnapshot && !pagePending && !pageLoading;
  pageHost.querySelector("#downtime-run-now").disabled = !ready || !pageSnapshot.run_now?.enabled;
  pageHost.querySelector("#downtime-turn-all-off").disabled = !ready || !pageSnapshot.boards.length;
  pageHost.querySelector("#downtime-refresh").disabled = pagePending;
  for (const button of pageHost.querySelectorAll("li button")) button.disabled = !ready;
  pageHost.querySelector("#downtime-run-reason").textContent = pageSnapshot?.run_now?.enabled ? ""
    : reasons[pageSnapshot?.run_now?.reason] || "Load the current boards to use Downtime Now.";
}

async function postPageAction(action, snapshot) {
  const boards = snapshot.boards.map(({universe_id, identity, enrollment_id}) => ({universe_id, identity, enrollment_id}));
  const response = await fetch(`/api/downtime-boards/${action}`, {
    method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify({show_nsfw:snapshot.show_nsfw, boards}),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(reasons[result.reason] || result.detail || "Could not update downtime boards.");
  if (action === "turn-all-off") {
    return `${result.disabled} board(s) turned off. ${result.absent} already absent, ${result.changed} changed, ${result.failed} failed.`;
  }
  const counts = `${result.reserved} image slot(s) reserved; ${result.full + (result.locked || 0)} board(s) turned off, ${result.skipped} skipped, ${result.changed} changed.`;
  const details = (result.boards || []).filter(board => ["blocked", "deferred", "skipped"].includes(board.outcome))
    .map(board => `${board.label}: ${board.reason || "No render was queued."}`);
  const explanation = details.length ? ` ${details.join(" ")}` : "";
  return result.outcome === "partial"
    ? `${counts}${explanation} Processing stopped after an error; additional slots may have been reserved. Refresh before trying again.`
    : `${counts}${explanation}`;
}

async function pageAction(message, action) {
  if (pagePending || pageLoading || !pageSnapshot) return;
  const snapshot = pageSnapshot, token = ++listSequence;
  const current = () => token === listSequence && pageHost.classList.contains("active")
    && snapshot.show_nsfw === window.ZetUniverseVisibility.enabled;
  pagePending = true;
  updatePageControls();
  actionStatus.textContent = message;
  try {
    const result = await action(snapshot);
    if (current()) actionStatus.textContent = result;
  } catch (error) {
    if (current()) actionStatus.textContent = error.message;
  } finally {
    pagePending = false;
    document.dispatchEvent(new Event("zet:downtime-refresh"));
    if (pageHost.classList.contains("active")) await loadDowntimeBoards();
    else updatePageControls();
  }
}

export async function loadDowntimeBoards() {
  if (pagePending) return;
  const token = ++listSequence;
  const host = document.querySelector("#downtime-rendering-page");
  const showNsfw = window.ZetUniverseVisibility.enabled;
  if (pageSnapshot && pageSnapshot.show_nsfw !== showNsfw) actionStatus.textContent = "";
  pageSnapshot = null;
  pageLoading = true;
  updatePageControls();
  const status = host.querySelector("#downtime-list-status");
  const nextRun = host.querySelector("#downtime-next-run");
  const list = host.querySelector("ul");
  list.replaceChildren();
  status.textContent = "Loading enabled boards...";
  nextRun.textContent = "Next Downtime Run: Loading...";
  try {
    const response = await fetch("/api/downtime-boards?" + new URLSearchParams({show_nsfw:showNsfw}));
    const data = await response.json();
    if (token !== listSequence || showNsfw !== window.ZetUniverseVisibility.enabled || !host.classList.contains("active")) return;
    if (!response.ok) throw new Error(data.detail || "Could not load enabled boards.");
    const estimate = data.next_run || {state:"unavailable"};
    const estimateText = estimate.state === "empty" ? "No downtime work is queued." : reasons[estimate.state] || "Status unavailable.";
    const localTime = estimate.at ? new Intl.DateTimeFormat(undefined, {dateStyle:"medium", timeStyle:"short"}).format(new Date(estimate.at)) : estimateText;
    nextRun.textContent = `Next Downtime Run: ${estimate.at ? `${localTime} (estimated, assuming no new jobs)` : localTime}`;
    const workflows = {character:'Character', minor:'Minor Character', narrative:'Narrative', image:'Image Generation'};
    for (const row of data.boards) {
      const item = document.createElement("li"), link = document.createElement("a"), off = document.createElement("button");
      link.href = row.url;
      link.textContent = `${row.universe_id} · ${workflows[row.identity.kind] || row.identity.kind} · ${row.display_label || row.label || ''} · Open board`;
      off.type = "button"; off.textContent = "Turn off";
      off.addEventListener("click", () => void pageAction("Turning off board...", async () => {
        await request(row.universe_id, row.identity, {enabled:false});
        return "Downtime filling off for this board.";
      }));
      item.append(link, " ", off); list.append(item);
    }
    for (const row of data.exports || []) {
      const item=document.createElement('li'),link=document.createElement('a'),off=document.createElement('button');
      link.href=row.url;link.textContent=`${row.universe_id} · MP4 · ${row.label} · ${row.error||'Waiting for downtime'}`;
      off.type='button';off.textContent='Cancel scheduled export';
      off.onclick=()=>void pageAction("Cancelling scheduled export...",async()=>{
        const response=await fetch(`/api/narrative/stories/${encodeURIComponent(row.story)}/animations/${encodeURIComponent(row.animation)}/video/schedule?`+new URLSearchParams({universe_id:row.universe_id}),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:false,enrollment_id:row.id})});
        if(!response.ok)throw Error((await response.json()).detail);
        return "Scheduled export cancelled.";
      });
      item.append(link,' ',off);list.append(item);
    }
    status.textContent = `${data.boards.length} board(s), ${(data.exports||[]).length} scheduled MP4 export(s).`;
    pageSnapshot = {...data, show_nsfw:showNsfw};
  } catch (error) {
    if (token === listSequence) {
      status.textContent = error.message;
      nextRun.textContent = "Next Downtime Run: Status unavailable.";
    }
  } finally {
    if (token === listSequence) { pageLoading = false; updatePageControls(); }
  }
}

document.querySelector('#downtime-refresh')?.addEventListener('click', () => void loadDowntimeBoards());
pageHost?.querySelector('#downtime-run-now').addEventListener('click', () => {
  if (pageSnapshot?.run_now?.enabled) void pageAction("Waiting for background processing, then queuing downtime images...", snapshot => postPageAction("run-now", snapshot));
});
pageHost?.querySelector('#downtime-turn-all-off').addEventListener('click', () => {
  if (pageSnapshot?.boards.length) void pageAction("Turning off listed boards...", snapshot => postPageAction("turn-all-off", snapshot));
});
document.addEventListener('zet:downtime-refresh', () => {
  if (pageHost && (!pageHost.classList.contains('active')
      || pageSnapshot?.show_nsfw !== window.ZetUniverseVisibility.enabled)) {
    listSequence++;
    pageSnapshot = null;
    pageLoading = false;
    actionStatus.textContent = "";
    updatePageControls();
  }
});
window.addEventListener('zet-universe-visibility', () => {
  listSequence++;
  pageSnapshot = null;
  pageLoading = false;
  if (pageHost) {
    pageHost.querySelector('ul').replaceChildren();
    actionStatus.textContent = "";
    updatePageControls();
    if (pageHost.classList.contains('active')) void loadDowntimeBoards();
  }
});
