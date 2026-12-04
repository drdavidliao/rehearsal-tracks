#!/usr/bin/env python3
"""The picture to send along with the feet videos: how to hold the phone.

    python3 dance/hold_phone.py DANCE WHO 3:2        -> DANCE/How to hold the phone.png

The phone's screen in it is a real frame of WHO's video at that moment.  Needs rsvg-convert (librsvg)."""
import base64, io, subprocess, sys
from PIL import Image
import feet
from draw import FOOT
from table import Dance, TableError

INK, GREY, BODY, SKIN, YEL = '#16161c', '#565662', '#8f93a3', '#6f7385', '#f5b800'
RED, GRN, HEAD, PALE = '#d3302f', '#1c8a4a', '#5d6172', '#f1f1f5'
HEX = {f: '#%02x%02x%02x' % c for f, c in FOOT.items()}


def txt(x, y, s, size, w=700, c=INK, a='middle'):
    return f'<text x="{x}" y="{y}" font-family="Carlito, Lato, Helvetica Neue, Arial, sans-serif" font-size="{size}" font-weight="{w}" fill="{c}" text-anchor="{a}">{s}</text>'


def ln(p, w, c=BODY, more=''):
    return f'<polyline points="{" ".join(f"{a},{b}" for a, b in p)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {more}/>'


def arrow(x, y, n):
    return f'<path d="M{x} {y} v{-n + 24}" stroke="{YEL}" stroke-width="12" stroke-linecap="round"/><path d="M{x} {y - n} l-22 32 h44 z" fill="{YEL}"/>'


def above(cx, cy, rot, phone=None):
    """somebody from above, facing up the picture, turned rot degrees to the right; phone = its own angle (default: turns with them)"""
    ph = (f'<g transform="rotate({(phone if phone is not None else rot) - rot} 0 -100)"><rect x="-27" y="-146" width="54" height="92" rx="9" fill="{INK}"/><rect x="-21" y="-138" width="42" height="76" rx="3" fill="#7a746c"/>'
          f'<rect x="-13" y="-96" width="10" height="26" rx="5" fill="{HEX["L"]}"/><rect x="3" y="-96" width="10" height="26" rx="5" fill="{HEX["R"]}"/>{arrow(0, -158, 58)}</g>')
    return (f'<g transform="translate({cx} {cy}) rotate({rot})"><ellipse rx="84" ry="33" fill="{BODY}"/>' + ln([(-70, -6), (-66, -60), (-30, -92)], 24) + ln([(70, -6), (66, -60), (30, -92)], 24) + ph
            + f'<path d="M-12 -32 L0 -52 L12 -32 z" fill="{HEAD}"/><circle r="37" fill="{HEAD}"/></g>')


def main(folder, who, when):
    dance = Dance(folder)
    b = io.BytesIO()
    Image.fromarray(feet.Scene(folder, who).frame(feet.moment(dance, when))).save(b, 'PNG')
    o = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1200" height="1620" viewBox="0 0 1200 1620"><rect width="1200" height="1620" fill="#fff"/>',
         txt(600, 92, 'Hold the phone flat, like a tray', 70, 800), txt(600, 150, 'Look down at it. The screen shows the floor and your feet.', 38, 500, GREY)]
    # from the side
    o += [f'<rect x="40" y="190" width="540" height="850" rx="28" fill="{PALE}"/><rect x="40" y="958" width="540" height="10" fill="#bdbdc8"/>',
          ln([(262, 420), (308, 545)], 8, YEL, 'stroke-dasharray="2 17"'),
          ln([(190, 690), (200, 822), (190, 930)], 50), f'<path d="M164 958 v-22 q0 -18 24 -18 h22 q12 18 44 20 q18 4 18 20 z" fill="{INK}"/>',
          ln([(196, 462), (190, 690)], 74), ln([(200, 440), (214, 400)], 30),
          f'<g transform="rotate(42 222 378)"><ellipse cx="222" cy="372" rx="44" ry="52" fill="{HEAD}"/><path d="M262 362 l20 20 l-20 8 z" fill="{HEAD}"/></g>',
          ln([(200, 466), (188, 596), (300, 580)], 30, SKIN),
          f'<g transform="rotate(-16 322 560)"><rect x="262" y="551" width="122" height="17" rx="7" fill="{INK}"/><rect x="268" y="548" width="110" height="5" fill="{HEX["L"]}"/></g>',
          txt(300, 372, 'look down', 36, 700, INK, 'start'), txt(398, 540, 'screen up', 36, 700, INK, 'start'), txt(310, 1014, 'phone at belly height', 36)]
    # what you see
    w, h, x, y = 376, 668, 702, 292
    o += [f'<rect x="620" y="190" width="540" height="850" rx="28" fill="{PALE}"/>', arrow(890, 278, 66), txt(858, 250, 'the way you face', 26, 700, INK, 'end'),
          f'<rect x="{x - 14}" y="{y - 10}" width="{w + 28}" height="{h + 20}" rx="38" fill="{INK}"/><clipPath id="c"><rect x="{x}" y="{y + 4}" width="{w}" height="{h - 8}" rx="26"/></clipPath>',
          f'<image x="{x}" y="{y}" width="{w}" height="{h}" xlink:href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}" clip-path="url(#c)"/>',
          ln([(650, 975), (668, 925), (704, 902)], 40, SKIN), ln([(1130, 975), (1112, 925), (1076, 902)], 40, SKIN), txt(890, 1018, 'what you see', 36)]
    # turning
    o += [txt(600, 1124, 'When you turn, the phone turns with you', 54, 800), txt(600, 1172, 'seen from above', 32, 500, GREY),
          '<rect x="40" y="1200" width="740" height="380" rx="28" fill="#e6f5ec"/><rect x="810" y="1200" width="350" height="380" rx="28" fill="#fbe9e8"/>',
          above(200, 1462, 0), above(500, 1400, 90), f'<path d="M318 1330 q70 -60 140 -8" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/><path d="M478 1340 l-34 -4 l20 -28 z" fill="{INK}"/>',
          txt(390, 1262, 'turn right', 32), txt(590, 1552, 'Yes: turn it with you', 36, 800, GRN), above(930, 1420, 90, 0), txt(985, 1552, 'No: left behind', 36, 800, RED), '</svg>']
    out = dance.dir / 'How to hold the phone.png'
    subprocess.run(['rsvg-convert', '--unlimited', '-o', str(out)], input='\n'.join(o).encode(), check=True)
    print('wrote', out.name)


if __name__ == '__main__':
    try:
        main(*sys.argv[1:4])
    except TableError as e:
        sys.exit(str(e))
