"""text_md.py out.json: the English text in the form that entex.py reads ({paras, order, footnotes}), from text/en/Fol_1872_EN.md.
Paragraph keys: keys.json gives the key of each paragraph of the Markdown file, in order (E58 ...); they pair the English paragraphs
with the French ones (pairs.json) and name the paragraphs that the typesetting treats apart. A paragraph added to or removed from
the Markdown file needs a key added to or removed from keys.json at the same place.
The second paragraph of footnote 3 ("In this last genus also ...") is given the key E86, under which entex.py sets it in that footnote."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'scripts', 'text')); import mdtext as M
def load(md=os.path.join(REPO, 'text', 'en', 'Fol_1872_EN.md')):
    d = M.read_md(md); keys = json.load(open(os.path.join(HERE, 'keys.json')))
    assert len(keys) == len(d['paras']), 'keys.json has %d keys for %d paragraphs' % (len(keys), len(d['paras']))
    order = list(keys); paras = list(d['paras']); fn = d['footnotes']
    if len(fn['3']) > 1:
        order.append('E86'); paras.append(fn['3'][1]); fn['3'] = fn['3'][:1]
    return dict(order=order, paras=paras, footnotes=fn)
if __name__ == '__main__':
    json.dump(load(), open(sys.argv[1], 'w'), ensure_ascii=False)
