# WAN0 // HAT SYSTEM SCHEMA & COMMANDS

## 1. Directory & Port Schema
- /opt/hat/app/    -> Live Server (port 8080)
  - hat_server.py  -> Builds index.html dynamically
  - hat_matrix.db  -> SQLite DB (trays & vault)
- /opt/hat/site/   -> Public Export (wan0.fyi)
- /opt/hat/triage/ -> Ingress feeds -> /intel
- /opt/hat/bin/    -> System CLI tools (root:users)

## 2. Operator Commands
- Handoff:  /opt/hat/bin/hat-handoff
- Deploy:   /opt/hat/bin/hat-deploy-whc
- Cut ISO:  /opt/hat/bin/hat-cut-iso
- Backup:   rsync -avH --delete /home/drcorvid/ /media/Triage/drcorvid_mirror/
