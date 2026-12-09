"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|GPS|gps")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Thay hoso_thieu_phieu_co_ban bằng kiểm phiếu thật sự:
    - chỉ clip source=real mới cần phiếu (synthetic không có người thật);
    - consent_id phải có trong phieu_dong_y.csv và đúng person_id của clip;
    - phiếu hợp lệ: đủ 6 ô tick (muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi),
      nguoi_tick = nguoi_tham_gia (tự nguyện), trang_thai khác da_rut.
    Gợi ý: báo theo từng file của manifest, doi_tuong = tên file.
    """
    cac_o_tick = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        consent_id = r["consent_id"]
        if not consent_id:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2",
                 "Clip thật không có consent_id")
            continue
        phieu = L["phieu"].get(consent_id)
        if phieu is None:
            flag("hoso", r["file"], "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2",
                 f"Không tìm thấy phiếu {consent_id}")
            continue
        if phieu["person_id"] != r["person_id"]:
            flag("hoso", r["file"], "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"Phiếu {consent_id} thuộc {phieu['person_id']}, clip thuộc {r['person_id']}")
            continue
        thieu_tick = [cot for cot in cac_o_tick if phieu[cot] != "1"]
        if phieu["trang_thai"] == "da_rut" or thieu_tick or phieu["nguoi_tick"] != "nguoi_tham_gia":
            chi_tiet = []
            if phieu["trang_thai"] == "da_rut":
                chi_tiet.append("phiếu đã rút")
            if thieu_tick:
                chi_tiet.append("thiếu tick " + ",".join(thieu_tick))
            if phieu["nguoi_tick"] != "nguoi_tham_gia":
                chi_tiet.append(f"người tick={phieu['nguoi_tick']}")
            flag("hoso", r["file"], "consent_id", "phieu_khong_hop_le", "cao", "Ô 2",
                 f"Phiếu {consent_id}: " + "; ".join(chi_tiet))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3).
    a) chia_tap.csv: synthetic không được nằm ở test; một person_id không được có clip ở cả train và test
       (báo doi_tuong = person_id).
    b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light). Phụ kiện lấy từ nguoi_tham_gia.csv
       qua person_id. Ô nào < muc_tieu.json["muc_tieu_moi_o"] -> flag("hoso", "ma_tran", "kinh|ham", "o_thieu", ...).
    """
    theo_nguoi = defaultdict(lambda: defaultdict(list))
    for r in L["manifest"]:
        split = L["chia_tap"].get(r["file"])
        if split == "test" and r["source"] != "real":
            flag("hoso", r["file"], "split", "synth_trong_test", "cao", "Ô 3",
                 f"Nguồn {r['source']} nằm trong test")
        if split in ("train", "test"):
            theo_nguoi[r["person_id"]][split].append(r["file"])
    for person_id, splits in sorted(theo_nguoi.items()):
        if "train" in splits and "test" in splits:
            files = sorted(splits["train"] + splits["test"])
            flag("hoso", person_id, "split", "ro_ri_nguoi", "cao", "Ô 3",
                 "Người xuất hiện ở cả train và test: " + ", ".join(files))

    muc_tieu = L["muc_tieu"]["muc_tieu_moi_o"]
    dem = Counter()
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        nguoi = L["nguoi"].get(r["person_id"])
        if nguoi is not None:
            dem[nguoi["phu_kien"], r["light"]] += 1
    for phu_kien in L["muc_tieu"]["hang"]:
        for light in L["muc_tieu"]["cot"]:
            so_clip = dem[phu_kien, light]
            if so_clip < muc_tieu:
                flag("hoso", "ma_tran", f"{phu_kien}|{light}", "o_thieu", "cao", "Ô 1",
                     f"{phu_kien} × {light}: {so_clip} clip thật < mục tiêu {muc_tieu}")

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện.
    Hàm runs() trong cabin_chuan trả về các đoạn liên tiếp.
    Sau giờ thực hành, bổ sung nhãn frame ngoài GIA_TRI và hai sự kiện cùng loại chồng nhau.
    Dùng các mã quy tắc trong bảng mã QC để report được chấm đúng loại lỗi.
    """
    nhan_su_kien = {
        "eyes_closed": ("eye", "closed"),
        "yawn": ("mouth", "yawn"),
        "phone": ("gaze", "phone"),
    }
    valid_events = defaultdict(list)
    coverage_events = defaultdict(list)

    for clip, rows in L["frames"].items():
        for row in rows:
            frame = int(row["frame"])
            for cot, gia_tri in GIA_TRI.items():
                if row[cot] not in gia_tri:
                    flag("dms", clip, str(frame), "gia_tri_khong_hop_le", "cao", "DMS",
                         f"frame {frame}: {cot}={row[cot]!r} không thuộc {gia_tri}")

    for clip, events in L["events"].items():
        for event in events:
            start, end = int(event["start"]), int(event["end"])
            ten = event["event"]
            coverage_events[clip].append((ten, min(start, end), max(start, end)))
            if start > end:
                continue
            valid_events[clip].append((ten, start, end))
            if ten not in nhan_su_kien:
                continue
            cot, gia_tri = nhan_su_kien[ten]
            frame_rows = {
                int(row["frame"]): row for row in L["frames"].get(clip, [])
                if start <= int(row["frame"]) <= end
            }
            if ten == "eyes_closed":
                sai = sorted(frame for frame, row in frame_rows.items() if row[cot] == "open")
                if sai:
                    for s, e in gop_frame(sai):
                        flag("dms", clip, f"{s}-{e}", "su_kien_vs_frame", "cao", "DMS",
                             f"dòng {event['row']}: eyes_closed nhưng eye=open tại {s}-{e}")
            else:
                dung = sum(row[cot] == gia_tri for row in frame_rows.values())
                if 2 * dung < end - start + 1:
                    flag("dms", clip, f"{start}-{end}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {event['row']}: {ten} chỉ khớp {dung}/{end - start + 1} frame {cot}={gia_tri}")

    for clip, events in L["events"].items():
        theo_loai = defaultdict(list)
        for ten, start, end in valid_events[clip]:
            theo_loai[ten].append((start, end))
        for ten, spans in theo_loai.items():
            overlaps = []
            spans.sort()
            for i, (start, end) in enumerate(spans):
                for other_start, other_end in spans[i + 1:]:
                    if other_start > end:
                        break
                    overlap_start = max(start, other_start)
                    overlap_end = min(end, other_end)
                    if overlap_start <= overlap_end:
                        overlaps.extend(range(overlap_start, overlap_end + 1))
            for start, end in gop_frame(overlaps):
                flag("dms", clip, f"{start}-{end}", "chong_lan", "cao", "DMS",
                     f"Các sự kiện {ten} cùng loại chồng nhau tại {start}-{end}")

    for clip, rows in L["frames"].items():
        for ten, (cot, gia_tri) in nhan_su_kien.items():
            day = [row[cot] == gia_tri for row in rows]
            for i, j in runs(day):
                dau = i
                doan = []
                for index in range(i + 1, j + 1):
                    if int(rows[index]["frame"]) != int(rows[index - 1]["frame"]) + 1:
                        doan.append((dau, index - 1))
                        dau = index
                doan.append((dau, j))
                for bat_dau, ket_thuc in doan:
                    if ket_thuc - bat_dau + 1 < SO_FRAME_TOI_THIEU[ten]:
                        continue
                    start, end = int(rows[bat_dau]["frame"]), int(rows[ket_thuc]["frame"])
                    duoc_phu = any(
                        event_ten == ten
                        and 2 * (min(end, event_end) - max(start, event_start) + 1) >= end - start + 1
                        for event_ten, event_start, event_end in coverage_events[clip]
                        if max(start, event_start) <= min(end, event_end)
                    )
                    if not duoc_phu:
                        flag("dms", clip, f"{start}-{end}", "frame_thieu_su_kien", "cao", "DMS",
                             f"{cot}={gia_tri} liên tục {end - start + 1} frame nhưng thiếu sự kiện {ten}")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Đừng dùng một ngưỡng chung 0,2 cho mọi người: thử rồi xem clip đeo kính trong lô luyện.
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip, rows in L["frames"].items():
        for mat in ("mattrai", "matphai"):
            ear = [ear_mat(diem_dung_duoc(L, clip, int(r["frame"])), mat) for r in rows]
            mo = [e for r, e in zip(rows, ear) if r["eye"] == "open" and e is not None]
            if not mo:
                continue
            muc_mo = statistics.median(mo)
            thap = [r["eye"] == "open" and e is not None and e < 0.45 * muc_mo for r, e in zip(rows, ear)]
            for i, j in runs(thap):
                if j - i + 1 < 5:
                    continue
                tb = statistics.mean(ear[i:j + 1])
                s, e = rows[i]["frame"], rows[j]["frame"]
                flag("dms", clip, f"{s}-{e}", "ear_vs_nhan", "cao", "DMS × Bài 3",
                     f"{mat}: eye=open nhưng EAR tb {tb:.3f} < 45% mức mở của clip {muc_mo:.3f}")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    def tb_x(d, ids):
        xs = [d[p][0] for p in ids if p in d]
        return statistics.mean(xs) if xs else None

    loi = defaultdict(lambda: defaultdict(list))       # (clip, quy_tac) -> frame -> [mô tả]
    for (clip, fr), pts in L["diem"].items():
        dem = Counter((p["group"], p["point_id"]) for p in pts)
        trung = sorted({f"{g}:{pid}" for (g, pid), n in dem.items() if n > 1})
        if trung:
            loi[(clip, "trung_point_id")][fr].append("lặp " + ",".join(trung))
        co = {p["skeleton"] for p in pts}
        thieu = [s for s in SKELETON if s not in co]
        if thieu:
            loi[(clip, "thieu_skeleton")][fr].append("thiếu " + ",".join(thieu))
        oo = sorted({p["point_id"] for p in pts if p["occluded"] == "1" and p["outside"] == "1"}, key=int)
        if oo:
            loi[(clip, "occ_va_out")][fr].append("điểm " + ",".join(oo))
        d = diem_dung_duoc(L, clip, fr)
        dao = []
        for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
            xt, xp = tb_x(d, SKELETON[trai]), tb_x(d, SKELETON[phai])
            if xt is not None and xp is not None and xt >= xp:
                dao.append(f"{trai} x={xt:.1f} >= {phai} x={xp:.1f}")
        if dao:
            loi[(clip, "dao_trai_phai")][fr].append("; ".join(dao))
    for (clip, qt), theo_frame in sorted(loi.items()):
        for s, e in gop_frame(theo_frame):
            mau = theo_frame[s][0]
            flag("dms", clip, f"{s}-{e}", qt, "cao", "Bài 3", f"{e - s + 1} frame, vd frame {s}: {mau}")

def toa_do_pose(diem, *, chi_visible=False):
    """Lấy tọa độ điểm trong ảnh, có thể giới hạn ở điểm Visible."""
    if (not diem or diem["outside"] != "0" or not diem["x"] or not diem["y"]
            or (chi_visible and diem["occluded"] != "0")):
        return None
    return float(diem["x"]), float(diem["y"])


def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    Gợi ý: vẽ polygon ra ảnh nhị phân bằng PIL.ImageDraw.polygon rồi so pixel (numpy).
    """
    from itertools import combinations

    import numpy as np
    from PIL import Image, ImageDraw

    kich_thuoc = {i["id"]: (i["width"], i["height"]) for i in L["coco"]["images"]}
    ten_lop = L["ten_lop"]
    for img, anns in L["anh"].items():
        rong, cao = kich_thuoc[img]
        nguoi = [a for a in anns if ten_lop[a["category_id"]] == "person"]
        mat_na = []
        day_cheo = []
        for a in anns:
            if ten_lop[a["category_id"]] != "seatbelt":
                continue
            anh_nhi_phan = Image.new("1", (rong, cao))
            ve = ImageDraw.Draw(anh_nhi_phan)
            for da_giac in a["segmentation"]:
                if len(da_giac) >= 6:
                    ve.polygon(list(zip(da_giac[::2], da_giac[1::2])), fill=1)
            pixel = np.asarray(anh_nhi_phan)
            dien_tich = np.count_nonzero(pixel)
            if dien_tich == 0:
                continue
            mat_na.append((a["id"], pixel, dien_tich))
            at = a.get("attributes", {})
            if at.get("part") == "diagonal":
                day_cheo.append((a["id"], at.get("seat"), pixel))

        ghe_co_day_cheo = {ghe for _, ghe, _ in day_cheo}
        for a in nguoi:
            at = a.get("attributes", {})
            ghe = at.get("seat")
            if at.get("belt") == "fastened" and ghe in GHE and ghe not in ghe_co_day_cheo:
                flag("oms", img, f"ann={a['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"Ghế {ghe} belt=fastened nhưng thiếu mặt nạ diagonal")

            pose = L["pose"].get(a["id"], {})
            co_tay = {}
            for p in (10, 11):
                xy = toa_do_pose(pose.get(p), chi_visible=True)
                if xy is not None and 0 <= xy[0] < rong and 0 <= xy[1] < cao:
                    co_tay[p] = xy
            for ma, ghe_day, pixel in day_cheo:
                bi_phu = [f"{p}=({x:g}, {y:g})" for p, (x, y) in co_tay.items() if pixel[int(y), int(x)]]
                if bi_phu:
                    flag("oms", img, f"ann={ma};{a['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                         f"Dây chéo {ghe_day} phủ cổ tay Visible " + ", ".join(bi_phu))

        for (id_a, pixel_a, dt_a), (id_b, pixel_b, dt_b) in combinations(mat_na, 2):
            giao = np.count_nonzero(pixel_a & pixel_b)
            nho = min(dt_a, dt_b)
            if giao * 10 > nho * 3:
                flag("oms", img, f"ann={id_a};{id_b}", "mat_na_trung", "cao", "Bài 2",
                     f"Phần giao {giao}/{nho} px ({giao / nho:.1%} mặt nạ nhỏ hơn)")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    ten_lop = L["ten_lop"]
    for img, anns in L["anh"].items():
        for a in anns:
            if ten_lop[a["category_id"]] != "person":
                continue
            vi_tri = f"ann={a['id']}"
            pose = L["pose"].get(a["id"])
            if not pose:
                flag("oms", img, vi_tri, "thieu_pose", "cao", "Bài 4", "Person chưa có skeleton")
                continue

            occ_out = [str(p) for p, r in sorted(pose.items()) if r["occluded"] == r["outside"] == "1"]
            if occ_out:
                flag("oms", img, vi_tri, "pose_occ_out", "cao", "Bài 4",
                     "Điểm vừa Occluded vừa Outside: " + ", ".join(occ_out))

            toa_do = {p: toa_do_pose(r) for p, r in pose.items()}
            so_visible = sum(toa_do[p] is not None and r["occluded"] == "0" for p, r in pose.items())
            co_moc_dau = any(toa_do.get(p) is not None for p in MOC_DAU)
            if (so_visible < NGUONG_POSE_VISIBLE and co_moc_dau
                    and any(r["scope"] != "UNCERTAIN_SCOPE" for r in pose.values())):
                flag("oms", img, vi_tri, "pose_thieu_scope", "cao", "Bài 4",
                     f"{so_visible}/17 điểm Visible, còn mốc đầu, thiếu UNCERTAIN_SCOPE")

            dao = []
            for phai, trai in ((6, 7), (12, 13)):
                xy_phai, xy_trai = toa_do.get(phai), toa_do.get(trai)
                if xy_phai is not None and xy_trai is not None and xy_trai[0] >= xy_phai[0]:
                    dao.append(f"x({trai})={xy_trai[0]:g} ≥ x({phai})={xy_phai[0]:g}")
            if dao:
                flag("oms", img, vi_tri, "pose_dao_lr", "cao", "Bài 4", ", ".join(dao))

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    ten_that = re.compile(r"(?<![A-Za-z0-9])(?:[a-z]+\.)+[a-z]+_[a-z0-9]+")
    toa_do = re.compile(r"(?<![\d.])([-+]?\d{1,3}\.\d+)\s*,\s*([-+]?\d{1,3}\.\d+)(?![\d.])")
    bien_so = re.compile(r"(?<![A-Z0-9])\d{2}[A-Z]-\d{3}\.\d{2}(?!\d)")
    tu_gps = re.compile(r"\bGPS\b", re.IGNORECASE)
    for r in L["manifest"]:
        du_lieu = r["file"] + " " + r["ghi_chu"]
        if ten_that.search(du_lieu):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh_ten_nang_cao", "cao", "Ô 2",
                 "Tên có dạng họ.tên trong metadata")
        if not tu_gps.search(du_lieu):
            for match in toa_do.finditer(du_lieu):
                lat, lon = map(float, match.groups())
                if -90 <= lat <= 90 and -180 <= lon <= 180:
                    flag("hoso", r["file"], "file+ghi_chu", "danh_tinh_gps_nang_cao", "cao", "Ô 2",
                         f"Tọa độ không có nhãn GPS: {match.group()}")
                    break
        if bien_so.search(du_lieu):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh_bien_so", "cao", "Ô 2",
                 "Biển số xe trong metadata")

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    # a) MAR cao mà không gán yawn. Lô luyện: closed ~0,05, talk <= 0,30, yawn >= 0,59 -> ngưỡng 0,5.
    NGUONG_MAR, DAI_MAR = 0.5, 10
    for clip, rows in L["frames"].items():
        m = [mar(diem_dung_duoc(L, clip, int(r["frame"]))) for r in rows]
        cao = [x is not None and x > NGUONG_MAR and r["mouth"] != "yawn" for r, x in zip(rows, m)]
        for i, j in runs(cao):
            if j - i + 1 >= DAI_MAR:
                nhan = Counter(r["mouth"] for r in rows[i:j + 1]).most_common()
                flag("dms", clip, f"{rows[i]['frame']}-{rows[j]['frame']}", "mar_vs_nhan", "tb", "DMS × Bài 3",
                     f"MAR tb {statistics.mean(m[i:j + 1]):.2f} > {NGUONG_MAR} trong {j - i + 1} frame, mouth={nhan}")
    # b) Số sự kiện so với kịch bản. Đếm sự kiện HIỆU LỰC: bỏ sự kiện đảo/quá ngắn (đã có cờ riêng)
    #    và cộng đoạn nhãn frame đủ dài chưa có sự kiện phủ một nửa (đã có cờ frame_thieu_su_kien),
    #    để chỉ còn lại lệch kịch bản thật, không báo trùng lỗi khác.
    NHAN = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}
    kb_clip = {r["file"].rsplit(".", 1)[0]: r["scenario"] for r in L["manifest"]}
    for clip, rows in L["frames"].items():
        kb = L["kich_ban"].get(kb_clip.get(clip, ""))
        if not kb:
            continue
        ky_vong = Counter()
        for muc in kb["su_kien_ky_vong"].split(";"):
            if "=" in muc:
                k, v = muc.split("=")
                ky_vong[k.strip()] = int(v)
        nhan_fr = {int(r["frame"]): r for r in rows}
        def ho_tro(ev, a, b):                          # >= một nửa frame của sự kiện có nhãn cùng loại
            cot, gt = NHAN.get(ev, (None, None))
            return cot and 2 * sum(nhan_fr.get(f, {}).get(cot) == gt for f in range(a, b + 1)) >= b - a + 1
        hop_le = [(e["event"], int(e["start"]), int(e["end"])) for e in L["events"][clip]
                  if int(e["start"]) <= int(e["end"])
                  and int(e["end"]) - int(e["start"]) + 1 >= SO_FRAME_TOI_THIEU.get(e["event"], 1)]
        gop = []                                       # gộp sự kiện cùng loại chồng nhau (đã có cờ chong_lan)
        for ev, a, b in sorted(hop_le):
            if gop and gop[-1][0] == ev and a <= gop[-1][2]:
                gop[-1][2] = max(gop[-1][2], b)
            else:
                gop.append([ev, a, b])
        hop_le = [tuple(x) for x in gop]
        thuc = Counter(ev for ev, a, b in hop_le if ho_tro(ev, a, b))
        for ev, (cot, gt) in NHAN.items():
            for i, j in runs([r[cot] == gt for r in rows]):
                s, e = int(rows[i]["frame"]), int(rows[j]["frame"])
                phu = max([min(e, b) - max(s, a) + 1 for x, a, b in hop_le if x == ev] + [0])
                if e - s + 1 >= SO_FRAME_TOI_THIEU[ev] and phu * 2 < e - s + 1:
                    thuc[ev] += 1
        lech = {k: (ky_vong[k], thuc[k]) for k in SU_KIEN if ky_vong[k] != thuc[k]}
        if lech:
            flag("dms", clip, "", "lech_kich_ban", "tb", "DMS",
                 f"{kb_clip[clip]} ({kb['su_kien_ky_vong']}): " +
                 "; ".join(f"{k} kỳ vọng {a}, thực {b}" for k, (a, b) in lech.items()))

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    ten_lop = L["ten_lop"]
    for img, anns in L["anh"].items():
        tre = []
        ghe_tre = []
        for a in anns:
            lop = ten_lop[a["category_id"]]
            if lop == "child_seat":
                ghe_tre.append(a)
            if lop != "person":
                continue
            at = a.get("attributes", {})
            if at.get("age") == "child":
                tre.append(a)
            pose = L["pose"].get(a["id"], {})
            ghe = at.get("seat")
            vi_tri = f"ann={a['id']}"
            if pose and at.get("belt") == "fastened" and not any(
                    toa_do_pose(pose.get(p), chi_visible=True) is not None for p in (6, 7)):
                flag("oms", img, vi_tri, "belt_khong_can_cu", "tb", "Bài 1",
                     "Hai vai không Visible, cần kiểm bằng chứng dây chéo vai–hông")

            hong_phai = toa_do_pose(pose.get(12), chi_visible=True)
            hong_trai = toa_do_pose(pose.get(13), chi_visible=True)
            if hong_phai is None or hong_trai is None or ghe not in L["vung_ghe"]:
                continue
            cx = (hong_phai[0] + hong_trai[0]) / 2
            cy = (hong_phai[1] + hong_trai[1]) / 2
            vung = [s for s, (x1, y1, x2, y2) in L["vung_ghe"].items() if x1 <= cx <= x2 and y1 <= cy <= y2]
            if len(vung) == 1 and vung[0] != ghe:
                flag("oms", img, vi_tri, "seat_theo_hong", "tb", "Bài 1 × Bài 4",
                     f"Trung điểm hông ({cx:.1f}, {cy:.1f}) nằm ở {vung[0]}, nhãn {ghe}")

        for a in ghe_tre:
            x, y, w, h = a["bbox"]
            ghe = a.get("attributes", {}).get("seat")
            tre_trong_ghe = []
            for t in tre:
                tx, ty, tw, th = t["bbox"]
                if x <= tx + tw / 2 <= x + w and y <= ty + th / 2 <= y + h:
                    tre_trong_ghe.append(t)
            if not tre_trong_ghe:
                flag("oms", img, f"ann={a['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"Ghế trẻ {ghe} không có tâm box trẻ bên trong, cần mở ảnh xác nhận")
            for t in tre_trong_ghe:
                ghe_cua_tre = t.get("attributes", {}).get("seat")
                if ghe_cua_tre in GHE and ghe in GHE and ghe_cua_tre != ghe:
                    flag("oms", img, f"ann={a['id']};{t['id']}", "ghe_tre_lech", "tb", "Bài 1",
                         f"Trẻ ở trong box ghế {ghe} nhưng có seat={ghe_cua_tre}")

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    def tb(d, ids, k):
        v = [d[p][k] for p in ids if p in d]
        return statistics.mean(v) if v else None

    MAT, MUI, MIENG = list(range(14, 30)), SKELETON["songmui"], list(range(30, 50))
    loi = defaultdict(lambda: defaultdict(list))       # (clip, quy_tac, muc) -> frame -> [mô tả]
    for clip, rows in L["frames"].items():
        truoc = None
        for r in rows:
            fr = int(r["frame"])
            d = diem_dung_duoc(L, clip, fr)
            x1, y1, x2, y2 = (float(r[k]) for k in ("face_x1", "face_y1", "face_x2", "face_y2"))
            rong = x2 - x1
            ngoai = sorted(p for p, (x, y) in d.items() if not (x1 <= x <= x2 and y1 <= y <= y2))
            if ngoai:
                loi[(clip, "diem_ngoai_hop", "tb")][fr].append("điểm " + ",".join(map(str, ngoai)))
            # nhảy điểm: TRUNG VỊ độ dịch các điểm của skeleton (có ở cả hai frame) > 10% bề rộng mặt.
            # Trung vị -> một điểm lạc (đã có diem_ngoai_hop) không kéo cả skeleton; bỏ frame đảo trái/phải
            # (đã có dao_trai_phai) vì đổi Point ID làm skeleton "nhảy" giả.
            dao = any(tb(d, SKELETON[a], 0) is not None and tb(d, SKELETON[b], 0) is not None
                      and tb(d, SKELETON[a], 0) >= tb(d, SKELETON[b], 0)
                      for a, b in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")))
            if truoc is not None and not dao and rong > 0:
                for s, ids in SKELETON.items():
                    dich = [math.hypot(d[p][0] - truoc[p][0], d[p][1] - truoc[p][1])
                            for p in ids if p in d and p in truoc]
                    if dich and statistics.median(dich) > 0.10 * rong:
                        loi[(clip, "nhay_diem", "tb")][fr].append(
                            f"{s} dịch trung vị {statistics.median(dich):.1f}px > 10% bề rộng mặt {rong:.0f}px")
            truoc = None if dao else d
            # thứ tự dọc (y tăng xuống dưới): mắt < mũi < miệng. Bỏ frame head=up (mặt ngửa hợp lệ).
            if r["head"] == "up":
                continue
            ym, yn, yi = tb(d, MAT, 1), tb(d, MUI, 1), tb(d, MIENG, 1)
            if None not in (ym, yn) and ym >= yn or None not in (yn, yi) and yn >= yi:
                loi[(clip, "thu_tu_doc", "thap")][fr].append("y mắt/mũi/miệng " + "/".join("-" if v is None else f"{v:.0f}" for v in (ym, yn, yi)))
    for (clip, qt, muc), theo_frame in sorted(loi.items()):
        for s, e in gop_frame(theo_frame):
            flag("dms", clip, f"{s}-{e}", qt, muc, "Bài 3",
                 f"{e - s + 1} frame, vd frame {s}: {theo_frame[s][0]}")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    for fn in (hoso_danh_tinh_co_ban, dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
