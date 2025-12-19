// Configuration - Update this with your actual API URL
const DEFAULT_API_URL = 'https://solo2mesh-api-fodui4wlcq-ew.a.run.app';

function getApiUrl() {
    const inputUrl = document.getElementById('apiUrlInput')?.value?.trim();
    if (inputUrl) return inputUrl;
    
    // Check URL parameters
    if (window.location.search.includes('api_url=')) {
        return new URLSearchParams(window.location.search).get('api_url');
    }
    
    // Check global variable
    if (window.API_BASE_URL) return window.API_BASE_URL;
    
    return DEFAULT_API_URL;
}

let currentJobId = null;
let currentFile = null;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const imagePreview = document.getElementById('imagePreview');
const generateBtn = document.getElementById('generateBtn');
const statusDiv = document.getElementById('status');
const resultsDiv = document.getElementById('results');
const glbLink = document.getElementById('glbLink');
const previewImage = document.getElementById('previewImage');
const jobIdSpan = document.getElementById('jobId');

// Drag and drop functionality
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFileSelect(files[0]);
    }
});

// File input change
fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleFileSelect(e.target.files[0]);
    }
});

function handleFileSelect(file) {
    if (!file.type.startsWith('image/')) {
        showStatus('Please select an image file (JPEG, PNG, WebP)', 'error');
        return;
    }

    if (file.size > 10 * 1024 * 1024) { // 10MB limit
        showStatus('File too large. Maximum size is 10MB', 'error');
        return;
    }

    currentFile = file;
    
    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        imagePreview.src = e.target.result;
        imagePreview.style.display = 'block';
        generateBtn.disabled = false;
    };
    reader.readAsDataURL(file);
    
    showStatus('Image selected. Click "Generate 3D Model" to continue.', 'info');
}

async function generateMesh() {
    if (!currentFile) {
        showStatus('Please select an image first', 'error');
        return;
    }

    showStatus('🔄 Uploading image and starting 3D generation...', 'info');
    generateBtn.disabled = true;

    try {
        const API_BASE_URL = getApiUrl();
        console.log('Using API URL:', API_BASE_URL);
        console.log('File details:', {
            name: currentFile.name,
            size: currentFile.size,
            type: currentFile.type
        });

        const formData = new FormData();
        formData.append('file', currentFile);
        formData.append('style', 'default');

        const response = await fetch(`${API_BASE_URL}/generate_mesh`, {
            method: 'POST',
            body: formData
        });

        console.log('Response status:', response.status);
        console.log('Response headers:', Object.fromEntries(response.headers.entries()));

        if (!response.ok) {
            const errorText = await response.text();
            console.error('API error response:', errorText);
            throw new Error(`API error: ${response.status} - ${errorText}`);
        }

        const data = await response.json();
        console.log('API response:', data);
        
        if (data.job_id) {
            currentJobId = data.job_id;
            showStatus('✅ Job submitted! Processing your image...', 'info');
            checkJobStatus();
        } else {
            throw new Error('No job ID received');
        }

    } catch (error) {
        console.error('Generate mesh error:', error);
        showStatus(`Error: ${error.message}`, 'error');
        generateBtn.disabled = false;
    }
}

async function checkJobStatus() {
    if (!currentJobId) return;

    try {
        const API_BASE_URL = getApiUrl();
        console.log('Checking status for job:', currentJobId);
        console.log('Using API URL for status check:', API_BASE_URL);
        const response = await fetch(`${API_BASE_URL}/status/${currentJobId}`);
        
        if (!response.ok) {
            throw new Error(`Status check failed: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Status response:', data);

        if (data.status === 'succeeded') {
            showStatus('🎉 3D model generated successfully!', 'success');
            displayResults(data);
        } else if (data.status === 'running') {
            showStatus('🔄 Processing your image... (this may take a few minutes)', 'info');
            setTimeout(checkJobStatus, 5000); // Check again in 5 seconds
        } else if (data.status === 'failed') {
            showStatus(`❌ Generation failed: ${data.error || 'Unknown error'}`, 'error');
            generateBtn.disabled = false;
        } else if (data.status === 'queued') {
            showStatus('⏳ Job queued, waiting for processing...', 'info');
            setTimeout(checkJobStatus, 3000); // Check again in 3 seconds
        } else {
            console.warn('Unknown status:', data.status);
            showStatus(`Status: ${data.status}`, 'info');
            setTimeout(checkJobStatus, 5000);
        }

    } catch (error) {
        console.error('Status check error:', error);
        showStatus(`Error checking status: ${error.message}`, 'error');
        generateBtn.disabled = false;
    }
}

function displayResults(data) {
    jobIdSpan.textContent = currentJobId;
    
    // Set download links
    if (data.signed_urls && data.signed_urls.glb) {
        glbLink.href = data.signed_urls.glb;
        glbLink.textContent = 'Download 3D Model (GLB)';
    } else if (data.outputs && data.outputs.glb) {
        glbLink.href = data.outputs.glb;
        glbLink.textContent = 'Download 3D Model (GLB)';
    }
    
    // Set preview image
    if (data.signed_urls && data.signed_urls.preview) {
        previewImage.src = data.signed_urls.preview;
    } else if (data.outputs && data.outputs.preview) {
        previewImage.src = data.outputs.preview;
    }
    
    resultsDiv.style.display = 'block';
    generateBtn.disabled = false;
}

function showStatus(message, type) {
    statusDiv.textContent = message;
    statusDiv.className = `status ${type}`;
    statusDiv.style.display = 'block';
}

function clearForm() {
    currentFile = null;
    currentJobId = null;
    fileInput.value = '';
    imagePreview.style.display = 'none';
    generateBtn.disabled = true;
    statusDiv.style.display = 'none';
    resultsDiv.style.display = 'none';
    showStatus('Select an image to generate a 3D model', 'info');
}

// Initialize
function initializeApp() {
    // Set default API URL in input field
    const apiUrlInput = document.getElementById('apiUrlInput');
    if (apiUrlInput) {
        apiUrlInput.value = DEFAULT_API_URL;
    }
    
    showStatus('Select an image to generate a 3D model', 'info');
}

// Initialize when DOM is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeApp);
} else {
    initializeApp();
}