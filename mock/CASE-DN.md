# Ca DN · Phân tán dòng tiền qua nhiều tài khoản

Ảnh tham chiếu: [Mạng 20 tài khoản](case-dn-network.png) · [12 lần quan sát chưa xác định đối ứng](case-dn-unresolved.png). Ảnh mạng chỉ hiển thị các cạnh được chọn để minh họa.

Ca giả lập lấy cảm hứng từ [mô tả của Bộ Công an về vụ Đà Nẵng](https://bocongan.gov.vn/bai-viet/cong-an-da-nang-lam-ro-duong-day-lua-dao-rua-tien-khoang-700-ty-dong-1793241321). Tên, tài khoản, số tiền và từng chặng dưới đây đều được tạo cho kiểm thử. Nhánh quay về A là tình huống bổ sung của mock. XML chỉ ghi giao dịch ngân hàng.

Ca thử gồm **176 dòng ghi sổ trong 7 XML**, phủ kỳ 01/08–14/11/2026. Riêng cụm chính tháng 11 có **699.446.250.000 VND** qua 16 lượt chuyển (`DN-101` đến `DN-116`), tính mỗi tham chiếu một lần. Chỉ số này cộng giá trị trên các chặng và có thể tính cùng dòng tiền qua nhiều chặng. Các đợt trước và các nhánh bổ sung `DN-NET-*` không nằm trong tổng.

| Sao kê | Tài khoản | Vai trò quan sát được |
|---|---|---|
| [A](case-dn-a.xml) | TEST-DN-001 | Nhận ba khoản rồi chia sang B và C. |
| [B](case-dn-b.xml) | TEST-DN-002 | Nhận từ A và một nguồn khác, chuyển sang D, X và C. |
| [C](case-dn-c.xml) | TEST-DN-003 | Nhận từ A và B, chuyển sang D, E và X. |
| [D](case-dn-d.xml) | TEST-DN-004 | Tài khoản doanh nghiệp. Có khoản nhận từ B và C, khoản chuyển sang E và các giao dịch hóa đơn xen kẽ. |
| [E](case-dn-e.xml) | TEST-DN-005 | Nhận từ C và D, chuyển sang X và Y. |
| [F](case-dn-f.xml) | TEST-DN-041 | Nối với A, B, C, G và X qua nhiều kỳ. Có khoản nhận từ đối ứng chỉ lộ số che một phần. |
| [G](case-dn-g.xml) | TEST-DN-042 | Nối với B, C, D, F và các đối ứng ngoài. Có khoản chuyển đi thiếu định danh người nhận. |

## Định danh và phạm vi quan sát

- **20 tài khoản có mã định danh trong dữ liệu giả lập.** Có 7 tài khoản có sao kê riêng và 13 tài khoản chỉ xuất hiện với vai trò đối ứng. Mã tài khoản và ngân hàng xác định nút trên biểu đồ. Hồ sơ này chưa mô phỏng việc xác minh chủ sở hữu theo KYC.
- **12 giao dịch có đối ứng chưa xác định**, đánh dấu `identityStatus="UNRESOLVED"`. Đây là 12 lần quan sát, chưa đủ dữ liệu để đếm số chủ tài khoản thực tế. Khi vẽ, dùng mã dòng nguồn để giữ từng đầu mút riêng cho đến khi có căn cứ ghép.
- `DN-NET-026` và `DN-NET-030` cùng hiện `****2718` tại `MOCK-NH04`. `DN-NET-033` và `DN-NET-036` cùng hiện `****4450` tại `MOCK-NH02`. Hai cặp này kiểm thử việc hệ thống tránh ghép chỉ vì trùng phần số lộ ra và mã ngân hàng.
- Nhánh bổ sung ngày 12/11 **D → G → F → X** có thể đối soát tới F. Khoản F → X có trong sao kê F, nhưng thiếu sao kê X để kiểm tra các giao dịch tiếp theo của X.

## Kết quả kiểm thử kỳ vọng

1. **Tách nhánh.** Ngày 12/11, A nhận 145,85375 tỷ từ ba đối ứng, sau đó chuyển tổng 138,8425 tỷ sang B và C. B còn nhận 47,2025 tỷ từ nguồn khác. Mỗi chặng giữ mã tham chiếu và dòng XML nguồn.
2. **Hợp nhánh và điểm dừng.** D nhận từ B và C. E nhận từ C và D. X và Y xuất hiện là đối ứng, nhưng bộ mẫu không có sao kê riêng của họ. Sơ đồ chỉ mở rộng theo giao dịch đã quan sát, không suy ra chặng mua tài sản mã hóa.
3. **Vòng theo thời gian.** Một chuỗi mẫu là A → B → X → A, bằng các giao dịch `DN-105`, `DN-108` và `DN-116`. Một chuỗi khác là A → C → E → X → A bằng `DN-106`, `DN-110`, `DN-113` và `DN-116`. Hai chuỗi chia sẻ cạnh cuối. Cạnh đó chỉ xuất hiện một lần trong sơ đồ tổng và không chứng minh cùng một khoản tiền đã quay về.
4. **Đối soát.** Ghép các bút toán hai phía theo tham chiếu trong ca này, kiểm tra đúng hướng, thời điểm, loại tiền và số tiền. Mỗi lần chuyển chỉ tạo một cạnh. Giữ cả hai dòng nguồn.
5. **Giao dịch xen kẽ.** Giữ phí, rút ATM và cặp thanh toán–hoàn tiền `DN-BG08`/`DN-BG09` trong sổ nguồn. Cặp hoàn tiền có liên kết rõ ràng và không thuộc chuỗi vòng đang kiểm thử.

Cảnh báo thử nghiệm nên chỉ đúng các giao dịch làm phát sinh từng dấu hiệu. Ngưỡng và quyết định nghiệp vụ chờ QLTT xác nhận.

## Các đợt trước cụm chính

| Thời gian | Dữ liệu quan sát được | Kỳ vọng |
|---|---|---|
| 27/08–21/09 | A chuyển sang B, B chuyển cho X cuối tháng 8. Tháng 9 có khoản X chuyển lại A. | Người rà soát thấy đường nối qua hai tháng và khoảng trống do thiếu sao kê X. Khoản chuyển lại chỉ là liên kết theo thời gian. |
| 09/09 | Hai đối ứng chuyển tiền vào D, sau đó D chi cho nhà cung cấp. Các dòng có mã hóa đơn hoặc hợp đồng. | So sánh với cụm tách tiền nhanh. Mã chứng từ giúp tìm bằng chứng bổ sung khi rà soát. |
| 16–18/09 | C chuyển qua D và E, sau đó E chuyển sang Y. Giữa các chặng có giao dịch nền. | Hiện đúng thứ tự và dừng tại Y vì chưa có sao kê của Y. |
| 08–19/10 | B ghi Nợ hai khoản 650 triệu chuyển cho C, cách nhau một phút. C chỉ có một dòng ghi Có 650 triệu và thiếu tham chiếu chung. | Giữ ba bút toán nguồn. Gắn dòng ghi Có với nhóm ứng viên cần đối chiếu và chưa chọn cặp, tránh đếm thành ba khoản chuyển đã xác nhận. |
| 10–14/11 | Có một đợt C → E → Y trước cụm chuyển lớn. Cụm chính quay lại các đối ứng đã thấy ở các kỳ trước. | Cho phép mở rộng lịch sử từ cảnh báo, nhưng giữ ranh giới giữa các đợt. |

Các nhánh và kết quả kỳ vọng phục vụ kiểm thử. Việc xác minh mục đích giao dịch cần chứng từ và dữ liệu nghiệp vụ bổ sung.
