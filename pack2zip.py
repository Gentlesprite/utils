# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-02-24 01:12:00
# File:pack2zip.py
import zipfile


def create_zip(zip_name, files):
    # 创建ZIP文件。
    with zipfile.ZipFile(zip_name, 'w') as archive:
        for file in files:
            archive.write(file)
            print(f'Added {file} to {zip_name}')


if __name__ == '__main__':
    files_to_zip = []  # 要打包的文件。
    create_zip('output.zip', files_to_zip)  # 创建ZIP文件。
