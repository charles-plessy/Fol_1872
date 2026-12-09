"""reg_pages.py: affine transform from each page image of Fol_1872_FR_OCR.pdf (batch/pNN.jpg, the coordinates of the text layer)
to the 600-dpi TIFF of the same page. SIFT key points on both images reduced 4x, RANSAC; result in page_to_tif.json."""
import cv2, numpy as np, json
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
PAGES = [6, 8, 10, 23, 47] + list(range(57, 78, 2))
sift = cv2.SIFT_create(nfeatures=8000); R = 4; out = {}
for p in PAGES:
    a = np.array(Image.open('/home/claude/batch/p%02d.jpg' % p).convert('L')); b = np.array(Image.open('/mnt/user-data/uploads/20220907-%04d.tif' % p).convert('L'))
    a4 = cv2.resize(a, None, fx=1 / R, fy=1 / R, interpolation=cv2.INTER_AREA); b4 = cv2.resize(b, None, fx=1 / R, fy=1 / R, interpolation=cv2.INTER_AREA)
    ka, da = sift.detectAndCompute(a4, None); kb, db = sift.detectAndCompute(b4, None)
    m = cv2.BFMatcher().knnMatch(da, db, k=2); good = [x for x, y in m if x.distance < 0.75 * y.distance]
    P = np.float32([ka[g.queryIdx].pt for g in good]) * R; Q = np.float32([kb[g.trainIdx].pt for g in good]) * R
    M, inl = cv2.estimateAffine2D(P, Q, ransacReprojThreshold=8, maxIters=5000)
    res = np.linalg.norm((P @ M[:, :2].T + M[:, 2]) - Q, axis=1)[inl.ravel() > 0]
    out[p] = M.tolist(); print(p, a.shape, b.shape, 'matches', len(good), 'inliers', int(inl.sum()), 'median err %.1f px' % np.median(res), np.round(M, 4).tolist())
json.dump(out, open('/home/claude/letters/page_to_tif.json', 'w'), indent=1)
