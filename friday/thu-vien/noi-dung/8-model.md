# Model AI và chi phí|Chọn AI đứng phía sau, và dùng cho đỡ tốn

## doi-model|Chọn và đổi model AI|Đổi AI lúc nào cũng được. Tài liệu và trí nhớ giữ nguyên.|4
### [2.6] Đổi model thế nào?
1. Vào **Hệ thống → Models**.
2. Nối thêm hãng AI bạn có. Mỗi hãng là một thẻ.
3. Xếp **thứ tự dùng**: thẻ trên cùng là model chính, các thẻ dưới là dự phòng khi thẻ trên hết lượt.

Đổi giữa cuộc trò chuyện vẫn liền mạch. Bạn cũng chọn được một **model rẻ hơn cho việc nền**: nhắc hẹn, việc lặp, tự học.

| Dùng gói thuê bao sẵn có | Dùng khóa API |
|---|---|
| Claude Code, ChatGPT (Codex), Grok Build, Antigravity | OpenRouter, Anthropic, OpenAI, Gemini, Groq, DeepSeek, Ollama Cloud |
@video feFpISB1X-0|Bài 04: Chọn và đổi model
### [2.20] Nối Muse của Meta được không?
Được. Ở trang Models, chọn **OpenAI Compatible**, điền địa chỉ `https://api.meta.ai/v1` và khóa API lấy ở dev.meta.ai, rồi chọn model Muse.
### [2.7] Thêm nhiều tài khoản để dùng luân phiên được không?
Về kỹ thuật thì được: thẻ ChatGPT, Grok Build và Claude Code ở trang Models nhận nhiều tài khoản. Cách khác là gom qua ứng dụng như 9router hoặc OmniRoute, rồi nối vào mục OpenAI Compatible.
> RỦI RO: Luân phiên tài khoản thuê bao có thể khiến hãng khóa tài khoản, và đã có người dùng Javis bị khóa. Cần dùng nhiều thì khóa API là đường an toàn hơn.
@doc 10-models-va-engine.md|Models và engine
@doc 37-muse.md|Muse

## muc-dung|Xem mức dùng và tiết kiệm token|Biết chỗ nào đang tốn, và ba cách để giảm.|3
### [2.16] Xem đã dùng bao nhiêu token ở đâu?
Token là đơn vị AI dùng để tính lượng chữ đọc và viết. Vào **Hệ thống → Cài đặt → Mức dùng** để xem theo ngày, theo hãng, và chỗ nào đang tốn nhiều.
### Ba cách tiết kiệm
1. **Dùng model nhỏ cho việc thường ngày**, ví dụ Haiku của Claude hoặc Luna của GPT. Việc khó mới dùng model mạnh. Đây là cách hiệu quả nhất.
2. **Chế độ tiết kiệm token** ở đầu trang Mức dùng có ba mức: Tắt, Tối ưu, Siêu tiết kiệm. Mặc định là Siêu tiết kiệm.
3. **Chọn model rẻ cho việc nền** ở trang Models.
> MẸO: Thấy Friday trả lời kém đi thì chuyển chế độ tiết kiệm về Tắt là trở lại như cũ.
@doc 23-muc-dung-token.md|Mức dùng token
