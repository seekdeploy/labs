#!/usr/bin/env bash
# One call per tool over the whole folder, so model loading happens once.
set -uo pipefail
DOCS="$1"; OUT="$2"; mkdir -p "$OUT"
DOCLING="${DOCLING:-docling}"; MARKER_BATCH="${MARKER_BATCH:-marker}"
/usr/bin/time -f '%e %M' -o "$OUT/docling-time.txt" "$DOCLING" convert --to md --image-export-mode placeholder --output "$OUT/docling" "$DOCS" > "$OUT/docling-log.txt" 2>&1 < /dev/null
echo "docling batch exit=$? $(cat "$OUT/docling-time.txt") (seconds, max RSS KB)"
/usr/bin/time -f '%e %M' -o "$OUT/marker-time.txt" "$MARKER_BATCH" "$DOCS" --output_dir "$OUT/marker" --output_format markdown --disable_image_extraction --disable_tqdm > "$OUT/marker-log.txt" 2>&1 < /dev/null
echo "marker batch exit=$? $(cat "$OUT/marker-time.txt") (seconds, max RSS KB)"
