#!/usr/bin/env python3
"""下载抖音无水印视频（v4：分别下载音频和视频，用 ffmpeg 合并）

用法:
    python3 download.py <video_id> [输出目录]

特性:
- 通过 Playwright 拦截抖音 CDN 响应，分别获取音频流和视频流
- 用 ffmpeg 合并为完整视频（含音轨）
- 自动检测本地 chromium 路径，无需手动配置
- 无需登录抖音账号
"""

from playwright.sync_api import sync_playwright
import os, sys, glob, urllib.request, subprocess


def find_chromium():
    """自动检测本地 chromium 可执行文件路径"""
    # 1. 先试 Playwright 默认安装路径
    base = os.path.expanduser("~/Library/Caches/ms-playwright")
    if os.path.isdir(base):
        # 优先找 chromium_headless_shell（新版 playwright）
        for shell in sorted(glob.glob(f"{base}/chromium_headless_shell-*"), reverse=True):
            exe = glob.glob(f"{shell}/chrome-headless-shell-*/chrome-headless-shell")
            if exe:
                return exe[0]
        # 回退到完整 chromium（旧版）
        for chrom in sorted(glob.glob(f"{base}/chromium-*"), reverse=True):
            exe = glob.glob(f"{chrom}/chrome-mac-*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
            if exe:
                return exe[0]
    # 2. 让 Playwright 自己找
    return None


def download_url(url, output_file, cookie_str):
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Referer': 'https://www.douyin.com/',
            'Cookie': cookie_str,
        }
    )
    with urllib.request.urlopen(req, timeout=120) as response:
        with open(output_file, 'wb') as f:
            downloaded = 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                print(f'  {downloaded / 1024 / 1024:.1f} MB', end='\r', flush=True)
    size_mb = os.path.getsize(output_file) / 1024 / 1024
    print(f'下载完成: {size_mb:.1f} MB')
    return size_mb


def main():
    if len(sys.argv) < 2:
        print("用法: python3 download.py <video_id> [输出目录]")
        sys.exit(1)

    video_id = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else '.'

    chrome_path = find_chromium()
    launch_opts = {'headless': True}
    if chrome_path:
        print(f'使用 Chromium: {chrome_path}')
        launch_opts['executable_path'] = chrome_path
    else:
        print('使用 Playwright 默认 Chromium')

    audio_urls = []
    video_urls = []
    all_cookies = []

    with sync_playwright() as p:
        print('启动 Chromium...')
        browser = p.chromium.launch(**launch_opts)
        context = browser.new_context(
            viewport={'width': 1280, 'height': 720},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
        )
        page = context.new_page()

        def handle_response(response):
            url = response.url
            if 'douyinvod.com' in url:
                if 'media-audio' in url and url not in audio_urls:
                    audio_urls.append(url)
                    print(f'发现音频URL #{len(audio_urls)}: ...{url[-80:]}')
                elif 'media-video' in url and url not in video_urls:
                    video_urls.append(url)
                    print(f'发现视频URL #{len(video_urls)}: ...{url[-80:]}')
                elif url not in audio_urls and url not in video_urls:
                    print(f'发现其他URL: ...{url[-80:]}')

        page.on('response', handle_response)

        print(f'打开视频页面: {video_id}')
        try:
            page.goto(f'https://www.douyin.com/video/{video_id}',
                      wait_until='domcontentloaded', timeout=30000)
        except Exception as e:
            print(f'页面加载超时，继续等待: {e}')

        page.wait_for_timeout(5000)
        page.evaluate('window.scrollBy(0, 300)')
        page.wait_for_timeout(3000)
        page.evaluate('window.scrollBy(0, -300)')
        page.wait_for_timeout(10000)

        all_cookies = context.cookies()
        browser.close()

    cookie_str = '; '.join(f"{c['name']}={c['value']}" for c in all_cookies)

    if not audio_urls and not video_urls:
        print('❌ 未找到任何媒体URL')
        sys.exit(1)

    final_file = os.path.join(output_dir, f'video_{video_id}.mp4')

    if audio_urls and video_urls:
        audio_file = os.path.join(output_dir, f'audio_{video_id}.mp4')
        video_file = os.path.join(output_dir, f'vonly_{video_id}.mp4')

        print(f'\n--- 下载音频 ---')
        download_url(audio_urls[-1], audio_file, cookie_str)

        print(f'\n--- 下载视频 ---')
        download_url(video_urls[-1], video_file, cookie_str)

        print(f'\n--- 合并音频和视频 ---')
        subprocess.run([
            'ffmpeg', '-y',
            '-i', video_file,
            '-i', audio_file,
            '-c:v', 'copy',
            '-c:a', 'aac',
            '-shortest',
            final_file
        ], capture_output=True)

        if os.path.exists(final_file):
            size_mb = os.path.getsize(final_file) / 1024 / 1024
            print(f'✅ 合并完成: {final_file} ({size_mb:.1f} MB)')
            os.remove(audio_file)
            os.remove(video_file)
        else:
            print('❌ 合并失败')
            sys.exit(1)

    elif audio_urls:
        audio_file = os.path.join(output_dir, f'audio_{video_id}.mp3')
        print(f'\n--- 下载音频 ---')
        download_url(audio_urls[-1], audio_file, cookie_str)
        print(f'✅ 仅音频文件: {audio_file}')

    elif video_urls:
        print(f'\n--- 下载视频 ---')
        download_url(video_urls[-1], final_file, cookie_str)
        print(f'✅ 视频文件: {final_file}')


if __name__ == '__main__':
    main()
