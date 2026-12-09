"""Compare the text of the typeset PDF (pdftotext -raw, page by page) with the text layer it was set from: every character except spaces,
in order, with its case. Display lines (title, LITTÉRATURE, EXPLICATION DES PLANCHES) are expected in capitals, as printed.
Not distinguished: superior figures and their plain forms, ligatures and their letters.
Not compared: leader dots, and the zero-width spaces the layer puts after a hyphen at the end of a page."""
import sys, re, subprocess, unicodedata, difflib, pickle
sys.path.insert(0, '/home/claude/font'); import ink, lay
def norm(t):
    for a, b in ((chr(0xad), ''), (chr(0x200b), ''), (chr(0x2044), '/')): t = t.replace(a, b)
    t = unicodedata.normalize('NFKD', t)
    return re.sub(r'\.{4,}', '', ''.join(c for c in t if not c.isspace()))
def run(pdf='repro.pdf', verbose=True):
    L = lay.layers(); W = pickle.load(open('/home/claude/repro/wordstyle.pkl', 'rb')); tot = miss = extra = 0; bad = []
    for P in L:
        pno = P['pno']; got = norm(subprocess.run(['pdftotext', '-raw', '-f', str(pno), '-l', str(pno), pdf, '-'], capture_output=True, text=True).stdout)
        lines = [(li, l) for li, l in enumerate(P['lines']) if l.get('role') != 'figletter']; lines.sort(key=lambda q: q[1].get('role') in ('legend', 'fignum'))
        want = norm(' '.join((w['text'].upper() if W[(pno, li, wi)].get('form') == 'display' else w['text']) for li, l in lines for wi, w in enumerate(l['words']))); tot += len(want)
        if got == want: continue
        sm = difflib.SequenceMatcher(None, want, got, autojunk=False); m = e = 0; ops = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == 'equal': continue
            m += i2 - i1; e += j2 - j1; ops.append(want[max(0, i1 - 10):i1] + '[' + want[i1:i2] + '|' + got[j1:j2] + ']' + want[i2:i2 + 10])
        miss += m; extra += e; bad.append((P['printed'], m, e, ops[:8]))
    print(f'{tot} characters (spaces and leader dots not counted) in the layer; pages that differ: {len(bad)}; characters of the layer not found {miss}, characters found in their place {extra}')
    if verbose:
        for b in bad: print('  page', b)
    return tot, bad
if __name__ == '__main__': run(*(sys.argv[1:2]))
