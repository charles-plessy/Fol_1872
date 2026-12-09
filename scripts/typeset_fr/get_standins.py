"""Fetch the fonts that stand in for what Fol 1872 Regular lacks (italic, fat-face italic, slab-serif bold, a few signs), all under the
SIL Open Font License 1.1, from the Google Fonts repository, and make fixed-weight copies of the two variable fonts.
GFS Porson (Greek, also OFL) comes with TeX Live. Result: stand/ (used by standins.py and tex.py)."""
import os, urllib.request, urllib.parse
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
BASE = 'https://raw.githubusercontent.com/google/fonts/main/ofl/'; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stand')
FILES = [('oldstandardtt/OldStandard-Regular.ttf', None, None), ('oldstandardtt/OldStandard-Italic.ttf', None, None), ('oldstandardtt/OFL.txt', 'OFL-oldstandardtt.txt', None),
         ('playfairdisplay/PlayfairDisplay-Italic[wght].ttf', 'PlayfairDisplay-BlackItalic.ttf', 900), ('playfairdisplay/OFL.txt', 'OFL-playfairdisplay.txt', None),
         ('besley/Besley[wght].ttf', 'Besley-Bold.ttf', 700), ('besley/OFL.txt', 'OFL-besley.txt', None)]
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for src, name, wght in FILES:
        dst = os.path.join(OUT, name or os.path.basename(src)); tmp = dst + '.tmp'
        urllib.request.urlretrieve(BASE + urllib.parse.quote(src), tmp)
        if wght is None: os.replace(tmp, dst)
        else: instancer.instantiateVariableFont(TTFont(tmp), {'wght': wght}, inplace=False).save(dst); os.remove(tmp)      # one weight of the variable font
        print(dst)
