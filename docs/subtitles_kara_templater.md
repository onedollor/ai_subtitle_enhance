# kara-templater 高级字幕流水线（lzzz 验证版）

目标：用开源方案复刻「圣斗士 / 80–90 年代动画 OP」质感的歌词字幕（金属金渐变、深蓝粗描边、外发光、逐字扫金、拍点弹跳、星屑粒子、拼音副行）。不重渲画面，只在成片上叠加字幕。

## 依赖

- Python 3.12 + `kara-templater==2.5.0`（MIT，PyPI；wheel 内含 Rust 引擎 + WASM）。
- FFmpeg 需带 `libplacebo` 与 Vulkan（本机 `ffmpeg -filters | grep libplacebo` 有输出；`/usr/share/vulkan/icd.d/nvidia_icd.json` 存在）。
- Node 不需要；Aegisub/Lua 不需要。

```bash
/home/lin/cuda-env/bin/python -m venv ~/.venvs/kara
~/.venvs/kara/bin/pip install kara-templater==2.5.0 pypinyin
```

## 字体（SIL OFL 1.1）

`bash tools/google_fetch_open_fonts_v1.sh assets/fonts/open_zh` 会下载：

| 字体 | 许可 | 用途 |
|---|---|---|
| 得意黑 Smiley Sans v2.0.1 | SIL OFL 1.1 | 拼音副行 / 标题 |
| 霞鹜漫黑 LXGW Marker Gothic v1.016 | SIL OFL 1.1 | 动漫手写备选 |
| 齐伋体 QIJI Combo v0.0.4 | SIL OFL 1.1 | 古风字卡备选 |
| 马善政毛笔楷书 | SIL OFL 1.1 | 手写爆发句备选 |
| Noto Serif / Sans CJK SC Black | SIL OFL 1.1 | 主歌词 / 金属金标题（系统已装） |
| 霞鹜文楷 LXGW WenKai | SIL OFL 1.1 | 备选 |

未采用：ZCOOL 站酷系列（免费商用声明，但许可与 Google Fonts 收录有争议，不允许改字体/改名）；京华老宋体（免费商用但非开源、禁止修改）。公开成片建议在简介/片尾附字体署名。

字体文件不入仓（按 ai_mv 约定，素材不入仓）；安装到 fontconfig 后 kara-templater 可直接按 family 调用：

```bash
mkdir -p ~/.local/share/fonts/open_zh
cp assets/fonts/open_zh/smiley/SmileySans-Oblique.ttf ~/.local/share/fonts/open_zh/
cp assets/fonts/open_zh/lxgw_marker/LxgwMarkerGothic-v1.016/fonts/ttf/LXGWMarkerGothic-Regular.ttf ~/.local/share/fonts/open_zh/
fc-cache -f
```

## 全片字幕流水线

1. **歌词对齐**（`tools/google_subtitle_align_v1.py`）
   - 输入：`plan/google_storyboard.json` 的歌词 + `plan/lyrics_words_master_v1.json` 的 ASR 逐字时间（faster-whisper medium，CPU）。
   - 做法：以原始歌词 txt（`assets/sound/梁子坐镇.txt`，GBK）为文本真源，用拼音动态规划把每个字对齐到 ASR 逐字时间；ASR 错字/繁体/漏字用拼音距离容忍；未匹配字在前后匹配之间线性插值。
   - 输出：`examples/lzzz/lzzz_lines_v5.json`（49 行、658 字、逐字毫秒）。
   - 效果：字幕文本按原词；时间跟实际音频走。重点：“梁叔还没更新？群里先别慌” 30.54–33.92 s；“版本号一跳，评论区立刻改口喊——” 33.92–38.26 s；“封锁像绕口令…” 71.14–75.36 s；“下回再见” 205.06–206.62 s 与“先别急着喊小难梁” 207.18–210.32 s 保持两条独立字幕。
   - 行切分：按原词一行一条；单行 ≤18 字；相邻行留 80 ms 显示间隙；保留原词标点。
2. **生成 Hook**（`tools/google_subtitle_build_v1.py`）
   - 主歌词：`Noto Serif CJK SC` Black，88 px，金色横向渐变（#FFF7CC→#FFD45A→#E8A22B→#FFE9A8），深蓝 `#07152F` 5 px 描边 + 冰蓝 `#3F7FC9` 3 px 第二描边 + 金色外发光，`WipeHighlight(feather=14, angle=8, pulse=ScalePulse(1.07), scanline)`，星屑粒子 `twinkle`，入场 rise / 退场 fade，bpm 127.6。
   - 拼音副行：`Smiley Sans` 32 px，冰蓝 `#BFE8FF`，位于主歌词上方（y≈744–808），`char_fade` 入场。
   - 输出：`qa/subtitle/lzzz_full_v1.hook`（约 40 MB）。
3. **烧录**（`tools/google_subtitle_render_v1.sh`）
   - 必须从时间轴 0 开始整片渲染：`-ss` 放在输入前会让 libplacebo 看到的时间轴归零，Hook 的绝对时间会失效。
   - 命令核心：
     ```bash
     gpu-lock run --gpu 0 --force -- ffmpeg -y -v error \
       -init_hw_device vulkan=vk -filter_hw_device vk -i out/lzzz_mv_v5.mp4 \
       -vf 'fps=24,format=rgba,hwupload,libplacebo=custom_shader_path=qa/subtitle/lzzz_full_v1.hook:format=rgba,hwdownload,format=rgba,format=yuv420p' \
       -map 0:v:0 -map 0:a:0 -c:v libx264 -crf 16 -preset medium -c:a copy -movflags +faststart \
       out/lzzz_mv_v6_sub_v1.mp4
     ```
   - 15 秒样张：从整片渲染剪 37.583–52.583 s（shot6 副歌），不要用带 `-ss` 的 Hook 渲染。
   - 注意：gpu0 有 gnome-remote-desktop 常驻，`gpu-lock --any` 会报 busy；本机按既有约定用 `--gpu 0 --force`，不碰 strata/GPU1/2。

## 验证记录

- 样张 `qa/subtitle/sample6_v3.mp4`：VLM 检查字幕清晰、拼音/中文齐全、无重影错字；整体 PASS。
- 全片 `out/lzzz_mv_v6_sub_v1.mp4`：1920×1088、24 fps、5243 帧、218.46 s，母带音轨；15 个时间点拼图 VLM PASS。
- 逐字扫金：同一句 4 帧 + 逐帧金色像素计数。1.6s→3.2s 金色像素 4301→20682，白色 25787→14425，确认由左向右推进；VLM 单帧对渐变判断不稳定，以像素统计为准。
- 已知瑕疵/边界：
  - 字体渲染为 2D 金属渐变 + 发光 + 粒子，不是真 3D 金甲纹理；若要更强金属/浮雕，需在 kara-templater 里写自定义 WGSL paint。
  - ASR 逐字时间来自 medium 模型，少量字（尤其快句/连读）有 0.1–0.3 s 误差；未见字幕与口型逐字完全同步。
  - 字幕行与行之间无缝衔接，仅 0.04 s 显示间隙；极快句可能略感紧凑。
  - 尾句按 lin 2026-12-21 修正：原分镜 “先别急着喊小楠” 改为 “先别急着喊小难梁”，并与 “下回再见” 合并为一条 “下回再见——先别急着喊小难梁”。修正记录在 `plan/lyric_corrections_v1.json`。
- 双破折号 “——” 在 kara-templater 里要作为一个 LyricUnit，拆成两个单元会报 “lyric unit boundary splits a shaped cluster”。
- GPU0 被占用时可用 CPU Vulkan（lavapipe）只烧字幕：`VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json`，全片约 6 分钟；不重渲镜头。


## 原词审查与最终版（2026-12-21 最终）

- 以 `assets/sound/梁子坐镇.txt` 为文本真源重做全片：49 行 / 658 字；27 处修正见 `docs/lzzz_lyrics_audit.html`。
- 规则：`1214` 保留数字（不写“一二一四”）；`梁文峰→梁文锋`（本人名）；尾句“下回再见——先别急着喊小难梁”拆两条、不合并。
- 最终成片：`out/lzzz_mv_v10_sub_v5.mp4`。

## 尾句修正与尾部无损拼接（历史记录）

lin 修正：只把 “小楠” 改成 “小难梁”；**不合并** “下回再见” 与 “先别急着喊小难梁” 两句。

- 文本修正：`google_subtitle_align_v1.py` 内只把 shot17 的“小楠”改为“小难梁”；保留两条独立字幕：“下回再见” 205.06–206.62 s、“先别急着喊小难梁” 207.18–210.32 s；不合并。记录在 `plan/lyric_corrections_v2.json`。
- 双破折号：`google_subtitle_build_v1.py` 把连续 `——` 合成一个 `LyricUnit`；拆成两个单元会报 `lyric unit boundary splits a shaped cluster`。
- 只改尾段：不重烧全片。v6 的关键帧在 194.000 / 204.417 / 211.833 s；只重烧 194.0–211.833 s（428 帧）的尾段，再用 `-c copy` 与 v6 的 0–194.0 s（4656 帧）和 211.833 s–结尾（159 帧）无损拼接。
- 结果：`out/lzzz_mv_v9_sub_v3.mp4`，5243 帧 / 218.458 s，与 v6 等长。v7（5245 帧，多 2 帧）与 v8（合并两句版）为中间版，保留不删。
- 验证：205.4/206.2 s OCR 为“下回再见”；206.8 s 空白；207.6/208.4/209.5/210.2 s OCR 为“先别急着喊小难梁”；211.2 s 空白。
- 机器忙时：CPU Vulkan（lavapipe）渲染 428 帧尾段约 53 s；`VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json`。

## 时间轴累计漂移修复（2026-12-21）

旧 `build_hook.py` 的 `load_lines` 为每行补 80ms 间隙并顺移后续行，导致累计漂移：

| 行 | 旧起点 | 音频对齐 | 晚 |
|---|---|---|---|
| 有人说路窄… | 23480 | 23100 | +380 ms |
| 梁叔还没更新… | 31080 | 30540 | +540 ms |
| 版本号一跳… | 34540 | 33920 | +620 ms |
| 梁圣，梁神… | 38960 | 38240 | +720 ms |
| 大肥鱼把性价比… | 42180 | 41380 | +800 ms |
| 让AI的门票… | 50180 | 49220 | +960 ms |

后段句间空档吸收漂移，最后 1/3–1/4 接近正常。修复：行起点保持音频对齐；仅裁上一行尾留 40–60ms 间隙；上一行若以标点/破折号结尾，下一行单次后移、下一行尾部再裁回，不累计。另：lin 定稿“临时主讲”（不再用“主将”）。最终 v11。
