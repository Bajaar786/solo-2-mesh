#!/bin/bash

# Solo2Mesh Deployment Script
# This script helps deploy the Solo2Mesh application with proper configuration

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Solo2Mesh Deployment Script${NC}"
echo "=================================="

# Check if required tools are installed
command -v gcloud >/dev/null 2>&1 || { echo -e "${RED}❌ gcloud CLI is required but not installed.${NC}" >&2; exit 1; }

# Get project ID
PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
if [ -z "$PROJECT_ID" ]; then
    echo -e "${RED}❌ No project set. Run: gcloud config set project YOUR_PROJECT_ID${NC}"
    exit 1
fi

echo -e "${GREEN}📋 Project ID: $PROJECT_ID${NC}"

# Set default values
REGION=${REGION:-"europe-west1"}
BUCKET_NAME=${BUCKET_NAME:-"solo2mesh-$PROJECT_ID"}
HF_TOKEN=${HF_TOKEN:-""}

echo -e "${YELLOW}🔧 Configuration:${NC}"
echo "  Region: $REGION"
echo "  Bucket: $BUCKET_NAME"

# Prompt for HuggingFace token if not set
if [ -z "$HF_TOKEN" ]; then
    echo -e "${YELLOW}⚠️  HuggingFace token not set. This is required for model download.${NC}"
    read -p "Enter your HuggingFace token (or press Enter to skip): " HF_TOKEN
fi

# Enable required APIs
echo -e "${GREEN}🔌 Enabling required APIs...${NC}"
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable storage.googleapis.com
gcloud services enable firestore.googleapis.com

# Create bucket if it doesn't exist
echo -e "${GREEN}🪣 Creating storage bucket...${NC}"
if ! gsutil ls -b gs://$BUCKET_NAME >/dev/null 2>&1; then
    gsutil mb -l $REGION gs://$BUCKET_NAME
    echo -e "${GREEN}✅ Bucket created: gs://$BUCKET_NAME${NC}"
else
    echo -e "${YELLOW}ℹ️  Bucket already exists: gs://$BUCKET_NAME${NC}"
fi

# Build images
echo -e "${GREEN}🏗️  Building images...${NC}"
if [ -n "$HF_TOKEN" ]; then
    gcloud builds submit --config cloudbuild.yaml --substitutions=_HF_TOKEN="$HF_TOKEN"
else
    echo -e "${YELLOW}⚠️  Building without HuggingFace token - model download may fail${NC}"
    gcloud builds submit --config cloudbuild.yaml
fi

# Deploy API
echo -e "${GREEN}🚀 Deploying API service...${NC}"
gcloud run deploy solo2mesh-api \
    --image gcr.io/$PROJECT_ID/solo2mesh-api:latest \
    --region=$REGION \
    --platform=managed \
    --allow-unauthenticated \
    --set-env-vars GCP_PROJECT=$PROJECT_ID,BUCKET_NAME=$BUCKET_NAME,FIRESTORE_COLLECTION=jobs

# Get API URL
API_URL=$(gcloud run services describe solo2mesh-api --region=$REGION --format="value(status.url)")
echo -e "${GREEN}✅ API deployed: $API_URL${NC}"

# Deploy Worker
echo -e "${GREEN}🚀 Deploying Worker service...${NC}"
gcloud run deploy solo2mesh-worker \
    --image gcr.io/$PROJECT_ID/solo2mesh-worker:latest \
    --region=$REGION \
    --platform=managed \
    --allow-unauthenticated \
    --concurrency=1 \
    --cpu=4 \
    --memory=20Gi \
    --min-instances=0 \
    --max-instances=2 \
    --set-env-vars GCP_PROJECT=$PROJECT_ID,BUCKET_NAME=$BUCKET_NAME,FIRESTORE_COLLECTION=jobs

# Get Worker URL
WORKER_URL=$(gcloud run services describe solo2mesh-worker --region=$REGION --format="value(status.url)")
echo -e "${GREEN}✅ Worker deployed: $WORKER_URL${NC}"

# Update API with Worker URL
echo -e "${GREEN}🔗 Updating API with Worker URL...${NC}"
gcloud run deploy solo2mesh-api \
    --image gcr.io/$PROJECT_ID/solo2mesh-api:latest \
    --region=$REGION \
    --platform=managed \
    --allow-unauthenticated \
    --set-env-vars GCP_PROJECT=$PROJECT_ID,BUCKET_NAME=$BUCKET_NAME,FIRESTORE_COLLECTION=jobs,WORKER_URL=$WORKER_URL

# Deploy Frontend
echo -e "${GREEN}🚀 Deploying Frontend service...${NC}"
gcloud run deploy solo2mesh-frontend \
    --image gcr.io/$PROJECT_ID/solo2mesh-frontend:latest \
    --region=$REGION \
    --platform=managed \
    --allow-unauthenticated

# Get Frontend URL
FRONTEND_URL=$(gcloud run services describe solo2mesh-frontend --region=$REGION --format="value(status.url)")
echo -e "${GREEN}✅ Frontend deployed: $FRONTEND_URL${NC}"

# Update API with Frontend URL for CORS
echo -e "${GREEN}🔗 Updating API CORS configuration...${NC}"
gcloud run deploy solo2mesh-api \
    --image gcr.io/$PROJECT_ID/solo2mesh-api:latest \
    --region=$REGION \
    --platform=managed \
    --allow-unauthenticated \
    --set-env-vars GCP_PROJECT=$PROJECT_ID,BUCKET_NAME=$BUCKET_NAME,FIRESTORE_COLLECTION=jobs,WORKER_URL=$WORKER_URL,FRONTEND_URL=$FRONTEND_URL

echo ""
echo -e "${GREEN}🎉 Deployment Complete!${NC}"
echo "========================"
echo -e "${GREEN}Frontend URL: $FRONTEND_URL${NC}"
echo -e "${GREEN}API URL: $API_URL${NC}"
echo -e "${GREEN}Worker URL: $WORKER_URL${NC}"
echo ""
echo -e "${YELLOW}📝 Next Steps:${NC}"
echo "1. Open your frontend: $FRONTEND_URL"
echo "2. The API URL should be automatically configured"
echo "3. Upload an image to test the 3D conversion"
echo ""
echo -e "${YELLOW}🔧 If you have issues:${NC}"
echo "1. Check the troubleshooting guide: TROUBLESHOOTING.md"
echo "2. Use the debug tool: $FRONTEND_URL/debug.html"
echo "3. Check logs: gcloud logs read --filter=\"resource.type=cloud_run_revision\""