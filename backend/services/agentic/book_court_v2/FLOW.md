## Book Court Agent Flow

[Link](https://mermaid.live/edit#pako:eNqNlltrG0cUx7_KYSCVBLJrXWxdHmqCVeLSxoFEhLaWEevRWDtod1bdnXWtGj_noQ-NKaWUErAigklb4VAHClpKHtb4e-w36Zkdab26JI0epN25nP85v_nPjE4JdTqM1MmR5XxPTcOV0Gy0BODnSfP-42Z2P_45yMHa2mfgMsr4MWtz0fflfovMvbdaosmjybs-CDOajAVILuLHKwF2FPzOgUbBpQE9MxxSs0UOtIz-nosUa3WYZFS2Dx2nx0UXO44c1zYkdwQKv79TZeGGY2rCiR9NXkn4QkgmZB72uuHFIA8PeBS8gEPMSsLNeTS59PPQNLGNg3X7JgpGoruQ2vu14jy51-4Y0mhTx-5bOPS0RRpRcAUWCj3zUSMcKaHgEqh5-8bYxgSzTw2Ld-IQuRY5S4vduwdPw79FF6xo8k8fCnX4OgrGYIX_gjQVXR9_w7c4AOnqKYsJYFbQIs3l0STO1_B6bZt73qwWpLnYpBhGk6EDNHzpA8L5icMg_MPHBUReCC_4BTwfQalSGnXI3Bcm2H4UnAtV5JDjek9eDaCrWG9ncgnQRaE4IY-JTttlXt8RHsNs5t5R4gEC4NBHI42ESuZnNJLprLYR4rt5zrFa7cOYgIb_cdRuniertQSOmoz22saxwS3jkFtcDjDZ5cbYgP4AjhGBwGUMfkQvSlfBwWhR8Cc0UPfQwNrmc18ONfMXdXxXznos5bAn4Uuh8SqDXaMmRdckMr049-0Pe6uY8lbP5Ih28k6Ch5ETQgvCmtHu3TgN5ojjghmWZK5ATx8zD7kstSksJu7IsQTphEPMNfzLRl200bQQS9VE1cmBY00Hc6Qg1KbVS53QWgodJ9F3nb7jscU8VjVrT404YOFaWh9PVnhhq0c0GB5bwThRXBVk2boLqOfY0vA6JgY46Zu7nURR5lx-GPeOWtgUbZd95zNP4mBxxO9OxFXNqlCuziKl8yuabzK0IbvrWJ0cfIKdu_HO1htpuot1RjpXodirhtfbmYTFKp3_ZfFlLAFmeIGrPbeTZXzOSNVjwnHKndj9G3YrHwy5DjSnAGvrCGcaGH0_Gam99oKnbh0Etr54aS0ktofz76q-Ob9FY2abOhuq9lBu5fWUktZSSO9RD5idgU8hsxNHy0zl0TyUed7s_tCeTLfgQmCsa0NDp2Y4RnGpsFPIfuXQnl6sHdwZ06tVws7jh2l3psPdLYbnU9UxO1Knr8mJmrqeT7CU5NZOVZ9opAPEAp_vNbL7-HWQW00U078c4PY1MMjHEkTubzlCxJbwdUxyV0WZgaSGoMxqqz8q6uDVb1M7aqdPRuqeCK8RQszy5tyYni5X2vxJPalYs3JInnRd3iF16fosT2yG5lav5FRNaRFpMhuP7Do-dgy31yItcYZz-ob41nHs2TTX8bsmqR8Zlodvfh_vGNbgRtc17KTVRZjM3XF8IUm9UK2U4iikfkpOSL1YWq8Wa4WtarlW3SzVquVKngywubpe2NwobpULG7ViqbJRKZ_lyQ-xcGG9WClu1UqV0katVi2UN8t5wjpcOu5D_dcu_od39h8o3Of4)

```mermaid
flowchart TD
    START([START]) --> receive_input["receive_input\nTiếp nhận tin nhắn mới của khách"]

    receive_input --> detect_booking_information["detect_booking_information\nTrích xuất Intent, Ngày, Giờ bắt đầu, Thời lượng"]

    detect_booking_information --> is_data_complete{"Dữ liệu đã đủ chưa?\n(Validation)"}

    %% Vòng lặp 1: Xử lý thiếu thông tin
    is_data_complete -- "Thiếu thông tin" --> ask_missing_info["ask_missing_info\nTạo câu hỏi yêu cầu bổ sung\n(VD: 'Anh muốn chơi mấy giờ?')"]
    ask_missing_info --> send_response["send_response\nGửi phản hồi cho khách"]

    %% Đi tiếp nếu đủ thông tin
    is_data_complete -- "Đã đủ thông tin" --> check_availability["check_availability\nTruy vấn lịch trống từ Database"]

    check_availability --> is_court_available{"Sân giờ đó\ncòn trống không?"}

    %% Vòng lặp 2: Xử lý khi hết sân
    is_court_available -- "Hết sân" --> find_alternatives["find_alternatives\nThuật toán tìm khung giờ lân cận\nhoặc ngày khác"]
    find_alternatives --> propose_alternatives["propose_alternatives\nGợi ý giờ mới làm mồi nhử"]
    propose_alternatives --> send_response

    %% Xử lý khi có sân -> Yêu cầu chốt
    is_court_available -- "Còn sân" --> request_confirmation["request_confirmation\nGiữ chỗ tạm (Hold) &\nHỏi khách: 'Anh chốt sân này chứ?'"]
    request_confirmation --> send_response

    %% Khách hàng phản hồi tạo thành vòng lặp hội thoại
    send_response -. "Khách trả lời tin nhắn" .-> receive_input

    %% Nhánh chốt đơn (Thành công)
    receive_input -. "Khách nhắn: 'Ok em' / 'Chốt'" .-> process_booking["process_booking\nKhóa sân chính thức (Lock) &\nCập nhật CRM"]
    process_booking --> send_success["send_success\nGửi tin nhắn xác nhận thành công"]
    send_success --> END([END])

    %% Nhánh hủy ngang
    receive_input -. "Khách nhắn: 'Thôi em nhé' / 'Hủy'" .-> cancel_flow["cancel_request\nGiải phóng sân đang giữ tạm"]
    cancel_flow --> END
```
