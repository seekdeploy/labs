#!/usr/bin/env bash
# Convert every PDF in DOCS with Docling and Marker, timing each run.
# usage: run.sh <docs dir> <out dir>   (DOCLING and MARKER point at the CLIs)
set -uo pipefail
DOCS="$1"; OUT="$2"; mkdir -p "$OUT"
DOCLING="${DOCLING:-docling}"; MARKER="${MARKER:-marker_single}"
printf 'tool\tdoc\tpages\texit\tseconds\tmax_rss_mb\n' > "$OUT/runs.tsv"
for pdf in "$DOCS"/*.pdf; do
  name=$(basename "$pdf" .pdf); pages=$(pdfinfo "$pdf" | awk '/^Pages/{print $2}')
  for tool in docling marker; do
    dir="$OUT/$tool/$name"; mkdir -p "$dir"
    if [ "$tool" = docling ]; then
      cmd=("$DOCLING" convert --to md --to json --image-export-mode placeholder --output "$dir" "$pdf")
    else
      cmd=("$MARKER" "$pdf" --output_dir "$dir" --output_format markdown --disable_image_extraction --disable_tqdm)
    fi
    /usr/bin/time -f '%e %M' -o "$dir/time.txt" "${cmd[@]}" > "$dir/log.txt" 2>&1 < /dev/null
    rc=$?; read -r secs kb < "$dir/time.txt"
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$tool" "$name" "$pages" "$rc" "$secs" "$((kb/1024))" | tee -a "$OUT/runs.tsv"
  done
done
