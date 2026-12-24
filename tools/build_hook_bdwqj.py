#!/usr/bin/env python3
"""bdwqj MV karaoke hook builder — 玫瑰金/腮粉/象牙白 palette, petal+twinkle particles, snappy rise/fade.
Usage: build_hook_bdwqj.py lines.json out.hook [--preset rose|peach] [--no-pinyin]"""
from __future__ import annotations
import argparse, json, sys
from kara_templater import (
    Color, Document, Glow, Gradient, LyricSegment, LyricSource, LyricUnit,
    ParticlePreset, Rect, Scanline, ScalePulse, Scene, SecondaryOutline,
    Track, TransitionPreset, WipeHighlight, Vec2,
)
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
    # audio-aligned starts; trim previous tail for gap; punctuation-ending lines shift next once (no cumulative drift)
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

def build(lines_path, out_path, size=88.0, py_size=34.0, pinyin_on=True, preset="rose"):
    lines=load_lines(lines_path)
    src=[]; py_src=[]
    for i,ln in enumerate(lines):
        t0=ln["start_ms"]/1000.0; t1=ln["end_ms"]/1000.0
        chars=ln["chars"]; u=[]; k=0
        while k < len(chars):
            if chars[k]["ch"]=="—" and k+1 < len(chars) and chars[k+1]["ch"]=="—":
                u.append(LyricUnit(k,k+2,(LyricSegment(chars[k]["start_ms"]/1000.0,chars[k+1]["end_ms"]/1000.0),))); k+=2
            elif chars[k]["ch"].isascii() and chars[k]["ch"].isalnum():
                j=k
                while j < len(chars) and chars[j]["ch"].isascii() and chars[j]["ch"].isalnum(): j+=1
                u.append(LyricUnit(k,j,(LyricSegment(chars[k]["start_ms"]/1000.0,chars[j-1]["end_ms"]/1000.0),))); k=j
            else:
                c=chars[k]; u.append(LyricUnit(k,k+1,(LyricSegment(c["start_ms"]/1000.0,c["end_ms"]/1000.0),))); k+=1
        src.append(LyricSource("line-%02d"%i, t0, t1, ln["text"], tuple(u)))
        pt=pinyin(ln["text"])
        py_src.append(LyricSource("py-%02d"%i, t0, t1, pt, (LyricUnit(0,len(pt),(LyricSegment(t0,t1),)),)))
    doc=Document.from_lyrics(src, width=1920, height=1088)
    scene=Scene(width=1920, height=1088, fps=24)
    # palette: 玫瑰金 / 腮粉 / 象牙白
    lead=Track(source=doc, id="lead", font="Noto Serif CJK SC", size=size, bold=True,
        rows=1, anchor="center", align="center", region=Rect(60.0, 812.0, 1800.0, 196.0),
        preview=0.0, tail=0.0,
        border=5.2, outline_color=Color.hex("#2B1020"),
        color=Color.hex("#FFF6EE").with_alpha(238),
        shadow=Vec2(0.0, 5.0), shadow_color=Color.hex("#14060F").with_alpha(220),
        secondary_outline=SecondaryOutline(width=2.8, color=Color.hex("#D68B62")),
        highlight=WipeHighlight(color=Color.hex("#FFD7A6"), feather=16.0, angle=8.0,
            pulse=ScalePulse(peak=1.11, peak_at=0.28),
            scanline=Scanline(color=Color.hex("#FFF9EF"), width=12.0, softness=20.0, strength=0.92),
            edge_duration=0.02),
        after_gradient=Gradient(stops=((0.0,Color.hex("#FFEAD2")),(0.30,Color.hex("#FFAECB")),(0.58,Color.hex("#FF6E9F")),(0.82,Color.hex("#FFA46F")),(1.0,Color.hex("#FFDFB2"))), axis="horizontal"),
        after_glow=Glow(color=Color.hex("#FF7FB2"), border=5.5, blur=17.0, opacity=0.88),
        transitions=TransitionPreset(enter="rise", exit="fade", enter_duration=0.26, exit_duration=0.24, stagger=0.24),
        particles=ParticlePreset(kind="petal", size=0.34, rate=24.0, seed=241224, colors=(Color.hex("#FFC7DB"),Color.hex("#FFE0B0"),Color.hex("#FF9BC2"),Color.hex("#FFF7EC"))),
        bpm=143.0,
    )
    scene.add(lead)
    if pinyin_on:
        pdoc=Document.from_lyrics(py_src, width=1920, height=1088)
        pyline=Track(source=pdoc, id="pinyin", font="LXGW WenKai", size=py_size, bold=False,
            rows=1, anchor="center", align="center", region=Rect(90.0, 738.0, 1740.0, 64.0),
            preview=0.0, tail=0.0, border=2.8, outline_color=Color.hex("#2B1020"),
            color=Color.hex("#FFD8B8").with_alpha(232),
            shadow=Vec2(0.0, 2.0), shadow_color=Color.hex("#14060F").with_alpha(180),
            secondary_outline=SecondaryOutline(width=1.8, color=Color.hex("#B4526B")),
            glow=Glow(color=Color.hex("#FFB9A0"), border=2.0, blur=6.0, opacity=0.45),
            transitions=TransitionPreset(enter="char_fade", exit="fade", enter_duration=0.22, exit_duration=0.22),
        )
        scene.add(pyline)
    scene.export(out_path)
    print("WROTE",out_path,"lines",len(lines),"chars",sum(len(l['text']) for l in lines))
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("lines"); ap.add_argument("out")
    ap.add_argument("--size",type=float,default=88.0); ap.add_argument("--pinyin-size",type=float,default=34.0)
    ap.add_argument("--no-pinyin",action="store_true"); ap.add_argument("--preset",default="rose")
    a=ap.parse_args()
    build(a.lines,a.out,size=a.size,py_size=a.pinyin_size,pinyin_on=not a.no_pinyin,preset=a.preset)
