const fields = ['motivations','temperament','relationships','history','voice','behavioral_tendencies','purpose','significance','rules','creative_constraints'];
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

export function mountNarrativeStudies(activeUniverse, route) {
  const universe = activeUniverse;
  const host = document.querySelector('#narrative-studies-page');
  const form = host.querySelector('#study-form');
  const list = host.querySelector('#study-list');
  const review = host.querySelector('#study-assistance-review');
  const assist = host.querySelector('#study-assistance');
  const selectedFields = host.querySelector('#study-assistance-fields');
  const retryButton = host.querySelector('#study-assistance-retry');
  const cancelButton = host.querySelector('#study-assistance-cancel');
  const applyButton = host.querySelector('#study-assistance-apply');
  const controller = new AbortController();
  const {signal} = controller;
  let current = null, generation = 0, pollTimer = null, disposed = false;
  let saveTimer, saving = false, lastSaved = '';
  const url = key => '/?page=narrative&workspace=story&universe_id=' + encodeURIComponent(universe) + '&study=' + encodeURIComponent(key);
  const signature = () => JSON.stringify([...new FormData(form)]);
  host.hidden = false;
  form.hidden = route === 'list';
  host.querySelector('#study-list-controls').hidden = route !== 'list';
  if (!form.hidden) form.insertAdjacentHTML('beforebegin', '<a data-study-back href="' + esc(url('list')) + '">Back to Narrative Studies</a>');
  const saveStatus = host.querySelector('#study-status');
  const listStatus = host.querySelector('#study-list-status');
  const filterKey = 'zet-study-filter:' + url('list');
  if (route === 'list') {
    try {
      const filter = JSON.parse(sessionStorage.getItem(filterKey));
      if (filter) {
        host.querySelector('#study-search').value = filter.query;
        host.querySelector('#study-kind').value = filter.kind;
      }
    } catch {}
  }

  const api = async (path, options = {}) => {
    const response = await fetch(path, {...options, headers:{'Content-Type':'application/json','X-Zet-Universe':universe,...options.headers}});
    const data = await response.json();
    if (!response.ok) {
      const detail = data.detail;
      throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail) || 'Study request failed.');
    }
    return data;
  };
  const session = () => { try { return JSON.parse(review.dataset.session || '{}'); } catch { return {}; } };
  const stopPolling = () => { if (pollTimer) clearInterval(pollTimer); pollTimer = null; };
  const dirty = () => {
    if (!current) return route === 'new' && signature() !== lastSaved;
    const data = new FormData(form);
    const links = current.source_links || [];
    return data.get('title') !== current.title || data.get('kind') !== current.kind
      || data.get('notes') !== current.notes || data.get('questions') !== current.questions
      || fields.some(field => data.get(field) !== (current.established?.[field] || ''))
      || (data.get('entity_source') || '') !== (links.find(x => x.kind === 'catalog_entity')?.source_id || '')
      || (data.get('minor_source') || '') !== (links.find(x => x.kind === 'minor_character')?.source_id || '');
  };
  const identity = () => ({id: current?.id, generation});
  const isCurrent = token => !disposed && token.id === current?.id && token.generation === generation && !host.hidden;

  host.querySelector('#study-established').innerHTML = fields.map(field => `<label>${field.replaceAll('_',' ')}<textarea name="${field}"></textarea></label>`).join('');
  selectedFields.innerHTML = fields.map(field => `<option value="${field}" selected>${field.replaceAll('_',' ')}</option>`).join('');
  Promise.all([api('/api/ai/models'), api('/api/narrative/options')]).then(([data, options]) => {
    if (disposed) return;
    const select = host.querySelector('#study-assistance-model');
    select.replaceChildren(...(data.models || [])
      .filter(model => ['codex','ollama'].includes(model.provider) && model.capabilities?.includes('text'))
      .map(model => new Option(model.id, model.id)));
    if (![...select.options].some(option => option.value === options.study_model)) {
      select.prepend(new Option(options.study_model + ' (unavailable)', options.study_model));
    }
    select.value = options.study_model;
  }).catch(error => { if (!disposed) saveStatus.textContent = error.message; });

  function showAssistance(value) {
    const savedAnswers = [...review.querySelectorAll('[data-answer]')].map(input => input.value);
    const savedChoices = new Set([...review.querySelectorAll('[data-proposal]:checked')].map(input => input.dataset.proposal));
    review.replaceChildren();
    review.dataset.session = JSON.stringify(value);
    const message = document.createElement('p');
    message.textContent = `${value.status || 'IDLE'}${value.error ? `: ${value.error}` : ''}`;
    review.append(message);
    for (const [index, question] of (value.questions || []).entries()) {
      const label = document.createElement('label');
      label.append(document.createTextNode(question));
      const input = document.createElement('textarea');
      input.dataset.answer = '';
      input.value = savedAnswers[index] || '';
      label.append(input);
      review.append(label);
    }
    for (const row of value.proposals || []) {
      const label = document.createElement('label');
      const check = document.createElement('input');
      check.type = 'checkbox';
      check.dataset.proposal = row.id;
      check.checked = savedChoices.has(row.id);
      label.className = 'study-proposal-card';
      const content = document.createElement('span');
      const heading = document.createElement('strong');
      heading.textContent = row.field.replaceAll('_', ' ');
      content.append(heading);
      for (const [name, value] of [
        ['Current', current?.established?.[row.field] || '(empty)'],
        ['Proposed', row.value],
        ['Reason', row.reason],
      ]) {
        const line = document.createElement('span');
        line.className = 'study-proposal-' + name.toLowerCase();
        const caption = document.createElement('strong');
        caption.textContent = name;
        line.append(caption, document.createTextNode(value));
        content.append(line);
      }
      label.append(check, content);
      review.append(label);
    }
    if (value.status === 'QUESTIONS') {
      const answerButton = document.createElement('button');
      answerButton.type = 'button';
      answerButton.dataset.answerSubmit = '';
      answerButton.textContent = 'Continue interview';
      review.append(answerButton);
    }
    applyButton.hidden = !(value.proposals || []).length;
    retryButton.hidden = value.status !== 'FAILED';
    cancelButton.disabled = !['RUNNING','QUESTIONS','REVIEW'].includes(value.status);
    if (value.status === 'RUNNING') startPolling(); else stopPolling();
  }

  async function loadAssistance(token = identity()) {
    if (!current || disposed) return;
    try {
      const result = await api(`/api/narrative-studies/${token.id}/assistance`);
      if (isCurrent(token) && (result.revision !== session().revision || result.status !== session().status)) showAssistance(result);
    } catch (error) {
      if (isCurrent(token)) host.querySelector('#study-status').textContent = error.message;
    }
  }
  function startPolling() {
    if (pollTimer || host.hidden) return;
    pollTimer = setInterval(() => {
      if (host.hidden || disposed || session().status !== 'RUNNING') return stopPolling();
      if (!document.hidden) void loadAssistance(identity());
    }, 1200);
  }

  async function refresh() {
    const ticket = ++generation;
    const query = host.querySelector('#study-search').value, kind = host.querySelector('#study-kind').value;
    sessionStorage.setItem(filterKey, JSON.stringify({query,kind}));
    try {
      const result = await api('/api/narrative-studies?' + new URLSearchParams({universe_id:universe,q:query,kind,limit:100}));
      if (ticket === generation && !host.hidden) {
        list.innerHTML = result.studies.map(study => `<li><a href="${esc(url(study.id))}">${esc(study.title)} · ${esc(study.kind)}</a></li>`).join('');
        listStatus.textContent = !result.total ? 'No studies match this view.' :
          result.total > result.studies.length ? 'Showing the first 100 studies. Narrow the search to find more.' : '';
      }
    } catch (error) { if (ticket === generation && !disposed) listStatus.textContent = error.message; }
  }
  async function sources(preserved = []) {
    const [entities, minors] = await Promise.all([
      api('/api/entity-library/entities?universe_id=' + encodeURIComponent(universe)),
      api('/api/minor-characters?universe_id=' + encodeURIComponent(universe))
    ]);
    const options = (rows, key) => '<option value="">None</option>' + rows.map(item => `<option value="${esc(item[key])}">${esc(item.name)}${item.entity_type ? ` · ${esc(item.entity_type)}` : ''}</option>`).join('');
    form.elements.entity_source.innerHTML = options(entities.entities, 'entity_id');
    form.elements.minor_source.innerHTML = options(minors.characters, 'character_id');
    for (const link of preserved) {
      const select = link.kind === 'catalog_entity' ? form.elements.entity_source : form.elements.minor_source;
      if (!select.querySelector(`option[value="${CSS.escape(link.source_id)}"]`)) select.insertAdjacentHTML('beforeend', `<option value="${esc(link.source_id)}">${esc(link.label_at_link || 'Unavailable source')} · unavailable</option>`);
    }
  }
  function showStudy(study) {
    current = study;
    window.ZetNarrativeStudyAskContext = () => current && ({kind:'narrative_study',universe_id:universe,study_id:current.id,fields:[...selectedFields.selectedOptions].map(option => option.value).filter(field => Boolean(current.established?.[field]?.trim()))});
    for (const [key, value] of Object.entries({title:study.title,kind:study.kind,notes:study.notes,questions:study.questions})) form.elements[key].value = value;
    for (const field of fields) form.elements[field].value = study.established[field] || '';
    form.elements.entity_source.value = study.source_links.find(x => x.kind === 'catalog_entity')?.source_id || '';
    form.elements.minor_source.value = study.source_links.find(x => x.kind === 'minor_character')?.source_id || '';
    host.querySelector('#study-fields').disabled = false;
    host.querySelector('#study-status').textContent = `Revision ${study.revision}`;
    assist.hidden = false;
    showAssistance(study.assistance || {status:'IDLE',revision:0,turns:0});
  }

  host.querySelector('#study-search').addEventListener('input', refresh, {signal});
  host.querySelector('#study-kind').addEventListener('change', refresh, {signal});
  host.querySelector('#study-new').addEventListener('click', () => location.assign(url('new')), {signal});
  host.querySelector('#study-cancel').addEventListener('click', () => location.assign(url('list')), {signal});
  window.addEventListener('beforeunload', event => {
    if (saving || dirty()) { event.preventDefault(); event.returnValue = ''; }
  }, {signal});
  async function load() {
    form.reset();
    lastSaved = signature();
    if (route === 'list') return refresh();
    if (route === 'new') {
      await sources();
      if (disposed) return;
      assist.hidden = true;
      host.querySelector('#study-fields').disabled = false;
      lastSaved = signature();
      saveStatus.textContent = 'New study';
      return;
    }
    const {study} = await api('/api/narrative-studies/' + encodeURIComponent(route) + '?universe_id=' + encodeURIComponent(universe));
    if (disposed) return;
    await sources(study.source_links);
    if (!disposed) showStudy(study);
  }
  void load().catch(error => { if (!disposed) saveStatus.textContent = error.message; });
  form.addEventListener('input', () => {
    if (!dirty()) return;
    saveStatus.textContent = 'Unsaved changes';
    clearTimeout(saveTimer);
    if (current) saveTimer = setTimeout(() => { if (form.checkValidity()) form.requestSubmit(); }, 700);
  }, {signal});
  form.addEventListener('submit', async event => {
    event.preventDefault();
    clearTimeout(saveTimer);
    if (saving || (current && !dirty())) return;
    saving = true;
    const sent = signature();
    saveStatus.textContent = 'Saving…';
    const token = identity();
    const data = new FormData(form), links = [];
    if (data.get('entity_source')) links.push({kind:'catalog_entity',source_id:data.get('entity_source')});
    if (data.get('minor_source')) links.push({kind:'minor_character',source_id:data.get('minor_source')});
    const payload = {universe_id:universe,title:data.get('title'),kind:data.get('kind'),established:Object.fromEntries(fields.map(field => [field,data.get(field)])),notes:data.get('notes'),questions:data.get('questions'),source_links:links};
    try {
      const result = current ? await api(`/api/narrative-studies/${token.id}?universe_id=${encodeURIComponent(universe)}`,{method:'PATCH',body:JSON.stringify({...payload,revision:current.revision})}) : await api(`/api/narrative-studies?universe_id=${encodeURIComponent(universe)}`,{method:'POST',body:JSON.stringify(payload)});
      if (current && (token.id !== current.id || token.generation !== generation)) return;
      if (disposed) return;
      if (!current) history.replaceState({}, '', url(result.study.id));
      if (sent === signature()) {
        showStudy(result.study);
        saveStatus.textContent = 'Saved';
      } else {
        current = result.study;
        saveStatus.textContent = 'Unsaved changes';
        saveTimer = setTimeout(() => { if (form.checkValidity()) form.requestSubmit(); }, 700);
      }
    } catch (error) { saveStatus.textContent = 'Unsaved changes. ' + error.message; }
    finally { saving = false; }
  }, {signal});

  host.querySelector('#study-assistance-start').addEventListener('click', async () => {
    if (!current) { review.textContent = 'Save this study before starting an interview.'; return; }
    if (dirty()) { review.textContent = 'Save all study edits before starting an interview.'; return; }
    const token = identity();
    const payload = {universe_id:universe,study_revision:current.revision,fields:[...selectedFields.selectedOptions].map(option => option.value),direction:host.querySelector('#study-assistance-direction').value,model:host.querySelector('#study-assistance-model').value};
    try { const result = await api(`/api/narrative-studies/${token.id}/assistance`,{method:'POST',body:JSON.stringify(payload)}); if (isCurrent(token)) showAssistance(result); }
    catch (error) { if (token.id === current?.id && token.generation === generation) review.textContent = error.message; }
  }, {signal});
  review.addEventListener('click', async event => {
    if (!event.target.matches('[data-answer-submit]')) return;
    const token = identity(), saved = session();
    const payload = {session_revision:saved.revision,answers:[...review.querySelectorAll('[data-answer]')].map(input => input.value)};
    try { const result = await api(`/api/narrative-studies/${token.id}/assistance/answer`,{method:'POST',body:JSON.stringify(payload)}); if (isCurrent(token)) showAssistance(result); }
    catch (error) { if (token.id === current?.id && token.generation === generation) host.querySelector('#study-status').textContent = error.message; }
  }, {signal});
  host.querySelector('#study-assistance-retry').addEventListener('click', async () => {
    const token = identity(), saved = session();
    try { const result = await api(`/api/narrative-studies/${token.id}/assistance/retry`,{method:'POST',body:JSON.stringify({session_revision:saved.revision,attempt_id:saved.attempt_id})}); if (isCurrent(token)) showAssistance(result); }
    catch (error) { if (token.id === current?.id && token.generation === generation) host.querySelector('#study-status').textContent = error.message; }
  }, {signal});
  cancelButton.addEventListener('click', async () => {
    const token = identity(), saved = session();
    try { const result = await api(`/api/narrative-studies/${token.id}/assistance/cancel`,{method:'POST',body:JSON.stringify({session_revision:saved.revision,session_id:saved.id,attempt_id:saved.attempt_id})}); if (isCurrent(token)) showAssistance(result); }
    catch (error) { if (token.id === current?.id && token.generation === generation) host.querySelector('#study-status').textContent = error.message; }
  }, {signal});
  applyButton.addEventListener('click', async () => {
    const token = identity(), saved = session();
    const choices = [...review.querySelectorAll('[data-proposal]:checked')].map(input => input.dataset.proposal);
    try {
      const result = await api(`/api/narrative-studies/${token.id}/assistance/apply`,{method:'POST',body:JSON.stringify({universe_id:universe,study_revision:current.revision,session_revision:saved.revision,session_id:saved.id,attempt_id:saved.attempt_id,choices,operation_id:crypto.randomUUID()})});
      if (!isCurrent(token)) return;
      showStudy(result.study); host.querySelector('#study-status').textContent = `Applied selected suggestions · revision ${current.revision}`;
    } catch (error) { if (token.id === current?.id && token.generation === generation) host.querySelector('#study-status').textContent = error.message; }
  }, {signal});
  host.querySelector('#study-assistance-ask').addEventListener('click', event => {
    if (!current) return;
    if (dirty()) { host.querySelector('#study-status').textContent = 'Save study edits before asking about the accepted study.'; return; }
    if (![...selectedFields.selectedOptions].some(option => Boolean(current.established?.[option.value]?.trim()))) {
      host.querySelector('#study-status').textContent = 'Select at least one field with accepted study material before asking.';
      return;
    }
    window.ZetAsk?.open({mode: "study", mount: host, invoker: event.currentTarget,
      capture: () => !dirty() && window.ZetNarrativeStudyAskContext?.()});
  }, {signal});

  return {unmount() {
    disposed = true; generation++; stopPolling(); clearTimeout(saveTimer); controller.abort();
    window.ZetAsk?.closeWorkspace?.(host);
    host.hidden = true;
    host.querySelector('[data-study-back]')?.remove();
    if (window.ZetNarrativeStudyAskContext) delete window.ZetNarrativeStudyAskContext;
  }};
}
