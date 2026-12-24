# HUNG AI OS v0.6.0-alpha — Advanced Performance Engine

Trợ lý AI offline-first, không cần API trả phí. Dựa trên bản Alpha 0.1; giữ API chat, ghi chú, lịch sử, nhắc việc và thêm hội thoại giọng nói từng câu. Chưa phải bản ISO chính thức.

## Thử ngay trên Windows (không xóa Windows)
1. Cài Python 3.12 x64 từ https://www.python.org/downloads/windows/ và Ollama từ https://ollama.com/download (khởi chạy Ollama).
2. Clone repo hoặc git pull. Bấm **SETUP-WINDOWS.cmd** để tạo môi trường riêng, tải Qwen 2.5 1.5B, Faster Whisper base và Piper tiếng Việt. Cần Internet lần đầu và vài GB ổ đĩa. Chọn Python 3.12 để tránh lỗi wheel trên 3.14.
3. Bấm **PREVIEW-WINDOWS.cmd**. Trình duyệt mở http://127.0.0.1:8765.
4. Bấm **VOICE-WINDOWS.cmd** trong cửa sổ khác. Đợi thông báo READY, nói “Hùng AI ơi, mấy giờ rồi?”. Sau câu trả lời có 20 giây để nói tiếp. Nói “dừng nghe” để quay về chế độ đánh thức. Ctrl+C dừng microphone.
5. Nếu âm thanh lỗi, chạy **AUDIO-DEVICES.cmd**, sửa input_device/output_device (số index) trong config.json. Có thể chỉnh voice_threshold (mặc định 0.015), stt_threads và followup_seconds. Không cần cài lại Windows.

Thử: “Ghi nhớ: tôi cần tưới cây”, “Bạn nhớ gì?”, “Nhắc tôi sau 1 phút uống nước”, “Hãy giải thích vì sao trời mưa”.
Lệnh vật lý chưa kết nối sẽ báo chưa thực hiện. Không thực thi shell do AI sinh ra.

## Debian 13 Minimal (amd64)
Trên máy Linux đã cài Debian 12/13: sudo bash install.sh. Sau đó sudo /opt/hung-ai/setup-model.sh và sudo /opt/hung-ai/setup-voice.sh. Kiểm tra hung-ai "Mấy giờ rồi?". Bật microphone khi đã sẵn sàng: sudo systemctl enable --now hung-ai-voice. Tắt: sudo systemctl disable --now hung-ai-voice. Xem log: journalctl -u hung-ai-voice -f. API chỉ bind localhost. Audio system service cần quyền ALSA và thiết bị tương thích; trên desktop có thể chạy voice trong phiên đăng nhập người dùng.

## Build ISO thử nghiệm
GitHub Actions > Build experimental live ISO > Run workflow, tải artifact khi thành công. Hoặc trên Debian 13 amd64 sudo bash iso/build.sh. Live ISO chỉ boot thử CLI, không có trình cài đặt ổ đĩa, chưa kèm mô hình AI. Không ghi USB chứa dữ liệu quan trọng. Chưa xác nhận boot thực tế.

## Dữ liệu và giới hạn
Preview lưu ở ~/.hung-ai-preview, Linux ở /var/lib/hung-ai. Không gửi hội thoại/audio lên cloud; tải model lần đầu qua Internet. Transcript lưu SQLite nếu save_history=true. Microphone chỉ bật khi chủ động chạy voice; xử lý âm thanh trong RAM. Không có từ đánh thức chuyên dụng: dùng Whisper và ngưỡng năng lượng, có thể nghe nhầm. Half-duplex, không thu trong lúc phát; phát theo câu từ stream, chưa hỗ trợ chen ngang bằng giọng nói, chưa đo độ trễ trên laptop. Ctrl+C dừng. Camera tùy chọn, chụp theo yêu cầu, không nhận dạng danh tính. Smart Home hỗ trợ demo và Home Assistant tùy chọn. Desktop chỉ hỗ trợ danh sách lệnh cố định trên Windows, mặc định tắt. Không hứa chất lượng ngang ChatGPT Voice.

## Kiểm thử
python -m unittest discover -s tests -v
CI chạy Python 3.12 trên Windows/Linux. Test mô phỏng LLM, không kiểm tra microphone thật. Không lưu model, venv hoặc DB vào Git. Tất cả chạy miễn phí ngoài điện và phần cứng.

## v0.3 — cấu hình i3-7130U / 8 GB
Giữ mặc định Qwen 1.5B; CPU-only, 2 luồng suy luận, 2048 context, tối đa 128 token/câu trả lời, giữ mô hình 5 phút. Không tự chạy 3B chỉ vì đủ RAM; CPU 2 nhân có thể chậm. Whisper base INT8, 2 luồng, ngưỡng im lặng 650 ms. Số đo STT xuất trong cửa sổ Voice. Đây là thiết lập ban đầu, chưa benchmark trên laptop.
- Nếu đã setup v0.2, đóng các cửa sổ đang chạy, git pull origin main, bấm START-WINDOWS.cmd. Nếu chưa setup, chạy SETUP-WINDOWS.cmd trước. Giữ nguyên DB tại ~/.hung-ai-preview.
- Dashboard hiển thị RAM khả dụng, luồng CPU, ổ đĩa trống, độ trễ token đầu và token/s đo từ Ollama. Thông số đo chỉ xuất hiện sau câu hỏi gửi LLM, không phải lệnh nội bộ.
- Tùy chọn DOWNLOAD-QUALITY-MODEL.cmd (3B) hoặc DOWNLOAD-LITE-MODEL.cmd (0.5B), sau đó chọn chế độ trên dashboard. Chuyển chế độ chỉ khi đã tải model và không có hội thoại đang chạy. Core giải phóng model trước, lưu chế độ trong SQLite. 3B có thể chậm rõ rệt. Không tự tải model.
- Bật desktop nếu muốn thử: đặt "desktop_actions": true trong config.json, khởi động lại Preview. Lệnh: "Mở máy tính", "Mở Notepad", "Mở Paint", "Mở File Explorer", "Mở YouTube", "Mở Google". Chỉ mở ứng dụng/URL cố định, không thực thi shell, không xóa file, không tắt máy. Phản hồi là đã gửi yêu cầu mở, không chứng minh cửa sổ đã hiển thị. Microphone có thể nghe nhầm; để tắt desktop khi không cần.
- "Kiểm tra RAM" là lệnh trực tiếp, không cần LLM.
- Debian cài mới dùng cùng profile, nhưng desktop action không hỗ trợ trên service. ISO vẫn là live thử nghiệm, chưa có GUI/installer.

## v0.4 — AI Vision (webcam, offline)
Sau khi git pull, đóng Hung AI cũ, chạy SETUP-VISION-WINDOWS.cmd một lần (Internet chỉ để tải OpenCV). Nếu chưa cài v0.3, chạy SETUP-WINDOWS.cmd trước. Sau đó START-WINDOWS.cmd. Trong dashboard, nhấn Cho phép camera và xác nhận, rồi nhấn Quan sát một lần hoặc nói "Hùng AI ơi, camera thấy gì?". Những lệnh trực tiếp khác: "Kiểm tra webcam", "Phòng có tối không?", "Bạn có thấy tôi không?". Camera mặc định tắt mỗi lần khởi động (trừ khi chủ động sửa vision_enabled trong config.json); quyền trên giao diện chỉ áp dụng phiên chạy hiện tại. Nút Tắt quyền camera ngăn yêu cầu chụp mới; Xóa ảnh hiển thị chỉ xóa ảnh khỏi UI.
Webcam mở theo yêu cầu, phân tích vùng giống khuôn mặt nhìn thẳng và độ sáng ảnh, rồi đóng. Không chạy LLM thị giác, không nhận diện danh tính, không xác định số người chính xác, không nhận diện vật thể, không đo lux/nhiệt độ. Không ghi ảnh ra đĩa, không gửi cloud; ảnh xem trước chỉ trả về trình duyệt nội bộ và không lưu trong DB. Có thể chỉnh camera_index 0..9 rồi khởi động lại nếu có nhiều camera. Camera bận thì báo lỗi; worker giới hạn 15 giây, chỉ 1 tác vụ đồng thời, OpenCV 1 luồng và ảnh phân tích tối đa 480px ngang. Không cam kết độ trễ trên i3-7130U trước khi thử. Nếu camera không mở, kiểm tra Windows Privacy & security > Camera > Let desktop apps access your camera và đóng ứng dụng dùng webcam.
Debian: chạy lại sudo bash install.sh để cập nhật, sau đó sudo /opt/hung-ai/setup-vision.sh; yêu cầu webcam tương thích V4L2 và quyền video. Dashboard vẫn chỉ bind localhost; có thể dùng SSH port forwarding để truy cập từ máy quản trị tin cậy. Không bật camera service quay liên tục.
CI: kiểm thử logic, quyền mặc định, lỗi/timeout, API với worker mô phỏng và xử lý ảnh tổng hợp bằng OpenCV. Chưa kiểm tra webcam vật lý, giọng nói hoặc ISO boot.

## v0.5 — Hung Smart Home
Sau khi pull, đóng Core/Voice cũ rồi chạy START-WINDOWS.cmd. Không cần thư viện mới. Mặc định chế độ **demo**: nút bật/tắt đèn trần, đèn ngủ, quạt, điều hòa, đặt nhiệt độ 18–30°C. Cảm biến 28°C, 65% RH, độ ẩm đất 42% đều là dữ liệu mẫu, không phải số đo. Bơm chỉ đọc; không tự tưới hoặc kích relay. Trạng thái demo và nhật ký 30 lệnh trong RAM, reset khi khởi động. Lệnh giọng nói: "Bật đèn trần", "Tắt quạt", "Đặt điều hòa 25 độ", "Nhiệt độ phòng bao nhiêu?", "Độ ẩm đất", "Kiểm tra tưới cây". Không cần LLM. Chỉ hỗ trợ từng lệnh trong danh sách, không tự suy diễn nhiều hành động.

### Kết nối thật qua Home Assistant (tùy chọn)
Cần Home Assistant đang hoạt động trên máy trong LAN và thiết bị tương thích đã tích hợp. Có thể chạy HA trên máy khác để tiết kiệm RAM laptop. Sao lưu config.json, rồi thay riêng object smart_home bằng mẫu examples/home-assistant.json và sửa IP/entity ID theo hệ thống thật. Dùng URL IP IPv4 nội bộ; HTTPS chứng chỉ hợp lệ được khuyến nghị, HTTP gửi token không mã hóa trên LAN nên chỉ dùng mạng riêng đáng tin cậy. Không mở port ra Internet. Token tạo từ hồ sơ tài khoản Home Assistant (long-lived access token); lưu ngoài Git vào file .hung-ai-ha-token ở thư mục home của tài khoản chạy Core (Windows: %USERPROFILE%; Debian service: /var/lib/hung-ai) hoặc biến HUNG_HA_TOKEN. Debian đặt quyền 0600, chủ sở hữu hungai. Không dán token vào config hoặc commit. Không in token trong API. Có thể đặt HUNG_HA_TOKEN_FILE để chọn đường dẫn khác.
Khởi động lại Core, bấm Đọc trạng thái. Trạng thái thật chỉ cập nhật khi đọc hoặc gửi lệnh, không tự polling HA liên tục. Thiết bị chưa ánh xạ hoặc offline hiện chưa rõ/mất kết nối. Để điều khiển thật, nhấn Cho phép điều khiển thật và xác nhận; quyền hết hạn sau 5 phút hoặc khi restart, có nút khóa ngay. Trong thời gian mở quyền, nút bấm và lệnh giọng nói cố định có thể điều khiển thiết bị; giọng nói có thể nghe nhầm, không để mở khi không cần. Hệ thống đọc lại entity sau lệnh; chỉ xác nhận trạng thái HA báo, không chứng minh relay vật lý đã chuyển. Không hỗ trợ điều khiển bơm, khóa cửa, thiết bị nguy hiểm, lịch tự động hoặc chạy lệnh shell. Điều hòa đặt nhiệt độ ở chế độ cool, yêu cầu tích hợp hỗ trợ và hệ đơn vị Home Assistant là °C; nếu không xác nhận được hệ đơn vị, không gửi lệnh đặt nhiệt độ.
Arduino/ESP32: v0.5 kết nối gián tiếp qua entity Home Assistant (ESPHome/MQTT). Có mẫu examples/esphome-room-sensors.yaml cho ESP32 dev board + DHT22 riêng, cần điều chỉnh board/pin và khai báo secrets trong ESPHome. Không nạp mẫu này lên Arduino UNO đang tưới cây. Arduino UNO hiện tại cần biết giao thức serial/firmware thực tế để viết bridge; chưa tích hợp USB trực tiếp. Không đấu điện lưới vào Arduino/ESP32; dùng thiết bị thương mại phù hợp và thợ điện.
Debian: chạy lại sudo bash install.sh; cấu hình tại /etc/hung-ai/config.json (installer giữ config cũ). Không cần cài HA trên laptop nếu đã có HA trong LAN. ISO v0.5 vẫn live CLI thử nghiệm, chưa có installer. CI kiểm tra demo, khóa, API, giới hạn lệnh và HA giả lập; chưa kiểm thử thiết bị thật.

## v0.6 — tối ưu i3-7130U / RAM 8 GB
Đóng Core/Voice, git pull origin main, START-WINDOWS.cmd. Không cần thư viện mới. Giữ Qwen 1.5B, 2 luồng CPU và DB. Dashboard đo CPU toàn hệ thống, RAM khả dụng, uptime, trạng thái nạp mô hình theo /api/ps. CPU lấy hai mẫu cách nhau >=1 giây. Ẩn tab dừng polling. Cache model tối đa 5 giây.
- Nạp trước AI và Giải phóng AI: thủ công, xác nhận bằng /api/ps, không xóa model trên đĩa. Keep-alive theo profile.
- Guard RAM: từ chối suy luận nếu RAM khả dụng dưới 768 MB hoặc model chưa nạp và dưới 1100/1800/3000 MB theo Lite/Balanced/Quality. Nếu chạy được nhưng dưới 1800 MB, giảm context tối đa 1536 và output tối đa 80 token. Ngưỡng ước lượng, không bảo đảm tránh OOM. Không tự chuyển model, không đóng ứng dụng. adaptive_performance=false chỉ tắt giảm context/output, vẫn giữ guard.
- Một tác vụ LLM cùng lúc; yêu cầu khác nhận phản hồi bận; lệnh nội bộ vẫn hoạt động. Đóng stream giải phóng khóa.
- Voice: cần 3 block vượt ngưỡng liên tục (~90 ms) để giảm kích hoạt nhiễu ngắn. Hàng đợi tối đa 3 câu, luồng phát riêng để đọc stream đồng thời. Log STT, FIRST SPEECH QUEUED (lúc bắt đầu xử lý câu phát đầu, không phải lúc nghe âm thanh), tổng phản hồi kể cả phát. Vẫn half-duplex, không chen ngang bằng giọng nói. Có thể cạnh tranh CPU trên máy 2 nhân.
- Debian tiếp tục dùng systemd restart khi lỗi. Chưa có watchdog Windows tự restart, đo nhiệt độ/điện năng. Chưa benchmark laptop thật, chưa xác minh ISO boot. CI kiểm thử guard, khóa, nạp/giải phóng có xác nhận, CPU math, phát câu theo thứ tự và lỗi loa.
