# lzzz《梁子坐镇》字幕案例

- `lyrics.txt`：原始歌词（GBK，来源 `assets/sound/梁子坐镇.txt`），**文本真源**。
- `lyrics_words_master_v1.json`：faster-whisper medium 母带逐字时间（582 词）。
- `storyboard.json`：18 镜分镜（仅供画面/镜头信息；其 lyric 字段是简写/改写，不作为字幕文本）。
- `lzzz_lines_v5.json`：最终逐字字幕（49 行 / 658 字）。
- `lzzz_lines_v3.json`：旧分镜版字幕（56 行；保留对照）。
- `lzzz_lines_v4.json`：原词版中间稿（含“一二一四”，保留对照）。
- `lyric_corrections_v2.json` / `lyric_corrections_v3.json`：尾句修正与最终规则记录。
- `sample6.py`：早期 shot6 样张脚本（旧分镜歌词）；仅作 kara-templater 样式示例，最终歌词以 v5 为准。

复现：

```bash
python tools/align_lyrics.py --lyrics-txt examples/lzzz/lyrics.txt \
  --asr-words examples/lzzz/lyrics_words_master_v1.json \
  --fix '梁文峰=>梁文锋' --fix '一二一四=>1214' \
  --out examples/lzzz/lzzz_lines_v5.json
```
