# Báo cáo cá nhân Day 23

- MSSV: `2A202603184`
- Họ và tên: Trần Như Thái
- Nhóm 73, thành viên A

## Phần việc và bằng chứng

- **TODO-1:** kiểm phiếu theo manifest cho nguồn `real`: mã phiếu phải tồn tại, đúng `person_id`, đủ sáu tick, do người tham gia tick và chưa rút.
- **TODO-2:** phát hiện synthetic nằm trong test, người bị rò giữa train/test và ô ma trận thiếu số clip thật theo phụ kiện/điều kiện sáng.
- **TODO-3:** đối chiếu sự kiện với nhãn frame hai chiều, phát hiện nhãn ngoài tập giá trị và sự kiện cùng loại chồng lấn.
- **Điểm cộng danh tính nâng cao:** phát hiện tên dạng `tran.thi.binh_...`, tọa độ hợp lệ không có chữ GPS và biển số; không gắn cờ “GPS tắt” nếu không có tọa độ.
- Code hồ sơ/DMS đã được C kiểm chéo theo xác nhận của A.
- Bằng chứng code và test: [kiem_cabin.py](../../src/kiem_cabin.py), [test_qc.py](../../tests/test_qc.py). Các mẫu đã đối chiếu: I-023–I-027 (hồ sơ), I-028–I-030 (DMS), I-034–I-036 (danh tính nâng cao).

## Kết quả kiểm tra

| Lô / phạm vi | Precision | Recall | Kết quả |
| --- | ---: | ---: | --- |
| CAB-L01, bắt buộc, toàn checker tích hợp | 86,7% | 100% (26/26) | 40/40 điểm |
| CAB-L01, điểm cộng | 62,5% | 100% (5/5) | Còn cờ hợp lệ cần xem tay |
| CAB-B01, report tái tạo | — | — | 76 cờ, gồm đủ 12 cờ OMS mức cao |

Đã chạy 12 unit tests và `py_compile`. CAB-B01 có 354 dòng manifest, 2.880 frame DMS và 40 ảnh OMS. Report cuối được ghi tại `ket-qua/report_CAB-B01.csv`.

## Điều rút ra

Một `consent_id` có thể tồn tại nhưng vẫn sai người hoặc không hợp lệ; chỉ kiểm tra ô trống sẽ bỏ lọt vấn đề (I-023, I-024). Split phải xét theo `person_id`, không chỉ tên file (I-026). Trong DMS, sự kiện hợp lệ về thời lượng vẫn có thể lệch nhãn frame; cần đối chiếu cả hai chiều (I-028, I-029).

Không có clip DMS nào hoàn toàn không bị cờ nên không thể lấy mẫu clip sạch theo kế hoạch. Nhóm ghi rõ giới hạn này trong Ô 4 và dùng 4 ảnh OMS không cờ do C kiểm tra làm mẫu ngoài cờ. Việc cần làm trước Day 24: kiểm tra link fork và hoàn tất nộp URL/Ô 5 trên LMS theo hướng dẫn của Coach.
