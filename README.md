# Email Auto Responder

Pipeline gồm **3 agent CrewAI** dùng **Qwen2.5-7B qua Ollama** để lọc email, đọc toàn bộ hội thoại, quyết định cần trả lời và tạo bản nháp Gmail.

Ứng dụng tạo **draft để người dùng kiểm tra**, không gửi email tự động. Tên dự án “Auto Responder” mô tả quy trình hỗ trợ trả lời email.

## Luồng xử lý

```text
Gmail inbox (1 ngày gần nhất)
  → Gom theo thread, bỏ email đã kiểm tra và email của chính mình
  → Agent 1: phân loại email do người viết / email tự động
  → Lấy toàn bộ thread và giải mã nội dung
  → Agent 2: quyết định hội thoại còn cần trả lời hay không
  → Agent 3: soạn phản hồi và tạo Gmail draft
```

- Dùng CrewAI Flow để điều phối, Crew xử lý tuần tự theo từng bước.
- Agent 1 và Agent 2 trả kết quả có cấu trúc qua Pydantic.
- Đọc MIME, ưu tiên plain text, xử lý HTML khi cần và giải mã header email.
- Prompt yêu cầu chỉ dùng thông tin trong thread, không tự đặt lịch, hứa hẹn hoặc khẳng định việc chưa thực hiện.
- Model cấu hình ở `src/email_auto_responder/crews/email_filter_crew/email_filter_crew.py`: `ollama/qwen2.5:7b`, endpoint `http://localhost:11434`, temperature 0.

## Kết quả đánh giá đã lưu

`eval/dataset_summary.json` lưu kết quả của **200 mẫu**: 100 cần trả lời và 100 không cần trả lời; batch size 10, seed 42.

| Chỉ số quyết định cần trả lời | Kết quả |
| --- | ---: |
| Accuracy | **95,50%** |
| Precision | **94,17%** |
| Recall | **97,00%** |
| F1 | **95,57%** |
| TP / FN / FP / TN | 97 / 3 / 6 / 94 |
| Lỗi ghi nhận trong lượt đánh giá | 0 |

Các số liệu được tính trên quyết định `should_reply` của hai bước lọc và quyết định, **không phải đánh giá chất lượng bản nháp** hoặc kết quả tự động gửi email. Đây là kết quả của lượt chạy đã lưu, không chứng minh khả năng tổng quát trên mọi hộp thư. Khi chuẩn bị repository, đã đối chiếu lại các chỉ số từ file kết quả cục bộ; không gọi lại Gmail/Ollama để chạy lại toàn bộ pipeline.

Dataset gốc và kết quả từng email không được công bố trong repository. Có mã đánh giá và chỉ số tổng hợp; để tái chạy cần tự chuẩn bị dataset có schema tương ứng.

## Yêu cầu và cài đặt

- Python **3.12 hoặc 3.13**. Code dùng `itertools.batched`, nên cần Python 3.12 trở lên dù metadata cũ cho phép từ 3.10.
- Ollama đang chạy, có model `qwen2.5:7b`.
- Tài khoản Gmail và OAuth client cho Gmail API do người dùng tự cấu hình.

Chạy từ thư mục gốc dự án:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
cp .env.example .env
ollama pull qwen2.5:7b
```

Sửa `.env` bằng địa chỉ Gmail của bạn:

```dotenv
MY_EMAIL=you@example.com
```

Model có thể được tải trước; nếu Ollama chưa chạy, khởi động bằng `ollama serve` trong Terminal riêng. Có thể dùng Python 3.12 thay cho 3.13 trong lệnh tạo môi trường.

## Cấu hình Gmail và chạy

1. Tạo hoặc chọn project Google Cloud và bật Gmail API.
2. Cấu hình OAuth consent và OAuth client loại Desktop cho tài khoản sẽ sử dụng.
3. Đặt file OAuth tải xuống ở thư mục gốc với tên `credentials.json`.
4. Khi thư viện yêu cầu xác thực ở lần đầu, đăng nhập tài khoản Gmail của bạn để tạo `token.json`.
5. Từ thư mục gốc, trong môi trường đã cài dependency:

```bash
email-auto-responder
# Hoặc:
python -m email_auto_responder.main
```

Mỗi lần gọi thực hiện một lượt kiểm tra inbox gần nhất; code hiện tại không có vòng lặp định kỳ. Trạng thái email đã kiểm tra nằm trong bộ nhớ của Flow, chưa lưu lâu dài giữa các lần khởi động. Luồng thực có thể tạo draft trong Gmail.

`credentials.json`, token, `.env`, dữ liệu email và log được Git bỏ qua. Chúng cần tồn tại cục bộ khi chạy, không nằm trong mã nguồn công bố.

## Chạy đánh giá trên dataset cục bộ

Tự đặt dataset ở `data/dataset.csv`. Các cột loader/validator sử dụng:

```text
id, category, sender, subject, body, should_reply, reply_type, difficulty, thread_messages
```

`should_reply` là 0 hoặc 1. `thread_messages` là chuỗi JSON biểu diễn danh sách message trong thread. `reply_type` và `difficulty` dùng cho kiểm tra/phân tích dataset; tham khảo `eval/check_dataset.py` và `eval/eval_dataset.py` để xem định dạng chi tiết.

```bash
python eval/check_dataset.py
python eval/eval_dataset.py --batch-size 10 --seed 42 --overwrite
```

Lệnh đánh giá gọi Ollama thật cho bước lọc và quyết định; không chạy bước tạo Gmail draft. Cờ `--overwrite` cho phép ghi lại file kết quả mặc định và summary. Có thể chọn đường dẫn khác bằng `--dataset`, `--output`, `--summary` và giới hạn số mẫu bằng `--limit`.

## Cấu trúc

```text
.
├── src/email_auto_responder/
│   ├── main.py                 # CrewAI Flow
│   ├── types.py                # Schema Pydantic
│   ├── crews/email_filter_crew/
│   │   ├── email_filter_crew.py
│   │   └── config/             # Agent/task prompts
│   ├── tools/                  # Đọc thread, tạo Gmail draft
│   └── utils/emails.py          # Truy vấn inbox, định dạng đầu vào
├── eval/
│   ├── eval_dataset.py
│   ├── evaluator.py
│   ├── check_dataset.py
│   └── dataset_summary.json    # Chỉ số tổng hợp, không chứa email
├── email_reader.py             # Script thử đọc email
├── email_filter.py             # Bộ lọc rule-based thử nghiệm
├── .env.example
├── .gitignore
├── pyproject.toml
└── uv.lock
```

Hai script `email_reader.py` và `email_filter.py` là công cụ thử nghiệm riêng; pipeline chính chạy qua entry point `email-auto-responder`. Các tool đọc email có thể in nội dung hộp thư ra Terminal, nên log được giữ cục bộ.

## Phạm vi hiện tại

- Chưa có lưu trạng thái bền vững, lịch chạy định kỳ hoặc đảm bảo tránh draft trùng giữa nhiều lần khởi động.
- Các yêu cầu trong prompt là hướng dẫn cho model, không phải bảo đảm loại bỏ mọi lỗi tạo nội dung.
- Công cụ tạo draft nhận recipient, subject và message; hiện chưa truyền Gmail `threadId` khi tạo draft.
- Thông tin model trong repo là cấu hình hiện tại; file summary chưa ghi lại version model, prompt và dependency của lượt đo.

**Tech stack:** Python, CrewAI, Ollama, Qwen2.5-7B, Gmail API, LangChain Community, Pydantic.
