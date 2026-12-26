# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2026-12-21 00:00:00
# File:update_pdf.py
import os
import subprocess
import sys

STATUS_MARKER_NAMES = (
    'rebase-merge',
    'rebase-apply',
    'MERGE_HEAD',
    'CHERRY_PICK_HEAD',
    'SQUASH_MSG',
    'REVERT_HEAD',
)
README_PATH = ('README.md',)
PDF_PATH = ('res', '使用必读.pdf')


def run_git(args):
    # 执行git命令并返回标准输出。
    result = subprocess.run(['git'] + args, capture_output=True, text=True, encoding='UTF-8')
    return result.stdout


def main():
    root = run_git(['rev-parse', '--show-toplevel']).strip()
    # 正在进行rebase、squash等操作时直接退出,避免改写文件导致冲突。
    for marker_name in STATUS_MARKER_NAMES:
        marker_path = run_git(['rev-parse', '--git-path', marker_name]).strip()
        if marker_path and os.path.exists(os.path.join(root, marker_path)):
            print('正在进行rebase、squash等操作,取消本次更新。')
            return
    # 暂存区没有README.md改动,直接退出。
    readme_relative = '/'.join(README_PATH)
    changed = run_git(['diff', '--cached', '--name-only', '--', readme_relative]).strip()
    if not changed:
        return
    # 重新导出PDF并检查,失败则重导直到成功。
    subprocess.run([sys.executable, '-m', 'scripts.to_pdf'], cwd=root, check=True)
    pdf_relative = '/'.join(PDF_PATH)
    run_git(['add', '--', pdf_relative])
    print('已根据README.md更新使用必读.pdf。')


if __name__ == '__main__':
    main()
