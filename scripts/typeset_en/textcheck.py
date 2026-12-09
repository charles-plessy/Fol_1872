"""Text of the PDF against the corrected English text (work/en_md.json, from text/en/Fol_1872_EN.md).
Both are reduced to words (case folded, NFKC, automatic line-end hyphens removed); the words of the main text must come in the same order;
the words left over on each side are listed: on the PDF side running heads, page numbers, footnote figures and leader dots are expected."""
import json, re, subprocess, sys, unicodedata, collections, difflib
D = '/home/claude/en/'
pdf = sys.argv[1] if len(sys.argv) > 1 else D + 'tex/fol_en.pdf'
en = json.load(open(D + 'work/en_md.json'))
E = {k: p for k, p in zip(en['order'], en['paras']) if not p.get('deleted')}
def idx(k): return int(re.sub(r'\D', '', k))
def txt(p): return ''.join(r.get('t', '') for r in p['runs'])
def norm(t): return unicodedata.normalize('NFKC', t).casefold().replace(' ', ' ')
main = []; moved = []
for k, p in E.items():
    n = idx(k)
    if not (58 <= n <= 449) or n == 62: continue
    t = txt(p).strip()
    if not t or t.startswith('—————'): continue
    (moved if (k in ('E86', 'E87', 'E88', 'E92', 'E94', 'E104', 'E122', 'E123', 'E125', 'E235', 'E236', 'E58', 'E60') or 244 <= n <= 256) else main).append(t)
for k, v in en['footnotes'].items(): moved += [txt(p).strip() for p in v if txt(p).strip()]
src_main = norm(' '.join(main)).split(); src_moved = norm(' '.join(moved)).split()
# ---- PDF
npages = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
words = []; bad_hyphen = []; heads = []
for pg in range(1, npages + 1):
    t = subprocess.run(['pdftotext', '-f', str(pg), '-l', str(pg), '-raw', pdf, '-'], capture_output=True, text=True).stdout
    lines = [l for l in t.split('\n') if l.strip()]
    if pg > 1 and lines: heads.append(lines[0]); lines = lines[1:]
    t = '\n'.join(lines) + '\n'
    for m in re.finditer(r'-(?!\n)', t): bad_hyphen.append((pg, t[max(0, m.start() - 20):m.end() + 10].replace('\n', '⏎')))
    words.append(t)
t = '\n'.join(words)
t = re.sub(r'-\n\s*', '', t)                                    # automatic hyphenation
t = re.sub(r'‐\n\s*', '‐', t)                                   # a compound word divided at its hyphen
pdf_words = norm(t).split()
print('pages', npages, '| source words: main', len(src_main), 'moved', len(src_moved), '| PDF words', len(pdf_words))
print('hyphen-minus not at a line end:', bad_hyphen[:10])
sm = difflib.SequenceMatcher(None, src_main, pdf_words, autojunk=False)
ms = sm.get_matching_blocks(); matched = sum(b.size for b in ms)
print('main text: %d of %d words found in order' % (matched, len(src_main)))
ua = []; ub = []; i = j = 0
for b in ms:
    ua += src_main[i:b.a]; ub += pdf_words[j:b.b]; i = b.a + b.size; j = b.b + b.size
ca = collections.Counter(ua) + collections.Counter(src_moved); cb = collections.Counter(ub)
only_src = ca - cb; only_pdf = cb - ca
print('source words not in the PDF (%d):' % sum(only_src.values()), dict(only_src))
dots = sum(v for k, v in only_pdf.items() if set(k) <= set('.')); nums = {k: v for k, v in only_pdf.items() if k.isdigit()}
rest = {k: v for k, v in only_pdf.items() if not (set(k) <= set('.')) and not k.isdigit()}
print('PDF words not in the source: leader dots %d, numbers %s, others %s' % (dots, nums, rest))
print('heads:', collections.Counter(re.sub(r'\d+', 'N', h) for h in heads))
