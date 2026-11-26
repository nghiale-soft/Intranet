# Runbook demo · Import, biểu đồ và cảnh báo

## Mục tiêu

Chạy một luồng khép kín bằng dữ liệu giả lập: tạo hồ sơ, nhập 7 XML, kiểm tra kết quả nhập, dựng biểu đồ dòng tiền và hiển thị một cảnh báo có giao dịch bằng chứng. Cảnh báo chỉ ở trạng thái mới; demo không phân công hoặc xác định người xử lý.

Dữ liệu và kết quả chuẩn nằm trong [manifest](demo-manifest.yaml). Ca nghiệp vụ chi tiết nằm trong [CASE-DN](CASE-DN.md).

## Chuẩn bị

- Chạy frontend và backend theo [hướng dẫn chạy local](../docs/project/engineering/02-chay-demo.md).
- Dùng một hồ sơ trống cho mỗi lần demo.
- Chỉ dùng các file `case-dn-a.xml` đến `case-dn-g.xml`.
- Đánh dấu hồ sơ và file là dữ liệu giả lập, không dùng dữ liệu thật.

## Kịch bản chính

### 1. Tạo hồ sơ

Tạo một hồ sơ phân tích mới với tên `Ca Đà Nẵng giả lập · Import, graph và cảnh báo`.

Kỳ vọng: hồ sơ ở trạng thái có thể nhận file và chưa có cảnh báo.

### 2. Nhập sao kê

Nhập lần lượt bảy file XML trong manifest.

Kỳ vọng sau khi nhập đủ:

- Có 7 sao kê.
- Có 176 bút toán nguồn.
- Có 20 tài khoản có mã định danh trong phạm vi hồ sơ.
- Có 12 đầu mút đối ứng `UNRESOLVED`.
- Mỗi file giữ được tên file, hash và nội dung nguồn để mở lại từ giao dịch.

Nhập lại một file đã nhập.

Kỳ vọng: hệ thống nhận diện file trùng trong cùng hồ sơ, không tạo thêm bút toán hoặc cạnh graph.

### 3. Kiểm tra đối soát

Mở phần đối soát hoặc danh sách giao dịch của hồ sơ.

Kỳ vọng:

- 16 mã tham chiếu `DN-101` đến `DN-116` được nhận diện.
- `DN-105`, `DN-106`, `DN-107`, `DN-109`, `DN-110`, `DN-111` và `DN-114` có đủ hai phía, trạng thái `MATCHED`.
- Chín mã còn lại chỉ có một phía quan sát được và không được hiển thị là đã đối soát hoàn tất.
- Trường hợp hai khoản ghi Nợ 650 triệu và một khoản ghi Có thiếu tham chiếu nằm ở trạng thái `NEEDS_REVIEW`; không tự chọn cặp.
- Hai cặp chỉ trùng phần số tài khoản che không bị ghép thành một tài khoản.

### 4. Mở biểu đồ

Mở graph với:

- Tài khoản trọng tâm: `TEST-DN-001`.
- Thời gian: 12/11/2026 đến 14/11/2026.
- Số chặng: dùng giá trị đủ để nhìn thấy A → B/C → D/E → X/Y trong phạm vi dữ liệu đã nhập.

Kỳ vọng:

- Cạnh đi từ tài khoản gửi đến tài khoản nhận.
- Cạnh song song vẫn có ID riêng.
- Tài khoản có sao kê, chỉ xuất hiện ở đầu đối ứng và đầu mút chưa xác định có cách hiển thị khác nhau.
- Graph không suy ra lịch sử của X hoặc Y khi không có sao kê của họ.
- Chọn cạnh `DN-105` hiển thị số tiền `83.937.500.000 VND`, thời điểm `2026-11-12T09:03:00+07:00` và hai bút toán nguồn.
- Có thể mở mã tham chiếu và dòng XML nguồn từ phần chi tiết.

### 5. Mở cảnh báo

Sau khi nhập file mới, backend tự tính lại quy tắc `demo-rapid-dispersal-v1` trên hồ sơ. Chọn cảnh báo ở panel bên cạnh để mở graph bằng chứng.

Quy tắc: dùng cửa sổ trượt dài 60 phút. Trong cửa sổ đó, một tài khoản nhận tiền từ ít nhất 3 đối ứng có mã rồi chuyển đi ít nhất 90% tổng tiền vừa nhận. Chỉ tính lượt chuyển VND đủ hai đầu và chưa bị đánh dấu cần đối chiếu. Với ca này, cửa sổ xét là `2026-11-12T08:06:00+07:00` đến `2026-11-12T09:06:00+07:00`.

Kỳ vọng cảnh báo của `TEST-DN-001`:

- Trạng thái: `NEW`.
- Tiền vào: `145.853.750.000 VND`.
- Tiền ra: `138.842.500.000 VND`.
- Tỷ lệ tiền ra: khoảng `95,2%`.
- Có 3 đối ứng đầu vào có mã.
- Bằng chứng gồm đúng `DN-101`, `DN-102`, `DN-103`, `DN-105`, `DN-106`.
- Mở cảnh báo sẽ tô đúng các cạnh bằng chứng trên graph.
- Chưa có người hoặc Chi nhánh được gán cảnh báo.

### 6. Kết thúc demo

Để nguyên cảnh báo ở trạng thái `NEW`. Không thực hiện phân công, kết luận nghiệp vụ, xác nhận cảnh báo hoặc xuất báo cáo.

## Tiêu chí đạt

Demo đạt khi người xem có thể đi từ một hồ sơ trống đến màn hình graph và cảnh báo mà không phải nhập tay dữ liệu trung gian, đồng thời mở được nguồn của ít nhất một cạnh matched và nhìn thấy rõ các giới hạn dữ liệu chưa quan sát được.

## Các điểm cần nói rõ khi trình diễn

- Tất cả dữ liệu là giả lập.
- Graph thể hiện dòng tiền đã quan sát, không khẳng định toàn bộ dòng tiền thực tế.
- Cảnh báo là kết quả của rule minh họa, không phải kết luận có hành vi vi phạm.
- Cảnh báo chưa được phân công và chưa xác định người xử lý.
