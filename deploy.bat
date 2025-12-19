@echo off
REM Solo2Mesh Deployment Script for Windows
REM This script helps deploy the Solo2Mesh application with proper configuration

echo 🚀 Solo2Mesh Deployment Script
echo ==================================

REM Check if gcloud is installed
where gcloud >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ gcloud CLI is required but not installed.
    exit /b 1
)

REM Get project ID
for /f "tokens=*" %%i in ('gcloud config get-value project 2^>nul') do set PROJECT_ID=%%i
if "%PROJECT_ID%"=="" (
    echo ❌ No project set. Run: gcloud config set project YOUR_PROJECT_ID
    exit /b 1
)

echo 📋 Project ID: %PROJECT_ID%

REM Set default values
if "%REGION%"=="" set REGION=europe-west1
if "%BUCKET_NAME%"=="" set BUCKET_NAME=solo2mesh-%PROJECT_ID%

echo 🔧 Configuration:
echo   Region: %REGION%
echo   Bucket: %BUCKET_NAME%

REM Prompt for HuggingFace token if not set
if "%HF_TOKEN%"=="" (
    echo ⚠️  HuggingFace token not set. This is required for model download.
    set /p HF_TOKEN="Enter your HuggingFace token (or press Enter to skip): "
)

REM Enable required APIs
echo 🔌 Enabling required APIs...
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable storage.googleapis.com
gcloud services enable firestore.googleapis.com

REM Create bucket if it doesn't exist
echo 🪣 Creating storage bucket...
gsutil ls -b gs://%BUCKET_NAME% >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    gsutil mb -l %REGION% gs://%BUCKET_NAME%
    echo ✅ Bucket created: gs://%BUCKET_NAME%
) else (
    echo ℹ️  Bucket already exists: gs://%BUCKET_NAME%
)

REM Build images
echo 🏗️  Building images...
if not "%HF_TOKEN%"=="" (
    gcloud builds submit --config cloudbuild.yaml --substitutions=_HF_TOKEN="%HF_TOKEN%"
) else (
    echo ⚠️  Building without HuggingFace token - model download may fail
    gcloud builds submit --config cloudbuild.yaml
)

REM Deploy API
echo 🚀 Deploying API service...
gcloud run deploy solo2mesh-api --image gcr.io/%PROJECT_ID%/solo2mesh-api:latest --region=%REGION% --platform=managed --allow-unauthenticated --set-env-vars GCP_PROJECT=%PROJECT_ID%,BUCKET_NAME=%BUCKET_NAME%,FIRESTORE_COLLECTION=jobs

REM Get API URL
for /f "tokens=*" %%i in ('gcloud run services describe solo2mesh-api --region=%REGION% --format="value(status.url)"') do set API_URL=%%i
echo ✅ API deployed: %API_URL%

REM Deploy Worker
echo 🚀 Deploying Worker service...
gcloud run deploy solo2mesh-worker --image gcr.io/%PROJECT_ID%/solo2mesh-worker:latest --region=%REGION% --platform=managed --allow-unauthenticated --concurrency=1 --cpu=4 --memory=20Gi --min-instances=0 --max-instances=2 --set-env-vars GCP_PROJECT=%PROJECT_ID%,BUCKET_NAME=%BUCKET_NAME%,FIRESTORE_COLLECTION=jobs

REM Get Worker URL
for /f "tokens=*" %%i in ('gcloud run services describe solo2mesh-worker --region=%REGION% --format="value(status.url)"') do set WORKER_URL=%%i
echo ✅ Worker deployed: %WORKER_URL%

REM Update API with Worker URL
echo 🔗 Updating API with Worker URL...
gcloud run deploy solo2mesh-api --image gcr.io/%PROJECT_ID%/solo2mesh-api:latest --region=%REGION% --platform=managed --allow-unauthenticated --set-env-vars GCP_PROJECT=%PROJECT_ID%,BUCKET_NAME=%BUCKET_NAME%,FIRESTORE_COLLECTION=jobs,WORKER_URL=%WORKER_URL%

REM Deploy Frontend
echo 🚀 Deploying Frontend service...
gcloud run deploy solo2mesh-frontend --image gcr.io/%PROJECT_ID%/solo2mesh-frontend:latest --region=%REGION% --platform=managed --allow-unauthenticated

REM Get Frontend URL
for /f "tokens=*" %%i in ('gcloud run services describe solo2mesh-frontend --region=%REGION% --format="value(status.url)"') do set FRONTEND_URL=%%i
echo ✅ Frontend deployed: %FRONTEND_URL%

REM Update API with Frontend URL for CORS
echo 🔗 Updating API CORS configuration...
gcloud run deploy solo2mesh-api --image gcr.io/%PROJECT_ID%/solo2mesh-api:latest --region=%REGION% --platform=managed --allow-unauthenticated --set-env-vars GCP_PROJECT=%PROJECT_ID%,BUCKET_NAME=%BUCKET_NAME%,FIRESTORE_COLLECTION=jobs,WORKER_URL=%WORKER_URL%,FRONTEND_URL=%FRONTEND_URL%

echo.
echo 🎉 Deployment Complete!
echo ========================
echo Frontend URL: %FRONTEND_URL%
echo API URL: %API_URL%
echo Worker URL: %WORKER_URL%
echo.
echo 📝 Next Steps:
echo 1. Open your frontend: %FRONTEND_URL%
echo 2. The API URL should be automatically configured
echo 3. Upload an image to test the 3D conversion
echo.
echo 🔧 If you have issues:
echo 1. Check the troubleshooting guide: TROUBLESHOOTING.md
echo 2. Use the debug tool: %FRONTEND_URL%/debug.html
echo 3. Check logs: gcloud logs read --filter="resource.type=cloud_run_revision"

pause