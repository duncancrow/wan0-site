#!/usr/bin/env bash
set -e
cp -rf ~/Templates/projects/wan0-pipeline-matrix/site_build/* ~/wan0_site/
cd ~/wan0_site && git add -A && (git diff --cached --quiet || git commit -m "Site update $(date +%Y-%m-%d_%H:%M)") && git push
echo "LIVE ON GITHUB!"
