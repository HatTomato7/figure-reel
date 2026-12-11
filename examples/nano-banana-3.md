# Nano Banana 3 片头复现

从本仓库目录启动已登录的 Antigravity。可在对话中提交以下请求，也可以用 `agy --mode accept-edits --print-timeout 180s --output-format stream-json -p '<请求>'` 从本地 CLI 提交。取出图像工具返回的型号或其他可核验的运行时元数据。模型版本与生成成功后，保留原始 PNG 和可公开的型号证据。不同运行的生成图可能不同。

```text
Use only Antigravity’s built-in image generator with Nano Banana 3.
Generate one square transparent RGBA PNG at media/oscillator-nano-banana-3.png.
Create an isolated minimal engineering illustration of a horizontal helical spring,
with a fixed mount on the left and a teal rectangular mass on the right.
Use restrained teal and slate coloring, gentle dimensional lighting, and a compact,
centered composition. Exclude words, numbers, arrows, grids, axes, charts, and labels.
Use text-only input. Report the image model as exposed by tool metadata.
If access or model verification fails, report the concrete limitation.
```

在 README 的渲染命令后追加 `--intro media/oscillator-nano-banana-3.png`，首段会在图框上方显示插图。

本地调用记录（2026-12-11）

| 项目 | 实测 |
| --- | --- |
| 工具 | Antigravity CLI `agy`，内置 `image-generator` |
| 结果 | `429 RESOURCE_EXHAUSTED`，账户配额已达到上限 |
| 模型 | 可见工具说明仅标注 Nano Banana，具体版本未核验 |
| 文件 | 无导出图像 |
