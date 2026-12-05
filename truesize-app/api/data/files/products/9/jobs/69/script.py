import numpy as np, trimesh, cv2
from PIL import Image
def raster(m, scale, origin, shape, axes=(0,2,1)):
    uv=np.full((*shape,2),np.nan)
    depth=np.full(shape,-np.inf)
    projected=m.vertices[:,axes[:2]]*scale+origin
    for f in m.faces:
        p=projected[f]
        lo=np.maximum(np.ceil(p.min(0)).astype(int),0)
        hi=np.minimum(np.floor(p.max(0)).astype(int)+1,shape[::-1])
        if np.any(hi<=lo): continue
        a,b=p[1:]-p[0]
        det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<1e-10: continue
        y,x=np.ogrid[lo[1]:hi[1],lo[0]:hi[0]]
        x=x-p[0,0]; y=y-p[0,1]
        u=(x*b[1]-y*b[0])/det; v=(a[0]*y-a[1]*x)/det
        sl=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
        weights=np.stack([1-u-v,u,v],axis=-1)
        d=weights@m.vertices[f,axes[2]]
        if axes[2]==2: d=-d
        mask=(weights.min(-1)>=-1e-8)&(d>depth[sl])
        depth[sl][mask]=d[mask]
        uv[sl][mask]=weights[mask]@m.visual.uv[f]
    return uv,depth

def paint_wheel(mesh):
    original = mesh.visual.material.baseColorTexture
    pixels = np.array(original)
    h, w = pixels.shape[:2]
    scale = np.array([450, -450])
    origin = np.array([320, 470])
    top_uv, top_depth = raster(mesh, scale, origin, (540, 415))
    top = cv2.remap(
        pixels, np.nan_to_num(top_uv * [w-1, 1-h] + [0, h-1]).astype('float32'),
        None, cv2.INTER_LINEAR
    )
    wheel = np.array([
        [265,219], [311,219], [324,231], [326,250], [326,379],
        [322,393], [316,403], [263,403], [254,391], [252,379], [252,234]
    ])
    ghost = np.array([
        [275,150], [303,143], [346,143], [361,151], [372,170],
        [378,199], [379,241], [373,273], [367,302], [358,318],
        [282,319], [276,301], [273,242]
    ])

    def region(polygon):
        mask = np.zeros(top.shape[:2], np.uint8)
        cv2.fillPoly(mask, [polygon], 255)
        return mask

    wheel_mask, ghost_mask = region(wheel), region(ghost)
    atlas_xy = mesh.visual.uv * [w-1, 1-h] + [0, h-1]
    projected = mesh.vertices[:, [0, 2]] * scale + origin
    for face in mesh.faces:
        footprint = projected[face]
        if np.any(footprint.max(0) < [250, 142]) or np.any(footprint.min(0) > [380, 404]):
            continue
        p = atlas_xy[face]
        lo = np.maximum(np.ceil(p.min(0)).astype(int), 0)
        hi = np.minimum(np.floor(p.max(0)).astype(int)+1, [w,h])
        if np.any(hi <= lo):
            continue
        a,b = p[1:]-p[0]
        det = a[0]*b[1]-a[1]*b[0]
        if abs(det) < 1e-10:
            continue
        y,x = np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
        u = ((x-p[0,0])*b[1]-(y-p[0,1])*b[0])/det
        v = (a[0]*(y-p[0,1])-a[1]*(x-p[0,0]))/det
        inside = (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8)
        y,x = y[inside],x[inside]
        coords = np.column_stack((1-u[inside]-v[inside],u[inside],v[inside]))
        xy = coords @ projected[face]
        ix,iy = np.rint(xy).astype(int).T
        bounds = (ix >= 0) & (ix < top.shape[1]) & (iy >= 0) & (iy < top.shape[0])
        ix,iy,x,y,coords = ix[bounds],iy[bounds],x[bounds],y[bounds],coords[bounds]
        visible = coords @ mesh.vertices[face,1] >= top_depth[iy,ix] - .035
        on_wheel = visible & (wheel_mask[iy,ix] != 0)
        cleanup = visible & ~on_wheel & (ghost_mask[iy,ix] != 0)
        if on_wheel.any():
            tx,ty = xy[bounds][on_wheel].T
            # Reuse the uninterrupted half of the old tread and its molded rim.
            sy = 150 + np.clip((ty-219)/184,0,1)*163
            outer = np.interp(sy,[150,175,212,255,290,313],[350,366,370,368,360,352])
            sx = 335 + (outer-335)*np.clip(abs(tx-289)/36,0,1)
            sample = cv2.remap(top, sx.astype('float32')[None], sy.astype('float32')[None],
                               cv2.INTER_LINEAR)[0]
            pixels[y[on_wheel],x[on_wheel]] = sample
        if cleanup.any():
            px,py = ix[cleanup],iy[cleanup]
            # Sample clear paint separately on each side of the molded channel seam.
            # Continue the dark button seam from above the old wheel print.
            seam_shift = np.clip((py-145)*.14,0,23)
            sample_x = np.where(px < 331, px, np.maximum(332, px-seam_shift))
            sample_y = 139 - (py-145)*.12
            sample = cv2.remap(top, sample_x.astype('float32')[None],
                               sample_y.astype('float32')[None], cv2.INTER_LINEAR)[0]
            pixels[y[cleanup],x[cleanup]] = sample

    return Image.fromarray(pixels)


def save_embedded_image(texture):
    import io
    import json
    import struct
    from pathlib import Path

    # Replace the PNG in place in the GLB buffer layout, preserving all mesh
    # accessors, transforms, material settings, and texture coordinates.
    source = Path('source.glb').read_bytes()
    json_size = struct.unpack_from('<I', source, 12)[0]
    document = json.loads(source[20:20+json_size])
    binary = source[28+json_size:]
    views = document['bufferViews']
    image_view = views[document['images'][0]['bufferView']]
    start = image_view['byteOffset']
    end = start + image_view['byteLength']
    png = io.BytesIO()
    texture.save(png, format='PNG')
    payload = png.getvalue()
    padded = payload + bytes(-len(payload) % 4)
    delta = len(padded) - (end-start)
    for view in views:
        if view['byteOffset'] >= end:
            view['byteOffset'] += delta
    image_view['byteLength'] = len(payload)
    binary = binary[:start] + padded + binary[end:]
    document['buffers'][0]['byteLength'] = len(binary)
    header = json.dumps(document, separators=(',', ':')).encode()
    header += b' ' * (-len(header) % 4)
    output = struct.pack('<4sII', b'glTF', 2, 28+len(header)+len(binary))
    output += struct.pack('<I4s',len(header),b'JSON') + header
    output += struct.pack('<I4s',len(binary),b'BIN\0') + binary
    Path('out.glb').write_bytes(output)


if __name__ == '__main__':
    scene = trimesh.load('source.glb', process=False)
    save_embedded_image(paint_wheel(next(iter(scene.geometry.values()))))
