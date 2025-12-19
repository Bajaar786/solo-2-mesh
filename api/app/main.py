# api/app/main.py
import os
import uuid
import json
import requests
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from google.cloud import storage, firestore
from datetime import datetime

PROJECT_ID = os.environ.get("GCP_PROJECT", "ai-invoice-data-extractor")
BUCKET = os.environ.get("BUCKET_NAME", "solo2mesh-storage-644119671619")
WORKER_URL = os.environ.get("WORKER_URL", "https://solo2mesh-worker-fodui4wlcq-ew.a.run.app")
FIRESTORE_COLLECTION = os.environ.get("FIRESTORE_COLLECTION", "jobs")

# Debug environment variables
print(f"🔧 Environment Variables:")
print(f"  PROJECT_ID: '{PROJECT_ID}'")
print(f"  BUCKET: '{BUCKET}' (length: {len(BUCKET)})")
print(f"  WORKER_URL: '{WORKER_URL}'")
print(f"  FIRESTORE_COLLECTION: '{FIRESTORE_COLLECTION}'")

storage_client = storage.Client()
firestore_client = firestore.Client()

app = FastAPI()

# Add CORS middleware
FRONTEND_URL = os.environ.get("FRONTEND_URL", "https://solo2mesh-frontend-fodui4wlcq-ew.a.run.app")
print(f"🔧 CORS Configuration - Frontend URL: {FRONTEND_URL}")

# More permissive CORS for debugging
allowed_origins = [
    FRONTEND_URL,
    "https://solo2mesh-frontend-fodui4wlcq-ew.a.run.app",  # Current frontend URL
    "http://localhost:3000", 
    "http://localhost:8080", 
    "http://127.0.0.1:3000", 
    "http://127.0.0.1:8080"
]

print(f"🔧 Allowed origins: {allowed_origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for debugging
    allow_credentials=False,  # Set to False when using allow_origins=["*"]
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],  # Allows all headers
)

def upload_blob(local_path, destination_blob_name):
    bucket = storage_client.bucket(BUCKET)
    blob = bucket.blob(destination_blob_name)
    blob.upload_from_filename(local_path)
    return f"gs://{BUCKET}/{destination_blob_name}"

@app.get("/")
def read_root():
    return {"message": "SOLO2MESH API is running", "status": "healthy"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/generate_mesh")
async def generate_mesh(file: UploadFile = File(None), image_url: str = Form(None), style: str = Form('default')):
    """Accepts either multipart file upload or an image URL (form field).
       We upload the image to GCS and then call the worker HTTP endpoint with the image_url.
    """

    if not file and not image_url:
        raise HTTPException(status_code=400, detail="Provide either a file upload or image_url")
    job_id = str(uuid.uuid4())
    
    if file:
        # Validate file type
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp']
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail=f"File type {file.content_type} not supported. Use: {', '.join(allowed_types)}")
        
        input_key = f"inputs/{job_id}/{file.filename}"
        tmp_path = f"/tmp/{job_id}_{file.filename}"
        with open(tmp_path, "wb") as f:
            content = await file.read()
            # Check file size (e.g., 10MB limit)
            if len(content) > 10 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="File too large. Maximum size is 10MB")
            f.write(content)
        gs_uri = upload_blob(tmp_path, input_key)
        # Clean up temp file
        os.unlink(tmp_path)
    else:
        # image_url provided
        gs_uri = image_url

    job_doc = {
        "job_id": job_id,
        "status": "queued",
        "created_at": datetime.utcnow(),
        "input_uri": gs_uri,
        "style": style,
    }
    firestore_client.collection(FIRESTORE_COLLECTION).document(job_id).set(job_doc)

    # Call worker HTTP endpoint - FIXED ENDPOINT
    payload = {
        "job_id": job_id,
        "input_uri": gs_uri,
        "style": style
    }
    
    try:
        # Use the correct worker endpoint
        resp = requests.post(f"{WORKER_URL}/generate", json=payload, timeout=3600)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        # Handle timeout specifically
        firestore_client.collection(FIRESTORE_COLLECTION).document(job_id).update({
            "status": "failed", 
            "error": "Worker request timed out"
        })
        raise HTTPException(status_code=504, detail="Worker timeout")
    except Exception as e:
        firestore_client.collection(FIRESTORE_COLLECTION).document(job_id).update({
            "status": "failed",
            "error": str(e)
        })
        raise HTTPException(status_code=500, detail=f"Worker call failed: {e}")

    return {"job_id": job_id, "status": "submitted"}

@app.get("/status/{job_id}")
def status(job_id: str):
    doc = firestore_client.collection(FIRESTORE_COLLECTION).document(job_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="job not found")
    data = doc.to_dict()
    
    # create signed URLs for outputs if present
    if "outputs" in data:
        bucket = storage_client.bucket(BUCKET)
        signed = {}
        for k, path in data["outputs"].items():
            # path is gs://bucket/...
            if path.startswith("gs://"):
                parts = path.split("/", 3)
                if len(parts) >= 4:
                    blob_name = parts[3]
                    blob = bucket.blob(blob_name)
                    try:
                        signed[k] = blob.generate_signed_url(expiration=3600)
                    except Exception:
                        signed[k] = path
            else:
                signed[k] = path
        data["signed_urls"] = signed
    
    return data
