# An toàn và vận hành|Giữ tài khoản, dữ liệu và phần mềm luôn ổn

## tai-khoan|Mật khẩu và xác thực 2 lớp|Cửa nhà nên có hai ổ khóa.|1
### [4.2] Bật xác thực 2 lớp thế nào?
::: flow
**Mở**|Hệ thống → Tài khoản, thẻ Bảo mật.
**Quét QR**|Bằng ứng dụng tạo mã trên điện thoại.
**Nhập mã**|Mã vừa hiện ra.
**Cất mã khôi phục**|Mất điện thoại thì cần tới nó.
:::
Lộ mật khẩu thì người lạ vẫn thiếu mã trên điện thoại bạn. Chạy trên VPS thì nên bật ngay.
### [4.0] Đổi mật khẩu
**Hệ thống → Tài khoản → Đổi mật khẩu**, từ 8 ký tự. Các máy khác sẽ bị đăng xuất.
### [4.1] Quên mật khẩu
Không lấy lại được từ trình duyệt, phải làm trên máy cài Friday.

| Cài ở | Làm |
|---|---|
| Windows | Bấm đúp `reset-auth.bat` trong thư mục friday, khởi động lại |
| Mac | Bấm đúp `reset-auth.command`, khởi động lại |
| VPS | Mở Claude Code trên VPS, dán câu dưới |

```
Đặt lại mật khẩu quản trị của Friday trên máy chủ này rồi khởi động lại Friday.
Làm theo tài liệu docs/14-bao-mat-tai-khoan.md trong thư mục friday.
```
> LƯU Ý: Cách trên Windows và Mac xóa cả xác thực 2 lớp. Nhớ bật lại.

## bao-mat|Dữ liệu của bạn có an toàn không|Biết dữ liệu nằm đâu thì mới giữ được.|2
### [4.3] Friday có an toàn, có lộ dữ liệu không?
::: flow
**Máy của bạn**|Toàn bộ tài liệu và trí nhớ nằm ở đây.
**Hãng AI bạn chọn**|Nhận câu hỏi và phần tài liệu cần cho câu đó.
**Máy của bạn**|Nhận câu trả lời và lưu lại.
:::
Vì vậy, thông tin mật của khách thì cân nhắc trước khi đưa vào.

| Lớp khóa | Giữ cho bạn |
|---|---|
| Đăng nhập và 2 lớp | Người lạ không vào được |
| Khóa tạm khi sai nhiều lần | Chống dò mật khẩu |
| Mã hóa khóa API, token | Lộ tệp cũng khó đọc |
| [Ba mức quyền](#/ket-noi) | Friday không làm quá phần được giao |
> MẸO: Sao lưu thì giữ cả `settings.json` và `.secret_key`. Thiếu một tệp là phải nhập lại mọi khóa.
### [4.4] Chạy trên VPS cần làm gì cho an toàn?
1. Tạo tài khoản quản trị **ngay** khi cài xong.
2. Bật xác thực 2 lớp.
3. Vào qua HTTPS. Đừng mở cổng 7777 ra ngoài.
4. Chạy ở nhà rồi mở ra ngoài thì phải bật bắt buộc đăng nhập trong [tệp .env](#/tuy-chinh).
### [4.7] Dùng gói Claude, ChatGPT có bị khóa tài khoản không?
**Có rủi ro, và đã có người bị khóa.** Gói cá nhân dành cho nhu cầu thông thường của một người.

| Cách dùng | Mức lo |
|---|---|
| Một người, dùng hằng ngày trên máy mình | Thấp hơn |
| Chạy nền ngày đêm, chạy trên VPS | Cao hơn |
| Nhiều người chung một tài khoản | Cao, đừng làm |
| Bot trả lời khách | Nên dùng **khóa API** |

Lỡ bị khóa thì khiếu nại với hãng, và đổi model chính sang hãng khác.

## cap-nhat|Cập nhật, tắt và bật lại|Lên bản mới, dữ liệu giữ nguyên.|1
### [1.6] Cập nhật bản mới thế nào?
Trong thư mục `friday`, chạy lệnh dưới rồi chạy lại [lệnh cài](#/cai-tren-may):
```
git pull
```
Nút **Cập nhật ngay** trong Cài đặt cũng được, nhưng có thể lấy về bản chưa thử kỹ với Friday. Bản mới lỗi thì Friday tự quay về bản cũ.
### [1.10] Tắt Friday và bật lại thế nào?

| Máy | Tắt | Bật |
|---|---|---|
| Windows | Bấm đúp tệp `stop-...bat` | Bấm đúp tệp `start-...vbs` |
| Mac | Bấm đúp tệp `Stop ... .command` | Bấm đúp tệp `Start ... .command` |
| VPS | Nhờ Claude Code: "tắt dịch vụ Friday" | "bật dịch vụ Friday" |

Các tệp này nằm ngay trong thư mục friday. Giao diện thiếu nút thì tải lại trang trước đã: Ctrl+Shift+R, Mac là Cmd+Shift+R.

## sao-luu|Sao lưu và chuyển máy|Máy hỏng mua lại được. Bộ não mất là mất.|2
### Chọn cách nào?

| | GitHub | Google Drive |
|---|---|---|
| Lưu gì | Tệp chữ: ghi chú, ký ức, trợ lý, kỹ năng | Mọi thứ, cả ảnh và video |
| Tự động | Có | Bạn tự chép |
| Dùng ở | Máy tính và VPS | Máy tính |
### [1.7] Sao lưu lên GitHub
1. Tạo kho GitHub ở chế độ **Private**. Bắt buộc, vì đây là dữ liệu riêng của bạn.
2. Tạo token **fine-grained**, chỉ chọn kho đó, quyền **Contents: Read and write**.
3. Trong Friday: **Bộ não → Tự học → Đồng bộ brain với GitHub**, dán link kho và token.
4. Bấm **Kiểm tra kết nối**, **Đồng bộ ngay**, rồi bật **Tự động**.
### [0.19] Sao lưu lên Google Drive được không?
Được. Chép thư mục `brains` trong thư mục friday lên Drive.
### [2.19] Đồng bộ bộ não giữa hai máy
::: vaora
vao|Máy tính của bạn
giua|Kho GitHub|Cùng một kho, hai chiều
ra|VPS hoặc máy thứ hai
:::
Bật sao lưu GitHub ở cả hai máy, trỏ về cùng một kho.
### [1.8] Chuyển sang máy mới hoặc VPS mới
::: flow
**Cài Friday**|Ở máy mới.
**Lấy bộ não**|Dán kho và token cũ rồi đồng bộ, hoặc chép thư mục brains.
**Đăng nhập AI**|Ở trang Models.
:::

## tuy-chinh|Đổi tên, logo và cấu hình|Đặt thương hiệu của bạn lên Friday.|1
### [4.5] Đổi tên và logo thế nào?

| Đổi | Ở đâu |
|---|---|
| Tên hiển thị | Tài khoản → Workspace |
| Logo | Cài đặt → Chung → Ảnh đại diện. Ảnh vuông, dưới 5 MB |
| Tên miền | [Tên miền và HTTPS](#/ten-mien) |
### [4.6] Tệp .env là gì, sửa ở đâu?
Là tệp cấu hình trong thư mục friday: cổng chạy, ai được vào, dữ liệu nằm đâu. **Máy cá nhân gần như không cần đụng tới.**
::: flow
**Chép tệp**|Chép `env.example`, đổi tên thành `.env`.
**Sửa**|Bỏ dấu # ở dòng muốn bật, điền giá trị.
**Khởi động lại**|Tắt Friday rồi bật lại.
:::
