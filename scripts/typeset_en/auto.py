"""Page make-up of the English edition: build, read the positions that the run wrote to the .aux file, correct the first thing that does
not fit, repeat until nothing changes.
1. Footnote 3 (with figures 1-3): when its call falls on the last line of a page, the page takes one line of the note (as p. 449 of the print).
2. Figures cut into the text: a region of n lines must lie on one page; the number of full lines before it is moved to the nearest place
   where that is so (bottom of the page, or top of the next one).
3. Pages that would begin with the last line of a paragraph (the print has none): the page before takes that line (33 lines).
4. Pages whose white is stretched by more than about a line (TeX reports them underfull with a badness of 3000 or more), as happens when the
   line that would come next carries a note for which there is no room: the page takes one line more, if that fills it.
The print has pages of 31 and of 33 lines (pp. 460 and 467)."""
import json, re, subprocess, sys
D = '/home/claude/en/tex/'
PREF = {'4': 12, '5': 5, '6': 2, '7': 4, '8': 0, '9': 2, '10': 9}          # lines before the cut, where that fits (about as in the print)
ANCHOR = {'4': 'E91', '5': 'E93', '6': 'E103', '7': 'E121', '8': 'E124', '9': 'E124', '10': 'E234'}
TOP = 152.0; BOTTOM = 641.5                                                # first and last baseline of a page of 32 lines, bp from the top
def build():
    r = subprocess.run([sys.executable, D + 'build.py'], capture_output=True, text=True); open(D + 'build.out', 'w').write(r.stdout + r.stderr)
    aux = open(D + 'fol_en.aux').read(); pos = {}; end = {}
    for m in re.finditer(r'\\parpos\{(\w+)\}\{(\d+)\}\{(\d+)\}\{([\d.]+)pt\}\{([\d.]+)pt\}\{(-?[\d.]+)pt\}', aux):
        y = 825.8 - int(m.group(3)) / 65781.76; tot = float(m.group(4)) / 1.00375; goal = float(m.group(5)) / 1.00375; dp = max(0.0, float(m.group(6)) / 1.00375)
        room = 32 if goal > 16000 else int((goal - tot + dp) / 15.79 + 0.02)     # lines of the main text that still fit on the page (natural heights)
        pos[m.group(1)] = (int(m.group(2)), y, room)
    for m in re.finditer(r'\\parend\{(\w+)\}\{(\d+)\}\{(\d+)\}', aux): end[m.group(1)] = (int(m.group(2)), 825.8 - int(m.group(3)) / 65781.76)
    log = open(D + 'fol_en.log', errors='replace').read(); n = {a: int(b) for a, b in re.findall(r'CUTFIG (\d+): (\d+) lines', log)}
    under = {}
    for m in re.finditer(r'Underfull \\vbox \(badness (\d+)\) has occurred while \\output is active', log):
        pm = re.findall(r'\[(\d+)', log[m.end():m.end() + 400])
        if pm: under[int(pm[0])] = int(m.group(1))
    return pos, end, n, under
def fit(start, n, A, pref):
    """Start of a region (lines before it, counted from the first line of the paragraph) nearest to pref that keeps it on one page."""
    if start + n <= A or start >= A: return start
    cands = [A] + ([A - n] if A - n >= 0 else [])
    return min(cands, key=lambda c: abs(c - pref))
if __name__ == '__main__':
    lay = dict(k=dict(PREF), fn3_enlarge=False, long=[], long_at=[]); tried = set()
    for it in range(40):
        json.dump(lay, open(D + 'layout.json', 'w')); pos, end, n, under = build(); probs = []
        # 1. footnote 3
        p, y, _ = pos['fn3']; want = (y > BOTTOM - 3)
        if want != lay['fn3_enlarge']: probs.append((p, 0, 'fn3', want, 'call of footnote 3 on the last line of page %d: %s' % (p, want)))
        # 2. figures
        for f in ('4', '5', '6', '7', '8', '9', '10'):
            p, y, A = pos[ANCHOR[f]]; k = lay['k'][f]
            if f == '9':
                base = lay['k']['8'] + n['8']; new = fit(base + PREF['9'], n[f], A, base + PREF['9']) - base
                if new < 0: new = A - base
            else: new = fit(PREF[f], n[f], A, PREF[f])
            if new != k: probs.append((p, 1, 'fig', (f, new), 'figure %s: %d -> %d full lines before it (paragraph on page %d with room for %d lines, region of %d lines)' % (f, k, new, p, A, n[f])))
        # 3. pages lengthened by one line: a paragraph that still ends on the first line of a page was not helped (a figure region, a note)
        for key in lay['long']:
            p, y = end[key]
            if abs(y - TOP) < 2.5: probs.append((p - 1, 2, 'drop', key, 'page %d: the last line of %s could not be taken in' % (p - 1, key)))
        #    pages that begin with the last line of a paragraph
        for key, (p, y) in end.items():
            if key in lay['long'] or key in tried or key not in pos: continue
            ps, ys, _ = pos[key]
            if abs(y - TOP) < 2.5 and not (ps == p and abs(ys - y) < 2.5): probs.append((p - 1, 3, 'long', key, 'page %d begins with the last line of %s: page %d takes it' % (p, key, p - 1)))
        # 4. pages with much stretched white
        for key in lay['long_at']:
            p = pos[key][0]
            if under.get(p, 0) >= 3000: probs.append((p, 4, 'dropat', key, 'page %d: one line more did not fill it' % p))
        for p, bad in sorted(under.items()):
            if bad < 3000 or any(pos[k][0] == p for k in lay['long_at']): continue
            cands = [k for k, (pp, y, room) in pos.items() if pp == p and k.startswith('E') and k not in tried and k not in ANCHOR.values() and k not in lay['long']]
            if cands:
                key = min(cands, key=lambda k: pos[k][1]); probs.append((p, 5, 'longat', key, 'page %d has stretched white (badness %d): it takes one line more (marked at the start of %s)' % (p, bad, key)))
        if not probs: print('run %d: stable' % (it + 1)); break
        probs.sort(); p, _, kind, val, msg = probs[0]; print('run %d: %s' % (it + 1, msg)); sys.stdout.flush()
        if kind == 'fn3': lay['fn3_enlarge'] = val
        elif kind == 'fig': lay['k'][val[0]] = val[1]
        elif kind == 'drop': lay['long'].remove(val); tried.add(val)
        elif kind == 'long': lay['long'].append(val)
        elif kind == 'longat': lay['long_at'].append(val)
        elif kind == 'dropat': lay['long_at'].remove(val); tried.add(val)
    print(json.dumps(lay)); print(open(D + 'build.out').read()[-600:])
