import {mountStoryWizardPublication} from './story_wizard_publication.js';

const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const base = '/api/narrative/story-wizards';
const newScene = () => ({key: crypto.randomUUID(), title: 'Untitled scene', intent: '', elements: [], groups: [], backdrop: {}, assembly: {}});
const labels = {active: 'Active', archived: 'Archived', deleted: 'Deleted'};
const messages = {QUESTIONS: 'Awaiting answers', REVIEW: 'Ready for review', RUNNING: 'AI request in progress', FAILED: 'AI request failed', STALE: 'Review needs refreshing'};

export async function mountStoryWizard({root, id, api, href, options}) {
  const wizardUrl = key => href({wizard:key});
  const listLink = '<a href="' + esc(wizardUrl('list')) + '">Back to Story Wizards</a>';
  const controller = new AbortController();
  const {signal} = controller;
  const listen = (node, event, callback) => node.addEventListener(event, callback, {signal});
  const button = (text, callback, parent, disabled = false) => {
    const item = document.createElement('button');
    item.type = 'button';
    item.textContent = text;
    item.disabled = disabled;
    listen(item, 'click', () => void run(callback));
    parent.append(item);
    return item;
  };
  let alert, disposed = false;
  const run = async callback => {
    try { await callback(); }
    catch (error) { if (!disposed && alert && !alert.childElementCount) alert.textContent = error.message; }
  };
  let timer, poll, dirty = false, write, busy = false, reviewDirty = false;
  const unmount = () => { disposed = true; controller.abort(); clearTimeout(timer); clearTimeout(poll); };
  const createUI = title => {
    root.innerHTML = '<div class="narrative-stories-heading"><h1>' + esc(title) + '</h1></div><p data-wizard-alert role="alert"></p>';
    alert = root.querySelector('[data-wizard-alert]');
  };
  if (id === 'list') {
    createUI('Story Wizards');
    root.insertAdjacentHTML('beforeend', '<p><a href="' + esc(wizardUrl('new')) + '">New draft</a></p><label>Search drafts<input type="search"></label><label>Draft state<select>' + [...Object.entries(labels),['published','Published']].map(([value,label]) => '<option value="' + value + '">' + label + '</option>').join('') + '</select></label><div class="narrative-grid"></div>');
    const grid = root.querySelector('.narrative-grid');
    const search = root.querySelector('input'), state = root.querySelector('select');
    const prefs = sessionStorage;
    const prefsKey = 'zet-wizard-list:' + wizardUrl('list');
    try { const saved = JSON.parse(prefs.getItem(prefsKey)); if (saved) { search.value = saved.search; state.value = saved.state; } } catch {}
    let rows = await api(base);
    function render() {
      prefs.setItem(prefsKey, JSON.stringify({search: search.value, state: state.value}));
      grid.replaceChildren();
      for (const row of rows.filter(row => (state.value === 'published' ? Boolean(row.story_id) : row.lifecycle === state.value && (state.value !== 'active' || !row.story_id)) && row.title.toLowerCase().includes(search.value.trim().toLowerCase()))) {
        const card = document.createElement('article');
        card.className = 'narrative-card';
        const next = messages[row.pending_status] || (row.story_id ? 'Published' : row.stage === 'brief' ? 'Outline the story' : 'Continue drafting');
        card.innerHTML = '<h2><a href="' + esc(wizardUrl(row.id)) + '">' + esc(row.title) + '</a></h2><p>' + esc(next) + (row.story_id && row.lifecycle !== 'active' ? ' · Published' : '') + '</p>' +
          (row.question ? '<p>' + esc(row.question) + '</p>' : '') + '<p><time>' + esc(new Date(row.updated_at).toLocaleString()) + '</time></p><div class="narrative-actions"></div>';
        const actions = card.querySelector('.narrative-actions');
        const patch = async data => {
          await api(base + '/' + encodeURIComponent(row.id), 'PATCH', {revision:row.revision, ...data});
          rows = await api(base);
          render();
        };
        if (row.lifecycle === 'active' && !row.story_id) button('Rename', () => {
          const title = prompt('Draft title', row.title);
          if (title?.trim() && title !== row.title) return patch({title:title.trim()});
        }, actions);
        if (row.lifecycle === 'active') button('Archive', () => patch({lifecycle:'archived'}), actions);
        else button('Restore', () => patch({lifecycle:'active'}), actions);
        if (row.lifecycle !== 'deleted') button('Move to Deleted', () => patch({lifecycle:'deleted'}), actions);
        if (row.story_id) {
          const published = document.createElement('a');
          published.href = href({story:row.story_id});
          published.textContent = 'Open Narrative story';
          actions.append(published);
        }
        grid.append(card);
      }
      if (!grid.children.length) grid.textContent = 'No drafts match this view.';
    }
    listen(search, 'input', render);
    listen(state, 'change', render);
    render();
    return {unmount};
  }
  if (id === 'new') {
    createUI('New story draft');
    root.insertAdjacentHTML('beforeend', listLink + '<form class="narrative-card"><label>Title<input required maxlength="200"></label><label>Story brief<textarea maxlength="8000"></textarea></label><button class="primary">Create draft</button></form>');
    const form = root.querySelector('form');
    listen(form, 'submit', event => {
      event.preventDefault();
      if (busy) return;
      void run(async () => {
        busy = true;
        try {
          const row = await api(base, 'POST', {title:form.querySelector('input').value, brief:form.querySelector('textarea').value});
          location.assign(wizardUrl(row.id));
        } finally { busy = false; }
      });
    });
    return {unmount};
  }

  const path = base + '/' + encodeURIComponent(id);
  const [session, sources, stories, modelList, publication] = await Promise.all([
    api(path), api(base + '/sources'), api('/api/narrative/stories'),
    api('/api/ai/models').catch(() => ({models:[]})), api(path + '/publication'),
  ]);
  let revision = session.revision, turns = session.turns || {};
  const hasWork = turn => Boolean(messages[turn?.status]);
  const firstTurn = Object.values(turns).find(hasWork);
  let turnKey = Object.keys(turns).find(key => turns[key] === firstTurn);
  let pending = firstTurn;
  const answers = new Map(), sharedAnswers = new Set();
  const choicesByAttempt = new Map();
  let draft = pickDraft(session);
  let savedDraft = JSON.stringify(draft);
  let deleted = session.deleted_scenes || {};
  let continuity = publication.continuity || session.publication_review?.continuity || {participants:[], scenes:{}, facts:[]};
  const readOnly = Boolean(session.publication) || (session.lifecycle || 'active') !== 'active';
  const storageKey = 'zet-wizard-stage:' + wizardUrl(id);
  const stages = ['Story brief', 'Cast and context', 'Scene outline', 'Scene development', 'Review and publish'];
  let stage = Number(sessionStorage.getItem(storageKey) ?? (pending?.scope === 'scene' ? 3 : pending ? 2 : 0));
  if (!stages[stage]) stage = 0;
  let selectedScene = sessionStorage.getItem(storageKey + ':scene') || pending?.scene_key || '';
  let selectedModel = options.wizard_model;
  const modelIds = [...new Set([selectedModel, ...(modelList.models || []).filter(row => ['codex','ollama'].includes(row.provider) && row.capabilities?.includes('text')).map(row => row.id)])].filter(Boolean);
  createUI(session.title);
  root.insertAdjacentHTML('beforeend', listLink + '<p data-save role="status"></p><div class="narrative-actions"><button type="button" data-save-button>Save</button></div><nav class="narrative-actions" aria-label="Draft stages"></nav><div data-turn class="narrative-card" hidden></div><section class="narrative-card" data-stage></section>');
  const header = root.querySelector('h1'), saveStatus = root.querySelector('[data-save]');
  const nav = root.querySelector('nav'), panel = root.querySelector('[data-stage]'), turn = root.querySelector('[data-turn]');
  const saveButton = root.querySelector('[data-save-button]');
  saveButton.disabled = readOnly;
  saveStatus.textContent = readOnly ? (session.publication ? 'Publication started' : 'Restore this draft to Active to edit') : 'Saved';
  let generation = 0, reviewGeneration = 0;
  let savedReview = JSON.stringify(session.publication_review || null);
  const markReviewDirty = () => {
    reviewGeneration++;
    reviewDirty = true;
    saveStatus.textContent = 'Unsaved publication review';
  };
  const showSaveStatus = () => {
    saveStatus.textContent = dirty ? 'Unsaved draft changes' : reviewDirty ? 'Unsaved publication review' : 'Saved';
  };

  function pickDraft(row) {
    const fields = Object.fromEntries(['title','brief','constraints','scenes','sources'].map(key => [key, structuredClone(row[key])]));
    for (const scene of fields.scenes) {
      scene.elements ??= [];
      scene.groups ??= [];
      scene.backdrop ??= {};
      scene.assembly ??= {};
    }
    return fields;
  }
  function touch() {
    if (readOnly) return;
    generation++;
    dirty = true;
    saveStatus.textContent = 'Unsaved changes';
    clearTimeout(timer);
    timer = setTimeout(() => void run(() => flush(false)), 700);
  }
  async function flush(includeReview = true, refreshReview = false) {
    clearTimeout(timer);
    if (write) { await write; return flush(includeReview, refreshReview); }
    if (disposed || (!dirty && !(includeReview && (reviewDirty || refreshReview)))) return;
    write = saveChanges(includeReview, refreshReview);
    try {
      await write;
    } finally {
      write = null;
    }
    if (dirty || includeReview && reviewDirty) await flush(includeReview);
  }
  async function saveChanges(includeReview, refreshReview) {
    const save = async (endpoint, snapshot) => {
      try {
        return await api(endpoint, 'PUT', {revision,...snapshot});
      } catch (error) {
        if (!error.message.includes('changed') || disposed) throw error;
        const latest = await api(path);
        if (latest.publication || (latest.lifecycle && latest.lifecycle !== 'active') ||
            JSON.stringify(pickDraft(latest)) !== savedDraft ||
            JSON.stringify(latest.publication_review || null) !== savedReview) throw error;
        revision = latest.revision;
        return api(endpoint, 'PUT', {revision,...snapshot});
      }
    };
    let savingReview = false;
    try {
      while (dirty && !disposed) {
        const sent = generation;
        saveStatus.textContent = 'Saving draft…';
        const row = await save(path, structuredClone(draft));
        if (disposed) return;
        revision = row.revision;
        savedDraft = JSON.stringify(pickDraft(row));
        savedReview = JSON.stringify(row.publication_review || null);
        turns = row.turns || {};
        pending = turns[turnKey];
        renderTurn();
        header.textContent = row.title;
        dirty = sent !== generation;
      }
      if (includeReview && (reviewDirty || refreshReview) && !disposed) {
        savingReview = true;
        const sent = reviewGeneration;
        saveStatus.textContent = 'Saving publication review…';
        const row = await save(path + '/publication/review', structuredClone({elements:mappings,continuity}));
        if (disposed) return;
        revision = row.revision;
        savedReview = JSON.stringify(row.publication_review || null);
        reviewDirty = sent !== reviewGeneration;
      }
      showSaveStatus();
    } catch (error) {
      saveStatus.textContent = (savingReview ? 'Publication review could not save: ' : 'Draft could not save: ') + error.message;
      throw error;
    }
  }
  listen(saveButton, 'click', () => {
    alert.textContent = '';
    void run(flush);
  });
  const back = root.querySelector('a[href]');
  listen(back,'click',event => {
    if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    void run(async () => { await flush(); location.assign(back.href); });
  });
  listen(window, 'beforeunload', event => {
    if (dirty || write || reviewDirty) { event.preventDefault(); event.returnValue = ''; }
  });
  async function operate(callback, rerender = true) {
    if (busy) return;
    busy = true;
    const active = document.activeElement;
    active?.setAttribute('aria-busy','true');
    panel.inert = true;
    try {
      await flush();
      const row = await callback();
      if (disposed) return;
      revision = row.revision;
      turns = row.turns || turns;
      pending = turns[turnKey];
      if (rerender) {
        draft = pickDraft(row);
        savedDraft = JSON.stringify(draft);
        savedReview = JSON.stringify(row.publication_review || null);
        deleted = row.deleted_scenes || {};
        continuity = row.publication_review?.continuity || continuity;
        mappings = row.publication_review?.elements || [];
        renderStage();
      }
      renderTurn();
      schedule();
    } finally {
      busy = false;
      panel.inert = false;
      active?.removeAttribute('aria-busy');
    }
  }

  function field(parent,label,object,key,type = 'text',values = [],onEdit = touch) {
    return createAuthoringField(parent,label,object,key,type,values,readOnly,listen,onEdit);
  }
  const title = (parent, text) => {
    const el = document.createElement('h2');
    el.textContent = text;
    parent.append(el);
  };
  const styleOptions = [['canonical','Canonical'], ['environmental','Environmental']];
  const targetStyleOptions = [['inherit','Inherit scene'], ...styleOptions];
  let openGroup = '';
  const visual = ['setting','camera','perspective','lighting','style'];
  const ratios = ['', '1:1', '4:3', '3:4', '3:2', '2:3', '16:9', '9:16'];
  const ratioOptions = ratios.map(ratio => [ratio, ratio || 'Default']);
  const pretty = key => key[0].toUpperCase() + key.slice(1).replaceAll('_',' ');
  function targetForm(parent, name, target, groupScene) {
    const box = document.createElement('details');
    box.innerHTML = '<summary>' + esc(name) + '</summary>';
    parent.append(box);
    box.className = 'wizard-authoring-card';
    const fields = document.createElement('div');
    fields.className = 'wizard-authoring-fields';
    box.append(fields);
    const titleInput = field(fields, 'Title', target, 'title');
    if (groupScene) listen(titleInput, 'input', () => {
      box.querySelector('summary').textContent = titleInput.value.trim() || 'Interaction group';
    });
    const styleChoices = [...targetStyleOptions];
    styleChoices.unshift(['', name === 'Backdrop' ? 'Default (Environmental)' : 'Default (Inherit scene)']);
    const style = field(fields, 'Universe style variant', target, 'universe_style_variant', 'select', styleChoices);
    listen(style, 'input', () => { if (!style.value) delete target.universe_style_variant; });
    field(fields, 'Aspect ratio', target, 'aspect_ratio', 'select', ratioOptions);
    field(fields, 'Use transparent background', target, 'use_transparent_background', 'checkbox');
    for (const key of ['narrative','staging','physical_context','framing']) {
      field(fields, pretty(key), target, key, 'textarea');
    }
    if (groupScene) {
      const legend = document.createElement('p'); legend.textContent = 'Group members'; box.append(legend);
      for (const element of groupScene.elements || []) {
        const row = document.createElement('label'), check = document.createElement('input');
        check.type = 'checkbox'; check.checked = target.members.includes(element.key); check.disabled = readOnly;
        row.append(check, ' ' + element.name);
        listen(check, 'change', () => {
          if (!check.checked && target.members.length === 1) { check.checked = true; return; }
          target.members = check.checked ? [...target.members, element.key] : target.members.filter(key => key !== element.key);
          touch();
        });
        box.append(row);
      }
    }
    const overrides = target.visual_overrides || {};
    for (const key of visual) {
      const input = field(box, pretty(key) + ' override', overrides, key);
      listen(input, 'input', () => { target.visual_overrides = overrides; });
    }
    return box;
  }
  function aiControls(parent, scope, sceneKey = '') {
    const controls = document.createElement('section');
    controls.className = 'wizard-authoring-card wizard-authoring-fields';
    const hint = document.createElement('p');
    hint.textContent = scope === 'scene'
      ? 'Start with the scene beat or add direction below. You can fill in the scene after reviewing the proposal.'
      : 'Start with your story premise or add direction below. You can draft an empty outline.';
    controls.append(hint);
    parent.append(controls);
    parent = controls;
    const input = field(parent, 'Direction for AI', {value:''}, 'value', 'textarea', [], () => {});
    const modelLabel = document.createElement('label'); modelLabel.textContent = 'Model';
    const model = document.createElement('select');
    for (const modelId of modelIds) model.append(new Option(modelId === 'codex:gpt-6-luna' ? 'GPT Luna 6' : modelId, modelId));
    model.value = selectedModel; modelLabel.append(model); parent.append(modelLabel);
    listen(model, 'change', () => { selectedModel = model.value; });
    const generate = mode => operate(() => {
      turnKey = sceneKey || 'sequence';
      return api(path + '/generate', 'POST', {revision, scope, scene_key:sceneKey, direction:input.value, model:model.value, mode});
    }, false);
    button('Generate now', () => generate('generate'), parent, readOnly);
    button('Interview me first', () => generate('interview'), parent, readOnly);
  }
  async function sceneAction(action, key, index) {
    return operate(() => api(path + '/scenes', 'POST', {revision, action, scene_key:key, ...(index === undefined ? {} : {index})}));
  }
  function outline() {
    aiControls(panel, 'sequence');
    for (const [index, scene] of draft.scenes.entries()) {
      const card = document.createElement('fieldset');
      const legend = document.createElement('legend'); legend.textContent = 'Scene ' + (index + 1); card.append(legend);
      field(card, 'Title', scene, 'title');
      field(card, 'Beat', scene, 'intent', 'textarea');
      const move = offset => {
        draft.scenes.splice(index, 1);
        draft.scenes.splice(index + offset, 0, scene);
        touch(); renderStage();
      };
      button('Move earlier', () => move(-1), card, readOnly || index === 0);
      button('Move later', () => move(1), card, readOnly || index === draft.scenes.length - 1);
      button('Develop scene', () => { selectedScene = scene.key; selectStage(3); }, card);
      button('Move to Deleted scenes', () => sceneAction('delete',scene.key), card, readOnly);
      panel.append(card);
    }
    button('Add scene', () => { draft.scenes.push(newScene()); touch(); renderStage(); }, panel, readOnly || draft.scenes.length >= 24);
    const removed = Object.values(deleted);
    if (removed.length) {
      title(panel, 'Deleted scenes');
      for (const item of removed) {
        const row = document.createElement('p'); row.textContent = item.scene.title + ' ';
        const position = document.createElement('select');
        position.setAttribute('aria-label','Restore position for ' + item.scene.title);
        position.append(new Option('Original position if available',''));
        for (const [index, scene] of draft.scenes.entries()) position.append(new Option('Before ' + scene.title,index));
        position.append(new Option('End of outline',draft.scenes.length));
        row.append(position);
        button('Restore', () => sceneAction('restore',item.scene.key,position.value === '' ? undefined : Number(position.value)), row, readOnly || draft.scenes.length >= 24);
        panel.append(row);
      }
    }
  }
  function develop() {
    if (!draft.scenes.length) { panel.append('Add scenes in Scene outline before developing them.'); return; }
    const scene = draft.scenes.find(row => row.key === selectedScene) || draft.scenes[0];
    selectedScene = scene.key;
    const picker = document.createElement('select');
    picker.setAttribute('aria-label','Scene to develop');
    for (const row of draft.scenes) picker.append(new Option(row.title, row.key));
    picker.value = selectedScene;
    listen(picker, 'change', () => { selectedScene = picker.value; selectStage(3); });
    panel.append(picker);
    aiControls(panel, 'scene', scene.key);
    const settings = document.createElement('div');
    settings.className = 'wizard-authoring-fields';
    panel.append(settings);
    field(settings, 'Title', scene, 'title');
    field(settings, 'Canvas', scene, 'canvas', 'select', [['','Default (16:9)'], ...ratioOptions.slice(1)]);
    field(settings, 'Use universe style', scene, 'use_universe_style', 'checkbox');
    field(settings, 'Universe style variant', scene, 'universe_style_variant', 'select', [['','Default (Canonical)'], ...styleOptions]);
    field(settings, 'Intent and action', scene, 'intent', 'textarea');
    for (const key of visual) field(settings, pretty(key), scene, key, 'textarea');
    title(panel, 'Cast and visual elements');
    for (const element of scene.elements || []) {
      const card = document.createElement('fieldset');
      card.className = 'wizard-authoring-card wizard-authoring-fields';
      panel.append(card);
      const nameInput = field(card, 'Name', element, 'name');
      const kindInput = field(card, 'Kind', element, 'kind', 'select', ['subject','prop','environment'].map(value => [value,pretty(value)]));
      const linkedStudy = document.createElement('label');
      linkedStudy.append('Linked study');
      const studySelect = document.createElement('select');
      const studyHint = document.createElement('small');
      const mapping = () => mappings.find(row => row.scene_key === scene.key && row.element_key === element.key);
      const updateChoices = () => {
        const selectedId = mapping()?.study_id || '';
        studySelect.replaceChildren(new Option('No study link', ''));
        for (const source of draft.sources.studies) {
          const study = sources.studies.find(row => row.id === source.id);
          if (study && (element.kind === 'environment' ||
              (element.kind === 'subject' ? ['character','other'] : ['prop','other']).includes(study.kind))) {
            studySelect.append(new Option(study.title + ' · ' + study.kind, study.id));
          }
        }
        studyHint.textContent = 'Add studies and choose their fields in Cast and context.';
        if (selectedId && ![...studySelect.options].some(option => option.value === selectedId)) {
          const study = sources.studies.find(row => row.id === selectedId);
          studySelect.append(new Option((study?.title || 'Saved study') + ' · outside current choices', selectedId));
        }
        studySelect.value = selectedId;
      };
      updateChoices();
      studySelect.disabled = readOnly;
      listen(kindInput, 'input', updateChoices);
      listen(studySelect, 'change', () => {
        const existing = mapping();
        if (existing) {
          existing.study_id = studySelect.value;
          if (!existing.study_id && !existing.asset_id && !existing.reference_key) {
            mappings = mappings.filter(row => row !== existing);
          }
        } else if (studySelect.value) {
          mappings.push({scene_key:scene.key,element_key:element.key,study_id:studySelect.value,asset_id:'',reference_key:''});
        }
        const selectedStudy = sources.studies.find(row => row.id === studySelect.value);
        if (selectedStudy && nameInput.value === 'New element') {
          element.name = selectedStudy.title;
          nameInput.value = selectedStudy.title;
          touch();
        }
        markReviewDirty();
      });
      linkedStudy.append(studySelect, studyHint); card.append(linkedStudy);
      field(card, 'Appearance', element, 'appearance', 'textarea');
      button('Remove element', () => {
        if (scene.groups.some(group => group.members.includes(element.key))) throw new Error('Remove this element from its interaction groups first.');
        if (mappings.some(row => row.scene_key === scene.key && row.element_key === element.key) ||
            Object.values(continuity.scenes[scene.key]?.bindings || {}).includes(element.key)) {
          throw new Error('Clear this element’s publication reference and participant bindings first.');
        }
        scene.elements = scene.elements.filter(row => row !== element); touch(); renderStage();
      }, card, readOnly);
    }
    button('Add element', () => { scene.elements ??= []; scene.elements.push({key:crypto.randomUUID(),name:'New element',kind:'subject'}); touch(); renderStage(); }, panel, readOnly);
    targetForm(panel, 'Backdrop', scene.backdrop);
    if (!(scene.backdrop.narrative || '').trim()) {
      const hint = document.createElement('p');
      hint.textContent = 'Add backdrop direction before publishing this scene.';
      panel.append(hint);
    }
    title(panel, 'Interaction groups (' + scene.groups.length + ')');
    for (const group of scene.groups) {
      const box = targetForm(panel, group.title, group, scene);
      if (group.key === openGroup) {
        box.open = true;
        openGroup = '';
        box.querySelector('summary').focus();
      }
      button('Remove group', () => { scene.groups = scene.groups.filter(row => row !== group); touch(); renderStage(); }, box, readOnly);
    }
    button('Add interaction group', () => {
      openGroup = crypto.randomUUID();
      scene.groups.push({key:openGroup,title:'Interaction group',members:[scene.elements[0].key]}); touch(); renderStage();
    }, panel, readOnly || !scene.elements?.length);
    targetForm(panel, 'Final assembly', scene.assembly);
    if (!(scene.assembly.staging || '').trim()) {
      const hint = document.createElement('p');
      hint.textContent = 'Describe how the characters and props are positioned in the finished scene.';
      panel.append(hint);
    }
  }


  function cast() {
    const filter = document.createElement('input'); filter.type = 'search'; filter.placeholder = 'Search by name or kind';
    filter.setAttribute('aria-label','Search studies'); panel.append(filter);
    const summary = document.createElement('p'); panel.append(summary);
    const list = document.createElement('div'); panel.append(list);
    function results() {
      summary.textContent = draft.sources.studies.length + ' studies selected for this story. Save makes the selections available when you reopen the draft.';
      list.replaceChildren();
      for (const study of sources.studies.filter(row => (row.title + ' ' + row.kind).toLowerCase().includes(filter.value.toLowerCase()))) {
        const item = document.createElement('details');
        const selection = draft.sources.studies.find(row => row.id === study.id);
        item.open = Boolean(selection);
        item.innerHTML = '<summary>' + esc(study.title + ' · ' + study.kind) + '</summary>';
        if (!selection) button('Select populated fields', () => {
          if (!study.populated.length) throw new Error('This study has no established material.');
          if (draft.sources.studies.length >= 8) throw new Error('Choose up to eight studies.');
          draft.sources.studies.push({id:study.id,fields:[...study.populated]}); touch(); results();
        }, item, readOnly || !study.populated.length);
        else {
          for (const key of new Set([...study.populated,...selection.fields])) {
            const label = document.createElement('label'), input = document.createElement('input');
            input.type = 'checkbox'; input.checked = selection.fields.includes(key); input.disabled = readOnly;
            label.append(input, ' ' + pretty(key)); item.append(label);
            listen(input, 'change', () => {
              if (!input.checked && selection.fields.length === 1) { input.checked = true; return; }
              selection.fields = input.checked ? [...selection.fields,key] : selection.fields.filter(value => value !== key); touch();
            });
          }
          button('Unlink study', () => { draft.sources.studies = draft.sources.studies.filter(row => row !== selection); touch(); results(); }, item, readOnly);
        }
        if (!selection && !study.populated.length) {
          const hint = document.createElement('p');
          hint.textContent = 'Save at least one established field in Narrative Studies to select this study.';
          item.append(hint);
        }
        list.append(item);
      }
      for (const row of draft.sources.studies.filter(row => !sources.studies.some(study => study.id === row.id))) {
        const item = document.createElement('p'); item.textContent = 'Previously linked study unavailable in this list. ';
        button('Unlink', () => { draft.sources.studies = draft.sources.studies.filter(value => value !== row); touch(); results(); }, item, readOnly);
        list.append(item);
      }
    }
    listen(filter, 'input', results); results();
    const storyPicker = field(panel,'Continuity source story',draft.sources,'story','select',[['','None'],...stories.map(row => [row.id,row.title])]);
    const maps = document.createElement('div'); panel.append(maps);
    let request = 0;
    const renderMappings = async () => {
      const token = ++request;
      maps.replaceChildren();
      if (!draft.sources.story) return;
      const source = await api('/api/narrative/stories/' + encodeURIComponent(draft.sources.story) + '/continuity');
      if (token !== request || !maps.isConnected) return;
      for (const scene of draft.scenes) {
        const row = draft.sources.scene_mappings[scene.key] || {scene_id:''};
        const input = field(maps,scene.title + ' source scene',row,'scene_id','select',[['','None'],...source.scene_ids.map(key => [key,source.scene_titles[key]])]);
        listen(input,'change',() => {
          if (input.value) draft.sources.scene_mappings[scene.key] = {scene_id:input.value};
          else delete draft.sources.scene_mappings[scene.key];
          touch(); void run(renderMappings);
        });
      }
    };
    listen(storyPicker,'change',() => { draft.sources.scene_mappings = {}; touch(); void run(renderMappings); });
    void run(renderMappings);
    const context = document.createElement('div');
    button('Preview selected context', async () => {
      await flush();
      const packet = await api(path + '/context');
      context.replaceChildren();
      for (const row of packet.studies) {
        title(context, row.title);
        for (const [key,value] of Object.entries(row.fields)) {
          const p = document.createElement('p'); p.textContent = pretty(key) + ': ' + (value || '(empty)'); context.append(p);
        }
      }
      if (!packet.studies.length) context.textContent = 'No studies selected.';
      if (packet.continuity) context.append(' Source story continuity is included.');
    }, panel);
    const reviewUpdates = async () => {
      await flush();
      const updates = await api(path + '/study-updates');
      if (!context.isConnected) return;
      mountStudyChanges({root:context, updates, disabled:readOnly, apply:async (row,choices) => {
        await operate(() => api(path + '/study-updates','PUT',{revision,study_id:row.study_id,
          study_revision:row.revision,choices}), false);
        await reviewUpdates();
      }});
    };
    button('Review study changes',reviewUpdates,panel);
    panel.append(context);
  }
  let mappings = publication.reviewed_elements || session.publication_review?.elements || [];
  function review() {
    if (publication.story_id) {
      const link = document.createElement('a'); link.href = href({story:publication.story_id}); link.textContent = 'Open Narrative story'; panel.append(link);
    }
    const apply = async (digest, operation = 'apply') => {
      const row = await api(path + '/publication/' + operation, 'POST', operation === 'apply' ? {revision,digest} : {digest});
      location.assign(row.story_id ? href({story:row.story_id}) : wizardUrl(id));
    };
    if (['reserved','building'].includes(publication.status)) {
      button('Resume publication', () => apply(publication.digest), panel);
      if (publication.status === 'building') button('Keep partial story', () => apply(publication.digest,'keep-partial'), panel);
      return;
    }
    if (readOnly) return;
    panel.insertAdjacentHTML('beforeend','<h2>Approved visual references</h2><div id="wizard-publication-visual-review"></div><input type="hidden" id="wizard-publication-mappings"><button type="button" id="wizard-publication-clear">Clear element links</button>');
    const input = panel.querySelector('#wizard-publication-mappings');
    input.value = JSON.stringify(mappings);
    mountStoryWizardPublication({root:panel, scenes:draft.scenes, studies:sources.studies,api});
    listen(input,'change',() => { mappings = JSON.parse(input.value); markReviewDirty(); });
    mountContinuityForm({parent:panel, continuity, scenes:draft.scenes, studies:sources.studies, readOnly,
      onEdit:markReviewDirty});
    const saveReview = () => flush(true, true);
    button('Save publication review',async () => { await saveReview(); alert.textContent = 'Publication review saved.'; },panel);
    const preview = async () => {
      await flush();
      const result = await api(path + '/publication/preview','POST',{revision});
      if (!result.valid && !result.digest) {
        const problems = (result.issues || result.errors || []).map(row => typeof row === 'string' ? row : row.message).filter(Boolean);
        alert.replaceChildren();
        for (const message of problems) {
          const item = document.createElement('p'); item.textContent = message; alert.append(item);
        }
        for (const row of result.findings || []) {
          const jump = document.createElement('button');
          jump.type = 'button';
          jump.textContent = row.scene_title + ': ' + row.message;
          jump.addEventListener('click', () => {
            selectedScene = row.scene_key;
            selectStage(3);
            requestAnimationFrame(() => {
              const details = [...root.querySelectorAll('details')];
              if (row.field === 'backdrop') details.find(node => node.querySelector('summary')?.textContent === 'Backdrop')?.setAttribute('open','');
              if (row.field === 'assembly') details.find(node => node.querySelector('summary')?.textContent === 'Final assembly')?.setAttribute('open','');
              if (row.field === 'groups') details.filter(node => !['Backdrop','Final assembly'].includes(node.querySelector('summary')?.textContent)).forEach(node => node.setAttribute('open',''));
              const heading = [...root.querySelectorAll('h2')].find(node => node.textContent === 'Cast and visual elements');
              const fieldLabel = row.field === 'intent' ? [...root.querySelectorAll('label')].find(node => node.textContent.startsWith('Intent and action')) : null;
              (fieldLabel || heading || root.querySelector('[data-stage]'))?.scrollIntoView({behavior:'smooth',block:'center'});
            });
          });
          alert.append(jump);
        }
        throw new Error(problems.length ? 'Resolve the scene issues listed above.' : 'Complete scene development before publishing.');
      }
      alert.textContent = 'Storyboard is ready.';
      return result;
    };
    button('Validate and preview',preview,panel);
    button('Download storyboard',async () => {
      await preview();
      const link = document.createElement('a');
      link.href = path + '/export?' + new URLSearchParams({revision,universe_id:session.universe_id});
      link.download = 'storyboard.json'; link.click();
    },panel);
    button('Publish Narrative story', async () => { await saveReview(); await apply((await preview()).digest); },panel);
  }
  function selectStage(next) {
    stage = next;
    sessionStorage.setItem(storageKey,String(stage));
    sessionStorage.setItem(storageKey + ':scene',selectedScene);
    const key = stage === 2 ? 'sequence' : stage === 3 ? (selectedScene || draft.scenes[0]?.key) : turnKey;
    if (stage === 2 || stage === 3) { turnKey = key; pending = turns[key]; }
    renderStage(); renderTurn();
  }
  function renderStage() {
    nav.replaceChildren();
    for (const [index,name] of stages.entries()) {
      const tab = button(name,() => selectStage(index),nav);
      if (index === stage) tab.setAttribute('aria-current','step');
    }
    panel.replaceChildren();
    title(panel,stages[stage]);
    if (stage !== 0 && !draft.brief.trim()) {
      const hint = document.createElement('p');
      hint.textContent = 'Add a premise in Story brief to guide AI suggestions.';
      panel.append(hint);
    }
    if (stage === 0) {
      field(panel,'Story title',draft,'title');
      field(panel,'Premise and visual direction',draft,'brief','textarea');
      const instructions = {value:draft.constraints.join('\n')};
      const input = field(panel,'Shared story instructions (one per line)',instructions,'value','textarea');
      listen(input,'input',() => { draft.constraints = input.value.split('\n').map(value => value.trim()).filter(Boolean); });
    } else if (stage === 1) cast();
    else if (stage === 2) outline();
    else if (stage === 3) develop();
    else review();
  }
  function renderTurn() {
    turn.replaceChildren();
    const active = Object.entries(turns).filter(([,row]) => hasWork(row));
    turn.hidden = !active.length;
    if (turn.hidden) return;
    const nameFor = key => key === 'sequence' ? 'Scene outline' : draft.scenes.find(row => row.key === key)?.title || 'Removed scene';
    for (const [key,row] of active) {
      if (key !== turnKey) button(nameFor(key) + ' · ' + messages[row.status], () => {
        turnKey = key; pending = row; renderTurn();
      },turn);
    }
    if (!hasWork(pending)) return;
    title(turn,messages[pending.status]);
    const scope = pending.scope === 'sequence' ? 'Scene outline' : draft.scenes.find(row => row.key === pending.scene_key)?.title || 'Scene development';
    turn.append(document.createTextNode(scope + (pending.model ? ' · ' + pending.model : '')));
    const attemptId = pending.attempt_id;
    const request = (endpoint,data = {}, rerender = false) => operate(() => api(path + '/' + endpoint,'POST',{revision,attempt_id:attemptId,...data}),rerender);
    if (pending.status === 'RUNNING') {
      turn.append(document.createTextNode(' · Waiting for the result'));
      if (pending.started_at) {
        const began = document.createElement('p');
        began.textContent = 'Requested at ' + new Date(pending.started_at).toLocaleTimeString();
        turn.append(began);
      }
      button('Cancel request',() => request('cancel'),turn,readOnly);
    } else if (pending.status === 'STALE') {
      const message = document.createElement('p');
      message.textContent = 'The draft changed. Start a new request with the saved changes.';
      turn.append(message);
    } else if (pending.status === 'FAILED') {
      const p = document.createElement('p'); p.textContent = pending.error || 'Request failed.'; turn.append(p);
      button('Retry frozen request',() => request('retry'),turn,readOnly);
    } else if (pending.status === 'QUESTIONS') {
      const answer = document.createElement('textarea'); answer.setAttribute('aria-label','Your answer');
      const attempt = pending.attempt_id;
      answer.value = answers.get(attempt) || '';
      listen(answer,'input',() => answers.set(attempt,answer.value));
      for (const question of pending.questions) { const p = document.createElement('p'); p.textContent = question; turn.append(p); }
      turn.append(answer);
      const shareLabel = document.createElement('label'), share = document.createElement('input');
      share.type = 'checkbox'; share.checked = sharedAnswers.has(attempt); share.disabled = readOnly;
      shareLabel.append(share,' Add answer to shared instructions'); turn.append(shareLabel);
      listen(share,'change',() => { if (share.checked) sharedAnswers.add(attempt); else sharedAnswers.delete(attempt); });
      button('Use answer and propose',() => request('answer',{answer:answer.value,share:share.checked},true),turn,readOnly);
      button('Cancel interview',() => request('cancel'),turn,readOnly);
    } else if (pending.status === 'REVIEW') {
      const checks = [];
      const selected = choicesByAttempt.get(pending.attempt_id) || new Set();
      choicesByAttempt.set(pending.attempt_id,selected);
      const add = (key,caption) => {
        const label = document.createElement('label'), check = document.createElement('input');
        check.type = 'checkbox'; check.value = key; check.disabled = readOnly; check.checked = selected.has(key);
        listen(check,'change',() => { if (check.checked) selected.add(key); else selected.delete(key); });
        label.append(check, ' ' + caption); turn.append(label); checks.push(check);
      };
      if (pending.scope === 'sequence') {
        const rows = pending.proposal.scenes || [];
        const existing = new Map(draft.scenes.map(row => [row.key,row]));
        const preview = document.createElement('ol');
        for (const [index,row] of rows.entries()) {
          const old = existing.get(row.key);
          if (!old) add('add:' + row.key,'Add ' + row.title + ' · ' + (row.intent || ''));
          else {
            if (row.title !== old.title || (row.intent || '') !== (old.intent || '')) add('edit:' + row.key,'Edit ' + old.title + ' → ' + row.title + ' · ' + (row.intent || ''));
            if (draft.scenes[index]?.key !== row.key) add('move:' + row.key,'Move ' + row.title + ' to position ' + (index + 1));
          }
        }
        for (const row of draft.scenes) if (!rows.some(item => item.key === row.key)) add('remove:' + row.key,'Move ' + row.title + ' to Deleted scenes');
        const showOrder = () => {
          const selected = new Set(checks.filter(check => check.checked).map(check => check.value));
          const order = draft.scenes.filter(row => !selected.has('remove:' + row.key)).map(row => row.key);
          const names = new Map(draft.scenes.map(row => [row.key,row.title]));
          rows.forEach((row,index) => {
            if (selected.has('edit:' + row.key) || selected.has('add:' + row.key)) names.set(row.key,row.title);
            if (selected.has('add:' + row.key) || selected.has('move:' + row.key)) {
              const old = order.indexOf(row.key);
              if (old >= 0) order.splice(old,1);
              order.splice(Math.min(index,order.length),0,row.key);
            }
          });
          preview.replaceChildren(...order.map(key => {
            const item = document.createElement('li'); item.textContent = names.get(key); return item;
          }));
        };
        title(turn,'Order after selected changes');
        turn.append(preview);
        for (const check of checks) listen(check,'change',showOrder);
        showOrder();
      } else {
        const before = draft.scenes.find(row => row.key === pending.scene_key) || {};
        const after = pending.proposal.scene || {};
        const describe = value => Array.isArray(value) ? value.map(row => row.name || row.title || '').filter(Boolean).join(', ') : typeof value === 'object' && value ? Object.values(value).filter(row => typeof row === 'string').join(' · ') : String(value ?? '');
        for (const key of new Set([...Object.keys(before),...Object.keys(after)])) if (key !== 'key' && JSON.stringify(before[key]) !== JSON.stringify(after[key])) add(key,pretty(key) + ': ' + describe(before[key]) + ' → ' + describe(after[key]));
      }
      button('Apply selected changes',async () => {
        if (busy) return;
        const changes = checks.filter(check => check.checked).map(check => check.value);
        if (!changes.length) throw new Error('Select at least one change or dismiss the proposal.');
        alert.textContent = 'Applying selected changes…';
        try {
          await request('resolve',{accept:true,changes},true);
          choicesByAttempt.delete(attemptId);
          alert.textContent = 'Selected changes applied.';
        } catch (error) {
          alert.textContent = 'Could not apply selected changes: ' + error.message;
        }
      },turn,readOnly);
      button('Dismiss proposal',() => request('resolve',{accept:false}),turn,readOnly);
    }
  }
  function schedule() {
    clearTimeout(poll);
    if (disposed || !Object.values(turns).some(row => row.status === 'RUNNING')) return;
    poll = setTimeout(() => void run(async () => {
      try {
        if (document.hidden || busy || write || dirty) return;
        const progress = await api(path + '/progress');
        if (disposed || busy || write || dirty) return;
        const changed = Object.entries(progress.turns).some(([key,row]) =>
          row.status !== turns[key]?.status || row.attempt_id !== turns[key]?.attempt_id);
        if (!changed) return;
        const row = await api(path);
        if (disposed || busy || write || dirty) return;
        if (JSON.stringify(pickDraft(row)) !== JSON.stringify(draft)) {
          alert.textContent = 'This draft changed in another tab. Reopen it before continuing.';
          turns = {}; pending = null; renderTurn(); return;
        }
        revision = row.revision;
        turns = row.turns || {};
        pending = turns[turnKey];
        renderTurn();
      } finally { schedule(); }
    }),1800);
  }
  renderStage(); renderTurn(); schedule();
  return {unmount, flush};
}

export function mountStudyChanges({root, updates, apply, disabled = false}) {
  root.replaceChildren();
  if (!updates.some(row => row.missing || row.fields.length)) {
    root.textContent = 'No study changes to review.';
    return;
  }
  for (const row of updates) {
    if (row.missing) { const p = document.createElement('p'); p.textContent = 'A linked study is unavailable. Its saved values are retained.'; root.append(p); continue; }
    if (!row.fields.length) continue;
    const set = document.createElement('fieldset'), legend = document.createElement('legend');
    legend.textContent = row.title; set.append(legend); root.append(set);
    const choices = new Map();
    for (const field of row.fields) {
      const label = document.createElement('label'), select = document.createElement('select'), heading = document.createElement('strong');
      heading.textContent = field.key.replaceAll('_',' ');
      const values = document.createElement('span');
      values.className = 'study-field-values';
      for (const [name,value] of [['Saved',field.accepted ?? 'Confirm baseline'],['Current',field.current || '(empty)']]) {
        const item = document.createElement('span');
        item.textContent = name + ': ' + value;
        values.append(item);
      }
      select.append(new Option('Choose…',''),new Option('Accept','accept'));
      if (field.accepted !== null) select.append(new Option('Keep existing','keep'));
      select.disabled = disabled;
      label.append(heading,values,select); set.append(label); choices.set(field.key,select);
    }
    for (const [value,label] of [['accept','Accept all'],['keep','Keep all']]) {
      const button = document.createElement('button'); button.type = 'button'; button.textContent = label; button.disabled = disabled;
      button.onclick = () => { for (const select of choices.values()) if ([...select.options].some(option => option.value === value)) select.value = value; };
      set.append(button);
    }
    const save = document.createElement('button'), message = document.createElement('p');
    save.type = 'button'; save.textContent = 'Apply field choices'; save.disabled = disabled;
    message.setAttribute('role','status');
    save.onclick = async () => {
      if ([...choices.values()].some(select => !select.value)) { message.textContent = 'Choose an action for every field.'; return; }
      save.disabled = true;
      try { await apply(row,Object.fromEntries([...choices].map(([key,select]) => [key,select.value]))); }
      catch (error) { message.textContent = error.message; save.disabled = false; }
    };
    set.append(save,message);
  }
}


function createAuthoringField(parent, label, object, key, type, values, readOnly, listen, onEdit) {
    const wrapper = document.createElement('label');
    wrapper.textContent = label;
    const input = document.createElement(type === 'textarea' || type === 'select' ? type : 'input');
    input.disabled = readOnly;
    if (type === 'select') {
      for (const [value, caption] of values) input.append(new Option(caption, value));
      if (object[key] && ![...input.options].some(option => option.value === object[key])) input.append(new Option('Unavailable: ' + object[key], object[key]));
    } else if (type === 'checkbox') {
      input.type = type;
      input.checked = Boolean(object[key]);
    } else if (type !== 'textarea') input.type = type;
    if (type !== 'checkbox') input.value = object[key] ?? '';
    listen(input, 'input', () => {
      object[key] = type === 'checkbox' ? input.checked : input.value;
      onEdit();
    });
    wrapper.append(input);
    parent.append(wrapper);
    return input;
  }

export function mountContinuityForm({parent, continuity, scenes, studies, readOnly = false, onEdit, open = false}) {
    const box = document.createElement('details');
    box.open = open;
    box.innerHTML = '<summary>Story continuity</summary>'; parent.append(box);
    const reviewChanged = onEdit;
    const pretty = key => key[0].toUpperCase() + key.slice(1).replaceAll('_',' ');
    const title = (parent,text) => {
      const heading = document.createElement('h3'); heading.textContent = text; parent.append(heading);
    };
    const button = (text,callback,parent,disabled) => {
      const item = document.createElement('button'); item.type = 'button'; item.textContent = text; item.disabled = disabled;
      item.onclick = () => { try { callback(); } catch (error) { notice.textContent = error.message; } };
      parent.append(item);
    };
    const notice = document.createElement('p'); notice.setAttribute('role','status');
    const listen = (node,event,callback) => node.addEventListener(event,callback);
    function editField(parent, label, object, key, type = 'text', values = []) {
      return createAuthoringField(parent,label,object,key,type,values,readOnly,listen,onEdit);
    }
    const options = () => continuity.participants.map(row => [row.key,row.name]);
    const render = () => {
      box.replaceChildren(box.firstElementChild, notice);
      notice.textContent = "";
      title(box, 'Participants');
      for (const row of continuity.participants) {
        const set = document.createElement('fieldset'); box.append(set);
        editField(set,'Name',row,'name');
        editField(set,'Story interpretation',row,'interpretation','textarea');
        const study = editField(set,'Linked study',row,'study_id','select',[['','None'],...studies.map(item => [item.id,item.title])]);
        listen(study,'change',() => { row.study_fields = [...(studies.find(item => item.id === study.value)?.populated || [])]; if (!study.value) row.study_revision = ""; render(); });
        if (row.study_id) for (const key of new Set([...(studies.find(item => item.id === row.study_id)?.populated || []),...(row.study_fields || [])])) {
          const selected = {value:row.study_fields.includes(key)};
          const check = editField(set,pretty(key),selected,'value','checkbox');
          listen(check,'change',() => { row.study_fields = check.checked ? [...row.study_fields,key] : row.study_fields.filter(item => item !== key); });
        }
        button('Remove participant', () => {
          if (Object.values(continuity.scenes).some(mapping => mapping.bindings[row.key]) || continuity.facts.some(fact => fact.audience === row.key || fact.subjects.includes(row.key))) throw new Error('Remove this participant’s bindings and fact links first.');
          continuity.participants = continuity.participants.filter(item => item !== row); reviewChanged(); render();
        }, set, readOnly);
      }
      button('Add participant',() => { continuity.participants.push({key:crypto.randomUUID(),name:'New participant',study_id:'',study_fields:[],interpretation:''}); reviewChanged(); render(); },box,readOnly);
      title(box, 'Scene bindings and viewpoint');
      for (const scene of scenes) {
        const set = document.createElement('fieldset'); box.append(set);
        const legend = document.createElement('legend'); legend.textContent = scene.title; set.append(legend);
        const mapping = continuity.scenes[scene.key] || {bindings:{},viewpoint:''};
        for (const [key,name] of options()) {
          const local = {value:mapping.bindings[key] || ''};
          const binding = editField(set,name,local,'value','select',[['','Not present'],...scene.elements.map(item => [item.key,item.name])]);
          listen(binding,'change',() => {
            if (local.value) mapping.bindings[key] = local.value;
            else { delete mapping.bindings[key]; if (mapping.viewpoint === key) mapping.viewpoint = ''; }
            continuity.scenes[scene.key] = mapping; render();
          });
        }
        const viewpoint = editField(set,'Viewpoint',mapping,'viewpoint','select',[['','None'],...options().filter(([key]) => mapping.bindings[key])]);
        listen(viewpoint,'change',() => { continuity.scenes[scene.key] = mapping; });
      }
      title(box,'Facts and reveals');
      for (const fact of continuity.facts) {
        const set = document.createElement('fieldset'); box.append(set);
        editField(set,'State name',fact,'key');
        editField(set,'Fact',fact,'text','textarea');
        editField(set,'Status',fact,'status','select',['accepted','unresolved','note','constraint'].map(key => [key,pretty(key)]));
        editField(set,'Revealed at',fact,'anchor','select',[['start','Story start'],...scenes.map(scene => [scene.key,scene.title])]);
        editField(set,'Audience',fact,'audience','select',[['all','Everyone'],...options()]);
        editField(set,'Visible in scene context',fact,'visible','checkbox');
        for (const [key,name] of options()) {
          const state = {value:fact.subjects.includes(key)};
          const check = editField(set,'Subject: ' + name,state,'value','checkbox');
          listen(check,'change',() => { fact.subjects = state.value ? [...fact.subjects,key] : fact.subjects.filter(item => item !== key); });
        }
        button('Remove fact',() => { continuity.facts = continuity.facts.filter(row => row !== fact); reviewChanged(); render(); },set,readOnly);
      }
      button('Add fact',() => { continuity.facts.push({key:'New state',subjects:[],status:'accepted',text:'',anchor:'start',audience:'all',visible:true}); reviewChanged(); render(); },box,readOnly);
    };
    render();
    return box;
}
