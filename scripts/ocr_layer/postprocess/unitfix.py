import re
UNIT = re.compile('^mm([,.]| ;)?$')
UNIT2 = re.compile(r'^mm,\d+\.?$')
NUM = re.compile(r'^([\d,]+|½)$')

def fix_units(BASE, page):
    """Measurements printed as a number followed by a superscript unit: the unit gets the last ink runs (m, m and the punctuation mark), the number the rest.
    The two m may touch each other (one wide run), or the first m may touch the number (cut by the width of one m)."""
    n = 0
    for L in BASE:
        for l in L['lines']:
            for a, b in zip(l['words'], l['words'][1:]):
                if UNIT.match(b['text']) and NUM.match(a['text']):
                    p = 1 if len(b['text']) > 2 else 0; ink = page(L['pno']).ink
                    y0, y1, x0, x1 = int(l['base'] - l['asc']), int(l['base'] + l['desc']), int(a['x0']), int(b['x1'])
                    cols = ink[y0:y1, x0:x1].any(axis=0); runs, s = [], None
                    for x in range(len(cols) + 1):
                        v = x < len(cols) and cols[x]
                        if v and s is None: s = x
                        if not v and s is not None: runs.append((s, x)); s = None
                    core = runs[:len(runs) - p]; wide = 0.9 * l['asc']
                    if len(core) < 2:
                        print(f"   p.{L['printed']}: unit not separated: {a['text']} {b['text']} ({len(runs)} ink runs)"); continue
                    last, prev = core[-1], core[-2]
                    if last[1] - last[0] >= 1.45 * l['asc']:            # the last digit and the two m are one run: cut the width of 'mm' before its end
                        cut = x0 + last[1] - round(1.16 * l['asc']); a['x1'] = cut; b['x0'] = cut; kind = 'last digit and mm in one run'
                    elif last[1] - last[0] >= wide:                     # the two m touch each other
                        a['x1'] = x0 + prev[1]; b['x0'] = x0 + last[0]; kind = 'mm in one run'
                    elif prev[1] - prev[0] < wide and len(core) >= 3:   # number, m, m
                        a['x1'] = x0 + core[-3][1]; b['x0'] = x0 + prev[0]; kind = ''
                    else:                                               # the first m touches the number: cut one m width before the end of the merged run
                        cut = x0 + prev[1] - (last[1] - last[0]); a['x1'] = cut; b['x0'] = cut; kind = 'first m touches the number'
                    n += 1
                    if kind: print(f"   p.{L['printed']}: {a['text']} {b['text']}: {kind}")
    # the unit printed between the whole number and the decimals ("1mm,1"): the number gets one ink run per digit, the unit the rest
    for L in BASE:
        for l in L['lines']:
            for a, b in zip(l['words'], l['words'][1:]):
                if UNIT2.match(b['text']) and a['text'].isdigit():
                    ink = page(L['pno']).ink; k = len(a['text'])
                    y0, y1, x0, x1 = int(l['base'] - l['asc']), int(l['base'] + l['desc']), int(a['x0']), int(b['x1'])
                    cols = ink[y0:y1, x0:x1].any(axis=0); runs, s = [], None
                    for x in range(len(cols) + 1):
                        v = x < len(cols) and cols[x]
                        if v and s is None: s = x
                        if not v and s is not None: runs.append((s, x)); s = None
                    if len(runs) > k:
                        a['x1'] = x0 + runs[k - 1][1]; b['x0'] = x0 + runs[k][0]; n += 1
                        print(f"   p.{L['printed']}: {a['text']} {b['text']}: unit between the whole number and the decimals")
    print('   boundaries between number and superscript unit set from the ink:', n)
