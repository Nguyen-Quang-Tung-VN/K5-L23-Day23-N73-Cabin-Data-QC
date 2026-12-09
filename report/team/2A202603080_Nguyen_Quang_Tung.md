# Báo cáo cá nhân Day 23

- MSSV: `2A202603080`
- Họ và tên: Nguyễn Quang Tùng
- Nhóm 73, thành viên B

## Phần việc và bằng chứng

- **TODO-4:** so EAR từng mắt với trung vị của chính clip, phát hiện đoạn nhãn `eye=open` nhưng EAR thấp; không dùng một ngưỡng cố định cho mọi người.
- **TODO-5:** rà cấu trúc 50 điểm mặt: ID trùng, skeleton thiếu, Occluded + Outside và trái/phải theo ảnh.
- **Điểm cộng:** đối chiếu MAR/kịch bản và vị trí điểm mặt.
- Viết prompt, ca thử sai/đúng và kết quả trong [prompt_ai.md](../../ket-qua/prompt_ai.md). Mẫu DMS đã kiểm chéo gồm I-031 (đảo trái/phải) và I-028–I-030 (sự kiện/frame do A phụ trách).
- Tổng hợp [Ô 4 và quyết định lô](group_report.md); C đã đối chiếu 22 cờ OMS, trong đó có đủ 12 cờ mức cao, và cung cấp ảnh bằng chứng.

## Kết quả kiểm tra

| Lô / phạm vi | Precision | Recall | Kết quả |
| --- | ---: | ---: | --- |
| CAB-L01, bắt buộc, toàn checker tích hợp | 86,7% | 100% (26/26) | 40/40 điểm |
| CAB-L01, điểm cộng | 62,5% | 100% (5/5) | False positive cần kiểm tay |
| CAB-B01, report tái tạo | — | — | 76 cờ; 12 cờ OMS mức cao được đưa vào issue list |

Trong CAB-B01, `ear_vs_nhan` tạo 3 cờ; cần mở video để phân biệt nhãn mắt sai với điểm mặt bị lóa kính. Một cờ cấu trúc điểm mặt của CAB-1002 xác nhận đảo trái/phải (I-031). Các con số trên là kết quả checker toàn nhóm, không phải phép đo riêng cho code TODO-4/5.

## Điều rút ra

Ngưỡng EAR theo clip giúp tránh báo nhầm cho người đeo kính; cờ vẫn chỉ là câu hỏi cần người xem video quyết định. Ở OMS, quy tắc “ghế trẻ không có trẻ” có thể đánh dấu ghế trống hợp lệ, nên cần ảnh đối chứng trước khi sửa. Trong CAB-B01 không có clip DMS hoàn toàn sạch; nhóm đã ghi rõ giới hạn đó thay vì khẳng định có mẫu clip không cờ.

Việc cần làm trước Day 24: kiểm tra bản report/issue list cuối cùng và nộp URL fork cùng Ô 5 cá nhân trên LMS.
