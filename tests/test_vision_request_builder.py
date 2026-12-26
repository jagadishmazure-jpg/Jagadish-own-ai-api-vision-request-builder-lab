import base64, struct, unittest
from vision_request_builder import *
def png_b64(w=2,h=3):
    data=b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",w,h)+b"\x08\x02\x00\x00\x00"
    return base64.b64encode(data).decode(), data
def gif_b64():
    data=b"GIF89a"+struct.pack("<HH",4,5)+b"\x00"*10
    return base64.b64encode(data).decode()
class TestVisionBuilder(unittest.TestCase):
    def test_build_happy_path(self):
        b64,_=png_b64(); r=build_vision_request("Describe this",[(b64,"image/png")])
        self.assertEqual(r["model"],"vision-stable")
        self.assertEqual(r["messages"][0]["content"][1]["type"],"image_url")
    def test_detect_types(self):
        self.assertEqual(detect_image_type(b"\xff\xd8\xff\xe0"),"image/jpeg")
        self.assertEqual(detect_image_type(b"RIFF\x00\x00\x00\x00WEBP"),"image/webp")
        self.assertIsNone(detect_image_type(b"plain text"))
    def test_declared_mismatch_rejected(self):
        b64,_=png_b64()
        with self.assertRaises(VisionError): build_vision_request("x",[(b64,"image/jpeg")])
    def test_invalid_base64_rejected(self):
        with self.assertRaises(VisionError): decode_base64("!!!not-base64!!!")
    def test_data_url_rejected_as_input(self):
        b64,_=png_b64()
        with self.assertRaises(VisionError): decode_base64(f"data:image/png;base64,{b64}")
    def test_empty_prompt_rejected(self):
        b64,_=png_b64()
        with self.assertRaises(VisionError): build_vision_request("  ",[(b64,"image/png")])
    def test_no_images_rejected(self):
        with self.assertRaises(VisionError): build_vision_request("x",[])
    def test_too_many_images_rejected(self):
        b64,_=png_b64()
        with self.assertRaises(VisionError): build_vision_request("x",[(b64,"image/png")]*5)
    def test_oversize_rejected(self):
        b64,_=png_b64()
        with self.assertRaises(VisionError): build_vision_request("x",[(b64,"image/png")],max_image_bytes=4)
    def test_bad_detail_rejected(self):
        b64,_=png_b64()
        with self.assertRaises(VisionError): build_vision_request("x",[(b64,"image/png")],detail="ultra")
    def test_detail_recorded(self):
        b64,_=png_b64(); r=build_vision_request("x",[(b64,"image/png")],detail="low")
        self.assertEqual(r["messages"][0]["content"][1]["image_url"]["detail"],"low")
    def test_png_dimensions(self):
        _,data=png_b64(640,480); self.assertEqual(image_dimensions(data),(640,480))
    def test_gif_dimensions(self):
        data=base64.b64decode(gif_b64()); self.assertEqual(image_dimensions(data),(4,5))
    def test_jpeg_dimensions_unknown(self):
        self.assertIsNone(image_dimensions(b"\xff\xd8\xff\xe0" + b"\x00"*20))
    def test_unsupported_type_rejected(self):
        b64=base64.b64encode(b"hello world, not an image").decode()
        with self.assertRaises(VisionError): build_vision_request("x",[(b64,"image/png")])
    def test_multiple_images(self):
        b64,_=png_b64(); r=build_vision_request("compare",[(b64,"image/png"),(gif_b64(),"image/gif")])
        self.assertEqual(len(r["messages"][0]["content"]),3)
    def test_total_bytes_tracked(self):
        b64,data=png_b64(); r=build_vision_request("x",[(b64,"image/png")])
        self.assertEqual(r["_image_bytes_total"],len(data))
    def test_payload_bytes_positive(self):
        b64,_=png_b64(); self.assertGreater(estimate_payload_bytes(build_vision_request("x",[(b64,"image/png")])),100)
    def test_redact_removes_image_data(self):
        b64,_=png_b64(); r=build_vision_request("x",[(b64,"image/png")])
        redacted=redact_request(r); url=redacted["messages"][0]["content"][1]["image_url"]["url"]
        self.assertTrue(url.startswith("redacted:")); self.assertNotIn(b64,url)
    def test_redact_does_not_mutate_original(self):
        b64,_=png_b64(); r=build_vision_request("x",[(b64,"image/png")]); redact_request(r)
        self.assertIn(b64,r["messages"][0]["content"][1]["image_url"]["url"])
    def test_whitespace_in_base64_tolerated(self):
        b64,_=png_b64(); spaced=b64[:8]+" \n"+b64[8:]
        self.assertEqual(build_vision_request("x",[(spaced,"image/png")])["model"],"vision-stable")
if __name__=="__main__": unittest.main()
