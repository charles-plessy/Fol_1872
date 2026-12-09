import json, re, sys, subprocess
D, PL, out = sys.argv[1], sys.argv[2], sys.argv[3]
J = json.load(open(D + PL + '_parts.json')); info = J['parts']; fb = J['frame_box_tif']
pal = ['#d00000', '#0040ff', '#008000', '#ff8000', '#8000c0', '#804000', '#ff00c0', '#00a0a0', '#a0a000', '#808080']
body = ''
for i, (k, v) in enumerate(info.items()):
    s = open(D + '%s_%s.svg' % (PL, k)).read()
    for d in re.findall(r' d="([^"]*)"', s):
        body += '<path transform="translate(%d %d)" fill="%s" fill-rule="evenodd" d="%s"/>' % (v['x'], v['y'], '#808080' if k == 'frame' else pal[i % 9], d)
    body += '<text x="%d" y="%d" font-size="120" fill="%s">%s</text>' % (v['x'] + 20, v['y'] + 120, pal[i % 9], k)
open('/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/col.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d">%s</svg>' % ((fb[2] - fb[0]) * 2, (fb[3] - fb[1]) * 2, body))
subprocess.run(['rsvg-convert', '-w', '1400', '-b', 'white', '-o', out, '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/col.svg'])
