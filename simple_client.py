"""
Simple Python client example for D-Sheet Piling API
Shows the basic workflow in minimal code with API key authentication
"""

import requests
from pathlib import Path

# Configuration
API_URL = "http://localhost:8000"
API_KEY = "Test"  # Change this!
input_file = "input/Tutorial-1.shi"

# Headers with API key
headers = {"Authorization": f"Bearer {API_KEY}"}

def simple_example():
    """Simple workflow: upload -> run -> download"""
    
    # Step 1: Upload file and start job
    print("1. Starting job...")
    with open(input_file, 'rb') as f:
        files = {'file': (Path(input_file).name, f)}
        response = requests.post(f"{API_URL}/run", files=files, headers=headers)
    
    if response.status_code != 200:
        print(f"Error: {response.text}")
        return
    
    job_data = response.json()
    job_id = job_data['job_id']
    print(f"   Job ID: {job_id}")
    print(f"   Status: {job_data['status']}")
    
    # Step 2: Download result (when ready)
    print("2. Downloading result...")
    response = requests.get(f"{API_URL}/result/{job_id}", headers=headers)
    
    if response.status_code == 200:
        # Check if it's a file download
        if 'application/octet-stream' in response.headers.get('content-type', ''):
            # Save the downloaded file
            output_file = f"result_{job_id}.shd"
            with open(output_file, 'wb') as f:
                f.write(response.content)
            print(f"   ✅ Downloaded: {output_file}")
        else:
            # It's a status message
            result = response.json()
            print(f"   Status: {result}")
    else:
        print(f"   Error: {response.text}")

if __name__ == "__main__":
    simple_example()
