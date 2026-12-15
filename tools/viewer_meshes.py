# /// script
# dependencies = ["trimesh==5.2.5", "meshoptimizer==0.2.30a0", "scipy"]
# ///
"""Generate lightweight display meshes with 'uv run tools/viewer_meshes.py'."""

from pathlib import Path

import meshoptimizer as opt
import numpy as np
import trimesh


MESHES = Path(__file__).resolve().parents[1] / "src/dieter_description/meshes"
OUTPUT = MESHES / "viewer"


def face_budget(name):
    if name == "base_link_0.stl":
        return None  # Retain the deck hole pattern.
    if name.startswith(("lidar_link_", "camera_link_")):
        return 4000
    if name.endswith("_hub.stl"):
        return 30000  # Preserve the clamping gap and shaft.
    if name.endswith("_motor.stl"):
        return 10000
    if name.endswith("_rim.stl"):
        return 12000
    if "_wheel_" in name:
        return 10000
    if name.endswith("_tyre.stl"):
        return 8000
    return 5000


def simplify(mesh, budget):
    # The sensor STLs are cut through faces. Lock their shared edges to
    # prevent cracks. Use original vertex positions and bound error in metres.
    vertices = np.ascontiguousarray(mesh.vertices, dtype=np.float32)
    indices = np.ascontiguousarray(mesh.faces, dtype=np.uint32).ravel()
    result = np.empty_like(indices)
    count = opt.simplify(
        result, indices, vertices,
        target_index_count=3 * budget,
        target_error=0.00010,
        options=opt.SIMPLIFY_LOCK_BORDER | opt.SIMPLIFY_ERROR_ABSOLUTE,
    )
    return trimesh.Trimesh(vertices, result[:count].reshape(-1, 3), process=False)


def main():
    for path in sorted(MESHES.rglob("*.stl")):
        if OUTPUT in path.parents:
            continue
        out = OUTPUT / path.relative_to(MESHES)
        budget = face_budget(path.name)
        if budget is None or path.stat().st_size <= 84 + 50 * budget * 1.5:
            out.unlink(missing_ok=True)
            continue
        mesh = trimesh.load_mesh(path)
        reduced = simplify(mesh, budget)
        reduced.remove_unreferenced_vertices()
        if (len(reduced.faces) >= len(mesh.faces)
                or np.max(np.abs(mesh.bounds - reduced.bounds)) > 0.00015
                or abs(reduced.area / mesh.area - 1) > 0.02
                or (mesh.is_watertight and not reduced.is_watertight)):
            print(f"{path.name}: retaining original geometry")
            out.unlink(missing_ok=True)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        reduced.export(out)
        print(f"{out.relative_to(OUTPUT)}: {len(mesh.faces)} -> {len(reduced.faces)}")


if __name__ == "__main__":
    main()
