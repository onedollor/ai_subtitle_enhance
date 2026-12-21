#!/usr/bin/env python3
"""Align authoritative lyric text (UTF-8 or GBK txt) to ASR word timings via pinyin DP.
Usage: align_lyrics.py --lyrics-txt LYRICS.txt --asr-words words.json --out lines.json
"""
from __future__ import annotations
import argparse, json, re, sys
from pypinyin import lazy_pinyin, Style
DIGIT={"0":"ling","1":"yi","2":"er","3":"san","4":"si","5":"wu","6":"liu","7":"qi","8":"ba","9":"jiu"}
PUNCT=set("，。、！？：；“”‘’（）()《》〈〉—…·,.!?:;\"'\n\r\t ")
def py_char(ch):
    if ch.isdigit(): return DIGIT[ch]
    if ch.isascii() and ch.isalpha(): return ch.lower()
    if ch.isascii(): return ""
    p=lazy_pinyin(ch, style=Style.NORMAL, errors="ignore")
    return p[0] if p else ""
def pydist(a,b):
    if a==b: return 0.0
    la,lb=len(a),len(b); dp=list(range(lb+1))
    for i in range(1,la+1):
        prev=dp[0]; dp[0]=i
        for j in range(1,lb+1):
            cur=dp[j]; dp[j]=min(dp[j]+1,dp[j-1]+1,prev+(a[i-1]!=b[j-1])); prev=cur
    d=dp[lb]
    return 0.22 if d==1 else (0.6 if d==2 else 1.0)
def align(story_chars, asr_chars):
    m,n=len(story_chars),len(asr_chars); INF=1e9
    dp=[[INF]*(n+1) for _ in range(m+1)]; bt=[[None]*(n+1) for _ in range(m+1)]; dp[0][0]=0
    for i in range(m+1):
        for j in range(n+1):
            if i==0 and j==0: continue
            best=INF; how=None
            if i>0 and j>0:
                c=dp[i-1][j-1]+pydist(story_chars[i-1],asr_chars[j-1][0])
                if c<best: best=c; how="diag"
            if i>0:
                c=dp[i-1][j]+0.85
                if c<best: best=c; how="up"
            if j>0:
                c=dp[i][j-1]+0.55
                if c<best: best=c; how="left"
            dp[i][j]=best; bt[i][j]=how
    i,j=m,n; match=[None]*m
    while i>0 or j>0:
        how=bt[i][j]
        if how=="diag": match[i-1]=j-1; i-=1; j-=1
        elif how=="up": i-=1
        else: j-=1
    return match
def read_lyrics(path):
    raw=open(path,"rb").read()
    for enc in ("utf-8-sig","gb18030","utf-8"):
        try: text=raw.decode(enc); break
        except UnicodeDecodeError: continue
    else: raise SystemExit("cannot decode lyrics")
    lines=[]
    for ln in text.splitlines():
        ln=ln.strip()
        if not ln or ln.startswith("["): continue
        if "——" in ln and ln.startswith("下回再见"):
            a,b=ln.split("——",1)
            lines.append(a.strip()); lines.append(b.strip()); continue
        lines.append(ln)
    return lines
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--lyrics-txt", required=True)
    ap.add_argument("--asr-words", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fix", action="append", default=[], help="old=>new text fix (repeatable)")
    args=ap.parse_args()
    lines=read_lyrics(args.lyrics_txt)
    for fx in args.fix:
        if "=>" not in fx: raise SystemExit("--fix must be old=>new")
        old,new=fx.split("=>",1)
        lines=[ln.replace(old,new) for ln in lines]
    words=json.load(open(args.asr_words,encoding="utf-8"))
    # asr chars
    asr=[]
    for w in words:
        cs=[c for c in w["word"] if c not in PUNCT]
        if not cs: continue
        t0,t1=w["start_ms"],w["end_ms"]; n=len(cs)
        for k,c in enumerate(cs): asr.append((py_char(c), t0+(t1-t0)*k/n, t0+(t1-t0)*(k+1)/n))
    # core chars
    core=[]; core_map=[]; line_cores=[]
    for li,ln in enumerate(lines):
        cs=[(k,c) for k,c in enumerate(ln) if c not in PUNCT]
        line_cores.append((len(core), len(core)+len(cs)))
        for k,c in cs: core.append(py_char(c)); core_map.append((li,k))
    match=align(core, asr)
    times=[None]*len(core)
    for i,j in enumerate(match):
        if j is not None and j<len(asr): times[i]=(asr[j][1],asr[j][2])
    # interpolate gaps
    i=0
    while i<len(core):
        if times[i] is not None: i+=1; continue
        a=i-1
        while a>=0 and times[a] is None: a-=1
        b=i
        while b<len(core) and times[b] is None: b+=1
        t_prev=times[a][1] if a>=0 else 0.0
        t_next=times[b][0] if b<len(core) else 218400.0
        n=b-a-1 if (a>=0 and b<len(core)) else (b-i if a<0 else i-a-1)
        for k in range(i,b):
            times[k]=(t_prev+(t_next-t_prev)*(k-i)/n, t_prev+(t_next-t_prev)*(k-i+1)/n)
        i=b
    # rebuild display chars with punctuation timings
    out=[]
    for li,ln in enumerate(lines):
        a,b=line_cores[li]
        # map display index -> core index
        cmap={}; ci=a
        for k,c in enumerate(ln):
            if c not in PUNCT: cmap[k]=ci; ci+=1
        chars=[]
        k=0
        while k < len(ln):
            c=ln[k]
            if k in cmap:
                t0,t1=times[cmap[k]]; chars.append({"ch":c,"start_ms":round(t0),"end_ms":round(t1)}); k+=1; continue
            pe=chars[-1]["end_ms"] if chars else 0
            # next core start in this line
            ne=None
            for kk in range(k+1,len(ln)):
                if kk in cmap: ne=round(times[cmap[kk]][0]); break
            if c=="—" and k+1<len(ln) and ln[k+1]=="—":
                run=0
                while k+run<len(ln) and ln[k+run]=="—": run+=1
                end=ne if (ne is not None and ne>pe) else pe+20
                if end<=pe: end=pe+20
                for r in range(run):
                    a0=pe+(end-pe)*r//run; a1=pe+(end-pe)*(r+1)//run
                    chars.append({"ch":"—","start_ms":a0,"end_ms":max(a0+10,a1)})
                k+=run; continue
            end=min(ne,pe+60) if (ne is not None and ne>pe) else pe+60
            chars.append({"ch":c,"start_ms":pe,"end_ms":max(pe+10,end)})
            k+=1
        out.append({"text":ln,"chars":chars,"start_ms":chars[0]["start_ms"],"end_ms":chars[-1]["end_ms"]})
    json.dump(out,open(args.out,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    for ln in out: print(ln["start_ms"],ln["end_ms"],ln["text"])
    print("LINES",len(out),"CHARS",sum(len(x["text"]) for x in out))
if __name__=="__main__": main()
