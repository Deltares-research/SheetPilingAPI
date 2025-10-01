# SheetPilingAPI

A FastAPI-based web service for running D-Sheet Piling calculations in a containerized environment with cloud storage integration.

## Overview

This API allows users to upload sheet piling input files (.shi), process them using the D-Sheet Piling software in a Docker container, and retrieve the resulting output files (.shd). The service uses AWS S3-compatible storage (MinIO) for file management and requires proper licensing for the D-Sheet Piling software.

## Features

- **RESTful API** built with FastAPI
- **Secure Authentication** using Bearer token API keys
- **Containerized Processing** using Docker for D-Sheet Piling calculations
- **Cloud Storage Integration** with S3-compatible storage (MinIO)
- **File Management** for input/output file handling
- **Asynchronous Processing** for handling multiple jobs

## Prerequisites

- Python 3.10+
- Docker Desktop
- D-Sheet Piling Docker image: `containers.deltares.nl/gfs/d-sheetpiling:latest`
- Valid Deltares software license (`Deltares_Soft.lic`)
- S3-compatible storage credentials

## Installation

1. Clone the repository:
```bash
git clone https://github.com/Deltares-research/SheetPilingAPI.git
cd SheetPilingAPI
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Set up credentials file (`credentials_S3.json`):
```json

{
  "url":"https://s3-console/",
  "bucket":"name-of-your-bucket",
  "accessKey":"key",
  "secretKey":"key",
  "api":"s3v4",
  "path":"auto"}

```

4. Place your Deltares license file in the `license/` directory:
```
license/
  └── Deltares_Soft.lic
```

5. Set up your API key as an environment variable:
```bash
# Windows PowerShell
$env:API_KEY = "your-secure-api-key"

# Or use the default test key (change in production!)
```

## Configuration

### Environment Variables

- `API_KEY`: Authentication key for API access (default: "TestingSheet!15!")

### Directory Structure

```
SheetPilingAPI/
├── app.py              # Main FastAPI application
├── simple_client.py    # Example client implementation
├── requirements.txt    # Python dependencies
├── credentials_S3.json # S3 storage credentials
├── input/             # Sample input files
│   └── Tutorial-1.shi
├── jobs/              # Local job working directory
└── license/           # Deltares license files
    └── Deltares_Soft.lic
```

## Usage

### Starting the Server

```bash
python app.py
```

The API will be available at `http://localhost:8000`

### API Documentation

Once the server is running, you can access:
- **Interactive API docs**: http://localhost:8000/docs
- **ReDoc documentation**: http://localhost:8000/redoc

### API Endpoints

#### POST `/run`
Submit a sheet piling calculation job.

**Headers:**
```
Authorization: Bearer your-api-key
```

**Request:**
- Multipart form data with file upload
- File should be a `.shi` format D-Sheet Piling input file

**Response:**
```json
{
    "job_id": "uuid-string",
    "status": "done",
    "output_file": "filename.shd"
}
```

#### GET `/result/{job_id}`
Download the calculation results.

**Headers:**
```
Authorization: Bearer your-api-key
```

**Response:**
- Binary file download (`.shd` format)
- Or JSON status message if not ready

### Example Client Usage

A simple client example is provided in `simple_client.py`:

```python
import requests
from pathlib import Path

API_URL = "http://localhost:8000"
API_KEY = "your-api-key"
headers = {"Authorization": f"Bearer {API_KEY}"}

# Upload and process file
with open("input/Tutorial-1.shi", 'rb') as f:
    files = {'file': (Path("Tutorial-1.shi").name, f)}
    response = requests.post(f"{API_URL}/run", files=files, headers=headers)

job_data = response.json()
job_id = job_data['job_id']

# Download result
response = requests.get(f"{API_URL}/result/{job_id}", headers=headers)
with open(f"result_{job_id}.shd", 'wb') as f:
    f.write(response.content)
```

## Docker Integration

The service uses the official D-Sheet Piling Docker container with the following configuration:

- **Image**: `containers.deltares.nl/gfs/d-sheetpiling:latest`
- **License mounting**: Local `license/` directory mounted to `C:\license`
- **Input/Output**: Job directories mounted for file I/O
- **Environment**: `LM_LICENSE_FILE` set to license path

## Security

- **API Key Authentication**: All endpoints require valid Bearer token
- **Input Validation**: File uploads are validated and isolated
- **Container Isolation**: Each job runs in a separate container instance
- **Credential Management**: S3 credentials stored in separate configuration file

## Error Handling

The API provides detailed error responses for common scenarios:
- Invalid API key (401 Unauthorized)
- Missing files or job failures
- Container execution errors
- Storage access issues

## Development

### Running Tests

```bash
pytest
```

### Development Server

For development with auto-reload:

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

## Troubleshooting

### Common Issues

1. **Container fails to start**: Check Docker Desktop is running and license file is accessible
2. **Authentication errors**: Verify API key is set correctly
3. **File not found**: Ensure S3 credentials and bucket configuration are correct
4. **License issues**: Verify Deltares license file is valid and properly mounted

### Logs

Check application logs for detailed error information. The service logs Docker command execution and file operations for debugging.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is developed by Deltares Research. Please ensure you have appropriate licenses for the D-Sheet Piling software.

## Support

For issues related to:
- **API functionality**: Create an issue on GitHub
- **D-Sheet Piling software**: Contact Deltares support
- **Docker containers**: Check Deltares container registry documentation