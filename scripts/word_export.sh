#!/bin/sh
# Open a .docx in Word, update every field (contents, lists, page
# numbers) and export a PDF next to it. The .docx is not saved back:
# Word would embed Arial and Times New Roman too (about 5 MB).
# Usage: word_export.sh /abs/path/file.docx
set -e
DOCX="$1"; PDF="${DOCX%.docx}.pdf"
osascript <<OSA
tell application "Microsoft Word"
  open POSIX file "$DOCX"
  set d to active document
  repeat with s in (get story ranges of d)
    update fields of s
  end repeat
  repeat with t in (get tables of contents of d)
    update t
  end repeat
  repeat with t in (get tables of figures of d)
    update t
  end repeat
  save as d file name "$PDF" file format format PDF
  close d saving no
end tell
OSA
echo "$PDF"
