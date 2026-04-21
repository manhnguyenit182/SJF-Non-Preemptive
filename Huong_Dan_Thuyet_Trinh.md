# Hướng Dẫn Thuyết Trình: Thuật Toán Định Thời CPU

Tài liệu này được thiết kế để giúp bạn thuyết trình một cách lưu loát và dễ hiểu về file `algorithms.py`. File này là cốt lõi của chương trình, đảm nhận việc tính toán hai thuật toán định thời CPU cơ bản: **FCFS (First Come First Served)** và **SJF Non-Preemptive (Shortest Job First - Độc quyền)**.

---

## Phần 1: Giới thiệu tổng quan (Nói phần này đầu tiên)

**🗣 Lời thoại gợi ý:**
> "Chào cô/thầy và các bạn. Hôm nay nhóm em xin trình bày về module thiết yếu của hệ thống: `algorithms.py`. Đây là nơi chứa logic của các thuật toán định thời CPU. Nhiệm vụ chính của file này là nhận vào một danh sách các tiến trình (Processes) kèm theo thời gian xuất hiện (Arrival Time) và thời gian thực thi (Burst Time), sau đó máy tính sẽ tính toán để đưa ra thứ tự chạy, thời gian chờ, thời gian hoàn thành, và cuối cùng là trả về khung biểu đồ chuẩn xác (Gantt Chart)."

---

## Phần 2: Giải thích các cấu trúc dữ liệu (`Process` & `ScheduleResult`)

Trước khi đi vào thuật toán, chúng ta cần định nghĩa "Tiến trình" là gì và "Kết quả" trả ra theo chuẩn form trúc nào. Ở đây hệ thống sử dụng `@dataclass` của Python để tạo ra code sạch, dễ quản lý hơn.

### 1. Class `Process` (Dòng 10 - 34)
**🗣 Giải thích trước lớp:**
"Để đại diện cho một tiến trình, bọn em định nghĩa class `Process`. Class này chứa:
- **Đầu vào cơ bản:** `pid` (Tên tiến trình), `arrival_time` (Thời gian đến), `burst_time` (Thời gian cần để xử lý xong).
- **Kết quả tính toán (ban đầu được gán -1 để chờ xử lý):** `start_time` (Thời điểm bắt đầu), `completion_time` (Thời điểm hoàn thành), `turnaround_time` (Thời gian lưu lại hệ thống - TAT), `waiting_time` (Thời gian chờ - WT) và `response_time` (Thời gian phản hồi).

Điểm thông minh ở chỗ, class này có một hàm là `compute_metrics()`. Thay vì phải tính rải rác trong từng thuật toán, mỗi khi quá trình chạy xong (tức là đã tìm ra được `start_time` và `completion_time`), hệ thống chỉ gọi duy nhất hàm này, nó sẽ tự động dùng công thức chuẩn hóa của Hệ điều hành để tự nội suy các thông số như TAT, WT và RT."

### 2. Class `ScheduleResult` (Dòng 37 - 77)
**🗣 Giải thích trước lớp:**
"Sau khi chạy thuật toán xong, kết quả trả về sẽ được gom hết vào trong một đối tượng chung gọi là `ScheduleResult`. Class này hỗ trợ lưu trữ danh sách các tiến trình đã xử lý xong và trình tự của biểu đồ Gantt. 
Đặc biệt, nó còn tích hợp sẵn các thuộc tính Property tính toán động, giúp phần mềm sẵn sàng xuất ra Trung bình thời gian chờ (`avg_waiting_time`), Hiệu suất CPU (`cpu_utilization`) hay Lưu lượng (`throughput`) để đẩy dữ liệu hiển thị trực tiếp lên giao diện."

---

## Phần 3: Thuật toán FCFS - Đến trước Phục vụ trước (Dòng 79 - 110)

Thuật toán `run_fcfs` (First-Come, First-Served) được thiết kế tuần tự như cách chúng ta xếp hàng mua đồ: tiến trình nào tới trước thì được CPU ưu tiên xử lý hoàn toàn cho đến hết.

**💡 Giải thích chi tiết luồng xử lý (code logic):**
1. **Sắp xếp tiến trình:** `procs.sort(key=lambda p: (p.arrival_time, p.pid))`
   - **🗣 Lời thoại:** "Đầu tiên, hệ thống sẽ nhân bản (clone) danh sách các tiến trình gốc ra để đảm bảo dữ liệu đầu vào không bị thay đổi ngầm. Tiếp đó, danh sách này được sắp xếp ưu tiên theo `arrival_time` (Thời gian đến). Nếu 2 tiến trình đến cùng một lúc, tụi em bổ sung luật phá vỡ hòa (tie-breaking) bằng cách ưu tiên theo thứ tự tên thẻ `pid` (ví dụ P1 sẽ được chạy trước P2)."
   
2. **Xử lý thời gian trống (Tình trạng CPU Idle):**
   - **🗣 Lời thoại:** "Trong vòng lặp xử lý từng tiến trình, có thể xảy ra trường hợp khoảng tgian CPU đang rảnh nhưng phải một lúc sau mới có tiến trình xuất hiện (`current_time < p.arrival_time`). Tại khoảnh khắc đó, code sẽ đẩy vào Gantt một trạng thái gọi là `IDLE` đánh dấu CPU bỏ trống chờ việc và đẩy thời gian hiện tại (`current_time`) đuổi kịp ngưỡng tgian của tiến trình kế tiếp."
   
3. **Tính toán tiến trình hiện tại:** 
   - **🗣 Lời thoại:** "Khi CPU nhận được tiến trình, nó bắt đầu chạy không ngừng nghỉ. Thời gian bắt đầu sẽ gán bằng `current_time`. Điểm kết thúc hiển nhiên bằng thời gian xuất phát cộng cho `burst_time` của chính nó. Cuối cùng thuật toán gọi ngầm biến cập nhật biểu đồ và nạp các con số chuẩn bị xong vào mảng danh sách."

---

## Phần 4: Thuật toán SJF - Shortest Job First / Không Đặc quyền (Dòng 113 - 156)

Đây là thuật toán phức tạp hơn và là trọng tâm hay bị hỏi trong lúc phản biện. SJF phiên bản **Non- Preemptive** (Không độc quyền/Không trưng dụng) có nguyên tắc: Chọn công việc NGẮN NHẤT, và đã chọn rồi là chạy một mạch cho tới khi tự nguyện nhả CPU.

**💡 Giải thích chi tiết luồng xử lý (code logic):**

1. **Khởi tạo và Quản lý danh sách Hàng Đợi (Ready Queue):**
   - **🗣 Lời thoại:** "Khác với FCFS chỉ cần sort một lần rồi chạy sạch bách từ trên xuống, SJF bắt buộc tại thời điểm CPU trống, hệ điều hành phải dò xét xem trong hàng đợi hiện tại đang có SẴN những tiến trình nào rồi để cân nhắc. Nhóm em dùng mảng `remaining` để theo dõi các tiến trình chưa được giải quyết."
   
2. **Quét tìm những tiến trình "Đã sãn sàng":** 
   - Code: `ready = [p for p in remaining if p.arrival_time <= current_time]`
   - **🗣 Lời thoại:** "Trong vòng lặp xử lý chung, hệ thống quét lọc (filter) ngay những tiến trình đang có thời gian đến trùng hoặc đi chậm hơn dòng thời gian hiện tại (`current_time`). Nếu quá khứ chưa có bất cứ tiến trình nào, CPU lại sinh ra chu kỳ `IDLE` tự động "time-skip" bay tới mốc tgian mới lúc tiến trình đầu tiên lác đác bắt đầu xuất hiện."

3. **Thuật toán cốt lõi: CHỌN TIẾN TRÌNH NGẮN NHẤT:**
   - Code: `chosen = min(ready, key=lambda p: (p.burst_time, p.arrival_time, p.pid))`
   - **🗣 Lời thoại:** "Đây là linh hồn của đoạn mã SJF. Từ danh sách những ứng viên `ready` vừa lọc ra, em dùng hàm tìm kiếm phần tử nhỏ nhất dựa trên các cờ bắt ưu tiên như sau:
      - **Ưu tiên Tối Thượng:** Tiến trình nào có `burst_time` nhỏ nhất -> Lụm lấy liền.
      - **Ưu tiên số 2 (Đến sớm hơn):** Nếu chẳng may 2 tiến trình có độ dài bằng nhau kẹt, thì xét anh nào có `arrival_time` rớt xuống hàng đợi sớm hơn thì chạy.
      - **Ưu tiên số 3 (Nếu hai phía đều y chang nhau thông số):** Chạy tiến trình xuất hiện tên `pid` bé hơn theo chuỗi ký tự. (ví dụ P1 chạy trước P3).
   
4. **Cập nhật và Tiếp tục quy trình vòng:**
   - **🗣 Lời thoại:** "Ngay sau khi tóm được công việc ưu tú nhất `chosen`, hệ thống bắt đầu chạy đoạn code tính toán cho nó tương tự FCFS và loại nó khỏi danh sách `remaining` (tức là đã chấm dứt việc xử lý tiến trình đó). Tiến trình cứ như vậy tiếp tục lặp vòng xoay để bốc trọn và hoàn thiện danh sách, đảm bảo không bỏ sót bất kỳ tiến trình nào."

---

## ⛔ Tổng hợp những câu hỏi Gài Bẫy (Q&A Phản biện)

> [!CAUTION]
> Dưới đây là các câu hỏi mà giảng viên có thể dùng để kiểm tra việc bạn có thực sự tự "code" hoặc hiểu logic hay không. Đọc thật kĩ nhé!

**❓ Câu hỏi 1:** Tại sao lại cần hàm vòng lặp clone dữ liệu `[p.clone() for p in processes]` ngay từ đầu mỗi thuật toán thay vì sắp xếp trực tiếp?
**👉 Trả lời:** Dạ thưa thầy cô, mục đích của việc này là để triệt tiêu hiệu ứng phụ tham chiếu (Side Effect) của Python. Nếu em không sinh bản sao chép mà dùng tính năng tính toán trực tiếp lên dữ liệu đầu vào (mutate) thì sau khi chạy FCFS xong, dữ liệu gốc ban đầu sẽ bị biến đổi. Lỡ người dùng muốn lấy dữ liệu đó chạy tiếp SJF trên giao diện thì thuật toán SJF sẽ bị lỗi do tham số start/completion time của quá trình trước đã bị ghi đè.

**❓ Câu hỏi 2:** "Non-Preemptive" (Không độc quyền/Trưng dụng) bị ảnh hưởng sâu tới thuật toán SJF của em chỗ nào?
**👉 Trả lời:** Dạ bản chất Non-Preemptive là khi tiến trình được `chosen` (chọn) để nắm CPU, vòng lặp xử lý cho phép bước thẳng thời gian tới khi xong `current_time = current_time + chosen.burst_time`. Tiến trình chiếm hữu trọn 100% tài nguyên CPU cho tới khi hoàn tất, không mảy may quan tâm trong suốt quá trình chạy có tiến trình ưu tiên nào ngắn hơn vừa đến xen ngang hay không. (Cấu trúc SJF Preemptive sẽ phải soi và ngắt chạy qua mỗi 1 đơn vị thời gian ms, rất phức tạp hơn ạ).

**❓ Câu hỏi 3:** Tại sao em không dùng Vòng lặp For giống thằng thuật toán FCFS mà SJF lại khăng khăng dùng While `while remaining:`?
**👉 Trả lời:** Vì trật tự của phần tử SJF sẽ bị thay đổi ngẫu nhiên theo điều kiện môi trường CPU (Phụ thuộc vào ai có Burst Time lùn nhất trong hàng đợi hiện tại), ta không thể báo trước chính xác hay chạy tuần tự 1-to-1 trên danh sách tĩnh ban đầu được. Vậy nên bắt buộc phải dùng vòng lặp loại trừ (tiến hành xong một mục tiêu thì xóa nó đi, cứ quét miết vòng quanh tập hợp dư cho tới khi mảng trống `remaining` cạn kiệt thì ngừng).

---
**Chúc bạn có một phần thuyết trình tự tin và đạt điểm tối đa! Cứ mở trực tiếp file này ngay trên công cụ lập trình, đọc tới đâu dõng dạc thuyết trình tới đó.**
