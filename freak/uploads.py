

import datetime
from io import BytesIO
import os
from typing import IO
from PIL import Image
import boto3
import logging
from sqlalchemy import insert, select

logger = logging.getLogger(__name__)

from . import app_config
from .models import IMG_EXTENSIONS, Post, Upload, User, db
from .hashing import full_hash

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

def new_upload_filename(hash: str, ext: str = "webp"):
    if ext not in IMG_EXTENSIONS:
        raise ValueError(f'{ext!r} is not a valid image extension')
    now = int(datetime.datetime.now().timestamp())
    return f"uploads/img_{now:x}_{hash}.{ext}"


def new_upload(fileobj: IO[bytes], author: User, post: Post | None):
    compressed_fileobj = compress_image(fileobj)

    file_hash = full_hash(Image.open(compressed_fileobj))
    file_size = compressed_fileobj.tell()
    compressed_fileobj.seek(0)

    ex_up = db.session.execute(select(Upload).where(Upload.dhash == str(file_hash))).scalar()

    if ex_up:
        # prevent upload if the hash corresponds to an existing reported file
        if ex_up.removed_reason:
            return False

    filename = new_upload_filename(file_hash)
    
    with db.session.begin_nested() as transaction:
        try:
            if not upload_fileobj(filename, compressed_fileobj):
                transaction.rollback()
                return False

            filename_base, file_ext = os.path.splitext(filename)
            filename_path, filename_simple = os.path.split(filename_base)

            assert filename_path == "uploads"

            return db.session.execute(insert(Upload).values(
                format = IMG_EXTENSIONS[file_ext.lstrip('.')],
                filename = filename_simple,
                dhash = str(file_hash),
                size = file_size,
                author_id = author.id,
                post_id = post.id if post else None,
            ).returning(Upload)).scalar()
        except Exception:
            transaction.rollback()
            raise


def create_upload_url(filename: str, expiry: int = 3600) -> str | False:
    if s3client and s3bucketname:
        url= s3client.generate_presigned_url(
            'get_object', Params = dict(
                Bucket = s3bucketname,
                Key = f"uploads/{filename}"
            ),
            ExpiresIn = expiry
        )

        return url
    return False

