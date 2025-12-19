# Solo2Mesh Troubleshooting Guide

## Frontend Not Converting Images to 3D

If your frontend isn't converting images to 3D models, here are the most common issues and solutions:

### 1. **Incorrect API URL**

**Problem**: The frontend is trying to connect to the wrong API endpoint.

**Solution**: 
- Open your frontend application
- Check the "API URL" field at the top of the page
- Update it to match your actual deployed API URL
- Your API URL should look like: `https://solo2mesh-api-[PROJECT_ID]-[REGION].run.app`

**How to find your correct API URL**:
```bash
gcloud run services list --filter="solo2mesh-api"
```

### 2. **CORS Issues**

**Problem**: The API is rejecting requests from your frontend due to CORS policy.

**Solution**: Update the API's CORS configuration:
- Set the `FRONTEND_URL` environment variable when deploying the API:
```bash
gcloud run deploy solo2mesh-api \
  --image gcr.io/$PROJECT_ID/solo2mesh-api:latest \
  --set-env-vars FRONTEND_URL=https://your-frontend-url.run.app
```

### 3. **Worker Service Not Running**

**Problem**: The API can't communicate with the worker service.

**Solution**: 
- Check if the worker service is deployed and running:
```bash
gcloud run services list --filter="solo2mesh-worker"
```
- Update the `WORKER_URL` environment variable in the API:
```bash
gcloud run deploy solo2mesh-api \
  --image gcr.io/$PROJECT_ID/solo2mesh-api:latest \
  --set-env-vars WORKER_URL=https://your-worker-url.run.app
```

### 4. **Missing Environment Variables**

**Problem**: Required environment variables are not set.

**Solution**: Ensure these environment variables are set for your API service:
- `GCP_PROJECT`: Your Google Cloud project ID
- `BUCKET_NAME`: Your Cloud Storage bucket name
- `WORKER_URL`: Your worker service URL
- `FIRESTORE_COLLECTION`: Firestore collection name (default: "jobs")
- `FRONTEND_URL`: Your frontend URL (for CORS)

### 5. **Firestore/Storage Permissions**

**Problem**: The services don't have proper permissions to access Firestore or Cloud Storage.

**Solution**: Ensure your service accounts have the required roles:
- Storage Admin
- Firestore User
- Cloud Run Invoker

### 6. **Debug Steps**

1. **Use the Debug Tool**: Open `debug.html` in your frontend to test API connectivity
2. **Check Browser Console**: Open browser developer tools and check for error messages
3. **Check API Logs**: 
   ```bash
   gcloud logs read "resource.type=cloud_run_revision AND resource.labels.service_name=solo2mesh-api" --limit=50
   ```
4. **Check Worker Logs**:
   ```bash
   gcloud logs read "resource.type=cloud_run_revision AND resource.labels.service_name=solo2mesh-worker" --limit=50
   ```

### 7. **Test API Directly**

Test your API endpoints directly:

```bash
# Test API health
curl https://your-api-url.run.app/health

# Test file upload (replace with your API URL)
curl -X POST https://your-api-url.run.app/generate_mesh \
  -F "file=@test-image.jpg" \
  -F "style=default"
```

### 8. **Common Error Messages**

- **"CORS error"**: Update FRONTEND_URL environment variable
- **"API error: 500"**: Check API logs for internal server errors
- **"Connection failed"**: Verify API URL is correct and service is running
- **"Worker timeout"**: Worker service may be cold starting or overloaded

### 9. **Quick Fix Checklist**

- [ ] API service is deployed and running
- [ ] Worker service is deployed and running
- [ ] Frontend API URL matches deployed API URL
- [ ] CORS is configured for your frontend URL
- [ ] All environment variables are set correctly
- [ ] Service accounts have proper permissions
- [ ] Firestore and Cloud Storage are properly configured

If you're still having issues, check the browser console and service logs for specific error messages.