# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2026-12-21 00:00:00
# File:check_pdf_images.py
"""检查PDF中嵌入的图片是否完整,并列出README引用但未嵌入的图片。"""
import os
import re
import sys

from PIL import Image
from pypdf import PdfReader
from pypdf.generic import IndirectObject

from . import logging

CHANNEL_BY_DEVICE = {
    '/DeviceGray': 1,
    '/DeviceRGB': 3,
    '/DeviceCMYK': 4,
}
MODE_BY_CHANNEL = {
    1: 'L',
    3: 'RGB',
    4: 'CMYK',
}
FINGERPRINT_SIZE = (64, 64)
PLACEHOLDER_MAX_SIZE = 24
PLACEHOLDER_MAX_COLORS = 4


def get_channel_count(color_space):
    """根据色彩空间返回图片的通道数。"""
    if isinstance(color_space, str):
        return CHANNEL_BY_DEVICE.get(color_space, 3)
    if isinstance(color_space, list) and color_space:
        name = str(color_space[0])
        if name in CHANNEL_BY_DEVICE:
            return CHANNEL_BY_DEVICE[name]
        if name == '/ICCBased':
            icc = color_space[1]
            if isinstance(icc, IndirectObject):
                icc = icc.get_object()
            return int(icc.get('/N', 3))
    return 3


def image_fingerprint(image):
    """返回图片的缩略指纹,用于跨图比对。"""
    return image.convert('RGB').resize(FINGERPRINT_SIZE).tobytes()


def check_pdf_images(pdf_path, readme_path=None, res_dir=None):
    """检查PDF里每张嵌入图片,并列出README引用但未嵌入的图片。"""
    reader = PdfReader(pdf_path)
    seen = set()
    pdf_fingerprints = set()
    total = 0
    broken = []
    blank = []
    placeholder = []
    for page_no, page in enumerate(reader.pages, start=1):
        resources = page.get('/Resources', {})
        xobjects = resources.get('/XObject')
        if xobjects is None:
            continue
        for name, ref in xobjects.get_object().items():
            obj = ref.get_object()
            if obj.get('/Subtype') != '/Image' or id(obj) in seen:
                continue
            seen.add(id(obj))
            total += 1
            width = int(obj['/Width'])
            height = int(obj['/Height'])
            bits = int(obj.get('/BitsPerComponent', 8))
            channel = get_channel_count(obj.get('/ColorSpace'))
            expected = width * height * channel * (bits // 8)
            try:
                data = obj.get_data()
                if len(data) != expected:
                    raise ValueError(f'数据长度{len(data)}不等于期望{expected}')
                if bits != 8:
                    raise ValueError(f'不支持的位深{bits}')
                image = Image.frombytes(MODE_BY_CHANNEL[channel], (width, height), data)
                image.load()
                rgb_image = image.convert('RGB')
                extrema = rgb_image.getextrema()
                is_blank = all(low == high for low, high in extrema)
                colors = rgb_image.getcolors(maxcolors=PLACEHOLDER_MAX_COLORS + 1)
                color_count = len(colors) if colors is not None else PLACEHOLDER_MAX_COLORS + 1
                is_placeholder = (width <= PLACEHOLDER_MAX_SIZE and height <= PLACEHOLDER_MAX_SIZE
                                  and color_count <= PLACEHOLDER_MAX_COLORS)
                if is_blank:
                    blank.append((page_no, name))
                    state = '空白'
                elif is_placeholder:
                    placeholder.append((page_no, name))
                    state = '可疑占位符'
                else:
                    pdf_fingerprints.add(image_fingerprint(image))
                    state = '完好'
                logging.info(f'第{page_no}页 {name} {width}x{height} 通道{channel} 数据{len(data)}/{expected} {state}。')
            except Exception as error:
                broken.append((page_no, name))
                logging.error(f'第{page_no}页 {name} {width}x{height} 损坏:"{error}"')
    logging.info(
        f'共{len(reader.pages)}页,唯一图片{total}张,损坏{len(broken)}张,空白{len(blank)}张,可疑占位符{len(placeholder)}张。')
    missing = []
    if readme_path and os.path.isfile(readme_path) and res_dir:
        with open(readme_path, 'r', encoding='UTF-8') as readme_file:
            text = readme_file.read()
        urls = [url for url in re.findall(r'!\[[^]]*\]\(([^)]+)\)', text) if url.strip()]
        for url in urls:
            file_name = os.path.basename(url)
            local_path = os.path.join(res_dir, file_name)
            if not os.path.isfile(local_path):
                missing.append((file_name, '本地无原图'))
                continue
            local_image = Image.open(local_path)
            if image_fingerprint(local_image) not in pdf_fingerprints:
                missing.append((file_name, '未嵌入PDF'))
        logging.info(f'README引用图片{len(urls)}张,PDF嵌入大图{len(pdf_fingerprints)}张,缺失{len(missing)}张。')
        for file_name, reason in missing:
            logging.error(f'缺失:"{file_name}"({reason})。')
    issue_count = len(broken) + len(blank) + len(placeholder) + len(missing)
    if issue_count:
        logging.error(f'检查完成,发现{issue_count}处问题。')
    else:
        logging.info('检查完成,图片全部完好且均已嵌入。')
    return issue_count == 0


if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pdf_file = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, 'res', '使用必读.pdf')
    check_pdf_images(pdf_file, os.path.join(root, 'README.md'), os.path.join(root, 'res'))
