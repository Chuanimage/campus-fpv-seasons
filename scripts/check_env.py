"""Check the active Python environment without installing software or changing a project."""
import argparse
from importlib import import_module
from pathlib import Path
import shutil
import subprocess
import tempfile

def run(*args):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=40)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "command failed")[:240])
    return result.stdout.strip().splitlines()[0] if result.stdout.strip() else "OK"

def check_gl():
    import moderngl
    with moderngl.create_standalone_context(require=330) as ctx:
        limit = ctx.info["GL_MAX_TEXTURE_SIZE"]
        print("  GPU", ctx.info["GL_RENDERER"], "texture limit", limit)
        if limit < 8192:
            print("  WARN reduce shadow in job.json to", min(limit,4096))
        return ctx.info["GL_VERSION"]

def check_ffmpeg():
    import imageio_ffmpeg
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    codecs = subprocess.check_output([exe, "-hide_banner", "-encoders"],stderr=subprocess.STDOUT)
    for fmt in (b"libx264", b"aac", b"libmp3lame"):
        if fmt not in codecs:
            raise RuntimeError("missing encoder "+fmt.decode())
    return run(exe, "-version")

def check_sculta(cli):
    node = shutil.which("node")
    if not node or int(run(node, "-v").lstrip("v").split(".")[0]) < 18:
        raise RuntimeError("Install Node.js >=18 for sculta-3d@0.4.7")
    version = run(node, cli, "--version")
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder)/"gate.sculta"
        target = source.with_suffix(".obj")
        source.write_text('gate = box(12,2,6,at=(0,0,3)) | cut(box(8,4,5,at=(0,0,2)))\n',encoding="utf8")
        run(node, cli, "eval", "--strict", "--scene", "--out", target, source)
        obj = target.read_text("utf8")
        if not all(token in obj for token in ("o gate","v ","f ")):
            raise RuntimeError("No valid gate mesh")
    return version+" / OBJ OK"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--preview",action="store_true",help="Skip Blender and chart-only fonts")
    p.add_argument("--blender",default=shutil.which("blender") or "blender.exe")
    p.add_argument("--sculta",type=Path,metavar="CLI_MJS",help="Also test the optional Node CLI by exporting a gate")
    args=p.parse_args()
    jobs=[(mod,lambda name=mod: import_module(name).__name__) for mod in
          ("numpy","scipy","shapely","mapbox_earcut","trimesh","PIL","fontTools","moderngl","glcontext","imageio_ffmpeg")]
    jobs.extend([("Shapely 2.1+",lambda: getattr(import_module("shapely"),"orient_polygons").__name__),
                 ("OpenGL",check_gl),("FFmpeg",check_ffmpeg)])
    for font in (["STXINGKA.TTF"] if args.preview else ["STXINGKA.TTF","msyh.ttc","msyhbd.ttc"]):
        jobs.append((font,lambda name=font: Path("C:/Windows/Fonts",name).resolve(strict=True)))
    if not args.preview:
        jobs.append(("Blender",lambda: run(args.blender,"--version")))
    if args.sculta:
        jobs.append(("Sculta",lambda: check_sculta(args.sculta.resolve(strict=True))))
    failed=[]
    for label,fn in jobs:
        try:
            print("OK",label,fn())
        except Exception as exc:
            print("FAIL",label,str(exc)[:240])
            failed.append(label)
    print("Missing or not working:",", ".join(failed) if failed else "none for selected mode")
    return int(bool(failed))

if __name__=="__main__":
    raise SystemExit(main())
