#!/usr/bin/env python3
from __future__ import annotations
import sys, json
from pathlib import Path
from kara_templater import (
    Color, Document, Glow, Gradient, LyricSegment, LyricSource, LyricUnit,
    ParticlePreset, Rect, Scanline, ScalePulse, Scene, SecondaryOutline,
    Track, TransitionPreset, WipeHighlight, TextDraw, Brush, fade_in_out, Vec2,
)
from pypinyin import lazy_pinyin, Style

# shot 6 lyrics, timings from ASR word times (per-char approximated)
LINES = [
    ("梁神梁神梁祖登场", [(0,38.24,38.84),(1,38.84,39.20),(2,39.20,39.62),(3,39.62,40.22),(4,40.22,40.48),(5,40.48,40.72),(6,40.72,41.04),(7,41.04,41.38)]),
    ("大飞鱼把性价比写在脸上", [(0,41.38,41.94),(1,41.94,42.28),(2,42.28,42.58),(3,42.58,42.80),(4,42.80,43.34),(5,43.34,43.72),(6,43.72,43.92),(7,43.92,44.22),(8,44.22,44.48),(9,44.48,44.82),(10,44.82,45.72)]),
    ("1214今天最能打", [(0,45.72,46.44),(1,46.44,46.86),(2,46.86,47.32),(3,47.32,47.68),(4,47.68,48.00),(5,48.00,48.30),(6,48.30,48.60),(7,48.60,48.90),(8,48.90,49.22)]),
    ("让AI的门票别贵得像张机票啊", [(0,49.22,49.58),(1,49.58,49.90),(2,49.90,50.06),(3,50.06,50.36),(4,50.36,50.58),(5,50.58,50.72),(6,50.72,51.00),(7,51.00,51.26),(8,51.26,51.54),(9,51.54,51.70),(10,51.70,51.96),(11,51.96,52.24),(12,52.24,52.58),(13,52.58,52.80)]),
]
OFFSET = float(sys.argv[2]) if len(sys.argv)>2 else 0.0
DIGIT = {"0":"ling","1":"yi","2":"er","3":"san","4":"si","5":"wu","6":"liu","7":"qi","8":"ba","9":"jiu"}
def pinyin(text):
    out=[]
    for ch in text:
        if ch.isdigit(): out.append(DIGIT[ch])
        elif ch.isascii() and ch.isalpha(): out.append(ch.lower())
        else:
            p=lazy_pinyin(ch, style=Style.NORMAL)
            out.append(p[0] if p else ch)
    return " ".join(out).upper()

def build():
    src=[]; py_src=[]
    for li,(text,timing) in enumerate(LINES):
        timing=list(timing)
        timing=[(i, a-OFFSET, b-OFFSET) for i,a,b in timing]
        if li>0: timing[0]=(timing[0][0], timing[0][1]+0.06, timing[0][2])
        if li<len(LINES)-1: timing[-1]=(timing[-1][0], timing[-1][1], timing[-1][2]-0.06)
        units=tuple(LyricUnit(i,i+1,(LyricSegment(t0,t1),)) for i,t0,t1 in timing)
        t0=timing[0][1]; t1=timing[-1][2]
        src.append(LyricSource("s6-%d"%li, t0, t1, text, units))
        py_src.append(LyricSource("s6-py-%d"%li, t0, t1, pinyin(text), (LyricUnit(0,len(pinyin(text)),(LyricSegment(t0,t1),)),)))
    doc=Document.from_lyrics(src, width=1920, height=1088)
    pdoc=Document.from_lyrics(py_src, width=1920, height=1088)
    scene=Scene(width=1920, height=1088, fps=24)
    lead=Track(source=doc, id="lead", font="Noto Serif CJK SC", size=102.0, bold=True,
        rows=1, anchor="center", align="center", region=Rect(90.0, 815.0, 1740.0, 190.0),
        preview=0.0, tail=0.0,
        border=5.5, outline_color=Color.hex("#07152F"),
        color=Color.hex("#EDF4FF").with_alpha(232),
        shadow=Vec2(0.0, 4.0), shadow_color=Color.hex("#020814").with_alpha(210),
        secondary_outline=SecondaryOutline(width=3.0, color=Color.hex("#3F7FC9")),
        highlight=WipeHighlight(color=Color.hex("#FFD45C"), feather=16.0, angle=8.0,
            pulse=ScalePulse(peak=1.085, peak_at=0.35),
            scanline=Scanline(color=Color.hex("#FFF8DC"), width=12.0, softness=20.0, strength=0.9)),
        after_gradient=Gradient(stops=((0.0,Color.hex("#FFF7CC")),(0.45,Color.hex("#FFD45A")),(0.72,Color.hex("#E8A22B")),(1.0,Color.hex("#FFE9A8"))), axis="horizontal"),
        after_glow=Glow(color=Color.hex("#FFB52E"), border=5.0, blur=15.0, opacity=0.82),
        transitions=TransitionPreset(enter="rise", exit="fade", enter_duration=0.35, exit_duration=0.35, stagger=0.35),
        particles=ParticlePreset(kind="twinkle", size=0.30, rate=18.0, seed=2026, colors=(Color.hex("#FFEAA8"),Color.hex("#FFD280"),Color.hex("#88E4FF"),Color.hex("#FFFDF0"))),
        bpm=127.6,
    )
    scene.add(lead)
    pyline=Track(source=pdoc, id="pinyin", font="Smiley Sans", size=38.0, bold=False,
        rows=1, anchor="center", align="center", region=Rect(100.0, 735.0, 1720.0, 70.0),
        preview=0.0, tail=0.0, border=3.0, outline_color=Color.hex("#07152F"),
        color=Color.hex("#BFE8FF").with_alpha(225),
        secondary_outline=SecondaryOutline(width=2.0, color=Color.hex("#2B5E9E")),
        transitions=TransitionPreset(enter="char_fade", exit="fade", enter_duration=0.28, exit_duration=0.28),
    )
    scene.add(pyline)
    return scene

if __name__=="__main__":
    out=Path(sys.argv[1] if len(sys.argv)>1 else "qa/subtitle/sample6.hook")
    build().export(out)
    print("WROTE", out)
