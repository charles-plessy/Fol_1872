"""relabel.py plate N | fig N ...: replace the engraved reference letters in the SVGs by letters drawn from fonts (glyphs.py).
For each letter OCRed in the French version (labels.json, boxes in TIFF pixels):
1. its ink in the scan (lettermask.py);
2. the sub-paths of the SVG that lie within the box (widened by 30 px) and mostly on that ink are removed (dots of a plate, outlines
   of a figure; a dash of a leader joined to the letter goes with it); in the text figures, also every outline lying wholly inside
   the box of the letter (faint hairlines of the script letters, outside the dark ink);
3. the letters are drawn in their place, the ink box of the drawn letters centred on that of the engraved ones, at the height of the
   engraved letter, kept within 0.85-1.2 times the median size of the plate or figure (median over its letters of engraved height /
   height of the drawn letters at 1 em, per alphabet), so that a badly measured letter does not stray. Each drawn letter has a narrow white edge (HALO) where it lies on the drawing.
Plates: files of /home/claude/plate/out_plNs/ to out_plNL/ (figures, frame, whole); text figures: /home/claude/svg/ to /home/claude/svg/lettered/.
Report in report_<name>.json.
With --erased: the SVGs traced from scans whose engraved letters were erased (erase.py; plates: out_plNE/ by plate3.py src=...);
for the text figures, the delivered SVG with its outlines around each letter replaced by those traced from the erased scan
(trace.py with ERASED=1, in /home/claude/svg/erased/). Nothing else is removed, and the letters are drawn without white edge."""
import sys, os, re, json, shutil, numpy as np, cv2
from PIL import Image
sys.path.insert(0, '/home/claude/letters'); import glyphs, svgsub, lettermask
Image.MAX_IMAGE_PIXELS = None
LAB = json.load(open('/home/claude/letters/labels.json'))
TRACE_BOX = json.load(open('/home/claude/svg/boxes.json'))
FIGKEY = {1: 'p06_f0', 2: 'p06_f1', 3: 'p06_f2', 4: 'p08_f0', 5: 'p10_f0', 7: 'p23_f0', 10: 'p47_f0'}
ERASED = False
HALO = 5                      # width of the white edge, in SVG units (1/1200 inch): 1/1200 inch on each side
PAT = re.compile(r'<path fill="(#[0-9a-f]+)" fill-rule="(evenodd|nonzero)" d="([^"]*)"/>')
def job(kind, n):
    if kind == 'plate':
        D = '/home/claude/plate/out_pl%d%s/' % (n, 'E' if ERASED else 's'); O = '/home/claude/plate/out_pl%dL/' % n; PL = 'Fol_1872_pl%d' % n
        J = json.load(open(D + PL + '_parts.json')); FX0, FY0 = J['frame_box_tif'][:2]
        files = {k: (D + '%s_%s.svg' % (PL, k), O + '%s_%s.svg' % (PL, k), (FX0 + v['x'] / 2, FY0 + v['y'] / 2), (v['w'], v['h'])) for k, v in J['parts'].items()}
        files['whole'] = (D + PL + '_whole.svg', O + PL + '_whole.svg', (FX0, FY0), None)
        labs = [l for l in LAB if l['kind'] == 'plate' and l['plate'] == n]; page = 55 + 2 * n; fill = '#2d2d2d'; name = PL
    else:
        b = TRACE_BOX[FIGKEY[n]]; name = 'Fol_1872_fig%d' % n; O = '/home/claude/svg/lettered/'
        files = {'fig': ('/home/claude/svg/%s.svg' % name, O + name + '.svg', (b['x'], b['y']), None)}
        labs = [l for l in LAB if l['kind'] == 'fig' and l['fig'] == n]; page = labs[0]['page']; fill = '#1a1a1a'
    os.makedirs(O, exist_ok=True)
    red = np.array(Image.open('/mnt/user-data/uploads/20220907-%04d.tif' % page))
    red = red[:, :, 0] if red.ndim == 3 else red
    # 1. ink of each letter
    for l in labs:
        bx = list(l['box']); np_ = l['text'].count('′')
        if np_:      # the OCR box may hold the letter alone: look for the primes to its upper right as well
            h = bx[3] - bx[1]; bx = [bx[0], bx[1] - 0.25 * h, bx[2] + (0.25 + 0.3 * np_) * h, bx[3]]
        m = lettermask.mask(red, bx, primes=np_); l['m'] = m; l['box'] = bx
        if m:
            dm = cv2.dilate(m["mask"], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))); l["dm"] = dm   # outlines lie at the grey edge of the strokes, outside the dark core
            l['ink'] = [float(v) for v in m['ink']]
        else: l['ink'] = l['box']
        u = [min(l['box'][0], l['ink'][0]) - 30, min(l['box'][1], l['ink'][1]) - 30, max(l['box'][2], l['ink'][2]) + 30, max(l['box'][3], l['ink'][3]) + 30]; l['zone'] = u
    # 2'. text figures traced again from the erased scan: around each letter (its erased area widened by 8 px), the outlines of
    # the delivered SVG are replaced by those of the new tracing; elsewhere the delivered SVG is kept as it was
    if ERASED and kind == 'fig':
        zones = []
        for l in labs:
            bx = list(l['box']); fm = lettermask.fullmask(red, bx, primes=l['text'].count('′'))
            if fm: mm, x_, y_, _ = fm; ys, xs = np.nonzero(mm); zones.append((x_ + xs.min() - 8, y_ + ys.min() - 8, x_ + xs.max() + 8, y_ + ys.max() + 8))
        def touches(pts):
            P = np.array(pts) / 2 + (ox_, oy_); a0, b0 = P.min(0); a1, b1 = P.max(0)
            return any(a0 <= z[2] and a1 >= z[0] and b0 <= z[3] and b1 >= z[1] for z in zones)
        src, dst, (ox_, oy_), _ = files['fig']
        s0 = open(src).read(); s1 = open('/home/claude/svg/erased/%s.svg' % name).read()
        p0 = [p for p in PAT.findall(s0) if p[1] == 'evenodd'][0]; p1 = [p for p in PAT.findall(s1) if p[1] == 'evenodd'][0]
        keep = [t for t, pts in svgsub.subpaths(p0[2]) if not touches(pts)]; new = [t for t, pts in svgsub.subpaths(p1[2]) if touches(pts)]
        merged = s0.replace('<path fill="%s" fill-rule="evenodd" d="%s"/>' % (p0[0], p0[2]), '<path fill="%s" fill-rule="evenodd" d="%s"/>' % (p0[0], ''.join(keep + new)), 1)
        files['fig'] = (dst + '.tmp', dst, (ox_, oy_), None); open(dst + '.tmp', 'w').write(merged)
        print(name, 'outlines replaced around the letters:', len(svgsub.subpaths(p0[2])) - len(keep), '->', len(new))
    # 2. sub-paths to remove, file by file
    out = {}; rep = {l['id']: dict(text=l['text'], removed={}, ink=l['ink'], found=bool(l['m'])) for l in labs}
    for key, (src, dst, (ox, oy), _) in files.items():
        s = open(src).read(); paths = PAT.findall(s); newp = []
        for fillc, rule, d in paths:
            if rule != 'evenodd': newp.append((fillc, rule, d)); continue      # the HF monogram drawn as pen strokes: kept as it is
            keep = []
            for txt, pts in svgsub.subpaths(d):
                P = np.array(pts) / 2 + (ox, oy); x0, y0 = P.min(0); x1, y1 = P.max(0); hit = None
                for l in (() if ERASED else labs):
                    z = l['zone']
                    if l.get('dm') is None or x0 < z[0] or y0 < z[1] or x1 > z[2] or y1 > z[3]: continue
                    if kind == 'fig':      # line drawings: an outline wholly inside the box of the letter is part of it (faint hairlines)
                        b_ = l['box']
                        if x0 >= b_[0] - 4 and y0 >= b_[1] - 4 and x1 <= b_[2] + 4 and y1 <= b_[3] + 4: hit = l; break
                    m = l['m']; ix = np.clip((P[:, 0] - m['x']).astype(int), 0, l['dm'].shape[1] - 1); iy = np.clip((P[:, 1] - m['y']).astype(int), 0, l['dm'].shape[0] - 1)
                    if l['dm'][iy, ix].mean() >= 0.6: hit = l; break
                if hit is None: keep.append(txt)
                else: r = rep[hit['id']]['removed']; r[key] = r.get(key, 0) + 1
            newp.append((fillc, rule, ''.join(keep)))
        out[key] = (s, paths, newp)
    # 3. size: per font, median of engraved ink height / drawn height at 1 em (letters whose ink was found)
    est = {}
    for l in labs:
        if not l['m']: continue
        b = glyphs.bounds(l['text']); est.setdefault(glyphs.main_font(l['text']), []).append((l['ink'][3] - l['ink'][1]) / (b[3] - b[1]))
    allv = [v for vs in est.values() for v in vs]
    size = {f: float(np.median(vs)) if len(vs) >= 4 else float(np.median(allv)) for f, vs in est.items()}
    for f in ('lat', 'grc'): size.setdefault(f, float(np.median(allv)))
    # where each letter is drawn: every file whose sub-paths it lost; if none, the figure whose box holds its centre (plates), and whole
    for l in labs:
        cx, cy = (l['ink'][0] + l['ink'][2]) / 2, (l['ink'][1] + l['ink'][3]) / 2; rem = rep[l['id']]['removed']
        tgt = [k for k in rem if k != 'whole']
        if not tgt:
            cand = [(v[3][0] * v[3][1], k) for k, v in files.items() if v[3] and k != 'frame' and v[2][0] <= cx <= v[2][0] + v[3][0] / 2 and v[2][1] <= cy <= v[2][1] + v[3][1] / 2]
            tgt = [min(cand)[1]] if cand else (['fig'] if 'fig' in files else ['frame'])
        if 'whole' in files: tgt.append('whole')
        med = size[glyphs.main_font(l['text'])]; own = med
        if l['m']: b = glyphs.bounds(l['text']); own = (l['ink'][3] - l['ink'][1]) / (b[3] - b[1])
        l['tgt'] = tgt; l['size'] = min(max(own, 0.85 * med), 1.2 * med); rep[l['id']].update(drawn_in=tgt, size_px=round(l['size'], 1))
    # 4. write
    for key, (src, dst, (ox, oy), _) in files.items():
        s, paths, newp = out[key]
        sel = [l for l in labs if key in l['tgt']]
        lett = ''.join('<path id="L%d" d="%s"><title>%s</title></path>' % (i, glyphs.path(l['text'], 2 * l['size'], 2 * ((l['ink'][0] + l['ink'][2]) / 2 - ox), 2 * ((l['ink'][1] + l['ink'][3]) / 2 - oy)), l['text'])
                       for i, l in enumerate(sel))
        for (fc, rule, d), (fc2, rule2, d2) in zip(paths, newp):
            s = s.replace('<path fill="%s" fill-rule="%s" d="%s"/>' % (fc, rule, d), ('<path fill="%s" fill-rule="%s" d="%s"/>' % (fc, rule, d2)) if d2 else '', 1)
        if lett and ERASED: s = s.replace('</svg>', '<g fill="%s">%s</g></svg>' % (fill, lett.replace(' id="L', ' data-n="')))
        elif lett:   # a narrow white edge under each letter keeps it legible where it lies on hatching
            halo = ''.join('<use xlink:href="#L%d"/>' % i for i in range(len(sel)))     # xlink: read by SVG 1.1 programs too
            if 'xmlns:xlink' not in s: s = s.replace('xmlns="http://www.w3.org/2000/svg"', 'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"', 1)
            s = s.replace('</svg>', '<defs>%s</defs><g fill="#fff" stroke="#fff" stroke-width="%g" stroke-linejoin="round">%s</g><g fill="%s">%s</g></svg>'
                          % (lett, HALO, halo, fill, halo))
        open(dst, 'w').write(s)
    json.dump(dict(size_px=size, labels=rep), open('/home/claude/letters/report_%s.json' % name, 'w'), ensure_ascii=False, indent=0)
    nrem = sum(1 for r in rep.values() if r['removed']); print(name, 'letters', len(labs), 'ink found', sum(r['found'] for r in rep.values()), 'with sub-paths removed', nrem, 'size px', {k: round(v, 1) for k, v in size.items()})
    return rep
if __name__ == '__main__':
    ERASED = '--erased' in sys.argv; sys.argv = [a for a in sys.argv if a != '--erased']
    kind = sys.argv[1]
    for n in sys.argv[2:]: job(kind, int(n))
