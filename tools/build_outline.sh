#!/bin/zsh
# Proje önerisini üretir: docx (python-docx) -> PDF (Microsoft Word).
# Kullanım: zsh tools/build_outline.sh ["27 Kasım 2026"]
set -e
ROOT=${0:A:h:h}
B=KadirYigitAydinoglu_20040301009_Group2_FET312_ProjectOutline
D=$ROOT/docs
C=~/Library/Containers/com.microsoft.Word/Data/fet312_tmp   # Word'ün sandbox'ı buraya yazabiliyor
mkdir -p $D $C
$ROOT/.venv/bin/python -I $ROOT/tools/make_outline.py $ROOT/_kaynak_yonerge/sablon_tr.docx $D/$B.docx "${1:-27 Kasım 2026}"
T=${B}_$(date +%H%M%S).docx; cp $D/$B.docx $C/$T   # Word aynı adı açık tutuyorsa eskisini kaydeder; benzersiz ad
rm -f $C/$B.pdf
osascript -e "
with timeout of 120 seconds
tell application \"Microsoft Word\"
  open POSIX file \"$C/$T\"
  set theDoc to active document
  save as theDoc file name \"$C/$B.pdf\" file format format PDF
  close theDoc saving no
end tell
end timeout" >/dev/null 2>&1 || true
[ -f $C/$B.pdf ] && cp $C/$B.pdf $D/ && echo "PDF: $D/$B.pdf"
