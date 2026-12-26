

from io import BytesIO
from typing import IO

from PIL import Image
import boto3
import logging

logger = logging.getLogger(__name__)

from . import app_config

s3client = None
s3bucketname = None

if app_config.s3_endpoint_url and app_config.s3_access_key and app_config.s3_secret_key and app_config.s3_bucket_name:
    s3client = boto3.client(
        's3',
        endpoint_url = app_config.s3_endpoint_url,
        aws_access_key_id = app_config.s3_access_key,
        aws_secret_access_key = app_config.s3_secret_key
    )

    s3bucketname = app_config.s3_bucket_name

## UNTESTED!!
def upload_fileobj(filename: str, fileobj: IO[bytes]) -> bool:
    if s3client and s3bucketname:
        try:
            s3client.upload_fileobj(
                fileobj,
                s3bucketname,
                filename
            )
        except Exception as e:
            logger.error(f"could not upload file: {e.__class__.__name__}: {e}")
            return False

        return True
    else:
        logger.error('attempted file upload, but uploading is not enabled')
        return False


def compress_image(fileobj: IO[bytes], target_width = 1080, target_height = 1920) -> BytesIO:
    src = Image.open(fileobj)
    destfile = BytesIO()
    
    dest_width, dest_height = src.size

    if dest_width > target_width:
        dest_width, dest_height = target_width, int(dest_height * target_width / dest_width) 
    if dest_height > target_height:
        dest_width, dest_height = int(dest_width * target_height / dest_height), target_height

    # strip metadata, then resize
    dest = Image.new('RGB', src.size)
    dest.putdata(src.getdata())
    dest.resize((dest_width, dest_height))

    dest.save(destfile, format="WEBP", quality = 90)
    destfile.seek(0)
    return destfile

