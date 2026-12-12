import {editAnimationLyrics} from './animation_lyrics.js';
import {renderProposalComparison, renderProposalDecisions} from './interview_proposals.js';
import {mountProductionWorkspace} from './production_workspace.js?v=20261124-workspace-shell';
/** Mounted Narrative editor; all listeners and polling belong to this mount. */
import {mountCandidateBoard, confirmCandidateDeletion} from './candidate_board.js?v=20261210-render-controls';
import {isNarrativeActive, narrativeBoardModel} from './narrative_candidate_board.js?v=20261115-candidate-identities';
import {mountNarrativeStudies} from './narrative_studies.js?v=issue180';
import {mountNarrativeRevision} from './narrative_revision.js?v=issue185-revision-1';
export async function mountNarrative(host, requestedUniverse = '', onContext = null) {
let disposed = false;
let pollTimer = null;
let restoreProvider = null;
const events = new AbortController();
function listen(target, type, callback, options = {}) {
  target.addEventListener(type, callback, {...options, signal: events.signal});
}
const root = host.querySelector('#narrative-root');
const studiesMount = mountNarrativeStudies(requestedUniverse || new URLSearchParams(location.search).get('universe_id') || '');
root.replaceChildren();
const message = host.querySelector('#narrative-message');
const params = new URLSearchParams(location.search);
let universe = requestedUniverse || params.get('universe_id') || '';
let route = {story:params.get('story'),scene:params.get('scene'),target:params.get('target')};
let detail = null;
let sceneDetail = null;
let sceneDirty = new Set();
let dirty = new Set();
let saveTimer = null;
let saveChain = Promise.resolve();
let busy = false;
let pollBusy = false;
let board = null;
let boardEpoch = 0;
let revision = 0;
const boardDrafts = new Map();
let boardSizing = {};
let sizingError = '';
let elementDraft = null;
let modelOptions = {model:'general:latest', codex_models:[]};
let knownModels = [];
let historySignature = '';
let interviewReplies = 0;
let interviewReviewId = null;
let interviewImage = '';
const interviewChoices = new Map();
let llmSubmitting = false;
let layerDrag = null;
let activeLayer = null;
let brush = null;
let reviewCandidate = null;
let previewSizing = null;
let sourcePicker = null;
let revisionDispose = null;
let contextState = 'loading';
let contextLabels = {};
let candidateRestorePending = params.get('task_context') === '1';
const visualFields = ['setting', 'camera', 'perspective', 'lighting', 'style'];
const targetFields = ['universe_style_variant', 'title', 'narrative', 'staging', 'physical_context', 'use_transparent_background', 'framing', 'aspect_ratio', 'prompt', 'interview_model', 'prompt_model', 'assembly_mode'];
const assemblyModeName = mode => ({assemble_references:'Assemble from references', harmonize_composite:'Harmonize placed composite'}[mode] || 'Finish placed composite');
const fieldValue = field => field.type === 'checkbox' ? field.checked
  : field.type === 'radio' ? root.querySelector(`input[name="${CSS.escape(field.name)}"]:checked`)?.value || '' : field.value;
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const title = key => key.replaceAll('_', ' ').replace(/^./, c => c.toUpperCase());
const targetsWithAssemblyLast = targets => [...targets.filter(target => target.kind !== 'assembly'), ...targets.filter(target => target.kind === 'assembly')];
const modeSlots = () => detail?.slots || [];
const modeSelected = () => detail?.selected_id;
const preferredSource = source => {
  const ids = [source.selected_id];
  return ids.find(id => id && (source.candidates || []).some(candidate => candidate.id === id)) || '';
};
const label = (key, value, textarea = true, name = title(key)) => {
  const helpKey = key.startsWith('override_') || visualFields.includes(key) ? 'visual_context' : key;
  const help = detail?.field_purposes?.[helpKey];
  const id = `narrative-${key}`;
  const helpId = `${id}-help`;
  return `<label class="narrative-field narrative-field-group" for="${id}"><span>${esc(name)}</span>${textarea
  ? `<textarea data-field="${key}" id="${id}" ${help ? `aria-describedby="${helpId}"` : ''}>${esc(value)}</textarea>`
  : `<input data-field="${key}" id="${id}" value="${esc(value)}">`}${help ? `<small id="${helpId}" class="narrative-field-help">${esc(help)}</small>` : ''}</label>`;
};

function status(text, error = false) { if (disposed) return; message.textContent = text; message.classList.toggle('error', error); }
function href(next) {
  const query = new URLSearchParams({universe_id: universe});
  for (const [key, value] of Object.entries(next)) if (value) query.set(key, value);
  return `/?page=narrative&workspace=story&${query}`;
}
function link(text, next) { return `<a href="${esc(href(next))}" data-navigate>${esc(text)}</a>`; }
function fullscreenImage(image, alt, className) {
  return `<button type="button" class="narrative-image-open" data-fullscreen-image="${esc(image)}" data-fullscreen-alt="${esc(alt)}" aria-label="Open image full size: ${esc(alt)}"><img class="${className}" src="${esc(image)}" alt="" loading="lazy"></button>`;
}
function base() {
  let value = `/api/narrative/stories/${route.story}`;
  if (route.scene) value += `/scenes/${route.scene}`;
  if (route.target) value += `/targets/${route.target}`;
  return value;
}
function imageUrl(id, target = route.target) {
  const candidate = detail?.candidates?.[id];
  return `/api/narrative/stories/${route.story}/scenes/${route.scene}/targets/${target}/candidates/${id}/finished-image?universe_id=${encodeURIComponent(universe)}&revision=${encodeURIComponent(candidate?.scene_text_final?.image || candidate?.image || "original")}`;
}
function assetUrl(id) { return `/api/narrative/library/${encodeURIComponent(id)}/image?universe_id=${encodeURIComponent(universe)}`; }
function artifactUrl(suffix) { return `${base()}/${suffix}?universe_id=${encodeURIComponent(universe)}`; }
function modelName(provenance) { return provenance?.model || 'Model not recorded'; }
function layerUrl(layer,kind='cutout') {
  let revision=0;
  for (const char of JSON.stringify([layer.candidate_id,layer.cutout,layer.tolerance,layer.strokes])) revision=(revision*31+char.charCodeAt(0))>>>0;
  return artifactUrl(`layers/${layer.id}/image`)+`&kind=${kind}&revision=${revision}`;
}

function sceneModelControl(key, labelText) {
  const inherited = detail.effective_models.inherited[key];
  const effective = detail.effective_models.effective[key];
  return `<label class="narrative-field">${labelText}<input data-field="${key}" id="narrative-${key}" data-ai-model-picker list="narrative-model-options" value="${esc(detail[key] || effective)}"></label><small>Effective model: ${esc(effective)}${detail[key] ? ' · Scene override' : ` · Inherited from ${esc(inherited)}`}</small><button type="button" data-clear-model="${key}" ${detail[key] ? '' : 'disabled'}>Use inherited model</button>`;
}
function refreshSceneModelControls() {
  if (route.target) {
    const field=root.querySelector('#narrative-interview_model');
    if(field){const effective=detail.effective_models?.effective?.interview_model||modelOptions.model;field.value=detail.interview_model||effective;window.ZetModelPicker?.sync(field);}
    return;
  }
  for (const key of ['interview_model','prompt_model']) {
    const field = root.querySelector(`#narrative-${key}`);
    const note = field?.parentElement?.nextElementSibling;
    const clear = note?.nextElementSibling;
    if (!field || !note || !clear) continue;
    const inherited = detail.effective_models.inherited[key];
    const effective = detail.effective_models.effective[key];
    note.textContent = `Effective model: ${effective}${detail[key] ? ' · Scene override' : ` · Inherited from ${inherited}`}`;
    clear.disabled = !detail[key];
    field.value = detail[key] || effective;
    window.ZetModelPicker?.sync(field);
  }
}
function enableModelPickers() {
  for (const field of root.querySelectorAll('input[list="narrative-model-options"]')) {
    let previousValue = null;
    const revealOptions = () => {
      const key = field.dataset.field;
      if (field.value && !dirty.has(key) && field.value === detail[key]) {
        previousValue = field.value;
        field.value = '';
      }
    };
    listen(field,'focus',revealOptions);
    listen(field,'pointerdown',revealOptions);
    listen(field,'input',()=>{ previousValue = null; });
    listen(field,'blur',()=>{
      if (previousValue !== null && !field.value) field.value = previousValue;
      previousValue = null;
    });
  }
}
async function loadModels() {
  const epoch = boardEpoch;
  try {
    const result = await api('/api/ai-controls/ollama-models');
    if (boardEpoch !== epoch) return;
    knownModels = result.models || [];
    const errorNode = host.querySelector('#narrative-model-error');
    if (errorNode) errorNode.textContent = '';
  } catch (error) { const errorNode = host.querySelector('#narrative-model-error'); if (boardEpoch === epoch && errorNode) errorNode.textContent = error.message; }
  if (!detail || boardEpoch !== epoch) return;
  const list = host.querySelector('#narrative-model-options');
  if (list) list.innerHTML = [...new Set([modelOptions.model,...knownModels,...modelOptions.codex_models,detail.interview_model,detail.prompt_model])].filter(Boolean).map(name=>`<option value="${esc(name)}"></option>`).join('');
  publishBoard();
}

async function api(url, method = 'GET', data) {
  const response = await fetch(url, {method, signal: events.signal, headers: {'Content-Type':'application/json', 'x-zet-universe':universe},
    ...(data !== undefined ? {body: JSON.stringify(data)} : {})});
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 409 && result.detail?.preview) {
      const inspection = result.detail.preview;
      const drafts = !inspection.candidates;
      const epoch = boardEpoch;
      const approved = await confirmBoardDeletion(inspection, drafts);
      if (approved === null || disposed || epoch !== boardEpoch) return null;
      return api(url, method, {...data, confirmation_token: inspection.confirmation_token,
        ...(drafts ? {approved_effects: approved} : {})});
    }
    if (response.status === 409 && result.detail?.protected_images) {
      const images = result.detail.protected_images.map(effect => ({...effect,
        preview_url: detail?.candidates?.[effect.id]?.image ? imageUrl(effect.id) : ''}));
      const approved = await confirmProtectedEffects('Delete selected or locked images?',
        'Approve each image this deletion will remove or unlock.', images, 'Delete images');
      if (approved === null) return null;
      return api(url, method, {...data, confirm_ids: approved});
    }
    throw new Error(typeof result.detail === 'string' ? result.detail : result.detail?.message || JSON.stringify(result.detail || result));
  }
  return result;
}

function boardRatio() {
  return detail?.kind === 'subscene' ? boardDrafts.get('aspect_ratio') ?? detail.aspect_ratio : detail?.scene_canvas;
}

function boardModel() {
  const model = narrativeBoardModel({detail, scopeKey: JSON.stringify([universe, route.story, route.scene, route.target]),
    revision, drafts: boardDrafts, busy, llmSubmitting,
    models: [...new Set([modelOptions.model, ...knownModels, ...modelOptions.codex_models, detail.prompt_model])].filter(Boolean),
    defaultModel: detail.effective_models?.effective?.prompt_model || modelOptions.model, sizing: boardSizing, sizingError, imageUrl, artifactUrl,
    reviewedId: reviewCandidate, pendingInterviews: pendingInterviews().length});
  model.downtime = {universe_id:universe, identity:{kind:'narrative', ...route}, label:detail.title};
  return model;
}

function publishBoard() {
  if (board && detail && !disposed) board.update(boardModel());
}

function disposeBoard() {
  boardEpoch++;
  const previous = board;
  board = null;
  previous?.dispose();
  boardDrafts.clear();
  boardSizing = {};
  sizingError = '';
  previewSizing = null;
}

function mountBoard() {
  board = mountCandidateBoard({boardHost: root.querySelector('#narrative-board-host'),
    dialogHost: host.querySelector('#narrative-board-dialog-host')}, boardModel(), {
    onEdit({field, value}) {
      boardDrafts.set(field, value);
      dirty.add(field);
      status('Saving changes…');
      scheduleSave();
      if (field === 'aspect_ratio') void updateRenderSize();
      publishBoard();
    },
    onAction: boardAction,
    beforeReviewLeave: () => !busy,
    onEvent({type, candidateId}) {
      if (type === 'comparison-change') return;
      reviewCandidate = type === 'review-close' ? null : candidateId;
      const current = board;
      queueMicrotask(() => { if (board === current) publishBoard(); });
    },
  });
}

function scheduleSave() {
  if(imageEditor)return;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    if (busy) scheduleSave();
    else void save().catch(error => status(error.message, true));
  }, 700);
}

async function updateRenderSize() {
  const epoch = boardEpoch, ratio = boardRatio();
  const current = () => !disposed && epoch === boardEpoch && ratio === boardRatio();
  try {
    const entries = await Promise.all(['draft', 'final'].map(async mode => [mode,
      await api('/api/image-generation/sizing?' + new URLSearchParams({render_mode: mode, aspect_ratio: ratio}))]));
    if (!current()) return;
    boardSizing = Object.fromEntries(entries);
    previewSizing = boardSizing.draft;
    sizingError = '';
    renderPlacement();
  } catch (error) {
    if (!current()) return;
    boardSizing = {};
    previewSizing = null;
    sizingError = error.message;
  }
  publishBoard();
}

function confirmBoardDeletion(inspection, drafts) {
  const key = drafts ? 'delete-drafts' : 'delete-non-selected';
  const effects = (inspection.protected_effects || []).map(effect => ({...effect,
    preview_url: detail.candidates[effect.candidate_id]?.image ? imageUrl(effect.candidate_id) : ''}));
  return confirmCandidateDeletion(key, detail.title,
    inspection.slots || inspection.candidates.map(item => item.slot), inspection.active_slots || [], effects);
}

async function deleteBoardImages(drafts) {
  const url = base() + (drafts ? '/delete-draft-images' : '/delete-non-selected');
  const epoch = boardEpoch;
  const inspection = await api(url + '/preview', 'POST', {});
  if (disposed || epoch !== boardEpoch) return null;
  const approved = await confirmBoardDeletion(inspection, drafts);
  if (approved === null || disposed || epoch !== boardEpoch) return null;
  return api(url, 'POST', {confirmation_token: inspection.confirmation_token, ...(drafts ? {approved_effects: approved} : {})});
}

async function boardAction(intent) {
  const {key, candidateId, slotKey, expectedOccupant, mode, count} = intent;
  const epoch = boardEpoch;
  const cancelled = {status: 'cancelled'};
  const success = {status: 'success'};
  if (busy || intent.scopeKey !== boardModel().scope.key || intent.revision !== revision) return cancelled;
  const current = () => !disposed && boardEpoch === epoch;
  if (key === 'capture-task') {
    void window.ZetTaskCapture.open();
    return success;
  }
  if (key === 'explain-prompt') {
    window.ZetNarrativeDiagnosticCandidate = '';
    void window.ZetOpenGeneralChat?.('diagnostic');
    return success;
  }
  if (key === 'explain-candidate') {
    window.ZetNarrativeDiagnosticCandidate = candidateId;
    void window.ZetOpenGeneralChat?.('diagnostic');
    return success;
  }
  busy = true;
  revision++;
  const target = root.querySelector('#narrative-target-select');
  target.disabled = true;
  publishBoard();
  try {
    const startsJob = key === 'synthesize' || key.startsWith('render-') || key.startsWith('regen-') || key.startsWith('apply-');
    if (!startsJob) await save();
    if (!current()) return cancelled;
    const slot = Number(slotKey);
    if (slot && (detail.slots[slot - 1] || null) !== expectedOccupant) throw Error('This slot changed. Refresh the board and try again.');
    if (key === 'synthesize') {
      await start('synthesize');
      return {status:'queued', message:'Prompt request accepted. Waiting for the illustrator response.'};
    }
    if (key.startsWith('render-') || key.startsWith('regen-') || key.startsWith('apply-')) {
      const result = await start(key.startsWith('apply-') ? 'generate' : 'render', count || 1, slot, undefined, mode, expectedOccupant);
      return current() ? {...success, message: 'Queued.', reviewCandidateId: slot ? result.slots[slot - 1] : undefined} : cancelled;
    }
    if (key === 'luna-review') {
      const result = await api(base() + '/luna-review', 'POST', {});
      if (!current()) return cancelled;
      detail.luna_review = {...detail.luna_review, ...result};
      return success;
    }
    const candidate = detail.candidates[candidateId];
    if (key === 'edit-text' || (key === 'select' && detail.kind === 'assembly' &&
        (detail.scene_text?.length || candidate.scene_text_final) && !(candidate.locked && !candidate.scene_text_pending))) {
      await window.ZetSceneText.open({base: base(), universe, candidate: candidateId,
        done: async result => { if (current()) mergeTarget(result); }});
      return success;
    }
    const candidateUrl = base() + '/candidates/' + candidateId;
    if (key === 'inventory') {
      const result = await api(candidateUrl + '/inventory', 'POST', {});
      if (!current()) return cancelled;
      window.dispatchEvent(new CustomEvent('zet:open-inventory-image', {detail: {assetId: result.asset.asset_id, universe}}));
      return success;
    }
    let result;
    if (key === 'delete-drafts' || key === 'delete-non-selected') result = await deleteBoardImages(key === 'delete-drafts');
    else if (key === 'reuse' || key === 'crop') result = await api(base() + '/backdrop-source', 'POST', {action: key});
    else result = await api(candidateUrl, 'POST', {action: key, expected_attempt_id:intent.expectedAttempt});
    if (!current() || !result) return cancelled;
    mergeTarget(result);
    if (key === 'upscale' && result.candidates[candidateId]?.error) throw Error(result.candidates[candidateId].error);
    return {...success, message: key === 'cancel' ? 'Render cancelled.' : 'Updated.'};
  } catch (error) {
    if (current()) {
      if (key === 'cancel') await api(base() + '/progress').catch(() => null);
      const next = await api(base()).catch(() => null);
      if (next && current()) mergeTarget(next);
      if (error instanceof TypeError) {
        return window.ZetOperationStatus.unknownOutcome(Boolean(next));
      }
    }
    throw error;
  } finally {
    busy = false;
    if (current()) {
      target.disabled = false;
      updateLive();
    }
  }
}

async function action(callback) {
  if (disposed) return;
  if (busy) return;
  busy = true;
  revision++;
  let actionError = '';
  publishBoard();
  root.querySelectorAll('button:not(.zet-candidate-board button), #narrative-target-select').forEach(control => { control.disabled = true; });
  try { await callback(); } catch (error) { actionError = error.message; status(error.message, true); }
  finally {
    if (disposed) return;
    busy = false; root.querySelectorAll('button:not(.zet-candidate-board button), #narrative-target-select').forEach(control => { control.disabled = control.dataset.timingBlocked==='true'; });
    if (route.story && !route.scene) updateSceneOrderControls();
    if (route.target && detail) updateLive();
    const interviewError = host.querySelector('#narrative-interview-review-error');
    if (interviewError) interviewError.textContent = actionError;
  }
}

function renderStoryScenes(scenes) {
  const grid = root.querySelector('#narrative-story-scenes');
  if (!grid) return;
  grid.innerHTML = scenes.map((scene, index) => {
    const assembly = scene.final_assembly;
    const image = assembly ? `/api/narrative/stories/${route.story}/scenes/${scene.id}/targets/${assembly.target_id}/candidates/${assembly.candidate_id}/finished-image?universe_id=${encodeURIComponent(universe)}` : '';
    return `<article class="narrative-card narrative-scene-card"><h2>${link(scene.title,{story:route.story,scene:scene.id})}</h2>
      ${assembly ? fullscreenImage(image,`Selected final assembly for ${scene.title}`,'narrative-story-thumbnail') : `<span class="narrative-story-thumbnail narrative-story-placeholder" role="img" aria-label="No selected final assembly for ${esc(scene.title)}"></span>`}
      <p>${esc(scene.intent)}</p><div class="narrative-actions"><button type="button" data-move-scene="${scene.id}" data-direction="-1" ${index===0?'disabled':''}>Move earlier</button><button type="button" data-move-scene="${scene.id}" data-direction="1" ${index===scenes.length-1?'disabled':''}>Move later</button></div></article>`;
  }).join('');
}

function updateSceneOrderControls() {
  root.querySelectorAll('[data-move-scene]').forEach(button => {
    const index = detail.scenes.findIndex(scene => scene.id === button.dataset.moveScene);
    const destination = index + Number(button.dataset.direction);
    button.disabled = busy || index < 0 || destination < 0 || destination >= detail.scenes.length;
  });
}

async function navigate(next, push = true) {
  if(imageEditor?.saving)return;
  imageEditor?.cancel();
  await save();
  const url = typeof next === 'string' ? next : href(next);
  if (push) history.pushState({}, '', url);
  await loadPage();
}

async function loadPage() {
  if (disposed) return;
  clearTimeout(pollTimer);
  contextState = 'loading';
  document.body.dataset.narrativeReady = 'false';
  disposeBoard();
  if (root.contains(message)) host.insertBefore(message, root);
  root.replaceChildren();
  sceneDetail = null;
  sceneDirty = new Set();
  contextLabels = {};
  detail = null;
  try {
    await loadPageContent();
    if (disposed) return;
    await onContext?.({...route});
    contextState = 'selected';
    const recorded = new URLSearchParams(location.search).get('task_candidate');
    if (candidateRestorePending && recorded && route.target) {
      candidateRestorePending = false;
      if (detail?.candidates?.[recorded]?.image) {
        await board?.openReview(recorded);
      } else window.ZetTaskCapture.notice(`Recorded candidate "${recorded}" is unavailable. The target is open.`);
    }
  } catch (error) {
    contextState = 'unavailable';
    if (new URLSearchParams(location.search).get('task_context') !== '1') throw error;
    root.innerHTML = '<h1>Narrative selection unavailable</h1><p>Open the parent workspace to choose an available selection.</p>';
    host.querySelector('#narrative-breadcrumb').innerHTML = link('Stories',{})
      + (route.story ? ' / '+link('Story',{story:route.story}) : '')
      + (route.scene ? ' / '+link('Scene',{story:route.story,scene:route.scene}) : '');
    window.ZetTaskCapture.notice('The recorded narrative selection could not be restored. '+error.message);
    status(error.message,true);
    document.body.dataset.narrativeReady = 'true';
  }
}

async function loadPageContent() {
  revisionDispose?.();
  revisionDispose = null;
  interviewImage = '';
  host.querySelector('#narrative-interview-review').close();
  interviewReviewId = null;
  reviewCandidate = null;
  clearTimeout(saveTimer);
  const query = new URLSearchParams(location.search);
  route = {story:query.get('story'), scene:query.get('scene'), target:query.get('target')};
  dirty = new Set(); historySignature = ''; interviewReplies = 0;
  if (query.get('wizard') === 'new') {
    root.innerHTML = `<h1>New storyboard draft</h1><section class="narrative-card"><label>Title<input id="wizard-title" value="Untitled story"></label><label>Brief<textarea id="wizard-brief"></textarea></label><button id="wizard-create" class="primary">Create draft</button></section>`;
    host.querySelector('#narrative-breadcrumb').textContent = 'Story wizard';
    return;
  }
  if (query.get('wizard')) {
    const id=query.get('wizard'); const session=await api(`/api/narrative/story-wizards/${encodeURIComponent(id)}`); const listing=await api('/api/narrative/story-wizards'); const sourceOptions=await api('/api/narrative/story-wizards/sources'); const publication=await api(`/api/narrative/story-wizards/${encodeURIComponent(id)}/publication`);
    root.innerHTML=`<div class="narrative-stories-heading"><h1>Storyboard wizard</h1><div class="narrative-actions"><a href="/?page=narrative&workspace=story&universe_id=${encodeURIComponent(universe)}">Narrative Scenes</a><select id="wizard-resume"><option value="">Resume another draft</option>${listing.map(row=>`<option value="${esc(row.id)}">${esc(row.title||'Untitled story')}</option>`).join('')}</select></div></div><section class="narrative-card"><p>Edit the saved visual draft as version 1 storyboard JSON. Selected study and continuity links remain in this session.</p><label>Study IDs and selected fields (JSON)<textarea id="wizard-studies" rows="4" spellcheck="false">${esc(JSON.stringify(session.sources.studies,null,2))}</textarea></label><label>Source story ID for author-level continuity (includes later scenes and restricted facts)<input id="wizard-source-story" value="${esc(session.sources.story||'')}"></label><label>Draft scene to source scene mappings (JSON)<textarea id="wizard-scene-mappings" rows="3" spellcheck="false">${esc(JSON.stringify(session.sources.scene_mappings,null,2))}</textarea></label><details><summary>Available studies</summary><pre>${esc(JSON.stringify(sourceOptions,null,2))}</pre></details><section class="wizard-publication-review"><h2>Review element references and studies</h2><p>Choose approved Inventory images and study links for each draft element. Unassigned elements stay independent.</p><div id="wizard-publication-visual-review"></div><button type="button" id="wizard-publication-clear">Clear all element links</button><textarea id="wizard-publication-mappings" hidden>${esc(JSON.stringify(publication.reviewed_elements||session.publication_review?.elements||[],null,2))}</textarea></section><button id="wizard-publication-review">Save and validate publication review</button><label>Reviewed story continuity (JSON with participants, scene bindings, and facts keyed by wizard scene keys)<textarea id="wizard-publication-continuity" rows="10" spellcheck="false">${esc(JSON.stringify(publication.continuity||session.publication_review?.continuity||{participants:[],scenes:{},facts:[]},null,2))}</textarea></label><label>Draft direction<textarea id="wizard-direction" rows="3" placeholder="What should the selected proposal improve?"></textarea></label><label>Develop scene<select id="wizard-scene"><option value="">Choose a saved scene</option>${session.scenes.map(row=>`<option value="${esc(row.key)}">${esc(row.title)}</option>`).join('')}</select></label><div class="narrative-actions"><button id="wizard-sequence">Propose scene sequence</button><button id="wizard-develop">Develop selected scene</button></div><label>Storyboard draft<textarea id="wizard-json" rows="28" spellcheck="false">${esc(JSON.stringify({title:session.title,brief:session.brief,scenes:session.scenes},null,2))}</textarea></label><div class="narrative-actions"><button id="wizard-save">Save draft</button><button id="wizard-context">Preview selected context</button><button id="wizard-preview">Validate and preview</button><button id="wizard-publish" class="primary" ${publication.status!=='not_started'?'disabled':''}>Create Narrative story</button><button id="wizard-export" class="primary">Download storyboard</button><span id="wizard-revision" data-revision="${session.revision}">Revision ${session.revision}</span></div>${session.pending?.status==='RUNNING'?'<button id="wizard-cancel">Cancel request</button>':''}${session.pending?.status==='FAILED'?'<button id="wizard-retry">Retry frozen request</button>':''}${session.pending?.status==='REVIEW'?`<section><h2>Proposed changes</h2><pre>${esc(JSON.stringify(session.pending.proposal,null,2))}</pre><button id="wizard-accept">Accept proposal</button><button id="wizard-reject">Reject proposal</button></section>`:''}${session.pending?.status==='FAILED'?`<p role="alert">${esc(session.pending.error||'Request failed.')}</p>`:''}${session.pending?.status==='QUESTIONS'?`<section><h2>Questions</h2><pre>${esc(JSON.stringify(session.pending.questions,null,2))}</pre><label>Your answer<textarea id="wizard-answer"></textarea></label><button id="wizard-answer-submit">Send answer</button></section>`:''}<pre id="wizard-status" role="status">${esc(JSON.stringify(session.pending?.status==='QUESTIONS'?session.pending.questions:session.validation,null,2))}</pre></section>`;
    const publicationUi = await import('/static/story_wizard_publication.js?v=20261211-review-picker');
    publicationUi.mountStoryWizardPublication({root,scenes:session.scenes,studies:sourceOptions.studies||[],api});
    const wizardDraft = root.querySelector('#wizard-json');
    wizardDraft.dataset.savedValue = wizardDraft.value;
    if(publication.status==='complete') root.insertAdjacentHTML('afterbegin',`<section class="narrative-card"><p>Published to Narrative.</p><a href="/?page=narrative&workspace=story&story=${encodeURIComponent(publication.story_id)}&universe_id=${encodeURIComponent(universe)}">Open story</a></section>`);
    else if(publication.status==='reserved'||publication.status==='building'||publication.status==='kept_partial') root.insertAdjacentHTML('afterbegin',`<section class="narrative-card"><h2>Publication ${esc(publication.status)}</h2><p>${publication.story_id?`Story ID: ${esc(publication.story_id)}`:'Publication identity is reserved; its receipt will be recovered on resume.'}</p>${publication.story_id?`<a href="/?page=narrative&workspace=story&story=${encodeURIComponent(publication.story_id)}&universe_id=${encodeURIComponent(universe)}">Open story</a>`:''}${publication.status==='reserved'?'<button id="wizard-publish-resume">Resume publication</button>':publication.status==='building'?'<button id="wizard-publish-resume">Resume publication</button><button id="wizard-publish-keep">Keep partial story and stop publication</button>':''}</section>`);
    host.querySelector('#narrative-breadcrumb').textContent='Story wizard';
    if(session.pending?.status==='RUNNING') pollTimer=setTimeout(()=>{if(!disposed)loadPage().catch(error=>status(error.message,true));},1500);
    return;
  }
  host.querySelector('#narrative-home').href = href({});
  status('Loading…');
  if (!route.story) {
    detail = null;
    const stories = await api('/api/narrative/stories');
    root.innerHTML = `<div class="narrative-stories-heading"><h1>Narrative Scenes</h1><div class="narrative-actions"><a href="/?page=narrative&workspace=story&universe_id=${encodeURIComponent(universe)}&wizard=new">Story wizard</a><button id="storyboard-button">Import storyboard</button><button id="new-story-button" class="primary">New Story</button></div></div>
      <div class="narrative-grid">${stories.map(story => `<article class="narrative-card"><h2>${link(story.title, {story:story.id})}</h2><p>${esc(story.brief)}</p>
      <div class="narrative-story-scenes" data-fullscreen-set>${story.scenes.map(scene => {
          const assembly = scene.final_assembly;
          const image = assembly ? `/api/narrative/stories/${story.id}/scenes/${scene.id}/targets/${assembly.target_id}/candidates/${assembly.candidate_id}/finished-image?universe_id=${encodeURIComponent(universe)}` : '';
          return `<div class="narrative-story-scene">
            ${assembly ? fullscreenImage(image,`Selected final assembly for ${scene.title}`,'narrative-story-thumbnail') : `<span class="narrative-story-thumbnail narrative-story-placeholder" role="img" aria-label="No selected final assembly for ${esc(scene.title)}"></span>`}
            ${link(scene.title,{story:story.id,scene:scene.id})}</div>`;
        }).join('')}</div></article>`).join('')}</div>`;
    host.querySelector('#narrative-breadcrumb').textContent = 'Stories';
  } else if (!route.scene) {
    detail = await api(base());
    contextLabels.story = detail.title;
    root.innerHTML = `<h1>${esc(detail.title)}</h1><section class="narrative-card">${label('title',detail.title,false)}${label('brief',detail.brief)}<button type="button" id="scene-text-story-style">Scene text style</button>
      <div class="narrative-actions"><button data-action="save">Save story</button><button class="danger" data-action="delete">Delete story</button></div></section>
      <section class="narrative-card"><h2>Story animation</h2><p>Create an animation from locked final assemblies, with an optional soundtrack. Camera motion and confirmed text visibility can be edited per shot.</p><button type="button" id="open-story-animation">Open Animation workspace</button><div id="story-animation-workspace" hidden></div></section>
      <section class="narrative-card" id="story-continuity"><h2>Story continuity</h2><p>Record participants, scene bindings and anchored facts as version 1 JSON. Facts are scoped when Ask and Narrative assistance use them.</p><label>Continuity record<textarea id="continuity-json" rows="18" spellcheck="false"></textarea></label><label>Review continuity through scene<select id="continuity-scene">${detail.scenes.map(scene=>`<option value="${esc(scene.id)}">${esc(scene.title)}</option>`).join('')}</select></label><div class="narrative-actions"><button type="button" id="save-continuity">Save continuity</button><button type="button" id="review-continuity">Acknowledge review</button><button type="button" id="preview-continuity">Preview story context</button></div><pre id="continuity-status" role="status"></pre></section>
      <section class="narrative-card"><h2>New scene</h2><form id="new-narrative-scene" class="narrative-inline"><input aria-label="Scene title" name="title" required placeholder="Scene title"><button class="primary">Create scene</button></form>
      <details id="scene-copy"><summary>Copy scene</summary><form id="copy-narrative-scene">
        <label>Source story<select name="source_story_id" aria-label="Copy source story" required></select></label>
        <label>Source scene<select name="source_scene_id" aria-label="Copy source scene" required></select></label>
        <label>Scene title<input name="title" aria-label="Copied scene title" required></label>
        <p>Copies the setup and image references. Rendered images and final assembly are left empty.</p>
        <button class="primary" disabled>Copy scene</button><p role="status" id="scene-copy-status"></p>
      </form></details></section>
      <div class="narrative-grid" id="narrative-story-scenes" data-fullscreen-set></div>
      <div id="narrative-revision-root"></div>`;
    renderStoryScenes(detail.scenes);
    let continuityWorkspace = null;
    let continuityDirty = false;
    const continuityEditor = host.querySelector('#continuity-json'), continuityStatus = host.querySelector('#continuity-status');
    continuityEditor.value = JSON.stringify({version:1,participants:[],scenes:{},facts:[],reviews:{}}, null, 2);
    continuityEditor.addEventListener('input', () => { continuityDirty = true; });
    revisionDispose = mountNarrativeRevision(host, route.story, detail, api, async () => {
      const hasDrafts = dirty.size > 0 || sceneDirty.size > 0 || continuityDirty;
      if (hasDrafts && !window.confirm('Save the current story and continuity edits before capturing or applying this revision? Choose Cancel to stop and save the edits first.')) {
        throw new Error('Revision capture cancelled. Save or discard the current edits first.');
      }
      if (dirty.size || sceneDirty.size) await save();
      if (continuityDirty) {
        let continuity;
        try { continuity = JSON.parse(continuityEditor.value); } catch { throw new Error('Continuity must be valid JSON before revision capture.'); }
        continuityWorkspace ||= await api(`/api/narrative/stories/${route.story}/continuity`);
        continuityWorkspace = await api(`/api/narrative/stories/${route.story}/continuity`, 'PUT', {revision:continuityWorkspace.revision, continuity});
        continuityEditor.value = JSON.stringify(continuityWorkspace.continuity, null, 2);
        continuityDirty = false;
      }
    });
    host.querySelector('#save-continuity').addEventListener('click', () => action(async () => {
      let continuity;
      try { continuity = JSON.parse(continuityEditor.value); } catch { throw new Error('Continuity must be valid JSON.'); }
      continuityWorkspace ||= await api(`/api/narrative/stories/${route.story}/continuity`);
      continuityWorkspace = await api(`/api/narrative/stories/${route.story}/continuity`, 'PUT', {revision:continuityWorkspace.revision, continuity});
      continuityEditor.value = JSON.stringify(continuityWorkspace.continuity, null, 2);
      continuityDirty = false;
      continuityStatus.textContent = 'Continuity saved.';
    }));
    host.querySelector('#preview-continuity').addEventListener('click', () => action(async () => {
      continuityWorkspace ||= await api(`/api/narrative/stories/${route.story}/continuity`);
      const preview = await api(`/api/narrative/stories/${route.story}/continuity/preview`, 'POST', {purpose:'story_discussion'});
      continuityStatus.textContent = JSON.stringify(preview.context, null, 2);
    }));
    host.querySelector('#review-continuity').addEventListener('click', () => action(async () => {
      continuityWorkspace ||= await api(`/api/narrative/stories/${route.story}/continuity`);
      continuityWorkspace = await api(`/api/narrative/stories/${route.story}/continuity/${host.querySelector('#continuity-scene').value}/review`, 'POST', {revision:continuityWorkspace.revision});
      continuityEditor.value = JSON.stringify(continuityWorkspace.continuity, null, 2);
      continuityDirty = false;
      continuityStatus.textContent = 'Scene continuity review acknowledged.';
    }));
    const copyBox = host.querySelector('#scene-copy'), copyForm = host.querySelector('#copy-narrative-scene');
    const storyChoice = copyForm.elements.source_story_id, sceneChoice = copyForm.elements.source_scene_id;
    const copyTitle = copyForm.elements.title, copyStatus = host.querySelector('#scene-copy-status');
    let copyStories = null, suggestedTitle = '';
    const chooseCopyScene = () => {
      const source = copyStories?.find(s => s.id === storyChoice.value)?.scenes.find(s => s.id === sceneChoice.value);
      if (!copyTitle.value || copyTitle.value === suggestedTitle) copyTitle.value = source ? `Copy of ${source.title}` : '';
      suggestedTitle = source ? `Copy of ${source.title}` : '';
      copyForm.querySelector('button').disabled = !source;
    };
    const chooseCopyStory = () => {
      const scenes = copyStories?.find(s => s.id === storyChoice.value)?.scenes || [];
      sceneChoice.innerHTML = '<option value="">Choose a scene</option>' + scenes.map(s => `<option value="${esc(s.id)}">${esc(s.title)}</option>`).join('');
      copyStatus.textContent = scenes.length ? '' : 'This story has no scenes. Choose another story.';
      chooseCopyScene();
    };
    listen(storyChoice, 'change', chooseCopyStory);
    listen(sceneChoice, 'change', chooseCopyScene);
    listen(copyBox, 'toggle', async () => {
      if (!copyBox.open || copyStories) return;
      copyStatus.textContent = 'Loading source scenes…';
      try {
        copyStories = await api('/api/narrative/stories');
        if (!copyBox.isConnected) return;
        storyChoice.innerHTML = copyStories.map(s => `<option value="${esc(s.id)}">${esc(s.title)}</option>`).join('');
        storyChoice.value = route.story;
        chooseCopyStory();
      } catch (error) { copyStatus.textContent = error.message + ' Close and reopen to retry.'; }
    });
    host.querySelector('#scene-text-story-style')?.addEventListener('click',()=>window.ZetSceneText.style({universe,story:route.story}));
    host.querySelector('#open-story-animation')?.addEventListener('click', () => action(async () => {
      const panel=host.querySelector('#story-animation-workspace'); panel.hidden=false;
      const [animations,sources]=await Promise.all([api(`${base()}/animations`),api(`/api/narrative/stories/${route.story}/animation-sources`)]);
      const requestedAnimation=params.get('animation');
      if(requestedAnimation&&!animations.some(item=>item.id===requestedAnimation))throw Error('The requested animation is unavailable.');
      const animation=animations.find(item=>item.id===requestedAnimation)||animations[0]||await api(`${base()}/animations`,'POST',{name:'New animation',aspect_ratio:'16:9'});
      let doc=await api(`${base()}/animations/${animation.id}`); let shots=doc.spec.shots, transitions=doc.spec.transitions;
      const timing = (keys,duration) => {
        if (!keys?.length) return {start:0,end:100*(duration-Math.min(300,Math.floor(duration/2)))/duration};
        const rise=keys.findIndex((k,i)=>i && k.opacity>keys[i-1].opacity);
        const fall=keys.findIndex((k,i)=>i && k.opacity<keys[i-1].opacity);
        return {start:rise>0?100*keys[rise-1].time_ms/duration:0,end:fall>0?100*keys[fall-1].time_ms/duration:100};
      };
      const textKeys=(start,end,duration)=>{
        const a=Math.round(duration*start/100), b=Math.round(duration*end/100);
        const fadeIn=Math.min(300,Math.max(0,b-a)), fadeOut=Math.min(300,duration-b);
        const points=[[0,0],[a,0],[a+fadeIn,1],[b,1]];
        if(fadeOut>0) points.push([b+fadeOut,0]);
        const result=[]; for(const [time_ms,opacity] of points){if(result.length && result.at(-1).time_ms===time_ms) result.at(-1).opacity=opacity;else result.push({time_ms,opacity});} return result;
      };
      const simpleCamera=shot=>{
        const keys=shot.camera||[];
        if(shot.camera_mode!=='target') return keys.length<=1 && (!keys.length || (keys[0].x===.5 && keys[0].y===.5));
        return keys.length===2 && keys[0].time_ms===0 && keys[1].time_ms===shot.duration_ms && keys[0].x===keys[1].x && keys[0].y===keys[1].y && keys.every(k=>(!k.easing || k.easing==='linear') && Object.keys(k).every(n=>['time_ms','x','y','zoom','easing'].includes(n)));
      };
      const collectShot=(shot,i)=>{
        shot.text ||= {};
        const cameraIsSimple=simpleCamera(shot);
        const field=name=>panel.querySelector(`[data-${name}="${i}"]`);
        const duration=field('shot-duration');
        const oldDuration=shot.duration_ms;
        const simpleText=new Set(Object.entries(shot.text).filter(([,keys])=>{const t=timing(keys,oldDuration);return JSON.stringify(keys)===JSON.stringify(textKeys(t.start,t.end,oldDuration));}).map(([id])=>id));
        shot.duration_ms=Math.max(1,Math.min(Number.MAX_SAFE_INTEGER,Math.round(Number(duration.value)||1))); duration.value=shot.duration_ms;
        if(oldDuration!==shot.duration_ms){const scale=shot.duration_ms/oldDuration; const retime=keys=>{const result=[];for(const key of keys||[]){const k={...key,time_ms:Math.min(shot.duration_ms,Math.round(key.time_ms*scale))};if(result.length && result.at(-1).time_ms===k.time_ms)result[result.length-1]=k;else result.push(k);}return result;};shot.camera=retime(shot.camera);for(const id of Object.keys(shot.text))shot.text[id]=retime(shot.text[id]);}
        const start=field('zoom-start'), end=field('zoom-end');
        if(start.dataset.dirty==='true' || end.dataset.dirty==='true' || (shot.camera_mode==='target' && cameraIsSimple)){
          const a=Number(start.value), b=Number(end.value);
          if(!start.value || !end.value || !Number.isFinite(a) || !Number.isFinite(b) || a<1 || b<1) throw Error('Zoom values must be at least 1×.');
          const point=shot.camera?.[0] || {x:.5,y:.5};
          shot.camera_mode='target'; shot.camera=[{time_ms:0,x:point.x,y:point.y,zoom:a},{time_ms:shot.duration_ms,x:point.x,y:point.y,zoom:b}];
        }
        panel.querySelectorAll(`[data-text-row="${i}"]`).forEach(row=>{
          const textId=row.dataset.textId, a=row.querySelector('[data-text-start]'), b=row.querySelector('[data-text-end]');
          if(row.dataset.dirty==='true' || !shot.text[textId]?.length || (oldDuration!==shot.duration_ms && simpleText.has(textId))) shot.text[textId]=textKeys(Number(a.value),Number(b.value),shot.duration_ms);
        });
      };
      const collect=()=>{
        if(doc.spec.audio)doc.spec.audio.volume=Number(panel.querySelector('#animation-volume').value);
        shots.forEach(collectShot);
        panel.querySelectorAll('[data-lyric-anchor]').forEach(input=>{
          const transition=transitions[Number(input.dataset.lyricAnchor)];
          delete transition.lyric_line_id;delete transition.lyric_end_line_id;
          if(input.value){const [field,id]=JSON.parse(input.value);transition[field]=id;}
        });
        transitions.forEach((tr,i)=>{tr.type=panel.querySelector(`[data-transition="${i}"]:checked`).value;const value=panel.querySelector(`[data-transition-duration="${i}"]`).value;if(value==='' || !Number.isInteger(Number(value)) || Number(value)<0) throw Error('Transition time must be a nonnegative whole number.');tr.duration_ms=Number(value);});
      };
      const save=async()=>{
        collect();
        doc=await api(`${base()}/animations/${animation.id}`,'PUT',{revision:doc.revision,spec:{...doc.spec,shots,transitions}});
        shots=doc.spec.shots; transitions=doc.spec.transitions;
        render();
      };
      const exportUrl=`/api/narrative/stories/${route.story}/animations/${animation.id}/html?universe_id=${encodeURIComponent(universe)}`;
      const card=(s,i)=>{
        const asset=doc.assets[s.source_id]||{}, keys=s.camera||[], first=keys[0]||{x:.5,y:.5,zoom:1}, last=keys.at(-1)||first;
        const customCamera=!simpleCamera(s);
        const layers=Object.values(asset.text_data_urls||{}).map(url=>`<img src="${esc(url)}" alt="">`).join('');
        const rows=(asset.text_entries||[]).map(e=>{
          const t=timing(s.text?.[e.id],s.duration_ms), style=asset.text_style||{};
          const markup=esc(e.text).replace(/&lt;(\/?(?:b|i|strong|em))&gt;/gi,'<$1>').replace(/&lt;br\s*\/?&gt;/gi,'<br>');
          const color=v=>/^#[0-9a-f]{6}$/i.test(v||'')?v:null;
          const background=color(style.background_color), opacity=Math.max(0,Math.min(1,Number(style.opacity??1)));
          const rgba=background?`rgba(${parseInt(background.slice(1,3),16)},${parseInt(background.slice(3,5),16)},${parseInt(background.slice(5,7),16)},${opacity})`:'';
          const appearance=[style.font_family?`font-family:${esc(style.font_family)}`:'',color(style.text_color)?`color:${color(style.text_color)}`:'',rgba?`background:${rgba}`:'',color(style.outline_color)?`border:${Math.max(0,Math.min(20,Number(style.outline_width)||0))}px solid ${color(style.outline_color)}`:'',style.shape==='ellipse'?'border-radius:50%':style.shape==='rectangle'?'border-radius:0':''].filter(Boolean).join(';');
          return `<div class="animation-text-row" data-text-row="${i}" data-text-id="${esc(e.id)}"><span style="${appearance}">${markup}</span><div class="animation-text-times"><div class="animation-timeline-labels"><span>Fade in <output data-in-value>${Math.round(t.start)}%</output></span><span>Fade out <output data-out-value>${Math.round(t.end)}%</output></span></div><div class="animation-timeline"><svg viewBox="0 0 100 30" preserveAspectRatio="none" aria-hidden="true"><polyline data-envelope points="0,28 ${t.start},28 ${Math.min(t.end,t.start+30000/s.duration_ms)},2 ${t.end},2 ${t.end < 100 ? `${Math.min(100,t.end+30000/s.duration_ms)},28 100,28` : '100,2'}" /></svg><input aria-label="Fade in start" data-text-start type="range" min="0" max="100" step="0.1" value="${t.start}"><input aria-label="Fade out start" data-text-end type="range" min="0" max="100" step="0.1" value="${t.end}"></div><div class="animation-timeline-labels"><small>0%</small><small>100%</small></div></div></div>`;

        }).join('');
        return `<li class="animation-shot"><div><div class="animation-thumb"><img src="${esc(asset.artwork_data_url||'')}" alt="Locked image for ${esc(asset.title||'scene')}">${layers}</div><div class="animation-shot-actions"><div><button type="button" data-refresh-shot="${i}">Refresh</button><button type="button" data-replace-shot="${i}">Replace</button><button type="button" data-remove-shot="${i}">Remove</button></div><div><button type="button" data-move-shot="${i}" data-direction="-1" ${i===0?'disabled':''}>Move up</button><button type="button" data-move-shot="${i}" data-direction="1" ${i===shots.length-1?'disabled':''}>Move down</button><button type="button" data-insert-shot="${i}">Add Scene After</button></div></div></div><div class="animation-shot-body"><h4>${esc(asset.title||s.source_id)}</h4><div class="animation-controls"><label>Scene duration (ms)<input data-shot-duration="${i}" type="number" min="1" step="500" value="${s.duration_ms}" ${doc.spec.timing?.mode==='transition_sync'?'readonly':''}></label></div><div class="animation-controls animation-zoom-controls"><label>Start zoom (×)<input data-zoom-start="${i}" type="number" min="1" step=".1" value="${first.zoom}"></label><label>End zoom (×)<input data-zoom-end="${i}" type="number" min="1" step=".1" value="${last.zoom}"></label><button type="button" data-pick-target="${i}">Zoom target</button></div>${customCamera?'<p>Custom camera motion is preserved until zoom or target is changed.</p>':''}${rows}</div><div class="animation-scene-preview" data-scene-preview="${i}"><iframe title="Start and end crops for ${esc(asset.title||'scene')}" sandbox="allow-scripts"></iframe><p role="status"></p></div></li>`;
      };
      window.addEventListener('message',event=>{const frame=Array.from(panel.querySelectorAll('iframe')).find(frame=>event.source===frame.contentWindow);if(frame && event.data?.type==='zet-animation-preview-height' && Number.isFinite(event.data.height)) frame.style.height=Math.max(1,event.data.height)+'px';},{signal:events.signal});
      const anchorControl=i=>{
        if(doc.spec.timing?.mode!=='transition_sync'||i===0||i===shots.length)return '';
        const marks=(doc.spec.lyrics?.verses||[]).flatMap((v,vi)=>[
          ...v.lines.map((line,li)=>({...line,key:JSON.stringify(['lyric_line_id',line.id]),label:`Verse ${vi+1}, line ${li+1}`})),
          {key:JSON.stringify(['lyric_end_line_id',v.lines.at(-1)?.id]),start_ms:v.end_ms,text:'<end verse>',label:`Verse ${vi+1}`}
        ]).filter(line=>Number.isInteger(line.start_ms));
        const field='lyric_end_line_id' in transitions[i]?'lyric_end_line_id':'lyric_line_id';
        const key=transitions[i][field]?JSON.stringify([field,transitions[i][field]]):'',mark=marks.find(line=>line.key===key);
        return `<label>Lyric marker<select data-lyric-anchor="${i}"><option value="${esc(mark?'':key)}">${key&&!mark?'Missing marker - choose another':'Choose a marked lyric marker'}</option>${marks.map(line=>`<option value="${esc(line.key)}" ${line.key===key?'selected':''}>${esc(line.label)} / ${(line.start_ms/1000).toFixed(3)} s / ${esc(line.text)}</option>`).join('')}</select></label>${mark?`<p>Transition: ${((mark.start_ms-transitions[i].duration_ms)/1000).toFixed(3)} s to ${(mark.start_ms/1000).toFixed(3)} s (complete)</p>`:''}${(doc.timing_errors||[]).filter(e=>e.boundary===i).map(e=>`<p role="alert" class="error">${esc(e.message)}</p>`).join('')}`;
      };
      const transitionRow=(tr,i)=>`<li class="animation-transition"><strong>${i===0?'Opening':i===shots.length?'Closing':'Between scenes'}</strong><fieldset class="animation-transition-options"><legend>Transition</legend>${[['cut','Cut'],...(i>0&&i<shots.length?[['dissolve','Dissolve']]:[]),['fade-through-black','Fade through black'],['fade-through-white','Fade through white']].map(([v,label])=>`<label><input type="radio" name="animation-transition-${i}" data-transition="${i}" value="${v}" ${tr.type===v?'checked':''}>${label}</label>`).join('')}</fieldset><label>Time (ms)<input type="number" min="0" step="50" data-transition-duration="${i}" value="${tr.duration_ms}"></label>${anchorControl(i)}</li>`;
      let audioProbe=null;
      const stopAudioProbe=()=>{if(!audioProbe)return;audioProbe.onloadedmetadata=null;audioProbe.onerror=null;if(audioProbe.src.startsWith('blob:'))URL.revokeObjectURL(audioProbe.src);audioProbe.pause();audioProbe.removeAttribute('src');audioProbe.load();audioProbe=null;};
      events.signal.addEventListener('abort',stopAudioProbe,{once:true});
      const render=()=>{panel.innerHTML=`<h3>${esc(doc.spec.name)}</h3><fieldset><legend>Soundtrack</legend><p>${esc(doc.audio_assets?.[doc.spec.audio?.asset_id]?.name||'No soundtrack')}</p><input id="animation-audio" type="file" accept=".mp3,.wav,.flac,audio/mpeg,audio/wav,audio/flac" aria-label="Soundtrack file"><button id="attach-audio" type="button">Upload / replace soundtrack</button>${doc.spec.audio?'<button id="detach-audio" type="button">Remove soundtrack</button><label>Volume<input id="animation-volume" type="range" min="0" max="1" step="0.01" value="'+doc.spec.audio.volume+'"></label>':''}<p id="audio-duration">Audio starts at zero. FLAC recommended. MP3 and PCM WAV also supported, up to 50 MiB.</p></fieldset><button type="button" id="edit-animation-lyrics">Lyrics</button><p>Locked sources only. Scene text moves and scales with the artwork.</p><div>${sources.map(s=>`<button type="button" data-bind-source="${esc(s.id)}">Add ${esc(s.title)} · ${s.render_mode === 'final' ? 'Final' : 'Draft'}${s.lettered?" (lettered)":""}</button>`).join(" ")}</div><fieldset><legend>Animation timing</legend><label>Timing mode<select id="animation-timing-mode"><option value="duration" ${doc.spec.timing?.mode!=='transition_sync'?'selected':''}>Duration</option><option value="transition_sync" ${doc.spec.timing?.mode==='transition_sync'?'selected':''}>Transition sync</option></select></label><p data-timing-status role="status">${doc.timing_errors?.length?'Sync needs repair. Save is available; repair flagged transitions or switch to duration before preview/export.':''}</p></fieldset><ol class="animation-shots">${shots.length?transitionRow(transitions[0],0)+shots.map((s,i)=>card(s,i)+transitionRow(transitions[i+1],i+1)).join(''):''}</ol><div class="narrative-actions"><button id="save-animation">Save</button><button id="preview-animation">Preview</button><a id="export-animation" href="${exportUrl}">Download HTML</a><button id="export-video" type="button">Export MP4 now</button><button id="schedule-video" type="button">Export MP4 in downtime</button><button id="cancel-scheduled-video" type="button" hidden>Cancel scheduled export</button><p>Downtime exports use the latest saved version when processing begins.</p><a id="download-video" hidden>Download MP4</a><p id="video-export-status" role="status"></p><button id="cancel-video" type="button" hidden>Cancel export</button></div><iframe id="animation-full-preview" title="Animation preview" sandbox="allow-scripts" style="width:100%;height:600px;border:0" scrolling="no"></iframe>`;
        stopAudioProbe();
        const soundtrackUrl=doc.spec.audio?`${base()}/animations/${animation.id}/soundtrack?universe_id=${encodeURIComponent(universe)}&asset_id=${encodeURIComponent(doc.spec.audio.asset_id)}`:'';
        if(doc.audio_cleanup_warning){const warning=document.createElement('p');warning.setAttribute('role','status');warning.textContent=doc.audio_cleanup_warning;panel.querySelector('fieldset').append(warning);}
        const updateCrops=async(card)=>{
          const box=card.querySelector('[data-scene-preview]'),index=Number(box.dataset.scenePreview),status=box.querySelector('[role=status]');
          const generation=(box.previewGeneration||0)+1;box.previewGeneration=generation;
          const shot=structuredClone(shots[index]);
          try{
            collectShot(shot,index);status.textContent='Loading crops...';
            const response=await fetch(`${base()}/animations/${animation.id}/shots/${encodeURIComponent(shot.id)}/preview`,{method:'POST',headers:{'Content-Type':'application/json','x-zet-universe':universe},body:JSON.stringify({revision:doc.revision,shot,mode:'endpoints'}),signal:events.signal});
            if(!response.ok)throw Error((await response.json()).detail||'Crop preview failed.');
            const html=await response.text();if(generation!==box.previewGeneration||!box.isConnected)return;
            const frame=box.querySelector('iframe');frame.srcdoc=html;status.textContent='';
          }catch(error){if(generation===box.previewGeneration&&box.isConnected)status.textContent=error.message;}
        };
        panel.querySelectorAll('.animation-shot').forEach(card=>{
          let timer;card.addEventListener('input',event=>{if(!event.target.matches('[data-zoom-start],[data-zoom-end],[data-shot-duration]'))return;const box=card.querySelector('[data-scene-preview]');box.previewGeneration=(box.previewGeneration||0)+1;clearTimeout(timer);timer=setTimeout(()=>{if(card.isConnected)void updateCrops(card);},200);});
          void updateCrops(card);
        });
        panel.querySelector('#animation-timing-mode').onchange=event=>action(async()=>{
          const input=event.target,mode=input.value;
          input.value=doc.spec.timing?.mode||'duration';collect();
          try{doc=await api(`${base()}/animations/${animation.id}/timing-mode`,'POST',{revision:doc.revision,spec:{...doc.spec,shots,transitions},mode});}catch(error){panel.querySelector('[data-timing-status]').textContent=error.message;throw error;}
          shots=doc.spec.shots;transitions=doc.spec.transitions;render();
          if(mode==='duration')panel.querySelector('[data-timing-status]').textContent='Current usable timing retained as editable durations.';
        });
        panel.querySelectorAll('[data-lyric-anchor]').forEach(input=>input.onchange=()=>{panel.querySelector('[data-timing-status]').textContent='Save to resolve the new marker timing.';});
        if(doc.timing_errors?.length){for(const id of ['#preview-animation','#export-video','#schedule-video']){panel.querySelector(id).disabled=true;panel.querySelector(id).dataset.timingBlocked='true';}panel.querySelector('#export-animation').setAttribute('aria-disabled','true');}
        panel.querySelectorAll('[data-transition]').forEach(input=>input.addEventListener('change',()=>{const duration=panel.querySelector(`[data-transition-duration="${input.dataset.transition}"]`);if(input.value!=='cut' && Number(duration.value)===0) duration.value=1000;}));
        panel.querySelectorAll('[data-zoom-start],[data-zoom-end]').forEach(input=>input.addEventListener('input',()=>{input.dataset.dirty='true';}));
        panel.querySelectorAll('[data-text-row] input[type=range]').forEach(input=>input.addEventListener('input',()=>{const row=input.closest('[data-text-row]'),a=row.querySelector('[data-text-start]'),b=row.querySelector('[data-text-end]');if(Number(a.value)>Number(b.value)){if(input===a)b.value=a.value;else a.value=b.value;}row.dataset.dirty='true';row.querySelector('[data-in-value]').textContent=Math.round(Number(a.value))+'%';row.querySelector('[data-out-value]').textContent=Math.round(Number(b.value))+'%';const duration=Math.max(1,Number(panel.querySelector(`[data-shot-duration="${row.dataset.textRow}"]`).value)||1),start=Number(a.value),end=Number(b.value),fade=30000/duration;row.querySelector('[data-envelope]').setAttribute('points',`0,28 ${start},28 ${Math.min(end,start+fade)},2 ${end},2 ${end < 100 ? `${Math.min(100,end+fade)},28 100,28` : '100,2'}`);}));
        panel.querySelectorAll('[data-pick-target]').forEach(button=>button.onclick=()=>action(async()=>{
          collect();
          const index=Number(button.dataset.pickTarget), shot=shots[index], asset=doc.assets[shot.source_id];
          let point={x:shot.camera?.[0]?.x??.5,y:shot.camera?.[0]?.y??.5};
          const dialog=document.createElement('dialog'); dialog.className='animation-target-dialog';
          dialog.innerHTML=`<h3>Choose zoom target</h3><p>Click or use arrow keys on the image, or enter its position.</p><div class="animation-target-image" tabindex="0" role="application" aria-label="Zoom target; use arrow keys to move the marker"><img src="${esc(asset.artwork_data_url)}" alt="Scene artwork"><span class="animation-target-marker" aria-hidden="true"></span></div><fieldset class="animation-target-coordinates"><legend>Target position (%)</legend><label>Across <input data-target-x type="number" min="0" max="100" step="0.5" value="${Math.round(point.x*1000)/10}"></label><label>Down <input data-target-y type="number" min="0" max="100" step="0.5" value="${Math.round(point.y*1000)/10}"></label></fieldset><div class="narrative-actions"><button type="button" class="primary" data-target-save>Save target</button><button type="button" data-target-cancel>Cancel</button></div><p role="status" class="error"></p>`;
          panel.append(dialog);
          const image=dialog.querySelector('.animation-target-image'), marker=dialog.querySelector('.animation-target-marker');
          const update=()=>{marker.style.left=`${point.x*100}%`;marker.style.top=`${point.y*100}%`;dialog.querySelector('[data-target-x]').value=String(Math.round(point.x*1000)/10);dialog.querySelector('[data-target-y]').value=String(Math.round(point.y*1000)/10);image.setAttribute('aria-label',`Zoom target at ${Math.round(point.x*100)}% across and ${Math.round(point.y*100)}% down; use arrow keys to move`);};
          dialog.querySelectorAll('[data-target-x],[data-target-y]').forEach(input=>input.addEventListener('change',()=>{const x=Number(dialog.querySelector('[data-target-x]').value),y=Number(dialog.querySelector('[data-target-y]').value);if(Number.isFinite(x)&&Number.isFinite(y)&&x>=0&&x<=100&&y>=0&&y<=100){point={x:x/100,y:y/100};update();}}));
          image.addEventListener('pointerdown',event=>{const rect=image.getBoundingClientRect();point={x:Math.max(0,Math.min(1,(event.clientX-rect.left)/rect.width)),y:Math.max(0,Math.min(1,(event.clientY-rect.top)/rect.height))};update();});
          image.addEventListener('keydown',event=>{const step=event.shiftKey?.1:.01; if(event.key==='ArrowLeft')point.x=Math.max(0,point.x-step);else if(event.key==='ArrowRight')point.x=Math.min(1,point.x+step);else if(event.key==='ArrowUp')point.y=Math.max(0,point.y-step);else if(event.key==='ArrowDown')point.y=Math.min(1,point.y+step);else return;event.preventDefault();update();});
          dialog.addEventListener('close',()=>{dialog.remove();if(button.isConnected)button.focus();});
          dialog.querySelector('[data-target-cancel]').onclick=()=>dialog.close();
          dialog.querySelector('[data-target-save]').onclick=async()=>{
            const oldCamera=shot.camera, oldMode=shot.camera_mode;
            try{
              const start=Number(panel.querySelector(`[data-zoom-start="${index}"]`).value),end=Number(panel.querySelector(`[data-zoom-end="${index}"]`).value);
              shot.camera_mode='target';shot.camera=[{time_ms:0,...point,zoom:start},{time_ms:shot.duration_ms,...point,zoom:end}];
              await save();
              panel.querySelector(`[data-pick-target="${index}"]`)?.focus();
            }catch(error){shot.camera=oldCamera;shot.camera_mode=oldMode;dialog.querySelector('[role="status"]').textContent=error.message;}
          };
          update(); dialog.showModal(); image.focus();
        }));
        panel.querySelector('#edit-animation-lyrics').onclick=()=>{
          collect();panel.querySelector('#animation-full-preview').removeAttribute('src');
          editAnimationLyrics({track:doc.spec.lyrics,audioId:doc.spec.audio?.asset_id||'',audioUrl:soundtrackUrl,duration:visualDuration(),signal:events.signal,apply:async lyrics=>{
            const previous=doc.spec;doc.spec={...previous,version:Math.max(4,previous.version),lyrics};
            try{await save();}catch(e){doc.spec=previous;throw e;}
          }});
        };
        const visualDuration=()=>shots.reduce((sum,s)=>sum+s.duration_ms,0)+transitions.reduce((sum,tr,i)=>sum+(i===0||i===transitions.length-1||tr.type==='cut'?tr.duration_ms:-tr.duration_ms),0);
        const showDuration=(seconds)=>{const output=panel.querySelector('#audio-duration');if(!output||disposed)return;output.textContent=`Audio: ${Math.round(seconds*1000)} ms; animation: ${visualDuration()} ms; difference: ${Math.round(seconds*1000)-visualDuration()} ms. ${doc.spec.timing?.mode==='transition_sync'?'Black follows the final transition through the full soundtrack, plus a 500 ms safety margin.':'Longer audio stops at the animation endpoint; shorter audio leaves a silent tail.'}`;};
        const probeAudio=url=>{stopAudioProbe();const probe=audioProbe=new Audio(url);probe.onloadedmetadata=()=>{showDuration(probe.duration);stopAudioProbe();};probe.onerror=()=>{const output=panel.querySelector('#audio-duration');if(output&&!disposed)output.textContent='This file could not be decoded.';stopAudioProbe();};};
        panel.querySelector('#animation-audio').onchange=event=>{const file=event.target.files[0];if(file)probeAudio(URL.createObjectURL(file));};
        if(soundtrackUrl)probeAudio(soundtrackUrl);
        panel.querySelector('#attach-audio').onclick=()=>action(async()=>{
          const file=panel.querySelector('#animation-audio').files[0];if(!file)throw Error('Choose a FLAC (recommended), MP3 or PCM WAV file.');
          if(file.size>50*1024*1024)throw Error('Soundtrack exceeds 50 MiB.');
          await save();
          const response=await fetch(`${base()}/animations/${animation.id}/soundtrack?universe_id=${encodeURIComponent(universe)}&revision=${doc.revision}&filename=${encodeURIComponent(file.name)}`,{method:'POST',body:file,signal:events.signal});
          if(!response.ok)throw Error((await response.json()).detail||'Soundtrack upload failed.');
          doc=await response.json();shots=doc.spec.shots;transitions=doc.spec.transitions;render();
        });
        panel.querySelector('#detach-audio')?.addEventListener('click',()=>action(async()=>{await save();doc=await api(`${base()}/animations/${animation.id}/soundtrack?revision=${doc.revision}`,'DELETE');shots=doc.spec.shots;transitions=doc.spec.transitions;render();}));
        const addSource=async(sourceId,index)=>{
          collect();
          const result=await api(`${base()}/animations/${animation.id}/sources`,'POST',{source_id:sourceId,revision:doc.revision,spec:{...doc.spec,shots,transitions},insert_index:index});
          doc=result;shots=doc.spec.shots;transitions=doc.spec.transitions;
          render();
        };
        panel.querySelectorAll('[data-bind-source]').forEach(b=>b.onclick=()=>action(()=>addSource(b.dataset.bindSource,shots.length)));
        panel.querySelectorAll('[data-insert-shot]').forEach(button=>button.onclick=()=>{
          const index=Number(button.dataset.insertShot)+1,dialog=document.createElement('dialog');dialog.className='animation-target-dialog';
          dialog.innerHTML=`<h3>Add Scene After</h3>${sources.length?`<label>Scene<select>${sources.map(source=>`<option value="${esc(source.id)}">${esc(source.title)} · ${source.render_mode==='final'?'Final':'Draft'}</option>`).join('')}</select></label>`:'<p>No locked scenes are available in this story.</p>'}<p role="status" class="error"></p><div class="narrative-actions"><button type="button" data-confirm ${sources.length?'':'disabled'}>Add Scene After</button><button type="button" data-cancel>Cancel</button></div>`;
          panel.append(dialog);dialog.addEventListener('close',()=>{dialog.remove();if(button.isConnected)button.focus();});dialog.querySelector('[data-cancel]').onclick=()=>dialog.close();
          dialog.querySelector('[data-confirm]').onclick=async()=>{const confirm=dialog.querySelector('[data-confirm]');confirm.disabled=true;try{await addSource(dialog.querySelector('select').value,index);dialog.close();panel.querySelector(`[data-insert-shot="${index}"]`)?.focus();}catch(error){dialog.querySelector('[role=status]').textContent=error.message;confirm.disabled=false;}};
          dialog.showModal();
        });
        panel.querySelectorAll('[data-remove-shot]').forEach(b=>b.onclick=()=>action(async()=>{collect();const i=Number(b.dataset.removeShot);if(shots.length===1)transitions=[];else transitions.splice(i===shots.length-1?i:i+1,1);shots.splice(i,1);render()}));
        panel.querySelectorAll('[data-move-shot]').forEach(b=>b.onclick=()=>action(async()=>{collect();const i=Number(b.dataset.moveShot),j=i+Number(b.dataset.direction);[shots[i],shots[j]]=[shots[j],shots[i]];render()}));
        panel.querySelectorAll('[data-refresh-shot]').forEach(b=>b.onclick=()=>action(async()=>{collect();const shot=shots[Number(b.dataset.refreshShot)];doc=await api(`${base()}/animations/${animation.id}/shots/${shot.id}/refresh`,'POST',{revision:doc.revision,spec:{...doc.spec,shots,transitions}});shots=doc.spec.shots;transitions=doc.spec.transitions;render()}));
        panel.querySelectorAll('[data-replace-shot]').forEach(button=>button.onclick=()=>action(async()=>{
          const index=Number(button.dataset.replaceShot), shot=shots[index], currentSource=doc.assets[shot.source_id]?.source_id;
          const choices=sources.filter(source=>source.id!==currentSource);
          const dialog=document.createElement('dialog');dialog.className='animation-target-dialog animation-replace-dialog';
          dialog.innerHTML=`<h3>Replace scene</h3><p>Choose a different locked scene from this story.</p>${choices.length?`<label>Scene<select data-replace-source>${choices.map(source=>`<option value="${esc(source.id)}">${esc(source.title)} · ${source.render_mode==='final'?'Final':'Draft'}${source.lettered?' · lettered':''}</option>`).join('')}</select></label>`:'<p>No other locked scenes are available.</p>'}<p role="status" class="error"></p><div class="narrative-actions"><button type="button" class="primary" data-replace-confirm ${choices.length?'':'disabled'}>Replace</button><button type="button" data-replace-cancel>Cancel</button></div>`;
          panel.append(dialog);dialog.addEventListener('close',()=>{dialog.remove();if(button.isConnected)button.focus()});dialog.querySelector('[data-replace-cancel]').onclick=()=>dialog.close();
          dialog.querySelector('[data-replace-confirm]').onclick=async()=>{const confirm=dialog.querySelector('[data-replace-confirm]'), error=dialog.querySelector('[role="status"]');confirm.disabled=true;try{
            collect();const sourceId=dialog.querySelector('[data-replace-source]').value;
            const result=await api(`${base()}/animations/${animation.id}/shots/${shot.id}/replace`,'POST',{revision:doc.revision,spec:{...doc.spec,shots,transitions},source_id:sourceId});
            doc=result;shots=doc.spec.shots;transitions=doc.spec.transitions;render();panel.querySelector(`[data-replace-shot="${index}"]`)?.focus();dialog.close();
          }catch(e){error.textContent=e.message;confirm.disabled=false;}};
          dialog.showModal();dialog.querySelector('[data-replace-source]')?.focus();
        }));
        panel.querySelector('#save-animation').onclick=()=>action(save);        let videoTimer;
        const videoBase=`${base()}/animations/${animation.id}/video`;
        const videoDownloadUrl=token=>videoBase+`/download?${new URLSearchParams({universe_id:universe,token})}`;
        const refreshVideo=async()=>{const state=await api(videoBase);const status=panel.querySelector('#video-export-status'),download=panel.querySelector('#download-video'),cancel=panel.querySelector('#cancel-video'),attempt=state.attempt;status.textContent=attempt&&['preparing','rendering','finalizing','cancelling'].includes(attempt.status)?`${attempt.phase||attempt.status}: ${attempt.frame||0} / ${attempt.total_frames||0} frames`:attempt?.status==='failed'?attempt.error||'Export failed.':attempt?.status==='interrupted'?'Export interrupted. Start a new export.':'';panel.querySelector('#cancel-scheduled-video').hidden=!state.schedule;if(state.schedule)status.textContent+=(status.textContent?' · ':'')+(state.schedule.error||'Waiting for downtime');cancel.hidden=!(attempt&&['preparing','rendering','finalizing'].includes(attempt.status));download.hidden=!state.completed?.available;if(!download.hidden){download.href=videoDownloadUrl(state.completed.token);download.download=state.completed.filename;}if(attempt&&['preparing','rendering','finalizing','cancelling'].includes(attempt.status)&&!document.hidden)videoTimer=setTimeout(()=>void refreshVideo(),1500);};
        panel.querySelector('#export-video').onclick=event=>{const scheduled=event.currentTarget.id==='schedule-video';return action(async()=>{await save();let state=await api(videoBase),expected=state.completed?.token||null;if(expected){const dialog=document.createElement('dialog');dialog.innerHTML='<h3>Replace stored video?</h3><p>Download the current MP4 if you want to keep this version.</p><div class="narrative-actions"><button type="button" data-cancel>Cancel</button><a data-download>Download existing MP4</a><button type="button" class="primary" data-replace>Export and replace</button></div>';panel.append(dialog);dialog.querySelector('[data-download]').href=videoDownloadUrl(expected);dialog.querySelector('[data-download]').download=state.completed.filename;dialog.addEventListener('close',()=>dialog.remove());const accepted=await new Promise(resolve=>{let settled=false;const finish=value=>{if(settled)return;settled=true;resolve(value);};dialog.addEventListener('cancel',event=>{event.preventDefault();dialog.close();finish(false);});dialog.querySelector('[data-cancel]').onclick=()=>{dialog.close();finish(false)};dialog.querySelector('[data-replace]').onclick=()=>{dialog.close();finish(true)};dialog.showModal();});if(!accepted)return;}await api(videoBase+(scheduled?'/schedule':''),scheduled?'PUT':'POST',{enabled:true,revision:doc.revision,expected_token:expected,request_id:crypto.randomUUID()});await refreshVideo();});};
        panel.querySelector('#schedule-video').onclick=panel.querySelector('#export-video').onclick;
        panel.querySelector('#cancel-scheduled-video').onclick=()=>action(async()=>{const state=await api(videoBase);if(state.schedule)await api(videoBase+'/schedule','PUT',{enabled:false,enrollment_id:state.schedule.id});await refreshVideo();});
        panel.querySelector('#cancel-video').onclick=()=>action(async()=>{const state=await api(videoBase);if(state.attempt)await api(videoBase+'/cancel','POST',{attempt_id:state.attempt.id});await refreshVideo();});
        document.addEventListener('visibilitychange',()=>{if(document.hidden)clearTimeout(videoTimer);else void refreshVideo().catch(()=>{});},{signal:events.signal});
        events.signal.addEventListener('abort',()=>clearTimeout(videoTimer),{once:true});
        void refreshVideo().catch(error=>{panel.querySelector('#video-export-status').textContent=error.message;});
        panel.querySelector('#preview-animation').onclick=()=>action(async()=>{
          await save();
          panel.querySelector('#animation-full-preview').src=`${exportUrl}&preview=1`;
        });
        panel.querySelector('#export-animation').onclick=event=>{
          event.preventDefault();
          action(async()=>{
            await save();
            const response=await fetch(exportUrl,{signal:events.signal});
            if(!response.ok){const error=await response.json();throw new Error(error.detail||'Animation download failed.');}
            const url=URL.createObjectURL(await response.blob());
            const link=document.createElement('a');link.href=url;link.download='story-animation.html';
            document.body.append(link);link.click();link.remove();
            setTimeout(()=>URL.revokeObjectURL(url),60000);
          });
        };
      };render();
    }));
    host.querySelector('#narrative-breadcrumb').innerHTML = link('Stories',{});
  } else if (!route.target) {
    const [loaded, story] = await Promise.all([api(base()), api(`/api/narrative/stories/${route.story}`)]);
    detail = loaded;
    contextLabels = {story:story.title, scene:detail.title};
    root.innerHTML = `<h1>${esc(detail.title)}</h1><div class="narrative-editor"><section class="narrative-card"><h2>Shared scene direction</h2>
      <h3>Authoring models</h3><p>Choose the models used for interview and prompt writing in this scene.</p>${sceneModelControl('interview_model','Interview model')}${sceneModelControl('prompt_model','Prompt writing model')}<datalist id="narrative-model-options"></datalist>
      ${label('title',detail.title,false)}${label('intent',detail.intent)}${visualFields.map(key=>label(key,detail[key])).join('')}${label('canvas',detail.canvas,false)}
      <label><input type="checkbox" data-field="use_universe_style" ${detail.use_universe_style ? 'checked' : ''}> Use universe style</label>
      <label>Universe style<select data-field="universe_style_variant"><option value="canonical" ${detail.universe_style_variant==='canonical'?'selected':''}>Canonical</option><option value="environmental" ${detail.universe_style_variant==='environmental'?'selected':''}>Environmental</option></select></label>
      <p class="narrative-muted">When checked, the universe style replaces the saved scene style above. Local target style overrides still apply. Update each affected target prompt before rendering.</p>
      <p class="narrative-muted">Universe style: ${esc(detail.universe_style?.text || 'No universe style set.')}</p>
      <div class="narrative-actions"><button data-action="save">Save scene</button><button class="danger" data-action="delete">Delete scene</button></div>
      ${detail.migration?.kind ? `<div class="narrative-migration-note"><p>${detail.migration.kind === 'storyboard_import' ? 'Imported storyboard — review references and inputs before generating.' : 'Migrated starting point — review inputs before generating.'}</p>${(detail.migration.review_issues || []).map(issue=>`<p>${esc(issue)}</p>`).join('')}</div>` : ''}
      ${detail.legacy_image?.asset_id ? `<figure class="narrative-legacy-image"><figcaption>Legacy image</figcaption><a href="${esc(artifactUrl('legacy-image'))}" target="_blank" rel="noopener"><img src="${esc(artifactUrl('legacy-image'))}" alt="Legacy image for ${esc(detail.title)}" loading="lazy"></a></figure>` : ''}</section><div>
      <section class="narrative-card"><h2>Subscenes and backdrops</h2><form id="new-target" class="narrative-inline">
        <input aria-label="Target title" name="title" required placeholder="Title"><select name="kind" aria-label="Target kind"><option value="subscene">Subscene</option><option value="backdrop">Backdrop</option></select><button class="primary">Create and edit</button></form>
        ${detail.targets.some(target=>target.kind==='assembly') ? '' : '<button data-action="create-assembly">Create final assembly</button>'}
        <div class="narrative-actions"><button data-action="reference-backdrop">Reference backdrop from another scene</button><button data-action="import-subscene">Import subscene from another scene</button></div>
        <div class="narrative-target-images" data-fullscreen-set>${targetsWithAssemblyLast(detail.targets).map((target,index)=>{const selected=target.selected_id;const targetLabel=`${target.title} · ${title(target.kind)} ${index+1}`;return `<article class="narrative-card narrative-target-card" data-target-id="${target.id}" aria-label="${esc(targetLabel)}"><h3>${link(target.title,{...route,target:target.id})}</h3><p class="narrative-muted">${esc(target.kind)}${selected ? ' · Image selected' : ''}</p>
          ${selected ? fullscreenImage(imageUrl(selected,target.id),`Selected image for ${target.title}`,'narrative-target-preview') : ''}${target.kind==='subscene' ? `<button class="danger" aria-label="Delete subscene ${esc(targetLabel)}" data-delete-subscene="${target.id}">Delete subscene</button>` : ''}</article>`;}).join('')}</div></section>
      <section class="narrative-card"><h2>Scene elements</h2><button data-action="new-element">Add element</button><div id="narrative-elements">${elementsHtml(detail.elements,false)}</div></section></div></div>`;
    root.querySelectorAll('[data-ai-model-picker]').forEach(control => window.ZetModelPicker?.attach(control, {allowDefault:false}));
    host.querySelector('#narrative-breadcrumb').innerHTML = link('Stories',{})+' / '+link(story.title,{story:route.story});
  } else {
    const [loaded, targets, story, scene] = await Promise.all([api(base()), api(`/api/narrative/stories/${route.story}/scenes/${route.scene}/targets`), api(`/api/narrative/stories/${route.story}`), api(`/api/narrative/stories/${route.story}/scenes/${route.scene}`)]);
    detail = loaded;
    sceneDetail = scene;
    contextLabels = {story:story.title, scene:detail.scene_title, render_target:detail.title};
    renderTarget(targets, scene);
    host.querySelector('#narrative-breadcrumb').innerHTML = link('Stories',{})+' / '+link(story.title,{story:route.story})+' / '+link(detail.scene_title,{story:route.story,scene:route.scene})+' / '+esc(detail.title);
  }
  document.body.dataset.narrativeReady = 'true';
  status('Ready');
}

function elementsHtml(elements, target) {
  const counts = new Map();
  return elements.map(element=>{
    const base = `${title(element.kind)} ${element.name}`;
    const count = (counts.get(base) || 0) + 1;
    counts.set(base, count);
    const label = count === 1 ? base : `${base} ${count}`;
    const action = target ? `Remove ${label} from subscene` : `Delete element ${label}`;
    return `<article class="narrative-reference" aria-label="${esc(label)}">
    ${(element.reference?.asset_id || element.asset_id) ? `<img src="${esc(assetUrl(element.reference?.asset_id || element.asset_id))}" alt="${esc(element.name)} reference">` : ''}
    <div><h3>${esc(element.name)}</h3><p class="narrative-muted">${esc(element.kind)} · ${esc(element.reference_role)}</p><p>${esc(element.appearance)}</p>
      ${element.reference_error ? `<p class="error">${esc(element.reference_error)}</p>` : ''}
      <div class="narrative-actions"><button aria-label="Edit ${esc(label)}" data-edit-element="${element.id}">Edit</button>
      <button aria-label="${esc(action)}" data-${target ? 'remove' : 'delete'}-element="${element.id}">${target ? 'Remove from subscene' : 'Delete element'}</button></div></div></article>`;
  }).join('') || '<p class="narrative-muted">No elements assigned.</p>';
}

let imageEditor=null;
let compositePreviewSequence=0;
async function refreshSavedComposite(){
 const image=host.querySelector('#assembly-raw');if(!image||imageEditor)return;
 const sequence=++compositePreviewSequence;
 const response=await fetch(artifactUrl('composite')+'&render_mode=draft&revision='+Date.now());
 if(sequence!==compositePreviewSequence||!image.isConnected||imageEditor)return;
 if(!response.ok){image.title='Composite unavailable. Choose a visible base backdrop.';host.querySelector('#assembly-preview-status').textContent=image.title;return;}
 const blob=await response.blob();if(sequence!==compositePreviewSequence||!image.isConnected||imageEditor)return;
 if(image.dataset.blob)URL.revokeObjectURL(image.dataset.blob);
 image.src=URL.createObjectURL(blob);image.dataset.blob=image.src;image.hidden=false;image.title='';image.closest('[data-fullscreen-image]').dataset.fullscreenImage=image.src;host.querySelector('#assembly-preview-status').textContent='Saved composite';
}
async function openImageEditor(kind){
 await save();const original=structuredClone(kind==='assembly'?detail.layers:detail.backdrop_adaptation);
 const dialog=document.createElement('dialog');dialog.className='narrative-image-editor';
 dialog.innerHTML=`<header><strong>${kind==='assembly'?'Final assembly':'Backdrop crop'}</strong><button data-editor-cancel>Cancel</button><button data-editor-save>Save</button><span role="status"></span></header><div class="image-editor-tools"></div><div class="image-editor-stage"></div>`;
 root.append(dialog);const moved=[];
 const move=(selector,parent)=>{const node=host.querySelector(selector);if(!node)return;const marker=document.createComment('editor');node.before(marker);moved.push([node,marker]);parent.append(node);};
 const tools=dialog.querySelector('.image-editor-tools'),stage=dialog.querySelector('.image-editor-stage');
 if(kind==='assembly'){move('#assembly-active-layer',tools);host.querySelector('#assembly-active-layer').setAttribute('aria-label','Active Layer');move('#assembly-layers',tools);move('#assembly-canvas',stage);move('#assembly-size',tools);}else {move('#backdrop-crop-controls',stage);const grid=stage.querySelector('.narrative-grid');if(grid&&!grid.parentElement.matches('details')){const exact=document.createElement('details');exact.innerHTML='<summary>Exact crop coordinates</summary>';grid.before(exact);exact.append(grid);}}
 imageEditor={kind,original,dialog};
 const close=()=>{for(const [node,marker]of moved)marker.replaceWith(node);imageEditor=null;layerDrag=null;cropDrag=null;brush=null;clearTimeout(saveTimer);dialog.close();dialog.remove();if(kind==='assembly')renderLayers();else{host.querySelector('#backdrop-crop-enabled').value=detail.backdrop_adaptation.crop_enabled?'yes':'no';sourceVisibility();for(const key of ['x','y','width','height'])host.querySelector('#backdrop-crop-'+key).value=detail.backdrop_adaptation.crop[key];drawCropBox();}host.querySelector(`[data-action="edit-${kind}"]`)?.focus();};
 const cancel=()=>{if(imageEditor?.saving)return;if(kind==='assembly')detail.layers=original;else detail.backdrop_adaptation=original;dirty.delete(kind==='assembly'?'layers':'backdrop_adaptation');close();};
 imageEditor.cancel=cancel;
 dialog.addEventListener('cancel',event=>{event.preventDefault();cancel();});dialog.querySelector('[data-editor-cancel]').onclick=cancel;
 dialog.querySelector('[data-editor-save]').onclick=async()=>{const button=dialog.querySelector('[data-editor-save]');button.disabled=true;imageEditor.saving=true;try{dirty.add(kind==='assembly'?'layers':'backdrop_adaptation');await save(true);close();if(kind==='assembly')await refreshSavedComposite().catch(error=>status('Saved. Preview unavailable: '+error.message,true));else host.querySelector('#saved-backdrop-crop').src=artifactUrl('crop-preview')+'&revision='+Date.now();}catch(error){imageEditor={kind,original,dialog,cancel};dialog.querySelector('[role=status]').textContent=error.message;}finally{button.disabled=false;}};
 dialog.showModal();if(kind==='assembly')renderPlacement();else {detail.backdrop_adaptation.crop_enabled=true;host.querySelector('#backdrop-crop-enabled').value='yes';sourceVisibility();drawCropBox();}
}
function assemblyHtml() {
  return `<section class="narrative-card"><h2>Sources and placement</h2><label class="narrative-field">Add source<select id="assembly-source">${detail.assembly_sources.map((source,index)=>`<option value="${source.id}">${esc(source.title)} · ${source.kind} ${index+1}</option>`).join('')}</select></label>
    <button data-action="add-layer">Add selected image</button><label class="narrative-field">Scene element<select id="assembly-element"><option value="">Choose an element</option>${detail.assembly_element_sources.map(item=>`<option value="${esc(item.id)}" ${item.available?'':'disabled'}>${esc(item.name)}${item.reason ? ` · ${esc(item.reason)}` : ''}</option>`).join('')}</select></label><button data-action="add-element-layer">Add element</button><p class="narrative-muted">Choose a completed image below if the source has no selection. Select a layer, then drag it or use the corner handle to resize.</p>
    <div id="assembly-layers"></div><div class="narrative-assembly-preview"><button type="button" class="narrative-image-open narrative-composite-open" data-fullscreen-image="" data-fullscreen-alt="Saved composite" aria-label="Open saved composite full size"><img id="assembly-raw" alt="Raw composite preview" hidden></button><div><button data-action="edit-assembly">Edit composite</button><button data-action="preview-composite">Refresh raw composite</button><small id="assembly-preview-status" role="status"></small></div></div>
    <label class="assembly-placement-only narrative-field">Active layer<select id="assembly-active-layer"></select></label><p class="assembly-placement-only" id="assembly-size"></p><div class="assembly-placement-only" id="assembly-canvas" style="aspect-ratio:${esc(detail.scene_canvas.replace(':','/'))}"></div></section>`;
}

function layerField(layer, key, labelText, step = '.01') {
  return `<label>${labelText}<input type="number" step="${step}" data-layer="${layer.id}" data-layer-field="${key}" value="${layer[key]}"></label>`;
}

function renderLayers() {
  const container = host.querySelector('#assembly-layers');
  if (!container) return;
  container.innerHTML = detail.layers.map(layer=>{
    const source = detail.assembly_sources.find(item=>item.id===layer.target_id);
    const options = source?.candidates || [];
    const layerIndex = detail.layers.indexOf(layer) + 1;
    return `<article class="narrative-layer" aria-label="Layer ${esc(layer.label)} ${layerIndex}"><h3>${esc(layer.label)}</h3>${(detail.skipped_layer_ids||[]).includes(layer.id)?'<p>Skipped: source has no selected or locked image.</p>':''}<div class="narrative-layer-content">${fullscreenImage(layerUrl(layer),`${layer.label} cutout`,'narrative-layer-thumb')}<div class="narrative-layer-card-controls"><div class="narrative-layer-source-controls">${layer.source_kind==='element' ? '' : `<label>Candidate<select data-layer="${layer.id}" data-layer-field="candidate_id">${options.some(candidate=>candidate.id===layer.candidate_id) ? '' : `<option value="${layer.candidate_id}">Pinned image</option>`}${options.map(candidate=>`<option value="${candidate.id}" ${candidate.id===layer.candidate_id ? 'selected' : ''}>${candidate.render_mode === 'final' ? 'Final' : 'Draft'} · Slot ${candidate.slot}</option>`).join('')}</select></label>
      <button data-current-selection="${layer.id}">Use current selection</button>`}</div><div class="narrative-layer-role-controls"><label>Role<select data-layer="${layer.id}" data-layer-field="role"><option value="group" ${layer.role==='group'?'selected':''}>Group</option>${layer.source_kind==='backdrop'?`<option value="base" ${layer.role==='base'?'selected':''}>Base backdrop</option>`:''}</select></label><button class="narrative-remove-layer" aria-label="Remove layer ${layerIndex}" data-remove-layer="${layer.id}">Remove Layer</button></div></div></div>
      <div class="narrative-layer-controls">
      <label><input type="checkbox" data-layer="${layer.id}" data-layer-field="visible" ${layer.visible?'checked':''}> Visible</label>
      ${layer.role==='base' ? `<label>Backdrop fit<select data-layer="${layer.id}" data-layer-field="fit">${['cover','contain','manual'].map(value=>`<option ${value===layer.fit?'selected':''}>${value}</option>`).join('')}</select></label>${layerField(layer,'x','X')}${layerField(layer,'y','Y')}${layerField(layer,'scale','Width / canvas')}` : `
      ${layerField(layer,'x','X')}${layerField(layer,'y','Y')}${layerField(layer,'scale','Width / canvas')}${layerField(layer,'z','Depth','1')}<label for="layer-opacity-${layer.id}">Opacity</label><input id="layer-opacity-${layer.id}" aria-describedby="layer-opacity-help-${layer.id}" type="number" min="0" max="1" step="0.01" data-layer="${layer.id}" data-layer-field="opacity" value="${layer.opacity ?? 1}"><small id="layer-opacity-help-${layer.id}">0 is invisible; 1 is fully opaque.</small>
      <label>Cutout<select data-layer="${layer.id}" data-layer-field="cutout">${['auto','alpha','opaque'].map(value=>`<option ${value===layer.cutout?'selected':''}>${value}</option>`).join('')}</select></label>${layerField(layer,'tolerance','Background tolerance','1')}`}</div>
      ${layer.role==='group' ? `<button class="narrative-layer-mask" data-mask-layer="${layer.id}">Keep / remove corrections</button>` : ''}</article>`;
  }).join('');
  container.querySelectorAll('.narrative-layer-controls').forEach(controls=>{
    const opacity=controls.querySelector('[data-layer-field="opacity"]');
    if(opacity){const label=controls.querySelector(`label[for="${opacity.id}"]`);label.append(opacity);}
    const advanced=document.createElement('details');advanced.className='layer-advanced';advanced.innerHTML='<summary>More controls</summary>';
    for(const child of [...controls.children]){
      if(child.matches(':first-child'))continue;
      if(child.querySelector('[data-layer-field="visible"], [data-layer-field="z"], [data-layer-field="opacity"]'))continue;
      advanced.append(child);
    }
    controls.append(advanced);
  });
  renderPlacement();
}

function hideRaw() { const raw=host.querySelector('#assembly-raw'); if(raw) {raw.title='Preview needs refresh';host.querySelector('#assembly-preview-status').textContent=raw.title;} }
function manualBackdrop(layer, image) {
  if (!image?.naturalWidth || !image.naturalHeight) return false;
  const size=previewSizing?.aspect_ratio===detail.scene_canvas ? previewSizing : detail;
  const cw=size.width, ch=size.height, iw=image.naturalWidth, ih=image.naturalHeight;
  const factor=layer.fit==='cover' ? Math.max(cw/iw,ch/ih) : Math.min(cw/iw,ch/ih);
  layer.x=(cw-iw*factor)/2/cw; layer.y=(ch-ih*factor)/2/ch; layer.scale=iw*factor/cw; layer.fit='manual'; return true;
}
function renderPlacement() {
  const canvas=host.querySelector('#assembly-canvas'); if(!canvas || layerDrag) return;
  const layers=detail.layers.filter(layer=>layer.visible && !(detail.skipped_layer_ids||[]).includes(layer.id)).sort((a,b)=>a.role==='base'?-1:b.role==='base'?1:a.z-b.z);
  if (!detail.layers.some(layer=>layer.id===activeLayer)) {
    activeLayer=layers.find(layer=>layer.source_kind!=='backdrop')?.id || detail.layers[0]?.id || null;
  }
  const picker=host.querySelector('#assembly-active-layer');
  const options=detail.layers.map(layer=>`<option value="${esc(layer.id)}">${esc(layer.label)}</option>`).join('');
  picker.innerHTML=activeLayer ? options : `<option value="" disabled>Choose a layer</option>${options}`;
  picker.value=activeLayer || '';
  if(imageEditor?.kind==='assembly')host.querySelectorAll('#assembly-layers > article').forEach((node,index)=>node.hidden=detail.layers[index].id!==activeLayer);
  const size=previewSizing?.aspect_ratio===detail.scene_canvas ? previewSizing : detail;
  canvas.style.aspectRatio=`${detail.scene_canvas.replace(':','/')}`;
  const [ratioWidth,ratioHeight]=detail.scene_canvas.split(':').map(Number);
  canvas.style.setProperty('--assembly-canvas-ratio',ratioWidth/ratioHeight);
  host.querySelector('#assembly-size').textContent=`Output: ${size.width} x ${size.height}`;
  canvas.innerHTML=layers.map(layer=>{ const selected=layer.id===activeLayer, preset=layer.role==='base' && layer.fit!=='manual';
    const style=preset?'left:0;top:0;width:100%;height:100%':`left:${layer.x*100}%;top:${layer.y*100}%;width:${layer.scale*100}%`;
    return `<div class="assembly-placement ${selected?'selected':''}" ${selected?`data-drag-layer="${layer.id}"`:''} style="${style}"><img draggable="false" src="${esc(layerUrl(layer,layer.role==='base'?'source':'cutout'))}" style="${preset?`height:100%;object-fit:${layer.fit};`:''}opacity:${layer.role==='base'?1:(layer.opacity ?? 1)}" alt="${esc(layer.label)}">${selected?`<span class="assembly-resize" data-resize-layer="${layer.id}" aria-label="Resize ${esc(layer.label)}"></span>`:''}</div>`;
  }).join('');
}

function layersChanged() {
  if(imageEditor)return; hideRaw(); dirty.add('layers'); status('Saving changes…'); scheduleSave();
}

async function editMask(layerId) {
  await save();
  const dialog = host.querySelector('#membership-dialog');
  dialog.innerHTML = `<h2>Correct source cutout</h2><p>Paint over the original source. Green keeps pixels; red removes them.</p><div class="narrative-inline"><label>Brush<select id="mask-mode"><option value="keep">Keep</option><option value="remove">Remove</option></select></label><label>Radius<input id="mask-radius" type="number" value="0.02" min="0.001" max="0.5" step="0.005"></label></div><canvas id="mask-canvas" data-mask-source="${layerId}"></canvas><div class="narrative-actions"><button id="mask-apply">Save corrections</button><button id="mask-reset">Reset corrections</button><button data-close="membership-dialog">Close</button></div>`;
  dialog.showModal();
  await drawMask(layerId);
}

async function drawMask(layerId) {
  const canvas = host.querySelector('#mask-canvas');
  const image = new Image();
  image.src = artifactUrl(`layers/${layerId}/image`)+'&kind=overlay&revision='+Date.now();
  image.onerror = ()=>{ image.onerror=null; image.src=artifactUrl(`layers/${layerId}/image`)+'&kind=source'; };
  await new Promise(resolve=>{image.onload=resolve;});
  canvas.width=image.naturalWidth; canvas.height=image.naturalHeight;
  canvas.getContext('2d').drawImage(image,0,0);
}

function paintMask(event) {
  const canvas = event.target;
  const layer = detail.layers.find(item=>item.id===canvas.dataset.maskSource);
  const rect = canvas.getBoundingClientRect();
  const stroke = {mode:host.querySelector('#mask-mode').value, radius:Number(host.querySelector('#mask-radius').value),
    x:Math.max(0,Math.min(1,(event.clientX-rect.left)/rect.width)),y:Math.max(0,Math.min(1,(event.clientY-rect.top)/rect.height))};
  if (!Number.isFinite(stroke.radius)||stroke.radius<.001||stroke.radius>.5) return;
  layer.strokes.push(stroke);
  const context=canvas.getContext('2d'); context.fillStyle=stroke.mode==='keep'?'rgba(25,185,80,.5)':'rgba(220,40,60,.5)';
  context.beginPath();context.arc(stroke.x*canvas.width,stroke.y*canvas.height,stroke.radius*Math.max(canvas.width,canvas.height),0,Math.PI*2);context.fill();
  layersChanged();
}

listen(host,'pointerdown',event=>{
  if (event.target.matches('#mask-canvas')) {brush=event.pointerId;event.target.setPointerCapture(event.pointerId);paintMask(event);return;}
  const node=event.target.closest('[data-drag-layer]');
  if (!node) return;
  const layer=detail.layers.find(item=>item.id===node.dataset.dragLayer);
  if(layer.role==='base' && layer.fit!=='manual') { if(!manualBackdrop(layer,node.querySelector('img'))) return; node.style.left=`${layer.x*100}%`; node.style.top=`${layer.y*100}%`; node.style.width=`${layer.scale*100}%`; node.style.height='auto'; node.querySelector('img').style.cssText=''; const fit=host.querySelector(`[data-layer="${layer.id}"][data-layer-field="fit"]`); if(fit) fit.value='manual'; }
  layerDrag={node,layer,px:event.clientX,py:event.clientY,x:layer.x,y:layer.y,scale:layer.scale,resize:Boolean(event.target.dataset.resizeLayer),pointer:event.pointerId};
  node.setPointerCapture(event.pointerId);event.preventDefault();
});
listen(host,'pointermove',event=>{
  if (brush===event.pointerId && event.target.matches('#mask-canvas')) {paintMask(event);return;}
  if (!layerDrag || layerDrag.pointer!==event.pointerId) return;
  const drag=layerDrag, rect=host.querySelector('#assembly-canvas').getBoundingClientRect();
  if (drag.resize) drag.layer.scale=Math.max(.01,Math.min(4,drag.scale+(event.clientX-drag.px)/rect.width));
  else {drag.layer.x=Math.max(-2,Math.min(2,drag.x+(event.clientX-drag.px)/rect.width));drag.layer.y=Math.max(-2,Math.min(2,drag.y+(event.clientY-drag.py)/rect.height));}
  for (const key of ['x','y','scale']) drag.layer[key]=Math.round(drag.layer[key]*10000)/10000;
  drag.node.style.left=`${drag.layer.x*100}%`;drag.node.style.top=`${drag.layer.y*100}%`;drag.node.style.width=`${drag.layer.scale*100}%`;
  for(const key of ['x','y','scale']) {const input=root.querySelector(`[data-layer="${drag.layer.id}"][data-layer-field="${key}"]`);if(input) input.value=drag.layer[key];}
  layersChanged();
});
listen(host,'pointerup',event=>{if (brush===event.pointerId) brush=null;if(layerDrag?.pointer===event.pointerId) layerDrag=null;});
listen(host,'pointercancel',()=>{brush=null;layerDrag=null;});

function sourceTextHtml(source) {
  return `<details><summary>Source inputs and prompt</summary>
    <h3>Generation inputs</h3><pre>${esc(source.generation_inputs ? JSON.stringify(source.generation_inputs,null,2) : 'Generation inputs not recorded')}</pre>
    <h3>Exact source prompt</h3><pre>${esc(source.prompt || 'Prompt not recorded')}</pre>
    <h3>Current source authoring text</h3><pre>${esc(JSON.stringify(source.current_inputs,null,2))}</pre></details>`;
}

function sourcePanelHtml() {
  if (detail.kind === 'assembly') return '';
  const source = detail.source_snapshot;
  if (detail.kind !== 'backdrop') return source?.target_id ? `<section class="narrative-card"><h2>Imported subscene source</h2><p>Pinned from ${esc(source.story_title)} / ${link(source.scene_title,{story:source.story_id,scene:source.scene_id,target:source.target_id})} · ${esc(source.title)}</p>${sourceTextHtml(source)}</section>` : '';
  const settings = detail.backdrop_adaptation || {}, crop = settings.crop || {};
  const mode = detail.backdrop_link_mode || 'reference';
  return `<section class="narrative-card" id="narrative-source-panel"><h2>Backdrop source</h2>
    <button data-action="attach-backdrop">${source?.target_id ? 'Change source backdrop' : 'Attach source backdrop'}</button>
    <button data-action="inventory-backdrop">Choose from Image Inventory</button>
    ${source?.image_file ? `${source.asset_id ? `<p>Pinned from Image Inventory: ${esc(source.title)}</p>` : `<p>Pinned from ${esc(source.story_title)} / ${link(source.scene_title,{story:source.story_id,scene:source.scene_id,target:source.target_id})} · ${esc(source.title)}</p>`}
    ${source.target_id ? sourceTextHtml(source) : ''}
    <label class="narrative-field">How to use the source<select id="backdrop-link-mode">${[['unmodified','Use unmodified'],['reference','Reference'],['regenerate','Regenerate']].map(([v,n])=>`<option value="${v}" ${mode===v?'selected':''}>${n}</option>`).join('')}</select></label>
    <button data-action="detach-backdrop">Detach and start fresh</button>
    <div data-source-mode="regenerate">${source.current_inputs ? `<div class="narrative-actions"><button data-action="copy-source-current">Copy current source inputs</button>${source.generation_inputs ? '<button data-action="copy-source-generation">Copy generation inputs</button>' : ''}</div><p>Copying replaces destination inputs and creates local visual overrides. Then edit manually or use the interview.</p>` : ''}<p>The source image is not supplied to generation.</p></div>
    <div data-source-mode="reference"><button data-action="refresh-backdrop">${source.asset_id ? 'Refresh Inventory source' : 'Use current source selection'}</button>
    <label class="narrative-field">Crop<select id="backdrop-crop-enabled" data-adaptation="crop_enabled"><option value="no">No</option><option value="yes" ${settings.crop_enabled?'selected':''}>Yes</option></select></label>
    <button data-action="edit-crop">Edit</button><img id="saved-backdrop-crop" class="narrative-source-preview" src="${esc(artifactUrl(settings.crop_enabled?'crop-preview':'source-image'))}" alt="Saved backdrop crop"><div id="backdrop-crop-controls"><p>${esc(settings.crop_notice || 'Select an exact source region. Output dimensions do not change this crop.')}</p>
    <button data-action="fit-backdrop-crop">Fit backdrop ratio (${esc(detail.scene_canvas)})</button>
    <label class="narrative-field">Zoom to backdrop ratio<input type="range" id="backdrop-crop-zoom" min="1" max="20" step="0.05" value="1"><output id="backdrop-crop-zoom-label">1x</output></label>
    <p>Drag the crop to position it or resize its corner. Use Unmodified Crop adds the exact crop to the board without generation.</p>
    <div class="narrative-crop-stage" id="backdrop-crop-stage"><img id="backdrop-source-image" src="${esc(artifactUrl('source-image'))}&revision=${esc(source.snapshot_id)}" alt="Pinned source backdrop"><div id="backdrop-crop-box"><span data-crop-resize="true"></span></div></div>
    <div class="narrative-grid">${['x','y','width','height'].map(key=>`<label class="narrative-field">Crop ${key}<input type="number" step="1" min="${['x','y'].includes(key)?0:1}" id="backdrop-crop-${key}" data-crop="${key}" value="${crop[key]??(['width','height'].includes(key)?source['image_'+key]:0)}"></label>`).join('')}</div>
    <button data-action="preview-crop">Preview crop</button><img id="backdrop-crop-preview" class="narrative-source-preview" hidden alt="Crop output preview"></div>
    <label class="narrative-field">Backdrop operation<select id="backdrop-operation" data-adaptation="operation">${[['edit','Other edits'],['expand','Expand'],['viewpoint','Change viewpoint']].map(([v,n])=>`<option value="${v}" ${(settings.operation||'edit')===v?'selected':''}>${n}</option>`).join('')}</select></label>
    <label class="narrative-field">Adaptation direction<textarea id="backdrop-direction" data-adaptation="direction">${esc(settings.direction||'')}</textarea></label>
    <label class="narrative-field" id="backdrop-expand-control">Expand toward<select data-adaptation="expand_side" id="backdrop-expand-side">${['left','right','top','bottom','all'].map(side=>`<option ${(settings.expand_side||'right')===side?'selected':''}>${side}</option>`).join('')}</select></label>
    </div>
    <p>After changing the mode, crop or operation, use Update Prompt to refresh existing prompt text. Render sends the entered prompt.</p>` : '<p>No source attached.</p>'}</section>`;
}

function sourceVisibility() {
  const mode = detail.source_snapshot?.image_file ? detail.backdrop_link_mode : null;
  host.querySelectorAll('[data-source-mode]').forEach(el=>{el.hidden=el.dataset.sourceMode!==mode;});
  const crop = host.querySelector('#backdrop-crop-controls');
  if (crop) crop.hidden = !detail.backdrop_adaptation?.crop_enabled;
  const expand = host.querySelector('#backdrop-expand-control');
  if (expand) expand.hidden = detail.backdrop_adaptation?.operation !== 'expand';
  host.querySelectorAll('.narrative-direction-settings > div > section:not(#narrative-source-panel)').forEach(el=>{el.hidden=mode==='unmodified';});
}

function drawCropBox() {
  const image=host.querySelector('#backdrop-source-image'), box=host.querySelector('#backdrop-crop-box');
  if (!image?.naturalWidth || !box) return;
  const c=detail.backdrop_adaptation.crop;
  Object.assign(box.style,{left:`${c.x/image.naturalWidth*100}%`,top:`${c.y/image.naturalHeight*100}%`,width:`${c.width/image.naturalWidth*100}%`,height:`${c.height/image.naturalHeight*100}%`});
  const zoom=Math.max(1,Math.min(20,ratioCropSize().width/c.width));
  host.querySelector('#backdrop-crop-zoom').value=zoom;
  host.querySelector('#backdrop-crop-zoom-label').textContent=zoom.toFixed(2)+'x';
}

function ratioCropSize() {
  const source=detail.source_snapshot;
  const [width,height]=detail.scene_canvas.split(':').map(Number);
  const ratio=width/height;
  const cropWidth=Math.min(source.image_width,source.image_height*ratio);
  return {width:cropWidth,height:cropWidth/ratio};
}

function setRatioCrop(zoom=1) {
  const source=detail.source_snapshot, old=detail.backdrop_adaptation.crop, fit=ratioCropSize();
  const width=Math.max(1,Math.round(fit.width/zoom)),height=Math.max(1,Math.round(fit.height/zoom));
  const crop={width,height,x:Math.round(Math.max(0,Math.min(source.image_width-width,old.x+(old.width-width)/2))),
    y:Math.round(Math.max(0,Math.min(source.image_height-height,old.y+(old.height-height)/2)))};
  for(const key of ['x','y','width','height'])host.querySelector('#backdrop-crop-'+key).value=crop[key];
  adaptationChanged();
}
let cropDrag=null;
listen(host,'pointerdown',event=>{
  const box=event.target.closest('#backdrop-crop-box');
  if(!box) return;
  event.preventDefault();box.setPointerCapture(event.pointerId);
  cropDrag={pointer:event.pointerId,x:event.clientX,y:event.clientY,crop:{...detail.backdrop_adaptation.crop},resize:!!event.target.dataset.cropResize};
});
listen(host,'pointermove',event=>{
  if(!cropDrag || cropDrag.pointer!==event.pointerId) return;
  const image=host.querySelector('#backdrop-source-image'), bounds=image.getBoundingClientRect(), sw=image.naturalWidth, sh=image.naturalHeight;
  const dx=Math.round((event.clientX-cropDrag.x)*sw/bounds.width),dy=Math.round((event.clientY-cropDrag.y)*sh/bounds.height),c={...cropDrag.crop};
  if(cropDrag.resize){
    const ratio=c.width/c.height;
    const delta=Math.abs(dx)>=Math.abs(dy*ratio)?dx:dy*ratio;
    c.width=Math.max(1,Math.round(Math.min(sw-c.x,(sh-c.y)*ratio,Math.max(1,c.width+delta))));
    c.height=Math.max(1,Math.min(sh-c.y,Math.round(c.width/ratio)));
  }
  else {c.x=Math.max(0,Math.min(sw-c.width,c.x+dx));c.y=Math.max(0,Math.min(sh-c.height,c.y+dy));}
  for(const key of ['x','y','width','height'])host.querySelector('#backdrop-crop-'+key).value=c[key];
  adaptationChanged();
});
listen(host,'pointerup',()=>{cropDrag=null;});listen(host,'pointercancel',()=>{cropDrag=null;});

async function chooseNarrativeSource(kind, attach = false) {
  await save();
  const sources = await api('/api/narrative/sources?kind='+kind+'&story_id='+encodeURIComponent(route.story || ''));
  const destination = await api(`/api/narrative/stories/${route.story}/scenes/${route.scene}`);
  sourcePicker = {kind,attach,sources:sources.filter(source=>source.scene_id!==route.scene || source.story_id!==route.story),elements:destination.elements};
  const stories = [...new Map(sourcePicker.sources.map(source=>[source.story_id,source.story_title])).entries()];
  const dialog = host.querySelector('#narrative-source-dialog');
  dialog.innerHTML = `<h2>${kind==='backdrop'?'Reference backdrop':'Import subscene'}</h2><form id="narrative-source-form">
    <label class="narrative-field">Source story<select id="source-story">${stories.map(([id,name])=>`<option value="${id}" ${id===route.story?'selected':''}>${esc(name)}</option>`).join('')}</select></label>
    <label class="narrative-field">Source scene and target<select id="source-target"></select></label>
    <label class="narrative-field">Source candidate<select id="source-candidate"></select></label>
    <div id="source-preview"></div><p class="error" id="source-picker-error" role="status"></p>
    ${attach ? '' : '<label class="narrative-field">New target title<input id="source-title" required></label><label><input id="source-copy-context" type="checkbox"> Copy source visual context as local overrides</label>'}
    <div class="narrative-actions"><button class="primary" id="source-apply">${attach?'Attach pinned source':kind==='backdrop'?'Create referenced backdrop':'Import subscene'}</button><button type="button" data-close="narrative-source-dialog">Cancel</button></div></form>`;
  if (kind === 'backdrop') { const copyContext=host.querySelector('#source-copy-context'); if(copyContext)copyContext.parentElement.hidden=true; }
  dialog.showModal();
  await populateSourceTargets();
}

async function populateSourceTargets() {
  const story = host.querySelector('#source-story').value;
  const targets = sourcePicker.sources.filter(source=>source.story_id===story);
  host.querySelector('#source-target').innerHTML = targets.map((source,index)=>`<option value="${source.target_id}">${esc(source.scene_title)} · ${esc(source.title)} · ${index+1}</option>`).join('');
  await populateSourceCandidates();
}

function chosenSource() {
  const source = sourcePicker.sources.find(source=>source.target_id===host.querySelector('#source-target').value);
  return source ? {story_id:source.story_id,scene_id:source.scene_id,target_id:source.target_id,candidate_id:host.querySelector('#source-candidate').value || null,destination_story_id:route.story} : null;
}

async function populateSourceCandidates() {
  const source = sourcePicker.sources.find(source=>source.target_id===host.querySelector('#source-target').value);
  const preferred = source ? preferredSource(source) : '';
  host.querySelector('#source-candidate').innerHTML = '<option value="">'+(sourcePicker.kind==='subscene'?'Text only / no image needed':'Choose a completed candidate')+'</option>'+(source?.candidates||[]).map(candidate=>`<option value="${candidate.id}" ${candidate.id===preferred?'selected':''}>${candidate.render_mode === 'final' ? 'Final' : 'Draft'} · Slot ${candidate.slot}${candidate.id===preferred?' · Selected':''}</option>`).join('');
  await previewNarrativeSource();
}

async function previewNarrativeSource() {
  const choice = chosenSource();
  const picker = sourcePicker;
  picker.preview = null;
  host.querySelector('#source-preview').innerHTML = '';
  host.querySelector('#source-picker-error').textContent = '';
  host.querySelector('#source-apply').disabled = true;
  if (!choice) {host.querySelector('#source-picker-error').textContent='No sources in another scene.';return;}
  if (picker.kind==='backdrop' && !choice.candidate_id) {host.querySelector('#source-picker-error').textContent='Choose a completed source candidate.';return;}
  const request = JSON.stringify(choice);
  const preview = await api('/api/narrative/sources/preview','POST',choice);
  if (sourcePicker!==picker || request!==JSON.stringify(chosenSource())) return;
  picker.preview = preview;
  host.querySelector('#source-preview').innerHTML = `${preview.candidate_id ? `<img class="narrative-source-preview" alt="Source candidate preview" src="/api/narrative/stories/${choice.story_id}/scenes/${choice.scene_id}/targets/${choice.target_id}/candidates/${preview.candidate_id}/image?universe_id=${encodeURIComponent(universe)}">` : ''}${sourceTextHtml(preview)}
    ${picker.kind==='subscene' ? `<h3>Imported elements</h3>${preview.current_inputs.elements.map((element,index)=>`<label class="narrative-field">${esc(element.name)}<select aria-label="Map imported ${esc(element.name)} ${index+1}" data-source-element="${element.id}"><option value="">Create independent local copy</option>${picker.elements.map((local,localIndex)=>`<option value="${local.id}">Use existing: ${esc(local.name)} · ${local.kind} ${localIndex+1}</option>`).join('')}</select></label>`).join('')}` : ''}`;
  const name = host.querySelector('#source-title');
  if (name) name.value = preview.title;
  host.querySelector('#source-apply').disabled = false;
}

function adaptationChanged() {
  detail.backdrop_adaptation = {...detail.backdrop_adaptation,operation:host.querySelector('#backdrop-operation').value,
    direction:host.querySelector('#backdrop-direction').value,expand_side:host.querySelector('#backdrop-expand-side').value,
    crop_enabled:host.querySelector('#backdrop-crop-enabled').value==='yes',
    crop:Object.fromEntries(['x','y','width','height'].map(key=>[key,Number(host.querySelector(`#backdrop-crop-${key}`).value)]))};
  delete detail.backdrop_adaptation.crop_notice;
  if(!imageEditor)dirty.add('backdrop_adaptation');
  scheduleSave();
  const preview=host.querySelector('#backdrop-crop-preview');if(preview)preview.hidden=true;
  sourceVisibility();drawCropBox();publishBoard();
}

function scenePreparationHtml(scene) {
  const input = (key, name, value, multiline = true) => `<label class="narrative-field" for="narrative-scene-${key}">${esc(name)}</label>${multiline
    ? `<textarea id="narrative-scene-${key}" data-scene-field="${key}">${esc(value)}</textarea>`
    : `<input id="narrative-scene-${key}" data-scene-field="${key}" value="${esc(value)}">`}`;
  return `<details class="narrative-card narrative-scene-preparation"><summary>Shared scene direction</summary><p class="narrative-muted">These inputs are shared by the scene's targets. Save them here without leaving the candidate board. Scene intent is planning context; target prompt writing uses the target's moment and effective shared visual settings.</p>
    ${input('title','Scene title',scene.title,false)}${input('intent','Scene intent',scene.intent)}
    ${input('canvas','Scene canvas',scene.canvas,false)}
    <label><input type="checkbox" data-scene-field="use_universe_style" ${scene.use_universe_style ? 'checked' : ''}> Use universe style</label>
    <fieldset class="narrative-radio-group"><legend>Universe style</legend><label><input type="radio" name="scene-universe-style" data-scene-field="universe_style_variant" value="canonical" ${scene.universe_style_variant==='canonical'?'checked':''}> Canonical</label><label><input type="radio" name="scene-universe-style" data-scene-field="universe_style_variant" value="environmental" ${scene.universe_style_variant==='environmental'?'checked':''}> Environmental</label></fieldset>
    <p class="narrative-muted">${esc(scene.universe_style?.text || 'No universe style set.')}</p>
    <button type="button" data-action="save">Save shared scene direction</button></details>`;
}

function renderTarget(targets, scene) {
  const backdrop = detail.kind === 'backdrop';
  const assembly = detail.kind === 'assembly';
  const hasImages = modeSlots().some(id => id && detail.candidates[id]?.image);
  root.innerHTML = `<h1 class="narrative-target-heading"><select id="narrative-target-select" aria-label="Scene page">${targetsWithAssemblyLast(targets).map(target=>`<option value="${target.id}" ${target.id === route.target ? 'selected' : ''}>${esc(target.title)} · ${title(target.kind)}</option>`).join('')}</select></h1>
    ${scenePreparationHtml(scene)}<details id="narrative-target-preparation" class="narrative-card narrative-direction-settings" ${hasImages ? '' : 'open'}><summary>Target preparation</summary><div>${sourcePanelHtml()}<section class="narrative-card"><h2>${backdrop ? 'Environment direction' : 'The moment'}</h2>
      <label>Universe style<select data-field="universe_style_variant"><option value="inherit" ${detail.universe_style_variant==='inherit'?'selected':''}>Inherit scene</option><option value="canonical" ${detail.universe_style_variant==='canonical'?'selected':''}>Canonical</option><option value="environmental" ${detail.universe_style_variant==='environmental'?'selected':''}>Environmental</option></select></label>
      ${label('title',detail.title,false)}${label('narrative',detail.narrative,true,backdrop ? 'Describe the environment' : 'Describe what is happening')}
      ${label('staging',detail.staging,true,backdrop ? 'Environment composition' : 'Interaction and staging')}${label('physical_context',detail.physical_context)}
      ${detail.kind === 'subscene' ? `<label><input type="checkbox" id="narrative-use_transparent_background" data-field="use_transparent_background" ${detail.use_transparent_background ? 'checked' : ''}> Use transparent background</label><p class="narrative-muted">Interview and prompt writing use transparency instead of visible scenery, including Setting. Camera, subject lighting and required supports still apply. Use Write Prompt or Update Prompt to refresh existing prompt text; Render sends your edited prompt exactly as entered.</p>` : ''}
      ${label('framing',detail.framing,true)}
      <div class="narrative-actions"><button aria-label="Save direction inputs" data-action="save">Save inputs</button><button class="danger" data-action="delete">Delete ${assembly ? 'assembly' : backdrop ? 'backdrop' : 'subscene'}</button></div></section>
    ${assembly ? `<section class="narrative-card"><h2>Scene text</h2><button data-action="scene-text-raw">Edit raw composite text draft</button></section>`+assemblyHtml() : `<section class="narrative-card"><h2>Participants and references</h2><div id="narrative-elements">${elementsHtml(detail.elements,true)}</div>
      <div class="narrative-actions"><button data-action="assign-elements">Assign scene elements</button><button data-action="new-element">New element / library reference</button></div></section>`}
    <details id="narrative-visual-context" class="narrative-card"><summary>Shared visual context</summary><p class="narrative-muted">Shared scene values apply to every target; enter a local override only for this target.</p><div class="narrative-visual-rows">${visualFields.map(key=>`<div class="narrative-visual-row"><div>${label(`override_${key}`,detail.visual_overrides[key] || '',true,title(key))}</div><div class="narrative-shared-row"><label class="narrative-field-group"><span>${title(key)} · Shared</span><textarea data-scene-field="${key}">${esc(scene[key] || '')}</textarea></label></div></div>`).join('')}</div><p class="narrative-muted">Style source: ${esc(detail.style_source || 'saved scene')}. Blank local values inherit the shared value.</p><button aria-label="Save visual inputs" data-action="save">Save inputs</button></details>
    <section class="narrative-card" id="narrative-interview-panel"><h2>Interview</h2>${detail.effective_models ? sceneModelControl('interview_model','Interview model') : ''}<p class="narrative-muted" id="narrative-interview-effective"></p><p id="narrative-interview-status" role="status" aria-live="polite"></p><div id="narrative-interview" class="narrative-history"></div>
    <label class="narrative-field" for="narrative-direction">Answer or direct a revision</label><textarea id="narrative-direction" placeholder="Describe what is happening, answer a question, or ask for a change."></textarea>
      ${detail.kind === 'subscene' ? `<label class="narrative-field" for="narrative-interview-image">Image for this interview</label><select id="narrative-interview-image" aria-describedby="narrative-interview-image-help"><option value="">None</option></select><small id="narrative-interview-image-help">Used for this turn only. Requires a vision-capable interview model.</small><div id="narrative-interview-image-preview"></div><p class="narrative-muted" id="narrative-interview-replay-image"></p>` : ''}
      <div class="narrative-actions"><button class="primary" data-action="interview">Continue interview</button><button data-action="rerun_interview">Re-run last interview</button><button data-action="restart_interview" title="Clear interview history and start again from current inputs">Restart interview</button></div><div id="narrative-interview-failure"></div><div id="narrative-pending-reviews"></div><p class="narrative-muted">Interview revisions are proposals until you Apply them. Answers are optional; edit directly or generate whenever you are ready. Restart interview clears the conversation and pending proposals, keeping your current inputs and images.</p></section></div>
    </details><div id="narrative-board-host"></div>
    <datalist id="narrative-model-options"></datalist><p id="narrative-model-error" class="error"></p>`;
  const targetTitle = root.querySelector('.narrative-target-heading');
  const preparation = root.querySelector('#narrative-target-preparation');
  const boardHost = root.querySelector('#narrative-board-host');
  const modelList = root.querySelector('#narrative-model-options');
  const modelError = root.querySelector('#narrative-model-error');
  const workspace = mountProductionWorkspace({root, title:targetTitle,
    preparation:[preparation, root.querySelector('.narrative-scene-preparation'), modelList, modelError],
    activity:[message], results:[boardHost]});
  const interviewPanel=root.querySelector('#narrative-interview-panel');
  if(interviewPanel)workspace.element.querySelector('.production-preparation-content').prepend(interviewPanel);
  workspace.setScope(JSON.stringify([universe,route.story,route.scene,route.target]), !hasImages);
  sourceVisibility();
  mountBoard();
  updateLive();
  void updateRenderSize();
  loadModels();
  if (assembly){renderLayers();void refreshSavedComposite().catch(error=>status('Preview unavailable: '+error.message,true));}
  const sourceImage = host.querySelector('#backdrop-source-image');
  if (sourceImage) { listen(sourceImage,'load',drawCropBox); drawCropBox(); }
}

function pendingInterviews() {
  return Object.values(detail.jobs).filter(job=>job.status === 'COMPLETE' && job.review?.status === 'pending');
}

function reviewChoices(job) {
  const key = `${universe}:${base()}:${job.id}`;
  if (!interviewChoices.has(key)) interviewChoices.set(key, Object.fromEntries(job.review.proposals.map(row=>[row.id, {action:row.scope === 'visual' ? 'override' : 'accept', explicit:false}])));
  return interviewChoices.get(key);
}

function openInterviewReview(id) {
  if (!detail.jobs[id]?.review || detail.jobs[id].review.status !== 'pending') return;
  interviewReviewId = id;
  renderInterviewReview();
  const dialog = host.querySelector('#narrative-interview-review');
  if (!dialog.open) dialog.showModal();
}

function renderInterviewReview() {
  const job = detail.jobs[interviewReviewId];
  if (!job?.review) return;
  const choices = reviewChoices(job);
  const review = job.review;
  host.querySelector('#narrative-interview-review').innerHTML = `<h2 id="interview-review-title">Review interview proposals</h2>
    <p class="narrative-muted">Choose whole-field replacements below. Nothing changes until Apply.</p>
    ${review.conflicts.length ? `<section><h3>Conflicts and resolutions</h3>${review.conflicts.map(text=>`<p>${esc(text)}</p>`).join('')}</section>` : ''}
    ${review.questions.length ? `<section><h3>Questions for the next interview</h3>${review.questions.map(text=>`<p>${esc(text)}</p>`).join('')}</section>` : ''}
    <div class="narrative-actions"><button data-review-bulk="override">Accept All (override)</button><button data-review-bulk="shared">Accept All (shared)</button><button data-review-bulk="reject">Reject All</button></div>
    <p class="narrative-muted">Bulk choices affect only rows you have not explicitly chosen.</p>
    ${review.proposals.map((row,index)=>`<article class="narrative-proposal" data-proposal-id="${row.id}"><h3>${esc(row.element_name ? row.element_name+' · Appearance notes' : title(row.field))}</h3>
      <p>${esc(row.reason)}</p>${row.scope === 'appearance' ? '<p class="narrative-muted">Shared appearance: affects every subscene using this element.</p>' : ''}
      ${row.scope === 'visual' ? `<p class="narrative-muted">Shared: ${esc(job.detail.inherited_context?.[row.field] || 'Not specified')}<br>Local override: ${esc(job.detail.visual_overrides?.[row.field] || 'None — inherits shared')}</p>` : ''}
      ${renderProposalComparison(row, esc, row.scope === 'visual' ? 'Old · Effective' : 'Old')}
      ${renderProposalDecisions(row.id, `${row.element_name || title(row.field)} proposal ${index+1}`, row.scope === 'visual' ? ['override','shared','reject'] : ['accept','reject'], choices[row.id].action, esc)}</article>`).join('') || '<p>No field changes proposed.</p>'}
    <div class="narrative-actions narrative-review-footer"><button class="primary" data-apply-interview="${job.id}">Apply</button><button data-close="narrative-interview-review">Close</button></div>
    <p id="narrative-interview-review-error" class="error" role="status"></p>`;
}

function refreshVisualContext() {
  const styleField=host.querySelector('[data-scene-field="style"]');
  if(styleField) styleField.title=`Style source: ${detail.style_source || 'saved scene'}`;
}

function updateLive() {
  if (disposed) return;
  const history = host.querySelector('#narrative-interview');
  if (!history) return;
  const jobs = Object.values(detail.jobs);
  const imagePicker = host.querySelector('#narrative-interview-image');
  if (imagePicker) {
    const candidates = Object.entries(detail.candidates).filter(([,candidate])=>candidate.status === 'COMPLETE' && candidate.image);
    if (interviewImage && !candidates.some(([id])=>id === interviewImage)) interviewImage = '';
    const options = '<option value="">None</option>' + candidates.map(([id,candidate])=>`<option value="${esc(id)}">Slot ${candidate.slot}</option>`).join('');
    if (imagePicker.innerHTML !== options) imagePicker.innerHTML = options;
    imagePicker.value = interviewImage;
    const preview = host.querySelector('#narrative-interview-image-preview');
    const previewHtml = interviewImage ? `<img class="narrative-source-preview" alt="Selected interview image" src="${esc(artifactUrl(`candidates/${interviewImage}/image`))}">` : '';
    if (preview.innerHTML !== previewHtml) preview.innerHTML = previewHtml;
    const lastInterview = jobs.filter(job=>job.kind==='interview' && !job.interview_history_cleared).at(-1);
    host.querySelector('#narrative-interview-replay-image').textContent = lastInterview?.interview_evidence ? `Re-run last interview resends its original image from slot ${lastInterview.interview_evidence.slot}.` : '';
  }
  refreshVisualContext();
  const pending = pendingInterviews();
  host.querySelector('#narrative-pending-reviews').innerHTML = pending.map(job=>{const index=jobs.filter(item=>item.kind==='interview').findIndex(item=>item.id===job.id)+1;return `<button aria-label="Review interview proposals ${index}" data-interview-review="${job.id}">Review interview proposals · ${job.review.proposals.length} changes</button>`;}).join('');
  const signatureHistory = JSON.stringify([detail.interview, jobs.filter(job=>job.kind!=='image').map(job=>[job.id,job.status,job.result,job.review?.status])]);
  if (signatureHistory !== historySignature) {
    const replies = detail.interview.filter(item=>item.role === 'assistant').length;
    const newReply = Boolean(historySignature) && replies > interviewReplies;
    interviewReplies = replies;
    historySignature = signatureHistory;
    history.innerHTML = detail.interview.map(item=>`<article class="narrative-history-entry"><p><strong>${item.role === 'user' ? 'You' : `Illustrator · ${esc(modelName(item.provenance))}`}</strong><br>${esc(item.text || (item.draft ? 'Draft updated.' : item.role === 'assistant' ? 'Interview proposals received.' : 'Continue the interview.'))}</p>${item.visual_findings ? `<p><strong>Visual findings · slot ${esc(item.image_slot)} at the time</strong><br>${esc(item.visual_findings)}</p>` : ''}${(item.conflicts || []).map(text=>`<p>${esc(text)}</p>`).join('')}${item.draft ? `<details><summary>Generated draft</summary><dl>${Object.entries(item.draft).map(([key,value])=>`<dt>${title(key)}</dt><dd>${esc(value)}</dd>`).join('')}</dl></details>` : ''}</article>`).join('');
    if (newReply) {
      const latest = history.lastElementChild;
      latest.classList.add('narrative-new-reply');
      history.scrollTop = latest.offsetTop;
      const notice = host.querySelector('#narrative-interview-status');
      notice.textContent = 'New interview proposals received — ready for review.';
      notice.className = 'narrative-complete';
      if (pending.length) openInterviewReview(pending.at(-1).id);
    }
  }
  host.querySelector('#narrative-interview-effective').textContent = 'Next run: ' + (detail.effective_models?.effective?.interview_model || modelOptions.model);
  const working = jobs.filter(job => isNarrativeActive(job.status));
  const llmWorking = llmSubmitting || working.some(job => job.kind !== 'image');
  for (const button of root.querySelectorAll('[data-action*="interview"]')) {
    if (['interview','rerun_interview','restart_interview'].includes(button.dataset.action)) button.disabled = busy || llmWorking;
  }
  const interviewJob = working.find(job=>job.kind === 'interview');
  if (interviewJob) {
    const notice = host.querySelector('#narrative-interview-status');
    notice.textContent = `Interview ${interviewJob.status.toLowerCase()} · Waiting for an answer…`;
    notice.className = 'narrative-pending';
  } else if (host.querySelector('#narrative-interview-status').className === 'narrative-pending') {
    host.querySelector('#narrative-interview-status').textContent = '';
    host.querySelector('#narrative-interview-status').className = '';
  }
  const lastInterview = jobs.filter(job => job.kind === 'interview').at(-1);
  const failure = host.querySelector('#narrative-interview-failure');
  failure.innerHTML = lastInterview?.status === 'FAILED' ? '<p class="error">' + esc(lastInterview.error) + '</p><button data-retry-job="' + esc(lastInterview.id) + '">Retry</button>' : '';
  publishBoard();
}

function mergeTarget(updated) {
  if(imageEditor)return;
  const previousRatio = boardRatio();
  revision++;
  if (dirty.has('layers') || layerDrag || brush) updated.layers = detail.layers;
  if (dirty.has('backdrop_adaptation') || cropDrag) updated.backdrop_adaptation = detail.backdrop_adaptation;
  for (const key of targetFields) {
    const field = root.querySelector(`[data-field="${key}"]`);
    if (field && !dirty.has(key) && (document.activeElement !== field || field.disabled)) {
      if (field.type === 'checkbox') field.checked = updated[key];
      else field.value = updated[key];
    }
  }
  for (const key of visualFields) {
    const field = root.querySelector(`[data-field="override_${key}"]`);
    if (field && !dirty.has(`override_${key}`) && document.activeElement !== field) field.value = updated.visual_overrides[key] || '';
  }
  if (JSON.stringify(detail.elements) !== JSON.stringify(updated.elements)) {
    const list = root.querySelector('#narrative-elements');
    if (list) list.innerHTML = elementsHtml(updated.elements,true);
  }
  detail = updated;
  if (previousRatio !== boardRatio()) void updateRenderSize();
  renderPlacement();
  updateLive();
}

async function save(editorCommit=false) {
  if(imageEditor && !editorCommit)return;
  clearTimeout(saveTimer);
  if (!detail || (!dirty.size && !sceneDirty.size)) { await saveChain; return; }
  const url = base();
  const epoch = boardEpoch;
  const payload = {};
  if (route.story && !route.scene && detail.continuity) payload.revision = detail.revision;
  const changed = [...dirty];
  const scenePayload = {};
  const changedScene = [...sceneDirty];
  for (const key of changedScene) {
    const field = root.querySelector(`[data-scene-field="${key}"]`);
    if (field) scenePayload[key] = fieldValue(field);
  }
  for (const key of changed) {
    if (key === 'layers') { payload.layers = structuredClone(detail.layers); continue; }
    if (key === 'backdrop_adaptation') { payload.backdrop_adaptation = structuredClone(detail.backdrop_adaptation); continue; }
    if (boardDrafts.has(key)) { payload[key] = boardDrafts.get(key); continue; }
    if (key.startsWith('override_')) continue;
    const field = root.querySelector(`[data-field="${key}"]`);
    if (field) payload[key] = fieldValue(field);
  }
  if (changed.some(key=>key.startsWith('override_'))) {
    payload.visual_overrides = Object.fromEntries(visualFields.map(key=>[key,root.querySelector(`[data-field="override_${key}"]`).value]));
  }
  const operation = saveChain.catch(()=>{}).then(async()=>{
    let savedScene = null;
    if (Object.keys(scenePayload).length) savedScene = await api(`/api/narrative/stories/${route.story}/scenes/${route.scene}`,'PATCH',scenePayload);
    const updated = Object.keys(payload).length ? await api(url,'PATCH',payload)
      : savedScene && route.target ? await api(url) : detail;
    if (boardEpoch !== epoch || disposed) return;
    if (savedScene) {
      sceneDetail = savedScene;
      for (const key of changedScene) {
        const field = root.querySelector(`[data-scene-field="${key}"]`), value = scenePayload[key];
        if (field && String(fieldValue(field)) === String(value)) sceneDirty.delete(key);
      }
      for (const [key,value] of Object.entries(scenePayload)) {
        const field = root.querySelector(`[data-scene-field="${key}"]`);
        if (field && !sceneDirty.has(key) && document.activeElement !== field) {
          if (field.type === 'checkbox') field.checked = value;
          else if (field.type === 'radio') root.querySelectorAll(`input[name="${CSS.escape(field.name)}"]`).forEach(option => { option.checked = option.value === value; });
          else field.value = value;
        }
      }
    }
    const pendingLayers = dirty.has('layers') && JSON.stringify(detail.layers) !== JSON.stringify(payload.layers) ? detail.layers : null;
    const pendingAdaptation = dirty.has('backdrop_adaptation') && JSON.stringify(detail.backdrop_adaptation) !== JSON.stringify(payload.backdrop_adaptation) ? detail.backdrop_adaptation : null;
    for (const key of changed) {
      if (key === 'layers') { if (!pendingLayers) dirty.delete(key); continue; }
      if (key === 'backdrop_adaptation') { if (!pendingAdaptation) dirty.delete(key); continue; }
      const field = root.querySelector(`[data-field="${key}"]`);
      const value = key.startsWith('override_') ? payload.visual_overrides[key.slice(9)] : payload[key];
      if (boardDrafts.has(key) && boardDrafts.get(key) === value) { boardDrafts.delete(key); dirty.delete(key); }
      else if (field && String(fieldValue(field)) === String(value)) dirty.delete(key);
    }
    revision++;
    if (updated !== detail) Object.assign(detail,updated);
    if (detail.effective_models) refreshSceneModelControls();
    if (pendingLayers) detail.layers = pendingLayers;
    if (pendingAdaptation) detail.backdrop_adaptation = pendingAdaptation;
    const option = root.querySelector(`#narrative-target-select option[value="${updated.id}"]`);
    if (option) option.textContent = `${updated.title} · ${title(updated.kind)}`;
    status(dirty.size || sceneDirty.size ? 'Saving changes…' : 'Saved');
    if (route.target) { renderPlacement(); updateLive(); }
  });
  saveChain = operation;
  await operation;
}

async function poll(refreshIdle = false) {
  if (imageEditor || disposed || !board || document.hidden || pollBusy || busy) return;
  const working = llmSubmitting || detail.luna_review?.status === 'RUNNING' ||
    Object.values(detail.jobs).some(job => isNarrativeActive(job.status));
  if (!working && !refreshIdle) return;
  const epoch = boardEpoch, observed = revision, url = base();
  const current = () => !disposed && epoch === boardEpoch && revision === observed && !busy;
  pollBusy = true;
  try {
    if (!refreshIdle) {
      const progress = await api(url + '/progress');
      if (!current()) return;
      const changed = progress.jobs.filter(job => detail.jobs[job.id]?.status !== job.status);
      const slots = (progress.slots || []).filter(slot => {
        const candidate = detail.candidates[slot.candidate_id];
        return detail.slots[slot.slot - 1] === slot.candidate_id && candidate?.job_id === slot.job_id && candidate.status !== slot.status;
      });
      if ((detail.luna_review?.status || '') === (progress.luna_review?.status || '') &&
          changed.every(job => detail.jobs[job.id] && isNarrativeActive(job.status)) &&
          slots.every(slot => isNarrativeActive(slot.status))) {
        for (const job of changed) detail.jobs[job.id].status = job.status;
        for (const slot of slots) detail.candidates[slot.candidate_id].status = slot.status;
        if (changed.length || slots.length) updateLive();
        return;
      }
    }
    const updated = await api(url);
    if (current()) mergeTarget(updated);
  } catch (error) { if (current()) status(error.message, true); }
  finally { pollBusy = false; }
}

async function start(actionName, count = 1, slot, retryJobId, renderMode = 'draft', expectedCandidateId) {
  const epoch = boardEpoch;
  await save();
  if (disposed || epoch !== boardEpoch) throw Error('The target is no longer open.');
  const direction = host.querySelector('#narrative-direction');
  const replay = actionName.startsWith('rerun_') ? Object.values(detail.jobs).filter(job=>actionName==='rerun_interview' ? job.kind==='interview' && !job.interview_history_cleared : ['synthesize','generate'].includes(job.kind)).at(-1) : null;
  if (actionName.startsWith('rerun_') && !replay) throw new Error('Run an interview or write a prompt first.');
  llmSubmitting = actionName !== 'render';
  updateLive();
  let result;
  try {
    result = await api(base()+'/jobs','POST',{action:actionName,count, ...(['generate','render'].includes(actionName) ? {render_mode:renderMode,...(detail.kind==='subscene' ? {aspect_ratio:boardRatio()} : {})} : {}), ...(slot ? {slot, expected_candidate_id:expectedCandidateId ?? null} : {}),...(replay ? {job_id:replay.id} : {}),...(retryJobId ? {retry_job_id:retryJobId} : {}),...(['interview','restart_interview'].includes(actionName) && interviewImage ? {interview_candidate_id:interviewImage} : {}),message:direction?.value || ''});
  } finally { llmSubmitting = false; updateLive(); }
  if (disposed || epoch !== boardEpoch) throw Error('The target is no longer open.');
  if (['interview','restart_interview'].includes(actionName)) interviewImage = '';
  mergeTarget(result);
  if (['interview','restart_interview'].includes(actionName) && direction) direction.value = '';
  const lastJob = Object.values(result.jobs).at(-1);
  if (lastJob?.status === 'FAILED') throw Error(lastJob.error);
  return result;
}

async function editElement(id) {
  await save();
  const scene = await api(`/api/narrative/stories/${route.story}/scenes/${route.scene}`);
  elementDraft = id ? {...scene.elements.find(item=>item.id===id)} : {name:'',kind:'subject',asset_id:'',appearance:'',reference_role:'appearance'};
  const dialog = host.querySelector('#element-dialog');
  dialog.innerHTML = `<h2>${id ? 'Edit' : 'New'} element</h2><form id="element-form">
    <label class="narrative-field">Name<input name="name" required value="${esc(elementDraft.name)}"></label>
    <label class="narrative-field">Type<select name="kind">${['subject','prop','environment'].map(kind=>`<option ${kind===elementDraft.kind ? 'selected' : ''}>${kind}</option>`).join('')}</select></label>
    <label class="narrative-field" for="element-appearance">Appearance notes<textarea id="element-appearance" name="appearance" aria-describedby="element-appearance-help">${esc(elementDraft.appearance)}</textarea></label><small id="element-appearance-help" class="narrative-field-help">${esc(scene.field_purposes.appearance)}</small>
    <label class="narrative-field">Reference role<select name="reference_role">${['appearance','costume','object shape','environment','style'].map(role=>`<option ${role===elementDraft.reference_role ? 'selected' : ''}>${role}</option>`).join('')}</select></label>
    <label class="narrative-field">Reusable study<select name="study_id"><option value="">No linked study</option></select></label>
    <p id="element-reference-label"></p>
    <div class="narrative-reference-preview"><img id="element-reference-thumbnail" alt="Selected element reference preview" hidden><div class="narrative-actions"><button type="button" id="choose-reference">Choose from Image Inventory</button><button type="button" id="modify-reference" ${elementDraft.asset_id || elementDraft.reference_key ? '' : 'disabled'}>Modify reference</button><button type="button" id="remove-reference">Remove reference</button></div></div>
    <div class="narrative-reference-import"><div id="element-reference-input-zone" aria-label="Import a scene element reference"></div>
      <label>Inventory label<input id="element-reference-import-label" maxlength="200" value="${esc(elementDraft.name)}"></label>
      <img id="element-reference-preview" alt="New reference image preview" hidden>
      <button type="button" id="element-reference-import" disabled>Import to Image Inventory</button>
      <p id="element-reference-import-status" role="status"></p>
      <label hidden>Reference image file<input id="element-reference-file" type="file" accept="image/png,image/jpeg,image/webp,image/gif"></label></div>
    <div class="narrative-actions"><button class="primary">Save element</button><button type="button" data-close="element-dialog">Cancel</button></div></form>`;
  if (id) {
    const studies = await api(`/api/narrative-studies?universe_id=${encodeURIComponent(universe)}`);
    const picker = dialog.querySelector('[name="study_id"]');
    picker.innerHTML += studies.studies.map(study=>`<option value="${study.id}" ${study.id===elementDraft.study_id?'selected':''}>${esc(study.title)} · ${esc(study.kind)}</option>`).join('');
  }
  dialog.showModal();
  updateElementReference();
  const referenceFile = dialog.querySelector('#element-reference-file');
  const referenceZone = dialog.querySelector('#element-reference-input-zone');
  const referenceImport = dialog.querySelector('#element-reference-import');
  const referenceLabel = dialog.querySelector('#element-reference-import-label');
  const referencePreview = dialog.querySelector('#element-reference-preview');
  const referenceStatus = dialog.querySelector('#element-reference-import-status');
  let previewUrl = '';
  dialog.querySelector('#modify-reference').addEventListener('click', async () => {
    const draft = elementDraft, savedRoute = {...route}, selectedUniverse = universe;
    const selector = draft.reference_key ? {reference_key:draft.reference_key} : {asset_id:draft.asset_id};
    try {
      await window.ZetImageEditor.open({universe:selectedUniverse, source:selector,
        label:`${draft.reference?.label || draft.name || 'Reference image'} - edited`,
        isCurrent:()=>!disposed && elementDraft===draft && dialog.open
          && route.scene===savedRoute.scene && universe===selectedUniverse
          && (draft.reference_key ? draft.reference_key===selector.reference_key : draft.asset_id===selector.asset_id),
        onSaved:(asset)=>{
          draft.asset_id=asset.asset_id; draft.reference_key='';
          draft.reference={asset_id:asset.asset_id,label:asset.label};
          updateElementReference('Edited copy saved.');
          referenceStatus.textContent='Edited copy saved to Inventory. Save element to use it in assigned subscenes.';
        }});
    } catch (error) { status(error.message,true); }
  });
  window.ZetImageInput?.attach(referenceZone, referenceFile, {inventoryButton:dialog.querySelector('#choose-reference')});
  referenceFile.addEventListener('change', () => {
    const file = referenceFile.files?.[0];
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = file ? URL.createObjectURL(file) : '';
    referencePreview.hidden = !file;
    if (file) {
      referencePreview.src = previewUrl;
      if (!referenceLabel.value.trim()) referenceLabel.value = file.name.replace(/\.[^.]+$/, '');
    }
    referenceImport.disabled = !file;
    referenceStatus.textContent = file ? 'Ready to import. The element keeps its current reference until saved.' : '';
  });
  referenceImport.addEventListener('click', async () => {
    const targetDraft = elementDraft;
    const file = referenceFile.files?.[0], label = referenceLabel.value.trim();
    if (!file || !label) { referenceStatus.textContent = 'Choose an image and enter its Inventory label.'; return; }
    referenceImport.disabled = true;
    referenceStatus.textContent = 'Importing image to Image Inventory…';
    try {
      const payload = await window.ZetInventory.create(universe, () => !disposed && dialog.open && elementDraft === targetDraft).importImage(label, file);
      if (!payload.asset?.asset_id) throw Error('Import succeeded but returned no image identity.');
      if (!dialog.open || elementDraft !== targetDraft) return;
      elementDraft.asset_id = payload.asset.asset_id;
      elementDraft.reference_key = '';
      elementDraft.reference = {asset_id:payload.asset.asset_id,label};
      updateElementReference(`${label} · Imported and selected.`);
      referenceStatus.textContent = payload.message || 'Imported image selected. Save the element to use it.';
    } catch (error) {
      referenceStatus.textContent = error.message;
      referenceImport.disabled = !referenceFile.files?.[0];
    }
  });
  dialog.addEventListener('close', () => { if (previewUrl) URL.revokeObjectURL(previewUrl); }, {once:true});
}

function updateElementReference(prefix = '') {
  const dialog = host.querySelector('#element-dialog');
  if (!dialog?.open) return;
  const assetId = elementDraft.asset_id || elementDraft.reference?.asset_id || '';
  const selector = elementDraft.reference_key ? `Current reference: ${elementDraft.reference?.label || elementDraft.reference_key}` : assetId ? 'Reference image attached' : 'Text only — no reference image';
  const label = dialog.querySelector('#element-reference-label');
  const thumbnail = dialog.querySelector('#element-reference-thumbnail');
  const modify = dialog.querySelector('#modify-reference');
  label.textContent = `${prefix ? prefix + ' · ' : ''}${selector}${assetId && !elementDraft.reference_key ? ' · Save element to use this reference.' : ''}`;
  thumbnail.hidden = !assetId;
  thumbnail.src = assetId ? assetUrl(assetId) : '';
  modify.disabled = !assetId && !elementDraft.reference_key;
}

async function librarySearch() {
  const query = host.querySelector('#library-query').value;
  const assets = await api('/api/narrative/library?q='+encodeURIComponent(query));
  host.querySelector('#library-results').innerHTML = assets.map(asset=>`<button type="button" aria-label="${esc(asset.label)}${asset.reference_key ? ` · ${esc(asset.reference_key)}` : ` · ${esc(asset.asset_id)}`}" data-library-asset="${esc(asset.asset_id)}" data-label="${esc(asset.label)}" data-reference-key="${esc(asset.reference_key || '')}"><img src="${esc(assetUrl(asset.asset_id))}" alt=""><span>${esc(asset.label)}</span><small>${esc(asset.reference_key || asset.asset_id)}</small></button>`).join('') || '<p>No matching images.</p>';
}

async function assignElements() {
  await save();
  const scene = await api(`/api/narrative/stories/${route.story}/scenes/${route.scene}`);
  const dialog = host.querySelector('#membership-dialog');
  dialog.innerHTML = `<h2>Assign elements to ${esc(detail.title)}</h2><form id="membership-form"><div class="narrative-membership-list">${scene.elements.map((element,index)=>`<label class="narrative-membership-row"><input type="checkbox" name="element" aria-label="${esc(element.kind)} ${esc(element.name)} ${index+1}" value="${element.id}" ${detail.element_ids.includes(element.id) ? 'checked' : ''}> <span>${esc(element.name)} · ${esc(element.kind)}</span></label>`).join('') || '<p>Create an element first.</p>'}</div><div class="narrative-actions"><button class="primary">Save assignments</button><button type="button" data-close="membership-dialog">Cancel</button></div></form>`;
  dialog.showModal();
}

listen(host,'input',event=>{
  if (event.target.id==='backdrop-link-mode') return;
  if (event.target.id==='backdrop-crop-zoom') {setRatioCrop(Number(event.target.value));updateLive();return;}
  if (event.target.id==='backdrop-crop-enabled' && event.target.value==='yes' && !detail.backdrop_adaptation.crop_enabled
      && detail.backdrop_adaptation.crop.width===detail.source_snapshot.image_width
      && detail.backdrop_adaptation.crop.height===detail.source_snapshot.image_height) {setRatioCrop();updateLive();return;}
  if (event.target.dataset.sceneField) {
    sceneDirty.add(event.target.dataset.sceneField);
    status('Saving shared scene direction…'); scheduleSave(); return;
  }
  if (event.target.dataset.adaptation || event.target.dataset.crop) { adaptationChanged();updateLive();return; }
  if (event.target.dataset.layerField) {
    const key=event.target.dataset.layerField;
    if (['candidate_id','role','fit','cutout','visible'].includes(key)) return;
    const layer=detail.layers.find(item=>item.id===event.target.dataset.layer); if(layer.role==='base' && layer.fit!=='manual') { const img=host.querySelector(`[data-drag-layer="${layer.id}"] img`); if(!manualBackdrop(layer,img)) return; } layer[key]=Number(event.target.value);
    layersChanged();renderPlacement();return;
  }
  if (!event.target.dataset.field) return;
  dirty.add(event.target.dataset.field);
  status('Saving changes…'); scheduleSave();
  if(route.target) updateLive();
});

listen(host,'change',event=>{
  if(event.target.id==='wizard-resume'&&event.target.value){navigate({wizard:event.target.value}).catch(error=>status(error.message,true));return;}
  if (event.target.matches('#storyboard-form input[type=file]')) {
    delete host.dataset.storyboardContent;
    delete host.dataset.storyboardDigest;
    host.querySelector('#storyboard-import').disabled = true;
    host.querySelector('#storyboard-preview').hidden = true;
    host.querySelector('#storyboard-status').textContent = 'Review the selected file before importing.';
    return;
  }
  if (event.target.dataset.sceneField) {
    sceneDirty.add(event.target.dataset.sceneField);
    status('Saving shared scene direction…'); scheduleSave(); return;
  }
  if (event.target.matches('[data-proposal-choice]')) {
    const choices = reviewChoices(detail.jobs[interviewReviewId]);
    choices[event.target.dataset.proposal] = {action:event.target.value, explicit:true};
    return;
  }
  if (event.target.id==='assembly-active-layer') { activeLayer=event.target.value; renderPlacement(); return; }
  if (event.target.id==='narrative-interview-image') {interviewImage=event.target.value;updateLive();return;}
  if (event.target.id==='backdrop-link-mode') {const mode=event.target.value;action(async()=>{await save();await api(base(),'PATCH',{backdrop_link_mode:mode});await loadPage();});return;}
  if (event.target.id==='source-story') {populateSourceTargets().catch(error=>status(error.message,true));return;}
  if (event.target.id==='source-target') {populateSourceCandidates().catch(error=>status(error.message,true));return;}
  if (event.target.id==='source-candidate') {previewNarrativeSource().catch(error=>status(error.message,true));return;}
  if (event.target.dataset.layerField) {
    const layer=detail.layers.find(item=>item.id===event.target.dataset.layer),key=event.target.dataset.layerField;
    if(key==='fit' && event.target.value==='manual' && layer.fit!=='manual') { const img=host.querySelector(`[data-drag-layer="${layer.id}"] img`); if(!manualBackdrop(layer,img)) { status('Select the backdrop and wait for its image to load.',true); event.target.value=layer.fit; return; } }
    layer[key]=key==='visible'?event.target.checked:['candidate_id','role','fit','cutout'].includes(key)?event.target.value:Number(event.target.value);
    if(key==='candidate_id') layer.strokes=[];
    if(key==='role') layer.cutout=layer.role==='base'?'opaque':'auto';
    layersChanged();if(imageEditor){renderPlacement();return;}action(async()=>{await save();renderLayers();});return;
  }
  if (event.target.id !== 'narrative-target-select') return;
  const target = event.target.value;
  action(async()=>{
    try { await navigate({...route,target}); }
    catch (error) { event.target.value = route.target; throw error; }
  });
});

listen(host,'click',event=>{
  const button = event.target.closest('button,a');
  if (!button) return;
  if (button.id === 'wizard-create') {
    action(async()=>{const value=await api('/api/narrative/story-wizards','POST',{title:host.querySelector('#wizard-title').value,brief:host.querySelector('#wizard-brief').value});await navigate({wizard:value.id});});return;
  }
  if (button.id === 'wizard-save') {
    action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const revision=Number(host.querySelector('#wizard-revision').dataset.revision);const draft=host.querySelector('#wizard-json');const spec=JSON.parse(draft.value);const current=await api(`/api/narrative/story-wizards/${id}`);const value=await api(`/api/narrative/story-wizards/${id}`,'PUT',{revision,title:spec.title,brief:spec.brief,constraints:current.constraints,scenes:spec.scenes,sources:{studies:JSON.parse(host.querySelector('#wizard-studies').value),story:host.querySelector('#wizard-source-story').value,scene_mappings:JSON.parse(host.querySelector('#wizard-scene-mappings').value)}});host.querySelector('#wizard-revision').dataset.revision=value.revision;host.querySelector('#wizard-revision').textContent=`Revision ${value.revision}`;draft.dataset.savedValue=draft.value;host.querySelector('#wizard-status').textContent=JSON.stringify(value.validation,null,2);});return;
  }
  if (button.id === 'wizard-sequence' || button.id === 'wizard-develop') {
    action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const revision=Number(host.querySelector('#wizard-revision').dataset.revision);const scope=button.id==='wizard-sequence'?'sequence':'scene';const scene_key=host.querySelector('#wizard-scene').value;const value=await api(`/api/narrative/story-wizards/${id}/generate`,'POST',{revision,scope,scene_key,direction:host.querySelector('#wizard-direction').value});await loadPage();host.querySelector('#wizard-status').textContent=JSON.stringify(value.pending?.status==='RUNNING'?'Proposal is running.':value.pending?.questions||'Proposal ready for review.',null,2);});return;
  }
  if (button.id === 'wizard-context') { action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const current=await api(`/api/narrative/story-wizards/${id}`);const sources={studies:JSON.parse(host.querySelector('#wizard-studies').value),story:host.querySelector('#wizard-source-story').value,scene_mappings:JSON.parse(host.querySelector('#wizard-scene-mappings').value)};const saved=await api(`/api/narrative/story-wizards/${id}`,'PUT',{revision:current.revision,title:current.title,brief:current.brief,constraints:current.constraints,scenes:current.scenes,sources});host.querySelector('#wizard-revision').dataset.revision=saved.revision;const context=await api(`/api/narrative/story-wizards/${id}/context`);host.querySelector('#wizard-status').textContent=JSON.stringify(context,null,2);});return; }
  if (button.id === 'wizard-accept' || button.id === 'wizard-reject') {
    action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const value=await api(`/api/narrative/story-wizards/${id}`);await api(`/api/narrative/story-wizards/${id}/resolve`,'POST',{revision:value.revision,attempt_id:value.pending.attempt_id,accept:button.id==='wizard-accept'});await loadPage();});return;
  }
  if (button.id === 'wizard-cancel' || button.id === 'wizard-retry') { action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const value=await api(`/api/narrative/story-wizards/${id}`);await api(`/api/narrative/story-wizards/${id}/${button.id==='wizard-cancel'?'cancel':'retry'}`,'POST',{revision:value.revision,attempt_id:value.pending.attempt_id});await loadPage();});return; }
  if (button.id === 'wizard-answer-submit') {
    action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const value=await api(`/api/narrative/story-wizards/${id}`);await api(`/api/narrative/story-wizards/${id}/answer`,'POST',{revision:value.revision,attempt_id:value.pending.attempt_id,answer:host.querySelector('#wizard-answer').value});await loadPage();});return;
  }
  if (button.id === 'wizard-publication-review') { action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const draft=host.querySelector('#wizard-json');if(draft.value!==draft.dataset.savedValue)throw new Error('Save the storyboard draft before reviewing publication mappings.');const revision=Number(host.querySelector('#wizard-revision').dataset.revision);const value=await api(`/api/narrative/story-wizards/${id}/publication/review`,'PUT',{revision,elements:JSON.parse(host.querySelector('#wizard-publication-mappings').value),continuity:JSON.parse(host.querySelector('#wizard-publication-continuity').value)});await loadPage();host.querySelector('#wizard-status').textContent=JSON.stringify(value,null,2);});return;}
  if (button.id === 'wizard-publish' || button.id === 'wizard-publish-resume' || button.id === 'wizard-publish-keep') { action(async()=>{const id=new URLSearchParams(location.search).get('wizard');if(button.id==='wizard-publish-keep'){const current=await api(`/api/narrative/story-wizards/${id}/publication`);await api(`/api/narrative/story-wizards/${id}/publication/keep-partial`,'POST',{digest:current.digest});}else{if(button.id==='wizard-publish'){const draft=host.querySelector('#wizard-json');if(draft.value!==draft.dataset.savedValue)throw new Error('Save the storyboard draft before publishing it.');}const current=await api(`/api/narrative/story-wizards/${id}`);let revision=Number(host.querySelector('#wizard-revision').dataset.revision);if(button.id==='wizard-publish'){const reviewed=await api(`/api/narrative/story-wizards/${id}/publication/review`,'PUT',{revision,elements:JSON.parse(host.querySelector('#wizard-publication-mappings').value),continuity:JSON.parse(host.querySelector('#wizard-publication-continuity').value)});revision=reviewed.revision;host.querySelector('#wizard-revision').dataset.revision=revision;}const preview=await api(`/api/narrative/story-wizards/${id}/publication/preview`,'POST',{revision});const result=await api(`/api/narrative/story-wizards/${id}/publication/apply`,'POST',{revision,digest:preview.digest});if(result.url){location.href=result.url;return;}}await loadPage();});return;}
  if (button.id === 'wizard-preview' || button.id === 'wizard-export') {
    if(button.id==='wizard-export'){const id=new URLSearchParams(location.search).get('wizard');const revision=Number(host.querySelector('#wizard-revision').dataset.revision);const link=document.createElement('a');link.href=`/api/narrative/story-wizards/${id}/export?revision=${revision}&universe_id=${encodeURIComponent(universe)}`;link.download=`storyboard-${id.slice(0,8)}.json`;document.body.append(link);link.click();link.remove();return;}
    action(async()=>{const id=new URLSearchParams(location.search).get('wizard');const revision=Number(host.querySelector('#wizard-revision').dataset.revision);const value=await api(`/api/narrative/story-wizards/${id}/preview`,'POST',{revision});host.querySelector('#wizard-status').textContent=JSON.stringify(value,null,2);});return;
  }
  if (button.dataset.fullscreenImage) {
    const images = [...(button.closest('[data-fullscreen-set]')?.querySelectorAll('button[data-fullscreen-image]') || [])]
      .map(item=>({src:item.dataset.fullscreenImage,alt:item.dataset.fullscreenAlt}));
    window.ZetOpenFullscreenImage(button.dataset.fullscreenImage,button.dataset.fullscreenAlt,{images});
    return;
  }
  if (button.dataset.clearModel) {
    const key = button.dataset.clearModel;
    const field = root.querySelector(`#narrative-${key}`);
    if (field) { field.value = ''; field.dispatchEvent(new Event('input', {bubbles:true})); }
    return;
  }
  if (button.dataset.close) { document.getElementById(button.dataset.close).close(); return; }
  if (button.dataset.moveScene) {
    const from = detail.scenes.findIndex(scene => scene.id === button.dataset.moveScene);
    const to = from + Number(button.dataset.direction);
    if (from < 0 || to < 0 || to >= detail.scenes.length) return;
    action(async()=>{
      await save();
      const scenes = [...detail.scenes];
      [scenes[from], scenes[to]] = [scenes[to], scenes[from]];
      await api(base(),'PATCH',{scene_ids:scenes.map(scene=>scene.id)});
      detail.scenes = scenes;
      renderStoryScenes(scenes);
      root.querySelector(`[data-move-scene="${scenes[to].id}"][data-direction="${button.dataset.direction}"]`)?.focus();
      status('Scene order saved');
    });
    return;
  }
  if (button.dataset.interviewReview) { openInterviewReview(button.dataset.interviewReview); return; }
  if (button.dataset.reviewBulk) {
    const job = detail.jobs[interviewReviewId], choices = reviewChoices(job);
    for (const row of job.review.proposals) if (!choices[row.id].explicit) choices[row.id].action = button.dataset.reviewBulk === 'reject' ? 'reject' : row.scope === 'visual' ? button.dataset.reviewBulk : 'accept';
    renderInterviewReview(); return;
  }
  if (button.dataset.applyInterview) {
    action(async()=>{
      const job = detail.jobs[button.dataset.applyInterview];
      const choices = Object.fromEntries(Object.entries(reviewChoices(job)).map(([id,choice])=>[id,choice.action]));
      await save();
      mergeTarget(await api(base()+'/interview-review','POST',{job_id:job.id, choices}));
      host.querySelector('#narrative-interview-review').close();
      interviewReviewId = null;
      status('Interview choices applied');
    });
    return;
  }
  if (button.id === 'new-story-button') {
    host.querySelector('#new-narrative-story').reset();
    host.querySelector('#story-dialog').showModal(); return;
  }
  if (button.id === 'storyboard-button') {
    host.querySelector('#storyboard-form').reset();
    host.querySelector('#storyboard-status').textContent = '';
    host.querySelector('#storyboard-preview').hidden = true;
    host.querySelector('#storyboard-import').disabled = true;
    host.querySelector('#storyboard-dialog').showModal(); return;
  }
  if (button.id === 'storyboard-review') {
    action(async()=>{
      const file=host.querySelector('#storyboard-form input[type=file]').files[0];
      if(!file) throw new Error('Choose a storyboard JSON file.');
      if(file.size>2_000_000) throw new Error('Storyboard file must be smaller than 2 MB.');
      const content=await file.text();
      const preview=await api('/api/narrative/storyboards/preview','POST',{content});
      host.dataset.storyboardContent=content; host.dataset.storyboardDigest=preview.digest;
      const box=host.querySelector('#storyboard-preview'); box.hidden=false;
      box.textContent=JSON.stringify({title:preview.title,scene_count:preview.scene_count,scenes:preview.scenes,warnings:preview.warnings,existing_story_title:preview.existing_story_title},null,2);
      host.querySelector('#storyboard-status').textContent=preview.existing_story_id?`This file already has a story: ${preview.existing_story_title}. Import will reopen it.`:`Ready to create ${preview.scene_count} scenes.`;
      host.querySelector('#storyboard-import').disabled=false;
    }); return;
  }
  if (button.matches('[data-navigate]') || button.id === 'narrative-home') {
    event.preventDefault(); action(()=>navigate(button.href)); return;
  }
  if (button.dataset.libraryAsset) {
    elementDraft.reference_key = button.dataset.referenceKey || '';
    elementDraft.asset_id = elementDraft.reference_key ? '' : button.dataset.libraryAsset;
    elementDraft.reference = {asset_id:button.dataset.libraryAsset,label:button.dataset.label};
    const form = host.querySelector('#element-form');
    if (!form.elements.name.value) form.elements.name.value = button.dataset.label;
    updateElementReference(button.dataset.label + (elementDraft.reference_key ? ' · Current logical reference' : ''));
    host.querySelector('#library-dialog').close(); return;
  }
  if (button.id === 'choose-reference') {
    const dialog = host.querySelector('#library-dialog');
    dialog.innerHTML = `<h2>Choose a reference image</h2><form id="library-search" class="narrative-inline"><input id="library-query" aria-label="Search library" placeholder="Character, costume, prop or place"><button>Search</button><button type="button" data-close="library-dialog">Close</button></form><div id="library-results" class="narrative-library-grid"></div>`;
    dialog.querySelector('#library-query').value = host.querySelector('#element-form').elements.name.value.trim();
    dialog.showModal(); librarySearch().catch(error=>status(error.message,true)); return;
  }
  if (button.id === 'remove-reference') {
    elementDraft.asset_id = ''; elementDraft.reference_key = ''; elementDraft.reference = null; updateElementReference(); return;
  }
  if (!['editElement','removeElement','deleteElement','deleteSubscene','retryJob','action','currentSelection','maskLayer','removeLayer'].some(key=>button.dataset[key])&&!['mask-apply','mask-reset'].includes(button.id)) return;
  action(async()=>{
    if (button.id==='mask-apply'||button.id==='mask-reset') {
      const id=host.querySelector('#mask-canvas').dataset.maskSource;
      if(button.id==='mask-reset') {detail.layers.find(item=>item.id===id).strokes=[];layersChanged();}
      await save();await drawMask(id);renderLayers();
    } else if (button.dataset.maskLayer) await editMask(button.dataset.maskLayer);
    else if (button.dataset.removeLayer) {detail.layers=detail.layers.filter(item=>item.id!==button.dataset.removeLayer);layersChanged();await save();renderLayers();}
    else if (button.dataset.currentSelection) {
      await save();
      const layerId=button.dataset.currentSelection;
      const sourceId=detail.layers.find(item=>item.id===layerId).target_id;
      const scene=await api(`/api/narrative/stories/${route.story}/scenes/${route.scene}/targets/${sourceId}`);
      const selected = scene.selected_id;
      if(!selected) throw new Error('Select a source image first.');
      const layer=detail.layers.find(item=>item.id===layerId);
      layer.candidate_id=selected;layer.strokes=[];layersChanged();await save();renderLayers();
    } else if (button.dataset.deleteSubscene) {
      const target=detail.targets.find(item=>item.id===button.dataset.deleteSubscene);
      if (!target || !confirm(`Delete subscene “${target.title}”?`)) return;
      await save(); const result=await api(`${base()}/targets/${target.id}`,'DELETE',{});
      if (result) await loadPage();
    } else if (button.dataset.editElement) await editElement(button.dataset.editElement);
    else if (button.dataset.removeElement) {
      await save(); await api(base(),'PATCH',{element_ids:detail.element_ids.filter(id=>id!==button.dataset.removeElement)}); await loadPage();
    } else if (button.dataset.deleteElement) {
      await api(`${base()}/elements/${button.dataset.deleteElement}`,'DELETE'); await loadPage();
    } else if (button.dataset.retryJob) {
      const job = detail.jobs[button.dataset.retryJob]; await start(job.kind,job.candidate_ids?.length === 4 ? 4 : 1,undefined,job.detail.kind==='assembly' || job.detail.source_snapshot?.image_file ? job.id : undefined);
    } else {
      switch (button.dataset.action) {
        case 'reference-backdrop': case 'attach-backdrop': await chooseNarrativeSource('backdrop',button.dataset.action==='attach-backdrop');break;
        case 'inventory-backdrop': {
          await save();
          const scope=base(), sourceUniverse=universe;
          await window.ZetImageInventoryPicker.open({universeId:sourceUniverse,isCurrent:() => !disposed && base()===scope && universe===sourceUniverse,onSelect:async item=>{
            if(disposed || base()!==scope || universe!==sourceUniverse) throw new Error('The workspace changed. Choose a source again.');
            if(!item.asset_id) throw new Error('Choose an image published to Image Inventory.');
            await api(scope+'/backdrop-source','POST',{action:'attach',source:{asset_id:item.asset_id}});
            if(!disposed && base()===scope && universe===sourceUniverse) await loadPage();
          }});break;
        }
        case 'fit-backdrop-crop': setRatioCrop();updateLive();break;
        case 'import-subscene': await chooseNarrativeSource('subscene');break;
        case 'detach-backdrop': {
          if (!confirm("Detach this source and clear this backdrop's authoring inputs, prompt, and interview, including unsaved target edits? Generated images, selections, and locks will be kept.")) break;
          clearTimeout(saveTimer);
          await saveChain;
          await api(base()+'/backdrop-source','POST',{action:'detach'});
          dirty.clear();boardDrafts.clear();
          await loadPage();break;
        }
        case 'refresh-backdrop': case 'copy-source-current': case 'copy-source-generation': {
          await save();
          const request = {'refresh-backdrop':{action:'refresh'},'copy-source-current':{action:'copy_inputs',basis:'current'},'copy-source-generation':{action:'copy_inputs',basis:'generation'}}[button.dataset.action];
          await api(base()+'/backdrop-source','POST',request);await loadPage();break;
        }
        case 'preview-crop': {await save();const image=host.querySelector('#backdrop-crop-preview');image.src=artifactUrl('crop-preview')+'&revision='+Date.now();image.hidden=false;break;}
        case 'scene-text-raw': await save(); await window.ZetSceneText.open({base:base(),universe,done:async()=>loadPage()});break;
        case 'create-assembly': {await save();const target=await api(base()+'/targets','POST',{title:'Final assembly',kind:'assembly'});await navigate({...route,target:target.id});break;}
        case 'add-element-layer': {
          const elementId=host.querySelector('#assembly-element').value;
          if(!elementId) throw new Error('Choose a scene element with a reference image.');
          await save();detail.layers.push({element_id:elementId,role:'group',x:.1,y:.2,scale:.4,z:detail.layers.length,opacity:1});
          layersChanged();await save();renderLayers();break;
        }
        case 'add-layer': {
          await save();const source=detail.assembly_sources.find(item=>item.id===host.querySelector('#assembly-source').value);
          if(!source?.candidates.length) throw new Error('Generate a completed source image first.');
          detail.layers.push({target_id:source.id,candidate_id:preferredSource(source)||source.candidates[0].id,role:source.kind==='backdrop'&&!detail.layers.some(layer=>layer.role==='base')?'base':'group',x:.1,y:.2,scale:.4,z:detail.layers.length,opacity:1});
          layersChanged();await save();renderLayers();break;
        }
        case 'edit-assembly': await openImageEditor('assembly');break;
        case 'edit-crop': await openImageEditor('crop');break;
        case 'preview-composite': await save();await refreshSavedComposite();break;
        case 'save': await save(); status('Saved'); break;
        case 'delete': {
          await save(); const result = await api(base(),'DELETE',{});
          if (result) await navigate(route.target ? {story:route.story,scene:route.scene} : route.scene ? {story:route.story} : {});
          break;
        }
        case 'new-element': await editElement(); break;
        case 'assign-elements': await assignElements(); break;
        case 'interview': case 'restart_interview': case 'rerun_interview': await start(button.dataset.action); break;
        case 'refresh': await save(); mergeTarget(await api(base())); status('Updated'); break;
      }
    }
  });
});

listen(host,'submit',event=>{
  if (event.target.id === 'task-capture-form') return;
  event.preventDefault();
  const form = event.target;
  if (form.id === 'library-search') { librarySearch().catch(error=>status(error.message,true)); return; }
  action(async()=>{
    const fields = Object.fromEntries(new FormData(form));
    switch (form.id) {
      case 'narrative-source-form': {
        await save();
        if (!sourcePicker.preview) throw new Error('Choose an available source first.');
        const source=chosenSource();
        if(sourcePicker.kind==='backdrop'&&!source.candidate_id) throw new Error('Choose a completed source candidate.');
        const result=sourcePicker.attach ? await api(base()+'/backdrop-source','POST',{action:'attach',source}) :
          await api(`/api/narrative/stories/${route.story}/scenes/${route.scene}/references`,'POST',{source,title:host.querySelector('#source-title').value,
            copy_visual_context:host.querySelector('#source-copy-context').checked,
            element_mappings:Object.fromEntries([...form.querySelectorAll('[data-source-element]')].map(select=>[select.dataset.sourceElement,select.value]))});
        host.querySelector('#narrative-source-dialog').close();sourcePicker=null;
        await navigate({...route,target:result.id});break;
      }
      case 'new-narrative-story': { const story=await api('/api/narrative/stories','POST',fields); host.querySelector('#story-dialog').close(); await navigate({story:story.id}); break; }
      case 'storyboard-form': { const result=await api('/api/narrative/storyboards/import','POST',{content:host.dataset.storyboardContent,digest:host.dataset.storyboardDigest}); host.querySelector('#storyboard-dialog').close(); await navigate({story:result.story_id}); break; }
      case 'new-narrative-scene': { await save(); const scene=await api(base()+'/scenes','POST',fields); await navigate({...route,scene:scene.id}); break; }
      case 'copy-narrative-scene': {
        const feedback = host.querySelector('#scene-copy-status');
        try {
          await save();
          feedback.textContent = 'Copying scene…';
          const scene = await api(base()+'/scenes/copy','POST',fields);
          await navigate({...route,scene:scene.id});
        } catch (error) { feedback.textContent = error.message; }
        break;
      }
      case 'new-target': { await save(); const target=await api(base()+'/targets','POST',fields); await navigate({...route,target:target.id}); break; }
      case 'element-form': {
        const url = `/api/narrative/stories/${route.story}/scenes/${route.scene}/elements`;
        const element=await api(url+(elementDraft.id ? '/'+elementDraft.id : ''),elementDraft.id ? 'PATCH' : 'POST',{...fields,asset_id:elementDraft.asset_id,reference_key:elementDraft.asset_id ? '' : elementDraft.reference_key || ''});
        if (elementDraft.id && fields.study_id !== (elementDraft.study_id || '')) await api(`/api/narrative/stories/${route.story}/scenes/${route.scene}/elements/${element.id}/study`,'PUT',{study_id:fields.study_id,universe_id:universe,binding_revision:elementDraft.study_binding_revision || 0});
        if (route.target && !detail.element_ids.includes(element.id)) await api(base(),'PATCH',{element_ids:[...detail.element_ids,element.id]});
        host.querySelector('#element-dialog').close(); await loadPage(); break;
      }
      case 'membership-form': {
        await api(base(),'PATCH',{element_ids:new FormData(form).getAll('element')});
        host.querySelector('#membership-dialog').close(); await loadPage(); break;
      }
    }
  });
});


listen(host.querySelector('#narrative-universe'),'change',event=>action(async()=>{
  await save(); universe=event.target.value; await navigate({});
}));
listen(window,'beforeunload',event=>{ if(dirty.size) {event.preventDefault(); event.returnValue='';} });

async function initialize() {
  const recordedUniverse = params.get('task_universe');
  const universes = await window.ZetUniverseVisibility.load(recordedUniverse || universe);
  universe = universes.selected_universe_id;
  if (universes.fallback) {
    route = {};
    const destination = new URL(location.href);
    for (const key of [...destination.searchParams.keys()]) {
      if (!['page', 'workspace'].includes(key)) destination.searchParams.delete(key);
    }
    destination.searchParams.set('universe_id', universe);
    history.replaceState({}, '', destination);
  }
  host.querySelector('#narrative-universe').innerHTML = universes.universes.map(item=>`<option value="${esc(item.universe_id)}" ${item.universe_id===universe ? 'selected' : ''}>${esc(item.name)}</option>`).join('');
  const options = await api('/api/narrative/options');
  modelOptions = options;
  host.querySelector('#narrative-model').textContent = `Image renderer: ${options.renderer}`;
  await loadPage();
  pollTimer = setInterval(poll,2000);
}
restoreProvider = window.ZetTaskCapture.registerProvider(() => {
  const selections = {};
  const source = new URL('/?page=narrative&workspace=story',location.origin);
  source.searchParams.set('task_context','1');
  if (universe) source.searchParams.set('task_universe',universe);
  for (const name of ['story','scene']) {
    if (route[name]) {
      selections[name] = {state:contextState,id:route[name],label:contextLabels[name] || route[name]};
      source.searchParams.set(name,route[name]);
    }
  }
  if (route.target) {
    selections.render_target = {state:contextState,id:route.target,label:contextLabels.render_target || route.target};
    if (detail?.kind==='subscene') selections.subscene = {...selections.render_target};
    source.searchParams.set('target',route.target);
    const id = reviewCandidate || modeSelected()
      || new URLSearchParams(location.search).get('task_candidate');
    if (id) {
      const candidate = detail?.candidates?.[id];
      selections.candidate = {state:contextState==='selected' ? candidate ? 'selected' : 'unavailable' : contextState,
        id,label:candidate ? `Slot ${candidate.slot}` : id};
      source.searchParams.set('task_candidate',id);
    }
  }
  return {page_id:'narrative',page_name:'Narrative Scenes',source_url:source.href,universe_id:universe || null,selections,
    workflow_status: contextState==='selected' ? Object.values(detail?.jobs || {}).slice(-4).map(job=>`${job.kind}: ${job.status}`).join(' · ') || 'Ready' : contextState};
});
window.ZetNarrativeAskContext = (mode, owner) => {
  if (mode === 'none') return {kind:'none',universe_id:owner};
  if (mode === 'diagnostic' && route.story && route.scene && route.target && contextState === 'selected') {
    const targetDetail = detail || {};
    const candidateId = window.ZetNarrativeDiagnosticCandidate || targetDetail.selected_id || '';
    window.ZetNarrativeDiagnosticCandidate = '';
    return {kind:'narrative_diagnostic',universe_id:universe,story:route.story,scene:route.scene,target:route.target,
      basis:candidateId?'candidate':'current',...(candidateId?{candidate_id:candidateId}:{}),sections:['prompt','settings','bindings','inputs','guidance']};
  }
  if (mode === 'story') return route.story ? {kind:'narrative_story',universe_id:universe,story:route.story,purpose:'story_discussion'} : {kind:'none',universe_id:owner};
  if (!route.story || !route.scene || contextState !== 'selected') return {kind:'none',universe_id:owner};
  const targetMode = Boolean(route.target);
  const snapshot = selector => Object.fromEntries([...root.querySelectorAll(selector)]
    .filter(field => (field.dataset.field || field.dataset.sceneField)
      && !(field.dataset.field || field.dataset.sceneField).includes('model')
      && !(field.type === 'radio' && !field.checked))
    .map(field => [field.dataset.field || field.dataset.sceneField, field.type === 'checkbox' ? field.checked : field.value]));
  const draft = snapshot('[data-field]');
  const sceneDraft = snapshot('[data-scene-field]');
  return {kind:targetMode?'narrative_target':'narrative_scene',universe_id:universe,basis:mode,
    story:route.story,scene:route.scene,target:route.target || '',draft:mode==='editor'?draft:{},
    scene_draft:mode==='editor'?sceneDraft:{}};
};
listen(document, 'visibilitychange', () => { if (!document.hidden) void poll(true); });
try {
  await initialize();
  if(params.get('animation')&&route.story)host.querySelector('#open-story-animation')?.click();
} catch (error) {
  disposed = true; clearInterval(pollTimer); clearTimeout(saveTimer); events.abort(); disposeBoard(); restoreProvider?.();
  throw error;
}
return {
  async flush() {
    if (imageEditor) throw new Error('Save or cancel the image edit before changing universes.');
    await save();
  },
  async unmount() {
    if (disposed) return;
    await save();
    disposed = true;
    revisionDispose?.();
    revisionDispose = null;
    clearInterval(pollTimer); clearTimeout(saveTimer); events.abort();
    disposeBoard();
    restoreProvider?.();
    if (window.ZetNarrativeAskContext) delete window.ZetNarrativeAskContext;
    studiesMount.unmount();
    for (const dialog of host.querySelectorAll('dialog[open]')) dialog.close();
    for (const image of host.querySelectorAll('[data-blob]')) URL.revokeObjectURL(image.dataset.blob);
  }
};

}
