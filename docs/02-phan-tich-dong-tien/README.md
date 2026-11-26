# Chức năng 2: Phân tích dòng tiền và phát hiện giao dịch đáng ngờ

## 1. Mục tiêu

Xây dựng một quy trình thống nhất để tiếp nhận chứng từ giao dịch dạng PDF/ảnh, số hóa dữ liệu vào cơ sở dữ liệu, trực quan hóa luồng tiền và hỗ trợ phát hiện giao dịch đáng ngờ.

Hệ thống phục vụ cán bộ QLTT trong quá trình điều tra, rà soát và lập báo cáo. Kết quả phân tích và cảnh báo là thông tin hỗ trợ; kết luận cuối cùng vẫn do cán bộ nghiệp vụ thực hiện.

## 2. Phạm vi tổng thể

```text
Chứng từ PDF/Image
        |
        v
       OCR
        |
        v
  XML chuẩn hóa
        |
        v
Parser + Validator
        |
        v
  Cơ sở dữ liệu SQL
        |
        +-- Luồng 1: SQL -> Graph JSON -> Cytoscape -> Biểu đồ dòng tiền
        |
        +-- Luồng 2: SQL -> Thuật toán/Rule + AI nội bộ -> Cảnh báo
```

Phạm vi hiện tại gồm:

1. Nhận chứng từ giao dịch PDF hoặc ảnh.
2. OCR và sinh XML theo cấu trúc thống nhất.
3. Kiểm tra, chuẩn hóa và ghi dữ liệu XML vào SQL.
4. Truy vấn dữ liệu SQL để dựng biểu đồ dòng tiền bằng Cytoscape.
5. Đưa dữ liệu qua thuật toán và AI nội bộ để đánh giá, phát hiện, cảnh báo giao dịch đáng ngờ.
6. Lưu dấu vết dữ liệu và hoạt động xử lý để phục vụ kiểm tra, giải trình.

## 3. Đối tượng sử dụng

- Cán bộ QLTT: tra cứu, phân tích luồng tiền, tiếp nhận và xử lý cảnh báo.
- Cán bộ điều tra/kiểm tra: truy vết giao dịch và thu thập bằng chứng.
- Cán bộ quản trị: quản lý cấu hình, quyền truy cập, rule và phiên bản tích hợp.
- Hệ thống AI nội bộ: nhận dữ liệu đầu vào và trả về kết quả đánh giá rủi ro.

## 4. Quy trình nghiệp vụ

### 4.1. Tiếp nhận chứng từ

Người dùng tải lên một hoặc nhiều chứng từ giao dịch. Hệ thống cần:

- Chấp nhận PDF và các định dạng ảnh được phê duyệt.
- Kiểm tra định dạng, dung lượng, số trang và khả năng đọc file.
- Sinh mã hồ sơ và mã tài liệu duy nhất.
- Lưu file gốc bất biến để đối chiếu về sau.
- Ghi nhận người tải lên, thời gian, nguồn tài liệu và chi nhánh liên quan.
- Ngăn hoặc cảnh báo file trùng lặp theo checksum và thông tin nghiệp vụ.

### 4.2. OCR: PDF/Image sang XML

Engine OCR chưa được chốt. Phần tích hợp cần được thiết kế dưới dạng adapter để có thể thay engine mà không ảnh hưởng các bước phía sau.

XML dự kiến chứa:

- Mã giao dịch và loại giao dịch.
- Ngày giờ giao dịch.
- Số tiền và loại tiền tệ.
- Tài khoản nguồn, tài khoản đích.
- Tên chủ tài khoản và các bên liên quan.
- Ngân hàng, chi nhánh, kênh giao dịch.
- Nội dung giao dịch.
- Thông tin định danh xuất hiện trên chứng từ.
- Trang và vùng ảnh nguồn của từng trường dữ liệu.
- Độ tin cậy OCR của từng trường.

Mỗi tài liệu có một trong các trạng thái:

- `UPLOADED`: đã tiếp nhận.
- `OCR_PROCESSING`: đang OCR.
- `OCR_COMPLETED`: OCR thành công.
- `REVIEW_REQUIRED`: có trường dữ liệu cần kiểm tra thủ công.
- `OCR_FAILED`: OCR thất bại.

Các trường có độ tin cậy thấp hoặc vi phạm quy tắc định dạng phải được đưa vào hàng đợi kiểm tra thủ công. Người kiểm tra được xem đồng thời ảnh gốc, giá trị OCR và giá trị sửa lại.

### 4.3. Kiểm tra và nhập XML vào SQL

Quá trình nhập dữ liệu gồm:

1. Kiểm tra XML theo XSD/schema và phiên bản schema.
2. Kiểm tra các trường bắt buộc.
3. Chuẩn hóa ngày giờ, tiền tệ, số tiền, số tài khoản và mã ngân hàng.
4. Đối chiếu các quy tắc logic, ví dụ tài khoản nguồn khác tài khoản đích và số tiền hợp lệ.
5. Xác định bản ghi trùng lặp.
6. Ghi dữ liệu hợp lệ vào SQL trong một transaction.
7. Lưu chi tiết lỗi đối với dữ liệu không hợp lệ.
8. Liên kết bản ghi SQL với XML và chứng từ gốc.

Không được làm mất dữ liệu đầu vào. Hệ thống phải lưu được ba lớp để truy vết:

- Chứng từ gốc.
- XML/raw data do OCR sinh ra.
- Dữ liệu đã chuẩn hóa trong SQL.

### 4.4. Luồng 1: Trực quan hóa dòng tiền

Người dùng chọn một tài khoản, khách hàng hoặc giao dịch làm điểm bắt đầu. Backend truy vấn SQL, xác định các giao dịch liên quan và chuyển kết quả thành graph JSON cho Cytoscape.

Quy ước graph:

- Node biểu diễn tài khoản, khách hàng, tổ chức hoặc thực thể liên quan.
- Edge biểu diễn giao dịch chuyển tiền.
- Hướng edge đi từ bên chuyển sang bên nhận.
- Edge chứa số tiền, thời gian, loại tiền, nội dung và mã giao dịch.

Các thao tác nghiệp vụ dự kiến:

- Chọn khoảng thời gian phân tích.
- Lọc theo số tiền, loại tiền, ngân hàng, chi nhánh và kênh giao dịch.
- Chọn số tầng truy vết tính từ node gốc.
- Mở rộng hoặc thu gọn từng node.
- Xem chi tiết giao dịch khi chọn edge.
- Xem chứng từ gốc gắn với giao dịch.
- Tô màu tài khoản hoặc giao dịch theo loại và mức rủi ro.
- Đánh dấu node/edge cần đưa vào hồ sơ điều tra.
- Xuất biểu đồ thành ảnh hoặc PDF.
- Xuất danh sách giao dịch đang hiển thị.

Để tránh quá tải, backend phải giới hạn số node/edge mặc định, phân trang hoặc mở rộng theo yêu cầu. Giao diện cần cảnh báo trước khi tải graph quá lớn.

Graph JSON tối thiểu:

```json
{
  "nodes": [
    {
      "data": {
        "id": "ACCOUNT-001",
        "label": "Tài khoản 001",
        "type": "account",
        "riskLevel": "medium"
      }
    }
  ],
  "edges": [
    {
      "data": {
        "id": "TRANSACTION-001",
        "source": "ACCOUNT-001",
        "target": "ACCOUNT-002",
        "amount": 500000000,
        "currency": "VND",
        "transactionTime": "2026-11-26T09:30:00+07:00"
      }
    }
  ]
}
```

### 4.5. Luồng 2: Phát hiện và cảnh báo giao dịch đáng ngờ

Nghiệp vụ nhận diện cụ thể sẽ được chốt sau với đơn vị chuyên môn. Kiến trúc ban đầu cần hỗ trợ hai lớp đánh giá:

1. **Rule/thuật toán:** các quy tắc rõ ràng, có thể kiểm tra và giải trình.
2. **AI nội bộ:** mô hình của công ty đánh giá mẫu giao dịch và trả về điểm hoặc nhóm rủi ro.

Dữ liệu đầu vào có thể gồm:

- Giao dịch đơn lẻ.
- Chuỗi giao dịch trong một khoảng thời gian.
- Quan hệ giữa các tài khoản trong graph.
- Thông tin khách hàng và tài khoản đã được phép sử dụng.
- Kết quả từ rule engine.
- Lịch sử cảnh báo và kết luận trước đây.

Kết quả đánh giá tối thiểu cần có:

- Mã cảnh báo.
- Điểm và mức rủi ro.
- Nhóm hành vi nghi ngờ.
- Danh sách giao dịch/tài khoản liên quan.
- Rule hoặc mô hình tạo ra cảnh báo.
- Lý do và bằng chứng giải thích được.
- Phiên bản rule/model.
- Thời điểm đánh giá.

Vòng đời cảnh báo dự kiến:

```text
NEW -> ASSIGNED -> UNDER_REVIEW -> CONFIRMED / DISMISSED -> CLOSED
```

Cán bộ được phân công phải có thể bổ sung nhận xét, gắn bằng chứng, xác nhận hoặc bác bỏ cảnh báo. Phản hồi này được lưu để báo cáo chất lượng và có thể làm dữ liệu cải thiện mô hình khi được phê duyệt.

Hệ thống AI không tự động kết luận khách hàng có hành vi lừa đảo hoặc rửa tiền. Mọi cảnh báo phải qua cán bộ có thẩm quyền xem xét.

## 5. Mô hình dữ liệu sơ bộ

| Bảng | Mục đích |
| --- | --- |
| `cases` | Hồ sơ phân tích/điều tra |
| `documents` | Metadata chứng từ gốc |
| `document_pages` | Trang và vị trí file/ảnh |
| `ocr_runs` | Lần thực hiện OCR, engine và trạng thái |
| `ocr_fields` | Giá trị OCR, độ tin cậy và vị trí nguồn |
| `import_batches` | Lô nhập XML vào SQL |
| `customers` | Chủ thể khách hàng |
| `accounts` | Tài khoản giao dịch |
| `transactions` | Giao dịch đã chuẩn hóa |
| `transaction_parties` | Vai trò các bên trong giao dịch |
| `analysis_runs` | Lần chạy rule/AI |
| `alerts` | Cảnh báo và trạng thái xử lý |
| `alert_evidence` | Bằng chứng gắn với cảnh báo |
| `review_actions` | Lịch sử thao tác nghiệp vụ |
| `audit_logs` | Nhật ký kiểm toán hệ thống |

Mô hình chính thức cần được rà soát theo hệ quản trị CSDL, chuẩn dữ liệu và chính sách lưu trữ của ngân hàng.

## 6. Yêu cầu API sơ bộ

Các nhóm API dự kiến:

- Tiếp nhận, tra cứu và tải chứng từ.
- Gửi OCR, nhận kết quả và kiểm tra trạng thái OCR.
- Xem/sửa dữ liệu OCR cần kiểm tra thủ công.
- Validate và import XML.
- Tra cứu giao dịch, tài khoản và khách hàng.
- Truy vấn graph theo node gốc, thời gian, bộ lọc và số tầng.
- Khởi chạy phân tích rule/AI và xem trạng thái.
- Tra cứu, phân công, cập nhật và đóng cảnh báo.
- Xuất biểu đồ, dữ liệu và báo cáo.

Các API xử lý lâu như OCR, graph lớn và AI nên chạy bất đồng bộ, có mã job và trạng thái tiến trình.

## 7. Phân quyền và bảo mật

- Phân quyền theo vai trò, đơn vị và phạm vi dữ liệu.
- Chỉ người có thẩm quyền được xem chứng từ và thông tin khách hàng.
- Mã hóa dữ liệu khi truyền và khi lưu theo tiêu chuẩn nội bộ.
- Che/mask thông tin nhạy cảm trên màn hình khi phù hợp.
- Ghi audit log cho thao tác xem, tải, sửa, xuất dữ liệu và xử lý cảnh báo.
- Không ghi dữ liệu nhạy cảm đầy đủ vào application log.
- Việc gửi dữ liệu sang AI phải tuân thủ phạm vi dữ liệu được phê duyệt.
- Có chính sách lưu trữ, lưu vết phiên bản và hủy dữ liệu theo quy định.

## 8. Yêu cầu phi chức năng

- Có khả năng xử lý lại từng bước mà không tạo dữ liệu trùng.
- Một lỗi OCR/AI không làm mất chứng từ hoặc dữ liệu đã nhập.
- Theo dõi được trạng thái xử lý từ đầu đến cuối.
- Có cơ chế retry, timeout và hàng đợi lỗi.
- Truy vấn graph phải có giới hạn bảo vệ hệ thống.
- Kết quả phân tích phải tái hiện được theo phiên bản rule/model.
- Các thay đổi dữ liệu nghiệp vụ phải có lịch sử trước và sau.
- Dữ liệu xuất báo cáo phải đối chiếu được với chứng từ nguồn.

## 9. Ngoại lệ chính

- File hỏng, có mật khẩu hoặc định dạng không hỗ trợ.
- Ảnh mờ, nghiêng, thiếu trang hoặc OCR có độ tin cậy thấp.
- XML sai schema hoặc thiếu trường bắt buộc.
- Giao dịch trùng hoặc mâu thuẫn dữ liệu.
- Không xác định được tài khoản nguồn/đích.
- Graph vượt giới hạn cho phép.
- Engine OCR hoặc AI không phản hồi.
- AI trả kết quả thiếu lý do/bằng chứng bắt buộc.

Mỗi ngoại lệ cần có mã lỗi, thông báo dễ hiểu, trạng thái xử lý và khả năng thực hiện lại khi phù hợp.

## 10. Tiêu chí nghiệm thu sơ bộ

- Tải được chứng từ hợp lệ và lưu đúng file gốc.
- Sinh/nhận XML đúng schema đã thống nhất.
- Phát hiện trường OCR có độ tin cậy thấp để kiểm tra thủ công.
- Import XML hợp lệ vào SQL mà không tạo bản ghi trùng.
- Truy vết được bản ghi SQL về XML và chứng từ gốc.
- API graph trả đúng node, edge, hướng, số tiền và thời gian.
- Cytoscape hiển thị, lọc, mở rộng và xem chi tiết được luồng tiền.
- Xuất được biểu đồ và danh sách giao dịch phục vụ hồ sơ.
- Rule/AI trả cảnh báo có điểm, loại, lý do, bằng chứng và phiên bản.
- Cán bộ xử lý được đầy đủ vòng đời cảnh báo.
- Mọi thao tác nhạy cảm có audit log.

## 11. Phân chia công việc tham khảo cho team 4 người

| Vai trò | Phạm vi chính |
| --- | --- |
| Thành viên 1 | Tiếp nhận file, OCR adapter, XML schema, màn hình kiểm tra OCR |
| Thành viên 2 | Mô hình SQL, parser/validator, import và API dữ liệu |
| Thành viên 3 | Graph API, Cytoscape, bộ lọc và xuất biểu đồ/báo cáo |
| Thành viên 4 | Rule engine, tích hợp AI, quản lý cảnh báo và audit |

Cả nhóm cần thống nhất trước XML schema, mô hình dữ liệu lõi và hợp đồng API vì đây là điểm giao giữa các phần việc.

## 12. Các vấn đề cần chốt

- Engine OCR và phương thức tích hợp.
- Mẫu chứng từ thực tế và chất lượng đầu vào.
- XML schema/XSD chính thức và quy tắc versioning.
- Hệ quản trị SQL và mô hình dữ liệu chuẩn của ngân hàng.
- Cách nhận diện khách hàng/tài khoản giữa nhiều nguồn dữ liệu.
- Giới hạn số tầng, node và edge của graph.
- Danh sách tình huống/rule giao dịch đáng ngờ.
- Giao thức, đầu vào và đầu ra của AI nội bộ.
- Yêu cầu giải thích kết quả AI.
- Quy trình phân công, phê duyệt và đóng cảnh báo.
- Mẫu báo cáo và định dạng xuất phục vụ NHNN.
- Chính sách phân quyền, lưu trữ và bảo vệ dữ liệu.

## 13. Ngoài phạm vi hiện tại

- Tự động kết luận hành vi vi phạm.
- Tự động gửi báo cáo ra hệ thống bên ngoài.
- Huấn luyện mô hình AI mới.
- Chốt các kịch bản lừa đảo/rửa tiền khi chưa có xác nhận nghiệp vụ.
- Thay đổi trực tiếp dữ liệu giao dịch tại hệ thống nguồn.
