---
name: douyin-transcribe
slug: douyin-to-text
version: 2.0.0
description: 抖音视频链接 → 下载无水印视频 → Whisper 转写文字 → 文字校对输出干净文稿。完整 pipeline，无需登录，稳定可靠。
author: danwang-git
license: MIT-0
triggers:
- 抖音链接提取文案
- 抖音转文字
- douyin transcribe
- 抖音视频文案
- 抖音文案
---

# 抖音视频文案提取

## Overview

将抖音链接转换为可供阅读/发布的干净文稿。完整流程：下载无水印视频 → Whisper 转写 → 文字校对 → 输出文稿（.docx / .txt）。

## Workflow

### Step 1 - 解析链接获取 Video ID

抖音链接有以下常见格式：

| 格式 | 示例 | 提取方式 |
|---|---|---|
| 短链 | `https://v.douyin.com/xxxxx/` | 用 `curl -sI` 重定向，从完整 URL 提取 |
| 完整视频页 | `https://www.douyin.com/video/7529935067200621839` | 提取 `/video/` 后的数字部分 |

**解析命令**：
```bash
curl -sI "https://v.douyin.com/xxxxx/" | grep -i "^location"
# 从重定向 URL 中提取 /video/(\d+) 的数字部分
```

### Step 2 - 下载无水印视频

**使用脚本**：`scripts/download.py`

**前置依赖**：
```bash
pip install playwright faster-whisper
playwright install chromium  # 只需安装一次
# ffmpeg 用于音视频合并（macOS: brew install ffmpeg）
```

**使用方法**：
```bash
python3 scripts/download.py <video_id> [输出目录]
```

**输出**：保存为 `video_{video_id}.mp4`

**原理**：
- 用无头 Chromium 访问抖音页面
- 通过 `page.on('response')` 拦截所有包含 `douyinvod.com` 的响应
- 分别识别 `media-audio`（纯音频流）和 `media-video`（纯视频流）URL
- 各自下载后用 ffmpeg `-c:v copy -c:a aac -shortest` 合并
- 自动检测本地 chromium 路径，无需手动配置

> ⚠️ **抖音已将视频和音频分离传输**（2026.06 发现）！
> 旧的下载脚本只取最后一个 URL（纯视频），导致无音频，Whisper 会报 `IndexError: tuple index out of range`。
> 本脚本已解决此问题。

> ⚠️ yt-dlp 已失效（抖音 "Fresh cookies" 反爬），不要再用。

**运行环境注意**：
- macOS 上须用 `NODE_OPTIONS=""` 清除环境变量，否则 playwright driver 崩溃
- 如遇 managed Python 代码签名限制，改用系统 Python（如 `/Users/xxx/miniforge3/bin/python3`）

### Step 3 - 语音转写

**使用脚本**：`scripts/transcribe.py`

```bash
python3 scripts/transcribe.py video_{video_id}.mp4 [输出文件.txt]
```

**参数**：model='small'，language='zh'，vad_filter=True

**完整性校验**：脚本会自动对比视频时长和转写覆盖时长，覆盖率低于 80% 会告警。

> ⚠️ **务必用独立 `.py` 脚本文件运行转写**，不要用 `python3 -c "..."` 内联代码。
> 内联代码 + `grep` 管道会导致静默截断，转写不完整且无报错。

### Step 4 - 文字校对（必须执行）

转写完成后，在输出文稿之前必须进行校对。

**校对重点**：

1. **错别字**：ASR 识别错误（参见 `references/asr_errors.md`）
2. **标点符号**：断句缺失处补全逗号/句号，全角/半角统一
3. **语义不通**：词不达意处根据上下文修正
4. **繁简混用**：全文统一为简体中文
5. **品牌名/工具名**：ASR 经常误识别英文品牌名（如 Skill→Scales、Claude→Cloud、即梦→极梦）

### Step 5 - 输出文稿

**默认格式**：.docx（Word 文档）
- 字体：宋体
- 字号：五号（10.5pt）
- 行间距：1.5 倍
- 保存位置：桌面

## Resources

### scripts/
- `download.py`：下载无水印视频（Playwright 拦截法 + 音视频分离 + 自动 chromium 检测）
- `transcribe.py`：Whisper 语音转写（带完整性校验）

### references/
- `asr_errors.md`：ASR/OCR 识别错误对照表，持续补充

## 触发示例

- "帮我提取这个抖音视频的文案"
- "把这个抖音链接转成文字"
- "下载这个抖音视频并生成字幕"
- 直接发送抖音链接
