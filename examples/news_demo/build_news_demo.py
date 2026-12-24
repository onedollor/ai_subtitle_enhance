#!/usr/bin/env python3
"""News subtitle PoC: aligned per-char timings -> single-line cues -> kara-templater news-style hook.

Usage:
  ~/.venvs/kara/bin/python build_news_demo.py --lines data/seg01_lines.json --out /tmp/seg01.hook --spk female
  ~/.venvs/kara/bin/python build_news_demo.py --lines data/seg02_lines.json --out /tmp/seg02_kw.hook --spk male --kw 黄景瑜,沈腾,李宛妲,胡先煦
"""
from __future__ import annotations
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from news_chunker import chunk_chars
from kara_templater import (
    Color, Document, DrawGradient, LyricEffect, LyricSegment, LyricSource, LyricSpan, LyricUnit,
    PathDraw, Rect, Scene, Track, TransitionPreset, Vec2, VectorPath, Brush, WipeHighlight,
)

SPK_COLOR = {'female': '#FF8FA8', 'male': '#4DA3FF'}
SZ = 54.0
CY = 904.0
BAND_H = 116.0


def est_width(text: str, size: float) -> float:
    return sum(size * (0.58 if ch.isascii() else 1.0) for ch in text)


def rounded_rect(w: float, h: float, r: float, n: int = 8) -> VectorPath:
    pts = []
    cs = [(w/2-r, -h/2+r, -90), (w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180)]
    for cx, cy, a0 in cs:
        for k in range(n+1):
            a = math.radians(a0 + 90.0*k/n)
            pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return VectorPath.polygon(pts, closed=True)


def enforce_gaps(cues: list[dict], gap: float = 0.12) -> list[dict]:
    """Enforce a display gap between adjacent cues at char-time level (kara needs transition room)."""
    for i in range(len(cues)-1):
        a, b = cues[i], cues[i+1]
        if a['chars'][-1]['end_ms']/1000.0 + gap > b['chars'][0]['start_ms']/1000.0:
            ne = max(a['chars'][-1]['start_ms'] + 40, b['chars'][0]['start_ms'] - int(gap*1000))
            a['chars'][-1]['end_ms'] = ne
        a['end'] = a['chars'][-1]['end_ms']/1000.0
        b['start'] = b['chars'][0]['start_ms']/1000.0
    for c in cues:
        c['start'] = c['chars'][0]['start_ms']/1000.0
        c['end'] = c['chars'][-1]['end_ms']/1000.0
    return cues


def build(lines_path: str, out_path: str, spk: str = 'female', kw: list[str] | None = None) -> None:
    lines = json.load(open(lines_path, encoding='utf-8'))
    cues: list[dict] = []
    for ln in lines:
        cues.extend(chunk_chars(ln['chars']))
    cues = enforce_gaps(cues)
    keyword_mode = bool(kw)

    src = []
    for i, c in enumerate(cues):
        utext = c['text']; chars = c['chars']
        units = []; k = 0
        while k < len(utext):
            if utext[k] == '—' and k+1 < len(utext) and utext[k+1] == '—':
                tend = chars[min(k+1, len(chars)-1)]['end_ms']/1000.0
                t0 = chars[k]['start_ms']/1000.0
                units.append(LyricUnit(k, k+2, (LyricSegment(t0, tend),))); k += 2
            else:
                ch = chars[min(k, len(chars)-1)]
                units.append(LyricUnit(k, k+1, (LyricSegment(ch['start_ms']/1000.0, ch['end_ms']/1000.0),))); k += 1
        c['units'] = units
        src.append(LyricSource('cue-%02d' % i, c['start'], c['end'], utext, tuple(units)))

    effects = []
    if keyword_mode:
        for i, c in enumerate(cues):
            t = c['text']
            for k in kw:
                pos = t.find(k)
                if pos >= 0:
                    effects.append(LyricEffect(
                        span=LyricSpan(line='cue-%02d' % i, bounds=(pos, pos+len(k))),
                        clock='display', sung_fill=Color.hex('#FFD35E')))

    doc = Document.from_lyrics(src, width=1920, height=1088)
    scene = Scene(width=1920, height=1088, fps=24)
    accent = Color.hex(SPK_COLOR.get(spk, '#4DA3FF'))
    for c in cues:
        t0, t1 = c['start'], c['end']
        tw = est_width(c['text'], SZ)
        bw = max(680.0, min(1560.0, tw + 132.0))
        scene.add(PathDraw(rounded_rect(bw, BAND_H, 28.0), t0, t1, position=Vec2(960.0, CY),
            brush=Brush(color=Color.hex('#0A1D33').with_alpha(232),
                        outline_color=Color.hex('#7FB6FF').with_alpha(85), border=1.6,
                        shadow=Vec2(0.0, 5.0), shadow_color=Color.hex('#01060C').with_alpha(150)),
            gradient=DrawGradient(fill=((0.0, Color.hex('#0E2A47').with_alpha(238)),
                                        (0.55, Color.hex('#081B31').with_alpha(238)),
                                        (1.0, Color.hex('#051322').with_alpha(238))),
                                  axis='vertical')))
        scene.add(PathDraw(rounded_rect(10.0, 62.0, 5.0), t0, t1, position=Vec2(960.0 - bw/2 + 30.0, CY),
            brush=Brush(color=accent, shadow=Vec2(0.0, 2.0), shadow_color=accent.with_alpha(120))))

    lead = Track(source=doc, id='lead', font='Noto Sans CJK SC', size=SZ, bold=True,
        rows=1, anchor='center', align='center', region=Rect(360.0, 848.0, 1200.0, 112.0),
        preview=0.0, tail=0.0,
        border=1.6, outline_color=Color.hex('#04101C'),
        color=Color.hex('#E3EDFB' if keyword_mode else '#EAF2FF').with_alpha(245),
        effects=tuple(effects),
        shadow=Vec2(0.0, 2.5), shadow_color=Color.hex('#020A12').with_alpha(190),
        highlight=WipeHighlight(color=Color.hex('#FFFFFF' if keyword_mode else '#FFD35E'),
                                feather=10.0, angle=0.0),
        transitions=TransitionPreset(enter='fade', exit='fade', enter_duration=0.06, exit_duration=0.06),
    )
    scene.add(lead)
    scene.export(out_path)
    print('WROTE', out_path, 'mode', 'keyword' if keyword_mode else 'sweep', 'cues', len(cues))
    for c in cues:
        print('  %.2f-%.2f %s' % (c['start'], c['end'], c['text']))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--lines', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--spk', default='female', choices=['female', 'male'])
    ap.add_argument('--kw', default='', help='comma separated keywords; non-empty enables keyword-highlight mode')
    a = ap.parse_args()
    build(a.lines, a.out, a.spk, [k for k in a.kw.split(',') if k] or None)
