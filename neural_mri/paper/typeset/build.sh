#!/bin/bash
set -e
N=neural-mri-reliability
python3 md2tex.py ../neural-mri-reliability-draft.md $N.tex
for n in 1 2 3; do xelatex -interaction=nonstopmode -halt-on-error $N.tex > xl.log 2>&1 || { tail -30 xl.log; exit 1; }; done
pdfinfo $N.pdf | grep -E "Pages|Title"
grep -E 'Overfull|Missing character|undefined' $N.log || echo clean
