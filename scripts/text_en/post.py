"""Global corrections of the English text after the paragraph-by-paragraph edits: British spellings, characters, formats.
Reads en.json + edits_*.py, writes en_final.json (same structure as en_edited.json) and post_log.json (counts per rule)."""
import json, re, collections
from edit_engine import Doc, load_edits, D, ptext
NB = ' '
doc = Doc()
for f, e in load_edits(): doc.apply(e)
assert not doc.errors, doc.errors
def body_keys():
    out = [k for k in doc.order if not doc.P[k].get('deleted') and int(k[1:].rstrip('b')) >= 58]
    return out + [k for k in doc.P if k.startswith('fn')]
K = body_keys(); log = collections.OrderedDict()
def rule(name, pat, repl, keys=None, flags=0):
    n = 0; where = []
    for k in (keys or K):
        c = doc.resub(k, pat, repl, flags)
        if c: n += c; where.append(k)
    log[name] = (n, where)
def style(name, key, pat, fl, group=0, expect=None):
    n = doc.restyle(key, pat, fl, group); log[name] = (n, [key])
    assert n > 0 and (expect is None or n == expect), (name, key, n)
# --- British spellings
rule('esophag → oesophag', r'\b([Ee])sophag', lambda m: ('O' if m.group(1) == 'E' else 'o') + 'esophag')
rule('color → colour', r'([Cc])olor(?!at)', r'\1olour')
rule('favor → favour', r'([Ff])avor', r'\1avour')
rule('center → centre', r'([Cc])enter', r'\1entre')
rule('fiber → fibre', r'([Ff])iber', r'\1ibre')
rule('recogniz → recognis', r'([Rr])ecogniz', r'\1ecognis')
rule('organiz → organis', r'([Oo])rganiz', r'\1rganis')
rule('traveled → travelled', r'traveled', 'travelled')
rule('sulfur → sulphur', r'([Ss])ulfur', r'\1ulphur')
rule('forward → forwards (direction)', r'\bforward\b', 'forwards', ['E101', 'E102', 'E147', 'E173', 'E229'])
rule('outward, downward → outwards, downwards', r'\b(out|down)ward\b', r'\1wards')
# --- terms and names
rule('vibrating cilia → vibratile cilia', r'vibrating cilia', 'vibratile cilia')
rule('coerulescens → cœrulescens', r'coerulescens', 'cœrulescens')
rule('figs. before several figure numbers', r'\b([Ff])ig\.(?=[ ' + NB + r']\d+ ?(?:,[ ' + NB + r']?\d|[ ' + NB + r']and[ ' + NB + r']\d|[—–‐-]\d))', r'\1igs.')
# --- characters
rule('straight apostrophe → ’', r"'", '’')
rule('“das Haus,” → “das Haus”,', r'“das Haus,”', '“das Haus”,', ['E76'])
rule('number ranges with an en dash', r'(?<=[\dIVX])[-‐—](?=[\dIVX])', '–')
rule('hyphen-minus → hyphen U+2010', r'(?<=[A-Za-zÀ-ÿ])-(?=[A-Za-zÀ-ÿ])', '‐')
rule('no-break space after fig.', r'\b([Ff]igs?\.) (?=\d)', r'\1' + NB)
rule('Fol’s term: ectoderm → ectothelium, as printed', r'\bectoderm\b', 'ectothelium')
rule('Fol’s term: Ectoderm → Ectothelium, as printed', r'\bEctoderm\b', 'Ectothelium')
rule('double space', r'(?<=\S)  +(?=\S)', ' ')
rule('no-break space before "and"', 'IV' + NB + 'and', 'IV and', ['E108'])
# --- formats: author names typed in capitals → small capitals (as the other author names of this document and as the French document)
for nm in ('KUPFFER', 'GEGENBAUR', 'FORSKÅL', 'KEFERSTEIN', 'EHLERS', 'CHAMISSO', 'HANCOCK', 'QUOY', 'GAIMARD'):
    tc = nm[0] + nm[1:].lower(); n = 0; where = []
    for k in K:
        c = doc.resub(k, r'\b' + nm + r'\b', tc)
        if c: doc.restyle(k, r'\b' + tc + r'\b(?=[^a-zà-ÿ]|$)', 'sc') if True else None; n += c; where.append(k)
    log['%s → small capitals' % nm] = (n, where)
# only the occurrences that were in capitals may become small capitals: undo for names that were already in lower case and plain
# (the list of literature and the footnote with "Gegenbaur." keep their format)
style('italic: Doliolum', 'E86', r'Doliolum', 'i'); style('italic: Clavelina', 'E87', r'Clavelina', 'i')
style('italic: Phallusia intestinalis', 'E88', r'Phallusia intestinalis', 'i'); style('italic: Salpa confœderata', 'E90', r'Salpa confœderata', 'i')
style('italic: Appendicularia', 'E106', r'his (Appendicularia)', 'i', 1); style('italic: Sagitta', 'E115', r'Sagitta', 'i')
style('italic: Fritillaria', 'E184', r'This (Fritillaria)', 'i', 1); style('italic: Oikopleura rufescens', 'E379', r'Oikopleura rufescens', 'i')
style('italic: Balanoglossus', 'E82', r'Balanoglossus', 'i'); style('italic: Amphioxus', 'E89', r'Amphioxus', 'i')
style('italic: τ', 'E101', r'\((τ)\)', 'i', 1); style('italic: d', 'E181', r'glands \((d)\)', 'i', 1); style('roman: N′', 'E436', r'N′', '')
json.dump(dict(paras=[doc.P[k] for k in doc.order], order=doc.order, footnotes=doc.d['footnotes']), open(D + 'en_final.json', 'w'), ensure_ascii=False)
json.dump(log, open(D + 'post_log.json', 'w'), ensure_ascii=False, indent=1)
for k, (n, w) in log.items(): print('%3d  %-45s %s' % (n, k, ' '.join(w[:14]) + (' …' if len(w) > 14 else '')))
