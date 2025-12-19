# Solo2Mesh (OneShot3D) - Single Image -> 3D Mesh (Cloud Run GPU)

This repository contains a two-service design for the Cloud Run GPU Hackathon:

- `api/` : lightweight FastAPI service to accept uploads, store inputs in Cloud Storage,
           create a Firestore job document and publish a Pub/Sub message.
- `worker/`: GPU-enabled FastAPI service that receives Pub/Sub push requests, runs
             TripoSR inference (placeholder in code), saves outputs to Cloud Storage,
             and updates Firestore job status.

This zip contains working scaffolding and a build pipeline (cloudbuild.yaml) that
downloads TripoSR model from HuggingFace at image build time (requires a HuggingFace token).

Replace the placeholder DummyModel with the real TripoSR model loading/inference logic.

See README_DEPLOY.md for quick deployment instructions.
