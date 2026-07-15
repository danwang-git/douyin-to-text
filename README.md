# Douyin to Text

抖音视频链接 → 下载无水印视频 → Whisper 转写文字 → 文字校对 → 输出干净文稿。

完整 pipeline，无需登录抖音账号，稳定可靠。

## 功能特性

- 🎬 **无水印下载**：Playwright 拦截抖音 CDN，分别获取音视频流后用 ffmpeg 合并
- 📝 **语音转写**：faster-whisper（small 模型）中文优化，VAD 滤波，带时间戳
- ✅ **完整性校验**：自动对比视频时长与转写覆盖时长，覆盖率低则告警
- 🔍 **文字校对**：内置 ASR 常见误识别对照表，覆盖品牌名、AI 工具名、繁简混用等
- 📄 **多格式输出**：支持 .txt / .docx（宋体五号 1.5 倍行距）

## 快速开始

### 环境要求

- Python 3.10+
- ffmpeg（macOS: `brew install ffmpeg`）

### 安装依赖

```bash
pip install playwright faster-whisper python-docx
playwright install chromium
```

### 使用

#### 1. 解析抖音短链获取 Video ID

```bash
curl -sI "https://v.douyin.com/xxxxx/" | grep -i "^location"
# 从重定向 URL 中提取 /video/(\d+) 的数字部分
```

#### 2. 下载无水印视频

```bash
python3 scripts/download.py <video_id> [输出目录]
# 输出: video_{video_id}.mp4
```

#### 3. 转写为文字

```bash
python3 scripts/transcribe.py video_{video_id}.mp4 [输出文件.txt]
# 输出: 带时间戳的分段文本，自动校验完整性
```

#### 4. 文字校对

参考 `references/asr_errors.md` 对照表，对转写结果进行：
- 错别字修正
- 标点符号修复
- 繁简统一
- 品牌名/工具名校正

## 项目结构

```
douyin-to-text/
├── SKILL.md                    # WorkBuddy Skill 描述文件
├── README.md                   # 本文件
├── requirements.txt            # Python 依赖
├── scripts/
│   ├── download.py             # 下载无水印视频（Playwright + 音视频分离）
│   └── transcribe.py           # Whisper 语音转写（带完整性校验）
└── references/
    └── asr_errors.md           # ASR 识别错误对照表
```

## 作为 WorkBuddy Skill 使用

将本仓库克隆到 `~/.workbuddy/skills/` 下即可被 WorkBuddy 自动识别：

```bash
git clone https://github.com/danwang-git/douyin-to-text.git \
  ~/.workbuddy/skills/douyin-to-text
```

之后在 WorkBuddy 对话中直接发送抖音链接即可触发提取流程。

## 技术细节

### 下载原理

抖音已将视频和音频分离传输（2026.06 发现）：

- `media-audio` URL → 纯音频流
- `media-video` URL → 纯视频流（无音轨）

本脚本通过 `page.on('response')` 拦截所有包含 `douyinvod.com` 的响应，分别识别音视频 URL，各自下载后用 ffmpeg `-c:v copy -c:a aac -shortest` 合并为完整视频。

### 转写参数

- 模型：`small`（足够日常使用，CPU 可跑）
- 语言：`zh`
- VAD 滤波：`True`（过滤静音片段）
- compute_type：`int8`（CPU 优化）

## License

MIT-0
