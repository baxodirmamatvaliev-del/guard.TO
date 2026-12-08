'use strict';

// Mahalliy API ma'lumotlari, kamera boshqaruvi va ikki tilni ko'rsatadi.
const translations = {
  "Skip to content": "본문으로 건너뛰기",
  "Overview": "대시보드",
  "Live cameras": "실시간 카메라",
  "Event history": "이벤트 기록",
  "Camera management": "카메라 관리",
  "Settings": "설정",
  "Local workspace": "로컬 작업 공간",
  "Administrator": "관리자",
  "Logout": "로그아웃",
  "Connecting": "연결 중",
  "Live cameras and recent detection events.": "실시간 카메라와 최근 감지 이벤트를 확인하세요.",
  "Search cameras": "카메라 검색",
  "Add camera": "카메라 추가",
  "Monitoring summary": "모니터링 요약",
  "Cameras online": "연결된 카메라",
  "Active alerts": "현재 감지 알림",
  "Cameras with confirmed detections": "감지가 확인된 카메라 수",
  "Processed FPS": "처리 FPS",
  "Combined inference throughput": "전체 카메라의 초당 처리 프레임",
  "Recent events": "최근 이벤트",
  "Latest 200 stored events": "최근 저장된 이벤트 최대 200건",
  "Real camera frames · backend detection overlays": "실제 카메라 영상 · 감지 결과 표시",
  "Camera filter": "카메라 필터",
  "All": "전체",
  "Online": "연결됨",
  "Offline": "연결 안 됨",
  "Your monitoring workspace is ready": "카메라를 연결해 모니터링을 시작하세요",
  "Connect a camera to begin monitoring.": "카메라 추가 또는 자동 검색을 사용할 수 있습니다.",
  "Manage cameras": "카메라 관리",
  "Recent alerts": "최근 감지 알림",
  "Recorded detection events": "저장된 감지 이벤트",
  "View all": "전체 보기",
  "Browser alert sound": "브라우저 알림음",
  "Sound for new events in this browser": "이 브라우저에서 새 이벤트 발생 시 재생",
  "Enable": "켜기",
  "Mute": "끄기",
  "Camera registry": "등록된 카메라",
  "Connect, test and manage your video sources.": "영상 소스를 등록하고 연결 상태를 확인하세요.",
  "Discover cameras": "카메라 검색",
  "Camera": "카메라",
  "Source": "영상 소스",
  "Detector": "감지 엔진",
  "Connection": "연결 상태",
  "Actions": "관리",
  "Discovery checks local indices 0–3 and ONVIF multicast on your current subnet.": "현재 네트워크의 ONVIF 장치와 로컬 카메라 인덱스 0–3을 검색합니다.",
  "Latest 200 stored events · Asia/Seoul": "최근 저장된 이벤트 최대 200건 · 한국 시간",
  "Time": "일시",
  "Detection": "감지 결과",
  "Evidence": "증거 영상",
  "Language": "언어",
  "Korean is the default language.": "기본 언어는 한국어입니다.",
  "Local processing": "로컬 처리",
  "Detector loads when monitoring starts": "모니터링 시작 시 감지 엔진이 로드됩니다",
  "Registered cameras": "등록된 카메라",
  "FireGuard AI · Local workspace": "FireGuard AI · 로컬 작업 공간",
  "CAMERA SETUP": "카메라 설정",
  "Connect a camera": "카메라 연결",
  "Close": "닫기",
  "Camera name": "카메라 이름",
  "e.g. Production hall 01": "예: 생산동 카메라 01",
  "Source type": "영상 소스 유형",
  "MacBook / USB camera": "MacBook / USB 카메라",
  "RTSP / DVR / NVR stream": "RTSP / DVR / NVR 스트림",
  "ONVIF Profile S / T": "ONVIF Profile S / T",
  "Recorded video file": "녹화 영상 파일",
  "Hybrid V3 · both models": "Hybrid V3 · 두 모델 통합",
  "YOLO11n · smoke only": "YOLO11n · 연기 전용",
  "OpenCV · fire candidates": "OpenCV · 화재 후보",
  "Camera index": "카메라 인덱스",
  "Username": "사용자 이름",
  "Password": "비밀번호",
  "Environment variable (optional)": "환경 변수 (선택)",
  "Set it before starting FireGuard. Its value is never returned to the dashboard.": "FireGuard 실행 전에 설정하세요. 환경 변수 값은 대시보드에 표시되지 않습니다.",
  "Load camera profiles": "카메라 프로필 불러오기",
  "Stream profile": "스트림 프로필",
  "Load profiles first": "먼저 프로필을 불러오세요",
  "Verified clear reference image (optional)": "정상 장면 기준 이미지 (선택)",
  "Use a smoke-free and fire-free image from this camera. Geometric alignment is checked automatically.": "이 카메라에서 화재와 연기가 없는 장면을 사용하세요. 장면 정렬은 자동으로 확인합니다.",
  "Local camera registrations are saved on this computer.": "로컬 카메라 등록 정보는 이 컴퓨터에 저장됩니다.",
  "Cancel": "취소",
  "Register camera": "카메라 등록",
  "Detection unavailable": "감지 상태 확인 불가",
  "Stream URL": "스트림 URL",
  "ONVIF device endpoint": "ONVIF 장치 주소",
  "Absolute video file path": "영상 파일 절대 경로",
  "Addresses and credentials stay in memory. Network and file registrations are session only unless an environment variable is used.": "주소와 인증 정보는 메모리에서 관리합니다. 환경 변수를 사용하지 않은 네트워크·파일 등록은 현재 세션에만 유지됩니다.",
  "Start monitoring": "모니터링 시작",
  "Stop monitoring": "모니터링 중지",
  "Test connection": "연결 테스트",
  "Set clear reference": "정상 장면 기준 설정",
  "No confirmed detection": "확인된 감지 없음",
  "Checking candidate": "감지 후보 확인 중",
  "FIRE / SMOKE ALERT": "화재 / 연기 감지 알림",
  "Connecting / loading detector…": "연결 / 감지 엔진 로드 중…",
  "Dashboard connection lost": "대시보드 연결 끊김",
  "No cameras match this filter": "조건에 맞는 카메라가 없습니다",
  "Saved": "저장됨",
  "Session only": "현재 세션",
  "Start": "시작",
  "Stop": "중지",
  "Test": "테스트",
  "Remove": "삭제",
  "No cameras registered. Add a camera or run discovery.": "등록된 카메라가 없습니다. 카메라를 추가하거나 검색하세요.",
  "No recorded detections": "기록된 이벤트가 없습니다",
  "Confirmed events will appear here.": "감지 이벤트가 발생하면 여기에 표시됩니다.",
  "No events recorded.": "저장된 이벤트가 없습니다.",
  "No snapshot": "스냅샷 없음",
  "View snapshot ↗": "스냅샷 보기 ↗",
  "Unknown time": "일시 확인 불가",
  "Previous camera": "이전 카메라",
  "Loading detector": "감지 엔진 로드 중",
  "Local service online": "로컬 서비스 연결됨",
  "Service disconnected": "서비스 연결 끊김",
  "Camera status unavailable": "카메라 상태 확인 불가",
  "No cameras registered": "등록된 카메라 없음",
  "Discovering…": "검색 중…",
  "Camera registered. Test its connection, then start monitoring.": "카메라가 등록되었습니다. 연결 테스트 후 모니터링을 시작하세요.",
  "Load camera profiles before registering.": "등록하기 전에 카메라 프로필을 불러오세요.",
  "Clear reference requested for the next fresh frame. It resets after disconnection.": "다음 새 프레임으로 정상 장면 기준을 설정합니다. 연결이 끊기면 초기화됩니다.",
  "Verify this camera shows a smoke-free and fire-free scene. Use its next frame as a clear reference?": "이 카메라에 화재나 연기가 없음을 확인하셨나요? 다음 프레임을 정상 장면 기준으로 사용합니다.",
  "Remove this camera registration?": "이 카메라의 등록 정보를 삭제할까요?",
  "Connected": "연결됨",
  "Unavailable": "사용 불가",
  "Request failed": "요청 실패",
  "Service unavailable": "서비스 사용 불가",
  "Request timed out": "요청 시간이 초과되었습니다",
  "Frame decoded successfully": "영상 프레임을 정상적으로 수신했습니다",
  "No frame decoded. Check permissions, address, credentials and codec.": "프레임을 수신하지 못했습니다. 권한, 주소, 인증 정보와 코덱을 확인하세요.",
  "Monitoring failed. Check model files, device and event storage.": "모니터링 오류입니다. 모델 파일, 장치와 이벤트 저장소를 확인하세요.",
  "Frame interval exceeds the temporal gap. Reduce camera load or validate a larger confirmation gap.": "프레임 간격이 시간 분석 범위를 초과했습니다. 카메라 처리 부하를 확인하세요.",
  "Open menu": "메뉴 열기",
  "Primary navigation": "주요 메뉴",
  "Mobile menu": "모바일 메뉴",
  "Refresh the local dashboard and retry.": "로컬 대시보드를 새로고침한 후 다시 시도하세요.",
  "Invalid request. Check fields, camera access, ONVIF credentials and device clock.": "입력 항목, 카메라 접근 권한, ONVIF 인증 정보와 장치 시간을 확인하세요.",
  "Operation failed. Check local configuration and model files.": "작업을 완료하지 못했습니다. 로컬 설정과 모델 파일을 확인하세요."
};
const iconPaths = {
  "grid": "<rect x=\"3\" y=\"3\" width=\"7\" height=\"7\" rx=\"1.5\" />\n        <rect x=\"14\" y=\"3\" width=\"7\" height=\"7\" rx=\"1.5\" />\n        <rect x=\"3\" y=\"14\" width=\"7\" height=\"7\" rx=\"1.5\" />\n        <rect x=\"14\" y=\"14\" width=\"7\" height=\"7\" rx=\"1.5\" />",
  "camera": "<path d=\"M14.5 7.5 17 5h3a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-3l-2.5-2.5\" />\n        <rect x=\"3\" y=\"7\" width=\"12\" height=\"10\" rx=\"2\" />\n        <circle cx=\"9\" cy=\"12\" r=\"2.5\" />",
  "bell": "<path d=\"M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9\" />\n        <path d=\"M10 21h4\" />",
  "shield": "<path d=\"M12 22s8-3.5 8-10V5l-8-3-8 3v7c0 6.5 8 10 8 10Z\" />",
  "devices": "<rect x=\"3\" y=\"4\" width=\"18\" height=\"12\" rx=\"2\" />\n        <path d=\"M8 20h8M12 16v4\" />",
  "settings": "<circle cx=\"12\" cy=\"12\" r=\"3\" />\n        <path d=\"M19.4 15a1.8 1.8 0 0 0 .36 2l.06.06-2.12 2.12-.06-.06a1.8 1.8 0 0 0-2-.36 1.8 1.8 0 0 0-1.1 1.65V21h-3v-.09a1.8 1.8 0 0 0-1.1-1.65 1.8 1.8 0 0 0-2 .36l-.06.06-2.12-2.12.06-.06a1.8 1.8 0 0 0 .36-2A1.8 1.8 0 0 0 5 14.4H5v-3h.09a1.8 1.8 0 0 0 1.65-1.1 1.8 1.8 0 0 0-.36-2l-.06-.06 2.12-2.12.06.06a1.8 1.8 0 0 0 2 .36 1.8 1.8 0 0 0 1.1-1.65V4h3v.09a1.8 1.8 0 0 0 1.1 1.65 1.8 1.8 0 0 0 2-.36l.06-.06 2.12 2.12-.06.06a1.8 1.8 0 0 0-.36 2 1.8 1.8 0 0 0 1.65 1.1H21v3h-.09A1.8 1.8 0 0 0 19.4 15Z\" />",
  "search": "<circle cx=\"11\" cy=\"11\" r=\"7\" />\n        <path d=\"m20 20-4-4\" />",
  "plus": "<path d=\"M12 5v14M5 12h14\" />",
  "chevron": "<path d=\"m9 18 6-6-6-6\" />",
  "more": "<circle cx=\"5\" cy=\"12\" r=\"1\" fill=\"currentColor\" stroke=\"none\" />\n        <circle cx=\"12\" cy=\"12\" r=\"1\" fill=\"currentColor\" stroke=\"none\" />\n        <circle cx=\"19\" cy=\"12\" r=\"1\" fill=\"currentColor\" stroke=\"none\" />",
  "fire": "<path d=\"M12.8 2.6c.3 3.1-2 4.3-3.5 6.2-1.3 1.7-1.6 3.5-.4 5.4.1-2 1.3-3.2 2.5-4.5.2 2.3 2.3 3.3 2.3 5.7 0 1-.4 2-1.1 2.7 2.8-.4 5.4-2.7 5.4-6.5 0-3.4-2.1-6.6-5.2-9Z\" />",
  "smoke": "<path d=\"M5 8.5c.7-2.1 2.2-3.2 4.4-3.2 1.9 0 3.5.9 4.3 2.6.4-.2.9-.3 1.4-.3 2.2 0 3.9 1.7 3.9 3.8\" />\n        <path d=\"M4 13h16M6 17h12M9 21h6\" />",
  "check": "<path d=\"m5 12 4 4L19 6\" />",
  "clock": "<circle cx=\"12\" cy=\"12\" r=\"9\" />\n        <path d=\"M12 7v5l3 2\" />",
  "maximize": "<path d=\"M8 3H3v5M16 3h5v5M8 21H3v-5M16 21h5v-5\" />",
  "play": "<path d=\"m9 6 9 6-9 6V6Z\" />",
  "wifi": "<path d=\"M5 12.5a10 10 0 0 1 14 0M8 16a6 6 0 0 1 8 0\" />\n        <circle cx=\"12\" cy=\"20\" r=\"1\" fill=\"currentColor\" stroke=\"none\" />",
  "user": "<circle cx=\"12\" cy=\"8\" r=\"4\" />\n        <path d=\"M4 21a8 8 0 0 1 16 0\" />",
  "menu": "<path d=\"M4 7h16M4 12h16M4 17h16\" />",
  "close": "<path d=\"m6 6 12 12M18 6 6 18\" />"
};
const $ = selector => document.querySelector(selector);
const form = $('#camera-form');
let locale = 'ko';
try {
  locale = localStorage.getItem('fireguard-language') === 'en' ? 'en' : 'ko';
} catch (_) {/* Saqlash ixtiyoriy. */}
let token = '',
  cameras = [],
  events = [],
  onvifSession = '',
  polling = false;
let audio = null,
  newestEvent = null,
  view = 'overview',
  serviceOnline = false;
let frameCamera = '',
  registryKey = '',
  historyKey = '',
  summaryKey = '';
const cards = new Map(),
  staticText = [],
  staticAttributes = [];
Object.assign(translations, {
  'VISUAL MONITORING': '영상 모니터링',
  'No geometrically matched clear reference. Background-change smoke evidence is unavailable.': '정렬된 정상 장면 기준 이미지가 없습니다. 배경 변화 기반 연기 분석을 사용할 수 없습니다.',
  'Test uses the active monitoring connection; stop monitoring for a new connection test.': '현재 모니터링 연결로 테스트합니다. 새 연결 테스트를 하려면 모니터링을 중지하세요.',
  'Refresh the local dashboard before making changes': '로컬 대시보드를 새로고침한 후 다시 시도하세요.',
  'Request failed. Check fields, camera access, credentials and device clock.': '입력 항목, 카메라 접근 권한, 인증 정보와 장치 시간을 확인하세요.',
  'Operation failed. Check the local configuration and model files.': '작업을 완료하지 못했습니다. 로컬 설정과 모델 파일을 확인하세요.'
});
const t = text => locale === 'ko' ? translations[text] || text : text;
const countText = (ko, en) => locale === 'ko' ? ko : en;
const statusNames = {
  connected: ['연결됨', 'Connected'],
  connecting: ['연결 중', 'Connecting'],
  disconnected: ['연결 끊김', 'Disconnected'],
  stale: ['영상 지연', 'Stale'],
  stopped: ['중지됨', 'Stopped'],
  ended: ['영상 종료', 'Ended'],
  error: ['오류', 'Error'],
  unavailable: ['확인 불가', 'Unavailable']
};
const sourceNames = {
  local: 'MacBook / USB camera',
  stream: 'RTSP / DVR / NVR stream',
  onvif: 'ONVIF Profile S / T',
  file: 'Recorded video file'
};
function statusName(status) {
  const names = statusNames[status];
  return names ? names[locale === 'ko' ? 0 : 1] : t('Unavailable');
}
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = t(text);
  if (className) node.className = className;
  return node;
}
function userText(tag, text) {
  const node = el(tag);
  node.textContent = text;
  return node;
}
function icon(name) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  for (const [key, value] of Object.entries({
    width: 18,
    height: 18,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    'stroke-width': 1.8,
    'stroke-linecap': 'round',
    'stroke-linejoin': 'round',
    'aria-hidden': 'true'
  })) node.setAttribute(key, value);
  node.innerHTML = iconPaths[name] || iconPaths.camera;
  return node;
}
// Figma manbasidagi ikonalar o'zgartirilmasdan ishlatiladi.
document.querySelectorAll('[data-icon]').forEach(node => node.replaceChildren(icon(node.dataset.icon)));
const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
while (walker.nextNode()) {
  const node = walker.currentNode;
  if (translations[node.textContent.trim()]) staticText.push([node, node.textContent.trim()]);
}
document.querySelectorAll('[aria-label],[placeholder]').forEach(node => {
  for (const attr of ['aria-label', 'placeholder']) {
    const value = node.getAttribute(attr);
    if (translations[value]) staticAttributes.push([node, attr, value]);
  }
});
function applyLanguage() {
  document.documentElement.lang = locale;
  staticText.forEach(([node, key]) => {
    node.textContent = t(key);
  });
  staticAttributes.forEach(([node, attr, key]) => node.setAttribute(attr, t(key)));
  $('#language').textContent = locale === 'ko' ? 'EN' : '한국어';
  $('#admin-role').textContent = t('Administrator');
  document.querySelectorAll('.logout').forEach(node => {
    node.setAttribute('aria-label', t('Logout'));
    node.title = t('Logout');
    node.textContent = t('Logout');
  });
  $('#language').lang = locale === 'ko' ? 'en' : 'ko';
  $('#language').setAttribute('aria-label', locale === 'ko' ? 'Switch to English' : '한국어로 전환');
  registryKey = historyKey = summaryKey = '';
  for (const card of cards.values()) {
    const img = card.querySelector('img');
    if (img.dataset.url) URL.revokeObjectURL(img.dataset.url);
    card.remove();
  }
  cards.clear();
  sourceFields();
  switchView(view);
  renderEvents();
  renderStatus();
  renderSound();
  updateClock();
}
function notice(message) {
  $('#notice').textContent = t(message);
  $('#notice').hidden = !message;
}
async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    signal: AbortSignal.timeout(20000),
    cache: 'no-store'
  });
  if (response.status === 401) {
    location.replace('/login');
    throw new Error('Authentication required');
  }
  const result = await response.json();
  if (!response.ok) throw new Error(t(result.error || 'Request failed'));
  return result;
}
async function api(path, data) {
  return request(path, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-FireGuard-Token': token
    },
    body: JSON.stringify(data)
  });
}
function button(label, action, className = 'secondary') {
  const node = el('button', label, className);
  node.type = 'button';
  node.addEventListener('click', async () => {
    node.disabled = true;
    try {
      await action();
    } catch (error) {
      notice(error.name === 'TimeoutError' ? 'Request timed out' : error.message);
    } finally {
      node.disabled = false;
    }
  });
  return node;
}
function formatTime(stamp) {
  const date = new Date(stamp);
  return Number.isNaN(date.getTime()) ? t('Unknown time') : date.toLocaleString(locale === 'ko' ? 'ko-KR' : 'en-US', {
    timeZone: 'Asia/Seoul',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  });
}
function eventIdentity(event) {
  return event ? `${event.timestamp_utc}:${event.camera_id}:${event.snapshot || ''}` : null;
}
function cameraName(id) {
  return cameras.find(c => c.id === id)?.name || t('Previous camera');
}
function eventContent(event) {
  return [...new Set((event.detections || []).map(d => d.label === 'fire-candidate' ? countText('화재 후보', 'FIRE CANDIDATE') : d.label.toUpperCase()))].join(' + ');
}
function snapshotLink(event) {
  if (!event.snapshot) return el('span', 'No snapshot');
  const link = el('a', 'View snapshot ↗');
  link.href = `/api/snapshot/${encodeURIComponent(event.snapshot)}`;
  link.target = '_blank';
  link.rel = 'noopener';
  return link;
}
async function cameraAction(camera, action) {
  if (action === 'remove' && !confirm(t('Remove this camera registration?'))) return;
  const result = await api(`/api/cameras/${camera.id}/${action}`, {});
  if (action === 'test') notice(`${camera.name}: ${t(result.ok ? 'Connected' : 'Unavailable')} · ${t(result.message)}`);
  if (action === 'reference') notice('Clear reference requested for the next fresh frame. It resets after disconnection.');
  await refresh();
}
function cameraButtons(camera) {
  const start = button(camera.enabled ? 'Stop monitoring' : 'Start monitoring', () => {
    const current = cameras.find(c => c.id === camera.id);
    return cameraAction(current, current.enabled ? 'stop' : 'start');
  });
  start.classList.add('toggle-monitor');
  const reference = button('Set clear reference', async () => {
    if (confirm(t('Verify this camera shows a smoke-free and fire-free scene. Use its next frame as a clear reference?'))) await cameraAction(camera, 'reference');
  });
  reference.disabled = !serviceOnline || camera.status !== 'connected' || !camera.has_frame;
  return [start, button('Test connection', () => cameraAction(camera, 'test')), reference];
}
function createCard(camera) {
  const card = el('article', undefined, 'camera-card');
  card.dataset.id = camera.id;
  const title = el('div', undefined, 'camera-title');
  title.append(userText('strong', camera.name), el('span', '', 'badge connection'));
  const image = el('div', undefined, 'feed-image');
  image.tabIndex = 0;
  image.setAttribute('role', 'button');
  image.setAttribute('aria-label', countText(`${camera.name} 영상 확대`, `Expand ${camera.name}`));
  image.addEventListener('click', () => openFrame(camera.id));
  image.addEventListener('keydown', event => {
    if (['Enter', ' '].includes(event.key)) {
      event.preventDefault();
      openFrame(camera.id);
    }
  });
  const img = el('img');
  img.alt = countText(`${camera.name} 실제 감지 영상`, `${camera.name} annotated monitoring frame`);
  img.hidden = true;
  const placeholder = el('div', undefined, 'feed-placeholder');
  placeholder.append(icon('camera'), el('div', '', 'placeholder-text'));
  image.append(img, placeholder);
  const bottom = el('div', undefined, 'camera-bottom');
  bottom.append(el('span', '', 'state'), el('span', '', 'camera-fps'));
  const actions = el('div', undefined, 'camera-actions');
  actions.append(...cameraButtons(camera));
  card.append(title, image, bottom, actions, el('p', '', 'camera-warning'));
  return card;
}
async function updateFrame(card, camera) {
  if (!camera.has_frame || card.dataset.fetching === 'yes' || !serviceOnline) return;
  card.dataset.fetching = 'yes';
  try {
    const response = await fetch(`/api/frame/${camera.id}`, {
      signal: AbortSignal.timeout(8000),
      cache: 'no-store'
    });
    if (!response.ok) throw new Error('frame');
    const blob = await response.blob();
    if (!card.isConnected) return;
    const img = card.querySelector('img'),
      previous = img.dataset.url,
      url = URL.createObjectURL(blob);
    img.src = url;
    img.dataset.url = url;
    img.hidden = false;
    if (previous) URL.revokeObjectURL(previous);
    card.dataset.frameError = '';
    const current = cameras.find(item => item.id === camera.id);
    card.querySelector('.feed-placeholder').hidden = serviceOnline && current?.status === 'connected';
    if (frameCamera === camera.id) syncFrame();
  } catch (_) {
    card.dataset.frameError = 'yes';
    card.querySelector('.feed-placeholder').hidden = false;
  } finally {
    card.dataset.fetching = '';
  }
}
function matches(camera) {
  return camera.name.toLocaleLowerCase().includes($('#camera-search').value.trim().toLocaleLowerCase());
}
function detectionState(camera) {
  return camera.state === 'clear' ? 'No confirmed detection' : camera.state === 'checking' ? 'Checking candidate' : camera.state === 'alert' ? 'FIRE / SMOKE ALERT' : 'Detection unavailable';
}
function renderCameras() {
  const ids = new Set(cameras.map(c => c.id));
  for (const [id, card] of cards) if (!ids.has(id)) {
    const url = card.querySelector('img').dataset.url;
    if (url) URL.revokeObjectURL(url);
    card.remove();
    cards.delete(id);
  }
  const filter = $('#feed-filter').value;
  let visible = 0;
  for (const camera of cameras) {
    if (!cards.has(camera.id)) {
      const card = createCard(camera);
      cards.set(camera.id, card);
      $('#feeds').append(card);
    }
    const card = cards.get(camera.id);
    card.hidden = !matches(camera) || filter === 'connected' && camera.status !== 'connected' || filter === 'offline' && camera.status === 'connected';
    if (!card.hidden) visible++;
    card.classList.toggle('alert', camera.state === 'alert' && serviceOnline);
    const badge = card.querySelector('.connection');
    badge.textContent = statusName(camera.status);
    badge.className = `badge connection ${camera.status}`;
    card.querySelector('.toggle-monitor').textContent = t(camera.enabled ? 'Stop monitoring' : 'Start monitoring');
    card.querySelector('.state').textContent = t(detectionState(camera));
    card.querySelector('.camera-fps').textContent = `${Number(camera.fps || 0).toFixed(1)} FPS`;
    const placeholder = card.querySelector('.feed-placeholder');
    placeholder.hidden = camera.status === 'connected' && camera.has_frame && serviceOnline && !!card.querySelector('img').dataset.url && !card.dataset.frameError;
    card.querySelector('.placeholder-text').textContent = !serviceOnline ? t('Dashboard connection lost') : camera.status === 'connecting' ? t('Connecting / loading detector…') : `${statusName(camera.status)} · ${t('Detection unavailable')}`;
    card.querySelector('.camera-warning').textContent = (camera.warnings || []).map(t).join(' ');
    card.querySelectorAll('.camera-actions button').forEach((node, index) => {
      node.disabled = !serviceOnline || index === 2 && (camera.status !== 'connected' || !camera.has_frame);
    });
    if (['overview', 'live'].includes(view) && !card.hidden || frameCamera === camera.id) updateFrame(card, camera);
  }
  $('#empty').hidden = visible > 0;
  $('#empty h3').textContent = t(cameras.length ? 'No cameras match this filter' : 'Your monitoring workspace is ready');
  $('#feed-count').textContent = String(cameras.length);
  const nextKey = JSON.stringify([locale, serviceOnline, $('#camera-search').value, cameras.map(c => [c.id, c.name, c.kind, c.persistent, c.detector, c.status, c.enabled])]);
  if (nextKey !== registryKey) {
    registryKey = nextKey;
    const body = $('#camera-table');
    body.replaceChildren();
    for (const camera of cameras.filter(matches)) {
      const row = el('tr');
      row.append(userText('td', camera.name), el('td', `${t(sourceNames[camera.kind])} · ${t(camera.persistent ? 'Saved' : 'Session only')}`), el('td', camera.detector.toUpperCase()), el('td', statusName(camera.status)));
      const actions = el('td');
      actions.append(button(camera.enabled ? 'Stop' : 'Start', () => cameraAction(camera, camera.enabled ? 'stop' : 'start')), button('Test', () => cameraAction(camera, 'test')), button('Remove', () => cameraAction(camera, 'remove')));
      actions.querySelectorAll('button').forEach(node => node.disabled = !serviceOnline);
      row.append(actions);
      row.querySelectorAll('td').forEach((cell, index) => {
        cell.dataset.label = t(['Camera', 'Source', 'Detector', 'Connection', 'Actions'][index]);
      });
      body.append(row);
    }
    if (!body.children.length) {
      const row = el('tr'),
        cell = el('td', cameras.length ? 'No cameras match this filter' : 'No cameras registered. Add a camera or run discovery.');
      cell.colSpan = 5;
      row.append(cell);
      body.append(row);
    }
  }
  renderSummary();
  syncFrame();
}
function renderSummary() {
  const key = JSON.stringify([locale, $('#camera-search').value, cameras.map(c => [c.id, c.name, c.status, c.kind])]);
  if (key === summaryKey) return;
  summaryKey = key;
  const container = $('#summary-cards');
  container.replaceChildren();
  cameras.filter(matches).slice(0, 6).forEach(camera => {
    const node = button('', () => openFrame(camera.id), 'site-card');
    const mark = el('span', undefined, 'stat-icon blue');
    mark.append(icon('camera'));
    const text = el('div');
    text.append(userText('strong', camera.name), el('p', `${t(sourceNames[camera.kind])} · ${statusName(camera.status)}`));
    node.append(mark, text);
    container.append(node);
  });
  if (!container.children.length) container.append(el('p', cameras.length ? 'No cameras match this filter' : 'No cameras registered', 'subtle'));
}
function renderEvents() {
  const key = JSON.stringify([locale, events, cameras.map(c => [c.id, c.name])]);
  if (key === historyKey) return;
  historyKey = key;
  const list = $('#activity-list');
  list.replaceChildren();
  for (const event of events.slice(0, 5)) {
    const item = el('article', undefined, 'activity-item'),
      mark = el('span', undefined, 'event-icon');
    const smokeOnly = event.detections?.some(d => d.label === 'smoke') && !event.detections?.some(d => d.label === 'fire');
    mark.classList.toggle('smoke-event', !!smokeOnly);
    mark.append(icon(smokeOnly ? 'smoke' : 'fire'));
    item.append(mark, el('span', eventContent(event), 'badge alert'), el('p', cameraName(event.camera_id)), el('small', formatTime(event.timestamp_utc)), snapshotLink(event));
    list.append(item);
  }
  if (!events.length) {
    const quiet = el('div', undefined, 'quiet');
    quiet.append(el('strong', 'No recorded detections'), el('span', 'Confirmed events will appear here.'));
    list.append(quiet);
  }
  const body = $('#event-table');
  body.replaceChildren();
  for (const event of events) {
    const row = el('tr'),
      snapshot = el('td');
    snapshot.append(snapshotLink(event));
    row.append(el('td', formatTime(event.timestamp_utc)), userText('td', cameraName(event.camera_id)), el('td', eventContent(event)), snapshot);
    row.querySelectorAll('td').forEach((cell, index) => {
      cell.dataset.label = t(['Time', 'Camera', 'Detection', 'Evidence'][index]);
    });
    body.append(row);
  }
  if (!events.length) {
    const row = el('tr'),
      cell = el('td', 'No events recorded.');
    cell.colSpan = 4;
    row.append(cell);
    body.append(row);
  }
}
let devices = {},
  loading = [],
  eventsInitialized = false;
function renderStatus() {
  $('#service').textContent = t(serviceOnline ? loading.length ? 'Loading detector' : 'Local service online' : 'Service disconnected');
  $('.service-line').classList.toggle('offline', !serviceOnline);
  const online = cameras.filter(c => c.status === 'connected').length;
  $('#online').replaceChildren(document.createTextNode(serviceOnline ? `${online} ` : '— '), el('small', `/ ${cameras.length}`));
  $('#connection-note').textContent = !serviceOnline ? t('Camera status unavailable') : !cameras.length ? t('No cameras registered') : countText(`${cameras.length - online}대 중지 또는 연결 안 됨`, `${cameras.length - online} stopped or unavailable`);
  const alerts = cameras.filter(c => c.state === 'alert').length;
  $('#alerts').textContent = serviceOnline ? String(alerts) : '—';
  $('#fps').textContent = serviceOnline ? cameras.reduce((sum, c) => sum + Number(c.fps || 0), 0).toFixed(1) : '—';
  $('#event-count').textContent = serviceOnline ? String(events.length) : '—';
  $('#device').textContent = serviceOnline ? Object.entries(devices).map(([kind, device]) => `${kind.toUpperCase()} / ${device.toUpperCase()}`).join(' · ') || t('Detector loads when monitoring starts') : t('Service disconnected');
  document.querySelectorAll('.alert-count').forEach(node => {
    node.hidden = !serviceOnline || !alerts;
    node.textContent = String(alerts);
  });
  $('.notification-dot').hidden = !serviceOnline || !alerts;
}
async function refresh() {
  if (polling) return;
  polling = true;
  try {
    const state = await request('/api/state');
    token = state.token;
    if (state.admin) {
      $('#admin-name').textContent = state.admin.name;
      $('#admin-avatar').textContent = state.admin.name.trim().slice(0, 1).toUpperCase();
    }
    cameras = state.cameras;
    events = state.events;
    devices = state.devices;
    loading = state.loading;
    serviceOnline = true;
    const id = eventIdentity(events[0]);
    if (audio && eventsInitialized && id && newestEvent !== id) {
      const sound = audio.createOscillator(),
        gain = audio.createGain();
      sound.type = 'sine';
      sound.frequency.value = 880;
      gain.gain.value = .12;
      sound.connect(gain);
      gain.connect(audio.destination);
      sound.start();
      sound.stop(audio.currentTime + .5);
    }
    newestEvent = id;
    eventsInitialized = true;
    renderEvents();
  } catch (_) {
    serviceOnline = false;
    cameras = cameras.map(c => ({
      ...c,
      status: 'unavailable',
      state: 'unknown',
      fps: 0
    }));
  } finally {
    polling = false;
    renderStatus();
    renderCameras();
  }
}
function switchView(next) {
  view = ['overview', 'live', 'cameras', 'events', 'settings'].includes(next) ? next : 'overview';
  for (const section of ['live', 'cameras', 'events', 'settings']) $(`#${section}-view`).hidden = section === 'live' ? !['overview', 'live'].includes(view) : section !== view;
  $('.activity').hidden = view !== 'overview';
  $('.monitor-layout').classList.toggle('only-cameras', view === 'live');
  $('#camera-summary').hidden = view !== 'overview';
  $('.metrics').hidden = !['overview', 'live'].includes(view);
  document.querySelectorAll('.nav[data-view]').forEach(node => {
    node.classList.toggle('active', node.dataset.view === view);
    if (node.dataset.view === view) node.setAttribute('aria-current', 'page');else node.removeAttribute('aria-current');
  });
  const titles = {
    overview: ['Overview', 'Live cameras and recent detection events.'],
    live: ['Live cameras', 'Real camera frames · backend detection overlays'],
    cameras: ['Camera management', 'Connect, test and manage your video sources.'],
    events: ['Event history', 'Latest 200 stored events · Asia/Seoul'],
    settings: ['Settings', 'Local workspace']
  };
  $('#page-title').textContent = t(titles[view][0]);
  $('#page-description').textContent = t(titles[view][1]);
  document.title = `${t(titles[view][0])} · FireGuard AI`;
  $('#mobile-menu').hidden = true;
  $('#menu-toggle').setAttribute('aria-expanded', 'false');
  renderCameras();
}
function syncFrame() {
  if (!frameCamera || !$('#frame-dialog').open) return;
  const camera = cameras.find(c => c.id === frameCamera),
    card = cards.get(frameCamera),
    image = card?.querySelector('img');
  $('#frame-title').textContent = camera?.name || t('Previous camera');
  $('#frame-status').textContent = camera ? `${statusName(camera.status)} · ${Number(camera.fps || 0).toFixed(1)} FPS · ${t(detectionState(camera))}` : t('Unavailable');
  const available = serviceOnline && camera?.status === 'connected' && camera.has_frame && image?.dataset.url && !card.dataset.frameError;
  $('#large-frame').hidden = !available;
  $('#frame-unavailable').hidden = !!available;
  if (available && $('#large-frame').src !== image.src) $('#large-frame').src = image.src;
  $('#large-frame').alt = camera ? `${camera.name} · FIRE / SMOKE` : '';
  const key = JSON.stringify([locale, serviceOnline, camera?.id, camera?.enabled, camera?.status]);
  if ($('#frame-actions').dataset.key !== key) {
    $('#frame-actions').dataset.key = key;
    $('#frame-actions').replaceChildren(...(camera ? cameraButtons(camera) : []));
  }
}
function openFrame(id) {
  frameCamera = id;
  $('#frame-dialog').showModal();
  syncFrame();
  const camera = cameras.find(c => c.id === id);
  if (camera) updateFrame(cards.get(id), camera);
}
function sourceFields() {
  const kind = form.elements.kind.value;
  $('#credential-fields').hidden = !['stream', 'onvif'].includes(kind);
  $('#env-field').hidden = !['stream', 'file'].includes(kind);
  $('#onvif-fields').hidden = kind !== 'onvif';
  $('#source-label').firstChild.textContent = t({
    local: 'Camera index',
    stream: 'Stream URL',
    onvif: 'ONVIF device endpoint',
    file: 'Absolute video file path'
  }[kind]);
  form.elements.source.type = kind === 'stream' ? 'password' : 'text';
  form.elements.source.required = !(['stream', 'file'].includes(kind) && form.elements.source_env.value);
  $('#persistence-note').textContent = t(kind === 'local' ? 'Local camera registrations are saved on this computer.' : 'Addresses and credentials stay in memory. Network and file registrations are session only unless an environment variable is used.');
}
function resetProfiles() {
  onvifSession = '';
  form.elements.profile.replaceChildren(el('option', 'Load profiles first'));
  form.elements.profile.firstChild.value = '';
}
function openForm(preset) {
  form.reset();
  resetProfiles();
  $('#form-error').textContent = '';
  if (preset) {
    form.elements.name.value = preset.name;
    form.elements.kind.value = preset.kind;
    form.elements.source.value = preset.endpoint ?? preset.source ?? '';
  }
  sourceFields();
  $('#camera-dialog').showModal();
  form.elements.name.focus();
}
function closeForm() {
  form.reset();
  resetProfiles();
  $('#camera-dialog').close();
}
document.querySelectorAll('.add-camera').forEach(node => node.addEventListener('click', () => openForm()));
document.querySelectorAll('.nav[data-view]').forEach(node => node.addEventListener('click', () => switchView(node.dataset.view)));
$('#notifications').addEventListener('click', () => switchView('events'));
$('#camera-search').addEventListener('input', renderCameras);
document.querySelectorAll('[data-filter]').forEach(node => node.addEventListener('click', () => {
  $('#feed-filter').value = node.dataset.filter;
  document.querySelectorAll('[data-filter]').forEach(tab => {
    tab.classList.toggle('active', tab === node);
    tab.setAttribute('aria-pressed', String(tab === node));
  });
  renderCameras();
}));
$('#menu-toggle').addEventListener('click', () => {
  $('#mobile-menu').hidden = !$('#mobile-menu').hidden;
  $('#menu-toggle').setAttribute('aria-expanded', String(!$('#mobile-menu').hidden));
});
$('#close-dialog').addEventListener('click', closeForm);
$('#cancel-dialog').addEventListener('click', closeForm);
$('#camera-dialog').addEventListener('cancel', () => {
  form.reset();
  resetProfiles();
});
$('#close-frame').addEventListener('click', () => $('#frame-dialog').close());
$('#frame-dialog').addEventListener('close', () => {
  frameCamera = '';
  $('#large-frame').removeAttribute('src');
});
form.elements.kind.addEventListener('change', () => {
  form.elements.source.value = form.elements.kind.value === 'local' ? '0' : '';
  form.elements.source_env.value = '';
  resetProfiles();
  sourceFields();
});
form.elements.source_env.addEventListener('input', sourceFields);
for (const name of ['source', 'username', 'password']) form.elements[name].addEventListener('input', resetProfiles);
$('#load-profiles').addEventListener('click', async () => {
  const node = $('#load-profiles');
  node.disabled = true;
  $('#form-error').textContent = '';
  resetProfiles();
  try {
    const result = await api('/api/onvif/profiles', {
      endpoint: form.elements.source.value,
      username: form.elements.username.value,
      password: form.elements.password.value
    });
    onvifSession = result.session;
    form.elements.profile.replaceChildren();
    result.profiles.forEach(profile => {
      const option = el('option', `${profile.name} · ${profile.media}`);
      option.value = String(profile.index);
      form.elements.profile.append(option);
    });
  } catch (error) {
    $('#form-error').textContent = t(error.message);
  } finally {
    node.disabled = false;
  }
});
form.addEventListener('submit', async event => {
  event.preventDefault();
  const submit = form.querySelector('[type=submit]');
  submit.disabled = true;
  try {
    const data = Object.fromEntries(new FormData(form));
    if (data.kind === 'onvif') {
      if (!onvifSession) throw new Error(t('Load camera profiles before registering.'));
      data.session = onvifSession;
    }
    await api('/api/cameras', data);
    closeForm();
    notice('Camera registered. Test its connection, then start monitoring.');
    await refresh();
  } catch (error) {
    $('#form-error').textContent = t(error.message);
  } finally {
    submit.disabled = false;
  }
});
$('#discover').addEventListener('click', async () => {
  const node = $('#discover');
  node.disabled = true;
  node.textContent = t('Discovering…');
  try {
    const result = await api('/api/discover', {});
    const container = $('#discovery-results');
    container.replaceChildren();
    result.cameras.forEach(camera => container.append(button(`+ ${camera.name}`, () => openForm(camera))));
    notice(countText(`${result.cameras.length}대의 카메라를 찾았습니다. 등록할 장치를 선택하세요.`, `${result.cameras.length} camera(s) found. Select a device to register.`));
  } catch (error) {
    notice(error.message);
  } finally {
    node.disabled = false;
    node.textContent = t('Discover cameras');
  }
});
function renderSound() {
  [$('#sound'), $('#settings-sound')].forEach(node => {
    node.textContent = t(audio ? 'Mute' : 'Enable');
    node.setAttribute('aria-pressed', String(!!audio));
  });
}
async function toggleSound() {
  try {
    if (audio) {
      await audio.close();
      audio = null;
    } else {
      audio = new AudioContext();
      await audio.resume();
    }
    renderSound();
  } catch (_) {
    notice(countText('브라우저 알림음을 사용할 수 없습니다.', 'Browser audio is unavailable.'));
  }
}
$('#sound').addEventListener('click', toggleSound);
$('#settings-sound').addEventListener('click', toggleSound);
function toggleLanguage() {
  locale = locale === 'ko' ? 'en' : 'ko';
  try {
    localStorage.setItem('fireguard-language', locale);
  } catch (_) {/* Saqlash ixtiyoriy. */}
  notice('');
  applyLanguage();
}
document.querySelectorAll('.logout').forEach(node => node.addEventListener('click', async () => {
  try { await fetch('/api/auth/logout', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'}); }
  finally { location.replace('/login'); }
}));
$('#language').addEventListener('click', toggleLanguage);
$('#settings-language').addEventListener('click', toggleLanguage);
function updateClock() {
  $('#clock').textContent = `${new Date().toLocaleString(locale === 'ko' ? 'ko-KR' : 'en-US', {
    timeZone: 'Asia/Seoul',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })} · KST`;
}
document.addEventListener('keydown', event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    $('#camera-search').focus();
  }
  if (event.key === 'Escape') {
    $('#mobile-menu').hidden = true;
    $('#menu-toggle').setAttribute('aria-expanded', 'false');
  }
});
applyLanguage();
setInterval(updateClock, 1000);
setInterval(refresh, 1000);
refresh();
