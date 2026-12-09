#!/bin/sh
# Private XeLaTeX format that contains the British English hyphenation patterns of hyph-utf8 (MIT licence),
# for TeX installations whose language.dat does not list them (kpsewhich hyph-en-gb.tex finds nothing).
# Writes fmt/xelatex.fmt next to this script; build.py runs XeLaTeX with -fmt=fmt/xelatex.
set -e
cd "$(dirname "$0")"; mkdir -p fmt; cd fmt
base=https://raw.githubusercontent.com/hyphenation/tex-hyphen/master/hyph-utf8/tex/generic/hyph-utf8
[ -f hyph-en-gb.tex ] || curl -fsSL -o hyph-en-gb.tex "$base/patterns/tex/hyph-en-gb.tex"
[ -f loadhyph-en-gb.tex ] || curl -fsSL -o loadhyph-en-gb.tex "$base/loadhyph/loadhyph-en-gb.tex"
rm -f language.dat
sys=$(kpsewhich language.dat)
cp "$sys" language.dat
if ! grep -q '^british ' language.dat; then
  printf '%% added for the English edition of Fol 1872: British English patterns (hyph-utf8, MIT licence)\nbritish loadhyph-en-gb.tex\n=UKenglish\n=ukenglish\n' >> language.dat
fi
xelatex -ini -jobname=xelatex -etex xelatex.ini > build.log 2>&1
grep -c "British English" xelatex.log
ls -la xelatex.fmt
