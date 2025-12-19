# worker/app/mesh_export.py
import os
from google.cloud import storage

storage_client = storage.Client()
BUCKET = os.environ.get('BUCKET_NAME', '<YOUR_BUCKET>')

def upload_file(local_path, dest_path):
    bucket = storage_client.bucket(BUCKET)
    blob = bucket.blob(dest_path)
    blob.upload_from_filename(local_path)
    return f"gs://{BUCKET}/{dest_path}"
