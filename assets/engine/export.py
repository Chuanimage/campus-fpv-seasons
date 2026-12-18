"""Export and reopen an editable campus with animated Blender camera."""
import argparse
import json
import math
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DEPS = ROOT / 'blender_deps'
if DEPS.is_dir():
    sys.path.append(str(DEPS))
import numpy as np

SCALE = json.loads((ROOT/'job.json').read_text('utf-8-sig')).get('metres_per_unit',1.)
META = json.loads((ROOT/'metadata.json').read_text('utf8'))
MODEL = META['title']
MARKERS = META['markers']
WIDTH, HEIGHT = 1920, 1080
FPS = META['fps']
COLOR = 'Campus Color'
INVALID = '不导出'
BLENDER = Path(r'blender.exe')
IN_BLENDER = 'bpy' in sys.modules


def load(source):
    with np.load(source / 'campus.npz', allow_pickle=False) as data:
        v = np.ascontiguousarray(data['xyz'], dtype='<f4')
        rgb = np.ascontiguousarray(data['rgba'][:, :3], dtype=np.uint8)
    groups = json.loads((source/'groups.json').read_text(encoding='utf-8-sig'))
    if v.shape != (len(rgb), 3, 3) or rgb.shape != (len(v), 3) or not np.isfinite(v).all():
        raise ValueError('campus.npz 缺少有效的三角形或逐面颜色')
    cursor, chosen = 0, []
    for name, start, count in groups:
        if start != cursor or count < 0:
            raise ValueError(f'groups.json 范围不连续 {name}')
        cursor += count
        if count and not name.startswith(INVALID):
            chosen.append((name, start, count))
    if not chosen or cursor != len(v):
        raise ValueError('groups.json 和 campus.npz 面数不一致或缺少校园模型')
    # 地图坐标转 Blender 米制 Z-up。原三角面次序已经按反向 Y 轴预置。
    v -= np.array((980, 806, 0), dtype='f')
    v *= np.array((SCALE, -SCALE, SCALE), dtype='f')
    print(f'{len(chosen)} groups / {sum(g[2] for g in chosen):,} triangles', flush=True)
    return v, rgb, chosen


def write_glb(source, out):
    v, rgb, chosen = load(source)
    nodes, meshes, views, accessors = [], [], [], []
    data = bytearray()
    # glTF COLOR_0 是线性值。16 位归一化可保留深色细节。源数据第 4 列
    # 是内部分区标志，GLB 与 Blender 中的所有几何体都完全不透明。
    srgb = np.arange(256, dtype=float)/255
    linear = np.where(srgb <= .04045, srgb/12.92, ((srgb+.055)/1.055)**2.4)
    lut = np.rint(linear*65535).astype('<u2')

    def attribute(a, typ, gl_type, **extra):
        assert len(data) % 4 == 0 and a.nbytes % 4 == 0
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=34962))
        data.extend(memoryview(np.ascontiguousarray(a)).cast('B'))
        accessors.append(dict(bufferView=len(views)-1, componentType=gl_type,
                              count=len(a), type=typ, **extra))
        return len(accessors)-1

    for name, k, n in chosen:
        # glTF Y-up 坐标，向北为 -Z。逐三角面排列，无索引及法线，使用平面着色。
        xyz = v[k:k+n].reshape(-1, 3)
        p = np.empty_like(xyz)
        p[:, 0], p[:, 1], p[:, 2] = xyz[:, 0], xyz[:, 2], -xyz[:, 1]
        pi = attribute(p,'VEC3',5126,min=p.min(0).tolist(),max=p.max(0).tolist())
        rgba = np.empty((n,3,4),'<u2')
        rgba[:,:,:3] = lut[rgb[k:k+n,None,:]]
        rgba[:,:,3] = 65535
        ci = attribute(rgba.reshape(-1,4),'VEC4',5123,normalized=True)
        nodes.append(dict(name=name,mesh=len(meshes)))
        meshes.append(dict(name=name,primitives=[
            dict(attributes=dict(POSITION=pi,COLOR_0=ci),material=0,mode=4)]))

    material = dict(name='校园色彩',doubleSided=True,alphaMode='OPAQUE',
                    pbrMetallicRoughness=dict(baseColorFactor=[1,1,1,1],
                                             metallicFactor=0,roughnessFactor=.89))
    gltf = dict(asset=dict(version='2.0',generator='Campus FPV'),
                scenes=[dict(name=MODEL,nodes=list(range(len(nodes))))],scene=0,
                nodes=nodes,meshes=meshes,materials=[material],
                buffers=[dict(byteLength=len(data))],bufferViews=views,accessors=accessors)
    doc = json.dumps(gltf, ensure_ascii=False,separators=(',',':')).encode('utf8')
    doc += b' ' * (-len(doc) % 4)
    tmp = out.with_suffix('.glb.part')
    with tmp.open('wb') as f:
        f.write(struct.pack('<4sII',b'glTF',2,28+len(doc)+len(data)))
        f.write(struct.pack('<I4s',len(doc),b'JSON'))
        f.write(doc)
        f.write(struct.pack('<I4s',len(data),b'BIN\x00'))
        f.write(data)
    tmp.replace(out)
    print(f'GLB saved: {out} ({out.stat().st_size:,} bytes)',flush=True)


def color_material(bpy):
    mat = bpy.data.materials.new('校园色彩 · 逐面上色')
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.use_backface_culling = False
    nodes = mat.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = .88
    attr = nodes.new('ShaderNodeVertexColor')
    attr.layer_name = COLOR
    attr.location = (-515,300)
    mat.node_tree.links.new(attr.outputs['Color'],shader.inputs['Base Color'])
    return mat


def scene_mesh(bpy, collection, name, tri, colors, mat):
    # 共享同位置的顶点，色彩按面角存储。这样编辑一个角点会带动相接的面。
    n = len(tri)
    raw = tri.reshape(-1,3)
    packed, inverse = np.unique(raw.view('V12').ravel(),return_inverse=True)
    vertices = packed.view('<f4').reshape(-1,3)
    lo, hi = vertices.min(0), vertices.max(0)
    center = (lo+hi)*.5
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(vertices))
    me.vertices.foreach_set('co',(vertices-center).ravel())
    me.loops.add(3*n)
    me.loops.foreach_set('vertex_index',inverse.ravel().astype('i'))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start',np.arange(0,n*3,3,dtype='i'))
    me.update(calc_edges=True)
    col = me.color_attributes.new(name=COLOR,type='BYTE_COLOR',domain='CORNER')
    srgb = np.empty((n,3,4),dtype='f')
    srgb[:,:,:3] = colors[:,None,:] / np.float32(255)
    srgb[:,:,3] = 1
    col.data.foreach_set('color_srgb',srgb.ravel())
    me.color_attributes.active_color_index = 0
    me.color_attributes.render_color_index = 0
    me.materials.append(mat)
    obj = bpy.data.objects.new(name,me)
    obj.location = center
    collection.objects.link(obj)
    return lo, hi


def camera_keys(source):
    keys = np.asarray(json.loads((source/'camera.json').read_text(encoding='utf-8-sig')),
                      dtype='float64')
    if (keys.ndim != 2 or not len(keys) or keys.shape[1] < 7
            or not np.isfinite(keys[:,[0,1,2,6]]).all()):
        raise ValueError('camera.json 每行需提供前三列机位和第七列垂直视场角')
    if np.any((keys[:,6]<=0)|(keys[:,6]>=180)):
        raise ValueError('垂直视场角应在 0° 与 180° 之间')
    basis = np.asarray(np.load(source/'basis.npy',allow_pickle=False),dtype='float64')
    if basis.shape != (len(keys),3,3) or not np.isfinite(basis).all():
        raise ValueError(f'basis.npy 应为 ({len(keys)}, 3, 3)，与 camera.json 逐帧对应')
    # 原坐标下 right × up = forward。垂直俯冲和倒飞均有完整姿态，无需水平参考。
    error = np.max(np.abs(basis @ basis.transpose(0,2,1) - np.eye(3)),axis=(1,2))
    bad = np.flatnonzero((error > 2.e-6) | (np.linalg.det(basis) <= 0))
    if len(bad):
        raise ValueError(f'basis.npy 第 {bad[0]+1} 帧的右、上、前方向未构成正交单位基')
    return keys, basis


def linear_action(target, name):
    anim = target.animation_data
    channels = anim.action.layers[0].strips[0].channelbag(anim.action_slot)
    for curve in channels.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
        curve.update()
    anim.action.name = name


def camera_track(bpy, scene, coll, source):
    from mathutils import Matrix
    keys, basis = camera_keys(source)
    positions = (keys[:,:3]-[980,806,0])*[SCALE,-SCALE,SCALE]
    # 原模型的向南正轴在 Blender 中指向 -Y。相机本地 -Z 是前方，
    # 因此世界旋转矩阵的列为映射后的 right、up、-forward。
    axes = (basis*[1,-1,1]).transpose(0,2,1)*[1,1,-1]
    camera = bpy.data.cameras.new('FPV · 校园广角')
    # 与渲染器同用垂直视场角。固定 16:9 画幅，利用感光元件高度求焦距。
    camera.sensor_fit = 'VERTICAL'
    camera.sensor_width = 36
    camera.sensor_height = camera.sensor_width * HEIGHT / WIDTH
    lenses = camera.sensor_height*.5 / np.tan(np.deg2rad(keys[:,6])*.5)
    animate_lens = np.ptp(keys[:,6]) > 1.e-6
    camera.lens = float(lenses[0])
    camera.clip_start = .12
    camera.clip_end = 6000
    camera.passepartout_alpha = .9
    cam = bpy.data.objects.new('FPV 相机',camera)
    coll.objects.link(cam)
    cam.rotation_mode='QUATERNION'
    scene.camera=cam
    scene.frame_start,scene.frame_end=1,len(keys)
    scene.sync_mode = 'FRAME_DROP'
    for sec,txt in MARKERS:scene.timeline_markers.new(txt, frame=int(FPS*sec)+1)
    last = None
    for i,(loc,orientation,lens) in enumerate(zip(positions,axes,lenses),1):
        rot = Matrix(orientation.tolist()).to_quaternion().normalized()
        # q 和 -q 表示相同姿态。连续选取与前一帧同半球的表示，避免滚转中反向插值。
        if last is not None and last.dot(rot) < 0:
            rot.negate()
        last = rot
        cam.location,cam.rotation_quaternion = loc,rot
        cam.keyframe_insert('location',frame=i)
        cam.keyframe_insert('rotation_quaternion',frame=i)
        if animate_lens:
            camera.lens = float(lens)
            camera.keyframe_insert('lens',frame=i)
    linear_action(cam, 'FPV 位置与姿态')
    if animate_lens:
        linear_action(camera, 'FPV 视场角')
    scene.frame_set(1)


def daylight(bpy,scene,coll):
    from mathutils import Vector
    sun = bpy.data.lights.new('日光','SUN')
    sun.energy = 3.2
    sun.color = (1,.90,.76)
    sun.angle = math.radians(6.5)
    light = bpy.data.objects.new('日光 · 西南',sun)
    coll.objects.link(light)
    light.location=(-370,-300,500)
    light.rotation_euler=Vector((.58,.745,-.662)).to_track_quat('-Z','Y').to_euler()
    world = bpy.data.worlds.new('晴空')
    if world.node_tree is None:
        world.use_nodes = True
    world.color=(.48,.68,.81)
    bg = next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.68,.83,1,1)
    bg.inputs['Strength'].default_value=.75
    scene.world=world
    scene.render.engine='CYCLES'
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'


def overview(bpy,bounds):
    from mathutils import Vector
    lo,hi = bounds[:,0].min(0), bounds[:,1].max(0)
    max_d = max(float(max(hi-lo)),1)
    focus = Vector((lo+hi)*.5)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            sp = area.spaces.active
            sp.camera = bpy.context.scene.camera
            sp.overlay.show_overlays = False
            sp.show_gizmo = False
            sp.clip_start,sp.clip_end=.21,8000
            sp.lens=45
            sh = sp.shading
            sh.type='SOLID'
            sh.light='STUDIO'
            sh.studio_light='outdoor.sl'
            sh.color_type='VERTEX'
            sh.show_specular_highlight=False
            sh.show_backface_culling=False
            sh.show_object_outline=False
            sh.show_cavity=True
            sh.cavity_type='SCREEN'
            sh.curvature_ridge_factor=.44
            sh.curvature_valley_factor=1.2
            sh.background_type='WORLD'
            view = sp.region_3d
            view.view_perspective='CAMERA' if screen==bpy.context.screen or screen.name=='Layout' else 'PERSP'
            view.view_camera_zoom=-8
            view.view_rotation=Vector((.29,1,-1.26)).to_track_quat('-Z','Y')
            view.view_location=focus
            view.view_distance=max_d*1.57


def write_blend(source,out):
    import bpy
    v,rgb,chosen = load(source)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=MODEL
    scene.unit_settings.system='METRIC'
    scene.render.resolution_x,scene.render.resolution_y=WIDTH,HEIGHT
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    scene.render.resolution_percentage=100
    scene.render.fps=FPS
    scene.render.fps_base=1
    scene.render.filepath='//渲染/Campus_FPV_'
    buildings = bpy.data.collections.new('校园 · 分组模型')
    rig = bpy.data.collections.new('运镜与日光')
    scene.collection.children.link(buildings)
    scene.collection.children.link(rig)
    mat = color_material(bpy)
    bounds=[]
    for name,k,n in chosen:
        bounds.append(scene_mesh(bpy,buildings,name,v[k:k+n],rgb[k:k+n],mat))
    del v,rgb
    daylight(bpy,scene,rig)
    camera_track(bpy,scene,rig,source)
    overview(bpy,np.array(bounds))
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    status=bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    if 'FINISHED' not in status or not out.is_file():
        raise RuntimeError(f'未保存 {out}')
    print(f'Blender saved: {out} ({out.stat().st_size:,} bytes)', flush=True)


def check_blend(source, out):
    """重开已保存的文件，按原渲染器的东、南、高坐标基独立校核实际相机矩阵。"""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(out))
    scene = bpy.context.scene
    cam = scene.camera
    render = scene.render
    keys, basis = camera_keys(source)
    if (cam is None or cam.data.sensor_fit != 'VERTICAL' or cam.rotation_mode != 'QUATERNION'
            or render.pixel_aspect_x != render.pixel_aspect_y
            or (scene.frame_start, scene.frame_end, render.fps, render.fps_base,
                render.resolution_x, render.resolution_y, render.resolution_percentage)
            != (1,len(keys),FPS,1,WIDTH,HEIGHT,100)):
        raise ValueError('保存后的相机、渲染分辨率或帧率不匹配')
    if sorted((m.frame,m.name) for m in scene.timeline_markers) != [(int(FPS*sec)+1,txt) for sec,txt in MARKERS]:
        raise ValueError('时间线标记不匹配')
    eye = (keys[:,:3]-[980,806,0])*[SCALE,-SCALE,SCALE]
    peak = np.zeros(3)
    previous = None
    for i in range(len(keys)):
        scene.frame_set(i+1)
        q = cam.rotation_quaternion.copy()
        if previous is not None and previous.dot(q) < 0:
            raise ValueError(f'第 {i+1} 帧四元数符号跳变')
        previous = q
        world = np.asarray(cam.matrix_world)
        # 从保存后的世界变换还原原始方向，逐帧对比 basis.npy，覆盖倒飞和垂直动作。
        measured = np.stack((world[:3,0],world[:3,1],-world[:3,2]))
        measured[:,1] *= -1
        fov = math.degrees(2*math.atan(cam.data.sensor_height/(2*cam.data.lens)))
        error = np.array([np.linalg.norm(world[:3,3]-eye[i]),
                          np.max(np.abs(measured-basis[i])),abs(fov-keys[i,6])])
        if not np.all(error < [2e-4,4e-6,2e-5]):
            raise ValueError(f'第 {i+1} 帧相机偏差超限 {error}')
        np.maximum(peak,error,out=peak)
    print(f'Verified {len(keys)} frames, {len(keys)/FPS:.3f}s at {FPS} fps, FPV {WIDTH}x{HEIGHT}, '
          f'vertical FOV {keys[:,6].min():g} to {keys[:,6].max():g} deg, '
          f'{len([o for o in scene.objects if o.type=="MESH"])} mesh groups. '
          f'Max errors: position {peak[0]:.3g} m, basis {peak[1]:.3g}, '
          f'FOV {peak[2]:.3g} deg.',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--only',choices=['glb','blend','both','check'],default='blend')
    parser.add_argument('--blender',type=Path,default=BLENDER)
    args=parser.parse_args((sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
                           if IN_BLENDER else None)
    source=args.source.resolve()
    output=(args.output or source.parent).resolve()
    if args.only!='check':
        output.mkdir(exist_ok=True,parents=True)
    if args.only in ('glb','both'):
        write_glb(source,output/(MODEL+'.glb'))
    if args.only!='glb':
        mode = 'check' if args.only=='check' else 'blend'
        if IN_BLENDER:
            blend_file = output/(MODEL+'.blend')
            if mode=='blend':
                write_blend(source,blend_file)
            check_blend(source,blend_file)
        else:
            subprocess.run([str(args.blender),'--background','--factory-startup',
                            '--python-exit-code','2','--python',str(Path(__file__).resolve()),
                            '--','--only',mode,'--source',str(source),
                            '--output',str(output)],check=True)


if __name__=='__main__':
    main()
