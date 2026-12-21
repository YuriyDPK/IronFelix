"""Fix zero corner frames on very acute triangles in generated Blender FBXs only."""

from pathlib import Path
import tempfile

import numpy as np
from io_scene_fbx import encode_bin, parse_fbx


def child(node, name):
    item, = (el for el in node.elems if el.id == name)
    return item


def values(node, name):
    return np.asarray(child(node, name).props[0])


def repair_geometry(mesh):
    # Blender emits direct per-corner tangents and indexed normals and UVs.
    # An acute angle can round to zero when MikkTSpace weights the corner.
    layers = [child(mesh, b'LayerElement' + k) for k in (b'Tangent', b'Binormal')]
    tangents, bitangents = [
        values(layer, key).reshape(-1, 3)
        for layer, key in zip(layers, (b'Tangents', b'Binormals'))
    ]
    bad = np.flatnonzero((np.linalg.norm(tangents, axis=1) < 1e-4) |
                         (np.linalg.norm(bitangents, axis=1) < 1e-4))
    if not bad.size:
        return 0
    idx = values(mesh, b'PolygonVertexIndex')
    assert idx.size == len(tangents) == len(bitangents)
    assert np.all((idx.reshape(-1, 3) < 0) == [False, False, True])
    n = child(mesh, b'LayerElementNormal')
    normals = values(n, b'Normals').reshape(-1, 3)[values(n, b'NormalsIndex')[bad]]
    uv_layer = child(mesh, b'LayerElementUV')
    tri = (bad // 3)[:, None] * 3 + np.arange(3)
    vi = idx[tri]
    points = values(mesh, b'Vertices').reshape(-1, 3)[np.where(vi < 0, ~vi, vi)]
    uv = values(uv_layer, b'UV').reshape(-1, 2)[values(uv_layer, b'UVIndex')[tri]]
    edges = points[:, 1:] - points[:, :1]
    delta = uv[:, 1:] - uv[:, :1]
    # Solve both derivatives in float64 using the original triangle, never a neighbour.
    basis = np.linalg.solve(delta, edges)
    t = basis[:, 0]
    t -= normals * (t * normals).sum(1, keepdims=True)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    b = np.cross(normals, t)
    b *= np.sign((b * basis[:, 1]).sum(1, keepdims=True))
    for src, dst in ((t, tangents), (b, bitangents)):
        assert np.allclose(np.linalg.norm(src, axis=1), 1, atol=1e-5)
        dst[bad] = src
    return len(bad)


def encode(node):
    # Rebuild the Blender FBX tree with the original property types.
    types = dict(B='bool', C='char', Z='int8', Y='int16', I='int32', L='int64',
                 F='float32', D='float64', R='bytes', S='string', i='int32_array',
                 l='int64_array', f='float32_array', d='float64_array',
                 b='bool_array', c='byte_array')
    out = encode_bin.FBXElem(node.id)
    for code, prop in zip(node.props_type, node.props, strict=True):
        getattr(out, 'add_' + types[chr(code)])(prop)
    out.elems.extend(encode(elem) for elem in node.elems)
    return out


def fix_export(path):
    path = Path(path)
    assert __debug__ and path.name.startswith('SM_Nev_') and path.suffix == '.fbx'
    root, version = parse_fbx.parse(str(path))
    visible, = (g for g in child(root, b'Objects').elems
                if g.id == b'Geometry' and not g.props[1].startswith(b'UCX_'))
    assert visible.props[1].split(b'\x00')[0].split(b'.')[0] == path.stem.encode()
    count = repair_geometry(visible)
    if count:
        with tempfile.TemporaryDirectory(dir=path.parent) as work:
            target = Path(work) / path.name
            with encode_bin.FBXElem.enable_multithreading_cm():
                tree = encode(root)
            encode_bin.write(str(target), tree, version)
            # Round trip before publishing. Includes all UCX hulls, indices, UVs and metadata.
            assert parse_fbx.parse(str(target)) == (root, version), path
            target.replace(path)
        print('CITY_FBX_FRAMES', path.stem, count, flush=True)
    return count
