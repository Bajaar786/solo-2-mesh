import os
import subprocess
import pathlib
from huggingface_hub import snapshot_download, login

def main():
    repo_url = "https://github.com/VAST-AI-Research/TripoSR.git"
    local_dir = "/opt/models/triposr"
    
    pathlib.Path(local_dir).mkdir(parents=True, exist_ok=True)

    print("Cloning TripoSR GitHub repo...")
    subprocess.run(["git", "clone", "--depth", "1", repo_url, local_dir], check=True)
    print("TripoSR repo cloned to", local_dir)

    # Download model weights if HuggingFace token is provided
    hf_token = os.environ.get("HUGGINGFACE_TOKEN")
    if hf_token and hf_token.strip():
        try:
            print("HuggingFace token found, downloading model weights...")
            
            # Login to HuggingFace
            login(token=hf_token)
            
            # Download TripoSR model weights
            model_dir = os.path.join(local_dir, "model_weights")
            pathlib.Path(model_dir).mkdir(parents=True, exist_ok=True)
            
            # Download from HuggingFace Hub
            # Note: Replace with actual TripoSR model repo if different
            snapshot_download(
                repo_id="stabilityai/TripoSR",  # This might need to be adjusted
                local_dir=model_dir,
                token=hf_token,
                ignore_patterns=["*.git*", "README.md", "*.txt"]
            )
            
            print(f"✅ Model weights downloaded to {model_dir}")
            
        except Exception as e:
            print(f"⚠️ Failed to download model weights: {e}")
            print("Continuing without pre-downloaded weights - model will download at runtime")
    else:
        print("⚠️ No HuggingFace token provided - model will download at runtime (slower)")
        print("To pre-download model, provide HUGGINGFACE_TOKEN build argument")

if __name__ == "__main__":
    main()
