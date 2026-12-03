# 标注展示与 HTML 图片路径工具

为 `huawei_261128` 标注管线提供两个独立 Python 脚本，使用 Python 标准库。

- `export_checkpoints_html.py` 从运行中的检查点抽取阶段完整的图片，导出内含标注文字的 HTML，图片使用相对路径。
- `fix_html_images.py` 为已有 HTML 匹配原图并修复引用路径。

## 从检查点导出展示报告

把脚本放到原标注项目根目录，与 `image/` 和 `output/` 同级。参数中的相对路径均从脚本所在目录计算。

### 下载导出脚本

在原项目根目录执行。

```bash
curl -fL https://raw.githubusercontent.com/hitmhj/huawei-html-image-fix/main/export_checkpoints_html.py -o export_checkpoints_html.py
```

### 导出当前已完成的条目

在另一个终端运行以下命令。`--run` 指定正在生成或已经生成的某一轮目录，按实际运行日志修改。

```bash
python export_checkpoints_html.py \
  --run output/261202_0/evolve_01/round_01 \
  --images image/261202 \
  --output image/261202/checkpoint_preview.txt
```

脚本会从 `checkpoints/` 筛选元数据、粗块、原子命题三阶段均为 `accepted` 的图片，并核对图片及上下文指纹。额外信息阶段已有结果时也会展示。想要求四阶段均完成，可在命令末尾加 `--require-additional`。

导出过程只读取检查点和运行清单，写入单独的展示文件。阶段 JSONL 尚未汇总时也可以运行。原标注进程可以继续处理剩余图片。

### 定时更新

每隔 15 秒重新抽取一次已完成条目。

```bash
python export_checkpoints_html.py \
  --run output/261202_0/evolve_01/round_01 \
  --images image/261202 \
  --output image/261202/checkpoint_preview.txt \
  --watch 15
```

在导出终端按 Ctrl+C 可以停止定时导出，最后一份报告会保留。展示文件采用临时文件写完后替换的方式更新。尚未完成、失败或指纹不相容的条目会跳过。

### 在本机打开

`.txt` 文件的内容已经是完整 HTML。可以下载 TXT，或打开 TXT 后复制全部内容，在本机 VS Code 中新建文件并粘贴。按 Ctrl+Shift+S，保存为 `checkpoint_preview.html`，文件类型选择 HTML 或所有文件，编码选择 UTF-8。

将它保存到本机 `261202/` 目录内，与各数据集文件夹同级。

```text
261202/
├── checkpoint_preview.html
├── ar_demo_package/
├── ru_demo_package/
└── ……
```

本机原图应保留 `sample_id` 对应的目录结构。脚本根据 `--output` 的位置计算图片相对路径。报告每次加载当前选中的图片，提供图片搜索、元数据、粗块、原子命题、评分标签和额外信息查看。

平台支持下载 HTML 时，可以直接指定 `--output image/261202/checkpoint_preview.html`。平台上的 TXT 更新后，需要重新下载或复制最新内容并保存为本机 HTML。

完整阶段 JSONL 会在当前批次的整个阶段结束后汇总，每张图片的阶段检查点在该图完成该阶段后保存。试标阶段的产物可以独立展示，全量任务可以继续运行。

## 修复已有 HTML 的图片路径

以下使用 `fix_html_images.py`，文件名和调用参数沿用原有方式。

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

运行后在原 HTML 旁生成 `viewer_fixed.html`。图片通过相对路径读取，打开时 HTML 与图片目录需要保持生成时的相对位置。

指定其他输出位置可以使用以下命令。目标文件的父目录需要已经存在。

```bash
python fix_html_images.py \
  --html output/my_run/production/viewer.html \
  --images image/my_dataset \
  --output output/my_run/production/report_portable.html
```

## 处理结果

- 匹配原图并生成路径引用，旧 HTML 中的内嵌图片数据会替换为路径。
- 支持 PNG、JPG、JPEG、GIF、WebP，支持中文及带空格的路径。
- 每张图片都会显示匹配成功或读取失败。
- 找不到的图片会在新报告中标记为缺失。
- 原始 HTML 与已有标注产物保留。
- 输出文件名已经存在时，使用 `--output` 指定新名称。

退出码 `0` 表示全部图片路径修复完成，`2` 表示已生成报告但部分图片匹配失败，`1` 表示修复失败。

处理过程只访问本地报告和图片文件，依赖 Python 标准库。
