# ai_subtitle_enhance

用开源 **kara-templater** + **FFmpeg libplacebo** 制作「圣斗士 / 80–90 年代动画 OP」质感的歌词字幕：金属金渐变、粗描边、外发光、逐字扫金、拍点弹跳、星屑粒子、拼音副行。不重渲画面，只在成片时间轴上烧录字幕。

已在《梁子坐镇》MV（18 镜、218.4 s、1920×1088、24 fps）上验证：49 行 / 658 字，母带逐字对齐，只重烧受影响区间并无损拼接。

## 目录

| 路径 | 内容 |
|---|---|
| `tools/align_lyrics.py` | 原始歌词（txt，UTF-8/GBK）→ ASR 逐字时间：拼音动态规划对齐，输出逐字毫秒 JSON |
| `tools/build_hook.py` | 逐字 JSON → kara-templater Hook（金色重宋歌词 + 得意黑拼音副行 + 扫金/粒子） |
| `tools/render_hook.sh` | FFmpeg libplacebo 烧录（GPU0 或 CPU Vulkan） |
| `tools/fetch_fonts.sh` | 下载 SIL OFL 中文字体与许可证 |
| `examples/lzzz/` | 验证案例：原始歌词、ASR 词时间、分镜、最终逐字 JSON、修正记录 |
| `docs/lzzz_lyrics_audit.html` | 《梁子坐镇》歌词审查与 27 处修正清单 |
| `docs/subtitles_kara_templater.md` | 设计与踩坑记录（与 ai_mv 同步） |

## 安装

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
bash tools/fetch_fonts.sh assets/fonts/open_zh
```

字体需安装到 fontconfig（kara-templater 按 family 查找）：

```bash
mkdir -p ~/.local/share/fonts/open_zh
cp assets/fonts/open_zh/smiley/SmileySans-Oblique.ttf ~/.local/share/fonts/open_zh/
cp assets/fonts/open_zh/lxgw_marker/LxgwMarkerGothic-v1.016/fonts/ttf/LXGWMarkerGothic-Regular.ttf ~/.local/share/fonts/open_zh/
cp assets/fonts/open_zh/MaShanZheng-Regular.ttf ~/.local/share/fonts/open_zh/
fc-cache -f
```

系统需有 `Noto Serif CJK SC Black`（OFL，`fonts-noto-cjk`）与 FFmpeg 的 `libplacebo` + Vulkan。

## 快速开始（《梁子坐镇》案例）

```bash
# 1) 对齐原词到 ASR 逐字时间（txt 为 GBK；1214 保留数字；人名按本人写法）
python tools/align_lyrics.py \
  --lyrics-txt examples/lzzz/lyrics.txt \
  --asr-words examples/lzzz/lyrics_words_master_v1.json \
  --fix '梁文峰=>梁文锋' --fix '一二一四=>1214' \
  --out examples/lzzz/lzzz_lines_v5.json

# 2) 生成 Hook
python tools/build_hook.py examples/lzzz/lzzz_lines_v5.json build/lzzz_full.hook

# 3) 烧录（GPU0；无 GPU 时 CPU=1 用 lavapipe）
bash tools/render_hook.sh input.mp4 build/lzzz_full.hook out_subtitled.mp4
CPU=1 bash tools/render_hook.sh input.mp4 build/lzzz_full.hook out_subtitled.mp4
```

## 字幕设计

| 层 | 字体 | 规格 |
|---|---|---|
| 中文歌词 | Noto Serif CJK SC Black（OFL） | 88 px；未唱 #F0F5FF；唱到后金色横向渐变 #FFF7CC→#FFD45A→#E8A22B→#FFE9A8；深蓝 #07152F 5 px 描边；冰蓝 #3F7FC9 3 px 第二描边；金色 #FFB52E 外发光；WipeHighlight 扫金 + ScalePulse 1.07 + Scanline；twinkle 星屑粒子；rise/fade 进出场 |
| 拼音副行 | Smiley Sans 得意黑（OFL） | 32 px；冰蓝 #BFE8FF；2.8 px 深蓝描边；char_fade 入场；位于歌词上方 |
| 行结构 | 原始歌词一行一条 | 49 行 / 658 字；保留原词标点；尾句“下回再见——先别急着喊小难梁”按 lin 要求拆两条，不合并 |

可用备选字体（均 SIL OFL 1.1）：霞鹜漫黑 LXGW Marker Gothic、齐伋体 QIJI、马善政毛笔楷书、霞鹜文楷、Noto Sans CJK SC Black。未采用 ZCOOL 站酷系列（免费商用声明但许可与 Google Fonts 收录有争议）与京华老宋体（非开源、禁止修改）。

## 歌词对齐

1. **文本真源**是原始歌词文件（`梁子坐镇.txt`），不是分镜里被简写/改写的文本。
2. ASR 逐字时间来自 faster-whisper medium（CPU，word_timestamps）。
3. 对“原词字序列”和“ASR 字序列”做拼音 DP 对齐：同音/近音容忍（如 梁圣/梁生、大肥鱼/大飞魚、梁文锋/梁聞風），错字/漏字用间隙；未匹配字在前后匹配之间线性插值。
4. 标点保留在显示文本里，时间贴在前后字之间；连续“——”合为一个 LyricUnit。
5. 输出每字毫秒；相邻行至少留 80 ms 显示间隙。

### 案例审查结论（《梁子坐镇》）

旧字幕大量沿用分镜改写，已按原词修正 27 处。重点：

- **梁叔还没更新？群里先别慌**（旧：梁叔还没更新群里先别慌版本号）
- **版本号一跳，评论区立刻改口喊——**（旧：一条评论区立刻改口喊）
- 大飞鱼→**大肥鱼**；梁神梁神→**梁圣，梁神**；临时主将→**临时主讲**（lin 2026-12-21 定稿）；封锁墙→**封锁像**；谁的强→**谁的墙**；拿着拷问立刻→**那这堂伦理课**；先收紧抽屉→**吐槽先收进抽屉**。
- 原 txt “梁文峰”按本人名统一为 **梁文锋**；“一二一四”按 lin 要求保留 **1214**。
- 尾句“下回再见——先别急着喊小难梁”按 lin 要求拆两条，**不合并**。

完整对照见 `docs/lzzz_lyrics_audit.html`（最终 26 处文本修正）。

### 时间轴累计漂移修复（2026-12-21）

`build_hook.py` 旧逻辑给每行加 80ms 间隙并把后续行整体后移，导致累计漂移：

| 行 | 旧（漂移后） | 音频对齐 | 晚 |
|---|---|---|---|
| 有人说路窄… | 23480 ms | 23100 ms | +380 ms |
| 梁叔还没更新… | 31080 ms | 30540 ms | +540 ms |
| 版本号一跳… | 34540 ms | 33920 ms | +620 ms |
| 梁圣，梁神… | 38960 ms | 38240 ms | +720 ms |
| 大肥鱼把性价比… | 42180 ms | 41380 ms | +800 ms |
| 让AI的门票… | 50180 ms | 49220 ms | +960 ms |

后段因句间空档吸收漂移，最后 1/3–1/4 反而接近正常。现改为：**所有行起点保持音频对齐值**；仅裁上一行尾部留 40–60 ms 间隙；若上一行以标点/破折号结尾，则下一行单次后移、且下一行尾部再裁回，不累计。

案例：v10 有漂移；**v11（最终）**修复漂移并保持“临时主讲”，成片 `out/lzzz_mv_v11_sub_v6.mp4`。

## 只重烧受影响区间

Hook 的时间是**绝对时间**。不要用输入前 `-ss` 截段再套 Hook（PTS 归零后字幕不显示）。

- 如果只有少数句改动：按关键帧把成片切成区间；只对包含改动字幕的区间从无字幕母版重烧，其余区间 `-c copy`，再无损拼接。
- 如果几乎全片歌词都改（如本次 25/27 个关键帧区间、211.8 s）：重烧 0–211.833 s，最后 6.625 s 直接复制。
- 本次记录：v6（分镜版字幕）→ v8（合并尾句中间版，弃用）→ v9（只改小难梁，不合并）→ v10（原词版，最终）。
- 帧级拼接时用 `-frames:v N` 精确切头，避免 `-t` 多带 2 帧。

## 验证记录（《梁子坐镇》）

- 15 秒样张：VLM PASS；全片 15 个时间点拼图 VLM PASS。
- 逐字扫金：同一句 1.6 s→3.2 s，金色像素 4301→20682、白色 25787→14425。
- 逐字 OCR：原词版关键句（含“梁叔还没更新？群里先别慌 / 版本号一跳，评论区立刻改口喊—— / 大肥鱼 / 1214 / 梁文锋 / 小难梁”）逐句核对。
- 成片 1920×1088、24 fps、5243 帧、218.46 s、母带音轨、−14.06 LUFS / TP −1.05 dB。

## 已知边界

- 2D 金属渐变 + 发光 + 粒子，不是 3D 金甲浮雕；更强金属/浮雕可写自定义 WGSL paint。
- ASR 逐字时间来自 medium，快句/连读有 0.1–0.3 s 误差；字幕对齐音频，不等于逐字口型完全吻合。
- 字体文件不入仓（OFL 允许随成片分发；仓库给下载脚本与许可证清单）。
- 公开成片建议在简介/片尾附字体署名：Smiley Sans © atelierAnchor；LXGW Marker Gothic © LXGW；QIJI © Lingdong Huang；Ma Shan Zheng © Google Fonts；Noto CJK © Adobe/Google；LXGW WenKai © LXGW。

## 版本记录

- **v3**：按分镜 lyric 对齐（56 行 / 609 字）；已弃用，仅留对照。
- **v4**：改用原始歌词 txt（49 行 / 658 字）；“一二一四”按 txt 原样。
- **v5**：原词 + `1214` 保留数字 + `梁文峰→梁文锋`；尾句拆两条不合并。成片 `out/lzzz_mv_v10_sub_v5.mp4`。
- **v6（最终）**：`临时主讲` 定稿 + 修复每行 +80ms 的累计漂移。成片 `out/lzzz_mv_v11_sub_v6.mp4`（5243 帧 / 218.458 s）。

## 原词审查

见 `docs/lzzz_lyrics_audit.html`：旧字幕 27 处修正对照、重点段落、最终 49 行时间表。

## bdwqj 案例（《编到我弃剧》MV，2026-12-24）

- 数据：`examples/bdwqj/`（`lyrics.txt` 原词 52 行/756 字；`asr_words_master_v1.json` faster-whisper large-v3 逐字时间；`bdwqj_lines_v1.json` 拼音 DP 对齐结果，52 行/756 字，`subtitle_qa.py` PASS）。
- 对齐要点：全曲 ASR 把 12.86–13.76s 的「啦啦啦」听成 7 个「啦」，并把「挨了」并进 13.44–14.30s；对 10.8–18.0s 片段用 `initial_prompt` 重跑 ASR（large-v3 CPU）后得到「啦×3 / 挨 14200 / 了 14320 / 十 14400 … 到底 16800–17100」，合并回词表后重新 DP，第 3 行落在 14200–17100（原分镜 14300 起）。
- 样式（`tools/build_hook_bdwqj.py`，比 lzzz 更灵动）：玫瑰金 × 腮粉 × 象牙白；Noto Serif CJK SC 88px，深酒红 `#2B1020` 5.2px 描边 + 玫瑰金 `#D68B62` 2.8px 第二描边 + 玫粉 `#FF7FB2` 外发光；未唱象牙白 `#FFF6EE`；唱到后横向渐变 `#FFEAD2→#FFAECB→#FF6E9F→#FFA46F→#FFDFB2`；WipeHighlight 玫瑰金 `#FFD7A6` + ScalePulse 1.11 + 扫描线；花瓣粒子（`kind=petal`, rate 24, size 0.34, 粉/金/象牙）；rise/fade 入场 stagger 0.24s；bpm 143.0。无拼音副行（lin 2026-12-24 定）。
- 命令：
  ```bash
  python tools/build_hook_bdwqj.py examples/bdwqj/bdwqj_lines_v1.json build/bdwqj_full.hook --no-pinyin
  bash tools/subtitle_render_hook.sh clean_master.mp4 build/bdwqj_full.hook out_kara.mp4
  ```
- 成片：在《编到我弃剧》首版成片上以 kara-templater 烧录；片头片名另以 ASS 叠加，母带 loudnorm -14 LUFS。
