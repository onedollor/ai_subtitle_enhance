#!/usr/bin/env python3
"""Transcribe news segment audio with faster-whisper (word timestamps) and build words JSON.

Run with the CUDA python env (has faster-whisper + numpy):
  ~/cuda-env/bin/python align_segments.py --branch /home/lin/workspace/yu_le/20261221_yl --out data/align

Then run tools/align_lyrics.py (kara venv, has pypinyin) on each *_l0.txt + *_l0_words.json:
  ~/.venvs/kara/bin/python ../../tools/align_lyrics.py --lyrics-txt ... --asr-words ... --out ...
"""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time
os.environ.setdefault('LD_LIBRARY_PATH', os.path.expanduser('~/cuda-env/lib/python3.12/site-packages/nvidia/cublas/lib:') + os.environ.get('LD_LIBRARY_PATH', ''))
import numpy as np
from faster_whisper import WhisperModel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--branch', required=True)
    ap.add_argument('--out', default='data/align')
    ap.add_argument('--model', default='large-v3')
    ap.add_argument('--threads', type=int, default=10)
    a = ap.parse_args()
    B = a.branch; OUT = a.out
    os.makedirs(OUT, exist_ok=True)
    segs = json.load(open(B + '/script/segments.json'))['segments']
    t0 = time.time()
    model = WhisperModel(a.model, device='cpu', compute_type='int8', cpu_threads=a.threads)
    print('model loaded %.1fs' % (time.time()-t0), flush=True)
    for s in segs:
        sid = s['id']; dls = s.get('dialogue', [])
        for li, dl in enumerate(dls):
            wav = B + '/audio/' + (sid + '_v2_l%d.wav' % li if len(dls) > 1 else sid + '_v2.wav')
            if not os.path.exists(wav):
                wav = B + '/audio/' + sid + '_v2.wav'
            w16 = OUT + '/' + sid + '.f32'
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '16000', '-f', 'f32le', w16], check=True)
            audio = np.fromfile(w16, dtype=np.float32)
            segs_, info = model.transcribe(audio, language='zh', beam_size=5, word_timestamps=True, vad_filter=False)
            ws = []
            for x in segs_:
                for w in (x.words or []):
                    ws.append({'word': w.word, 'start_ms': int(round(w.start*1000)), 'end_ms': int(round(w.end*1000))})
            json.dump(ws, open(OUT + '/%s_l%d_words.json' % (sid, li), 'w'), ensure_ascii=False)
            open(OUT + '/%s_l%d.txt' % (sid, li), 'w', encoding='utf-8').write(dl['text'] + '\n')
            print(sid, 'l%d' % li, 'words', len(ws), flush=True)
    print('ALL_DONE %.1fs' % (time.time()-t0), flush=True)


if __name__ == '__main__':
    main()
