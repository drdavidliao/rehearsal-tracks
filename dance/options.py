#!/usr/bin/env python3
"""Two (or three) ways a passage could go, stacked in one clip, to put a question to whoever knows: "1st option or 2nd?"

    python3 dance/options.py DANCE WHO --bars 5-6 --option "two quick turns=B.txt" --option "one slow turn=B option 2.txt" [--with A] [--speed 0.75]
    ... --still 5:2 OUT.png

Each option is NAME=FILE: a whole step table for WHO, or a file that starts with `replace 5-6` and has those bars only.  Every panel is
the view from above, larger, with WHO (and --with the others who matter), and under it WHO's foot on each beat of the bar.  Panels are
called 1st, 2nd, 3rd option, so that the answer can be one word in a chat.  Places are the tables' own (no apart.json)."""
import argparse, sys
import numpy as np
from PIL import Image, ImageDraw
import floor, render
from draw import *
from feet import moment
from table import Dance, TableError, ease

W, PANEL_H, ROW, TOP, BAND = 1080, 560, 130, 110, 80
NTH = ('1st option', '2nd option', '3rd option')


class Scene:
    def __init__(s, folder, who, others, options, t0, t1, speed):
        s.dance, s.who, s.options, s.speed = Dance(folder), who, options, speed
        names = [who, *others]
        ds = [Dance(folder, {who: f}) for _, f in options]
        ts = np.arange(t0, t1, .05)
        e = np.concatenate([d.who[n].foot(f, ts)[:, :2] for d in ds for n in names for f in 'LR'])
        lo, hi = e.min(0) - [.9, 1.3], e.max(0) + [.9, 1.0]
        view = (min(W / (hi - lo)[0], PANEL_H / (hi - lo)[1]), (lo + hi) / 2)    # the same for every option
        s.panels = [floor.Scene(folder, t0, False, {who: f}, names, PANEL_H, W, view) for _, f in options]
        s.size = (W, (TOP + len(options) * (BAND + PANEL_H + ROW) + 1) // 2 * 2)

    def motion(s, ts):
        return np.concatenate([p.motion(ts) for p in s.panels], 1)

    def frame(s, t):
        o = Image.new('RGB', s.size, floor.BG)
        d = ImageDraw.Draw(o)
        bar, beat = s.dance.where(t)
        d.text((24, 26), f"{s.who}'s feet", font=font(52), fill=WHITE)
        q = f'bar {bar}' + ('' if s.speed == 1 else f' · {s.speed:.0%} speed')
        d.text((W - 24 - d.textlength(q, font=font(42)), 34), q, font=font(42), fill=YELLOW)
        for i, (p, (name, _)) in enumerate(zip(s.panels, s.options)):
            y = TOP + i * (BAND + PANEL_H + ROW)
            d.rectangle((0, y, W, y + BAND), fill=WHITE)
            d.text((24, y + 8), NTH[i], font=font(60), fill=(20, 18, 24))
            f = fit(d, name, W - 400, (44, 36, 30))
            d.text((W - 24 - d.textlength(name, font=f), y + 20), name, font=f, fill=(70, 68, 80))
            o.paste(Image.fromarray(p.floor(t)), (0, y + BAND))
            y += BAND + PANEL_H
            d.rectangle((0, y, W, y + ROW), fill=(22, 21, 27))
            me, n = p.who[s.who], len(s.dance.B[bar])
            w = (W - 40) / n
            for k in range(n):
                x = 20 + w * k
                a, b = s.dance.at(bar, k + 1), s.dance.at(bar, k + 2) if k + 1 < n else s.dance.bar_end[bar]
                on = a <= t < b
                d.rounded_rectangle((x + 6, y + 12, x + w - 6, y + ROW - 12), 16, fill=(64, 58, 30) if on else (34, 33, 41), outline=YELLOW if on else (80, 78, 92), width=5 if on else 2)
                d.text((x + 18, y + 18), str(k + 1), font=font(38), fill=floor.GREY)
                got = [z for z in me.steps if z['kind'] != 'slide' and a - 1e-6 <= z['t'] < b - 1e-6]
                for j, z in enumerate(got):
                    q = z['foot'] + {'tap': ' tap', 'kick': ' kick'}.get(z['kind'], '') + ('?' if z['src'] == 'guess' else '')
                    mid(d, x + 30 + (w - 30) * (j + .5) / len(got), y + 36, q, font(56 if len(got) == 1 else 40), FOOT[z['foot']])
        return np.asarray(o)


def main():
    ap = argparse.ArgumentParser(description='options stacked in one clip')
    ap.add_argument('dance'); ap.add_argument('who'); ap.add_argument('--bars', required=True)
    ap.add_argument('--option', action='append', required=True, metavar='NAME=FILE'); ap.add_argument('--with', nargs='*', default=[], dest='others')
    ap.add_argument('--speed', type=float, default=1.0); ap.add_argument('--still', nargs='+'); ap.add_argument('--fresh', action='store_true')
    a = ap.parse_args()
    if not 2 <= len(a.option) <= 3:
        ap.error('two or three options')
    dance = Dance(a.dance)
    t0, t1 = dance.span(a.bars)
    args = (a.dance, a.who, a.others, [tuple(q.split('=', 1)) for q in a.option], t0, t1, a.speed)
    s = Scene(*args)
    if a.still:
        return render.stills(s, [moment(dance, q) for q in a.still[:-1]], a.still[-1])
    render.render(Scene, args, dance, 'options', render.name(dance, f'Which way, {a.who}', a.bars, a.speed), t0, t1, a.speed, a.fresh)


if __name__ == '__main__':
    try:
        main()
    except TableError as e:
        sys.exit(str(e))
