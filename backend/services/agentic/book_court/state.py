from services.agentic.state import BaseAgentState

class BookCourtState(BaseAgentState):
    booking_date: str | None
    booking_time_from: str | None
    booking_time_to: str | None
    number_of_courts: str | None
    available_courts: list[str] | None
    response: str | None
    confirmed: bool | None