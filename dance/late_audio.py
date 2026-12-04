#!/usr/bin/env python3
"""Puts a finished video's sound a little later, so that the picture leads.  The picture is copied packet for packet.

    python3 dance/late_audio.py VIDEO WAV [--ms 50]

feet.py and floor.py already do this; this is for videos made by something else.  WAV is the sound the video was made from, on
time with the picture: the new sound is made from it and not from the video's own, so running this twice does not add up.
Silence goes in front and as much is cut off the end.  --ms: a 32nd note is 7500 / bpm ms (50 at 150 bpm), divided by the speed for
a slowed video.  The new file replaces the old one only when its picture packets are identical and the delay measures right."""
import argparse, os, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import mp4out

SR = 48000


def run(*a):
    return subprocess.run([str(q) for q in a], capture_output=True, check=True).stdout


def pcm(f, t=0.0, d=None, sr=SR):
    """mono sound of a file, decoded from its start (a seek can land off by a packet)"""
    cut = f'atrim={t}' + (f':{t + d}' if d else '') + ',asetpts=PTS-STARTPTS'
    return np.frombuffer(run('ffmpeg', '-v', 'error', '-i', f, '-map', '0:a', '-af', cut, '-ac', '1', '-ar', sr, '-f', 'f32le', '-'), np.float32)


def lag(a, b, sr=SR, most=.2):
    """how much later b is than a, ms"""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(b - b.mean(), n) * np.conj(np.fft.rfft(a - a.mean(), n)), n)
    k = int(most * sr)
    c = np.r_[c[-k:], c[:k]]
    return (int(c.argmax()) - k) / sr * 1000


def duration(f, kind='v'):
    return float(run('ffprobe', '-v', 'error', '-select_streams', kind, '-show_entries', 'stream=duration', '-of', 'csv=p=0', f).decode().split()[0].strip(','))


def lateness(video, wav):
    """the sound's delay in ms against the wav, at 15, 50 and 80 % of the video"""
    d = duration(video)
    return [lag(pcm(wav, d * q, 3), pcm(video, d * q, 3)) for q in (.15, .5, .8)]


def picture(f):
    return run('ffmpeg', '-v', 'error', '-i', f, '-map', '0:v', '-c', 'copy', '-f', 'framemd5', '-')


def delay(video, wav, ms):
    video = pathlib.Path(video)
    d, was, tmp = duration(video), lateness(video, wav), video.with_name('.' + video.stem + '.new.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-i', str(wav), '-map', '0:v', '-map', '1:a', '-map_metadata', '0', '-c:v', 'copy',
                    '-af', f'aresample={SR},adelay={round(ms * SR / 1000)}S:all=1,apad', '-t', f'{d:.4f}', '-c:a', 'aac', '-b:a', '192k', *mp4out.FRAG, str(tmp)], check=True)
    mp4out.finalize(str(tmp))
    now = lateness(tmp, wav)
    ok = picture(tmp) == picture(video) and max(abs(q - ms) for q in now) < 1 and abs(duration(tmp, 'a') - d) < .05
    if ok:
        os.replace(tmp, video)
    print('ok  ' if ok else 'BAD ', f'{video.name}: sound late by {np.round(was, 1).tolist()} -> {np.round(now, 1).tolist()} ms, wanted {ms:.1f}' + ('' if ok else f'; the old file is kept, the new one is {tmp.name}'))
    return ok


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('wav'); ap.add_argument('--ms', type=float, default=50)
    a = ap.parse_args()
    sys.exit(not delay(a.video, a.wav, a.ms))
