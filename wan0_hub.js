(function(){
  const HATS = [
    {lbl:"🚨 EOC",c:"#dc2626",bg:"rgba(220,38,38,.15)",links:[["PMRRG Node","/pmrrg/index.html"],["Seed Matrix","/matrix#wall-o-sain"],["Ch.16 Rule","/index.html"]]},
    {lbl:"📻 RADIO",c:"#d97706",bg:"rgba(217,119,6,.15)",links:[["Live Clips","/clips"],["All Raw RX","/clips?raw=1"],["Community Radio Guide","/manuals/radio_prepper.html"]]},
    {lbl:"🌲 MAVEN",c:"#16a34a",bg:"rgba(22,163,74,.15)",links:[["Maven Craft","/maven_hat.html"],["Tension Tray","/matrix"],["Boreal Notes","/pmrrg/index.html"]]},
    {lbl:"🌐 WEB",c:"#0284c7",bg:"rgba(2,132,199,.15)",links:[["Fresh Wire","/web_hat.html"],["Weather & Geo","/web_hat.html#geo"],["Merge Trays","/matrix"]]},
    {lbl:"🎤 VOCAL",c:"#9333ea",bg:"rgba(147,51,234,.15)",links:[["PTT & Coach","#ptt"],["Recall Clips","/clips"]]},
    {lbl:"🧢 YOUR HAT$",c:"#0d9488",bg:"rgba(13,148,136,.15)",links:[["$20 Sovereign Kit","/index.html"],["Portable Zip","/wan0-hat-toolkit.zip"],["Custom Tray","/matrix"]]}
  ];
  window.addEventListener("DOMContentLoaded", function(){
    if(document.getElementById("wan0-hub")) return;
    if(/matrix|console|clips|maven|web_hat/.test(location.pathname)) document.body.classList.add("ops-view");
    const h = document.createElement("div"); h.id = "wan0-hub";
    h.style.cssText = "position:sticky;top:0;z-index:990;background:rgba(15,22,26,.96);border-bottom:1px solid #2a3c46;color:#e2e8f0;font-family:sans-serif;font-size:.82rem;";
    h.innerHTML = '<div id="w0-bar" style="display:flex;flex-wrap:wrap;gap:5px;padding:6px 10px;align-items:center;"></div><div id="w0-drw" style="display:none;padding:6px 12px;background:#0f172a;border-top:1px solid #1e293b;gap:8px;flex-wrap:wrap;"></div>';
    document.body.prepend(h);
    const bar = document.getElementById("w0-bar"), drw = document.getElementById("w0-drw"), tel = document.getElementById("w0-tel");
    HATS.forEach(x => {
      const b = document.createElement("button"); b.type = "button"; b.textContent = x.lbl;
      b.style.cssText = `background:${x.bg};color:#f8fafc;border:1px solid ${x.c};border-left:4px solid ${x.c};border-radius:8px;padding:5px 9px;font-weight:700;cursor:pointer;`;
      b.onclick = () => { drw.style.display = "flex"; drw.innerHTML = x.links.map(l => l.at(1)==="#key" ? `<button type="button" onclick="window.setHatKey()" style="background:#9333ea;color:#fff;border:none;border-radius:6px;padding:4px 9px;cursor:pointer;">🔑 Key</button>` : l.at(1)==="#ptt" ? `<button type="button" onclick="document.getElementById('w0-ptt')?.click()" style="background:#dc2626;color:#fff;border:none;border-radius:6px;padding:4px 9px;cursor:pointer;">🎙️ PTT</button>` : `<a href="${l.at(1)}" style="color:#7fdbff;text-decoration:none;padding:4px 8px;background:#162127;border-radius:6px;">${l.at(0)}</a>`).join("") + `<button type="button" onclick="this.parentNode.style.display='none'" style="margin-left:auto;background:none;border:none;color:#94a3b8;cursor:pointer;">✕</button>`; };
      bar.appendChild(b);
    });
        if(!document.getElementById("wan0-voice-dock") && !document.querySelector("script[src*=wan0_voice]")){const vs=document.createElement("script");vs.src="/wan0_voice.js";document.body.appendChild(vs);}
    const ptt=document.createElement("button");ptt.id="w0-hdr-ptt";ptt.type="button";ptt.textContent="🎙️ Talk";ptt.style.cssText="margin-left:auto;background:#16a34a;color:#fff;border:1px solid #4ade80;border-radius:8px;padding:5px 12px;font-weight:700;cursor:pointer;";ptt.onclick=()=>{if(!["127.0.0.1","localhost"].includes(location.hostname)&&window.wan0VoiceChat){window.wan0VoiceChat();return;}const el=document.getElementById("w0-ptt");if(el)el.click();};bar.appendChild(ptt);
    
    
    
  });
})();
