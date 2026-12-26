"""Evaluation gate: valid image passes; spoofed/oversize/invalid are rejected."""
import base64, struct
from vision_request_builder import build_vision_request, VisionError
data=b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",2,3)+b"\x08\x02\x00\x00\x00"
b64=base64.b64encode(data).decode()
def rejected(fn):
    try: fn(); return False
    except VisionError: return True
checks=[build_vision_request("x",[(b64,"image/png")])["model"]=="vision-stable",
        rejected(lambda:build_vision_request("x",[(b64,"image/jpeg")])),
        rejected(lambda:build_vision_request("x",[(b64,"image/png")],max_image_bytes=4)),
        rejected(lambda:build_vision_request("x",[("!!!","image/png")]))]
print(f"vision-builder gate: {sum(checks)}/{len(checks)} checks passed")
raise SystemExit(0 if all(checks) else 1)
