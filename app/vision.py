"""
Azure AI Vision -- Image Analysis (advanced feature: cognitive / media analysis).

The generated thumbnail is sent to Azure AI Vision, which returns content tags
(e.g. "outdoor", "person", "guitar"). Those tags are stored on the video and
feed the full-text search, so search matches visual content, not just the title.
Degrades gracefully to no tags if the service is not configured.
"""
import requests
from flask import current_app


def tag_image(image_bytes):
    endpoint = current_app.config["VISION_ENDPOINT"].rstrip("/")
    key = current_app.config["VISION_KEY"]
    if not endpoint or not key or not image_bytes:
        return []
    url = f"{endpoint}/computervision/imageanalysis:analyze"
    params = {"api-version": "2024-02-01", "features": "tags"}
    headers = {"Ocp-Apim-Subscription-Key": key,
               "Content-Type": "application/octet-stream"}
    try:
        r = requests.post(url, params=params, headers=headers,
                          data=image_bytes, timeout=30)
        if not r.ok:
            return []
        tags = r.json().get("tagsResult", {}).get("values", [])
        return [t["name"] for t in tags if t.get("confidence", 0) >= 0.6][:8]
    except Exception:
        return []
