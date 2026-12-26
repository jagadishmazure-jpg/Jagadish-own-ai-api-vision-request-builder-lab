import base64, struct
from vision_request_builder import build_vision_request, redact_request, estimate_payload_bytes
data=b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",2,3)+b"\x08\x02\x00\x00\x00"
b64=base64.b64encode(data).decode()
request=build_vision_request("Describe this synthetic image",[(b64,"image/png")],detail="low")
print("payload bytes:",estimate_payload_bytes(request))
print("log-safe copy:",redact_request(request)["messages"][0]["content"][1])
assert "redacted:" in str(redact_request(request))
print("demo ok (synthetic image header, offline)")
