import datetime, html, json, os, re, subprocess, urllib.parse

def _cap_time(fp):
    m = re.search(r"(\d{8}_\d{6})", os.path.basename(fp))
    if m:
        try:
            dt = datetime.datetime.strptime(m.group(1), "%Y%m%d_%H%M%S")
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    return datetime.datetime.fromtimestamp(os.path.getmtime(fp)).strftime("%Y-%m-%d %H:%M:%S")

def _sort_key(cdir, f):
    ch = int(m.group(1)) if (m := re.search(r"ch(\d+)", f, re.I)) else 99
    ts = m.group(1) if (m := re.search(r"(\d{8}_\d{6})", f)) else ""
    return (ts, -(1 if 15 <= ch <= 22 else 0), os.path.getmtime(os.path.join(cdir, f)))

def _scan(bdir, raw_m=False):
    c = os.path.join(bdir, "frs_records")
    if not os.path.exists(c): return []
    fs = sorted([f for f in os.listdir(c) if f.lower().endswith((".mp3",".wav"))],
                key=lambda f: _sort_key(c, f), reverse=True)
    low_ts, out = [], []
    for f in fs:
        fp = os.path.join(c, f)
        if not raw_m and (os.path.getsize(fp) < 6144 or not os.path.exists(fp + ".txt") or os.path.getsize(fp + ".txt") <= 2):
            continue
        ch = int(m.group(1)) if (m := re.search(r"ch(\d+)", f, re.I)) else 99
        mt = os.path.getmtime(fp)
        if not raw_m:
            if 15 <= ch <= 22 and any(abs(mt - t) <= 2.5 for t in low_ts): continue
            if ch < 15:
                if any(abs(mt - t) <= 2.5 for t in low_ts): continue
                low_ts.append(mt)
        sz_kb = round(os.path.getsize(fp) / 1024.0, 1)
        est_s = round(max(0.5, os.path.getsize(fp) / 4000.0), 1)
        raw_tx = open(fp+".txt", errors="ignore").read().strip() if os.path.exists(fp+".txt") else ""
        tx = raw_tx if raw_tx else "(no speech transcribed)"
        out.append({"time": _cap_time(fp), "file": f, "dur": f"{est_s}s ({sz_kb}K)", "text": tx})
    return out

def get_tattler(bdir): return _scan(bdir, False)[:5]

def render_clips(bdir, query):
    qs = urllib.parse.parse_qs(query)
    raw_m = next(iter(qs.get("raw", ())), "0") == "1"
    cf = os.path.basename(next(iter(qs.get("coach", ())), ""))
    banner = ""
    if cf and os.path.isfile(os.path.join(bdir, "frs_records", cf)):
        import voice_coach
        fp = os.path.join(bdir, "frs_records", cf)
        try:
            msg = voice_coach.coach_audio_gemini(fp)
        except Exception as e:
            msg = f"Coach error: {e}"
        rec = "RECALL CLIP: YES" in msg.upper()
        bc = "#f59e0b" if rec else "#2ecc40"
        tag = "⭐ RECALL CLIP // " if rec else ""
        banner = f"<div style='background:#14281d;border:2px solid {bc};padding:10px;margin:8px 0;color:{bc};line-height:1.45'>🎤 <strong>{tag}{html.escape(cf)}</strong>: {html.escape(msg)}</div>"
    rows = []
    for r in _scan(bdir, raw_m):
        q = urllib.parse.quote(r["file"])
        act = (f"<a href='#' onclick=\"playOne('{q}');return false\" style='color:#00e5ff;font-weight:bold'>🔊 Studio</a> | "
               f"<a href='#' onclick=\"revFrom('{q}');return false\" style='color:#00e676'>▶ Review &rarr; Now</a> | "
               f"<a href='/clips?coach={q}&raw={'1' if raw_m else '0'}' style='color:#2ecc40'>🎤 Coach</a> | "
               f"<a href='/tx_play?file={q}&ch=L' data-fn='{q}' style='color:#ff5252;font-weight:bold'>🔴 TX-L</a> | "
               f"<a href='/tx_play?file={q}&ch=R' style='color:#69f0ae;font-weight:bold'>🟢 TX-R</a>")
        rows.append(f"<tr><td style='white-space:nowrap'>{r['time']}</td><td style='white-space:nowrap'>{html.escape(r['file'])}</td><td style='white-space:nowrap;color:#ffb300'>{r['dur']}</td><td>{html.escape(r['text'])}</td><td style='white-space:nowrap'>{act}</td></tr>")
    tog = "<a href='/clips' style='color:#00e5ff'>[Verified Only]</a>" if raw_m else "<a href='/clips?raw=1' style='color:#00e5ff'>[All Raw]</a>"
    hdr = (f"<div style='margin-bottom:10px'><a href='/matrix' style='color:#00e5ff'>&larr; Matrix</a> | "
           f"<b>RECALL ({len(rows)})</b> | <a href='/channel_health' style='color:#ffb300'>📊 Channel Health</a> | {tog} | "
           f"<button onclick='stopRev()' style='background:#b71c1c;color:#fff;border:none;padding:3px 8px;cursor:pointer'>⏹ Stop Studio</button> <button onclick='abortTx()' style='background:#880e4f;color:#fff;border:none;padding:3px 8px;cursor:pointer;font-weight:bold'>⏹ Abort TX</button> "
           f"<span id='rev-now' style='color:#00e676'></span><audio id='rev-aud' style='display:none'></audio></div>")
    js = ("<script>var qList=[],qIdx=0,revTimer=null;"
          "function playOne(fn){stopRev();document.getElementById('rev-now').textContent='Playing '+decodeURIComponent(fn);fetch('/review_play?file='+encodeURIComponent(fn));}"
          "          function revFrom(fn){stopRev();var all=Array.from(document.querySelectorAll('a[data-fn]')).map(a=>decodeURIComponent(a.getAttribute('data-fn'))).reverse();"
          "var i=all.indexOf(decodeURIComponent(fn));qList=i>=0?all.slice(i):all;qIdx=0;playNext();}"
          "function playNext(){if(qIdx>=qList.length){document.getElementById('rev-now').textContent='Done.';return;}"
          "var f=qList[qIdx++];document.getElementById('rev-now').textContent='['+qIdx+'/'+qList.length+'] '+f;"
          "fetch('/review_play?file='+encodeURIComponent(f)).then(r=>r.json()).then(d=>{revTimer=setTimeout(playNext,Math.max(800,(d.ms||2500)+250));});}"
          "function abortTx(){fetch('/tx_stop');document.getElementById('rev-now').textContent='TX Aborted.';}"
          "          function stopRev(){qList=[];clearTimeout(revTimer);fetch('/review_stop');document.getElementById('rev-now').textContent='Stopped.';}"
          "</script>")
    return f"<link rel='stylesheet' href='/wan0_theme.css'><body style='background:#0b1015;color:#e8f6ff;font-family:monospace;padding:12px'>{hdr}{banner}<table border=1 bordercolor='#263849' cellpadding=6 style='border-collapse:collapse;width:100%'>{''.join(rows)}</table></body>" + js

def render_health(bdir):
    stats = {ch: {"keep": 0, "noise": 0, "bleed": 0, "other": 0, "last": "-"} for ch in range(1, 29)}
    cdir = os.path.join(bdir, "frs_records")
    if os.path.isdir(cdir):
        for fn in os.listdir(cdir):
            if fn.endswith(".txt"):
                m = re.search(r"ch(\d+)", fn, re.I)
                ch = int(m.group(1)) if m else 0
                if ch in stats:
                    stats[ch]["keep"] += 1
                    t = _cap_time(os.path.join(cdir, fn[:-4]))
                    if t > stats[ch]["last"]: stats[ch]["last"] = t
    lf = os.path.join(bdir, "channel_health.jsonl")
    if os.path.exists(lf):
        for line in open(lf, encoding="utf-8", errors="ignore"):
            try:
                d = json.loads(line)
                ch = int(d.get("ch", 0))
                if ch not in stats: continue
                st, rsn = d.get("status", ""), d.get("reason", "")
                t = datetime.datetime.fromtimestamp(int(d.get("ts", 0))).strftime("%Y-%m-%d %H:%M:%S")
                if t > stats[ch]["last"]: stats[ch]["last"] = t
                if st == "KEEP": stats[ch]["keep"] += 1
                elif "bleed" in rsn or "duplicate" in rsn: stats[ch]["bleed"] += 1
                elif "noise" in rsn or "buzz" in rsn: stats[ch]["noise"] += 1
                else: stats[ch]["other"] += 1
            except Exception:
                pass
    trows = []
    for ch in range(1, 29):
        s = stats[ch]
        bad = s["noise"] + s["bleed"] + s["other"]
        tot = s["keep"] + bad
        if bad >= 3 and s["noise"] > s["keep"]:
            v = "<span style='color:#ff5252;font-weight:bold'>🚫 NOISY / AVOID</span>"
        elif s["bleed"] >= 2 and s["bleed"] > s["keep"]:
            v = "<span style='color:#ffb300;font-weight:bold'>⚠️ ADJACENT BLEED</span>"
        elif s["keep"] >= 1:
            v = "<span style='color:#00e676;font-weight:bold'>✅ CLEAR / ACTIVE</span>"
        else:
            v = "<span style='color:#80deea'>🟢 QUIET / UNCROWDED</span>"
        trows.append(f"<tr><td><b>FRS #{ch:02d}</b></td><td>{v}</td><td>{s['keep']}</td><td>{s['noise']}</td><td>{s['bleed']}</td><td>{s['other']}</td><td>{tot}</td><td>{s['last']}</td></tr>")
    hdr = "<div style='margin-bottom:12px'><a href='/matrix' style='color:#00e5ff'>&larr; Matrix</a> | <a href='/clips' style='color:#00e5ff'>&larr; RECALL</a> | <b>📊 FRS CHANNEL HEALTH REPORT</b></div>"
    th = "<tr style='background:#141c24;color:#00e5ff'><th>Channel</th><th>Suitability</th><th>Verified</th><th>Noise/Buzz</th><th>Bleed/Dup</th><th>Other</th><th>Total</th><th>Last Seen</th></tr>"
    return f"<body style='background:#0b1015;color:#e8f6ff;font-family:monospace;padding:12px'>{hdr}<table border=1 bordercolor='#263849' cellpadding=6 style='border-collapse:collapse;width:100%'>{th}{''.join(trows)}</table></body>"

def render_health(bdir):
    st = {c: [0, 0, 0, 0, "-"] for c in range(1, 29)}
    cd = os.path.join(bdir, "frs_records")
    for fn in (os.listdir(cd) if os.path.isdir(cd) else []):
        if fn.endswith(".txt") and (m := re.search(r"(ch|frx)(\d+)", fn, re.I)):
            c = int(m.group(2)) + (15 if m.group(1).lower() == "frx" else 0)
            if c in st:
                st[c][0] += 1
                st[c][4] = max(st[c][4], _cap_time(cd + "/" + fn[:-4]))
    lf = os.path.join(bdir, "channel_health.jsonl")
    for ln in (open(lf) if os.path.exists(lf) else []):
        try:
            d = json.loads(ln); c = int(d.get("ch", 0))
            if c not in st: continue
            r = d.get("reason", "")
            t = datetime.datetime.fromtimestamp(int(d["ts"]))
            st[c][4] = max(st[c][4], t.strftime("%Y-%m-%d %H:%M:%S"))
            if d.get("status") == "KEEP": st[c][0] += 1
            elif "bleed" in r or "dup" in r: st[c][2] += 1
            elif "noise" in r or "buzz" in r: st[c][1] += 1
            else: st[c][3] += 1
        except Exception: pass
    rows = []
    for c in range(1, 29):
        k, n, b, o, ls = st[c]
        v = "🟢 QUIET"
        if n + b + o >= 3 and n > k: v = "🚫 NOISY / AVOID"
        elif b >= 2 and b > k: v = "⚠️ BLEED"
        elif k >= 1: v = "✅ CLEAR"
        lbl = f"FRS #{c:02d}" if c <= 22 else f"FRX #{c-15:02d} (CH {c})"
        rows.append(f"<tr><td><b>{lbl}</b></td><td>{v}</td>"
                    f"<td>{k}</td><td>{n}</td><td>{b}</td>"
                    f"<td>{o}</td><td>{k+n+b+o}</td><td>{ls}</td></tr>")
    hd = ("<a href='/matrix'>&larr; Matrix</a> | "
          "<a href='/clips'>&larr; RECALL</a> | <b>CHANNEL HEALTH</b>")
    th = ("<tr><th>CH</th><th>Status</th><th>OK</th><th>Noise</th>"
          "<th>Bleed</th><th>Other</th><th>Tot</th><th>Last</th></tr>")
    return ("<body style='background:#0b1015;color:#e8f6ff;"
            "font-family:monospace;padding:12px'>" + hd +
            "<table border=1 cellpadding=6>" + th +
            "".join(rows) + "</table></body>")
