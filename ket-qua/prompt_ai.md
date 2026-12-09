# Quy tắc nhờ AI viết — `ear_vs_nhan` (TODO-4, DMS × Bài 3) · Nhóm 73

Người thực hiện: thành viên B. Code nằm ở `todo4_dms_ear` trong `src/kiem_cabin.py`.

## Prompt đã dùng (4 phần theo `mau/prompt_ai.md`)

> Viết một hàm Python `todo4_dms_ear(L)` cho script QC cabin.
>
> **1. Dữ liệu vào**
> - `L["frames"]`: dict `clip -> list dòng` của `dms/frames.csv`, đã sắp theo frame. Cột dùng: `clip`, `frame` (số nguyên, 30 fps), `eye` ∈ {open, half, closed, occluded}.
> - `L["diem"]`: dict `(clip, frame) -> list dòng` của `dms/face_points.csv`, cột `clip, frame, group, skeleton, point_id, x, y, occluded, outside`.
> - Hàm có sẵn: `diem_dung_duoc(L, clip, frame)` trả `{point_id: (x, y)}` cho điểm có toạ độ và `outside == "0"`; `ear_mat(diem, mat)` trả EAR hoặc `None` nếu thiếu điểm; `runs(list_bool)` trả các đoạn `(start, end)` tính cả hai đầu; `flag(...)` thêm một dòng report.
>
> **2. Quy tắc (chép từ guideline Day 21 / Bài 3, không tự đoán)**
> - Mắt 8 điểm, trái/phải tính theo ảnh: `mattrai` 14–21 (khoé 14 và 18, cặp đứng 15–21, 17–19); `matphai` 22–29 (khoé 22 và 26, cặp đứng 23–29, 25–27). EAR = tổng hai cạnh đứng / (2 × cạnh ngang) — đã có trong `ear_mat`.
> - Mỗi clip, mỗi mắt xét riêng: mức "mắt mở" = **trung vị** EAR ở các frame `eye == "open"` của **chính clip đó** (bỏ frame EAR = None).
> - Cờ mỗi đoạn **≥ 5 frame liên tiếp** có `eye == "open"` và `EAR < 0,45 × mức mở`.
> - **Không** dùng ngưỡng chung 0,2: người đeo kính có EAR lúc mở ~0,21.
>
> **3. Kết quả ra**: mỗi đoạn gọi `flag("dms", clip, f"{s}-{e}", "ear_vs_nhan", "cao", "DMS × Bài 3", chi_tiet)`; `s`, `e` lấy từ cột `frame`, tính cả hai đầu; `chi_tiet` ghi tên mắt, EAR trung bình của đoạn và mức mở của clip. Dòng này vào `ket-qua/report_CAB-B01.csv` (cột phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet).
>
> **4. Ràng buộc**: chỉ thư viện chuẩn (`statistics`) và hàm có sẵn ở trên; dưới 15 dòng; không đọc ảnh/video. Mỗi cờ là câu hỏi cho người kiểm (nhãn sai hay điểm sai do lóa kính), không tự sửa dữ liệu.

**Không dán ảnh mặt hay video vào trợ lý AI.** Chỉ dán tên cột, chữ ký hàm và vài dòng toạ độ tổng hợp như bộ thử dưới.

## Code nhận được (sau khi rà)

```python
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
```

## Thử trước khi tin

Dữ liệu tổng hợp hoàn toàn (không ảnh, không người thật): mỗi ca là một "clip" 60 frame; toạ độ 6 điểm EAR mỗi mắt được dựng để EAR đúng bằng giá trị mong muốn (cạnh ngang 40 px). Script thử gọi thẳng `todo4_dms_ear` với một `L` nhỏ chỉ có `frames` và `diem`.

### 5 ca SAI cố ý (phải ra 5 cờ)

| Ca | Dựng dữ liệu | Kết quả |
|---|---|---|
| sai1_nham_5f | mở 0,30; frame 20–24 (đúng 5 frame) mắt trái EAR = 20% mức mở, nhãn vẫn `open` | 1 cờ `20-24`, EAR tb 0,060 / mức mở 0,300 |
| sai2_kinh_nham | người đeo kính, mở 0,21; frame 10–29 mắt trái 30% mức mở, nhãn `open` | 1 cờ `10-29`, 0,063 / 0,210 |
| sai3_mat_phai | chỉ mắt phải thấp (15%) frame 40–50, mắt trái bình thường | 1 cờ `40-50` (matphai), 0,044 / 0,290 |
| sai4_sat_nguong | mắt trái 44% mức mở frame 5–12 (ngay dưới ngưỡng 45%) | 1 cờ `5-12`, 0,132 / 0,300 |
| sai5_cuoi_clip | mắt trái 10% mức mở frame 53–59, đoạn chạm frame cuối | 1 cờ `53-59`, 0,032 / 0,320 |

**Tổng: 5 cờ / 5 ca — đạt.**

### 5 ca ĐÚNG (phải ra 0 cờ)

| Ca | Dựng dữ liệu | Kết quả |
|---|---|---|
| dung1_kinh_mo | đeo kính, EAR mở đều 0,21 / 0,20 suốt clip | 0 cờ |
| dung2_chop_4f | chớp mắt 4 frame (EAR 10%) nhãn `open` — dưới ngưỡng 5 frame | 0 cờ |
| dung3_nhan_closed | EAR 10% frame 10–30 ở cả hai mắt, nhãn đã là `closed` | 0 cờ |
| dung4_bang_nguong | mắt trái 46% mức mở frame 5–15 (trên ngưỡng 45%) | 0 cờ |
| dung5_che_mat | frame 20–35 EAR mắt trái rất thấp nhưng khoé 14 có `outside=1` → `diem_dung_duoc` bỏ điểm, EAR = None | 0 cờ |

**Tổng: 0 cờ / 5 ca — đạt.**

### Đối chứng: quy tắc ngây thơ "EAR < 0,2"

Chạy cùng hai bộ với ngưỡng cố định 0,2 (vẫn ≥ 5 frame, `eye=open`): bộ SAI ra 5 cờ, nhưng bộ ĐÚNG ra **1 cờ nhầm** (`dung4_bang_nguong 5-15`, EAR 0,138 < 0,2 dù vẫn ở 46% mức mở của người đó). Ngưỡng theo từng clip là cần thiết. Ca kính `dung1` không bị cờ ở bản thử này vì 0,20 không nhỏ hơn 0,2. Trên lô luyện thật (clip kính cab_9002, EAR mở ~0,21), dao động quanh 0,2 sẽ sinh cờ nhầm, đúng như đáp án CAB-L01-005 cảnh báo.

## Chỗ phải rà / sửa so với bản AI viết

Bản thử đầu đã ra 5/5 và 0/5, nên không phải sửa logic sau khi chạy. Trước khi chạy, nhóm rà từng dòng theo danh sách dưới. Đây là những chỗ AI dễ làm sai nếu prompt không nói rõ:

1. **Trung vị chỉ lấy frame `eye=open` và bỏ `None`.** Nếu lấy trên mọi frame, clip có đoạn nhắm dài sẽ kéo mức mở xuống và bỏ lọt lỗi. Code lọc bằng `r["eye"] == "open" and e is not None`.
2. **Mỗi mắt có mức mở riêng.** Không gộp hai mắt, vì ca `sai3_mat_phai` chỉ lệch một bên.
3. **Vị trí lấy theo cột `frame`, không theo chỉ số list**, để đúng định dạng `start-end` khi clip không bắt đầu từ frame 0.
4. **Bỏ clip không có frame mở hợp lệ** (`if not mo: continue`) để tránh `statistics.median([])` báo lỗi.
5. **Điểm Outside bị loại trước khi tính EAR**, dùng `diem_dung_duoc`: ca `dung5_che_mat` chứng minh không cờ nhầm khi điểm mắt nằm ngoài ảnh.

## Kết quả trên lô luyện CAB-L01

- `ear_vs_nhan` bắt đúng `cab_9004 142-159` (CAB-L01-009, mắt nhắm thật mà nhãn `open`, EAR tb 0,056 / 0,055, mức mở 0,300 / 0,306). Hai mắt cho hai cờ cùng đoạn: grader tính 1 trúng + 1 trùng, không làm giảm precision.
- **Không cờ nhầm** clip đeo kính `cab_9002` (CAB-L01-005) hay clip khẩu trang `cab_9004` (CAB-L01-012).
- Trên lô chấm CAB-B01: 3 cờ `ear_vs_nhan`. Cần mở video bằng `python src/xem.py ear lo/CAB-B01 <clip>` để quyết định là nhãn sai hay điểm sai do lóa kính.
