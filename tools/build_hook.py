#!/usr/bin/env python3
from __future__ import annotations
import json, sys
from pathlib import Path
from kara_templater import (
    Color, Document, Glow, Gradient, LyricSegment, LyricSource, LyricUnit,
    ParticlePreset, Rect, Scanline, ScalePulse, Scene, SecondaryOutline,
    Track, TransitionPreset, WipeHighlight, Vec2,
)
ROOT=Path("/home/lin/workspace/mv/lzzz")
DIGIT={"0":"ling","1":"yi","2":"er","3":"san","4":"si","5":"wu","6":"liu","7":"qi","8":"ba","9":"jiu"}
def py_token(ch):
    if ch.isdigit(): return DIGIT[ch]
    if ch.isascii() and ch.isalpha(): return ch.lower()
    from pypinyin import lazy_pinyin, Style
    p=lazy_pinyin(ch, style=Style.NORMAL, errors="ignore")
    return p[0] if p else ch
def pinyin(text):
    return " ".join(py_token(c) for c in text).upper()

PUNCT_END=set('，。、！？：；—…”’）)》」』】"')

def load_lines(path):
    lines=json.load(open(path,encoding="utf-8"))
    for ln in lines:
        for c in ln["chars"]:
            if c["end_ms"]<=c["start_ms"]: c["end_ms"]=c["start_ms"]+30
    # Keep audio-aligned starts. Enforce 40ms display gap by trimming the previous
    # line's tail; if the previous line ends in punctuation (e.g. ——), shift the
    # next line once. Never propagate a cumulative shift.
    for i in range(len(lines)-1):
        a=lines[i]; b=lines[i+1]; ch=a["chars"]
        if ch[-1]["end_ms"]+60 > b["chars"][0]["start_ms"]:
            if ch[-1]["ch"] in PUNCT_END:
                delta=ch[-1]["end_ms"]+60-b["chars"][0]["start_ms"]
                for c in b["chars"]: c["start_ms"]+=delta; c["end_ms"]+=delta
            else:
                limit=b["chars"][0]["start_ms"]-60
                ch[-1]["end_ms"]=max(ch[-1]["start_ms"]+10, min(ch[-1]["end_ms"], limit))
        a["start_ms"]=ch[0]["start_ms"]; a["end_ms"]=ch[-1]["end_ms"]
    for ln in lines:
        ch=ln["chars"]; ln["start_ms"]=ch[0]["start_ms"]; ln["end_ms"]=ch[-1]["end_ms"]
    return lines

def build(lines_path, out_path, size=88.0, py_size=32.0):
    lines=load_lines(lines_path)
    src=[]; py_src=[]
    for i,ln in enumerate(lines):
        t0=ln["start_ms"]/1000.0; t1=ln["end_ms"]/1000.0
        chars=ln["chars"]; u=[]; k=0
        while k < len(chars):
            if chars[k]["ch"]=="—" and k+1 < len(chars) and chars[k+1]["ch"]=="—":
                u.append(LyricUnit(k,k+2,(LyricSegment(chars[k]["start_ms"]/1000.0,chars[k+1]["end_ms"]/1000.0),))); k+=2
            elif chars[k]["ch"].isascii() and chars[k]["ch"].isalnum():
                # latin/digit runs are one shaped cluster: keep them whole
                j=k
                while j < len(chars) and chars[j]["ch"].isascii() and chars[j]["ch"].isalnum(): j+=1
                u.append(LyricUnit(k,j,(LyricSegment(chars[k]["start_ms"]/1000.0,chars[j-1]["end_ms"]/1000.0),))); k=j
            else:
                c=chars[k]; u.append(LyricUnit(k,k+1,(LyricSegment(c["start_ms"]/1000.0,c["end_ms"]/1000.0),))); k+=1
        units=tuple(u)
        src.append(LyricSource("line-%02d"%i, t0, t1, ln["text"], units))
        pt=pinyin(ln["text"])
        py_src.append(LyricSource("py-%02d"%i, t0, t1, pt, (LyricUnit(0,len(pt),(LyricSegment(t0,t1),)),)))
    doc=Document.from_lyrics(src, width=1920, height=1088)
    pdoc=Document.from_lyrics(py_src, width=1920, height=1088)
    scene=Scene(width=1920, height=1088, fps=24)
    lead=Track(source=doc, id="lead", font="Noto Serif CJK SC", size=size, bold=True,
        rows=1, anchor="center", align="center", region=Rect(60.0, 815.0, 1800.0, 190.0),
        preview=0.0, tail=0.0,
        border=5.0, outline_color=Color.hex("#07152F"),
        color=Color.hex("#F0F5FF").with_alpha(235),
        shadow=Vec2(0.0, 4.0), shadow_color=Color.hex("#020814").with_alpha(215),
        secondary_outline=SecondaryOutline(width=3.0, color=Color.hex("#3F7FC9")),
        highlight=WipeHighlight(color=Color.hex("#FFD45C"), feather=14.0, angle=8.0,
            pulse=ScalePulse(peak=1.07, peak_at=0.35),
            scanline=Scanline(color=Color.hex("#FFF8DC"), width=11.0, softness=19.0, strength=0.9)),
        after_gradient=Gradient(stops=((0.0,Color.hex("#FFF7CC")),(0.42,Color.hex("#FFD45A")),(0.72,Color.hex("#E8A22B")),(1.0,Color.hex("#FFE9A8"))), axis="horizontal"),
        after_glow=Glow(color=Color.hex("#FFB52E"), border=5.0, blur=15.0, opacity=0.82),
        transitions=TransitionPreset(enter="rise", exit="fade", enter_duration=0.30, exit_duration=0.28, stagger=0.35),
        particles=ParticlePreset(kind="twinkle", size=0.28, rate=16.0, seed=2026, colors=(Color.hex("#FFEAA8"),Color.hex("#FFD280"),Color.hex("#88E4FF"),Color.hex("#FFFDF0"))),
        bpm=127.6,
    )
    scene.add(lead)
    pyline=Track(source=pdoc, id="pinyin", font="Smiley Sans", size=py_size, bold=False,
        rows=1, anchor="center", align="center", region=Rect(90.0, 744.0, 1740.0, 64.0),
        preview=0.0, tail=0.0, border=2.8, outline_color=Color.hex("#07152F"),
        color=Color.hex("#BFE8FF").with_alpha(228),
        secondary_outline=SecondaryOutline(width=2.0, color=Color.hex("#2B5E9E")),
        transitions=TransitionPreset(enter="char_fade", exit="fade", enter_duration=0.24, exit_duration=0.24),
    )
    scene.add(pyline)
    scene.export(out_path)
    print("WROTE",out_path,"lines",len(lines))
if __name__=="__main__":
    build(sys.argv[1] if len(sys.argv)>1 else str(ROOT/"qa/subtitle/lzzz_lines_v1.json"),
          sys.argv[2] if len(sys.argv)>2 else str(ROOT/"qa/subtitle/lzzz_full_v1.hook"))