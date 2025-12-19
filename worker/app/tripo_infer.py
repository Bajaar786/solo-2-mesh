# /opt/models/triposr/tripo_infer.py
"""TripoSR inference adapter (PyTorch path).
- Exposes:
    load_model(device="cuda" or "cpu") -> model_instance
    infer(model_instance, input_image_path, out_dir) -> dict { "glb":..., "preview":..., "metadata":... }

Behavior:
- Tries to import a user-supplied `tripo_impl` from /opt/models/triposr that implements:
    load_model(device) and infer(model, image_path, out_dir)
  If present, it will use that.
- Otherwise, tries to detect common CLI scripts (inference.py / demo.py) and run them.
- After model produces outputs, ensures a .glb exists. If an OBJ is produced, converts OBJ->GLB using trimesh.
- Produces preview.png by copying the input image (Preview option P2).
"""
import os, sys, json, shutil, subprocess, pathlib, time
from typing import Tuple

MODEL_DIR = "/opt/models/triposr"

def load_model(device: str = "cuda"):
    """Load model helper. Prefer a user-provided tripo_impl module inside MODEL_DIR.
    If not found, return a CLI-fallback descriptor used by infer().
    """
    if MODEL_DIR not in sys.path:
        sys.path.insert(0, MODEL_DIR)
    try:
        import tripo_impl  # user-supplied module (recommended)
        model = tripo_impl.load_model(device=device)
        return model
    except Exception as e:
        # fallback to CLI mode
        return {"mode": "cli_fallback", "model_dir": MODEL_DIR, "device": device}

def _run_cli_candidate(script_path: str, input_image: str, out_dir: str) -> Tuple[int, str]:
    env = os.environ.copy()
    env.setdefault("DEVICE", "cuda")
    cmd = ["python3", script_path, "--input", input_image, "--output", out_dir]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=1800)
        out = proc.stdout.decode("utf-8", errors="ignore")
        return proc.returncode, out
    except Exception as e:
        return -1, str(e)

def _call_inference_cli(model_dir: str, input_image: str, out_dir: str) -> Tuple[int, str]:
    candidates = ["inference.py", "demo.py", "run_inference.py", "predict.py"]
    for s in candidates:
        p = os.path.join(model_dir, s)
        if os.path.exists(p):
            code, out = _run_cli_candidate(p, input_image, out_dir)
            return code, out
    return -1, f"No CLI script found in {model_dir}"

def _find_mesh_file(out_dir: str):
    """Search for .glb or .obj in out_dir; prefer glb"""
    glb = None
    obj = None
    for root, _, files in os.walk(out_dir):
        for f in files:
            if f.lower().endswith('.glb'):
                return os.path.join(root, f)
            if f.lower().endswith('.obj') and obj is None:
                obj = os.path.join(root, f)
    return obj

def _convert_obj_to_glb(obj_path: str, glb_out: str):
    """Convert OBJ -> GLB using trimesh. Requires trimesh and pygltflib.
    """
    try:
        import trimesh
        mesh = trimesh.load_mesh(obj_path, force='mesh')
        # export to glb bytes
        mesh.export(glb_out)
        return True
    except Exception as e:
        raise RuntimeError(f"OBJ->GLB conversion failed: {e}")

def infer(model_obj, input_image_path: str, out_dir: str) -> dict:
    pathlib.Path(out_dir).mkdir(parents=True, exist_ok=True)
    # If CLI fallback descriptor
    if isinstance(model_obj, dict) and model_obj.get('mode') == 'cli_fallback':
        code, out = _call_inference_cli(model_obj['model_dir'], input_image_path, out_dir)
        if code != 0:
            raise RuntimeError(f"CLI inference failed (code={code}): {out}")
        # find produced mesh
        mesh = _find_mesh_file(out_dir)
        if mesh is None:
            # maybe CLI produced OBJ somewhere; search for OBJ and convert
            # _find_mesh_file returns OBJ if no GLB found
            raise RuntimeError(f"No mesh produced by CLI. Output dir contents: {os.listdir(out_dir)}\nCLI output:\n{out}")
        # if found is .obj, convert to glb
        if mesh.lower().endswith('.obj'):
            glb_target = os.path.join(out_dir, 'model.glb')
            _convert_obj_to_glb(mesh, glb_target)
            mesh = glb_target
        # ensure preview is input image (P2)
        preview = os.path.join(out_dir, 'preview.png')
        if not os.path.exists(preview):
            shutil.copy2(input_image_path, preview)
        meta = {"inference_mode": "cli", "timestamp": int(time.time())}
        meta_path = os.path.join(out_dir, 'metadata.json')
        with open(meta_path, 'w') as f:
            json.dump(meta, f)
        return {"glb": mesh, "preview": preview, "metadata": meta_path}

    # If model_obj is a Python object with infer capability
    if hasattr(model_obj, 'infer'):
        res = model_obj.infer(input_image_path, out_dir)
        # Normalize to dict
        if isinstance(res, dict):
            # Ensure GLB exists or convert OBJ->GLB
            if 'glb' in res and os.path.exists(res['glb']):
                glb_path = res['glb']
            elif 'obj' in res and os.path.exists(res['obj']):
                glb_path = os.path.join(out_dir, 'model.glb')
                _convert_obj_to_glb(res['obj'], glb_path)
            else:
                raise RuntimeError('Model infer did not return glb or obj path')
            # preview handling
            preview = res.get('preview') or os.path.join(out_dir, 'preview.png')
            if not os.path.exists(preview):
                shutil.copy2(input_image_path, preview)
            meta_path = res.get('metadata') or os.path.join(out_dir, 'metadata.json')
            if not os.path.exists(meta_path):
                json.dump({"note": "generated"}, open(meta_path, 'w'))
            return {"glb": glb_path, "preview": preview, "metadata": meta_path}
    raise RuntimeError('No usable inference path found. Provide tripo_impl or an inference CLI in the model dir.')
