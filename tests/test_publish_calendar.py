import importlib
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("SHEET_CSV_URL", "https://example.com/sheet.csv")
os.environ.setdefault("IG_BUSINESS_ACCOUNT_ID", "123")
os.environ.setdefault("IG_ACCESS_TOKEN", "token")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

pc = importlib.import_module("publish_calendar")


class PublishVideoTests(unittest.TestCase):
    def run_publish(self, **kwargs):
        calls = []

        def fake_post(path, **params):
            calls.append((path, params))
            return {"id": "C1"}

        with mock.patch.object(pc, "graph_post", side_effect=fake_post), \
                mock.patch.object(pc, "wait_for_container", return_value=True):
            pc.publish_video("https://v/video.mp4", "cap", **kwargs)
        return calls

    def test_sin_portada_igual_que_antes(self):
        calls = self.run_publish()
        self.assertEqual(calls[0][0], "123/media")
        self.assertEqual(
            calls[0][1],
            {"media_type": "REELS", "video_url": "https://v/video.mp4", "caption": "cap"},
        )
        self.assertEqual(calls[1], ("123/media_publish", {"creation_id": "C1"}))

    def test_con_cover_url(self):
        calls = self.run_publish(cover_url="https://c/cover.jpg", thumb_offset=500)
        self.assertEqual(calls[0][1]["cover_url"], "https://c/cover.jpg")
        self.assertNotIn("thumb_offset", calls[0][1])

    def test_con_thumb_offset(self):
        calls = self.run_publish(thumb_offset=1500)
        self.assertEqual(calls[0][1]["thumb_offset"], 1500)
        self.assertNotIn("cover_url", calls[0][1])

    def test_fallback_sin_portada_si_meta_la_rechaza(self):
        calls = []

        def fake_post(path, **params):
            calls.append((path, dict(params)))
            if "cover_url" in params:
                raise RuntimeError("cover rechazada")
            return {"id": "C2"}

        with mock.patch.object(pc, "graph_post", side_effect=fake_post), \
                mock.patch.object(pc, "wait_for_container", return_value=True):
            pc.publish_video("https://v/video.mp4", "cap", cover_url="https://c/cover.png")
        self.assertEqual(len(calls), 3)  # intento con portada, intento sin portada, publish
        self.assertNotIn("cover_url", calls[1][1])
        self.assertEqual(calls[2], ("123/media_publish", {"creation_id": "C2"}))

    def test_error_sin_portada_se_propaga(self):
        with mock.patch.object(pc, "graph_post", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                pc.publish_video("https://v/video.mp4", "cap")


class ParseThumbOffsetTests(unittest.TestCase):
    def test_valores(self):
        self.assertIsNone(pc.parse_thumb_offset(""))
        self.assertIsNone(pc.parse_thumb_offset(None))
        self.assertIsNone(pc.parse_thumb_offset("abc"))
        self.assertIsNone(pc.parse_thumb_offset("-5"))
        self.assertEqual(pc.parse_thumb_offset(" 2000 "), 2000)
        self.assertEqual(pc.parse_thumb_offset("0"), 0)


class MainTests(unittest.TestCase):
    HEADER = (
        "Fecha y hora de publicación,Pieza,Tipo,"
        "Media URL(s) (separadas por coma si es carrusel),Caption,Estado,ID"
    )

    def run_main(self, csv_text):
        class Resp:
            text = csv_text

            def raise_for_status(self):
                pass

        with mock.patch.object(pc.requests, "get", return_value=Resp()), \
                mock.patch.object(pc, "load_state", return_value=set()), \
                mock.patch.object(pc, "save_state"), \
                mock.patch.object(pc, "publish_video") as pv:
            pc.main()
        return pv

    def test_sheet_sin_columna_h_no_pasa_portada(self):
        csv_text = self.HEADER + '\n2020-01-01T10:00:00-06:00,F62,Reel,https://v/a.mp4,"hola",Listo,F62\n'
        pv = self.run_main(csv_text)
        pv.assert_called_once_with(
            "https://v/a.mp4", "hola", as_reel=True, cover_url=None, thumb_offset=None
        )

    def test_sheet_con_columna_h_vacia_y_filas_cortas(self):
        csv_text = (
            self.HEADER + ",Portada URL\n"
            '2020-01-01T10:00:00-06:00,F62,Reel,https://v/a.mp4,"hola",Listo,F62\n'  # fila corta
            '2020-01-01T10:00:00-06:00,F66,Reel,https://v/b.mp4,"adios",Listo,F66,\n'  # H vacía
        )
        pv = self.run_main(csv_text)
        self.assertEqual(pv.call_count, 2)
        for call in pv.call_args_list:
            self.assertIsNone(call.kwargs["cover_url"])

    def test_sheet_con_portada(self):
        csv_text = (
            self.HEADER + ",Portada URL\n"
            '2020-01-01T10:00:00-06:00,F62,Reel,https://v/a.mp4,"hola",Listo,F62,https://c/a.jpg\n'
        )
        pv = self.run_main(csv_text)
        self.assertEqual(pv.call_args.kwargs["cover_url"], "https://c/a.jpg")

    def test_columna_extra_sin_encabezado_no_rompe(self):
        csv_text = (
            self.HEADER + "\n"
            '2020-01-01T10:00:00-06:00,F62,Reel,https://v/a.mp4,"hola",Listo,F62,https://c/a.jpg\n'
        )
        pv = self.run_main(csv_text)
        self.assertEqual(pv.call_count, 1)
        self.assertIsNone(pv.call_args.kwargs["cover_url"])


if __name__ == "__main__":
    unittest.main()
