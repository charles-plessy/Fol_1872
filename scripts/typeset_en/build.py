"""Generate fol_en.tex, run XeLaTeX until the references are stable, report problems: python3 build.py [-q]"""
import subprocess, re, sys, os
D = '/home/claude/en/tex/'
def run():
    r = subprocess.run(['xelatex', '-fmt=' + D + 'fmt/xelatex', '-interaction=nonstopmode', '-halt-on-error', 'fol_en.tex'], cwd=D, capture_output=True, text=True)
    return r.returncode
def report():
    log = open(D + 'fol_en.log', errors='replace').read()
    errs = re.findall(r'^! .*(?:\n.*){0,6}', log, re.M)
    for e in errs[:5]: print(e); print('--')
    print('errors:', len(errs))
    for pat, name in ((r'Overfull \\hbox \(([\d.]+)pt too wide\)[^\n]*', 'overfull hbox'), (r'Underfull \\hbox[^\n]*', 'underfull hbox'), (r'Underfull \\vbox[^\n]*', 'underfull vbox'), (r'Overfull \\vbox[^\n]*', 'overfull vbox'), (r'Missing character[^\n]*', 'missing character'), (r'LaTeX Warning[^\n]*', 'warning')):
        ms = list(re.finditer(pat, log))
        if name == 'overfull hbox':
            big = [m for m in ms if float(m.group(1)) > 1.0]; print(name, len(ms), '| over 1 pt:', len(big))
            for m in big[:40]:
                ctx = log[m.end():m.end() + 160].replace('\n', ' '); print('   %.1f pt | %s' % (float(m.group(1)), ctx[:150]))
        else:
            print(name, len(ms))
            for m in ms[:12]: print('   ', m.group(0)[:150])
    for m in re.finditer(r'CUTFIG[^\n]*', log): print(m.group(0))
    # pages on which an underfull vbox was reported
    pages = []
    for m in re.finditer(r'Underfull \\vbox \(badness (\d+)\) has occurred while \\output is active', log):
        pm = re.findall(r'\[(\d+)', log[m.end():m.end() + 400]); pages.append((int(pm[0]) if pm else None, m.group(1)))
    print('short pages (page, badness):', pages)
    m = re.search(r'Output written on .*\((\d+) pages', log); print(m.group(0) if m else 'no output')
if __name__ == '__main__':
    subprocess.run([sys.executable, D + 'entex.py'], check=True)
    for i in range(4):
        rc = run()
        if rc != 0: print('xelatex failed'); break
        log = open(D + 'fol_en.log', errors='replace').read()
        if 'Rerun to get' not in log and 'may have changed' not in log and i >= 1: break
    report()
