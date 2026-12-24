# News subtitle demo (yu_le 2026-12-21)

PoC: bring the kara-templater / align_lyrics toolchain from this repo to the daily AI news
(yu_le). It aligns authoritative dialogue text to ASR word timestamps, splits long sentences
into single-line cues, and burns a restrained broadcast-style subtitle band with
per-speaker accent bar, word-level sweep and optional keyword highlight.

Full research report: ../docs/news_subtitle_research.html

## Files

| Path | What |
|---|---|
| `news_chunker.py` | Quote-aware clause split + jieba POS-aware line breaking (max 14 chars/line) |
| `build_news_demo.py` | cues -> kara-templater Hook (band + accent bar + sweep/keyword highlight) |
| `render_news_demo.sh` | ffmpeg libplacebo burn + existing AI badge / item title / speaker nameplate drawtext |
| `align_segments.py` | faster-whisper large-v3 (CPU int8) word timestamps for every segment (cuda-env) |
| `chunk_news.py` | print / export cues for all aligned segments |
| `data/seg01_lines.json`, `data/seg02_lines.json` | aligned per-char timings (pinyin DP output) |
| `data/seg01_words.json`, `data/seg02_words.json` | raw ASR word timestamps |
| `data/alignment/` | all 12 segments: words, lyrics txt, aligned per-char JSON |
| `data/chunks_all.json` | 12 segments -> 63 cues (text / start / end) |
| `media/` | demo clips + frames (media is local only, not for git) |

## Reproduce (seg01 / seg02)

```bash
cd /home/lin/workspace/ai_subtitle_enhance/examples/news_demo

# 1) ASR word timestamps (cuda-env: faster-whisper)
~/cuda-env/bin/python align_segments.py \
  --branch /home/lin/workspace/yu_le/20261221_yl --out /tmp/news_align

# 2) pinyin DP alignment (kara venv: pypinyin)
for f in /tmp/news_align/seg*_l0.txt; do
  sid=$(basename "$f" _l0.txt)
  ~/.venvs/kara/bin/python ../../tools/align_lyrics.py \
    --lyrics-txt "$f" --asr-words /tmp/news_align/${sid}_l0_words.json \
    --out /tmp/news_align/lines/${sid}.json
done

# 3) build Hook (seg01 sweep style; seg02 keyword style)
~/.venvs/kara/bin/python build_news_demo.py \
  --lines data/seg01_lines.json --out /tmp/seg01.hook --spk female
~/.venvs/kara/bin/python build_news_demo.py \
  --lines data/seg02_lines.json --out /tmp/seg02_kw.hook --spk male \
  --kw '黄景瑜,沈腾,李宛妲,胡先煦'

# 4) burn (CPU lavapipe; GPU0 alternative: unset CPU=1 -> gpu-lock run --gpu 0)
CPU=1 bash render_news_demo.sh \
  /home/lin/workspace/yu_le/20261221_yl/renders/v2rep/seg02_v3.mp4 \
  /tmp/seg02_kw.hook media/seg02_kw_v1.mp4 \
  overlays/seg02_title.txt overlays/seg02_name.txt
```

Requirements: kara-templater 2.5.0, jieba, pypinyin (.`~/.venvs/kara`), faster-whisper +
numpy (`~/cuda-env`), ffmpeg with libplacebo + Vulkan (lavapipe ICD for CPU).
Fonts: Noto Sans CJK SC (bold), LXGW WenKai (overlays) — already installed.

## Results (2026-12-21 yu_le, 12 items)

| | Old (assemble.py SRT) | New (kara Hook) |
|---|---|---|
| Cues | 12 | 63 |
| Chars / cue | avg 51.3 (42-60) | avg 9.0 (2-14) |
| Cue duration | avg 10.09 s (8.24-12.48) | avg 1.78 s (0.84-3.04) |
| Timing | one static cue per dialogue line | per-char ASR + pinyin DP, word sweep |
| Speaker | same style | accent bar: male blue / female rose |
| Lower third | overlaps title / nameplate | band sits above title / nameplate |

ASR word timestamps for all 12 segments: 154 s (CPU, model load included).
CPU lavapipe burn: 67 s for a 10.8 s clip (~6.2x realtime); GPU0 burn to be measured.
