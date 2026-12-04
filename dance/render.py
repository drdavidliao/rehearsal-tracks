"""A video from a Scene (feet.py, floor.py): drawn in 5 s chunks that are kept and reused, with the sound a 32nd note late.

A Scene has size (w, h), frame(t) -> RGB picture, and motion(ts) -> numbers that say where everything is at the times ts.

Chunks.  Frame n of every video of a dance shows the moment n * speed / FPS, whatever bars the video covers, so a chunk drawn
for one video serves the others.  A chunk's name carries a fingerprint: every EVERYth frame as drawn, and the positions of all
shoes in EVERY frame.  Any change of a step or a time redraws the chunks it falls in and no others.  A change in the DRAWING
that never shows in a sampled frame (under 0.2 s) slips through: use --fresh after such a change.

The sound.  Landings are shown exactly on the beat of the sound file, and the sound is then put a 32nd note later, so the
picture leads: people who danced along asked for that, and no more.  A 32nd is an eighth of a beat, longer when slowed."""
import collections, concurrent.futures as cf, hashlib, os, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import mp4out

FPS, CHUNK, EVERY = 60, 300, 12
LEAD = 1 / 8                                             # of a beat
_scene = None


def _init(cls, args):
    global _scene
    _scene = cls(*args)


def late(dance, speed):
    """seconds the sound is put behind the picture"""
    return dance.beat_len * LEAD / speed


def first_frame(t0, speed):
    return int(round(t0 * FPS / speed))


def _chunk(job):
    n0, n1, speed, cache, fresh = job
    at = lambda n: n * speed / FPS
    got = {n: _scene.frame(at(n)) for n in sorted({*range(n0, n1, EVERY), n1 - 1})}
    h = hashlib.sha1(np.round(_scene.motion(at(np.arange(n0, n1))), 3).tobytes())
    for n in sorted(got):
        h.update(got[n].tobytes())
    out = pathlib.Path(cache) / f'{speed:g}_{n0}_{n1}_{h.hexdigest()[:16]}.mp4'
    if out.exists() and not fresh:
        return out, 'kept'
    tmp = out.with_suffix('.part.mp4')
    w, hh = _scene.size
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{hh}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                          '-preset', 'medium', '-crf', '19', '-bf', '0', '-pix_fmt', 'yuv420p', '-video_track_timescale', '15360', str(tmp)], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write((got[n] if n in got else _scene.frame(at(n))).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f'ffmpeg failed on {tmp}')
    tmp.rename(out)
    return out, 'drawn'


def sound(dance, t0, t1, speed):
    """the piece t0..t1 of the sound, silence before its start, slowed with the pitch kept -> work/*.wav (not yet late)"""
    dance.work.mkdir(exist_ok=True)
    cut = dance.work / f'sound {t0:.3f}-{t1:.3f}.wav'
    lead = max(0.0, -t0)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(t0, 0):.4f}', '-t', f'{t1 - max(t0, 0):.4f}', '-i', str(dance.sound),
                    '-af', f'adelay={lead * 1000:.0f}:all=1,apad', '-t', f'{t1 - t0:.4f}', '-ar', '48000', str(cut)], check=True)
    if speed == 1:
        return cut
    slow = cut.with_name(f'{cut.stem} {speed:g}.wav')
    subprocess.run(['rubberband', '-q', '-3', '-t', str(1 / speed), str(cut), str(slow)], check=True)
    return slow


def render(cls, args, dance, name, out, t0, t1, speed=1.0, fresh=False):
    """cls(*args) is the Scene; name = its chunk folder in work/"""
    cache = dance.work / 'chunks' / name
    cache.mkdir(parents=True, exist_ok=True)
    n0, n = first_frame(t0, speed), int(round((t1 - t0) / speed * FPS))
    e = sorted({n0, n0 + n, *range((n0 // CHUNK + 1) * CHUNK, n0 + n, CHUNK)})
    with cf.ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 4) - 2)), initializer=_init, initargs=(cls, args)) as ex:
        done = list(ex.map(_chunk, [(a, b, speed, str(cache), fresh) for a, b in zip(e, e[1:])]))
    lst = cache / f'list {out.stem}.txt'
    lst.write_text(''.join(f"file '{q.name}'\n" for q, _ in done))
    wav = sound(dance, t0, t1, speed)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-i', str(wav), '-map', '0:v', '-map', '1:a',
                    '-af', f'adelay={round(late(dance, speed) * 48000)}S:all=1,apad', '-t', f'{n / FPS:.4f}', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-metadata', f'title={out.stem}', *mp4out.FRAG, str(out)], check=True)
    mp4out.finalize(str(out))
    c = collections.Counter(h for _, h in done)
    print(f'wrote {out.name}: {n} frames, chunks drawn {c["drawn"]}, kept {c["kept"]}; sound {1000 * late(dance, speed):.0f} ms after the picture')


def name(dance, what, bars, speed):
    return dance.dir / f"{what}, {dance.title}{f', bars {bars}' if bars else ''}{'' if speed == 1 else f', {speed:.0%} speed'}.mp4"


def stills(scene, times, out):
    from PIL import Image
    ims = [scene.frame(float(t)) for t in times]
    Image.fromarray(np.hstack(ims) if scene.size[1] > scene.size[0] else np.vstack(ims)).save(out)
    print('wrote', out)
