"""Validate base64 images and build a vision request payload."""
import base64, binascii, hashlib, json, struct

__all__ = ["VisionError","detect_image_type","decode_base64","image_dimensions",
           "build_vision_request","estimate_payload_bytes","redact_request"]
class VisionError(ValueError): pass
DETAIL_LEVELS = {"low","high","auto"}

def detect_image_type(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if data.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if data.startswith((b"GIF87a",b"GIF89a")): return "image/gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "image/webp"
    return None

def decode_base64(value):
    if not isinstance(value, str) or not value.strip():
        raise VisionError("base64 image data is required")
    text = "".join(value.split())
    if text.startswith("data:"): raise VisionError("pass raw base64, not a data URL")
    try: data = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError): raise VisionError("invalid base64") from None
    if not data: raise VisionError("decoded image is empty")
    return data

def image_dimensions(data):
    """(width, height) for PNG/GIF headers, else None."""
    kind = detect_image_type(data)
    if kind == "image/png" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if kind == "image/gif" and len(data) >= 10:
        return struct.unpack("<HH", data[6:10])
    return None

def build_vision_request(prompt, images, model_alias="vision-stable", detail="auto",
                         max_image_bytes=5_000_000, max_images=4):
    """images: iterable of (base64_str, declared_mime_type)."""
    if not str(prompt).strip(): raise VisionError("prompt is required")
    if detail not in DETAIL_LEVELS: raise VisionError(f"detail must be one of {sorted(DETAIL_LEVELS)}")
    images = list(images)
    if not images: raise VisionError("at least one image is required")
    if len(images) > max_images: raise VisionError(f"at most {max_images} images per request")
    content = [{"type":"text","text":str(prompt)}]; total = 0
    for b64, declared in images:
        data = decode_base64(b64)
        detected = detect_image_type(data)
        if detected is None: raise VisionError("unsupported or unrecognized image type")
        if declared != detected:
            raise VisionError(f"declared type {declared!r} does not match detected {detected!r}")
        if len(data) > max_image_bytes: raise VisionError("image exceeds size limit")
        total += len(data)
        content.append({"type":"image_url","image_url":{
            "url":f"data:{detected};base64,{''.join(b64.split())}","detail":detail}})
    return {"model":model_alias,"messages":[{"role":"user","content":content}],
            "_image_bytes_total":total}

def estimate_payload_bytes(request):
    return len(json.dumps(request).encode())

def redact_request(request):
    """Copy safe for logs: image data replaced by size + sha256 fingerprint."""
    clone = json.loads(json.dumps(request))
    for message in clone.get("messages",[]):
        for part in message.get("content",[]):
            if part.get("type") == "image_url":
                url = part["image_url"]["url"]
                raw = url.split(",",1)[1] if "," in url else ""
                data = base64.b64decode(raw) if raw else b""
                part["image_url"]["url"] = (f"redacted:{len(data)}bytes:"
                                            f"sha256={hashlib.sha256(data).hexdigest()[:12]}")
    return clone
