'use strict';
const $ = selector => document.querySelector(selector);
const form = $('#camera-form');
let token = '', cameras = [], events = [], onvifSession = '', polling = false;
let audio = null, newestEvent = null, view = 'live', serviceOnline = false;
const cards = new Map();
let registryKey = '', historyKey = '';

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function notice(message) {
  $('#notice').textContent = message;
  $('#notice').hidden = !message;
}

async function api(path, data) {
  const response = await fetch(path, { method: 'POST', headers: {
    'Content-Type': 'application/json', 'X-FireGuard-Token': token
  }, body: JSON.stringify(data) });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed');
  return result;
}

function button(label, action, className = 'secondary') {
  const node = el('button', label, className);
  node.type = 'button';
  node.addEventListener('click', async () => {
    node.disabled = true;
    try { await action(); } catch (error) { notice(error.message); }
    finally { node.disabled = false; }
  });
  return node;
}

function formatTime(stamp) {
  const date = new Date(stamp);
  return Number.isNaN(date.getTime()) ? 'Unknown time' : date.toLocaleString();
}

function eventIdentity(event) { return event ? `${event.timestamp_utc}:${event.camera_id}` : null; }
function cameraName(id) { return cameras.find(c => c.id === id)?.name || 'Previous camera'; }

function eventContent(event) {
  return [...new Set(event.detections.map(d => d.label.toUpperCase()))].join(' + ');
}

function snapshotLink(event) {
  if (!event.snapshot) return el('span', 'No snapshot');
  const link = el('a', 'View snapshot ↗');
  link.href = `/api/snapshot/${encodeURIComponent(event.snapshot)}`;
  link.target = '_blank'; link.rel = 'noopener';
  return link;
}

async function cameraAction(camera, action) {
  const result = await api(`/api/cameras/${camera.id}/${action}`, {});
  if (action === 'test') notice(`${camera.name}: ${result.ok ? 'Connected. ' : 'Unavailable. '}${result.message}`);
  if (action === 'reference') notice('Clear reference requested for the next fresh frame. It resets after disconnection.');
  await refresh();
}

function createCard(camera) {
  const card = el('article', undefined, 'camera-card');
  card.dataset.id = camera.id;
  const title = el('div', undefined, 'camera-title');
  title.append(el('strong', camera.name), el('span', '', 'badge connection'));
  const image = el('div', undefined, 'feed-image');
  const img = el('img'); img.alt = `${camera.name} annotated monitoring frame`; img.hidden = true;
  const placeholder = el('div', undefined, 'feed-placeholder');
  placeholder.append(el('span', '▣'), el('div', 'Waiting for camera', 'placeholder-text'));
  image.append(img, placeholder, el('div', '', 'feed-overlay'));
  const bottom = el('div', undefined, 'camera-bottom');
  bottom.append(el('span', '', 'state'), el('span', '', 'camera-fps'));
  const actions = el('div', undefined, 'camera-actions');
  const start = button('Start monitoring', () => cameraAction(cameras.find(c => c.id === camera.id),
    cameras.find(c => c.id === camera.id).enabled ? 'stop' : 'start'));
  start.classList.add('toggle-monitor');
  actions.append(start, button('Test connection', () => cameraAction(camera, 'test')),
    button('Set clear reference', async () => {
      if (confirm('Verify this camera shows a smoke-free and fire-free scene. Use its next frame as a clear reference?')) {
        await cameraAction(camera, 'reference');
      }
    }));
  card.append(title, image, bottom, actions, el('p', '', 'camera-warning'));
  return card;
}

async function updateFrame(card, camera) {
  if (!camera.has_frame || card.dataset.fetching === 'yes' || !serviceOnline) return;
  card.dataset.fetching = 'yes';
  try {
    const response = await fetch(`/api/frame/${camera.id}`);
    if (!response.ok || !card.isConnected) return;
    const url = URL.createObjectURL(await response.blob());
    const img = card.querySelector('img');
    if (img.dataset.url) URL.revokeObjectURL(img.dataset.url);
    img.src = url; img.dataset.url = url; img.hidden = false;
  } catch (_) { /* Kadr olinmasa holat keyingi so'rovda yangilanadi. */ }
  finally { card.dataset.fetching = ''; }
}

function renderCameras() {
  const ids = new Set(cameras.map(c => c.id));
  for (const [id, card] of cards) if (!ids.has(id)) {
    const url = card.querySelector('img').dataset.url;
    if (url) URL.revokeObjectURL(url);
    card.remove(); cards.delete(id);
  }
  const filter = $('#feed-filter').value;
  let visible = 0;
  for (const camera of cameras) {
    if (!cards.has(camera.id)) {
      const card = createCard(camera); cards.set(camera.id, card); $('#feeds').append(card);
    }
    const card = cards.get(camera.id);
    card.hidden = filter !== 'all' && (filter === 'alert' ? camera.state !== 'alert' : camera.status !== filter);
    if (!card.hidden) visible++;
    card.classList.toggle('alert', camera.state === 'alert');
    const badge = card.querySelector('.connection');
    badge.textContent = camera.status.toUpperCase(); badge.className = `badge connection ${camera.status}`;
    card.querySelector('.toggle-monitor').textContent = camera.enabled ? 'Stop monitoring' : 'Start monitoring';
    const state = camera.state === 'clear' ? 'No confirmed detection' : camera.state === 'unknown' ? 'Detection unavailable' : camera.state === 'checking' ? 'Checking candidate' : 'FIRE / SMOKE ALERT';
    card.querySelector('.state').textContent = state;
    card.querySelector('.camera-fps').textContent = `${camera.fps || 0} FPS`;
    card.querySelector('.feed-overlay').textContent = `${camera.detector.toUpperCase()} · ${camera.reference_available ? 'REFERENCE SET' : 'NO CLEAR REFERENCE'}`;
    const placeholder = card.querySelector('.feed-placeholder');
    placeholder.hidden = camera.status === 'connected' && camera.has_frame && serviceOnline;
    card.querySelector('.placeholder-text').textContent = serviceOnline ? camera.status === 'connecting' ? 'Connecting / loading detector…' : `${camera.status} · detection unavailable` : 'Dashboard connection lost';
    card.querySelector('.camera-warning').textContent = (camera.warnings || []).join(' ');
    if (view === 'live' && !card.hidden) updateFrame(card, camera);
  }
  $('#empty').hidden = visible > 0;
  $('#empty h3').textContent = cameras.length ? 'No cameras match this filter' : 'Your monitoring workspace is ready';
  $('#feed-count').textContent = String(cameras.length);
  const nextKey = JSON.stringify(cameras.map(c => [c.id, c.name, c.kind, c.persistent, c.detector, c.status, c.enabled]));
  if (nextKey === registryKey) return;
  registryKey = nextKey;
  const body = $('#camera-table'); body.replaceChildren();
  for (const camera of cameras) {
    const row = el('tr');
    row.append(el('td', camera.name), el('td', `${camera.kind.toUpperCase()} · ${camera.persistent ? 'Saved' : 'Session only'}`),
      el('td', camera.detector.toUpperCase()), el('td', camera.status));
    const actions = el('td');
    actions.append(button(camera.enabled ? 'Stop' : 'Start', () => cameraAction(camera, camera.enabled ? 'stop' : 'start')),
      button('Test', () => cameraAction(camera, 'test')),
      button('Remove', () => cameraAction(camera, 'remove')));
    row.append(actions); body.append(row);
  }
  if (!cameras.length) { const row = el('tr'), cell = el('td', 'No cameras registered. Add a camera or run discovery.'); cell.colSpan = 5; row.append(cell); body.append(row); }
}

function renderEvents() {
  const nextKey = JSON.stringify([events, cameras.map(c => [c.id, c.name])]);
  if (nextKey === historyKey) return;
  historyKey = nextKey;
  const list = $('#activity-list'); list.replaceChildren();
  for (const event of events.slice(0, 5)) {
    const item = el('div', undefined, 'activity-item');
    item.append(el('span', eventContent(event), 'badge alert'), el('p', cameraName(event.camera_id)),
      el('small', formatTime(event.timestamp_utc)), snapshotLink(event));
    list.append(item);
  }
  if (!events.length) { const quiet = el('div', undefined, 'quiet'); quiet.append(el('strong', 'No recorded detections'), el('span', 'Confirmed events will appear here.')); list.append(quiet); }
  const body = $('#event-table'); body.replaceChildren();
  for (const event of events) {
    const row = el('tr'), snapshot = el('td'); snapshot.append(snapshotLink(event));
    row.append(el('td', formatTime(event.timestamp_utc)), el('td', cameraName(event.camera_id)), el('td', eventContent(event)), snapshot);
    body.append(row);
  }
  if (!events.length) { const row = el('tr'), cell = el('td', 'No events recorded.'); cell.colSpan = 4; row.append(cell); body.append(row); }
}

async function refresh() {
  if (polling) return;
  polling = true;
  try {
    const response = await fetch('/api/state');
    if (!response.ok) throw new Error('Service unavailable');
    const state = await response.json();
    token = state.token; cameras = state.cameras; events = state.events; serviceOnline = true;
    $('#service').textContent = state.loading.length ? 'Loading detector' : 'Local service online';
    $('#service').classList.remove('offline');
    const online = cameras.filter(c => c.status === 'connected').length;
    $('#online').replaceChildren(document.createTextNode(`${online} `), el('small', `/ ${cameras.length}`));
    $('#connection-note').textContent = cameras.length ? `${cameras.length - online} stopped or unavailable` : 'No cameras registered';
    $('#alerts').textContent = String(cameras.filter(c => c.state === 'alert').length);
    $('#fps').textContent = cameras.reduce((total, c) => total + (c.fps || 0), 0).toFixed(1);
    $('#event-count').textContent = String(events.length);
    $('#device').textContent = Object.entries(state.devices).map(([kind, device]) => `${kind.toUpperCase()} / ${device.toUpperCase()}`).join(' · ') || 'Detector loads when monitoring starts';
    const id = eventIdentity(events[0]);
    if (audio && newestEvent && id && newestEvent !== id) {
      const sound = audio.createOscillator(), gain = audio.createGain();
      sound.type = 'sine'; sound.frequency.value = 880; gain.gain.value = .12;
      sound.connect(gain); gain.connect(audio.destination); sound.start(); sound.stop(audio.currentTime + .5);
    }
    newestEvent = id;
    renderCameras(); renderEvents();
  } catch (_) {
    serviceOnline = false;
    $('#service').textContent = 'Service disconnected'; $('#service').classList.add('offline');
    cameras = cameras.map(c => ({...c, status: 'unavailable', state: 'unknown', fps: 0}));
    $('#online').textContent = `0 / ${cameras.length}`; $('#fps').textContent = '0.0';
    $('#alerts').textContent = '—'; $('#connection-note').textContent = 'Camera status unavailable';
    renderCameras();
  } finally { polling = false; }
}

function switchView(next) {
  view = next;
  for (const section of ['live', 'cameras', 'events']) $(`#${section}-view`).hidden = section !== view;
  document.querySelectorAll('.nav').forEach(node => node.classList.toggle('active', node.dataset.view === view));
  const titles = {live: ['Live monitoring', 'Every camera. One operational view.'], cameras: ['Camera management', 'Connect, test and manage your video sources.'], events: ['Event history', 'Review confirmed detections and local snapshots.']};
  $('#page-title').replaceChildren(document.createTextNode(titles[view][0]));
  if (view === 'live') $('#page-title').append(el('span', 'LIVE', 'live-tag'));
  $('#page-description').textContent = titles[view][1];
  renderCameras();
}

function sourceFields() {
  const kind = form.elements.kind.value;
  $('#credential-fields').hidden = !['stream', 'onvif'].includes(kind);
  $('#env-field').hidden = !['stream', 'file'].includes(kind);
  $('#onvif-fields').hidden = kind !== 'onvif';
  const names = {local: 'Camera index', stream: 'Stream URL', onvif: 'ONVIF device endpoint', file: 'Absolute video file path'};
  $('#source-label').firstChild.textContent = names[kind];
  form.elements.source.type = kind === 'stream' ? 'password' : 'text';
  form.elements.source.required = !form.elements.source_env.value;
  $('#persistence-note').textContent = kind === 'local' ? 'Local camera registrations are saved on this computer.' : 'Addresses and credentials stay in memory. Network and file registrations are session only unless an environment variable is used.';
}

function openForm(preset) {
  form.reset(); onvifSession = ''; $('#form-error').textContent = '';
  if (preset) {
    form.elements.name.value = preset.name;
    form.elements.kind.value = preset.kind;
    form.elements.source.value = preset.endpoint ?? preset.source ?? '';
  }
  sourceFields(); $('#camera-dialog').showModal(); form.elements.name.focus();
}

document.querySelectorAll('.add-camera').forEach(node => node.addEventListener('click', () => openForm()));
document.querySelectorAll('.nav').forEach(node => node.addEventListener('click', () => switchView(node.dataset.view)));
$('#feed-filter').addEventListener('change', renderCameras);
function closeForm() { form.reset(); onvifSession = ''; $('#camera-dialog').close(); }
$('#close-dialog').addEventListener('click', closeForm); $('#cancel-dialog').addEventListener('click', closeForm);
$('#camera-dialog').addEventListener('cancel', () => { form.reset(); onvifSession = ''; });
form.elements.kind.addEventListener('change', () => { form.elements.source.value = form.elements.kind.value === 'local' ? '0' : ''; onvifSession = ''; sourceFields(); });
form.elements.source_env.addEventListener('input', sourceFields);
for (const name of ['source', 'username', 'password']) form.elements[name].addEventListener('input', () => { onvifSession = ''; });

$('#load-profiles').addEventListener('click', async () => {
  const node = $('#load-profiles'); node.disabled = true; $('#form-error').textContent = '';
  try {
    const result = await api('/api/onvif/profiles', {endpoint: form.elements.source.value,
      username: form.elements.username.value, password: form.elements.password.value});
    onvifSession = result.session; form.elements.profile.replaceChildren();
    result.profiles.forEach(profile => { const option = el('option', `${profile.name} · ${profile.media}`); option.value = String(profile.index); form.elements.profile.append(option); });
  } catch (error) { $('#form-error').textContent = error.message; }
  finally { node.disabled = false; }
});

form.addEventListener('submit', async event => {
  event.preventDefault(); const submit = form.querySelector('[type=submit]'); submit.disabled = true;
  try {
    const data = Object.fromEntries(new FormData(form));
    if (data.kind === 'onvif') { if (!onvifSession) throw new Error('Load camera profiles before registering.'); data.session = onvifSession; }
    await api('/api/cameras', data); closeForm(); notice('Camera registered. Test its connection, then start monitoring.'); await refresh();
  } catch (error) { $('#form-error').textContent = error.message; }
  finally { submit.disabled = false; }
});

$('#discover').addEventListener('click', async () => {
  const node = $('#discover'); node.disabled = true; node.textContent = 'Discovering…';
  try {
    const result = await api('/api/discover', {}); const container = $('#discovery-results'); container.replaceChildren();
    result.cameras.forEach(camera => container.append(button(`+ ${camera.name}`, () => openForm(camera))));
    notice(`${result.cameras.length} camera(s) found. ${result.note}`);
  } catch (error) { notice(error.message); }
  finally { node.disabled = false; node.textContent = 'Discover cameras'; }
});

$('#sound').addEventListener('click', async () => {
  if (audio) { await audio.close(); audio = null; $('#sound').textContent = 'Enable browser sound'; }
  else { audio = new AudioContext(); await audio.resume(); $('#sound').textContent = 'Mute browser sound'; }
});
setInterval(() => { $('#clock').textContent = new Date().toLocaleString(undefined, {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'}); }, 1000);
setInterval(refresh, 1000); refresh();
