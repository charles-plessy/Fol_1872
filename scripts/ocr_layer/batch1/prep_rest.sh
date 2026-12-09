#!/bin/bash
# page images and Tesseract hOCR for PDF pages 12-78 (printed pp. 456-499 and the plates), same commands as batch.prepare()
cd /home/claude/batch
SRC=/mnt/user-data/uploads/Fol_1872_FR_OCR.pdf
for p in $(seq 12 78); do
  pp=$(printf "%02d" $p)
  if [ ! -f p$pp.jpg ]; then
    pdfimages -f $p -l $p -all "$SRC" x$pp
    big=$(ls -S x$pp-* | head -1); mv "$big" p$pp.jpg; rm -f x$pp-*
  fi
done
echo "images: $(ls p??.jpg | wc -l); cpus: $(nproc); free memory: $(free -m | awk '/Mem/ {print $7}') MB"
seq 12 78 | xargs -P 4 -I{} sh -c 'pp=$(printf "%02d" {}); [ -f p$pp.hocr ] || OMP_THREAD_LIMIT=1 tesseract p$pp.jpg p$pp -l fra --psm 3 --dpi 300 hocr >/dev/null 2>&1'
echo "hocr: $(ls p??.hocr | wc -l); done"
