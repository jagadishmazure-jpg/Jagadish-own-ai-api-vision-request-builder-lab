# Own AI API: Vision Request Builder Lab

By Aventure Cloud

## What this teaches
Building a vision-model request safely: strict base64 validation, sniffing the
real image type from magic bytes (never trusting the declared type), size and
count limits, reading PNG/GIF dimensions from headers, assembling the
chat-style payload, and redacting image data before logging.

```
base64 string -> decode -> sniff type -> size/count checks -> payload
                                                    -> redacted copy for logs
```

## Honest limits
Header sniffing is not full image decoding or malware scanning; a real service
decodes with a hardened library, strips metadata, and enforces tenant quotas.
Payload shape is a common chat-style convention, fictional here. The tiny
images in tests/demo are synthetic headers. No network is used.

## Run (offline, standard library only)

```bash
python3 demo.py
python3 evaluation_gate.py
python3 -m unittest discover -s tests -v
# or: ~/.local/bin/uv run --with pytest pytest -q
```

No network, no API keys, no cloud resources, and no third-party packages are used.
