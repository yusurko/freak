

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
def upload_fileobj(filename: str, fileobj) -> bool:
    if s3client and s3bucketname:
        try:
            s3client.upload_fileobj(
                filename,
                s3bucketname,
                fileobj
            )
        except Exception as e:
            logger.error(f"could not upload file: {e.__class__.__name__}: {e}")
            return False

        return True
    else:
        logger.error('attempted file upload, but uploading is not enabled')
        return False

