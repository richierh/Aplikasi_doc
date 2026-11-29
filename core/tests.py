import io
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image, ImageDraw
import tempfile

from .models import PHOTO_SLOTS, PIC, Report

TMP = tempfile.mkdtemp()


def img(color=(60, 120, 60), size=(800, 600), fmt="JPEG"):
    im = Image.new("RGB", size, color)
    ImageDraw.Draw(im).rectangle([50, 50, 300, 200], fill=(200, 200, 40))
    b = io.BytesIO(); im.save(b, fmt); b.seek(0)
    return SimpleUploadedFile("x." + fmt.lower(), b.read(), "image/" + fmt.lower())


def sig():
    im = Image.new("RGBA", (600, 240), (0, 0, 0, 0))
    ImageDraw.Draw(im).line([(20, 200), (200, 40), (350, 190), (560, 60)], fill=(0, 0, 0, 255), width=6)
    b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
    return SimpleUploadedFile("ttd.png", b.read(), "image/png")


@override_settings(MEDIA_ROOT=TMP)
class FlowTest(TestCase):
    def payload(self, **kw):
        d = {"kind": "OUT", "party_name": "PT.DUNIA KIMIA JAYA - MEDAN", "date": "2026-04-17",
             "no_document": "31479643", "vehicle_type": "CONTAINER 40FT", "vehicle_no": "b 9714 uwx",
             "no_container": "taku6064948", "plant": "CIKARANG"}
        d.update(kw)
        for n, _, req in PHOTO_SLOTS:
            if req or n in (8, 9):
                d[f"photo_{n}"] = img((n * 15 % 255, 100, 90))
        return d

    def test_flow(self):
        r = self.client.post("/api/pics/", {"name": "Nedi Suryadi", "signature": sig()})
        self.assertEqual(r.status_code, 201)
        pid = r.json()["id"]
        self.assertEqual(self.client.get("/").status_code, 200)

        r = self.client.post("/api/reports/", self.payload(pic=pid))
        self.assertEqual(r.status_code, 200, r.content)
        rep = r.json()
        self.assertEqual(rep["filename"], "OUT-B9714UWX-170426.pdf")
        self.assertEqual(rep["date_label"], "Jumat, 17 April 2026")

        pdf = self.client.get(f"/reports/{rep['id']}/pdf/")
        body = b"".join(pdf.streaming_content)
        self.assertTrue(body.startswith(b"%PDF"))
        open("/tmp/out_test.pdf", "wb").write(body)

        # foto wajib kurang -> ditolak
        bad = self.payload(); bad.pop("photo_1")
        self.assertEqual(self.client.post("/api/reports/", bad).status_code, 400)
        # container type tanpa no container -> ditolak
        self.assertEqual(self.client.post("/api/reports/", self.payload(no_container="")).status_code, 400)

        # edit: ganti nopol tanpa upload ulang foto
        e = {k: v for k, v in self.payload(vehicle_no="B1111XX", pic=pid).items() if not k.startswith("photo_")}
        r = self.client.post(f"/api/reports/{rep['id']}/", e)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["filename"], "OUT-B1111XX-170426.pdf")
        self.assertEqual(len(self.client.get(f"/api/reports/{rep['id']}/").json()["photos"]), 7)

        # inbound non-container
        r = self.client.post("/api/reports/", self.payload(kind="IN", vehicle_type="CDD", pic=pid, vehicle_no="B222"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["filename"], "IN-B222-170426.pdf")
        self.assertEqual(self.client.get("/api/reports/").json()["counts"], {"OUT": 1, "IN": 1})

        z = self.client.get("/reports/zip/?ids=1,2")
        self.assertEqual(len(zipfile.ZipFile(io.BytesIO(z.content)).namelist()), 2)

        self.assertEqual(self.client.delete(f"/api/reports/{rep['id']}/").status_code, 200)
        self.assertEqual(Report.objects.count(), 1)
        self.assertEqual(self.client.delete(f"/api/pics/{pid}/").status_code, 200)
        self.assertEqual(PIC.objects.count(), 0)
