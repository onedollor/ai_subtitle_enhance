# bdwqj — 《编到我弃剧》MV 卡拉OK字幕案例

- `lyrics.txt`：原词真源（52 行，含 [Intro] 等段落标记；align 脚本自动跳过）。
- `asr_words_master_v1.json`：faster-whisper large-v3 逐字时间（全曲 + 10.8–18.0s 局部重跑合并；`initial_prompt` 纠正「啦啦啦/挨了」）。
- `bdwqj_lines_v1.json`：拼音 DP 对齐后的逐字毫秒 JSON（52 行 / 756 字）。
- 构建：`python tools/build_hook_bdwqj.py examples/bdwqj/bdwqj_lines_v1.json build/bdwqj_full.hook --no-pinyin`
- 风格：玫瑰金/腮粉/象牙白，花瓣粒子 + 扫金 + 外发光；无拼音副行。
- 对齐例外：第 3 行「挨了十刀一板斧…」实际起唱 14200ms（分镜写 14300ms）；12.86–13.76s 为「啦啦啦」人声哼唱，不进歌词。
