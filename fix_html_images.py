#!/usr/bin/env python3
"""Repair an existing Huawei annotation HTML using only Python's standard library."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import quote


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
DATA_SCRIPT = re.compile(
    r"<script\b(?=[^>]*\bid\s*=\s*['\"]viewer-data['\"])[^>]*>"
    r"(?P<data>.*?)</script\s*>",
    re.IGNORECASE | re.DOTALL,
)
IMAGE_LINK = re.compile(
    r"<a\b(?=[^>]*\bid\s*=\s*['\"]open-image['\"])[^>]*>.*?</a\s*>",
    re.IGNORECASE | re.DOTALL,
)


def image_source(image_root, sample_id, output_dir):
    relative = PurePosixPath(sample_id)
    if not sample_id or relative.is_absolute() or ".." in relative.parts or "\\" in sample_id:
        raise ValueError("样本路径无效")
    path = image_root.joinpath(*relative.parts).resolve()
    try:
        path.relative_to(image_root)
    except ValueError:
        raise ValueError("图片路径超出指定根目录") from None
    if path.suffix.lower() not in IMAGE_SUFFIXES:
        raise ValueError("图片格式不受支持")
    if not path.is_file():
        raise ValueError("图片文件不存在")
    if path.stat().st_size == 0:
        raise ValueError("图片文件为空")
    try:
        relative_path = os.path.relpath(path, output_dir)
    except ValueError:
        # Windows paths on different drives cannot have a relative path.
        return path.as_uri()
    return quote(relative_path.replace(os.sep, "/"), safe="/")


def repair(html, image_root, output_dir):
    matches = list(DATA_SCRIPT.finditer(html))
    if len(matches) != 1:
        raise ValueError("未找到唯一的 viewer-data 数据区，请指定项目生成的 viewer.html")
    match = matches[0]
    data = json.loads(match.group("data"))
    if not isinstance(data, dict):
        raise ValueError("HTML 中的报告数据格式无效")
    sample_ids = data.get("sample_ids")
    if not isinstance(sample_ids, list) or not all(isinstance(sid, str) for sid in sample_ids):
        raise ValueError("HTML 中缺少有效的 sample_ids 列表")
    if len(sample_ids) != len(set(sample_ids)):
        raise ValueError("HTML 中的样本 ID 重复")
    images, failures = {}, []
    for index, sid in enumerate(sample_ids, 1):
        try:
            images[sid] = image_source(image_root, sid, output_dir)
            print(f"[{index}/{len(sample_ids)}] 已匹配 {sid}")
        except (OSError, ValueError) as exc:
            images[sid] = ""
            failures.append((sid, str(exc)))
            print(f"[{index}/{len(sample_ids)}] 读取失败 {sid}：{exc}", file=sys.stderr)
    data["images"] = images
    data["missing_images"] = [sid for sid, _ in failures]
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    fixed = html[:match.start("data")] + encoded + html[match.end("data"):]
    fixed = IMAGE_LINK.sub('<a class="open-link" id="open-image" target="_blank" rel="noopener">打开原图</a>', fixed)
    fixed = fixed.replace("  link.download = activeSample.split('/').pop();\n", "")
    fixed = fixed.replace(
        "原图路径不可用。请保留运行目录与图片目录的相对位置，或用 viewer --images 重新指定图片根目录。",
        "修复时未能读取这张原图。请检查原图根目录和文件是否存在，再重新运行修复脚本。",
    ).replace(
        "浏览器无法读取原图。请确认 HTML 与图片目录的相对位置未改变。",
        "浏览器无法读取原图。请确认 HTML 和图片目录保持生成时的相对位置。",
    ).replace(
        "浏览器无法解码内嵌图片。请确认原图完整且图片格式正确。",
        "浏览器无法读取原图。请确认 HTML 和图片目录保持生成时的相对位置。",
    ).replace(
        "浏览器无法解码内嵌图片。请确认原图文件完整且格式受支持，再重新生成报告。",
        "浏览器无法读取原图。请确认 HTML 和图片目录保持生成时的相对位置。",
    )
    return fixed, len(sample_ids), failures


def main(argv=None):
    parser = argparse.ArgumentParser(description="匹配原图并修复已有标注 HTML 的图片引用路径")
    parser.add_argument("--html", required=True, help="已有 viewer.html 的路径")
    parser.add_argument("--images", required=True, help="当次运行使用的原始图片根目录")
    parser.add_argument("--output", help="新 HTML 路径，默认在原文件旁生成 viewer_fixed.html")
    args = parser.parse_args(argv)
    source = Path(args.html).expanduser().resolve()
    image_root = Path(args.images).expanduser().resolve()
    output = Path(args.output).expanduser().resolve() if args.output else source.with_name(source.stem + "_fixed.html")
    try:
        if output == source:
            raise ValueError("请为新报告使用与原 HTML 不同的路径")
        if output.exists():
            raise ValueError(f"输出已存在，请用 --output 指定新的文件名：{output}")
        if not image_root.is_dir():
            raise ValueError(f"图片根目录不存在：{image_root}")
        fixed, total, failures = repair(source.read_text(encoding="utf-8-sig"), image_root, output.parent)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            try:
                stream.write(fixed)
            except BaseException:
                stream.close()
                output.unlink()
                raise
        print(f"\n已生成：{output}")
        print(f"共 {total} 张图片，成功匹配 {total - len(failures)} 张，匹配失败 {len(failures)} 张。")
        print(f"文件大小：{output.stat().st_size / 1024 / 1024:.2f} MiB。打开时请保持 HTML 与图片目录的相对位置。")
        return 2 if failures else 0
    except (OSError, ValueError) as exc:
        print(f"修复失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
