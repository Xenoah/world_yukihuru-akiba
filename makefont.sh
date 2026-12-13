#!/bin/sh
cat src/*.js src/page.html > /tmp/akiba-glyphs.txt
pyftsubset /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc --font-number=0 --text-file=/tmp/akiba-glyphs.txt --unicodes=U+0020-007E,U+3000-30FF --flavor=woff --output-file=src/JP.woff
