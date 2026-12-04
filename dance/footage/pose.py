#!/usr/bin/env python3
"""Finds everybody's joints in every frame of the film.

    python dance/footage/pose.py DANCE MODEL.pt        -> work/film/pose.pkl

Needs the `ultralytics` package (AGPL) and one of its pose models, such as yolo11l-pose.pt; neither is in this repository.  Any other detector
will do, if it writes the same file: a pickled list with, for every frame in decoding order, pts (s), xyxy (n x 4, px), conf (n) and
kp (n x 17 x 3: x, y, confidence, COCO order).  Frames are read in order, never by seeking."""
import argparse, pickle, time
import cv2, numpy as np
from film import Film, run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dance'); ap.add_argument('model'); ap.add_argument('--device'); ap.add_argument('--size', type=int, default=1280)
    a = ap.parse_args()
    from ultralytics import YOLO
    F, model = Film(a.dance), YOLO(a.model)
    cap, pts, out, t0 = cv2.VideoCapture(str(F.path)), F.pts(), [], time.time()
    while True:
        ok, im = cap.read()
        if not ok:
            break
        r = model.predict(im, device=a.device, verbose=False, imgsz=a.size, conf=.25)[0]
        k = r.keypoints.data.cpu().numpy() if r.keypoints is not None and len(r.boxes) else np.zeros((0, 17, 3))
        out.append(dict(pts=float(pts[len(out)]), xyxy=r.boxes.xyxy.cpu().numpy().reshape(-1, 4), conf=r.boxes.conf.cpu().numpy(), kp=k))
        if len(out) % 300 == 0:
            print(f'{len(out)} of {len(pts)} frames, {time.time() - t0:.0f} s', flush=True)
    pickle.dump(out, open(F.work / 'pose.pkl', 'wb'))
    print('wrote pose.pkl,', len(out), 'frames')


if __name__ == '__main__':
    run(main)
