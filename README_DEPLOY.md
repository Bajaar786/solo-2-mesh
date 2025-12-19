SOLO2MESH - Quick deploy notes
-----------------------------

1) Build & Push images (Cloud Build)
   gcloud builds submit --config cloudbuild.yaml --substitutions=_HF_TOKEN="YOUR_HF_TOKEN"

2) Create bucket, enable APIs:
   gcloud services enable run.googleapis.com pubsub.googleapis.com firestore.googleapis.com cloudbuild.googleapis.com
   gsutil mb -l europe-west1 gs://<BUCKET_NAME>

3) Deploy API (no GPU):
   gcloud run deploy solo2mesh-api --image gcr.io/$PROJECT_ID/solo2mesh-api:latest --region=europe-west1 --platform=managed --allow-unauthenticated --set-env-vars GCP_PROJECT=$PROJECT_ID,BUCKET_NAME=<BUCKET_NAME>,PUBSUB_TOPIC=solo2mesh-jobs,FIRESTORE_COLLECTION=jobs

4) Deploy worker (GPU) - may require gcloud beta and specific flags
   gcloud beta run deploy solo2mesh-worker --image gcr.io/$PROJECT_ID/solo2mesh-worker:latest --region=europe-west1 --platform=managed --allow-unauthenticated --concurrency=1 --cpu=4 --memory=20Gi --min-instances=0 --max-instances=2 --set-env-vars GCP_PROJECT=$PROJECT_ID,BUCKET_NAME=<BUCKET_NAME>,FIRESTORE_COLLECTION=jobs --service-account=<WORKER_SA_EMAIL> --gpu-type=nvidia-tesla-l4 --gpu-count=1

5) Create Pub/Sub topic and subscription (push to worker)
   gcloud pubsub topics create solo2mesh-jobs
   # after worker URL known e.g. https://solo2mesh-worker-...a.run.app/_pubsub/push
   gcloud pubsub subscriptions create solo2mesh-jobs-sub --topic=solo2mesh-jobs --push-endpoint="https://<WORKER_URL>/_pubsub/push" --push-auth-service-account=<PUBSUB_SA_EMAIL>

6) IAM: ensure service accounts have the required roles (storage admin / firestore user / run.invoker for Pub/Sub push)

Notes:
- The worker Dockerfile attempts to download the HuggingFace repo at build-time when _HF_TOKEN is supplied to Cloud Build.
- Replace the DummyModel in worker/app/triposr_loader.py with the real TripoSR model load + inference code.
