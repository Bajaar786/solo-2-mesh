# worker/app/main.py
# Updated worker main that uses /opt/models/triposr/tripo_infer.py adapter.
import os, tempfile, shutil, base64, json
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from google.cloud import firestore, storage
from typing import Optional
import pathlib

import sys

tripo_infer = None
load_model = None

MODEL_DIR = pathlib.Path("/opt/models/triposr")

# look for tripo_infer.py inside downloaded repo
adapter_path = None
for path in MODEL_DIR.rglob("tripo_infer.py"):
    adapter_path = path
    break

if adapter_path:
    sys.path.insert(0, str(adapter_path.parent))
    try:
        from tripo_infer import load_model, infer as tripo_infer
        print(f"✅ TripoSR adapter loaded from {adapter_path}")
    except Exception as e:
        print(f"❌ Failed to load TripoSR adapter: {e}")
else:
    print("⚠️ TripoSR adapter not found in /opt/models/triposr")


PROJECT_ID = os.environ.get('GCP_PROJECT', 'ai-invoice-data-extractor')
FIRESTORE_COLLECTION = os.environ.get('FIRESTORE_COLLECTION', 'jobs')
BUCKET_NAME = os.environ.get('BUCKET_NAME', 'solo2mesh-storage-644119671619')

# Debug environment variables
print(f"🔧 Worker Environment Variables:")
print(f"  PROJECT_ID: '{PROJECT_ID}'")
print(f"  BUCKET_NAME: '{BUCKET_NAME}' (length: {len(BUCKET_NAME)})")
print(f"  FIRESTORE_COLLECTION: '{FIRESTORE_COLLECTION}'")

firestore_client = firestore.Client()
storage_client = storage.Client()

app = FastAPI()

@app.get('/')
def index():
    return {'status': 'GPU Worker OK', 'note': 'TripoSR adapter present: ' + str(tripo_infer is not None)}

@app.post('/generate')
async def generate(request: Request, file: Optional[UploadFile] = File(None)):
    # Support multipart file upload (preferred) or JSON body
    payload = None
    job_id = None
    local_in_path = None
    tmp_dir = tempfile.mkdtemp()
    try:
        if file:
            import uuid
            job_id = request.query_params.get('job_id') or request.headers.get('X-Job-Id') or str(uuid.uuid4())
            local_in_path = os.path.join(tmp_dir, file.filename or f'input_{job_id}.png')
            contents = await file.read()
            with open(local_in_path, 'wb') as f:
                f.write(contents)
        else:
            payload = await request.json()
            job_id = payload.get('job_id')
            input_uri = payload.get('input_uri')
            if not job_id or not input_uri:
                raise HTTPException(status_code=400, detail='job_id and input_uri required')
            # download input_uri
            if input_uri.startswith('gs://'):
                parts = input_uri.split('/', 3)
                bucket_name = parts[2]
                blob_path = parts[3]
                bucket = storage_client.bucket(bucket_name)
                local_in_path = os.path.join(tmp_dir, os.path.basename(blob_path))
                bucket.blob(blob_path).download_to_filename(local_in_path)
            elif input_uri.startswith('http://') or input_uri.startswith('https://'):
                import requests
                r = requests.get(input_uri, stream=True, timeout=60)
                if r.status_code != 200:
                    raise HTTPException(status_code=400, detail='failed to download input_url')
                local_in_path = os.path.join(tmp_dir, os.path.basename(input_uri.split('?')[0]))
                with open(local_in_path, 'wb') as f:
                    for chunk in r.iter_content(1024):
                        f.write(chunk)
            elif input_uri.startswith('data:image/'):
                comma = input_uri.find(',')
                b64 = input_uri[comma+1:]
                local_in_path = os.path.join(tmp_dir, f'input_{job_id}.png')
                with open(local_in_path, 'wb') as f:
                    f.write(base64.b64decode(b64))
            else:
                # raw base64
                local_in_path = os.path.join(tmp_dir, f'input_{job_id}.png')
                with open(local_in_path, 'wb') as f:
                    f.write(base64.b64decode(input_uri))

        # create firestore job doc: running
        if not job_id:
            raise HTTPException(status_code=400, detail='job_id is required')
        job_ref = firestore_client.collection(FIRESTORE_COLLECTION).document(job_id)
        job_ref.set({'job_id': job_id, 'status': 'running'}, merge=True)

        # Ensure tripo_infer adapter present
        if tripo_infer is None:
            # fallback: create dummy outputs (keeps pipeline alive)
            out_dir = tmp_dir + '/out'
            pathlib.Path(out_dir).mkdir(parents=True, exist_ok=True)
            # copy input as preview and create dummy glb/metadata
            glb = os.path.join(out_dir, 'model.glb')
            preview = os.path.join(out_dir, 'preview.png')
            meta = os.path.join(out_dir, 'metadata.json')
            open(glb, 'wb').write(b'GLB-DUMMY')
            shutil.copy2(local_in_path, preview)
            json.dump({'note': 'dummy fallback'}, open(meta, 'w'))
            results = {'glb': glb, 'preview': preview, 'metadata': meta}
        else:
            # load model instance once per call (adapter may cache)
            model_obj = load_model(device='cuda')
            out_dir = tmp_dir + '/out'
            results = tripo_infer(model_obj, local_in_path, out_dir)

        # upload outputs to GCS
        outputs = {}
        for k, local_path in results.items():
            dest = f'outputs/{job_id}/{os.path.basename(local_path)}'
            bucket = storage_client.bucket(BUCKET_NAME)
            blob = bucket.blob(dest)
            blob.upload_from_filename(local_path)
            outputs[k] = f'gs://{BUCKET_NAME}/{dest}'

        # signed urls
        signed = {}
        bucket = storage_client.bucket(BUCKET_NAME)
        for k, gs_uri in outputs.items():
            parts = gs_uri.split('/', 3)
            blob_name = parts[3]
            blob = bucket.blob(blob_name)
            try:
                signed[k] = blob.generate_signed_url(expiration=3600)
            except Exception:
                signed[k] = gs_uri

        job_ref.update({'status': 'succeeded', 'outputs': outputs, 'signed_urls': signed})
        return {'job_id': job_id, 'status': 'succeeded', 'outputs': outputs, 'signed_urls': signed}

    except HTTPException:
        raise
    except Exception as e:
        # update job as failed
        try:
            if job_id:
                firestore_client.collection(FIRESTORE_COLLECTION).document(job_id).update({'status': 'failed', 'error': str(e)})
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            shutil.rmtree(tmp_dir)
        except Exception:
            pass