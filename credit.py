#!/usr/bin/env python3
"""The credit a sampled instrument's licence requires (credits.md, SKILL.md 9.7): the exact line by its short name, the footer on videos, the mp3 tag.

    python3 credit.py salamander                       prints the line
    python3 credit.py salamander --tag FILE.mp3 ...    writes it as the comment tag (audio copied), reads it back
    python3 credit.py salamander --check FILE.mp3 ...  exit 1 unless every file carries exactly that line

score_video.py --credit NAME draws it on every frame of the score and lyric videos, in a strip kept free for it."""
import os, re, subprocess, sys

STRIP = 50                 # px of a 1080-line frame kept free at the bottom
SIZE = 29                  # px type


def line(name):
    """the credit line under '## NAME credit' in credits.md, exactly as written there"""
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'credits.md'), encoding='utf-8').read()
    m = re.search(r'^## ' + re.escape(name) + r' credit\n.*?^```\n(.+?)\n```', s, re.S | re.M | re.I)
    if not m or '\n' in m[1] or '\n## ' in m[0]:
        sys.exit(f'credits.md has no one-line "{name}" credit; it has: ' + ', '.join(re.findall(r'^## (.+) credit$', s, re.M)))
    return m[1]


def draw(cx, W, H, text, colour=(.35, .35, .35)):
    """the line centred at the foot of a W x H frame (cairo context)"""
    import cairo
    from lyric_sheet import font_family
    k = H / 1080
    cx.save()
    cx.select_font_face(font_family(), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cx.set_font_size(SIZE * k)
    e = cx.text_extents(text)
    if e.x_advance > W - 40 * k:
        sys.exit(f'credit: the line is {e.x_advance:.0f} px wide, the frame {W}')
    cx.set_source_rgb(*colour)
    cx.move_to(round((W - e.x_advance) / 2), round(H - 17 * k))
    cx.show_text(text)
    cx.restore()


def stamp(img, text, bg, colour=(.35, .35, .35)):
    """an RGB frame with the line drawn in its free strip; stops if anything is already there"""
    import cairo
    import numpy as np
    H, W = img.shape[:2]
    h = round(STRIP * H / 1080)
    bg = np.zeros(3) + bg
    if (np.abs(img[H - h:] - bg) > 6).any():
        sys.exit('credit: the strip at the foot of the page is not free (music or words reach into it)')
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    cx = cairo.Context(surf)
    cx.set_source_rgb(*bg / 255)
    cx.paint()
    draw(cx, W, H, text, colour)
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, surf.get_stride(), 1)[:, :W * 4].reshape(H, W, 4)
    out = img.copy()
    out[H - h:] = a[H - h:, :, 2::-1]
    return out


def tag_of(f):
    return subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format_tags=comment', '-of', 'default=nk=1:nw=1', f],
                          capture_output=True, text=True).stdout.strip()


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    text, rest = line(sys.argv[1]), sys.argv[2:]
    if not rest:
        return print(text)
    bad = 0
    for f in rest[1:]:
        if rest[0] == '--tag':
            t = f + '.tagging' + os.path.splitext(f)[1]
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f, '-map', '0', '-c', 'copy', '-metadata', 'comment=' + text, t], check=True)
            os.replace(t, f)
        ok = tag_of(f) == text
        bad += not ok
        print(('ok    ' if ok else 'WRONG ') + os.path.basename(f) + ('' if ok else f': {tag_of(f)!r}'))
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
