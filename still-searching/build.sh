#!/bin/sh
# Rebuilds the film. Needs the Lemo-Opuscar library (LIB) and ffmpeg 7+ on the PATH.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); LIB=${LIB:-$HOME/lemo-opuscar}; export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the library folder"; exit 1; }
cd "$LIB"
node core/render/events.mjs "$HERE"
"$LIB/.venv/bin/python" "$HERE/mix.py"
node core/render/video.mjs "$HERE" --fps 24 --workers 4 --out "$HERE/out/video.mp4"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/still-searching.mp4" 24 0
node -e "import('$HERE/story.js').then(m=>process.stdout.write(JSON.stringify(m.SUBS.map(([,t0,t1,text])=>({t0,t1,text})))))" > "$HERE/out/cues.json"
"$LIB/.venv/bin/python" core/render/srt.py "$HERE/out/cues.json" "$HERE/subtitles_ar.srt"
node core/render/still.mjs "$HERE" 66.8 --prefix p_ --out "$HERE/out" >/dev/null && cp "$HERE"/out/p_66.8.jpg "$HERE/poster.jpg"
ffmpeg -v error -y -i "$HERE/still-searching.mp4" -c:v libx264 -crf 25 -preset fast -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "$HERE/still-searching-share.mp4"
