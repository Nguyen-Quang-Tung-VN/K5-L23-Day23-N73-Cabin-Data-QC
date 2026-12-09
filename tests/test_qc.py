"""Tests for the Day 23 grading and viewer regressions."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cham_report as grade
import kiem_cabin as qc
import xem


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.truth = [
            {"ma": "a", "phan": "dms", "doi_tuong": "test", "vi_tri": "12-16",
             "loai": "nhan_mat_sai", "la_loi": "1", "mo_ta": "test"},
            {"ma": "b", "phan": "dms", "doi_tuong": "test", "vi_tri": "13-18",
             "loai": "trung_point_id", "la_loi": "1", "mo_ta": "test"},
        ]

    def flag(self, rule, position="14"):
        return {"phan": "dms", "doi_tuong": "test", "vi_tri": position, "quy_tac": rule}

    def test_overlapping_location_does_not_match_other_type(self):
        result = grade.cham([self.flag("unknown")], self.truth)
        self.assertFalse(result[2])
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        result = grade.cham([self.flag("ear_vs_nhan")], self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)

    def test_duplicate_and_clip_warning_do_not_increase_recall(self):
        result = grade.cham([self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan", "")],
                            self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        self.assertEqual(result[-1], 1)

    def test_optional_false_positive_does_not_lower_required_precision(self):
        result = grade.cham([self.flag("ear_vs_nhan"), {"phan": "oms", "doi_tuong": "99", "vi_tri": "ann=99", "quy_tac": "ghe_tre_khong_tre"},
                             self.flag("mar_vs_nhan", "99")], self.truth)
        self.assertEqual(result[5][grade.BAT_BUOC], 0)
        self.assertEqual(result[5][grade.DIEM_CONG], 2)

    def test_csv_bom_and_invalid_position(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "report.csv"
            with file.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=sorted(grade.COT_REPORT))
                writer.writeheader()
                writer.writerow(self.flag("ear_vs_nhan"))
            self.assertEqual(grade.doc_bang(file, grade.COT_REPORT), [self.flag("ear_vs_nhan")])
            file.write_text("phan,doi_tuong,vi_tri,quy_tac\ndms,test,bad,ear_vs_nhan\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "khoảng a-b"):
                grade.doc_bang(file, grade.COT_REPORT)

    def test_report_comparison_ignores_order_and_preserves_counts_and_evidence(self):
        a = {**self.flag("ear_vs_nhan"), "muc": "cao", "bai": "Day 23", "chi_tiet": "a"}
        b = {**a, "vi_tri": "16"}
        self.assertEqual(grade.doi_chieu_report([a, b], [b, a]), (0, 0))
        self.assertEqual(grade.doi_chieu_report([a, b], [a, a]), (1, 1))
        self.assertEqual(grade.doi_chieu_report([a], [{**a, "muc": "tb"}]), (1, 1))

    def test_thresholds_are_closed_at_lower_bound(self):
        for recall, precision, points in ((.85, .75, 40), (.7, .6, 28), (.5, .4, 15), (.499, .399, 0)):
            self.assertEqual(grade.diem_script(recall, precision), points)


class StudentToolsTest(unittest.TestCase):
    def test_missing_age_can_be_reported_alongside_duplicate_seat(self):
        with patch.object(qc, "FLAGS", []):
            qc.oms_bai1_co_ban({"ten_lop": {1: "person"}, "anh": {1: [
                {"id": 1, "category_id": 1, "attributes": {"seat": "S1", "belt": "fastened"}},
                {"id": 2, "category_id": 1, "attributes": {"seat": "S1", "age": "adult", "belt": "fastened"}},
            ]}})
            self.assertEqual({flag["quy_tac"] for flag in qc.FLAGS}, {"thieu_thuoc_tinh", "trung_ghe"})

    def test_todo1_checks_real_consent_and_ignores_synthetic(self):
        manifest = [
            {"file": "ok.mp4", "source": "real", "person_id": "P1", "consent_id": "C1"},
            {"file": "missing.mp4", "source": "real", "person_id": "P2", "consent_id": ""},
            {"file": "unknown.mp4", "source": "real", "person_id": "P3", "consent_id": "C3"},
            {"file": "wrong.mp4", "source": "real", "person_id": "P4", "consent_id": "C4"},
            {"file": "invalid.mp4", "source": "real", "person_id": "P5", "consent_id": "C5"},
            {"file": "synthetic.png", "source": "synth", "person_id": "S1", "consent_id": ""},
        ]
        valid_form = {
            "person_id": "P1", "muc_dich": "1", "du_lieu": "1", "thoi_han": "1",
            "rut_lai": "1", "lien_he": "1", "don_vi": "1",
            "nguoi_tick": "nguoi_tham_gia", "trang_thai": "hieu_luc",
        }
        forms = {
            "C1": valid_form,
            "C4": {**valid_form, "person_id": "OTHER"},
            "C5": {**valid_form, "person_id": "P5", "lien_he": "0"},
        }
        with patch.object(qc, "FLAGS", []):
            qc.todo1_hoso_phieu({"manifest": manifest, "phieu": forms})
            flags = {row["doi_tuong"]: row["quy_tac"] for row in qc.FLAGS}
        self.assertEqual(flags, {
            "missing.mp4": "thieu_phieu",
            "unknown.mp4": "phieu_khong_ton_tai",
            "wrong.mp4": "phieu_sai_nguoi",
            "invalid.mp4": "phieu_khong_hop_le",
        })

    def test_todo2_flags_test_synthetic_leakage_and_undercovered_cell(self):
        manifest = [
            {"file": "one.mp4", "person_id": "P1", "source": "real", "light": "day"},
            {"file": "two.mp4", "person_id": "P1", "source": "real", "light": "day"},
            {"file": "synthetic.png", "person_id": "S1", "source": "synth", "light": "day"},
        ]
        lot = {
            "manifest": manifest,
            "chia_tap": {"one.mp4": "train", "two.mp4": "test", "synthetic.png": "test"},
            "nguoi": {"P1": {"phu_kien": "khong"}},
            "muc_tieu": {"muc_tieu_moi_o": 2, "hang": ["khong"], "cot": ["day", "night"]},
        }
        with patch.object(qc, "FLAGS", []):
            qc.todo2_hoso_chia_tap_ma_tran(lot)
            flags = {(row["quy_tac"], row["doi_tuong"], row["vi_tri"]) for row in qc.FLAGS}
        self.assertEqual(flags, {
            ("ro_ri_nguoi", "P1", "split"),
            ("synth_trong_test", "synthetic.png", "split"),
            ("o_thieu", "ma_tran", "khong|night"),
        })

    def test_identity_bonus_detects_names_coordinates_and_plates_not_gps_off(self):
        manifest = [
            {"file": "tran.thi.binh_dms03.mp4", "ghi_chu": ""},
            {"file": "cab_1.mp4", "ghi_chu": "location 10.7769,106.7009"},
            {"file": "cab_2.mp4", "ghi_chu": "GPS tắt khi thu"},
            {"file": "cab_3.mp4", "ghi_chu": "xe 30A-512.34"},
            {"file": "cab_4.mp4", "ghi_chu": "location 91.0,181.0"},
        ]
        with patch.object(qc, "FLAGS", []):
            qc.tuychon_danh_tinh_nang_cao({"manifest": manifest})
            flags = {(row["doi_tuong"], row["quy_tac"]) for row in qc.FLAGS}
        self.assertEqual(flags, {
            ("tran.thi.binh_dms03.mp4", "danh_tinh_ten_nang_cao"),
            ("cab_1.mp4", "danh_tinh_gps_nang_cao"),
            ("cab_3.mp4", "danh_tinh_bien_so"),
        })

    def test_todo3_checks_events_labels_overlaps_and_reversed_coverage(self):
        frames = []
        for frame in range(66):
            frames.append({
                "frame": str(frame), "eye": "open", "mouth": "yawn" if frame < 30 else "closed",
                "head": "front", "gaze": "phone" if frame < 30 else "road",
            })
        frames[0]["eye"] = "invalid"
        gap_frames = [
            {"frame": str(frame), "eye": "closed", "mouth": "closed", "head": "front", "gaze": "road"}
            for frame in list(range(8)) + list(range(9, 17))
        ]
        events = [
            {"row": "2", "event": "yawn", "start": "35", "end": "64"},
            {"row": "3", "event": "eyes_closed", "start": "40", "end": "55"},
            {"row": "4", "event": "eyes_closed", "start": "50", "end": "65"},
            {"row": "5", "event": "phone", "start": "29", "end": "0"},
        ]
        with patch.object(qc, "FLAGS", []):
            qc.todo3_dms_su_kien_vs_frame({
                "frames": {"clip": frames, "gap": gap_frames},
                "events": {"clip": events, "gap": []},
            })
            flags = list(qc.FLAGS)
        codes = {row["quy_tac"] for row in flags}
        self.assertTrue({"gia_tri_khong_hop_le", "su_kien_vs_frame", "chong_lan",
                         "frame_thieu_su_kien"} <= codes)
        self.assertFalse(any(row["quy_tac"] == "frame_thieu_su_kien" and "phone" in row["chi_tiet"]
                             for row in flags))
        self.assertFalse(any(row["doi_tuong"] == "gap" and row["quy_tac"] == "frame_thieu_su_kien"
                             for row in flags))

    def test_ffmpeg_no_output_is_an_error(self):
        with patch.dict(sys.modules, {"cv2": None}), patch.object(
            xem.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        ):
            with self.assertRaisesRegex(ValueError, "Không đọc được frame 9999"):
                xem.doc_frame("test.mp4", 9999)


if __name__ == "__main__":
    unittest.main()
