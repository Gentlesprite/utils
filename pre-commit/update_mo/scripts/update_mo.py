# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2026-12-26 00:00:00
# File:update_mo.py
import os
import subprocess
import sys

PO_SUFFIX = '.po'
MO_SUFFIX = '.mo'
MSGFMT_PATH = ('utils', 'pre-commit', 'update_mo', 'tools', 'msgfmt.exe')
STATUS_MARKER_NAMES = (
    'rebase-merge',
    'rebase-apply',
    'MERGE_HEAD',
    'CHERRY_PICK_HEAD',
    'SQUASH_MSG',
    'REVERT_HEAD',
)


def run_git(args):
    # 执行git命令并返回标准输出。
    result = subprocess.run(['git'] + args, capture_output=True, text=True, encoding='UTF-8', errors='replace')
    return result.stdout


def is_git_busy(root):
    # 检测是否存在rebase、squash、merge、cherry-pick或revert等进行中的操作。
    for marker_name in STATUS_MARKER_NAMES:
        marker_path = run_git(['rev-parse', '--git-path', marker_name]).strip()
        if marker_path and os.path.exists(os.path.join(root, marker_path)):
            return True
    return False


def get_staged_po_files():
    # 获取暂存区中发生变化的po文件。
    changed = run_git(['-c', 'core.quotepath=false', 'diff', '--cached', '--name-only', '--', '*' + PO_SUFFIX]).strip()
    return [line for line in changed.splitlines() if line.strip().endswith(PO_SUFFIX)]


def main():
    root = run_git(['rev-parse', '--show-toplevel']).strip()
    # 正在进行rebase、squash等操作时直接退出,避免改写文件导致冲突。
    if is_git_busy(root):
        print('正在进行rebase、squash等操作,取消本次编译。')
        return
    po_files = get_staged_po_files()
    if not po_files:
        return
    msgfmt = os.path.join(root, *MSGFMT_PATH)
    if not os.path.isfile(msgfmt):
        print('未找到msgfmt.exe,取消本次编译。')
        return
    for po_relative in po_files:
        po_path = os.path.join(root, po_relative)
        if not os.path.isfile(po_path):
            continue
        mo_relative = po_relative[:-len(PO_SUFFIX)] + MO_SUFFIX
        mo_path = os.path.join(root, mo_relative)
        result = subprocess.run([msgfmt, '-o', mo_path, po_path], capture_output=True, text=True, encoding='UTF-8',
                                errors='replace')
        if result.returncode != 0:
            print('编译%s失败: %s' % (po_relative, result.stderr.strip()))
            sys.exit(1)
        run_git(['add', '--', mo_relative])
        print('已根据%s编译%s。' % (po_relative, mo_relative))


if __name__ == '__main__':
    main()
