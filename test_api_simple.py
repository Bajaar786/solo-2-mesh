import requests
import json

# Test the API endpoint
api_url = "https://solo2mesh-api-fodui4wlcq-ew.a.run.app"

print("Testing API health...")
try:
    response = requests.get(f"{api_url}/health")
    print(f"Health check: {response.status_code} - {response.json()}")
except Exception as e:
    print(f"Health check failed: {e}")

print("\nTesting generate_mesh endpoint...")
try:
    # Test with empty request first
    response = requests.post(f"{api_url}/generate_mesh", json={})
    print(f"Generate mesh (empty): {response.status_code}")
    if response.status_code != 200:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Generate mesh test failed: {e}")

print("\nTesting with form data...")
try:
    # Test with form data
    files = {'file': ('test.txt', b'test content', 'text/plain')}
    data = {'style': 'default'}
    response = requests.post(f"{api_url}/generate_mesh", files=files, data=data)
    print(f"Generate mesh (form): {response.status_code}")
    if response.status_code != 200:
        print(f"Response: {response.text[:500]}")
    else:
        print(f"Success: {response.json()}")
except Exception as e:
    print(f"Form data test failed: {e}")