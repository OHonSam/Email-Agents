# Email-Agents

Lấy Gmail App Password tại https://myaccount.google.com/?utm_source=chrome-profile-chooser&pli=1 -> Search "App Passwords" -> Tạo project -> Copy password vào file .env với biến tên là GMAIL_APP_PASSWORD

Lấy Gemini API Key tại https://ai.google.dev/gemini -> Tạo project -> Copy API key vào file .env với biến tên là GEMINI_API_KEY

Đổi tên file .env.example thành .env và điền các thông tin cần thiết như GMAIL_APP_PASSWORD, GEMINI_API_KEY, v.v.

Cài đặt thư viện cần thiết: pip install -r requirements.txt

Chạy ứng dụng: python main.py