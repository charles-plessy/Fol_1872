"""setmeta.py font.otf|font.ttf ...: writes the licence and provenance metadata into the font files, in place.
Name table (Macintosh and Windows records): 0 copyright notice, 3 unique identifier, 5 version, 9 designer,
10 description, 11 vendor URL, 13 licence, 14 licence URL; CFF Notice and Copyright for OpenType-CFF files;
head.fontRevision and head.modified; OS/2 code page Latin 1 (bit 0 of ulCodePageRange1). The Macintosh name records are
removed (Windows records only, as current fonts have). Family name OikoFol (name IDs 1, 4, 6 and the CFF names); earlier name: Fol 1872."""
import sys, time
from fontTools.ttLib import TTFont
from fontTools.misc.timeTools import timestampSinceEpoch

VERSION = 1.1
FAMILY = 'OikoFol'; STYLE = 'Regular'; PSNAME = 'OikoFol-Regular'
URL = 'https://github.com/oist/Fol_1872'
NAMES = {
    0: 'No copyright is claimed. Charles Plessy has dedicated this font to the public domain under CC0 1.0 Universal (2026).',
    5: 'Version %s' % VERSION,
    9: 'Original type: unidentified foundry, in use at the Imprimerie Ramboz et Schuchardt, Geneva, in 1871-1872. '
       'Digital outlines traced from the print by Charles Plessy with Claude Opus 5.5, 2026.',
    10: 'Outlines traced from averaged scans of a text printed in 1871-1872 (H. Fol, Etudes sur les Appendiculaires '
        'du detroit de Messine, Mem. Soc. phys. hist. nat. Geneve 21(2): 445-499, Imprimerie Ramboz et Schuchardt).',
    11: URL,
    13: 'To the extent possible under law, Charles Plessy has waived all copyright and related or neighboring rights '
        'to this font. CC0 1.0 Universal: '
        'https://creativecommons.org/publicdomain/zero/1.0/',
    14: 'https://creativecommons.org/publicdomain/zero/1.0/',
}

for path in sys.argv[1:]:
    f = TTFont(path)
    name = f['name']
    NAMES[1] = FAMILY; NAMES[2] = STYLE; NAMES[4] = FAMILY + ' ' + STYLE; NAMES[6] = PSNAME
    NAMES[3] = '%s %s %s' % (FAMILY, STYLE, VERSION)
    for nid, text in NAMES.items():
        name.setName(text, nid, 3, 1, 0x409)       # Windows, Unicode BMP, English (US)
    name.names = [r for r in name.names if r.platformID == 3]
    os2 = f['OS/2']; os2.ulCodePageRange1 |= 1; os2.ulCodePageRange2 |= 0
    f['head'].fontRevision = VERSION
    f['head'].modified = timestampSinceEpoch(time.time())
    if 'CFF ' in f:
        top = f['CFF '].cff.topDictIndex[0]
        top.Notice = NAMES[10]; top.Copyright = NAMES[0]; top.version = str(VERSION); top.FullName = FAMILY + ' ' + STYLE; top.FamilyName = FAMILY
        f['CFF '].cff.fontNames = [PSNAME]
    f.save(path)
    print(path, FAMILY, 'version', VERSION)
