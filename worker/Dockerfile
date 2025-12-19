# worker/Dockerfile
FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PORT=8080

# Accept HuggingFace token as build argument
ARG HUGGINGFACE_TOKEN
ENV HUGGINGFACE_TOKEN=$HUGGINGFACE_TOKEN

# Install Python + system dependencies including build tools
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    git \
    build-essential \
    cmake \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy ALL app files first
COPY app .

# Install requirements
RUN python3 -m pip install --upgrade pip setuptools wheel
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install torch torchvision torchaudio huggingface_hub google-cloud-storage

# Install torchmcubes with build tools available
# RUN pip install --no-cache-dir torchmcubes

# Create model folder
RUN mkdir -p /opt/models/triposr

# Clone TripoSR GitHub repo and download model weights (using your download_model.py)
RUN python3 download_model.py

# Try to install TripoSR as package, but continue if it fails
RUN cd /opt/models/triposr && (pip install -e . || echo "TripoSR package install failed, will use direct imports")

# Install TripoSR dependencies (since we can't install as package)
RUN pip install --no-cache-dir rembg[gpu] kiui

# Copy adapter files to model directory
RUN cp tripo_infer.py /opt/models/triposr/
RUN cp tripo_impl.py /opt/models/triposr/

# Expose port (dynamic)
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port $PORT"]