# Thiết kế biểu đồ và API · Mục 02

Thư viện đã chọn là [Cytoscape.js](https://js.cytoscape.org/), package npm `cytoscape`. Phương án tích hợp và hợp đồng REST dưới đây đang chờ duyệt.

## Tích hợp với Next.js

- Gọi Cytoscape.js trực tiếp trong Client Component của Next.js. Component sở hữu container, gắn các sự kiện chọn nút/cạnh, cập nhật elements khi đổi dữ liệu và gọi `destroy()` khi tháo component. [Next.js Client Components](https://nextjs.org/docs/app/getting-started/server-and-client-components) · [Cytoscape.js API](https://js.cytoscape.org/)
- Mặc định dùng layout `breadthfirst` có nút trọng tâm để mở graph theo lớp. Vị trí trên sơ đồ thể hiện bố cục, còn thứ tự giao dịch đọc theo thời điểm hiển thị. Có thể kéo nút, thu phóng và chọn cạnh để mở chi tiết.
- Một khoản chuyển quy chuẩn là một cạnh. Nhiều lần chuyển cùng hai đầu vẫn giữ ID riêng. Tách các cạnh song song và cho xem từ danh sách giao dịch khi chúng khó bấm trên sơ đồ.
- Phân biệt ba loại nút: có sao kê, chỉ thấy tại đầu đối ứng, và đầu chưa xác định. Nhóm đối soát mơ hồ hiển thị trong chi tiết cần xác minh. Các bút toán ứng viên vẫn truy được nhưng chưa tính thành các khoản chuyển đã đối soát.
- Khi mở cảnh báo, tô đúng tập ID giao dịch bằng chứng. Cán bộ có thể xem bảng giao dịch đồng bộ với bộ lọc và mở bút toán nguồn nếu có quyền. Các file PNG trong mock là ảnh tham chiếu cho thiết kế. Chức năng xuất ảnh trực tiếp trong ứng dụng chờ xác nhận phạm vi.

## API đề xuất

API demo trả dữ liệu của hồ sơ giả lập đang xem. Kiểm tra phạm vi hồ sơ ở backend cho các tuyến chứa `caseId`. Phân quyền theo Chi nhánh thuộc giai đoạn sau. Phiên bản API đề xuất là `/api/v1`.

| API dưới `/api/v1` | Hành vi |
|---|---|
| `POST /cases` | Tạo hồ sơ demo để gom nhiều sao kê giả lập. |
| `POST /cases/{caseId}/imports` | Nhập một XML qua multipart `file`. Sau khi nhập file mới, tính lại cảnh báo trong cùng transaction. Nếu trùng nội dung trong hồ sơ, trả kết quả đã nhập. |
| `GET /cases/{caseId}/graph` | Trả nút/cạnh theo tài khoản trọng tâm, kỳ và số chặng. `alertId` giới hạn graph vào tập bằng chứng của cảnh báo. `meta.truncated` báo kết quả bị cắt. |
| `GET /cases/{caseId}/imports/{importId}/source` | Tải XML nguồn dưới dạng tệp đính kèm. |
| `GET /cases/{caseId}/transfers/{transferId}` | Trả chi tiết khoản chuyển, các dòng nguồn và tình trạng đối soát. |
| `GET /cases/{caseId}/alerts` | Danh sách cảnh báo sinh từ giao dịch đã nhập vào hồ sơ demo. |
| `GET /cases/{caseId}/alerts/{alertId}` | Mở cảnh báo, lý do và tập bằng chứng để tô graph. |

Ví dụ phản hồi graph theo phần dữ liệu `DN-105`. Số tiền chuyển dưới dạng chuỗi số nguyên theo đơn vị nhỏ nhất để giữ chính xác khi qua JSON. Các ID API dưới đây chỉ minh họa hợp đồng.

```json
{
  "elements": {
    "nodes": [
      {"data": {"id": "acct-a", "label": "A · Minh Châu", "coverage": "has_statement"}},
      {"data": {"id": "acct-b", "label": "B · Khánh Duy", "coverage": "has_statement"}}
    ],
    "edges": [
      {"data": {
        "id": "transfer-105",
        "source": "acct-a",
        "target": "acct-b",
        "reference": "DN-105",
        "amountMinor": "83937500000",
        "currency": "VND",
        "occurredAt": "2026-11-12T09:03:00+07:00",
        "reconciliationStatus": "matched",
        "sourceEntryCount": 2
      }}
    ]
  },
  "meta": {"truncated": false}
}
```

Giới hạn nút/cạnh cần cấu hình ở backend và hiệu chỉnh qua dữ liệu thử. Đầu mút chưa xác định giữ ID riêng theo dòng nguồn. Graph chỉ chứa các giao dịch nằm trong tài liệu mà hồ sơ có quyền truy cập.
