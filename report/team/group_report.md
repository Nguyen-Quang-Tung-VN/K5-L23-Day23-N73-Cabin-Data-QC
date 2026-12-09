# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Nguyễn Quang Tùng; rà soát: Trần Như Thái · Ngày: 2026-12-09
Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

## 1. Máy quét gì

| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---:|---:|---:|
| Hồ sơ: 354 dòng manifest, 56 phiếu, 354 dòng chia tập, 15 ô ma trận | 354 mục manifest | 30 | 30 |
| DMS: 8 clip, 2.880 frame, 11 sự kiện, 143.695 dòng điểm mặt | 8 clip / 2.880 frame | 24 | 21 |
| OMS: 40 ảnh, 264 annotation, 1.632 điểm pose (96 skeleton) | 40 ảnh / 264 annotation | 22 | 12 |
| **Tổng** |  | **76** | **63** |

Report được tái tạo bằng `python src/kiem_cabin.py lo/CAB-B01 --out ket-qua/report_CAB-B01.csv`; cột `muc` cho biết độ ưu tiên, không phải kết luận lỗi.

## 2. Người xem gì

- Đã đối chiếu **35 cờ**: toàn bộ 22 cờ OMS (gồm đủ 12 cờ mức cao), 10 mẫu hồ sơ/DMS và 3 cờ danh tính nâng cao. Dựa trên `issue_list.csv`, có 29 lỗi xác nhận và 6 trường hợp hợp lệ; precision của mẫu có chủ đích là **82,9% (29/35)**, không phải precision toàn lô.
- Hồ sơ được đối chiếu bằng khóa dòng trong `manifest.csv`, `phieu_dong_y.csv`, `chia_tap.csv` và `muc_tieu.json`, gồm tên lộ danh tính, tọa độ và biển số (I-034–I-036). DMS được xem bằng `src/xem.py` và đối chiếu trực tiếp `events.csv`, `frames.csv`, `face_points.csv`; các mẫu gồm CAB-1001, 1002, 1004, 1005 và 1007.
- C đã kiểm 4 ảnh OMS không có cờ (ảnh 7, 14, 24, 29), phát hiện 1 lỗi mặt nạ bị phần thân che ở ảnh 7. Đây là mẫu nhỏ, có chủ đích: **1/4 ảnh**, không suy rộng thành tỷ lệ lỗi toàn lô. Bằng chứng: `ket-qua/issue/oms_CAB-B01_mau_ngoai_co.png`.
- Không có clip DMS nào hoàn toàn không bị cờ: cả 8/8 clip đều có ít nhất một cờ. Vì vậy không thể chọn clip DMS sạch như kế hoạch; thay vào đó nhóm kiểm thêm các frame nằm ngoài đoạn bị cờ (CAB-1001 frame 50, CAB-1004 frame 50, CAB-1007 frame 20) và dùng 4 ảnh OMS ngoài cờ làm mẫu độc lập.

## 3. Rủi ro đã biết

- Các cờ dựa trên tọa độ hoặc nhãn máy không thay thế được xem ảnh: mặt nạ dây bị che bởi thân người có thể lọt (issue I-033); nhãn trẻ thiếu hẳn cần người xác nhận; các sai seat có thể kéo theo cờ thiếu mặt nạ không đúng nguyên nhân.
- Có cờ hợp lệ trong mẫu OMS: ghế trẻ trống và một số cảnh thiếu căn cứ để kết luận dây (I-011, I-012, I-014, I-017, I-020, I-022). DMS cũng có trường hợp sự kiện quá ngắn đồng thời lệch một frame nhãn; cần kiểm tay trước khi sửa (I-032).
- CAB-L01 cho toàn checker precision bắt buộc 86,7%, recall 100% (40/40 điểm); precision điểm cộng 62,5%, recall 100%. Các false positive chính ở lô luyện liên quan ghế trẻ trống, nhãn GPS chỉ ghi “GPS tắt”, và hai quy tắc OMS cần xem ảnh. Kết quả này không thay cho kiểm tra thủ công CAB-B01.

## 4. Quyết định lô: Rework

- **Quyết định: Rework, chưa phát hành.**
- Căn cứ: phiếu sai người/phiếu do nhân viên tick và chia tập rò người cần xử lý trước khi dùng dữ liệu (I-023–I-026); còn lỗi OMS đã xác nhận như mặt nạ phủ tay, thiếu skeleton và thiếu nhãn trẻ (I-006, I-010, I-019); ngoài cờ còn phát hiện mặt nạ qua vùng bị che (I-033).
- Trước khi gửi khách: xử lý phiếu và split, bổ sung dữ liệu thiếu của ma trận, sửa các lỗi DMS/OMS đã xác nhận, kiểm lại các cờ hợp lệ để tránh sửa nhầm, rồi chạy lại report trên cùng phiên bản script và đối chiếu lại issue list.
