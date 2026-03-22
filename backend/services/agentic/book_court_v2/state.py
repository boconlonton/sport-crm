from enum import Enum
from typing import TypedDict, List, Optional

from services.agentic.state import BaseAgentState


class Intent(Enum):
    BOOK_COURT = "book_court" # Khách muốn đặt sân mới (VD: "Cho anh 1 sân tối nay 8h").
    CHECK_AVAILABILITY = "check_availability" # Khách chỉ dò hỏi xem lịch trống, chưa có ý định đặt ngay (VD: "Tối mai sân mình còn trống giờ nào không em?").
    CANCEL_BOOKING = "cancel_booking" # Khách muốn hủy lịch đã đặt (VD: "Em ơi mưa quá nhóm anh xin hủy ca 7h tối nay nhé").
    RESCHEDULE = "reschedule" # Khách muốn dời lịch (VD: "Đổi cho anh lịch thứ 3 sang thứ 5 cùng giờ nhé").
    MATCHMAKING = "matchmaking" # Khách muốn tìm nhóm chơi cùng (VD: "Có nhóm nào trình độ trung bình yếu đang thiếu người tối nay không em?").
    ASK_INFO = "ask_info" # Khách hỏi thông tin chung (VD: "Sân mình có bán ống cầu Thành Công không?", "Giá thuê theo tháng là bao nhiêu?").
    OUT_OF_SCOPE = "out_of_scope" # Tin nhắn rác hoặc không liên quan đến nghiệp vụ sân (VD: "Alo", "Chào em").

class BookingStatus(Enum):
    IDLE = "idle" # Trạng thái mặc định khi chưa có phiên giao dịch nào diễn ra.
    GATHERING_INFO = "gathering_info" # Agent đang trong vòng lặp hỏi lại khách các thông tin bị thiếu (VD: đang chờ khách bổ sung thời gian chơi).
    CHECKING_DB = "checking_db" # Agent đã gom đủ data và đang gọi API xuống Backend để kiểm tra lịch sân. (Trạng thái chờ).
    PROPOSING_ALTERNATIVES = "proposing_alternatives" # Sân giờ khách chọn đã hết, Agent đang trong vòng lặp gợi ý các khung giờ lân cận và chờ khách phản hồi.
    HOLDING_COURT = "holding_court" # Đã tìm thấy sân. Hệ thống tạm khóa sân (giữ chỗ trong 5-10 phút) và đang chờ khách nhắn "Ok chốt".
    CONFIRMED = "confirmed" # Khách đã xác nhận. Sân chính thức được khóa (Lock) và ghi nhận doanh thu vào CRM.
    CANCELLED_BY_SYSTEM = "cancelled_by_system" # Hệ thống tự động hủy do khách không phản hồi sau thời gian holding_court.
    CANCELLED_BY_USER = "cancelled_by_user" # Khách từ chối đặt trong quá trình tư vấn (VD: "Giờ đó anh bận rồi, thôi nhé").


class Booking(TypedDict):
    # ==========================================
    # 1. DỮ LIỆU NGHIỆP VỤ (PAYLOAD)
    # Cập nhật liên tục qua node `detect_booking_information`
    # ==========================================
    intent: Optional[str]           # Ví dụ: "booking", "check_price", "cancel"
    booking_date: Optional[str]     # Định dạng chuẩn YYYY-MM-DD
    start_time: Optional[str]       # Định dạng chuẩn HH:MM
    duration_hours: Optional[float] # Thời lượng chơi (VD: 1.5, 2.0)
    court_quantity: int             # Số lượng sân (Mặc định có thể set là 1)

    # ==========================================
    # 2. TRẠNG THÁI KIỂM SOÁT LUỒNG (FLOW CONTROL)
    # Dùng để các Conditional Edges ra quyết định rẽ nhánh
    # ==========================================
    # Danh sách các trường còn thiếu để Agent biết đường hỏi lại khách
    # VD: Nếu khách chưa nói giờ, mảng này chứa ["start_time"]
    missing_fields: List[str]       
    
    # Kết quả sau khi chọc vào Database check lịch
    is_court_available: Optional[bool] 
    
    # Nếu hết sân, node `find_alternatives` sẽ nhét các giờ gợi ý vào đây
    # VD: [{"start_time": "20:00", "end_time": "22:00"}]
    alternative_slots: List[dict]   
    
    # RẤT QUAN TRỌNG: Quản lý trạng thái vòng đời của 1 request
    # Các giá trị: "gathering_info", "holding_court", "confirmed", "cancelled"
    booking_status: BookingStatus

class BookingState(BaseAgentState):
    booking: Booking
