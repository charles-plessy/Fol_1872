"""Final file: text pages 1-55 from the last build, plates (odd pages 57-77) with their layers, blank pages (even pages 56-78) without text."""
import sys, json, re, datetime
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch, pilot, pikepdf
SRC = '/mnt/user-data/uploads/Fol_1872_FR_OCR.pdf'; TXT = '/home/claude/fig/v3_b7.pdf'; OUT = '/home/claude/final/Fol_1872_FR_OCR.pdf'
batch.WD = '/home/claude/final'
Ls = [json.load(open(f'/home/claude/plates/layer_{k:02d}.json')) for k in range(1, 12)]
for L in Ls:
    assert L['pno'] == 55 + 2 * L['plate']; n = pilot.fix_gaps(L)
json.dump(Ls, open('/home/claude/final/plate_layers.json', 'w'), ensure_ascii=False)
batch.write_pdf(Ls, '/home/claude/final/plates.pdf')
src, txt, pl, new = pikepdf.open(SRC), pikepdf.open(TXT), pikepdf.open('/home/claude/final/plates.pdf'), pikepdf.Pdf.new()
assert len(src.pages) == 78 and len(txt.pages) == 55 and len(pl.pages) == 11
stripped = []
for p in range(1, 79):
    if p <= 55: new.pages.append(txt.pages[p - 1])
    elif p % 2 == 1: new.pages.append(pl.pages[(p - 57) // 2])
    else:
        new.pages.append(src.pages[p - 1]); pg = new.pages[-1]; keep, in_text, ntext = [], False, 0
        for operands, op in pikepdf.parse_content_stream(pg):
            o = str(op)
            if o == 'BT': in_text = True
            elif o == 'ET': in_text = False
            elif in_text: ntext += o in ('Tj', 'TJ', "'", '"')
            elif o not in ('BDC', 'BMC', 'EMC'): keep.append((operands, op))
        pg.Contents = new.make_stream(pikepdf.unparse_content_stream(keep))
        if '/Font' in pg.Resources: del pg.Resources['/Font']
        stripped.append((p, ntext))
print('blank pages, number of text-showing operators removed:', stripped)
# document information: dates of the scan kept, modification date set
now = datetime.datetime.now(datetime.timezone.utc)
with new.open_metadata(set_pikepdf_as_editor=True) as m:
    m['xmp:CreateDate'] = '2022-09-21T11:42:32+09:00'; m['xmp:ModifyDate'] = now.strftime('%Y-%m-%dT%H:%M:%S+00:00')
new.docinfo['/CreationDate'] = src.docinfo['/CreationDate']; new.docinfo['/ModDate'] = now.strftime("D:%Y%m%d%H%M%S+00'00'")
new.save(OUT, object_stream_mode=pikepdf.ObjectStreamMode.generate, linearize=False)
print('saved', OUT)
