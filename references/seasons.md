# 四季与昼夜

## 时间轴

start.py 和 reuse.py 都支持 `--season spring|summer|autumn|winter|cycle` 及 `--light day|sunset|night|dawn|cycle`。默认四季连贯、日光固定。要求日夜变化才选 light cycle。job.json 的 season_keys 和 light_keys 优先于命令行预设，时间使用全片比例 0 到 1，严格递增。相同季节连续两次表示保持，异名两点之间做平滑插值。首尾自动延长。举例：

```json
{
  "season_keys": [[0,"spring"],[0.12,"spring"],[0.22,"summer"],[0.38,"summer"],[0.47,"autumn"],[0.65,"autumn"],[0.80,"winter"]],
  "light_keys": [[0.38,"day"],[0.47,"sunset"],[0.62,"sunset"],[0.73,"night"],[0.84,"night"],[0.91,"dawn"],[1,"day"]],
  "particles": true
}
```

阶段时长用对应秒数除以片长来换算。若冬景或花色在夜间看不清，先用相同日光检查材质，再决定是否移动昼夜节点。两条时间轴均只读帧序号，不改相机时钟。seasons.py 每帧生成春、秋、冬权重，余量为夏季，同时输出黄昏、夜色和太阳方向。web.py 把同一序列嵌入离线页面。

## 视觉检查

- 先运行 pipeline.py preview 或 build。compare.py 的参数为秒，输出 test/seasons_帧号.jpg，按春夏秋冬排列。看近景树冠、中景草坪、远景屋顶是否有层次，挡字时调种植位置，别摇摆镜头。
- material.glsl 按材质编号处理。05、0b 表示树冠和细枝叶，06 表示草地，04 与 07 表示石材和铺装，01 表示窗玻璃。春季做不均匀花簇，盛夏保持原绿，秋季在黄橙红之间变化，冬季根据向上法线和噪声积雪，保持玻璃和垂直外墙清楚。校园内若有大量常绿树，可在工作副本给它们分配独立材质，避免全校统一变色。
- drift.glsl 与 drift_frag.glsl 以世界坐标产生飘落花瓣、落叶或雪，启用深度测试。室内长镜头、无雪方案可把 particles 设为 false，或在工作副本对相应区间平滑淡出。低角度日照时要看阴影倾向，夜色看约三成窗格内的点光、反射与辉光，保持低亮度层次。灯光风格可按新任务改。
- 需要倒数时另做带透明通道的叠加层，按同一帧率与起点合成。用户锁定音乐时沿用原 AAC，不添加提示音、不重新拉伸。只在明确要提示声时另出混音副本，另验音频时长。倒数设计属于按需制作项。

## 锁定与迁移

- reuse.py 输入是工作目录，需 job.json、campus.npz、groups.json、lights.json、camera.json、basis.npy 和等长 mix.m4a。它只读取这些数据，不执行旧脚本。几何为 xyz 三角形和每面 rgba，第四个字节为材质编号。相机为每帧八列，姿态基为每帧 3×3。只适配此格式。先检查 fps、模型尺度、竖屏视场和单位。
- 接入其他同格式工程时，若单位非米，给 job.json 设置 metres_per_unit。只有明确设计的反向看飞段才标记 reverse_ranges，单位秒，逐个复核。12 号材质若是叶片卡而非远景窗格，设置 leaf_cards 为 true。锁定版保留网格与机位，旧版专用材质、纹理、雪人和倒数层需要单独适配。
- 新建工程时 `--audio "文件路径" --offset 26.133` 选择连续片段。若需逐字节沿用已剪好的等长 AAC，用 `--audio "mix.m4a" --lock-audio`，不用 offset。导出源码包可能含音频素材，外发前核对授权。技能压缩包本身不含歌曲或校园原工程。
- 请在 Windows 上准备 Python 3.12、OpenGL 3.3、中文字体及 Blender，参考 production.md。移植时在工作副本执行 `python -m pip install --target ./deps numpy scipy "shapely>=2.1" mapbox-earcut trimesh moderngl glcontext Pillow fonttools imageio-ffmpeg`。如系统 Python 没有 numpy，另将工作副本 deps 置于当前进程 PYTHONPATH。Blender 路径可通过 `python pipeline.py finish --blender "路径"` 指定。

