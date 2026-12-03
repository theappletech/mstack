#!/bin/bash
# extract-frames.sh: turn a screen recording into numbered frames, contact
# sheets, and an index that maps each frame to its time, for review.
# Works with the bash 3.2 that ships on macOS and with Linux bash. Needs ffmpeg.

set -eu

usage() {
  cat <<'EOF'
Usage: extract-frames.sh <recording> <out dir> [options]

Options:
  --fps N        frames per second to keep (default: 2 for clips up to 30 s,
                 1 up to 5 min, 0.5 beyond)
  --start SEC    start time in seconds (default 0)
  --end SEC      end time in seconds (default: end of recording)
  --width PX     frame width in pixels (default 1280)
  --no-sheets    skip contact sheets

Writes f_0001.png and up, sheet_01.png and up (16 frames each, labeled with
frame numbers), and index.md with the time of every frame. The out dir must
not already hold frames, so use a new folder for each pass, such as
frames-0m10s-0m20s for a denser look at one moment.
EOF
}

if [ $# -lt 2 ]; then usage >&2; exit 2; fi
case "$1" in -h|--help) usage; exit 0 ;; esac

rec=$1; out=$2; shift 2
fps=""; start=0; end=""; width=1280; sheets=1
while [ $# -gt 0 ]; do
  case "$1" in
    --fps) fps=$2; shift 2 ;;
    --start) start=$2; shift 2 ;;
    --end) end=$2; shift 2 ;;
    --width) width=$2; shift 2 ;;
    --no-sheets) sheets=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "extract-frames: unknown option $1" >&2; exit 2 ;;
  esac
done

for tool in ffmpeg ffprobe; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "extract-frames: $tool not found. On a Mac: brew install ffmpeg. On Linux: apt-get install ffmpeg." >&2
    exit 2
  fi
done
if [ ! -f "$rec" ]; then echo "extract-frames: no such file: $rec" >&2; exit 2; fi

duration=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$rec" | head -1)
case "$duration" in ''|N/A) echo "extract-frames: could not read the duration of $rec" >&2; exit 1 ;; esac
[ -n "$end" ] || end=$duration
span=$(awk -v s="$start" -v e="$end" -v d="$duration" 'BEGIN { if (e > d) e = d; x = e - s; if (x < 0) x = 0; printf "%.3f", x }')
if awk -v x="$span" 'BEGIN { exit !(x <= 0) }'; then
  echo "extract-frames: nothing to extract between $start s and $end s (recording is $duration s)" >&2; exit 2
fi
if [ -z "$fps" ]; then
  fps=$(awk -v x="$span" 'BEGIN { if (x <= 30) print 2; else if (x <= 300) print 1; else print 0.5 }')
fi

mkdir -p "$out"
if ls "$out"/f_0001.png >/dev/null 2>&1; then
  echo "extract-frames: $out already holds frames. Use a new folder." >&2; exit 2
fi

ffmpeg -v error -ss "$start" -i "$rec" -t "$span" -vf "fps=$fps,scale=$width:-2" "$out/f_%04d.png"
count=$(ls "$out"/f_*.png 2>/dev/null | wc -l | tr -d ' ')
if [ "$count" -eq 0 ]; then echo "extract-frames: ffmpeg wrote no frames" >&2; exit 1; fi

sheet_count=0
labels="none"
if [ "$sheets" -eq 1 ]; then
  label="drawtext=text='f%{frame_num}':start_number=1:x=8:y=8:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=6"
  if ffmpeg -v error -framerate 1 -i "$out/f_%04d.png" -vf "scale=480:-2,$label,tile=4x4:padding=4:color=gray" "$out/sheet_%02d.png" 2>/dev/null; then
    labels="frame numbers"
  else
    rm -f "$out"/sheet_*.png
    ffmpeg -v error -framerate 1 -i "$out/f_%04d.png" -vf "scale=480:-2,tile=4x4:padding=4:color=gray" "$out/sheet_%02d.png"
    labels="none (this ffmpeg has no drawtext); cells run left to right, top to bottom"
  fi
  sheet_count=$(ls "$out"/sheet_*.png 2>/dev/null | wc -l | tr -d ' ')
fi

awk -v rec="$rec" -v dur="$duration" -v start="$start" -v span="$span" -v fps="$fps" \
    -v n="$count" -v sheets="$sheet_count" -v labels="$labels" '
function ts(t,   m, s) { m = int(t / 60); s = t - m * 60; return sprintf("%d:%04.1f", m, s) }
BEGIN {
  print "# Frames"
  print ""
  printf "Recording: `%s`, %.1f s long. Extracted %s to %s at %s frames per second: %d frames.\n", rec, dur, ts(start), ts(start + span), fps, n
  print "Frame N is at about start + (N - 1) / fps seconds. Times are approximate to one frame interval."
  print ""
  if (sheets > 0) {
    print "## Contact sheets"
    print ""
    printf "Each sheet holds 16 frames in a 4 by 4 grid, left to right, top to bottom. Labels: %s.\n", labels
    print ""
    print "| Sheet | Frames | Time |"
    print "| ----- | ------ | ---- |"
    for (k = 1; k <= sheets; k++) {
      a = (k - 1) * 16 + 1; b = k * 16; if (b > n) b = n
      printf "| sheet_%02d.png | f_%04d to f_%04d | %s to %s |\n", k, a, b, ts(start + (a - 1) / fps), ts(start + (b - 1) / fps)
    }
    print ""
  }
  print "## Frames"
  print ""
  print "| Frame | Time |"
  print "| ----- | ---- |"
  for (i = 1; i <= n; i++) printf "| f_%04d.png | %s |\n", i, ts(start + (i - 1) / fps)
}' > "$out/index.md"

echo "Wrote $count frames and $sheet_count contact sheets to $out (fps $fps, $(awk -v x="$span" 'BEGIN{printf "%.1f", x}') s). Index: $out/index.md"
