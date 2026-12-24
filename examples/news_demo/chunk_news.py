#!/usr/bin/env python3
"""Print / export subtitle cues for every segment from aligned lines JSON."""
from __future__ import annotations
import argparse, glob, json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from news_chunker import chunk_chars


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lines-dir', required=True)
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    allc = [] ; per = {}
    for p in sorted(glob.glob(os.path.join(a.lines_dir, 'seg*.json'))):
        sid = os.path.basename(p)[:-5]
        lines = json.load(open(p, encoding='utf-8'))
        cues = []
        for ln in lines:
            cues.extend(chunk_chars(ln['chars']))
        allc.extend(cues); per[sid] = cues
        print(sid, '|', ' / '.join(c['text'] for c in cues))
    durs = [c['end']-c['start'] for c in allc]; lens = [len(c['text']) for c in allc]
    print('--- segs', len(per), 'cues', len(allc),
          'chars avg %.1f max %d; dur avg %.2fs min %.2f max %.2f' % (
              statistics.mean(lens), max(lens), statistics.mean(durs), min(durs), max(durs)))
    if a.out:
        json.dump({sid: [{'text': c['text'], 'start': round(c['start'], 3), 'end': round(c['end'], 3)} for c in cs]
                   for sid, cs in per.items()},
                  open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('WROTE', a.out)


if __name__ == '__main__':
    main()
