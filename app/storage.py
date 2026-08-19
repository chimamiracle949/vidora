"""
Azure Blob Storage access.

Unlike a client-side SAS pattern, the file is streamed THROUGH the container:
the browser posts the file to the app, the app validates it, generates a
thumbnail, tags it, and only then uploads both the video and its thumbnail to
Blob. The container is created with public read on blobs so the <video> and
<img> tags can stream directly.
"""
import io
from azure.storage.blob import BlobServiceClient, ContentSettings, PublicAccess
from flask import current_app

_service = None


def _svc():
    global _service
    if _service is None:
        cs = current_app.config["STORAGE_CONNECTION_STRING"]
        if not cs:
            raise RuntimeError("STORAGE_CONNECTION_STRING not configured.")
        _service = BlobServiceClient.from_connection_string(cs)
    return _service


def _container():
    name = current_app.config["VIDEO_CONTAINER"]
    client = _svc().get_container_client(name)
    try:
        client.create_container(public_access=PublicAccess.BLOB)
    except Exception:
        pass  # already exists
    return client, name


def upload_blob(blob_name, data, content_type):
    """Upload raw bytes and return the public URL."""
    client, container = _container()
    client.upload_blob(
        name=blob_name,
        data=io.BytesIO(data) if isinstance(data, (bytes, bytearray)) else data,
        overwrite=True,
        content_settings=ContentSettings(content_type=content_type),
    )
    account_url = _svc().url.rstrip("/")
    return f"{account_url}/{container}/{blob_name}"


def delete_blob(blob_name):
    client, _ = _container()
    try:
        client.delete_blob(blob_name)
    except Exception:
        pass
