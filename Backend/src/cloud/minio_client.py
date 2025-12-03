from minio import Minio
import os
from dotenv import load_dotenv

load_dotenv()

minio = Minio(
    "localhost:9000",
    access_key=os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
    secret_key=os.getenv("MINIO_SECRET_KEY", "minioadmin123"),
    secure=False  # DEV ONLY
)

def list_files(bucket):
    """List all files in a bucket"""
    return [obj.object_name for obj in minio.list_objects(bucket, recursive=True)]

def download_file(bucket, file_key):
    """Download file content"""
    response = minio.get_object(bucket, file_key)
    return response.read()

def upload_file(bucket, file_key, file_path):
    """Upload file to bucket"""
    with open(file_path, "rb") as f:
        minio.put_object(
            bucket,
            file_key,
            f,
            os.path.getsize(file_path)
        )
