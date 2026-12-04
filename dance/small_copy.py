#!/usr/bin/env python3
"""A copy of a video under a size limit, for a chat app that has one.   python3 dance/small_copy.py VIDEO [MB=20]   -> "VIDEO, small.mp4"
Two-pass x264 to 94 % of the limit (1 MB = 1,000,000 bytes), 1280 px on the long side, 30 fps, AAC 96k.  The sound's delay comes along."""
import pathlib, subprocess, sys, tempfile
import late_audio


def small(video, mb=20.0):
    video = pathlib.Path(video)
    out, d = video.with_name(video.stem + ', small.mp4'), late_audio.duration(video)
    rate = int(min(2500, mb * 8000 * .94 / d - 100))
    if rate < 150:
        raise SystemExit(f'{mb:g} MB is too little for {d:.0f} s: {rate} kbit/s for the picture')
    v = ['-vf', "scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)':flags=lanczos,fps=30", '-c:v', 'libx264', '-preset', 'slower', '-tune', 'animation', '-b:v', f'{rate}k', '-pix_fmt', 'yuv420p']
    ff = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(video)]
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([*ff, *v, '-pass', '1', '-passlogfile', f'{t}/p', '-an', '-f', 'null', '/dev/null'], check=True)
        subprocess.run([*ff, *v, '-pass', '2', '-passlogfile', f'{t}/p', '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', str(out)], check=True)
    n = out.stat().st_size
    print(f'{out.name}: {n / 1e6:.1f} MB, limit {mb:g}')
    return n < mb * 1e6


if __name__ == '__main__':
    sys.exit(not small(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 20.0))
