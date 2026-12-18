# 开始前先选制作路线

**第一次用，建议先跑 6 秒练习场。** 装好技能后还需要本地渲染环境。Codex 负责根据资料编写场景和航线，Python 与显卡负责生成画面。

| 你要做什么 | 需要准备 | 暂时用不到 |
| --- | --- | --- |
| 只看对照图或已导出的 MP4 | 浏览器或视频播放器 | 整套制作环境 |
| 打开已导出的离线漫游 | 支持 WebGL 2、启用硬件加速的浏览器 | Python、Node.js、Blender |
| 试飞、做四季对照 | Windows、Python、依赖包、OpenGL 3.3 显卡驱动、中文字体 | Blender、Sculta |
| 完整导出，包括可编辑的 .blend | 上述试飞环境、Blender、路线图字体 | 不使用 Sculta 构件时无需 Node.js |
| 像共青原片那样新建参数化门廊 | 在制作环境上加 Node.js 和 Sculta CLI，另写 OBJ 导入代码 | 无需为此配置 MCP 服务 |
| 在已有工程上锁定相机和音轨 | 兼容工作目录及所选输出对应的环境 | 已有网格，无需重新运行 Sculta |

## 1　准备 Python 与显卡

以下为 **Windows PowerShell** 示例。已测试 Windows、Python 3.12、ModernGL、Blender 5.0。其他平台需要替换字体路径和可执行文件路径，未验证。Git 仅用于克隆，下载 ZIP 可跳过。所有命令在新的制作目录运行，不要把成片或依赖写进技能目录。

```powershell
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$HOME\.codex" }
$skill = Join-Path $root 'skills\campus-fpv-seasons'
python --version
python -m venv .venv
$py = (Resolve-Path '.venv\Scripts\python.exe').Path
& $py -m pip install -r "$skill\requirements.txt"
& $py "$skill\scripts\check_env.py" --preview
```

在这个窗口继续用 `& $py` 代替示例里的 `python`，进入工作副本后仍能使用同一解释器。让 Codex 运行时也指定它。脚本检查当前解释器，不会安装软件。若项目已单独安装 deps，请让当前 Python 能导入该目录再检查。

- **OpenGL** 检查会真正创建渲染上下文。失败时检查显卡驱动与远程桌面环境。显存不足可在 job.json 降低 shadow、ss 和 short_edge，随后重新 preview。
- **中文字体** 默认题字用 `C:\Windows\Fonts\STXINGKA.TTF`，路线图用 `msyh.ttc` 和 `msyhbd.ttc`。缺华文行楷可在工作副本的 letter.py 把默认字体改为已有且包含所需汉字的字体，例如 msyh.ttc。自检按原始默认值报告，改过字体后用实际题字预览复核。字体文件不随仓库分发。
- **FFmpeg** 由 imageio-ffmpeg 提供。自检验证 H.264、AAC 与 MP3 编码器。未指定配乐时可生成器乐。使用自己的音乐时提前检查时长和授权。

## 2　完整导出才检查 Blender

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
& $py "$skill\scripts\check_env.py" --blender "$blender"
```

把路径换成实际安装位置。完整的 `pipeline.py finish` 会调用 Blender 生成并重开工程，使用 `& $py pipeline.py finish --blender "$blender"`。只做 `preview` 或 `compare.py` 可跳过 Blender。完整导出中视频已经通过而 Blender 导出失败，修好路径后可用 `pipeline.py extras --blender "$blender"` 补导出。

## 3　可选的 Sculta 参数化构件

[Sculta](https://github.com/wrong-nebula/sculta) 是面向 AI Agent 的独立三维建模引擎。共青原片使用 [sculta-3d 0.4.7](https://www.npmjs.com/package/sculta-3d/v/0.4.7) 的 Node.js CLI，未依赖 Blender 插件或常驻 MCP 服务。南门、校名石和图书馆门廊的构件由 .sculta 文件通过布尔运算和倒角生成，导出 OBJ 后再由 Python 放置。FPV 航线、混音、换季和视频编码由后续管线完成。

**公开版默认用 Python 建模。** 仅当你准备编写或修改 .sculta 构件时才需要这一步。使用带 npm 的 Node.js，0.4.7 要求 Node.js 18 或以上。以下命令在当前制作目录下新建专用子目录，不全局安装。

```powershell
node --version
npm.cmd --version
$tools = Join-Path (Get-Location) 'sculta-tools'
npm.cmd install --prefix "$tools" --no-save sculta-3d@0.4.7
$cli = Join-Path $tools 'node_modules\sculta-3d\bin\sculta.mjs'
& $py "$skill\scripts\check_env.py" --preview --sculta "$cli"
```

出现 `OBJ OK` 表示自检已用临时门洞模型完成一次导出。要保留练习构件，在生成的 PROJECT 目录中先建 assets 子目录，再执行以下命令。文件名用于新示例，避免覆盖自己的构件。

```powershell
New-Item -ItemType Directory -Path assets -Force | Out-Null
'gate = box(12,2,6,at=(0,0,3)) | cut(box(8,4,5,at=(0,0,2)))' | Set-Content -Encoding ascii assets/demo-gate.sculta
node "$cli" eval --strict --scene --out assets/demo-gate.obj assets/demo-gate.sculta
```

仅导出 OBJ 不会自动让构件出现在镜头里。在新建校园的 landmarks.py 中定义下面的函数，并从已有的 build() 调用 `add_gate(0, 0)`，按地图调整位置。示例仅适用于这一件以米为单位、Z 向上的门洞。重新 preview 检查朝向、比例与净空。

```python
import trimesh
from kit import g

def add_gate(x, y):
    mesh = trimesh.load("assets/demo-gate.obj", force="mesh", process=False)
    g.group("Sculta 门廊")
    g.mesh(mesh.triangles[:, ::-1] + [x, y, 0.72], "#e6dfd504")
```

## 4　输入资料与验证

练习场不需要素材。制作真实校区时提供明确校名与校区，准备可核对的地图、入口及地标多角度照片，或让 Codex 检索公开资料。调整既有镜头需要 [兼容的工作目录](seasons.md)，普通 MP4 无法恢复完整三维数据。参考 [建模与运镜](production.md) 继续试飞。自检通过只能确认所选环境，不保证每套模型的显存、字体覆盖或航线净空都足够。
