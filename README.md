# HTML 图片修复工具

为 `huawei_261128` 标注管线已生成的 HTML 报告嵌入原图，生成可以单独下载、离线查看的报告。

脚本使用 Python 3 标准库。读取已有 HTML 和原图，输出新的 HTML。标注数据、模型信息和 Prompt 保存在新报告中。

## 下载脚本

在服务器上的原项目目录执行。

```bash
curl -fL https://raw.githubusercontent.com/hitmhj/huawei-html-image-fix/main/fix_html_images.py -o fix_html_images.py
```

也可以通过 GitHub 页面下载 `fix_html_images.py`，上传到原项目目录。

## 运行

将下面两处路径替换为自己的报告和图片根目录。

```bash
python fix_html_images.py \
  --html output/my_run/round_01/viewer.html \
  --images image/my_dataset
```

图片根目录应与当次标注运行的输入一致。例如，样本 ID 是 `ru_demo_package/originals/example.jpg`，那么这个文件应位于 `image/my_dataset/ru_demo_package/originals/example.jpg`。

运行后在原 HTML 旁生成 `viewer_fixed.html`。将这个新文件下载到电脑，用浏览器打开即可查看内嵌图片。

指定其他输出位置可以使用以下命令。目标文件的父目录需要已经存在。

```bash
python fix_html_images.py \
  --html output/my_run/production/viewer.html \
  --images image/my_dataset \
  --output output/my_run/production/report_portable.html
```

## 处理结果

- 原图按原始文件字节嵌入报告，HTML 体积会随图片总量增加。
- 支持 PNG、JPG、JPEG、GIF、WebP，支持中文及带空格的路径。
- 每张图片都会显示嵌入成功或读取失败。
- 找不到的图片会在新报告中标记为缺失。
- 原始 HTML 与已有标注产物保留。
- 输出文件名已经存在时，使用 `--output` 指定新名称。

退出码 `0` 表示全部图片嵌入完成，`2` 表示已生成报告但部分图片读取失败，`1` 表示修复失败。

处理过程只访问本地报告和图片文件，依赖 Python 标准库。
