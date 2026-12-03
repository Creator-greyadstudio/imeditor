#!/usr/bin/env bash
# Make a separate work folder for one piece of a multi-hook edit (a hook or the shared body).
# usage: bash piece.sh <name>    then run any script with HOME=~/pieces/<name> in front.
set -e; N="$1"; P=~/pieces/$N/edit; mkdir -p $P
python3 - "$P" <<'PY'
import json,sys,os
e=json.load(open(os.path.expanduser('~/edit/env.json'))); e['home']=sys.argv[1]; json.dump(e,open(sys.argv[1]+'/env.json','w'))
PY
for d in models fonts; do [ -e ~/edit/$d ] && ln -sfn ~/edit/$d $P/$d; done
[ -f ~/edit/bg.png ] && cp ~/edit/bg.png $P/ || true
echo "piece ready: HOME=$HOME/pieces/$N python3 \$S/prep.py <video>"
