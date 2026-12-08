"""Lab: lift run 1 pictures to meshes with the TRELLIS.2 graph (ComfyUI 0.34 from labs/trellis-comfy/launch.sh on :8288).

    venv/bin/python labs/art-service/mesh.py <out dir> <picture> [<picture> ...]"""
import shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "trellis-comfy"))
from run import COMFY, graph, submit

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for picture in map(Path, sys.argv[2:]):
        name = "artservice-" + picture.name
        shutil.copy(picture, COMFY / "input" / name)
        history, seconds = submit(graph(name, 42))
        files = [f for o in history["outputs"].values() for v in o.values() if isinstance(v, list) for f in v]
        glb = next((f for f in files if isinstance(f, dict) and f.get("filename", "").endswith(".glb")), None)
        if glb:
            shutil.copy(COMFY / "output" / glb.get("subfolder", "") / glb["filename"], out / (picture.stem + ".glb"))
        print(picture.stem, history["status"]["status_str"], seconds, "s", flush=True)
