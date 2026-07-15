#!/usr/bin/env python3
"""使用 faster-whisper 将视频转写为文字（带完整性校验）

用法:
    python3 transcribe.py <video.mp4> [输出文件.txt]

特性:
- 使用 faster-whisper small 模型，中文优化
- VAD 滤波过滤静音片段
- 自动校验转写覆盖时长 vs 视频时长
- 输出带时间戳的分段文本
"""

import sys, os, subprocess
from faster_whisper import WhisperModel


def get_video_duration(video_path):
    """用 ffprobe 获取视频时长（秒）"""
    try:
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
             '-of', 'default=noprint_wrappers=1:nokey=1', video_path],
            capture_output=True, text=True
        )
        return float(result.stdout.strip())
    except Exception:
        return None


def main():
    if len(sys.argv) < 2:
        print("用法: python3 transcribe.py <video.mp4> [输出文件.txt]")
        sys.exit(1)

    video_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else \
        video_path.replace('.mp4', '_transcript.txt')

    print('加载 Whisper small 模型...', flush=True)
    model = WhisperModel('small', device='cpu', compute_type='int8')

    duration = get_video_duration(video_path)
    if duration:
        print(f'视频时长: {duration:.1f}s', flush=True)

    print(f'开始转写: {video_path}', flush=True)
    segments, info = model.transcribe(video_path, language='zh', vad_filter=True)

    all_segs = []
    for seg in segments:
        all_segs.append(f'[{seg.start:.1f}-{seg.end:.1f}] {seg.text}')
        if len(all_segs) % 20 == 0:
            print(f'已转写 {len(all_segs)} 段...', flush=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(all_segs))

    last_end = float(all_segs[-1].split('-')[1].split(']')[0]) if all_segs else 0
    print(f'\n✅ 转写完成: {output_path}')
    print(f'   共 {len(all_segs)} 段，覆盖 {last_end:.1f}s', end='')
    if duration:
        coverage = last_end / duration * 100
        print(f' / 视频 {duration:.1f}s ({coverage:.1f}%)')
        if coverage < 80:
            print('⚠️  警告: 转写覆盖率低于80%，可能不完整，建议重试')
    else:
        print()


if __name__ == '__main__':
    main()
