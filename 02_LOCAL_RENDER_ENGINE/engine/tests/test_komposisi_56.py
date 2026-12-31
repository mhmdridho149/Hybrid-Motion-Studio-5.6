import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "engine" / "scripts"
DATA = Path(__file__).resolve().parent / "data"
sys.path.insert(0, str(SCRIPTS))
import numpy as np
import rencana as R
import komposisi as K
import konfig
import sfx_mapper
import visual_director
import voice_marker


def muat(path):
    return json.loads(path.read_text(encoding="utf-8"))


CONTOH_56 = muat(SCRIPTS / "scene_plan.contoh.json")
CONTOH_54 = muat(DATA / "scene_plan_5.4.json")


class KontrakTests(unittest.TestCase):
    def galat(self, ubah):
        plan = copy.deepcopy(CONTOH_56)
        ubah(plan["adegan"])
        return R.validasi(plan)[0]

    def test_rencana_54_tetap_valid_tanpa_peringatan(self):
        self.assertEqual(R.validasi(CONTOH_54), ([], []))

    def test_contoh_56_memakai_field_baru(self):
        teks = json.dumps(CONTOH_56)
        for kunci in ("subjek", "lapisan", "teks_anim", "transisi", "bingkai_video"):
            self.assertIn(f'"{kunci}"', teks)

    def test_nilai_di_luar_batas_ditolak(self):
        self.assertTrue(self.galat(lambda a: a[0].update(clearance=999)))
        self.assertTrue(self.galat(lambda a: a[0].update(transisi_durasi=9)))
        self.assertTrue(self.galat(lambda a: a[2]["lapisan"].update(latar_gerak=["mesh-glow"] * 4)))
        self.assertTrue(self.galat(lambda a: a[1]["bingkai_video"].update(rect=[{"x": 0.5, "y": 0.1, "w": 0.8, "h": 0.3}])))
        self.assertTrue(self.galat(lambda a: a[0]["lapisan"].update(mode_video="asli")))
        self.assertTrue(self.galat(lambda a: a[0]["subjek"].update(pos=[{"t": 2, "x": .5, "y": .7}, {"t": 1, "x": .5, "y": .7}])))

    def test_parameter_daftar_mg_diterima(self):
        errors = self.galat(lambda a: a[3].update(mg=[{"id": "MG_CHECKLIST", "params": {"items": ["satu", "dua"]}}]))
        self.assertEqual(errors, [])


class DirectorTests(unittest.TestCase):
    def test_nilai_eksplisit_tidak_ditimpa(self):
        hasil = visual_director.apply(copy.deepcopy(CONTOH_56))
        for asli, baru in zip(CONTOH_56["adegan"], hasil["adegan"]):
            for kunci, nilai in asli.items():
                if isinstance(nilai, dict):
                    for k, v in nilai.items():
                        self.assertEqual(baru[kunci][k], v, f"{asli['id']}.{kunci}.{k}")
                else:
                    self.assertEqual(baru[kunci], nilai, f"{asli['id']}.{kunci}")

    def test_rencana_54_tidak_mendapat_default_56(self):
        hasil = visual_director.apply(copy.deepcopy(CONTOH_54))
        for s in hasil["adegan"]:
            for kunci in ("subjek", "lapisan", "teks_anim", "bingkai_video"):
                self.assertNotIn(kunci, s)
            self.assertFalse(R.pakai_tata(hasil, s))


class KomposisiTests(unittest.TestCase):
    def test_keyframe_dan_transform(self):
        s = {"subjek": {"aktif": True, "pos": [{"t": 0, "x": .5, "y": .62, "skala": 1}, {"t": 2, "x": .7, "y": .62, "skala": 1}]}}
        x, y, skala, rot = K.transform_subjek(s, 1.0, 2.0)
        self.assertAlmostEqual(x, .6)
        self.assertAlmostEqual(skala, 1.0)
        self.assertIsNone(K.transform_subjek({"subjek": {"aktif": False}}, 1.0, 2.0))
        M = K.matriks((.5, .62, 1.0, 0.0))
        np.testing.assert_allclose(M, [[1, 0, 0], [0, 1, 0]], atol=1e-4)

    def test_bingkai_hanya_mengubah_area_sekitarnya(self):
        out = np.zeros((R.H, R.W, 3), np.uint8)
        frame = np.full((R.H, R.W, 3), 200, np.uint8)
        s = {"bingkai_video": {"aktif": True, "rect": [{"x": .1, "y": .2, "w": .5, "h": .25, "r": 30}], "gaya": {"bayang": False}}}
        K.gambar_bingkai(out, frame, K.keadaan_bingkai(s, 0, 2), s, R.tema({"tema": "hening"}))
        self.assertGreater(out[600, 300, 0], 150)
        self.assertEqual(int(out[1500].max()), 0)
        self.assertEqual(int(out[385, 110].max()), 0, "sudut harus membulat")

    def test_mask_buruk_kembali_ke_latar_asli(self):
        periksa = K.PemeriksaMask()
        self.assertIsNone(periksa.periksa(np.zeros((R.H, R.W), np.uint8)))
        self.assertTrue(periksa.gagal)

    def test_voice_marker_menjaga_waktu_keyframe(self):
        plan = {"adegan": [{"id": 1, "mulai": 0.0, "selesai": 6.0, "subjek": {"aktif": True}}]}
        hasil = voice_marker.apply_to_plan(plan, {"has_markers": True, "keep": [[2.0, 6.0]], "cuts": [[0.0, 2.0]]})
        self.assertEqual(hasil["adegan"][0]["_geser_lokal"], 2.0)


class AudioTests(unittest.TestCase):
    def test_default_sfx_dinaikkan(self):
        with tempfile.TemporaryDirectory() as d:
            a = konfig.muat(d)["audio"]
        self.assertEqual(a["volume_sfx"], 1.35)
        self.assertGreater(a["sfx_gain"] * a["sfx_puncak"] * a["volume_sfx"], .45 * .42)

    def test_normalisasi_redam_dan_klip(self):
        import audio_engine as A
        x = np.array([[0.1, -0.2], [0.05, 0.0]], np.float32)
        self.assertAlmostEqual(float(np.abs(A.normal_sfx(x, .5)).max()), .5, places=5)
        keras = np.full((100, 2), 3.0, np.float32)
        self.assertLessEqual(float(A.klip_lunak(keras, .84).max()), .84 + 1e-6)
        g = A.redam_musik(np.full((4800, 2), .5, np.float32), .25)
        self.assertAlmostEqual(float(g.min()), .75, places=3)
        self.assertAlmostEqual(float(A.redam_musik(np.zeros((4800, 2), np.float32), .25).min()), 1.0)

    def test_sfx_eksplisit_menggantikan_otomatis(self):
        plan = {"version": "5.6", "humor_mode": "halus", "adegan": [
            {"id": 1, "mulai": 0, "selesai": 3, "komposisi": "floating_card", "sfx": [{"name": "chime_rise", "at": 1}]},
            {"id": 2, "mulai": 3, "selesai": 6, "komposisi": "floating_card", "transisi": "zoom_blur"}]}
        nama = [x[1] for x in sfx_mapper.peta(plan)]
        self.assertEqual(nama, ["chime_rise", "whoosh_deep", "pop_card"])

    def test_semua_sfx_katalog_ada(self):
        for nama in R.SFX_IDS:
            self.assertTrue((ROOT / "engine" / "assets" / "sfx" / f"{nama}.wav").is_file(), nama)


class PanggungTests(unittest.TestCase):
    """Butuh Chromium; dilewati bila tidak tersedia."""

    @classmethod
    def setUpClass(cls):
        try:
            import web_renderer
            cls.W = web_renderer
            cls.plan = visual_director.apply({
                "versi": 6, "version": "5.6", "slug": "uji", "pilar": "Uji", "humor_mode": "mati", "durasi": 4.0,
                "tema": "hening", "kata_kunci": ["uji"], "adegan": [
                    {"id": 1, "mulai": 0.0, "selesai": 4.0, "komposisi": "floating_card", "judul": "Mulai dari yang kecil",
                     "zona_teks": "atas", "teks_anim": {"gaya": "stagger"},
                     "mg": [{"id": "MG_HOOK_BANNER", "params": {"text": "SEBUAH AWAL YANG BAIK"}},
                            {"id": "MG_GLASS_CARD", "params": {"title": "Pesan", "text": "Mulai dari hal kecil."}}]}]})
            cls.folder = tempfile.TemporaryDirectory()
            cls.pang = web_renderer.Panggung(web_renderer.siapkan(cls.plan), cls.folder.name)
        except Exception as exc:
            raise unittest.SkipTest(f"Chromium tidak tersedia: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.pang.tutup()
        cls.folder.cleanup()

    def kotak(self):
        return self.pang.page.evaluate("""() => [...document.querySelectorAll('.tata')].map(w => {
            const q = w.firstElementChild.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; })""")

    def test_tidak_ada_elemen_menimpa_subjek_atau_satu_sama_lain(self):
        self.pang.keadaan(2.0)
        mask = K.mask_perkiraan("tengah")
        self.W.tata_adegan(self.pang.page, self.plan["adegan"][0], mask)
        self.pang.keadaan(2.0)
        kotak = self.kotak()
        self.assertEqual(len(kotak), 3)
        grid = K.peta(mask, [None], 0)
        for i, (x0, y0, x1, y1) in enumerate(kotak):
            self.assertTrue(x0 >= 60 and x1 <= 912 and y0 >= 264 and y1 <= 1445, kotak[i])
            sel = grid[int(y0 // 20) + 1:int(y1 // 20), int(x0 // 20) + 1:int(x1 // 20)]
            self.assertLess(float(sel.mean()) if sel.size else 0.0, 0.05, kotak[i])
            for a0, b0, a1, b1 in kotak[i + 1:]:
                self.assertFalse(x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0, f"{kotak}")

    def test_spasi_antar_kata_bertahan(self):
        self.pang.keadaan(3.0)
        teks = self.pang.page.evaluate("() => document.querySelector('.kartu .judul').textContent")
        self.assertEqual(" ".join(teks.split()), "Mulai dari yang kecil")

    def test_sinkron_kata_tidak_membalik_urutan_baris(self):
        kata = [{"word": w, "start": t} for w, t in (("hari", .2), ("ini", .5), ("satu", 2.0), ("langkah", 2.3))]
        s = {"mulai": 0, "selesai": 3, "teks": ["SATU LANGKAH", "HARI INI"]}
        self.assertEqual(self.W.waktu_kata(s, kata), {})
        s.update(teks=["HARI INI", "SATU LANGKAH"], selesai=4)
        self.assertEqual(self.W.waktu_kata(s, kata)["hariini"], [.2, .5])


if __name__ == "__main__":
    unittest.main(verbosity=2)
