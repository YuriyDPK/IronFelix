"""Small correction for the tangent basis of Blender's acute triangles. No mesh edits in UE."""

import hashlib
from fbx_frames import fix_export


def finish(record, path):
    count = fix_export(path)
    if count:
        record["hash"] = hashlib.sha256(
            (record["hash"] + "-fbx-frames1").encode()
        ).hexdigest()
        record["corrected_frames"] = count
    record["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
