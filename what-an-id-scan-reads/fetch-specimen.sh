#!/usr/bin/env bash
# Download the Dutch government's official SPECIMEN brochure and extract the
# specimen passport data page (page 3). Nothing else is used: no real documents.
set -euo pipefail
out="${1:-work}"
mkdir -p "$out"
url='https://rvig.nl/sites/default/files/2025-04/Features%20Dutch%20passport%20model%202024.pdf'
curl -sSLf -o "$out/rvig-features-2024.pdf" "$url"
sha256sum "$out/rvig-features-2024.pdf"
pdfimages -list -f 3 -l 3 "$out/rvig-features-2024.pdf"
pdfimages -png -f 3 -l 3 "$out/rvig-features-2024.pdf" "$out/p3"
mv "$out/p3-000.png" "$out/specimen-datapage.png"
python3 -c "from PIL import Image; i=Image.open('$out/specimen-datapage.png'); print('image', i.size, i.mode)"
