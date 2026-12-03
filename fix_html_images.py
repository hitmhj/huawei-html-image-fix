#!/usr/bin/env python3
"""Repair an existing Huawei annotation HTML using only Python's standard library."""
import argparse
import base64
import json
from pathlib import Path, PurePosixPath
import re
import sys


MEDIA = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
}
DATA_SCRIPT = re.compile(
    r"<script\b(?=[^>]*\bid\s*=\s*['\"]viewer-data['\"])[^>]*>"
    r"(?P<data>.*?)</script\s*>",
    re.IGNORECASE | re.DOTALL,
)
IMAGE_LINK = re.compile(
    r"<a\b(?=[^>]*\bid\s*=\s*['\"]open-image['\"])[^>]*>.*?</a\s*>",
    re.IGNORECASE | re.DOTALL,
)


def embed_image(image_root, sample_id):
    relative = PurePosixPath(sample_id)
    if not sample_id or relative.is_absolute() or ".." in relative.parts or "\\" in sample_id:
        raise ValueError("样本路径无效")
    path = image_root.joinpath(*relative.parts).resolve()
    try:
        path.relative_to(image_root)
    except ValueError:
        raise ValueError("图片路径超出指定根目录") from None
    media = MEDIA.get(path.suffix.lower())
    if media is None:
        raise ValueError("图片格式不受支持")
    raw = path.read_bytes()
    if not raw:
        raise ValueError("图片文件为空")
    return f"data:{media};base64,{base64.b64encode(raw).decode('ascii')}"


def repair(html, image_root):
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
            images[sid] = embed_image(image_root, sid)
            print(f"[{index}/{len(sample_ids)}] 已嵌入 {sid}")
        except (OSError, ValueError) as exc:
            images[sid] = ""
            failures.append((sid, str(exc)))
            print(f"[{index}/{len(sample_ids)}] 读取失败 {sid}：{exc}", file=sys.stderr)
    data["images"] = images
    data["missing_images"] = [sid for sid, _ in failures]
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    fixed = html[:match.start("data")] + encoded + html[match.end("data"):]
    fixed = IMAGE_LINK.sub('<a class="open-link" id="open-image" download>下载原图</a>', fixed)
    filename_line = "link.download = activeSample.split('/').pop();"
    if filename_line not in fixed:
        fixed = fixed.replace("link.href = src;", "link.href = src;\n  " + filename_line, 1)
    fixed = fixed.replace(
        "原图路径不可用。请保留运行目录与图片目录的相对位置，或用 viewer --images 重新指定图片根目录。",
        "修复时未能读取这张原图。请检查原图根目录和文件是否存在，再重新运行修复脚本。",
    ).replace(
        "浏览器无法读取原图。请确认 HTML 与图片目录的相对位置未改变。",
        "浏览器无法解码内嵌图片。请确认原图完整且图片格式正确。",
    )
    return fixed, len(sample_ids), failures


def main(argv=None):
    parser = argparse.ArgumentParser(description="为已有标注 HTML 嵌入原图，生成可独立下载的报告")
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
        fixed, total, failures = repair(source.read_text(encoding="utf-8-sig"), image_root)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            try:
                stream.write(fixed)
            except BaseException:
                stream.close()
                output.unlink()
                raise
        print(f"\n已生成：{output}")
        print(f"共 {total} 张图片，成功嵌入 {total - len(failures)} 张，读取失败 {len(failures)} 张。")
        print(f"文件大小：{output.stat().st_size / 1024 / 1024:.2f} MiB。下载这个新 HTML 即可查看内嵌图片。")
        return 2 if failures else 0
    except (OSError, ValueError) as exc:
        print(f"修复失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
