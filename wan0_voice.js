(function(){
window.pop = function(el){
  try{ fetch(el.href, {mode:"no-cors"}); }catch(e){}
  return false;
};
  const PIPER_BASE = "http://" + "127.0." + "0.1:5002";
  let _spkCtrl = null, _spkLock = 0;
  window.stopSpeak = function(){
    if(_spkCtrl){ try{_spkCtrl.abort();}catch(e){} _spkCtrl = null; }
    fetch(PIPER_BASE + "/stop", {method:"POST"}).catch(()=>{});
    fetch("/review_stop").catch(()=>{});
    if("speechSynthesis" in window) window.speechSynthesis.cancel();
  };
  window.speakText = async function(txt){
    const now = Date.now();
    if(now - _spkLock < 650) return;
    _spkLock = now;
    const clean = String(txt || "").replace(/[*#_`>]/g, " ").replace(/\s+/g, " ").trim().slice(0, 1200);
    if(!clean) return;
    window.stopSpeak();
    _spkCtrl = new AbortController();
    if(["127.0.0.1","localhost",""].includes(location.hostname)){
      try{
        const r = await fetch(PIPER_BASE, {
          method:"POST",
          headers:{"Content-Type":"application/json"},
          body:JSON.stringify({text:clean}),
          signal:_spkCtrl.signal
        });
        if(r.ok) return;
      }catch(e){ if(e.name==="AbortError") return; }
    }
    if("speechSynthesis" in window){
      const u = new SpeechSynthesisUtterance(clean);
      window.speechSynthesis.speak(u);
    }
  };
  window.speakText = async function(txt){
    const clean = String(txt || "").replace(/[*#_`>]/g, " ").replace(/\s+/g, " ").trim().slice(0, 1200);
    if(!clean) return;
    window.stopSpeak();
    if(["127.0.0.1","localhost",""].includes(location.hostname)){
      try{const r=await fetch("/speak?text="+encodeURIComponent(clean));if(r.ok)return;}catch(e){}
    }
    if("speechSynthesis" in window){
      const u = new SpeechSynthesisUtterance(clean);
      window.speechSynthesis.speak(u);
    }
  };
  window.addEventListener("DOMContentLoaded", function(){
    if(document.getElementById("wan0-voice-dock")) return;
    const d = document.createElement("div");
    d.id = "wan0-voice-dock";
    d.style.cssText = "position:relative;width:100%;z-index:989;display:flex;flex-wrap:wrap;align-items:center;gap:6px;background:rgba(15,22,26,0.97);border-top:2px solid #2b6353;padding:8px 14px;box-shadow:0 4px 16px rgba(0,0,0,.45);color:#e2e8f0;font-family:sans-serif;font-size:1.15rem;padding:10px 14px;";
    document.getElementById("w0-mute").onclick = function(){ window.killAllAudio(); };
    const hub=document.getElementById("wan0-hub"); if(hub){hub.appendChild(d);}else{document.body.prepend(d);}
    const outBox = document.getElementById("w0-coach-out"), sel = document.getElementById("w0-clip-sel"), pttBtn = document.getElementById("w0-ptt");
    function refreshClips(){
      fetch("/api/clips_list").then(r=>r.json()).then(j=>{
        sel.innerHTML = '<option value="">-- Stored Clips --</option>' + (j.files||[]).map(f=>`<option value="${f}">${f}</option>`).join("");
      }).catch(()=>{});
    }
    refreshClips();
    async function sendAudioPayload(payload){
      outBox.style.display = "block"; outBox.innerHTML = "<em>⏳ Gemini listening to raw audio...</em>";
      try {
        const res = await fetch("/ask_audio", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
        const j = await res.json();
        const badge = j.recall ? '<span style="background:#f59e0b;color:#000;font-weight:800;padding:2px 6px;border-radius:4px;margin-right:6px;">⭐ RECALL CLIP</span>' : '';
        outBox.style.borderLeftColor = j.recall ? "#f59e0b" : "#2ecc40";
        outBox.innerHTML = badge + "<strong>[" + (j.file||"PTT") + "]</strong> " + String(j.reply||"").replace(/\n/g, "<br>");
        window.speakText(j.reply); refreshClips();
      } catch(e){ outBox.innerHTML = "<span style='color:#f87171'>Audio endpoint unreachable.</span>"; }
    }
    document.getElementById("w0-coach-clip").onclick = function(){
      if(!sel.value){ refreshClips(); outBox.style.display="block"; outBox.textContent="Select a stored clip first."; return; }
      sendAudioPayload({file: sel.value});
    };
    let rec = null, chunks = [], recording = false;
    pttBtn.onclick = async function(){
      if(!recording){
        try {
          const stream = await navigator.mediaDevices.getUserMedia({audio:true});
          rec = new MediaRecorder(stream); chunks = [];
          rec.ondataavailable = e => { if(e.data.size > 0) chunks.push(e.data); };
          rec.onstop = () => {
            stream.getTracks().forEach(t => t.stop());
            const blob = new Blob(chunks, {type: rec.mimeType || "audio/webm"});
            const reader = new FileReader();
            reader.onloadend = () => sendAudioPayload({b64: reader.result.split(",").pop(), mime: blob.type});
            reader.readAsDataURL(blob);
          };
          rec.start(); recording = true; pttBtn.textContent = "⏹ Stop / Send"; pttBtn.style.background = "#f59e0b"; pttBtn.style.color = "#000"; const hb=document.getElementById("w0-hdr-ptt"); if(hb){hb.textContent="⏹ Stop / Send";hb.style.background="#f59e0b";hb.style.color="#000";hb.style.borderColor="#fde047";}
        } catch(e){ outBox.style.display="block"; outBox.textContent="Mic blocked (use localhost or HTTPS): " + e; }
      } else { rec.stop(); recording = false; pttBtn.textContent = "🎙️ Talk"; pttBtn.style.background = "#16a34a"; pttBtn.style.color = "#fff"; const hb=document.getElementById("w0-hdr-ptt"); if(hb){hb.textContent="🎙️ Talk";hb.style.background="#16a34a";hb.style.color="#fff";hb.style.borderColor="#4ade80";} }
    };
    document.getElementById("w0-read").onclick = function(){ window.speakText((document.querySelector("main, .wrap, .container")||document.body).innerText.slice(0,3500)); };
    document.getElementById("w0-mute").onclick = function(){ window.killAllAudio(); };
  });
})();
(function(){
  const iv = setInterval(()=>{
    const ptt = document.getElementById("w0-ptt"), loop = document.getElementById("w0-loop");
    if(!ptt) return; clearInterval(iv);
    const origSpeak = window.speakText;
    window.speakText = async function(t){ await origSpeak(t); if(loop && loop.checked && ptt.textContent.includes("Talk") && !ptt.textContent.includes("...")){ setTimeout(()=>ptt.click(), 600); } };
    const origClick = ptt.onclick;
    ptt.onclick = async function(){
      await origClick.call(this);
      if(!ptt.textContent.includes("Talking")) return;
      try {
        const st = await navigator.mediaDevices.getUserMedia({audio:true});
        const ac = new AudioContext(), an = ac.createAnalyser(), src = ac.createMediaStreamSource(st);
        src.connect(an); const buf = new Uint8Array(an.fftSize); let spoke = false, quiet = 0;
        const tmr = setInterval(()=>{
          if(!ptt.textContent.includes("Talking")){ clearInterval(tmr); st.getTracks().forEach(x=>x.stop()); ac.close(); return; }
          an.getByteTimeDomainData(buf);
          const rms = Math.sqrt(buf.reduce((a,v)=>a+(v-128)*(v-128),0)/buf.length);
          if(rms > 6){ spoke = true; quiet = 0; } else if(spoke && ++quiet > 18){ clearInterval(tmr); st.getTracks().forEach(x=>x.stop()); ac.close(); ptt.click(); }
        }, 100);
      } catch(e){}
    };
  }, 300);
})();
window.killAllAudio = function(){
  const l = document.getElementById("w0-loop"); if(l) l.checked = false;
  window.stopSpeak();
  document.querySelectorAll("audio").forEach(a => { try{ a.pause(); a.currentTime = 0; }catch(e){} });
  const p = document.getElementById("w0-ptt"); if(p && p.textContent.includes("Talking")) p.click();
};
document.addEventListener("click", e => {
  if(e.target && /silence|kill/i.test(e.target.textContent || "")) window.killAllAudio();
});

document.addEventListener('click', e => { const b = e.target.closest('button'); if (b && b.id !== 'w--talk' && (/PTT|🎝/i.test(b.textContent))) document.getElementById('w0-ptt')?.click(); }); // w0-ptt-bind

setTimeout(() => { const t = document.getElementById('w0-talk'); if (t && !document.getElementById('w0-reload')) { const b = document.createElement('Button'); b.id = 'w0-reload'; b.textContent = '🔄 Refresh'; b.style.cssText = 'margin-left:8px;padding:10px 14px;font-size:1.15rem;background:#2b3a42;color:#e8dec8;border:1px solid #5c8a7d;border-radius:6px;cursor:pointer;'; b.onclick = () => location.reload(true); t.parentNode.insertBefore(b, t.nextSibling); } }, 300); // w0-reload

fetch("/api/lan_ip").then(r=>r.json()).then(d=>{ const t=document.getElementById("w0-talk"); if(t&&!document.getElementById("w0-lan")){ const sp=document.createElement("span"); sp.id="w0-lan"; sp.textContent="📡 "+d.url; sp.style.cssText="margin-left:8px;padding:4px 8px;background:#162127;color:#ffd000;border:1px solid #3c505c;border-radius:6px;font-family:monospace;font-size:.9rem;"; t.parentNode.insertBefore(sp, t.nextSibling); } }).catch(()=>{});

(function(){
  const st = document.createElement("style");
  st.textContent = `@keyframes w0ripple{0%{box-shadow:0 0 0 0 rgba(92,138,125,.42),0 0 0 0 rgba(212,184,114,.25)}70%{box-shadow:0 0 0 12px rgba(92,138,125,0),0 0 0 22px rgba(212,184,114,0)}100%{box-shadow:0 0 0 0 rgba(92,138,125,0),0 0 0 0 rgba(212,184,114,0)}}#w0-sel-pill{position:fixed;right:20px;bottom:20px;z-index:9999;display:none;align-items:center;gap:8px;background:#162127;border:1px solid #5c8a7d;border-radius:999px;padding:8px 14px;animation:w0ripple 2.2s infinite ease-out;font-family:"Quicksand",sans-serif;}#w0-sel-pill button{border:0;border-radius:999px;padding:6px 12px;font-weight:700;font-size:.86rem;cursor:pointer;}`;
  document.head.appendChild(st);
  const pill = document.createElement("div");
  pill.id = "w0-sel-pill";
  pill.innerHTML = `<button id="w0-sel-say" style="background:#2b6353;color:#e8dec8;">🔊 Speak</button><button id="w0-sel-ai" style="background:#9c6b25;color:#f5ebd6;border:1px solid #d4b872;">🧠 Ask AI</button>`;
  document.body.appendChild(pill);
  let selTxt = "";
  document.addEventListener("mouseup", () => {
    setTimeout(() => {
      const s = (window.getSelection()?.toString() || "").trim();
      if(s.length > 3){ selTxt = s.slice(0, 1200); pill.style.display = "flex"; }
      else { pill.style.display = "none"; }
    }, 30);
  });
  document.getElementById("w0-sel-say").onclick = () => { if(selTxt) window.speakText(selTxt); };
  document.getElementById("w0-sel-ai").onclick = async () => {
    if(!selTxt) return;
    const btn = document.getElementById("w0-sel-ai");
    btn.textContent = "⏳ Grokking...";
    try {
      const raw = await window.wan0Ask(1, "Explain and synthesize this passage concisely:", selTxt);
      const ans = (raw||"").replace(/&quot;/g,'"').replace(/&#x27;/g,"'").replace(/&amp;/g,"&");
      window.speakText(ans);
      alert(ans);
    } catch(e){ window.speakText(selTxt); }
    btn.textContent = "🧠 Ask AI";
  };
})();

(function(){
  let _unlocked = false;
  function _prime(){
    if(_unlocked || !("speechSynthesis" in window)) return;
    _unlocked = true;
    try{ const u = new SpeechSynthesisUtterance(" "); u.volume = 0; window.speechSynthesis.speak(u); }catch(e){}
  }
  window.addEventListener("touchstart", _prime, {passive:true, once:true});
  window.addEventListener("click", _prime, {passive:true, once:true});
  window.wan0VoiceChat = function(){
    _prime();
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if(!SR){
      const txt = (document.querySelector("main, .wrap, .card") || document.body).innerText.slice(0, 600);
      if(window.speakText) window.speakText(txt);
      return;
    }
    const hb = document.getElementById("w0-hdr-ptt");
    const rec = new SR(); rec.lang = "en-CA"; rec.interimResults = false;
    if(hb){ hb.textContent = "👂 Listening..."; hb.style.background = "#f59e0b"; hb.style.color = "#000"; }
    rec.onresult = async function(ev){
      const q = ev.results[0][0].transcript;
      if(hb){ hb.textContent = "🧠 Thinking..."; }
      const ctx = (document.querySelector("main, .wrap, .card") || document.body).innerText.slice(0, 1000);
      const ans = window.wan0Ask ? await window.wan0Ask(q, ctx) : q;
      if(hb){ hb.textContent = "🔊 Speaking..."; hb.style.background = "#2b6353"; hb.style.color = "#fff"; }
      if(window.speakText) await window.speakText(ans);
      if(hb){ hb.textContent = "🎙️ Talk"; hb.style.background = "#16a34a"; hb.style.color = "#fff"; }
    };
    rec.onerror = rec.onend = function(){
      if(hb && hb.textContent.includes("Listening")){ hb.textContent = "🎙️ Talk"; hb.style.background = "#16a34a"; hb.style.color = "#fff"; }
    };
    rec.start();
  };
})();
