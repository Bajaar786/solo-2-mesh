# Model Download Information

## How Model Download Works

### 🏗️ **During Build Time (Google Cloud Build)**

When you provide a HuggingFace token, the model is downloaded **during the Docker image build process** on Google's servers, not on your local machine.

**Process:**
1. You run the deployment script with your HF token
2. Google Cloud Build creates the Docker image on their servers
3. The model (several GB) is downloaded and embedded in the Docker image
4. The final image is stored in Google Container Registry
5. When Cloud Run starts your service, the model is already available

**Storage Requirements:**
- ❌ **Your local machine**: No storage needed
- ✅ **Google Cloud Build**: Handles the download (free tier: 120 build-minutes/day)
- ✅ **Container Registry**: Stores the final image (you pay for storage)
- ✅ **Cloud Run**: Runs the pre-built image with embedded model

### 🚀 **Runtime Behavior**

**With HF Token (Recommended):**
- ✅ Model is pre-downloaded in the Docker image
- ✅ Faster startup (no download delay)
- ✅ More reliable (no network dependency at runtime)
- ✅ Better user experience

**Without HF Token:**
- ⚠️ Model downloads at runtime (first request)
- ⚠️ Slower first response (several minutes)
- ⚠️ Potential timeout issues
- ⚠️ Network dependency

### 💰 **Cost Implications**

**Build Time:**
- Model download happens during build (free tier usually sufficient)
- Larger Docker image stored in Container Registry (~$0.10/GB/month)

**Runtime:**
- No additional download costs
- Faster cold starts = less compute time = lower costs

### 🔧 **How to Use**

**Option 1: With HF Token (Recommended)**
```bash
# Set your token
export HF_TOKEN="your_huggingface_token_here"

# Run deployment (Windows)
deploy.bat

# Or Linux/Mac
./deploy.sh
```

**Option 2: Without Token**
```bash
# Just run deployment
deploy.bat  # or ./deploy.sh
```

### 📊 **Model Size Information**

- **TripoSR Model**: ~2-4 GB
- **Total Docker Image**: ~8-12 GB (includes CUDA, PyTorch, etc.)
- **Download Time**: 5-15 minutes during build
- **Storage Cost**: ~$1-2/month for the container image

### 🎯 **Recommendation**

**Use the HF token** - it's worth it for:
- Better user experience
- More reliable service
- Faster responses
- Lower runtime costs

The model downloads to Google's servers during build time, so you don't need any local storage space!