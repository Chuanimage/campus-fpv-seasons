# 校园 FPV · 四季穿越

**Campus FPV Seasons** 是一个面向 Codex 的三维校园穿越机视频制作技能。根据校方地图和地标实景搭建场景，设计一条连续航线，再让春花、夏荫、秋叶和冬雪沿途交替。

![共青校区同一机位的春夏秋冬四季渲染对照](references/gongqing-seasons.jpg)

*江西师范大学科学技术学院共青校区 · 第 12.7 秒，固定机位和日照，仅改变季节。画面为三维模拟。*

[技能说明](SKILL.md) · [校园建模与运镜](references/production.md) · [换季与昼夜](references/seasons.md) · [共青校区案例](references/gongqing.md)

## 做视频前需要什么？

**第一次试用建议先跑练习场。** 安装 Skill 后还要准备本地渲染环境。[完整安装步骤、环境自检与 Sculta 门洞示例](references/setup.md)

| 用途 | 需要准备 |
| --- | --- |
| 看示例、看已导出的视频 | 浏览器或播放器 |
| 试飞、做四季对照 | Windows、Python 3.12、[Python 依赖](requirements.txt)、OpenGL 3.3 显卡驱动、中文字体。FFmpeg 由 imageio-ffmpeg 提供 |
| 完整导出视频、网页、路线图和 Blender 工程 | 以上环境加 Blender，测试版本为 5.0 |
| 用 Sculta 新建参数化门廊等构件 | 另装 Node.js ≥ 18、npm、sculta-3d@0.4.7，按示例接入 OBJ |

**原片中 Sculta 做了什么？** 共青校区案例使用 [Sculta](https://github.com/wrong-nebula/sculta) 的命令行工具建模南门、校名石和图书馆门廊，再交给 Python 组装。公开版默认用 Python 建模，练习场和已有模型换季不必安装 Sculta，也不用配置 MCP。第一步自检会列出当前机器缺少的组件。

## 可以这样用

在 Codex 中打开一个空的制作目录，安装技能后输入以下提示词。

> 用 $campus-fpv-seasons 制作武汉大学文理学部的校园 FPV。先查校园地图和实景，画两条路线供我比较。沿途从春樱过渡到夏天，穿廊后转入秋景，最后落雪。

> 用 $campus-fpv-seasons 读取我提供的工作目录，锁定镜头和配乐，只改季节。先给我看同一机位的四季对照。

新校园需要按实景定制建筑和航线。复用模式需要兼容的三维网格、逐帧相机和混音文件，单独一段 MP4 无法恢复原始工程。

## 安装

在 Windows PowerShell 中执行，需先安装 Git、Python 和 Codex。也可以用 GitHub 的 **Code → Download ZIP**，解压后将包含 `SKILL.md` 的文件夹命名为 `campus-fpv-seasons`，放入 Codex 的 skills 目录。

```powershell
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$HOME\.codex" }
$skill = Join-Path $root 'skills\campus-fpv-seasons'
git clone https://github.com/Chuanimage/campus-fpv-seasons.git "$skill"
python -m pip install -r "$skill\requirements.txt"
python "$skill\scripts\check_env.py" --preview
```

在新会话中用 `$campus-fpv-seasons` 调用。推荐使用独立 Python 环境，并让 Codex 在同一环境中执行。已测试的配置为 Windows、Python 3.12、支持 OpenGL 3.3 的显卡、中文字体与 Blender 5.0。完整导出需要 Blender，若它不在 PATH 中，请通过 `--blender` 指定可执行文件。

## 先试飞 6 秒

在制作目录中用上面的 PowerShell 会话运行。此例自带合成练习场和合成器乐，无需校园工程或音乐文件。

```powershell
python "$skill\scripts\start.py" "练习场" --demo --seconds 6 --fps 24 --light cycle
```

进入命令输出的 **PROJECT** 目录，逐步执行。

```powershell
python pipeline.py preview
python compare.py 1.5
python pipeline.py finish
python pipeline.py verify
```

在 `test` 里检查横竖屏预览、四季对照与净空报告。最终文件位于 **OUTPUT** 目录。

| 制作环节 | 支持内容 |
| --- | --- |
| 场景 | 建筑立面、校名题字、道路、湖面反射、树木和田径场 |
| 飞行 | 低空掠过、弯道压弯、破 S、滚转、动态模糊、净空检查 |
| 换季 | 花瓣、树冠、落叶、积雪和飘雪，季节与昼夜独立控制 |
| 输出 | 横竖屏 MP4、离线 WebGL 漫游、Blender 工程、路线图和源码包 |

默认正式规格为 42 秒、60 fps、1080p。实时季节着色与粒子在视频和网页中呈现，Blender 主要保留几何、颜色和相机动画。

仓库不含原校园工程、完整成片或商业音乐。使用自己的配乐时，请在分享成片或工程包前核实素材授权。
