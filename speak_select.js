if('speechSynthesis' in window && !window.__wan0SynthGuarded){window.__wan0SynthGuarded=true;const _os=window.speechSynthesis.speak.bind(window.speechSynthesis);window.speechSynthesis.speak=(u)=>{try{_os(u);}catch(e){}};}
(() => {
  if (document.getElementById('wan0-speak-sel')) return;
  const sb = document.createElement('button');
  sb.id = 'wan0-speak-sel';
  sb.textContent = '🔊 Speak Selection';
  sb.style.cssText = 'position:fixed;bottom:18px;right:18px;z-index:9999;display:none;background:#ffb300;color:#000;font-weight:bold;border:none;cursor:pointer;padding:10px 16px;border-radius:8px;box-shadow:0 4px 12px #000';
  document.body.appendChild(sb);
  let selTxt = '', speaking = false, tmr = null;
  function setSt(s) {
    speaking = s;
    if (tmr) { clearTimeout(tmr); tmr = null; }
    sb.textContent = s ? "⏹ Don't Speak" : '🔊 Speak Selection';
    sb.style.background = s ? '#df1c24' : '#ffb300';
    sb.style.color = s ? '#fff' : '#000';
    sb.style.display = (s || window.getSelection().toString().trim()) ? 'block' : 'none';
  }
  function stopNow() {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    fetch('/speak?stop=1').catch(() => {});
    setSt(false);
  }
  function browserSpeakFallback(t) {
  if (!('speechSynthesis' in window)) { setSt(false); return; }
  window.speechSynthesis.cancel();
  const lgRaw = (localStorage.getItem('wan0_tip_lang') || document.documentElement.lang || navigator.language || 'en-CA').toLowerCase();
  const map = {en:'en-CA',fr:'fr-CA',es:'es-ES',de:'de-DE',ru:'ru-RU',pl:'pl-PL',uk:'uk-UA',ar:'ar-SA',zh:'zh-CN',ja:'ja-JP',ko:'ko-KR',hi:'hi-IN'};
  const lang = map[lgRaw] || lgRaw;
  const fire = () => {
    const u = new SpeechSynthesisUtterance(t);
    u.lang = lang;
    const vs = window.speechSynthesis.getVoices() || [];
    if (vs.length) {
      u.voice = vs.find(v => v.lang.toLowerCase() === lang.toLowerCase()) || vs.find(v => v.lang.toLowerCase().startsWith(lang.slice(0,2))) || vs[0];
    }
    u.onend = u.onerror = () => setSt(false);
    window.speechSynthesis.speak(u);
  };
  if ((window.speechSynthesis.getVoices() || []).length) fire();
  else { window.speechSynthesis.onvoiceschanged = fire; fire(); }
}
function speakNow(t) {
  if (!t) return;
  setSt(true);
  const estMs = Math.max(2500, t.split(/\s+/).length * 420 + 2500);
  tmr = setTimeout(() => setSt(false), estMs);
  fetch('/read_clip?lang=' + encodeURIComponent(localStorage.getItem('wan0_tip_lang') || 'EN'), {method: 'POST', body: t})
    .then(r => { if (!r.ok) throw 0; })
    .catch(() => browserSpeakFallback(t));
} function _unusedSpeak(t) { if(lg!=='en' && 'speechSynthesis' in window){ speechSynthesis.cancel(); const u=new SpeechSynthesisUtterance(t); u.lang=({fr:'fr-CA',ru:'ru-RU',de:'de-DE',pl:'pl-PL'})[lg]||lg; speechSynthesis.speak(u); return; }
    if (!t) return;
    setSt(true);
    const estMs = Math.max(2500, t.split(/\s+/).length * 420 + 2000);
    tmr = setTimeout(() => setSt(false), estMs);
    fetch('/read_clip?lang=' + encodeURIComponent(localStorage.getItem('wan0_tip_lang') || 'EN'), {method: 'POST', body: t}).catch(() => setSt(false));
  }
  sb.onmousedown = (e) => { e.preventDefault(); e.stopPropagation(); };
  document.addEventListener('mouseup', (e) => {
    if (e.target === sb || speaking) return;
    const t = window.getSelection().toString().trim();
    selTxt = t; sb.style.display = t ? 'block' : 'none';
  });
  sb.onclick = (e) => { e.preventDefault(); speaking ? stopNow() : speakNow(selTxt); };
})();
(() => {
  if (document.getElementById('wan0-i18n-bar')) return;
  const DICT = {
    "Home": {fr:"Accueil", ru:"Главная", de:"Start", pl:"Start"},
    "Live Console": {fr:"Console live", ru:"Консоль", de:"Konsole", pl:"Konsola"},
    "Radio HAT": {fr:"Radio VHF/FRS", ru:"Радио", de:"Funk", pl:"Radio"},
    "EOC HAT": {fr:"Poste EOC", ru:"Штаб", de:"Leitstelle", pl:"Sztab"},
    "Web HAT": {fr:"Veille web", ru:"Веб-сводка", de:"Web-Info", pl:"Sieć"},
    "Maven & Tech": {fr:"Dossiers & IA", ru:"База и ИИ", de:"Archiv & KI", pl:"Baza i AI"},
    "Matrix": {fr:"Fiches terrain", ru:"Карточки", de:"Karten", pl:"Karty"},
    "CLIPS LOG": {fr:"Journal clips", ru:"Записи", de:"Clips", pl:"Nagrania"},
    "CH HEALTH": {fr:"51 canaux", ru:"51 канал", de:"51 Kanäle", pl:"51 kanałów"},
    "INTEL": {fr:"Infos / Intel", ru:"Сводка", de:"Infos / Intel", pl:"Info / Intel"},
    "Scrape & Summarize Now": {fr:"Actualiser", ru:"Обновить", de:"Abrufen", pl:"Pobierz"},
    "Read Top 5 Digest": {fr:"Lire top 5", ru:"Озвучить топ-5", de:"Top 5 vorlesen", pl:"Czytaj top 5"},
    "Stop": {fr:"Stop", ru:"Стоп", de:"Stopp", pl:"Stop"},
    "Set Voice": {fr:"Voix Piper", ru:"Голос Piper", de:"Stimme", pl:"Głos"},
    "Archive Front Half": {fr:"Archiver (>48h)", ru:"В архив (>48ч)", de:"Archiv (>48h)", pl:"Archiwum (>48h)"},
    "Save Feeds & Options": {fr:"Enregistrer", ru:"Сохранить", de:"Speichern", pl:"Zapisz"},
    "Read": {fr:"Écouter", ru:"Слушать", de:"Vorlesen", pl:"Czytaj"},
    "Open": {fr:"Ouvrir", ru:"Открыть", de:"Öffnen", pl:"Otwórz"},
    "Vault": {fr:"Coffre", ru:"В сейф", de:"Tresor", pl:"Skarbiec"},
    "Drop": {fr:"Supprimer", ru:"Удалить", de:"Löschen", pl:"Usuń"},
    "OFFLINE SCANNER": {fr:"Recherche locale", ru:"Поиск офлайн", de:"Offline-Suche", pl:"Szukaj"}
  };
  const bar = document.createElement('div');
  bar.id = 'wan0-i18n-bar';
  bar.style.cssText = 'position:fixed;top:12px;right:16px;z-index:9999;background:#121b20;border:2px solid #c28f47;border-radius:7px;padding:5px 10px;font-family:monospace;font-size:12px;color:#e2e8f0;box-shadow:0 3px 10px rgba(0,0,0,.7)';
  const langs = ['EN','FR','RU','DE','PL'];
  function applyLang(lg) { fetch('/set_lang?lang='+lg.toLowerCase()).catch(()=>{});
    localStorage.setItem('wan0_tip_lang', lg);
    bar.querySelectorAll('button').forEach(b => {
      const on = b.dataset.lg === lg;
      b.style.setProperty('background', on ? '#c28f47' : 'transparent', 'important');
      b.style.setProperty('color', on ? '#0b1015' : '#cbd5e1', 'important');
      b.style.fontWeight = on ? 'bold' : 'normal';
    });
    const k = lg.toLowerCase();
    document.querySelectorAll('a,button,strong,th').forEach(el => {
      if (!el.dataset.wan0Full && el.children.length === 0 && el.textContent.trim()) el.dataset.wan0Full = el.textContent;
      const full = el.dataset.wan0Full || '';
      const m = full.match(/^([^A-Za-z]*)(.*)$/);
      const raw = (m ? m[2] : full).trim();
      const key = Object.keys(DICT).find(x => raw === x || raw.startsWith(x));
      if (key && el.children.length === 0) {
        const tr = (k === 'en') ? key : (DICT[key][k] || key);
        el.textContent = (m ? m[1] : '') + raw.replace(key, tr);
        el.title = full.trim();
      }
    });
  }
  bar.innerHTML = '<span style="color:#c28f47;margin-right:5px">LANG: </span>';
  langs.forEach(lg => {
    const btn = document.createElement('button');
    btn.dataset.lg = lg; btn.textContent = lg;
    btn.style.cssText = 'border:0;border-radius:4px;padding:2px 6px;margin:0 1px;cursor:pointer;font-family:monospace;font-size:11px';
    btn.onclick = () => applyLang(lg);
    bar.appendChild(btn);
  });
  document.body.appendChild(bar);
  applyLang(localStorage.getItem('wan0_tip_lang') || 'EN');
})();
(() => { if (!location.pathname.startsWith('/clips') || document.getElementById('wan0-sdr4-inline')) return; const d = document.createElement('div'); d.id='wan0-sdr4-inline'; d.style.cssText='margin:8px 0;padding:6px 10px;background:#14232c;border:1px solid #38bdf8;border-radius:6px;font-size:.92em;color:#7fdbff'; d.innerHTML='<b>Dongle 4 (Hobbyist &amp; 2m Repeater):</b> '; [['APRS (144.39)','aprs'],['NIAR1 (146.94)','niar1'],['NIAEM (146.92)','niaem'],['BCARC (146.52)','bcarc']].forEach(([l,p])=>{ const a=document.createElement('a'); a.href='#'; a.textContent='['+l+']'; a.style.cssText='color:#ffdc00;font-weight:bold;margin:0 6px'; a.onclick=e=>{e.preventDefault();fetch('/tune_sdr?preset='+p).then(r=>r.json()).then(x=>alert(x.ok?'Dongle 4 tuned: '+(x.frequency/1e6).toFixed(3)+' MHz':'Start :8095 first'));}; d.appendChild(a); }); document.body.appendChild(d); })();

(() => {
  if (window.__wan0ThemeInit) return; window.__wan0ThemeInit = true;
  const applyT = (t) => { document.documentElement.setAttribute('data-theme', t); localStorage.setItem('wan0_theme', t); };
  applyT(localStorage.getItem('wan0_theme') || 'dark');
  if (!document.querySelector('link[href*="wan0_theme.css"]')) {
    const lk = document.createElement('link'); lk.rel = 'stylesheet'; lk.href = '/wan0_theme.css'; document.head.appendChild(lk);
  }
  const addBtn = () => { const bar = document.getElementById('wan0-i18n-bar') || document.body; if (!bar || document.getElementById('wan0-theme-btn')) return;
  if (bar && !document.getElementById('wan0-theme-btn')) {
    const b = document.createElement('button'); b.id = 'wan0-theme-btn'; b.textContent = 'Theme';
    b.style.cssText = 'margin-left:8px;background:#1e3038;color:#7fdbff;border:1px solid #35505c;border-radius:4px;padding:2px 7px;cursor:pointer;font-family:monospace;font-size:11px;';
    b.onclick = () => applyT((localStorage.getItem('wan0_theme') || 'dark') === 'dark' ? 'light' : 'dark');
    bar.appendChild(b);
  } }; if (document.readyState==='loading') document.addEventListener('DOMContentLoaded', addBtn); else setTimeout(addBtn, 120);
})();

(() => {
  if (!['localhost','127.0.0.1'].includes(location.hostname) || document.getElementById('wan0-run-sel')) return;
  const rb = document.createElement('button'); rb.id = 'wan0-run-sel'; rb.textContent = '⚡ Run Selection';
  rb.style.cssText = 'position:fixed;bottom:18px;right:185px;z-index:9999;display:none;background:#10b981;color:#042f2e;font-weight:bold;border:none;cursor:pointer;padding:10px 14px;border-radius:8px;box-shadow:0 4px 12px #000';
  document.body.appendChild(rb);
  let cmdTxt = '';
  rb.onmousedown = e => { e.preventDefault(); e.stopPropagation(); };
  document.addEventListener('mouseup', e => { if (e.target !== rb) { cmdTxt = window.getSelection().toString().trim(); rb.style.display = cmdTxt ? 'block' : 'none'; } });
  rb.onclick = e => {
    e.preventDefault(); if (!cmdTxt) return; rb.textContent = '⏳ Running...';
    fetch('/api/run_cmd', {method:'POST', body:cmdTxt}).then(r=>r.text()).then(out=>{
      rb.textContent = '⚡ Run Selection';
      let box = document.getElementById('wan0-run-out');
      if (!box) { box = document.createElement('div'); box.id='wan0-run-out'; box.style.cssText='position:fixed;bottom:64px;right:18px;z-index:10000;max-width:640px;max-height:50vh;overflow:auto;background:#0d151a;color:#6ee7b7;border:2px solid #10b981;border-radius:8px;padding:12px;font-family:monospace;font-size:12px;white-space:pre-wrap;box-shadow:0 6px 20px #000'; document.body.appendChild(box); }
      box.innerHTML = "<div style='display:flex;justify-content:space-between;margin-bottom:6px'><b>⚡ OUTPUT</b><button onclick=\"this.parentNode.parentNode.remove()\" style='padding:1px 7px;cursor:pointer'>✕</button></div>" + out.replace(/</g,'&lt;');
    }).catch(()=>{ rb.textContent = '⚡ Run Selection'; });
  };
})();