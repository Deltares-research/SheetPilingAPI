import boto3, uuid, json
from botocore.client import Config
from fastapi import FastAPI, UploadFile, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from keepercommander.__main__ import get_params_from_config
from keepercommander import cli
import pyperclip
from pathlib import Path
import subprocess
import io
import uvicorn

#TODO run from geolib??

# the keys from the credential json file
with open("credentials_S3.json") as f:
    creds = json.load(f)
    aws_access_key_id = creds["accessKey"]
    aws_secret_access_key = creds["secretKey"]
    bucket_name = creds["bucket"]

# API Key configuration
# Initialize Keeper
my_params = get_params_from_config("config.json")
# Fetch your API key secret (replace with your Keeper record UID)
cli.do_command(my_params, "clipboard-copy kPi68z8Dlk8P-9sTmA8TJA")
# paste it here
API_KEY = pyperclip.paste()
security = HTTPBearer()

def verify_api_key(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify the API key from the Authorization header"""
    if credentials.credentials != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials

s3 = boto3.resource('s3',
                        endpoint_url='https://s3.deltares.nl',
                        aws_access_key_id=aws_access_key_id,
                        aws_secret_access_key=aws_secret_access_key,
                        config=Config(signature_version='s3v4'),
                        region_name='eu-west-1')
app = FastAPI()

LOCAL_WORKDIR = Path("jobs")
LOCAL_WORKDIR.mkdir(exist_ok=True)
MINIO_BUCKET = bucket_name

image_name = "containers.deltares.nl/gfs/d-sheetpiling:latest"


@app.post("/run")
async def run_job(file: UploadFile, api_key: str = Depends(verify_api_key)):
    job_id = str(uuid.uuid4())
    job_dir = LOCAL_WORKDIR / job_id
    job_dir.mkdir()

    # Save file locally
    input_path = job_dir / file.filename
    with open(input_path, "wb") as f:
        f.write(await file.read())

    # Upload to MinIO
    s3.Bucket(MINIO_BUCKET).upload_file(str(input_path), f"{job_id}/{file.filename}")

    # Run Windows container with proper volume mounts and license
    # Use the same format that works in your manual command
    current_dir = str(Path.cwd())
    job_dir_abs = str(job_dir.resolve())  # Convert to absolute path
    
    cmd = [
        "docker", "run", "--rm",
        "-v", f"{current_dir}\\license:C:\\license",
        "-v", f"{job_dir_abs}:C:\\input",
        "-v", f"{job_dir_abs}:C:\\output",
        "-e", "LM_LICENSE_FILE=C:/license/Deltares_Soft.lic",
        image_name, f"C:\\input\\{file.filename}"
    ]
    
    print(f"Running Docker command: {' '.join(cmd)}")
    print(f"License path: {current_dir}\\license")
    print(f"Job dir path: {job_dir_abs}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"Docker command output: {result.stdout}")
        print(f"Docker command stderr: {result.stderr}")
    except subprocess.CalledProcessError as e:
        print(f"Docker command failed: {e}")
        print(f"Docker stdout: {e.stdout}")
        print(f"Docker stderr: {e.stderr}")
        return {"error": "Container failed to run", "details": str(e), "stdout": e.stdout, "stderr": e.stderr}

    # Debug: List all files in the job directory
    print(f"Files in job directory {job_dir}:")
    all_files = []
    for file_path in job_dir.iterdir():
        print(f"  - {file_path.name} (size: {file_path.stat().st_size} bytes)")
        all_files.append(file_path.name)

    # Look for the .shd output file (same name as input but with .shd extension)
    input_stem = Path(file.filename).stem  # Gets filename without extension
    result_path = job_dir / f"{input_stem}.shd"
    print(f"Looking for result file: {result_path}")
    
    if result_path.exists():
        s3.Bucket(MINIO_BUCKET).upload_file(str(result_path), f"{job_id}/{input_stem}.shd")
        return {"job_id": job_id, "status": "done", "output_file": f"{input_stem}.shd"}
    else:
        # Check if there are any .shd files in the directory
        shd_files = list(job_dir.glob("*.shd"))
        if shd_files:
            shd_file = shd_files[0]
            print(f"Found .shd file: {shd_file}")
            s3.upload_file(str(shd_file), MINIO_BUCKET, f"{job_id}/{shd_file.name}")
            return {"job_id": job_id, "status": "done", "output_file": shd_file.name}
        else:
            # Look for any new files (not the input file)
            output_files = [f for f in all_files if f != file.filename]
            if output_files:
                print(f"Found other output files: {output_files}")
                # Upload the first output file found
                output_file = job_dir / output_files[0]
                s3.upload_file(str(output_file), MINIO_BUCKET, f"{job_id}/{output_files[0]}")
                return {"job_id": job_id, "status": "done", "output_file": output_files[0]}
            else:
                return {"job_id": job_id, "status": "no result found", "available_files": all_files, "docker_success": True}



@app.get("/result/{job_id}")
def get_result(job_id: str, api_key: str = Depends(verify_api_key)):
    try:
        # First, try to list objects to find the .shd file
        bucket = s3.Bucket(MINIO_BUCKET)
        objects = list(bucket.objects.filter(Prefix=f"{job_id}/"))
        
        # Find the .shd file
        shd_file = None
        for obj in objects:
            if obj.key.endswith('.shd'):
                shd_file = obj.key
                break
        
        if shd_file:
            # Get the file content from S3
            obj = s3.Object(MINIO_BUCKET, shd_file)
            file_content = obj.get()['Body'].read()
            
            # Get just the filename (without the job_id prefix)
            filename = shd_file.split('/')[-1]
            
            # Return the file as a downloadable response
            return StreamingResponse(
                io.BytesIO(file_content),
                media_type='application/octet-stream',
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )
        else:
            return {"status": "not ready", "message": "No .shd file found"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8080, reload=True)