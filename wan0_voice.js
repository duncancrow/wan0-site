(function(){
  const PIPER_BASE = "http://" + "127.0." + "0.1:5002";
  window.stopSpeak = function(){
    fetch(PIPER_BASE + "/stop", {method:"POST"}).catch(()=>{});
    if("speechSynthesis" in window) window.speechSynthesis.cancel();
  };
  window.speakText = async function(txt){
    const clean = String(txt || "").replace(/[*#_`>]/g, " ").replace(/\s+/g, " ").trim();
    if(!clean) return;
    window.stopSpeak();
    try {
      const r = await fetch(PIPER_BASE + "/speak", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({text: clean})
      });
      if(r.ok) return;
    } catch(e){}
    if("speechSynthesis" in window){
      const u = new SpeechSynthesisUtterance(clean);
      u.rate = 1.0;
      window.speechSynthesis.speak(u);
    }
  };
  window.addEventListener("DOMContentLoaded", function(){
    if(document.getElementById("wan0-voice-dock")) return;
    const d = document.createElement("div");
    d.id = "wan0-voice-dock";
    d.style.cssText = "position:fixed;bottom:14px;left:14px;z-index:999;display:flex;gap:6px;background:rgba(15,22,26,0.92);border:1px solid #2b6353;padding:6px 10px;border-radius:999px;box-shadow:0 3px 12px rgba(0,0,0,.35);";
    d.innerHTML = '<button type="button" id="w0-read" style="background:#2b6353;color:#fff;border:none;border-radius:999px;padding:4px 10px;font-weight:700;cursor:pointer;font-size:.82rem;">🔊 Read Page</button><button type="button" id="w0-mute" style="background:#334155;color:#fff;border:none;border-radius:999px;padding:4px 9px;font-weight:700;cursor:pointer;font-size:.82rem;">⏹ Stop</button>';
    document.body.appendChild(d);
    document.getElementById("w0-read").onclick = function(){
      const main = document.querySelector("main, .wrap, .container") || document.body;
      window.speakText(main.innerText.slice(0, 3500));
    };
    document.getElementById("w0-mute").onclick = window.stopSpeak;
  });
})();
