'use strict';
// Administrator kirishi, boshlang‘ich sozlash va tilni boshqaradi.
const $ = id => document.getElementById(id);
let setup = false;
let locale = 'ko';
try { locale = localStorage.getItem('fireguard-language') === 'en' ? 'en' : 'ko'; } catch (_) {}
const copy = {
  ko: {login:'관리자 로그인', setup:'관리자 계정 설정', description:'모니터링 대시보드에 로그인하세요.', first:'처음 실행 시 관리자 계정을 생성하세요. 비밀번호는 12자 이상이어야 합니다.', id:'아이디', name:'관리자 이름', password:'비밀번호', submit:'로그인', create:'계정 생성', error:'아이디 또는 비밀번호를 확인하세요.', locked:'로그인 시도가 너무 많습니다. 5분 후 다시 시도하세요.', service:'서버에 연결할 수 없습니다.', footer:'FireGuard AI · 로컬 보안 모니터링'},
  en: {login:'Administrator login', setup:'Set up administrator', description:'Sign in to the monitoring dashboard.', first:'Create an administrator account. Use a password of at least 12 characters.', id:'ID', name:'Administrator name', password:'Password', submit:'Sign in', create:'Create account', error:'Check your ID and password.', locked:'Too many attempts. Try again in five minutes.', service:'Cannot connect to the server.', footer:'FireGuard AI · Local security monitoring'}
};
function render() {
  const t = copy[locale];
  document.documentElement.lang = locale;
  document.title = `FireGuard AI · ${setup ? t.setup : t.login}`;
  $('login-title').textContent = setup ? t.setup : t.login;
  $('login-description').textContent = setup ? t.first : t.description;
  $('username-label').textContent = t.id;
  $('name-label').textContent = t.name;
  $('password-label').textContent = t.password;
  $('login-submit').textContent = setup ? t.create : t.submit;
  $('login-footer').textContent = t.footer;
  $('login-language').textContent = locale === 'ko' ? 'EN' : '한국어';
  $('login-language').setAttribute('aria-label', locale === 'ko' ? 'Switch to English' : '한국어로 전환');
  $('name-field').hidden = !setup;
  $('name').required = setup;
  $('password').minLength = setup ? 12 : 1;
  $('password').autocomplete = setup ? 'new-password' : 'current-password';
}
$('login-language').addEventListener('click', () => {
  locale = locale === 'ko' ? 'en' : 'ko';
  try { localStorage.setItem('fireguard-language', locale); } catch (_) {}
  render();
});
$('login-form').addEventListener('submit', async event => {
  event.preventDefault();
  $('login-error').hidden = true;
  $('login-submit').disabled = true;
  try {
    const data = {username: $('username').value, password: $('password').value};
    if (setup) data.name = $('name').value;
    const response = await fetch(setup ? '/api/auth/setup' : '/api/auth/login', {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
    });
    if (!response.ok) {
      $('login-error').textContent = response.status === 429 ? copy[locale].locked : copy[locale].error;
      $('login-error').hidden = false;
      if (setup && response.status === 400) {
        const status = await fetch('/api/auth/status').then(value => value.json());
        if (!status.setup_required) { setup = false; render(); }
      }
      return;
    }
    $('password').value = '';
    location.replace('/');
  } catch (_) {
    $('login-error').textContent = copy[locale].service;
    $('login-error').hidden = false;
  } finally { $('login-submit').disabled = false; }
});
fetch('/api/auth/status').then(response => response.json()).then(status => {
  if (status.admin) return location.replace('/');
  setup = status.setup_required;
  render();
}).catch(() => { $('login-error').textContent = copy[locale].service; $('login-error').hidden = false; });
render();
