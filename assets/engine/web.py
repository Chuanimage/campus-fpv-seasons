"""Build a self-contained FPV player from the final camera track and mix."""
import html as html_lib
from settings import cfg, out, title
import route
from seasons import weather
import base64
import gzip
import json
from pathlib import Path

from render import depthF, depthV, lights, np, quad, vert


ROOT = Path(__file__).resolve().parent
FPS = route.H
FRAME_COUNT = route.frames


def encode(raw):
    return base64.b64encode(gzip.compress(raw, compresslevel=5, mtime=0)).decode("ascii")


def build(preview=False):
    frames = np.asarray(json.loads((ROOT / "camera.json").read_text("utf-8-sig")), dtype=float)
    if frames.shape != (FRAME_COUNT, 8) or not np.isfinite(frames).all():
        raise ValueError(f"camera.json 应包含 {FRAME_COUNT} 帧八列相机数据")
    axes = np.load(ROOT / "basis.npy", allow_pickle=False)
    if (axes.shape != (len(frames), 3, 3) or not np.isfinite(axes).all() or
            np.min(np.linalg.det(axes.astype(float))) < .90):
        raise ValueError("basis.npy 应为逐帧的右、上、前向正交单位向量，且与相机帧数一致")
    # Delta-code vertex coordinates, storing each byte plane separately for gzip.
    with np.load(ROOT / "campus.npz") as mesh:
        xyz = mesh["xyz"].reshape(-1, 3)
        coords = np.rint(xyz * 256).astype("<i4")
        coords[1:] = coords[1:] - coords[:-1]
        packed = coords.T.copy().view("u1").reshape(3, -1, 4).transpose(0, 2, 1).tobytes()
        rgba = mesh["rgba"].T.copy().tobytes()
    params = dict(drift=(ROOT/'drift.glsl').read_text('utf8'),driftF=(ROOT/'drift_frag.glsl').read_text('utf8'),
        particles=bool(cfg.get('particles',True)),weather=weather.tolist(),leafCards=int(cfg.get('leaf_cards',False)),
        center=route.lamp.tolist(),radius=float(route.radius),verticalFov=cfg["vertical_fov"],jumps=route.jumps,water=route.reflections,length=len(xyz), geometry=encode(packed + rgba), tLight=encode(lights().tobytes()),
        depthV=depthV, depthF=depthF, vert=vert, quad=quad,
        material=(ROOT / "material.glsl").read_text("utf-8-sig"),
        webPost=(ROOT / "web_post.glsl").read_text("utf-8-sig"),
        fps=FPS, duration=len(frames) / FPS, tourFrames=frames.round(7).tolist(),
        axes=encode(axes.astype("<f4").tobytes()),
        audio=base64.b64encode((ROOT / "web.mp3").read_bytes()).decode("ascii"),
    )
    assets = json.dumps(params, ensure_ascii=False, separators=(",", ":")).replace("</", r"<\/")
    js = (ROOT / "viewer.js").read_text("utf-8-sig").replace("/*DATA*/", assets)
    html = (ROOT / "ui.html").read_text("utf-8-sig").replace("__TITLE__",html_lib.escape(title)).replace("__LENGTH__",str(route.length)).replace("/*ENGINE*/", js).encode("utf-8")
    if preview:
        return html
    file=out/(title+".html")
    file.write_bytes(html)
    print(file, len(html))


if __name__ == "__main__":
    build()
