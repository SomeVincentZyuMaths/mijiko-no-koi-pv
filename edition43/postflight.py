"""Read the actual delivered MP4s; do not render, write files or access the network."""
import math
import os
import subprocess

import numpy as np
from PIL import Image


def pcm(path, sample_rate):
    data = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-map', '0:a:0',
        '-ar', str(sample_rate), '-ac', '1', '-f', 'f32le', 'pipe:1',
    ])
    return np.frombuffer(data, dtype='<f4')


def check_release(out, full, board, samples):
    from film import base  # Same timebase and FFmpeg seek helpers as the renderer.
    audio, fps = base.AUDIO, base.FPS
    probe, verify, still = base.probe, base.verify, base.still
    master = out / full
    with Image.open(out / board) as im:
        assert im.format == 'JPEG' and im.size == (1632, 2084), 'Unexpected comparison sheet'
        im.verify()
    end = float(probe(audio)['format']['duration'])
    for name, start, seconds in [(full, 0, None), *samples]:
        p = out / name
        frames = math.ceil(end*fps) if seconds is None else round(seconds*fps)
        verify(p, frames, seconds or end)
        v, a = probe(p)['streams']
        assert (v['codec_name'], v['pix_fmt'], v['color_space']) == ('h264', 'yuv420p', 'bt709')
        assert (a['codec_name'], int(a['sample_rate']), a['channels']) == ('aac', 48000, 2)
        subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-i', str(p),
                        '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', os.devnull], check=True)

    sr = 12000
    original, release = pcm(audio, sr), pcm(master, sr)
    def cut(wav, t, duration):
        i = round(t*sr)
        return wav[i:i+round(duration*sr)]
    def correlate(a, b, where):
        c = float(np.corrcoef(a, b)[0, 1])
        assert c > .975, f'{where}: audio does not line up ({c:.4f})'

    for t in (.12, 15., 84.6, 91., 106.2, 211.2, 234.):
        correlate(cut(original,t,2.2), cut(release,t,2.2), f'{full} at {t}s')
    assert np.max(np.abs(release[246*sr:])) < .0001, 'Ending silence was changed'

    # Compare each independently encoded excerpt with the same instant in the full film.
    # Check both the writing area and the set; do not require byte-identical lossy encodes.
    marks = {0: (.25, 10., 15., 23.), 77: (8.2, 8.92, 9.72, 16.5, 29.57)}
    for name, start, seconds in samples:
        path = out / name
        clip = pcm(path, sr)
        correlate(cut(clip,.5,seconds-1), cut(release,start+.5,seconds-1), name)
        for t in marks[start]:
            # Seek a quarter-frame before the wanted PTS to avoid float rounding up to the next frame.
            when = (round(t*fps)-.25)/fps
            a = np.asarray(still(path,when,640), dtype='f4')
            b = np.asarray(still(master,start+when,640), dtype='f4')
            delta = np.abs(a-b)
            assert max(delta.mean(), delta[50:320, 30:310].mean()) < 2.5, f'{name} at {t}s differs from full cut'
    print('3 MP4s decoded; 9 picture matches; audio alignment, ending silence and comparison JPEG: OK', flush=True)
