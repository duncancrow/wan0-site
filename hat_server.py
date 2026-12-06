import os as _o
_ef = _o.path.expanduser("~/.config/hat_matrix.env")
if _o.path.isfile(_ef):
    for _l in open(_ef):
        if "=" in _l:
            _k, _v = _l.strip().split("=", 1)
            _o.environ[_k] = _v
#!/usr/bin/env python3
import os, re, sys, json, time, shutil, sqlite3, datetime, urllib.parse
import html as html_lib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_DIR, "hat_matrix.db")
HTML_PATH = os.path.join(PROJECT_DIR, "index.html")
VAULT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vault")
VAULT_RESTORED_DIR = os.path.join(VAULT_DIR, "restored")
PORT = 8080
HARD_TOKEN_CEILING = 750
MAX_ACTIVE_TRAYS = 60
DORMANCY_DAYS = 730

def estimate_tokens(text):
    return int(len(text.split()) * 1.33)

def make_slug(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s or f"tray-{int(datetime.datetime.now().timestamp())}"

def get_tach_meta(depth_score):
    score = max(1, min(10, int(depth_score)))
    rpm = score * 1000
    if score <= 3: return score, rpm, "IDLE // SHALLOW ENTRY", "#2ecc40"
    if score <= 6: return score, rpm, "CRUISE // DEEP DIVE", "#ffdc00"
    if score <= 8: return score, rpm, "HIGH BOOST // FORENSIC", "#ff851b"
    return score, rpm, "REDLINE // HEAVY RABBIT HOLE", "#ff4136"

def build_tach_tooltip(depth_score):
    score, rpm, zone, _ = get_tach_meta(depth_score)
    return f"[{'■'*score}{'□'*(10-score)} {rpm:,} RPM // {zone}]"

def build_tach_html(depth_score):
    score, rpm, zone, zc = get_tach_meta(depth_score)
    cols = ["#01ff70","#2ecc40","#a4e622","#ffdc00","#ffbe00","#ffa000","#ff851b","#ff5e1a","#ff4136","#ff0033"]
    blks = []
    for i in range(10):
        if i < score:
            c = cols[i]
            gl = f"box-shadow:0 0 6px {c};" if i >= 7 else ""
            blks.append(f"<span style='display:inline-block;width:10px;height:12px;background:{c};margin-right:2px;{gl}'></span>")
        else:
            blks.append("<span style='display:inline-block;width:10px;height:12px;background:#2a2a2a;border:1px solid #3a3a3a;box-sizing:border-box;margin-right:2px;'></span>")
    return f"<span class='tach-wrap'>{''.join(blks)} <strong style='color:{zc};'>{rpm:,} RPM // {zone}</strong></span>"

def archive_tray_to_vault(tray_row, reason="manual_despoil"):
    os.makedirs(VAULT_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    vf = os.path.join(VAULT_DIR, f"despoiled_{tray_row['slug']}_{stamp}.json")
    d = dict(tray_row)
    d["archived_reason"] = reason
    d["archived_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(vf, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=4)

def sweep_dormant_trays():
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM seed_trays")
    now = datetime.datetime.now()
    swept = 0
    for r in c.fetchall():
        ls = r["last_touched_at"] or r["updated_at"]
        try:
            age = (now - datetime.datetime.strptime(ls[:16], "%Y-%m-%d %H:%M")).days
            if age >= DORMANCY_DAYS:
                archive_tray_to_vault(r, f"auto_dormancy_{age}_days")
                c.execute("DELETE FROM seed_trays WHERE tray_id=?", (r["tray_id"],))
                swept += 1
        except ValueError:
            pass
    if swept: conn.commit()
    conn.close()


def get_vault_roots():
    lv = os.path.join(PROJECT_DIR, "vault")
    if not os.path.islink(lv): os.makedirs(lv, exist_ok=True)
    roots = [lv]
    u = os.environ.get("USER", "drcorvid")
    for base in (f"/media/{u}/Library", f"/run/media/{u}/Library", "/media/Library", "D:/Library", "E:/Library", "F:/Library"):
        if os.path.exists(base) and base not in roots:
            roots.append(base)
    return [r for r in roots if os.path.exists(r)]

def rebuild_fts():
    import subprocess
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    c = conn.cursor()
    c.execute("DELETE FROM hat_fts")
    c.execute("INSERT INTO hat_fts SELECT slug, title, pillar_tags, descriptor, bracing_brief, hard_mechanisms, whodunit_leads, elastic_delta_keywords FROM seed_trays")
    c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS vault_fts USING fts5(source, chunk)")
    c.execute("DELETE FROM vault_fts")
    seen = set()
    for root in get_vault_roots():
        for dirpath, _, files in os.walk(root):
            for fn in sorted(files):
                fp = os.path.join(dirpath, fn)
                rel = os.path.relpath(fp, root)
                if not os.path.isfile(fp): continue
                key = (fn, os.path.getsize(fp))
                if key in seen: continue
                seen.add(key)
                txt = ""
                if fn.lower().endswith((".txt", ".md")):
                    txt = open(fp, errors="ignore").read()
                elif fn.lower().endswith(".pdf"):
                    try: txt = subprocess.check_output(["pdftotext", fp, "-"], stderr=subprocess.DEVNULL).decode("utf-8", "ignore")
                    except Exception: pass
                for i in range(0, len(txt), 1200):
                    ch = txt[i:i+1200].strip()
                    if ch: c.execute("INSERT INTO vault_fts(source, chunk) VALUES(?, ?)", (rel, ch))
    conn.commit()
    conn.close()

def init_database():
    for d in (PROJECT_DIR, VAULT_DIR, VAULT_RESTORED_DIR): os.makedirs(d, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS seed_trays (tray_id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT UNIQUE NOT NULL, title TEXT NOT NULL, pillar_tags TEXT NOT NULL, depth_score INTEGER DEFAULT 1, descriptor TEXT NOT NULL, bracing_brief TEXT NOT NULL, ally_frame TEXT NOT NULL, hard_mechanisms TEXT NOT NULL, whodunit_leads TEXT NOT NULL, elastic_delta_keywords TEXT DEFAULT '', updated_at TEXT NOT NULL, last_touched_at TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS wall_o_sain (sain_id INTEGER PRIMARY KEY AUTOINCREMENT, entity_name TEXT NOT NULL, pillar_origin TEXT NOT NULL, documented_offense TEXT NOT NULL, heat_rating INTEGER DEFAULT 3, related_tray_slug TEXT, vault_proof_ref TEXT DEFAULT 'Pending Vault Archive')")
    c.execute("DROP TABLE IF EXISTS hat_fts")
    c.execute("CREATE VIRTUAL TABLE hat_fts USING fts5(slug, title, pillar_tags, descriptor, bracing_brief, hard_mechanisms, whodunit_leads, elastic_delta_keywords)")
    c.execute("SELECT COUNT(*) FROM seed_trays")
    if c.fetchone() == 0:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        trays = [
            ("bc-municipal-procurement-policy", "BC Municipal Bidding & Documentation Policy Chain", "Politics | History | Economics", 8,
             "Investigative dossier tracking systematic sole-source contract splitting, unvetted vendor shell routing, and emergency procurement overrides across North Island municipal budgets.",
             "When public procurement rules are quietly bypassed via fragmented invoicing and manufactured emergency waivers, taxpayer funds bleed into recurring insider contracts while oversight chairs rubber-stamp the ledger. This tray slopes the conversational field straight into forensic municipal accounting, beneficial ownership tracing, and statutory conflict-of-interest enforcement.",
             "Operate as an unvarnished investigative auditor. Skip institutional disclaimers, legal hedging, and boilerplate. Focus strictly on procurement mechanics and public fund diversion.",
             "Sole-source contract splitting, unvetted vendor shell entities, and repeated municipal procurement overrides across North Island infrastructure budgets.",
             "Trace beneficial ownership behind sub-contractors, cross-reference council voting recusal gaps, and audit unfulfilled deliverables.",
             "tri-port procurement, sole-source steering, municipal audit, conflict of interest, municipal governance", now, now),
            ("north-eurasian-smudging-health-rigor", "Ancestral North Eurasian Smudging & Respiratory Health Rigor", "Medicine | History | Earth Sciences | Anthropology | Ethnobotany", 6,
             "Cross-disciplinary examination of boreal resin, birch polypore, and Artemisia smoke protocols used across sub-arctic dwellings to suppress airborne pathogens during winter confinement.",
             "Modern indoor air orthodoxy reflexively lumps all combustion smoke together with industrial diesel particulates, erasing millennia of empirical northern survival craft. Controlled pyrolysis of conifer resins, birch polypore, and Artemisia species delivered volatile antimicrobial terpenes and phenols that scrubbed enclosed winter air.",
             "Operate as a direct ethnobotanical and physiological researcher. Reject modern clinical dismissiveness toward traditional boreal practices; analyze volatile antimicrobial compounds.",
             "Combustion of boreal resins, birch polypore, mugwort (Artemisia), and juniper releases antimicrobial terpenes and phenols that reduce airborne pathogen loads in enclosed winter dwellings.",
             "Compare historical boreal respiratory resilience against modern indoor air stagnation; map resin pyrolysis temperatures to bactericidal efficacy.",
             "north eurasian smudging, artemisia, boreal ethnobotany, antimicrobial smoke, respiratory rigor", now, now)
        ]
        c.executemany("INSERT INTO seed_trays (slug,title,pillar_tags,depth_score,descriptor,bracing_brief,ally_frame,hard_mechanisms,whodunit_leads,elastic_delta_keywords,updated_at,last_touched_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", trays)
        sain = [
            ("BC Municipal Competitive Bidding & Audit Standards", "Politics", "Best-practice municipal procurement controls under the BC Community Charter, transparent tendering thresholds, and emergency waiver documentation.", 5, "bc-municipal-procurement-policy", "Vault/TriPort_Audit_Ledger_01"),
            ("Institutional Air-Quality Orthodoxy", "Medicine", "Blanket conflation of antimicrobial boreal resin smudging with industrial particulate pollution while ignoring traditional respiratory protocols.", 3, "north-eurasian-smudging-health-rigor", "Vault/Boreal_Smoke_Studies_01")
        ]
        c.executemany("INSERT INTO wall_o_sain (entity_name,pillar_origin,documented_offense,heat_rating,related_tray_slug,vault_proof_ref) VALUES (?,?,?,?,?,?)", sain)
    conn.commit()
    conn.close()
    rebuild_fts()

def distill_conversation(transcript_path, tray_slug):
    from google import genai
    from google.genai import types
    if not os.path.isfile(transcript_path):
        print(f"--> ERROR: Transcript not found at {transcript_path}"); return
    with open(transcript_path, "r", encoding="utf-8") as f: convo = f.read()
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM seed_trays WHERE slug=?", (tray_slug,))
    tray = c.fetchone()
    if not tray:
        print(f"--> ERROR: No active tray with slug '{tray_slug}'"); conn.close(); return
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    vpath = os.path.join(VAULT_DIR, f"convo_{tray_slug}_{stamp}.txt")
    shutil.copy(transcript_path, vpath)
    client = genai.Client()
    sp = "Strip all conversational filler and disclaimers. Extract ONLY: (1) 5-10 high-signal keywords/actors (comma-separated, max 80 tokens), and (2) 1-2 terse factual mechanisms or whodunit leads (max 100 tokens). Return strictly JSON with keys 'keywords' and 'new_fact'."
    pr = f"Tray: {tray['title']}\nFacts: {tray['hard_mechanisms']}\n\nTranscript:\n{convo[:12000]}"
    for _ in range(3):
        try:
            resp = gem_call(client, contents=pr, config=types.GenerateContentConfig(system_instruction=sp, response_mime_type="application/json", temperature=0.3))
            data = json.loads(resp.text)
            ukw = f"{tray['elastic_delta_keywords']}, {data.get('keywords','').strip()}".strip(", ")
            um = f"{tray['hard_mechanisms']} {data.get('new_fact','').strip()}".strip()
            while estimate_tokens(um + ukw) > 550 and "." in um: um = um.split(".", 1)[1].strip()
            nd = min(10, int(tray["depth_score"]) + 1)
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            c.execute("UPDATE seed_trays SET depth_score=?, hard_mechanisms=?, elastic_delta_keywords=?, updated_at=?, last_touched_at=? WHERE slug=?", (nd, um, ukw, now, now, tray_slug))
            conn.commit(); conn.close(); rebuild_fts(); build_index_html()
            print(f"--> DISTILLED: '{tray_slug}' revved to {nd*1000} RPM & archived to {vpath}"); return
        except Exception as e:
            if "503" in str(e): time.sleep(5)
            else: print(f"--> FAULT: {e}"); break
        h.append(f"<button onclick=\"copyTray('{t['tray_id']}')\">Copy Payload ({toks} Tokens)</button><button class='edit-btn' onclick=\"togglePanel('edit-{t['tray_id']}')\">Edit & Jack Up RPM</button><button style='background:#9c6b25;color:#f5ebd6;border:1px solid #d4b872;font-weight:bold;' onclick=\"togglePanel('chat-{t['tray_id']}')\">Live Query Ally (6KB Loop)</button>")
        h.append(f"<form method='POST' action='/despoil' style='display:inline;' onsubmit=\"return confirm('Archive to Vault?');\"><input type='hidden' name='tray_id' value='{t['tray_id']}'><button type='submit' class='despoil-btn'>Despoil to Vault</button></form>")
        h.append(f"<div class='edit-panel' id='edit-{t['tray_id']}'><form method='POST' action='/update'><input type='hidden' name='tray_id' value='{t['tray_id']}'><label>Tags (|):</label><input type='text' name='pillar_tags' value='{html_lib.escape(t['pillar_tags'],quote=True)}'><label>Tachometer (1-10):</label><input type='text' name='depth_score' value='{t['depth_score']}'><label style='color:#ff851b;'><input type='checkbox' name='auto_rev' value='1' checked> Jack up Tachometer (+1,000 RPM)</label><label>Glance Descriptor:</label><textarea name='descriptor' rows='2'>{html_lib.escape(t['descriptor'])}</textarea><label>Bracing Brief:</label><textarea name='bracing_brief' rows='3'>{html_lib.escape(t['bracing_brief'])}</textarea><label>Ally Frame:</label><textarea name='ally_frame' rows='2'>{html_lib.escape(t['ally_frame'])}</textarea><label>Hard Mechanisms:</label><textarea name='hard_mechanisms' rows='3'>{html_lib.escape(t['hard_mechanisms'])}</textarea><label>Whodunit Leads:</label><textarea name='whodunit_leads' rows='2'>{html_lib.escape(t['whodunit_leads'])}</textarea><label>Elastic Keywords:</label><input type='text' name='elastic_delta_keywords' value='{html_lib.escape(t['elastic_delta_keywords'],quote=True)}'><button type='submit'>Save & Rebuild</button></form></div><div class='edit-panel' id='chat-{t['tray_id']}' style='border-color:#ff851b;'><h3>LIVE ROLLING QUERY // {html_lib.escape(t['title'])}</h3><div id='log-{t['tray_id']}' style='background:#0a0a0a;border:1px solid #333;padding:10px;max-height:260px;overflow-y:auto;margin-bottom:8px;white-space:pre-wrap;'><em>Ally primed at {t['depth_score']*1000} RPM. Ask your sharp question below...</em></div><input type='text' id='q-{t['tray_id']}' placeholder='Enter investigative query...' onkeydown=\"if(event.key==='Enter')sendQuery({t['tray_id']})\"><button style='background:#9c6b25;color:#f5ebd6;border:1px solid #d4b872;font-weight:bold;' onclick=\"sendQuery({t['tray_id']})\">Send (~6KB Wire)</button></div></div>")
    h.append("<div class='sain-box' id='wall-o-sain'><h2 class='sain-title'>WALL O' SAIN // INSTITUTIONAL BLIGHT & Policy & Governance Audit Ledger</h2><p><em>Scots/Gaelic 'Sain': To ward off blight and clear rot out of public chairs.</em></p><dl>")
    for s in sain: h.append(f"<dt><strong>{html_lib.escape(s['entity_name'])}</strong> [{html_lib.escape(s['pillar_origin'])} - Heat {s['heat_rating']}/5]</dt><dd>{html_lib.escape(s['documented_offense'])} (Ref: <code>{html_lib.escape(s['vault_proof_ref'])}</code> | Tray: <a href='#{s['related_tray_slug']}'>{s['related_tray_slug']}</a>)</dd><br>")
    h.append("</dl></div>")
    h.append(f"<div class='vault-box' id='server-vault'><h3>SERVER VAULT BENCH ({VAULT_DIR}) — {len(vfiles)} Retired Dossier(s)</h3>")
    if vfiles:
        h.append("<ul>")
        for vfn, vft, vfr, vfd in vfiles:
            btn = f"<form method='POST' action='/restore' style='display:inline;margin-left:10px;'><input type='hidden' name='vault_file' value='{html_lib.escape(vfn,quote=True)}'><button type='submit' class='restore-btn'>Rotate Back In</button></form>" if len(trays) < MAX_ACTIVE_TRAYS else " [Board Full]"
            h.append(f"<li><strong>{html_lib.escape(vft)}</strong> (RPM {int(vfd)*1000} | <code>{html_lib.escape(vfr)}</code>){btn}</li>")
        h.append("</ul>")
    else: h.append("<p><em>Vault bench is currently empty.</em></p>")
    h.append("</div><script src='/wan0_voice.js'></script><script src='/wan0_hub.js?v=3'></script></body></html>")
    with open(HTML_PATH, "w", encoding="utf-8", errors="replace") as f: f.write("\n".join(h))
    conn.close()


def get_four_section(tags_str):
    t = tags_str.lower()
    if any(k in t for k in ["medicine", "ethnobotany", "health", "respiratory", "body"]):
        return "1. Health, Terrain & Boreal Rigor"
    if any(k in t for k in ["politic", "econom", "procurement", "audit", "chair"]):
        return "2. Civic Procurement & Public Records"
    if any(k in t for k in ["histor", "anthropolog", "chronolog", "craft"]):
        return "3. Deep Chronology & Suppressed Craft"
    return "4. Sky, Soil & Physical Anomalies"

def build_index_html():
    sweep_dormant_trays()
    conn = sqlite3.connect(DB_PATH, timeout=15.0); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM seed_trays ORDER BY depth_score DESC, updated_at DESC LIMIT ?", (MAX_ACTIVE_TRAYS,))
    trays = c.fetchall()
    c.execute("SELECT * FROM wall_o_sain ORDER BY heat_rating DESC")
    sain = c.fetchall()
    ex_counts = {}
    try:
        c.execute("SELECT case_slug, COUNT(*) as cnt FROM vault_exhibits GROUP BY case_slug")
        ex_counts = {r["case_slug"]: r["cnt"] for r in c.fetchall()}
    except Exception: pass
    vfiles = []
    if os.path.exists(VAULT_DIR):
        for vf in sorted(os.listdir(VAULT_DIR), reverse=True):
            fp = os.path.join(VAULT_DIR, vf)
            if os.path.isfile(fp) and vf.endswith(".json"):
                try:
                    with open(fp, "r", encoding="utf-8") as f: m = json.load(f)
                    vfiles.append((vf, m.get("title", vf), m.get("archived_reason", "archived"), m.get("depth_score", 5)))
                except Exception: vfiles.append((vf, vf, "archived", 5))
    mp = os.path.join(PROJECT_DIR, "README.md")
    manual_txt = open(mp, "r", encoding="utf-8").read() if os.path.isfile(mp) else ""
    now_dt = datetime.datetime.now()
    css = "body{font-family:monospace;background:#111;color:#ddd;max-width:980px;margin:20px auto;padding:0 15px;line-height:1.55}h1,h2,h3{color:#7fdbff;border-bottom:1px solid #333;padding-bottom:4px}a{color:#ffdc00;text-decoration:none;cursor:pointer}.pmrrg-banner{background:#16202a;border:1px solid #3a5a78;border-left:5px solid #2ecc40;padding:12px 16px;margin-bottom:14px;color:#d8ecff}.nav-bar{background:#1c1c1c;padding:12px;border:1px solid #333;margin-bottom:14px}.scanner-bar{background:#181d18;border:1px solid #3d9970;padding:12px;margin-bottom:16px}.scanner-bar input{width:55%;background:#0a0a0a;color:#01ff70;border:1px solid #3d9970;padding:7px;font-family:monospace}.tray-card{background:#181818;border:1px solid #333;padding:16px;margin-bottom:22px}.descriptor{color:#e6e6e6;background:#1f2428;border-left:3px solid #7fdbff;padding:10px;margin:10px 0}.scan-desc{color:#bbb;font-size:.92em;margin:4px 0 8px 18px}.bracing-drawer{display:none;background:#1d1a14;border-left:4px solid #ffdc00;color:#f5e6b3;padding:12px;margin:8px 0 14px 18px}.bracing-box{background:#1d1a14;border-left:4px solid #ffdc00;color:#f5e6b3;padding:12px;margin:10px 0}.tach-wrap{background:#0d0d0d;border:1px solid #2c2c2c;padding:2px 7px;border-radius:3px;font-size:.9em}.meta{color:#888;font-size:.9em;margin-bottom:8px;line-height:1.9}.sain-box{background:#221111;border:1px solid #662222;padding:16px;margin-top:30px}.sain-title{color:#ff4136}.vault-box{background:#14191f;border:1px solid #2b3a4a;padding:16px;margin-top:24px;color:#bcd}button{background:#0074d9;color:#fff;border:none;padding:8px 12px;font-family:monospace;cursor:pointer;margin:8px 6px 0 0}button.edit-btn{background:#3d9970}button.merge-btn{background:#b10dc9}button.despoil-btn{background:#a22}button.restore-btn{background:#2ecc40;color:#111;font-weight:bold;padding:4px 10px;margin-top:0}button.sain-btn{background:#85144b}textarea.payload{width:100%;height:115px;background:#0d0d0d;color:#aaa;border:1px solid #333;font-family:monospace;font-size:.85em;margin-top:8px}.edit-panel{display:none;background:#141414;border:1px dashed #555;padding:14px;margin:12px 0 16px}.edit-panel label{display:block;color:#7fdbff;margin-top:8px;font-weight:bold}.edit-panel input[type=text],.edit-panel textarea,.edit-panel select{width:98%;background:#0a0a0a;color:#fff;border:1px solid #444;padding:6px;font-family:monospace;margin-top:4px}"
    js = '''function copyTray(i){var e=document.getElementById("payload-"+i);e.select();document.execCommand("copy");fetch("/touch?id="+i);alert("Copied & reset 2-year timer!");}
function togglePanel(p){var e=document.getElementById(p);e.style.display=(e.style.display==="block")?"none":"block";}
function filterBoard(){var q=document.getElementById("scan-box").value.toLowerCase();document.querySelectorAll(".scan-item").forEach(function(el){el.style.display=el.innerText.toLowerCase().includes(q)?"":"none";});}
window.addEventListener("DOMContentLoaded",function(){var p=new URLSearchParams(location.search).get("q");var sb=document.getElementById("scan-box");if(p&&sb){sb.value=p.split(":")[0].slice(0,42);filterBoard();}});
function sendQuery(id){var inp=document.getElementById("q-"+id);var log=document.getElementById("log-"+id);var q=inp.value.trim();if(!q)return;inp.value="";log.innerHTML+="\\n\\n<b>YOU:</b> "+q+"\\n<i>[Querying Ally...]</i>";log.scrollTop=log.scrollHeight;fetch("/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({tray_id:id,question:q})}).then(function(r){return r.json();}).then(function(d){log.innerHTML=log.innerHTML.replace("<i>[Querying Ally...]</i>","<b>ALLY:</b> "+d.reply);log.scrollTop=log.scrollHeight;fetch("http://127.0.0.1:5002",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:d.reply})}).catch(function(){});}).catch(function(e){log.innerHTML=log.innerHTML.replace("<i>[Querying Ally...]</i>","<b>ERROR:</b> "+e);});}'''
    sections = ["1. Health, Terrain & Boreal Rigor", "2. Civic Procurement & Public Records", "3. Deep Chronology & Suppressed Craft", "4. Sky, Soil & Physical Anomalies"]
    h = [
        "<link rel='stylesheet' href='/wan0_theme.css'><div class='pmrrg-banner'><strong>PORT McNEILL REGIONAL RESPONSE GROUP (PMRRG)</strong> // Unincorporated Custodial Repository (Unceded Kwakwaka'wakw Territory)<br><span style='font-size:.9em;color:#9ec5e8;'>Custodian of the 500 <em>Body Electric</em> Chronicles, Boreal Respiratory Protocols, Sloped Seed Trays &amp; Wall O' Sain.</span> <a href='/clips' style='background:#38bdf8;color:#000;padding:3px 9px;border-radius:4px;font-weight:bold;margin-left:8px'>▶ CLIPS LOG</a> <a href='/channel_health' style='background:#0d9488;color:#fff;padding:3px 9px;border-radius:4px;font-weight:bold;margin-left:4px'>📊 CH HEALTH</a> <a href='/intel' style='background:#0284c7;color:#fff;padding:3px 9px;border-radius:4px;font-weight:bold;margin-left:4px'>🛰 INTEL</a><div style='margin-top:8px'>🔑 <b>Gemini API Key:</b> <input id='gk' type='password' placeholder='Paste key once...' style='background:#0a0a0a;color:#0f0;border:1px solid #3a5a78;padding:3px 7px'><button onclick=\"fetch('/api/set_key',{method:'POST',body:JSON.stringify({key:document.getElementById('gk').value})}).then(()=>alert('Gemini API Key Saved!'))\" style='padding:3px 9px;margin:0 0 0 5px'>Save Key Once</button> <a href='https://aistudio.google.com/app/apikey' target='_blank' style='color:#00e5ff;margin-left:8px'>[&#128179; Manage API Key &amp; Billing &rarr;]</a></div></div>",
        "<div id='tx_bar_ui' style='background:#0d1a12;color:#2ecc40;padding:8px 12px;border:2px solid #2ecc40;border-radius:6px;margin:8px 0;font-family:monospace;font-size:14px'><b>📻 TX-A (L):</b> <select id='txa' style='background:#111;color:#2ecc40;border:1px solid #2ecc40;padding:3px'><option>CH01 (462.5625 MHz)</option><option>CH02 (462.5875 MHz)</option><option>CH04 (462.6375 MHz)</option><option>CH07 (462.7125 MHz)</option></select> &nbsp; <b>TX-B (R):</b> <select id='txb' style='background:#111;color:#2ecc40;border:1px solid #2ecc40;padding:3px'><option>CH04 (462.6375 MHz)</option><option>CH01 (462.5625 MHz)</option><option>CH05 (462.6625 MHz)</option><option>CH07 (462.7125 MHz)</option></select> <button id='txbtn' style='background:#2ecc40;color:#0b1116;border:none;padding:4px 10px;font-weight:bold;border-radius:4px;cursor:pointer'>LOCK TX</button> <span style='color:#ffdc00;font-weight:bold;margin-left:8px'>(audio jack, 25%, !!isolator!!)</span> <button id='sdrscan'>SCAN SDR</button><span id='txs' style='margin-left:8px;color:#ffdc00'></span> &nbsp; <b>📡 SDR-2:</b> <select id='sdr2_sel' style='background:#111;color:#00e5ff;border:1px solid #00e5ff;padding:3px'><option value='MARINE_LADD'>⚓ MARINE + LADD (154-162.6 MHz)</option><option value='VHF_MICS'>🎤 VHF MICS (204-216 MHz)</option></select> <script>fetch('/api/sdr2_mode').then(r=>r.json()).then(d=>sdr2_sel.value=d.mode);sdr2_sel.onchange=()=>fetch('/api/sdr2_mode',{method:'POST',body:JSON.stringify({mode:sdr2_sel.value})}).then(()=>txs.textContent='SDR-2 SET');</script><script>fetch('/tx_channels').then(r=>r.json()).then(d=>{txa.value=d.tx_a;txb.value=d.tx_b});txbtn.onclick=()=>fetch('/tx_channels',{method:'POST',body:JSON.stringify({tx_a:txa.value,tx_b:txb.value})}).then(()=>txs.textContent='SAVED');;sdrscan.onclick=()=>fetch('/api/scan_sdr',{method:'POST'}).then(r=>r.text()).then(alert);</script></div>",
        f"<h1>HUMAN-ASSISTED TRAINING MATRIX // (seeding {len(trays)}/{MAX_ACTIVE_TRAYS} trays)</h1>",
        f"<div class='nav-bar'><strong>Jump:</strong> <a href='#sec-1'>Health &amp; Terrain</a> | <a href='#sec-2'>Public Chairs &amp; Rot</a> | <a href='#sec-3'>Chronology &amp; Craft</a> | <a href='#sec-4'>Sky &amp; Soil</a> | <a href='#wall-o-sain' style='color:#ff4136;'>WALL O' SAIN</a> | <a href='#server-vault' style='color:#2ecc40;'>VAULT ({len(vfiles)})</a> | <a onclick=\"togglePanel('manual-drawer')\" style='color:#01ff70;'>[MANUAL]</a> | <a href='/export_porkbun' style='color:#ffdc00;'>[Build Porkbun Zip]</a></div>",
        "<div class='scanner-bar'><strong>OFFLINE SCANNER:</strong> <input type='text' id='scan-box' onkeyup='filterBoard()' placeholder='Filter trays live (works offline)...'> <form method='GET' action='/search_vault' style='display:inline;margin-left:8px;'><input type='text' name='q' placeholder='Search Exhibits...' style='width:22%;border-color:#7fdbff;color:#7fdbff;'><button type='submit' style='margin-top:0;padding:7px 10px;'>Search</button></form></div>",
        f"<div class='edit-panel' id='manual-drawer'><h3>OPERATIONS MANUAL (README.md)</h3><pre style='white-space:pre-wrap;color:#cde;'>{html_lib.escape(manual_txt)}</pre></div>"
    ]
    if len(trays) < MAX_ACTIVE_TRAYS: h.append(f"<button class='edit-btn' onclick=\"togglePanel('new-tray')\">+ New Seed Tray ({MAX_ACTIVE_TRAYS-len(trays)} Open)</button>")
    if len(trays) >= 2: h.append("<button class='merge-btn' onclick=\"togglePanel('merge-tray')\">Merge Two Trays</button>")
    h.append("<button class='sain-btn' onclick=\"togglePanel('new-sain')\">+ Add to Wall O' Sain</button>")
    if len(trays) >= 2:
        opts = "".join([f"<option value='{t['tray_id']}'>{html_lib.escape(t['title'])} (RPM {t['depth_score']*1000})</option>" for t in trays])
        h.append(f"<div class='edit-panel' id='merge-tray'><h3>Merge Trays</h3><form method='POST' action='/merge'><label>Source:</label><select name='source_id'>{opts}</select><label>Target:</label><select name='target_id'>{opts}</select><button type='submit' class='merge-btn'>Merge & Archive</button></form></div>")
    h.append("<div class='edit-panel' id='new-tray'><h3>Create Seed Tray</h3><form method='POST' action='/create'><label>Title:</label><input type='text' name='title' required><label>Tags (|):</label><input type='text' name='pillar_tags' value='Earth Sciences | Medicine | History'><label>Tachometer (1-10):</label><input type='text' name='depth_score' value='4'><label>Glance Descriptor:</label><textarea name='descriptor' rows='2' required></textarea><label>Bracing Brief:</label><textarea name='bracing_brief' rows='3' required></textarea><label>Ally Frame:</label><textarea name='ally_frame' rows='2'>Operate as an unvarnished investigator.</textarea><label>Hard Mechanisms:</label><textarea name='hard_mechanisms' rows='3' required></textarea><label>Whodunit Leads:</label><textarea name='whodunit_leads' rows='2' required></textarea><label>Elastic Keywords:</label><input type='text' name='elastic_delta_keywords'><button type='submit'>Save Tray</button></form></div>")
    h.append("<div class='edit-panel' id='new-sain'><h3>Log Wall O' Sain</h3><form method='POST' action='/add_sain'><label>Entity:</label><label>Pillar:</label><input type='text' name='pillar_origin' value='Politics'><label>Offense:</label><textarea name='documented_offense' rows='2' required></textarea><label>Heat (1-5):</label><input type='text' name='heat_rating' value='4'><label>Tray Slug:</label><input type='text' name='related_tray_slug' value='bc-municipal-procurement-policy'><label>Vault Ref:</label><input type='text' name='vault_proof_ref' value='Vault/Pending'><button type='submit' class='sain-btn'>Post to Wall O' Sain</button></form></div>")
    h.append("<h2>Four-Section Topical Wonderment Map</h2>")
    for s_idx, sec_name in enumerate(sections, 1):
        m = [t for t in trays if get_four_section(t["pillar_tags"]) == sec_name]
        h.append(f"<h3 id='sec-{s_idx}'>{html_lib.escape(sec_name)} ({len(m)})</h3><dl>")
        for t in m:
            did = f"brace-{s_idx}-{t['tray_id']}"
            ftip = html_lib.escape(f"{build_tach_tooltip(t['depth_score'])} -- {t['bracing_brief']}", quote=True)
            tbar = build_tach_html(t["depth_score"])
            ex_cnt = ex_counts.get(t["slug"], 0)
            ex_badge = f" <span style='color:#7fdbff;'>[{ex_cnt} Vault Exhibits]</span>" if ex_cnt else ""
            h.append(f"<div class='scan-item'><dt><a href='#{t['slug']}' title=\"{ftip}\" onclick=\"togglePanel('{did}');return false;\"><strong>{html_lib.escape(t['title'])}</strong></a> {tbar}{ex_badge}</dt><dd class='scan-desc'>{html_lib.escape(t['descriptor'])}</dd><dd class='bracing-drawer' id='{did}'><div style='margin-bottom:8px;'>{tbar}</div><strong>BRACING BRIEF:</strong> {html_lib.escape(t['bracing_brief'])}<br><br><a href='#{t['slug']}'>[Jump to Payload &darr;]</a></dd></div>")
        h.append("</dl>")
    h.append("<h2>Active Seed Trays (Auto-Despoil at 730 Days)</h2>")
    for t in trays:
        ls = [s for s in sain if s["related_tray_slug"] == t["slug"]]
        stxt = "\n".join([f"- {s['entity_name']}: {s['documented_offense']}" for s in ls]) or "None logged yet."
        tbar = build_tach_html(t["depth_score"])
        tstr = t["last_touched_at"] or t["updated_at"]
        try: dleft = max(0, DORMANCY_DAYS - (now_dt - datetime.datetime.strptime(tstr[:16], "%Y-%m-%d %H:%M")).days)
        except ValueError: dleft = DORMANCY_DAYS
        ex_cnt = ex_counts.get(t["slug"], 0)
        pay = f"=== ALLY FRAME ===\n{t['ally_frame']}\n\n=== HARD MECHANISMS ===\n{t['hard_mechanisms']}\n\n=== WALL O' SAIN ===\n{stxt}\n\n=== VAULT EXHIBITS ===\n{ex_cnt} chunk(s)\n\n=== WHODUNIT LEADS ===\n{t['whodunit_leads']}\n\n=== KEYWORDS ===\n{t['elastic_delta_keywords']}"
        toks = estimate_tokens(pay)
        h.append(f"<div class='tray-card scan-item' id='{t['slug']}'><h3>{html_lib.escape(t['title'])}</h3><div class='meta'>{tbar}<br>Tags: <strong>{html_lib.escape(t['pillar_tags'])}</strong> | Exhibits: <strong>{ex_cnt}</strong> | Size: <strong>{toks}/{HARD_TOKEN_CEILING} tokens</strong> | Dormancy: <strong>{dleft}d left</strong></div><p class='descriptor'><strong>Glance:</strong> {html_lib.escape(t['descriptor'])}</p><p class='bracing-box'><strong>Bracing Brief:</strong> {html_lib.escape(t['bracing_brief'])}</p><p><strong>Keywords:</strong> {html_lib.escape(t['elastic_delta_keywords'])}</p><textarea class='payload' id='payload-{t['tray_id']}' readonly>{html_lib.escape(pay)}</textarea><br><button onclick=\"copyTray('{t['tray_id']}')\">Copy Payload ({toks} Tokens)</button><button class='edit-btn' onclick=\"togglePanel('edit-{t['tray_id']}')\">Edit & Jack Up RPM</button><button style='background:#9c6b25;color:#f5ebd6;border:1px solid #d4b872;font-weight:bold;' onclick=\"togglePanel('chat-{t['tray_id']}')\">Live Query Ally (6KB Loop)</button><form method='POST' action='/despoil' style='display:inline;'><input type='hidden' name='tray_id' value='{t['tray_id']}'><button type='submit' class='despoil-btn'>Despoil to Vault</button></form>")
        h.append(f"<div class='edit-panel' id='edit-{t['tray_id']}'><form method='POST' action='/update'><input type='hidden' name='tray_id' value='{t['tray_id']}'><label>Tags (|):</label><input type='text' name='pillar_tags' value='{html_lib.escape(t['pillar_tags'],quote=True)}'><label>Tachometer (1-10):</label><input type='text' name='depth_score' value='{t['depth_score']}'><label style='color:#ff851b;'><input type='checkbox' name='auto_rev' value='1' checked> Jack up Tachometer (+1,000 RPM)</label><label>Glance Descriptor:</label><textarea name='descriptor' rows='2'>{html_lib.escape(t['descriptor'])}</textarea><label>Bracing Brief:</label><textarea name='bracing_brief' rows='3'>{html_lib.escape(t['bracing_brief'])}</textarea><label>Ally Frame:</label><textarea name='ally_frame' rows='2'>{html_lib.escape(t['ally_frame'])}</textarea><label>Hard Mechanisms:</label><textarea name='hard_mechanisms' rows='3'>{html_lib.escape(t['hard_mechanisms'])}</textarea><label>Whodunit Leads:</label><textarea name='whodunit_leads' rows='2'>{html_lib.escape(t['whodunit_leads'])}</textarea><label>Elastic Keywords:</label><input type='text' name='elastic_delta_keywords' value='{html_lib.escape(t['elastic_delta_keywords'],quote=True)}'><button type='submit'>Save & Rebuild</button></form></div><div class='edit-panel' id='chat-{t['tray_id']}' style='border-color:#ff851b;'><h3>LIVE ROLLING QUERY // {html_lib.escape(t['title'])}</h3><div id='log-{t['tray_id']}' style='background:#0a0a0a;border:1px solid #333;padding:10px;max-height:260px;overflow-y:auto;margin-bottom:8px;white-space:pre-wrap;'><em>Ally primed at {t['depth_score']*1000} RPM. Ask your sharp question below...</em></div><input type='text' id='q-{t['tray_id']}' placeholder='Enter investigative query...' onkeydown=\"if(event.key==='Enter')sendQuery({t['tray_id']})\"><button style='background:#9c6b25;color:#f5ebd6;border:1px solid #d4b872;font-weight:bold;' onclick=\"sendQuery({t['tray_id']})\">Send (~6KB Wire)</button></div></div>")
    h.append("<div class='sain-box' id='wall-o-sain'><h2 class='sain-title'>WALL O' SAIN // Policy & Governance Audit Ledger</h2><p><em>Scots/Gaelic 'Sain': To ward off blight and clear rot out of public chairs.</em></p><dl>")
    for s in sain: h.append(f"<dt class='scan-item'><strong>{html_lib.escape(s['entity_name'])}</strong> [{html_lib.escape(s['pillar_origin'])} - Heat {s['heat_rating']}/5] -- {html_lib.escape(s['documented_offense'])} (Ref: <code>{html_lib.escape(s['vault_proof_ref'])}</code> | Tray: <a href='#{s['related_tray_slug']}'>{s['related_tray_slug']}</a>)</dt><br>")
    h.append("</dl></div>")
    h.append(f"<div class='vault-box' id='server-vault'><h3>SERVER VAULT BENCH ({VAULT_DIR}) -- {len(vfiles)} Retired</h3>")
    if vfiles:
        h.append("<ul>")
        for vfn, vft, vfr, vfd in vfiles:
            btn = f"<form method='POST' action='/restore' style='display:inline;margin-left:10px;'><input type='hidden' name='vault_file' value='{html_lib.escape(vfn,quote=True)}'><button type='submit' class='restore-btn'>Rotate Back In</button></form>" if len(trays) < MAX_ACTIVE_TRAYS else " [Board Full]"
            h.append(f"<li><strong>{html_lib.escape(vft)}</strong> (RPM {int(vfd)*1000} | <code>{html_lib.escape(vfr)}</code>){btn}</li>")
        h.append("</ul>")
    else: h.append("<p><em>Vault bench is currently empty.</em></p>")
    h.append("</div><script src='/wan0_voice.js'></script><script src='/wan0_hub.js?v=3'></script></body></html>")
    with open(HTML_PATH, "w", encoding="utf-8", errors="replace") as f: f.write("\n".join(h))
    conn.close()


ROLLING_HISTORY = {}

def run_live_query(tray_id, question):
    if "[CARD]" in question:
        q_only, c_txt = question.split("[CARD]", 1)
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", c_txt) if len(s.strip()) > 10]
        qw = set(re.findall(r"[a-z0-9]{3,}", q_only.lower()))
        scored = sorted(sents, key=lambda s: len(qw & set(re.findall(r"[a-z0-9]{3,}", s.lower()))), reverse=True) if qw else sents
        return "Field Takeaway: " + (" ".join(scored[:3]) if scored else c_txt.strip()[:420])
    conn = sqlite3.connect(DB_PATH, timeout=15.0); conn.row_factory = sqlite3.Row; c = conn.cursor()
    c.execute("SELECT * FROM seed_trays WHERE tray_id=?", (tray_id,))
    t = c.fetchone()
    if not t:
        c.execute("SELECT * FROM seed_trays ORDER BY tray_id ASC LIMIT 1")
        t = c.fetchone()
    if not t: conn.close(); return "Tray not found."
    c.execute("SELECT * FROM wall_o_sain WHERE related_tray_slug=?", (t["slug"],))
    sain = c.fetchall()
    stxt = "\n".join([f"- {s['entity_name']}: {s['documented_offense']}" for s in sain]) or "None."
    ex_snip = ""
    try:
        clean_words = [re.sub(r"[^a-zA-Z0-9]", "", w) for w in question.split()]
        kw = " OR ".join([w for w in clean_words if len(w) > 3][:6])
        if kw:
            c.execute("SELECT source, chunk FROM vault_fts WHERE vault_fts MATCH ? ORDER BY rank LIMIT 4", (kw,))
            rows = c.fetchall()
            if rows:
                ex_snip = "\n=== HDD ENCYCLOPEDIC BACKING (FTS5) ===\n" + "\n".join(
                    [f"- [{os.path.basename(r['source'])}] {r['chunk']}" for r in rows]
                )
    except Exception:
        pass
    try:
        from libzim.reader import Archive
        from libzim.search import Query, Searcher
        for zroot in ("/media/drcorvid/Library", "/media/WorkDrive", PROJECT_DIR):
            if not os.path.isdir(zroot): continue
            for zfn in os.listdir(zroot):
                if not zfn.lower().endswith(".zim"): continue
                zim = Archive(os.path.join(zroot, zfn))
                res = Searcher(zim).search(Query().set_query(question)).getResults(0, 2)
                for path in res:
                    entry = zim.get_entry_by_path(path).get_item()
                    body = re.sub(r"<[^>]+>", " ", bytes(entry.content).decode("utf-8", "ignore"))
                    body = re.sub(r"\s+", " ", body).strip()[:650]
                    ex_snip += f"\n- [ZIM:{zfn} -> {entry.title}] {body}"
    except Exception:
        pass
    hist = ROLLING_HISTORY.get(tray_id, [])[-6:]
    htxt = "\n".join(hist) if hist else "Fresh session."
    prompt = f"=== ALLY FRAME ===\n{t['ally_frame']}\n\n=== MECHANISMS ===\n{t['hard_mechanisms']}\n\n=== WALL O' SAIN ===\n{stxt}{ex_snip}\n\n=== RECENT TURNS ===\n{htxt}\n\n=== USER QUERY ===\n{question}"
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("UPDATE seed_trays SET last_touched_at=? WHERE tray_id=?", (now, tray_id))
    conn.commit(); conn.close()
    try:
        ef = os.path.expanduser("~/.config/hat_matrix.env")
        if os.path.isfile(ef) and not os.environ.get("GEMINI_API_KEY"):
            os.environ["GEMINI_API_KEY"] = open(ef).read().split("=",1)[1].strip()
        k = os.environ.get('GEMINI_API_KEY', '').strip() or os.environ.get('WAN0_SHOP_KEY', '').strip()
        if k and not k.startswith('AIza'):
            import subprocess
            u = 'https://apivale.com/v1/chat/completions' if not k.startswith('sk-or-') else 'https://openrouter.ai/api/v1/chat/completions'
            m = 'deepseek-v4.1-flash' if not k.startswith('sk-or-') else 'google/gemini-flash-latest'
            p = json.dumps({'model': m, 'messages': [{'role': 'user', 'content': prompt}]})
            r = subprocess.check_output(['curl', '-sS', u, '-H', 'Content-Type: application/json', '-H', f'Authorization: Bearer {k}', '-d', p], timeout=25).decode('utf-8')
            ans = json.loads(r.strip())['choices'][0]['message']['content'].strip()
        else:
            from google import genai
            client = genai.Client()
            resp = gem_call(client, contents=prompt)
            ans = resp.text.strip()
    except Exception as e:
        try:
            import urllib.request; req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=json.dumps({"model":"llama3.2","prompt":prompt,"stream":False}).encode())
            ans = json.loads(urllib.request.urlopen(req, timeout=20).read()).get("response", "").strip() or f"[Offline: {e}]"
        except Exception:
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", t["hard_mechanisms"] + " " + ex_snip) if len(s.strip()) > 12]
            qw = set(re.findall(r"[a-z0-9]{3,}", question.lower()))
            scored = sorted(sents, key=lambda s: len(qw & set(re.findall(r"[a-z0-9]{3,}", s.lower()))), reverse=True)
            top = " ".join(scored[:3]) if scored else t["hard_mechanisms"][:420]
            ans = f"[OFFLINE SEED BRIEF // {t['title']}] {top}"
    ROLLING_HISTORY.setdefault(tray_id, []).extend([f"User: {question}", f"Ally: {ans[:600]}"])
    os.makedirs(VAULT_DIR, exist_ok=True)
    with open(os.path.join(VAULT_DIR, f"live_{t['slug']}.log"), "a", encoding="utf-8") as lf:
        lf.write(f"\n[{now}] USER: {question}\nALLY: {ans}\n")
    return html_lib.escape(ans)

def build_porkbun_zip():
    import subprocess; subprocess.run(['python3',os.path.join(PROJECT_DIR,'make_packages.py')],cwd=PROJECT_DIR); import shutil; d=os.path.expanduser('~/Desktop'); [shutil.copy2(os.path.join(PROJECT_DIR,z),d) for z in ('wan0_publish.zip','wan0_portable_crossplatform.zip') if os.path.isdir(d)]; import shutil; d=os.path.expanduser('~/Desktop'); [shutil.copy2(os.path.join(PROJECT_DIR,z),d) for z in ('wan0_publish.zip','wan0_portable_crossplatform.zip') if os.path.isdir(d)]; return os.path.join(PROJECT_DIR,'wan0_publish.zip')
def _old_pb():
    import zipfile
    build_index_html()
    zpath = os.path.join(PROJECT_DIR, "wan0_publish.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(HTML_PATH, "index.html")
        zf.writestr("pmrrg/index.html", pmrrg_html)
    return zpath

ACTIVE_GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
def gem_call(client, mode="", **kw):
    global ACTIVE_GEMINI_MODEL
    try:
        return client.models.generate_content(model=("gemini-3.8-pro" if mode=="deep" else ACTIVE_GEMINI_MODEL), **kw)
    except Exception as e:
        msg = str(e).lower()
        if any(k in msg for k in ("no longer available", "not found", "404", "deprecated")):
            cands = sorted([m.name.split("/")[-1] for m in client.models.list() if "flash" in m.name.lower() and "gemini" in m.name.lower()], reverse=True)
            for cand in cands:
                try:
                    r = client.models.generate_content(model=cand, **kw)
                    ACTIVE_GEMINI_MODEL = cand
                    return r
                except Exception:
                    continue
        raise

class HatHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if p.path == '/speak':
            import subprocess
            q = urllib.parse.parse_qs(p.query)
            txt = q.get('text', [''])[0][:1200]
            if txt: subprocess.Popen(['/opt/hat/bin/hat-say', txt])
            self.send_response(200)
            self.end_headers(); return
        if p.path.startswith(('/manuals/','/radio_hat.html','/wan0-offline-studio.html','/sdr_docs.html','/wan0_unified.css')):
            sf = '/opt/hat/site' + p.path
            if sf.endswith('/'): sf += 'index.html'
            if os.path.isfile(sf):
                ct = 'text/css' if sf.endswith('.css') else 'text/html; charset=utf-8'
                self.send_response(200)
                self.send_header('Content-Type', ct)
                self.end_headers()
                self.wfile.write(open(sf,'rb').read())
                return
        if p.path == "/channel_health":
            self.send_response(302); self.send_header("Location", "/"); self.end_headers(); return
        if p.path == "/channel_health":
            self.send_response(302); self.send_header("Location", "/"); self.end_headers(); return
        if p.path == "/api/sdr2_mode":
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(open("sdr2_mode.json", "rb").read()); return
        if p.path == "/tx_channels":
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(open("tx_channels.json", "rb").read()); return
        if p.path == "/api/rf_mode":
            import subprocess
            st = json.load(open("/tmp/hat_rf_state.json")) if os.path.isfile("/tmp/hat_rf_state.json") else {"mode":"vhf","status":"awaiting_hardware","vad":"on"}
            self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers()
            self.wfile.write(json.dumps(st).encode()); return
        if p.path == "/api/sdr_health":
            import subprocess
            pids = subprocess.getoutput("pgrep -x rtl_airband").split()
            pid = pids[0] if pids else ""
            sq, tx = "-", "-"
            lf = os.path.join(PROJECT_DIR, "channel_health.jsonl")
            if os.path.isfile(lf):
                lns = open(lf, errors="ignore").read().splitlines()
                if lns:
                    try:
                        ts = int(json.loads(lns[-1]).get("ts", 0))
                        if ts:
                            dt = datetime.datetime.fromtimestamp(ts)
                            sq = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except Exception:
                        pass
            cd = os.path.join(PROJECT_DIR, "frs_records")
            if os.path.isdir(cd):
                fs = [os.path.join(cd, f) for f in os.listdir(cd)
                      if f.endswith(".txt")]
                if fs:
                    mt = os.path.getmtime(max(fs, key=os.path.getmtime))
                    dt = datetime.datetime.fromtimestamp(mt)
                    tx = dt.strftime("%Y-%m-%d %H:%M:%S")
            out = json.dumps({"pid": pid, "sq": sq, "tx": tx}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(out)
            return
        if p.path == "/api/reset_sdr":
            import subprocess
            subprocess.Popen(["systemctl", "--user", "restart",
                              "radio-hat.service", "clip-gate.service"])
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
            return
        if p.path == "/api/tattler":
            cdir = os.path.join(PROJECT_DIR, "frs_records")
            out = []
            if os.path.exists(cdir):
                import re as _re
                all_f = sorted([x for x in os.listdir(cdir) if x.lower().endswith((".mp3",".wav"))], key=lambda x: (round(os.path.getmtime(os.path.join(cdir, x))/2.5), -(1 if (m:=_re.search(r"ch(\d+)",x, _re.I)) and 15<=int(m.group(1))<=22 else 0)), reverse=True)
                seen_t = []
                for fn in all_f:
                    if len(out) >= 8: break
                    fp = os.path.join(cdir, fn)
                    if os.path.isfile(fp) and fn.lower().endswith((".mp3", ".wav")):
                        st = os.stat(fp)
                        ch_n = int(m.group(1)) if (m:=_re.search(r"ch(\d+)",fn,_re.I)) else 99
                        if any(abs(st.st_mtime - t) <= 2.5 for t in seen_t): continue
                        seen_t.append(st.st_mtime)
                        out.append({"time": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%H:%M:%S"), "file": fn, "text": (open(fp + ".txt", encoding="utf-8", errors="ignore").read().strip() if os.path.exists(fp + ".txt") else "(transcribing...)"), "kb": round(st.st_size/1024, 1)})
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps(out).encode("utf-8")); return
        if p.path == "/tx_play":
            qs = urllib.parse.parse_qs(p.query)
            fn = os.path.basename(qs.get("file", [""])[0])
            ch = qs.get("ch", ["L"])[0].upper()
            pan = "pan=stereo|c0=c0|c1=0" if ch == "L" else "pan=stereo|c0=0|c1=c0"
            fp = os.path.join(PROJECT_DIR, "frs_records", fn)
            if fn and os.path.isfile(fp):
                import subprocess
                subprocess.run(["pkill", "-9", "-f", "aplay -q -D plughw:PCH,0"], stderr=subprocess.DEVNULL)
                cmd = f'ffmpeg -y -v quiet -i "$1" -af "highpass=f=300,lowpass=f=3400,dynaudnorm,{pan}" /tmp/tx_out.wav && aplay -q -D plughw:PCH,0 /tmp/tx_out.wav'
                subprocess.Popen(["bash", "-c", cmd, "_", fp], start_new_session=True, close_fds=True)
                subprocess.Popen(["python3", os.path.join(PROJECT_DIR, "tattler_log.py"), fn, "WORKBENCH TX", "Web TX Playback"])
            self.send_response(302); self.send_header("Location", "/clips"); self.end_headers(); return
        if p.path == "/review_play":
            fn = os.path.basename(urllib.parse.parse_qs(p.query).get("file", [""])[0])
            fp = os.path.join(PROJECT_DIR, "frs_records", fn)
            ms = 2500
            if fn and os.path.isfile(fp):
                import subprocess
                subprocess.run(["pkill", "-9", "-f", "pw-cat -p /tmp/recall_play.wav"], stderr=subprocess.DEVNULL)
                subprocess.run(["ffmpeg", "-y", "-v", "quiet", "-i", fp, "-af", "highpass=f=300,lowpass=f=3400,dynaudnorm,volume=2.0", "/tmp/recall_play.wav"])
                if os.path.isfile("/tmp/recall_play.wav"):
                    ms = max(800, int((os.path.getsize("/tmp/recall_play.wav") / 96000.0) * 1000))
                    subprocess.Popen(["pw-cat", "-p", "/tmp/recall_play.wav"], start_new_session=True, close_fds=True)
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"ms": ms}).encode("utf-8")); return
        if p.path == "/tx_stop":
            import subprocess
            subprocess.run(["pkill", "-9", "-f", "aplay -q -D plughw:PCH,0"], stderr=subprocess.DEVNULL)
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok"); return
        if p.path == "/review_stop":
            import subprocess
            subprocess.run(["pkill", "-9", "-f", "pw-cat -p /tmp/recall_play.wav"], stderr=subprocess.DEVNULL)
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok"); return
        if p.path == "/audio_raw":
            fn = os.path.basename(urllib.parse.parse_qs(p.query).get("file", [""])[0])
            fp = os.path.join(PROJECT_DIR, "frs_records", fn)
            if fn and os.path.isfile(fp):
                self.send_response(200); self.send_header("Content-Type", "audio/mpeg" if fn.endswith(".mp3") else "audio/wav"); self.end_headers()
                with open(fp, "rb") as af: self.wfile.write(af.read())
                return
            self.send_response(404); self.end_headers(); return
        if p.path.startswith("/run/"):
            import web_hook
            out = web_hook.run_tool(p.path.split("/run/", 1)[1]) or "Unknown tool."
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            body = f"<!DOCTYPE html><html><head><meta charset='utf-8'><link rel='stylesheet' href='/wan0_theme.css'><style>body{{background:#0b1116;color:#2ecc40;font-family:'Quicksand',sans-serif;padding:18px;}}.card{{background:#11261a;border:2px solid #2ecc40;border-radius:10px;padding:16px;max-width:680px;margin:auto;}}pre{{white-space:pre-wrap;color:#d8f8e4;font-family:'Quicksand',sans-serif;font-size:14px;}}</style></head><body><div class='card'><h2>100% GREEN // SYSTEM &amp; QUICKSAND STRESS AUDIT</h2><pre>{out}</pre><p><a href='/' style='color:#7fdbff;'>&larr; Back to Console</a></p></div></body></html>"
            self.wfile.write(body.encode("utf-8")); return
        if p.path in ("/clips", "/channel_health"):
            import clips_view
            page = clips_view.render_clips(PROJECT_DIR, p.query)
            if p.path == "/channel_health":
                page = clips_view.render_health(PROJECT_DIR)
            self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(page.encode("utf-8")); return
        if p.path == "/api/telemetry":
            wf = os.path.join(PROJECT_DIR, "eoc_weather.txt")
            wx = open(wf, encoding="utf-8", errors="ignore").read().strip().splitlines() if os.path.isfile(wf) else ["North Island WX: Nominal"]
            lf = os.path.join(PROJECT_DIR, "eoc_frs_log.txt"); lg = open(lf, errors="ignore").read().strip().splitlines() if os.path.isfile(lf) else []; rx = lg.pop()[:75] if lg else "RX Standby"; wx_line = (wx.__getitem__(0)[:65] if wx else "WX Nominal") + " | 📻 " + rx
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"wx": wx_line, "ts": datetime.datetime.now().strftime("%H:%M")}).encode("utf-8")); return
        if p.path in ("/pmrrg", "/pmrrg/"): self.send_response(302); self.send_header("Location", "/pmrrg/index.html"); self.end_headers(); return
        if p.path in ("/showcase", "/showcase.html"):
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(open("/opt/hat/site/showcase.html", "rb").read()); return
        if p.path in ("/", "/index.html"):
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(open("/opt/hat/site/index.html", "rb").read()); return
        if p.path.startswith("/fonts/") and os.path.isfile("/opt/hat/site" + p.path):
            self.send_response(200); self.send_header("Content-Type", "font/ttf"); self.end_headers()
            self.wfile.write(open("/opt/hat/site" + p.path, "rb").read()); return
        if p.path in ("/matrix", "/console"):
            build_index_html()
            self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
            with open(HTML_PATH, "rb") as f: self.wfile.write(f.read()); return
        sb_f = os.path.join(PROJECT_DIR, "site_build", p.path.lstrip("/") or "index.html")
        if os.path.isfile(sb_f):
            ct = "application/pdf" if sb_f.endswith(".pdf") else ("application/json" if sb_f.endswith(".json") else ("image/svg+xml" if sb_f.endswith(".svg") else "text/html; charset=utf-8"))
            self.send_response(200); self.send_header("Content-Type", ct); self.end_headers()
            with open(sb_f, "rb") as f: self.wfile.write(f.read()); return
        build_index_html()
        self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
        with open(HTML_PATH, "rb") as f: self.wfile.write(f.read())

    def do_POST(self):
        if self.path == '/api/scan_sdr':
            import subprocess
            o = subprocess.run(['python3','detect_sdr2.py'],capture_output=True,text=True).stdout.strip()
            self.send_response(200); self.end_headers(); self.wfile.write(o.encode()); return
        if self.path == '/api/sdr2_mode':
            d = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            d['freqs'] = ['204.000M','208.000M','212.000M'] if d.get('mode')=='VHF_MICS' else ['154.100M','156.800M','157.100M','158.940M','162.550M']
            json.dump(d, open('sdr2_mode.json', 'w'), indent=2)
            self.send_response(200); self.end_headers(); return
        if self.path == '/tx_channels':
            b = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            open('tx_channels.json', 'wb').write(b)
            self.send_response(200); self.end_headers(); return
        if self.path.startswith('/intel'):
            import intel_view
            ln = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(ln).decode('utf-8', 'ignore')
            msg = intel_view.handle_action(PROJECT_DIR, body)
            page = intel_view.render_intel(PROJECT_DIR, msg)
            self.send_response(200); self.send_header('Content-type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(page.encode('utf-8')); return
        p = urllib.parse.urlparse(self.path)
        if p.path == "/api/rf_mode":
            import subprocess
            ln = int(self.headers.get("Content-Length",0))
            data = json.loads(self.rfile.read(ln) or "{}")
            mode = data.get("mode","vhf")
            if mode in ("vhf","mic-204","mic-a","mic-b"):
                out = subprocess.getoutput(f"bash {os.path.join(PROJECT_DIR,'rf_mode.sh')} {mode}")
            st = json.load(open("/tmp/hat_rf_state.json")) if os.path.isfile("/tmp/hat_rf_state.json") else {"mode":mode}
            st["vad"] = "off" if mode == "song-coach" else "on"
            json.dump(st, open("/tmp/hat_rf_state.json","w"))
            self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers()
            self.wfile.write(json.dumps(st).encode()); return
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8")
        if self.path == "/api/clips_list":
            rdir = os.path.join(PROJECT_DIR, "frs_records")
            files = sorted([fn for fn in os.listdir(rdir) if fn.lower().endswith((".wav",".mp3",".ogg",".webm",".m4a"))], reverse=True)[:40] if os.path.isdir(rdir) else []
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"files": files}).encode("utf-8")); return
        if self.path == "/ask_audio":
            import base64, voice_coach
            data = json.loads(raw)
            rdir = os.path.join(PROJECT_DIR, "frs_records")
            os.makedirs(rdir, exist_ok=True)
            if data.get("b64"):
                ext = ".wav" if "wav" in data.get("mime","") else ".webm"
                fn = f"ptt_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
                fp = os.path.join(rdir, fn)
                with open(fp, "wb") as af: af.write(base64.b64decode(data["b64"]))
            else:
                fn = os.path.basename(data.get("file", ""))
                fp = os.path.join(rdir, fn)
            if not fn or not os.path.isfile(fp):
                ans = "Audio file not found."
            else:
                try:
                    ans = voice_coach.coach_audio_gemini(fp)
                    if "RECALL CLIP: YES" in ans.upper():
                        os.makedirs(VAULT_DIR, exist_ok=True)
                        with open(os.path.join(VAULT_DIR, "recall_clips.log"), "a", encoding="utf-8") as rf:
                            rf.write(f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}] {fn} :: {ans}\n")
                except Exception as e:
                    ans = f"[Voice Coach Error: {e}]"
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"reply": ans, "file": fn, "recall": "RECALL CLIP: YES" in ans.upper()}).encode("utf-8")); return
        if self.path == "/api/set_key":
            k = str(json.loads(raw).get("key","")).strip()
            os.environ["GEMINI_API_KEY"] = k
            open(os.path.expanduser("~/.config/hat_matrix.env"),"w").write(f"GEMINI_API_KEY={k}\n")
            gd = os.path.expanduser("~/.config/systemd/user/hat-matrix.service.d"); os.makedirs(gd, exist_ok=True); open(f"{gd}/gemini.conf", "w").write(f"[Service]\nEnvironment=GEMINI_API_KEY={k}\n")
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok"); return
        if self.path == "/ask":
            data = json.loads(raw)
            ans = run_live_query(int(data.get("tray_id", 1)), data.get("question", ""))
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"reply": ans}).encode("utf-8")); return
        pd = dict(urllib.parse.parse_qsl(raw))
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        conn = sqlite3.connect(DB_PATH, timeout=15.0); conn.row_factory = sqlite3.Row; c = conn.cursor()
        if self.path == "/update":
            ds = min(10, int(pd.get("depth_score", ["1"])) + (1 if pd.get("auto_rev", ["0"]) == "1" else 0))
            c.execute("UPDATE seed_trays SET pillar_tags=?,depth_score=?,descriptor=?,bracing_brief=?,ally_frame=?,hard_mechanisms=?,whodunit_leads=?,elastic_delta_keywords=?,updated_at=?,last_touched_at=? WHERE tray_id=?",
                      (pd.get("pillar_tags",[""]), ds, pd.get("descriptor",[""]), pd.get("bracing_brief",[""]), pd.get("ally_frame",[""]), pd.get("hard_mechanisms",[""]), pd.get("whodunit_leads",[""]), pd.get("elastic_delta_keywords",[""]), now, now, pd.get("tray_id",[""])))
        elif self.path == "/create":
            c.execute("SELECT COUNT(*) FROM seed_trays")
            if c.fetchone() < MAX_ACTIVE_TRAYS:
                t = pd.get("title", ["Untitled"])
                c.execute("INSERT OR IGNORE INTO seed_trays (slug,title,pillar_tags,depth_score,descriptor,bracing_brief,ally_frame,hard_mechanisms,whodunit_leads,elastic_delta_keywords,updated_at,last_touched_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                          (make_slug(t), t, pd.get("pillar_tags",["History"]), max(1,min(10,int(pd.get("depth_score",["4"])))), pd.get("descriptor",[""]), pd.get("bracing_brief",[""]), pd.get("ally_frame",[""]), pd.get("hard_mechanisms",[""]), pd.get("whodunit_leads",[""]), pd.get("elastic_delta_keywords",[""]), now, now))
        elif self.path == "/despoil":
            tid = pd.get("tray_id", [""])
            c.execute("SELECT * FROM seed_trays WHERE tray_id=?", (tid,))
            r = c.fetchone()
            if r: archive_tray_to_vault(r, "manual_despoil"); c.execute("DELETE FROM seed_trays WHERE tray_id=?", (tid,))
        elif self.path == "/restore":
            c.execute("SELECT COUNT(*) FROM seed_trays")
            if c.fetchone() < MAX_ACTIVE_TRAYS:
                vfn = os.path.basename(pd.get("vault_file", [""]))
                vfp = os.path.join(VAULT_DIR, vfn)
                if os.path.isfile(vfp):
                    d = json.load(open(vfp, "r", encoding="utf-8"))
                    sl = d.get("slug") or make_slug(d.get("title", "restored"))
                    c.execute("SELECT COUNT(*) FROM seed_trays WHERE slug=?", (sl,))
                    if c.fetchone() > 0: sl = f"{sl}-{int(datetime.datetime.now().timestamp())}"
                    c.execute("INSERT INTO seed_trays (slug,title,pillar_tags,depth_score,descriptor,bracing_brief,ally_frame,hard_mechanisms,whodunit_leads,elastic_delta_keywords,updated_at,last_touched_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                              (sl, d.get("title","Restored"), d.get("pillar_tags","History"), int(d.get("depth_score",5)), d.get("descriptor",""), d.get("bracing_brief",d.get("descriptor","")), d.get("ally_frame",""), d.get("hard_mechanisms",""), d.get("whodunit_leads",""), d.get("elastic_delta_keywords",""), now, now))
                    shutil.move(vfp, os.path.join(VAULT_RESTORED_DIR, vfn))
        elif self.path == "/merge":
            sid, tid = pd.get("source_id", [""]), pd.get("target_id", [""])
            if sid and tid and sid != tid:
                c.execute("SELECT * FROM seed_trays WHERE tray_id=?", (sid,)); src = c.fetchone()
                c.execute("SELECT * FROM seed_trays WHERE tray_id=?", (tid,)); tgt = c.fetchone()
                if src and tgt:
                    archive_tray_to_vault(src, f"merged_into_{tgt['slug']}")
                    mt = " | ".join(sorted({x.strip() for x in (tgt["pillar_tags"]+"|"+src["pillar_tags"]).split("|") if x.strip()}))
                    mm = f"{tgt['hard_mechanisms']} // [Merged from {src['title']}]: {src['hard_mechanisms']}"
                    ml = f"{tgt['whodunit_leads']} // {src['whodunit_leads']}"
                    mk = f"{tgt['elastic_delta_keywords']}, {src['elastic_delta_keywords']}".strip(", ")
                    c.execute("UPDATE seed_trays SET pillar_tags=?,depth_score=?,hard_mechanisms=?,whodunit_leads=?,elastic_delta_keywords=?,updated_at=?,last_touched_at=? WHERE tray_id=?", (mt, min(10,int(tgt["depth_score"])+1), mm, ml, mk, now, now, tid))
                    c.execute("UPDATE wall_o_sain SET related_tray_slug=? WHERE related_tray_slug=?", (tgt["slug"], src["slug"]))
                    c.execute("DELETE FROM seed_trays WHERE tray_id=?", (sid,))
        elif self.path == "/distill_tray":
            import json as _j
            data = _j.loads(body or "{}")
            code = str(data.get("code", "")).strip()
            seed_txt = str(data.get("seed", "")).strip()[:2000]
            tx = str(data.get("transcript", "")).strip()
            if code and seed_txt:
                os.makedirs(VAULT_DIR, exist_ok=True)
                vpath = os.path.join(VAULT_DIR, f"convo_{make_slug(code)}_{int(datetime.datetime.now().timestamp())}.txt")
                open(vpath, "w", encoding="utf-8").write(f"CODE: {code}\n\nSEED:\n{seed_txt}\n\nTRANSCRIPT:\n{tx}\n")
                c.execute("UPDATE seed_trays SET hard_mechanisms=?, updated_at=?, last_touched_at=? WHERE title LIKE ? OR slug LIKE ?",
                          (seed_txt, now, now, f"%{code}%", f"%{make_slug(code)}%"))
            conn.commit(); conn.close(); rebuild_fts(); build_index_html()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(b'{"ok":true}'); return
        elif self.path == "/add_sain":
            c.execute("INSERT INTO wall_o_sain (entity_name,pillar_origin,documented_offense,heat_rating,related_tray_slug,vault_proof_ref) VALUES (?,?,?,?,?,?)",
                      (pd.get("entity_name",["Unknown"]), pd.get("pillar_origin",["Politics"]), pd.get("documented_offense",[""]), max(1,min(5,int(pd.get("heat_rating",["4"])))), pd.get("related_tray_slug",[""]), pd.get("vault_proof_ref",["Vault/Pending"])))
        conn.commit(); conn.close(); rebuild_fts(); build_index_html()
        self.send_response(303); self.send_header("Location", "/"); self.end_headers()
    def log_message(self, format, *args): pass

if __name__ == "__main__":
    init_database()
    if len(sys.argv) >= 4 and sys.argv == "--distill": distill_conversation(sys.argv, sys.argv)
    else:
        build_index_html()
        print(f"--> PMRRG // HAT MATRIX ONLINE (LIVE QUERY + PORKBUN ZIP READY): http://127.0.0.1:{PORT}/")
        ThreadingHTTPServer(("0.0.0.0", PORT), HatHandler).serve_forever()
