# Email-Agents

Lấy Gmail App Password tại https://myaccount.google.com/?utm_source=chrome-profile-chooser&pli=1 -> Search "App Passwords" -> Tạo project -> Copy password vào file .env với biến tên là GMAIL_APP_PASSWORD

Lấy Gemini API Key tại https://ai.google.dev/gemini -> Tạo project -> Copy API key vào file .env với biến tên là GEMINI_API_KEY

Vào Google Cloud Console. tạo project -> Enabled APIs & services -> Search "Sheets API" -> Enable -> Manage -> Create Credentials -> Service Account -> Tạo service account -> Credentials -> Click vào service account vừa tạo -> Keys -> Add Key -> Create new key -> JSON -> Download file với tên là sheet_credentials.json -> Lưu file này vào thư mục gốc (root dir) của project

Đổi tên file .env.example thành .env và điền các thông tin cần thiết như GMAIL_APP_PASSWORD, GEMINI_API_KEY, v.v.

Github -> Settings -> Secrets and variables -> Actions -> Add repository secret -> Điền tên biến và giá trị tương ứng (GMAIL_APP_PASSWORD, GEMINI_API_KEY, GOOGLE_SHEET_CREDENTIALS_JSON)

Cài đặt thư viện cần thiết: pip install -r requirements.txt

Chạy ứng dụng: python main.py