# Figure Reel

Figure Reel 把一张实验图、论文图或仿真图变成 8–12 秒的竖屏科研讲解视频。提供一句说明，或按顺序给出 2–3 个关注区域。视频先展示全图，再放大局部，最后回到全图。

![10 秒阻尼振子预览，从全图到早期振荡、后期近零响应，然后回到全图](media/oscillator-preview.gif)

[下载 1080p MP4](https://github.com/HatTomato7/figure-reel/releases/download/v0.1.0/oscillator.mp4) · [查看首帧](media/oscillator-poster.png) · [查看原始曲线](examples/oscillator.png) · [查看示例配置](examples/oscillator.json)

视频为 1080 × 1920、30 fps、H.264，无音轨。曲线、坐标、图例和原始标注都来自输入的同一个栅格图。合成只做统一缩放与裁切，关注提示位于图框外。独立片头插图只出现在标题旁。

## 在 Antigravity 安装

把 [Figure Reel 技能目录](.agents/skills/figure-reel) 整体复制到目标工作区的 `.agents/skills/figure-reel/`，或复制到 `~/.gemini/config/skills/figure-reel/` 供所有工作区使用。也可以克隆本仓库并直接用 Antigravity 打开。用 `/figure-reel` 调用，并提供本地图像和说明。 [Antigravity 技能文档](https://antigravity.google/docs/skills/)

```text
/figure-reel 讲解 examples/oscillator.png。先看起始振荡，再看后半段如何趋近零线。
```

## 本地复现阻尼振子示例

使用 Python 3.10 或更新版本。以下命令在仓库根目录运行。Windows 上可用 `py -3` 创建虚拟环境，用 `.venv\Scripts\python.exe` 替换后续命令中的 `.venv/bin/python`。

```sh
python -m venv .venv
.venv/bin/python -m pip install -r .agents/skills/figure-reel/scripts/requirements.txt
.venv/bin/python examples/make_oscillator.py examples/oscillator.png
.venv/bin/python .agents/skills/figure-reel/scripts/render.py --chart examples/oscillator.png --spec examples/oscillator.json --out media/oscillator.mp4 --poster media/oscillator-poster.png
```

示例绘图脚本由解析式 `x(t) = exp(-0.42 t) cos(4.4 t)` 生成无量纲位移曲线，时间范围为 0–8 秒。视频渲染器只读生成后的 PNG 和 JSON。换成自己的图时，在 JSON 中填写 `title`、`summary` 和 2–3 个 `regions`，可选 `duration`。每个区域使用 `label` 和归一化坐标 `[x0, y0, x1, y1]`。原点位于整张图左上角，右下角为 `(1, 1)`。每条边至少占图对应方向的 4%。中文标题可用 `--font 'C:/Windows/Fonts/msyh.ttc'` 指定本机字体。

## Nano Banana 3 片头

Google 将 Nano Banana 3 列为 `gemini-nano-banana-3`，支持原生透明 PNG、图层拆分和对象分割。Antigravity 在 2026-12-08 宣布通过内置图像子代理逐步开放。Figure Reel 只需用文字生成单独的透明插图。 [Google AI Studio 型号文档](https://aistudio.google.com/docs/models/gemini-nano-banana-3) · [Antigravity 发布公告](https://antigravity.google/blog/nano-banana-3/)

2026-12-11，本地已登录的 Antigravity CLI 尝试调用 `image-generator`，返回 `429 RESOURCE_EXHAUSTED`。可见的工具说明只标注 Nano Banana，未显示具体版本。当前示例省略片头插图。 [调用步骤和提示词](examples/nano-banana-3.md)

## 许可与参考

源代码、解析式示例图、GIF 和 MP4 由本项目制作，使用 [MIT 许可证](LICENSE)。工作流参考 [banana3-25d-parallax](https://github.com/maobao-ai/banana3-25d-parallax) 在 Antigravity 技能中将生成素材交给本地合成的做法。Figure Reel 的代码和素材独立制作。
