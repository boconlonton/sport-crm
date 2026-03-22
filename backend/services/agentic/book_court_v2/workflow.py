import json
import re
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from services.agentic.models.hf_model import model
from services.booking import booking_service

from .state import BookingState, BookingStatus, Intent


def _parse_json(text: str) -> dict:
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        m = re.search(r"\{.*?\}", text, re.DOTALL)
        return json.loads(m.group()) if m else {}


def _invoke(state: BookingState, system_prompt: str) -> str:
    messages = [SystemMessage(content=system_prompt)] + list(state["messages"])
    return model.invoke(messages).content


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------

def detect_booking_information(state: BookingState) -> dict:
    """
    Analyzes the user's latest message to extract the intent and booking entities.

    Utilizes an LLM structured by PydanticAI to parse the conversation. This function
    is strictly responsible for data extraction and does not perform business logic validation.

    Args:
        state (BookingState): The current state containing the conversation history.

    Returns:
        dict: State updates including:
            - intent (Intent): The user's intent (e.g., book_court, cancel).
            - booking_date (str | None): The requested date (YYYY-MM-DD).
            - start_time (str | None): The requested start time (HH:MM).
            - duration_hours (float | None): The duration of play.
            - missing_fields (List[str]): Required fields that are currently missing.
            - booking_status (str): "gathering_info" if data is missing, "checking_db" if complete.
    """
    booking = state.get("booking") or {}
    current_status = booking.get("booking_status", BookingStatus.IDLE)

    system_prompt = (
        f"You are a Vietnamese badminton court booking assistant. "
        f"Today is {datetime.now().strftime('%Y-%m-%d')}. "
        f"Analyze the conversation and extract booking information from the latest user message. "
        f"\nCurrent booking context: "
        f"booking_date={booking.get('booking_date')}, "
        f"start_time={booking.get('start_time')}, "
        f"duration_hours={booking.get('duration_hours')}, "
        f"status={current_status.value if hasattr(current_status, 'value') else current_status}. "
        f"\nReturn ONLY a JSON object with these exact keys: "
        f"\"intent\" (one of: book_court/check_availability/cancel_booking/reschedule/matchmaking/ask_info/out_of_scope), "
        f"\"booking_date\" (YYYY-MM-DD or null), "
        f"\"start_time\" (HH:MM or null), "
        f"\"duration_hours\" (float or null), "
        f"\"confirmation\" (true if user agrees/confirms e.g. 'ok', 'chốt', 'đồng ý', false otherwise). "
        f"Keep existing context values if the user does not override them."
    )

    messages = [SystemMessage(content=system_prompt)] + list(state["messages"])
    response = model.invoke(messages)
    extracted = _parse_json(response.content)

    intent_str = extracted.get("intent", Intent.OUT_OF_SCOPE.value)
    booking_date = extracted.get("booking_date") or booking.get("booking_date")
    start_time = extracted.get("start_time") or booking.get("start_time")
    duration_hours = extracted.get("duration_hours") or booking.get("duration_hours")
    is_confirmation = extracted.get("confirmation", False)

    missing_fields: list[str] = []
    if intent_str == Intent.BOOK_COURT.value:
        if not booking_date:
            missing_fields.append("booking_date")
        if not start_time:
            missing_fields.append("start_time")
        if not duration_hours:
            missing_fields.append("duration_hours")

    if intent_str == Intent.CANCEL_BOOKING.value:
        new_status = BookingStatus.CANCELLED_BY_USER
    elif current_status == BookingStatus.HOLDING_COURT and is_confirmation:
        new_status = BookingStatus.CONFIRMED
    elif missing_fields:
        new_status = BookingStatus.GATHERING_INFO
    else:
        new_status = BookingStatus.CHECKING_DB

    return {
        "booking": {
            **booking,
            "intent": intent_str,
            "booking_date": booking_date,
            "start_time": start_time,
            "duration_hours": duration_hours,
            "missing_fields": missing_fields,
            "booking_status": new_status,
        }
    }


def ask_missing_info(state: BookingState) -> dict:
    """
    Generates a natural language question asking the customer to provide missing information.

    Based on the `missing_fields` array in the State, it prompts the LLM to produce
    a polite, natural, and contextually appropriate question.

    Args:
        state (BookingState): The current state containing the missing_fields array.

    Returns:
        dict: State updates including:
            - messages (List[AnyMessage]): Appends the Agent's follow-up question.
    """
    booking = state["booking"]
    field_labels = {
        "booking_date": "ngày đặt sân",
        "start_time": "giờ bắt đầu",
        "duration_hours": "thời lượng chơi (bao nhiêu tiếng)",
    }
    missing_str = ", ".join(
        field_labels.get(f, f) for f in booking.get("missing_fields", [])
    )

    system_prompt = (
        f"You are a court booking agent. "
        f"The customer wants to book a court but hasn't provided: {missing_str}. "
        f"Please politely ask a brief, natural follow-up question to obtain the missing information."
        "Use the language of the user's input message to respond to the user."
    )
    content = _invoke(state, system_prompt)
    return {"messages": [AIMessage(content=content)]}


def check_availability(state: BookingState) -> dict:
    """
    Queries the Database or CRM system to check court availability.

    Uses the requested date, time, and duration from the State to check
    against the actual booking schedule.

    Args:
        state (BookingState): The state containing the booking payload.

    Returns:
        dict: State updates including:
            - is_court_available (bool): True if available, False otherwise.
            - booking_status (str): "holding_court" if True, "proposing_alternatives" if False.
    """
    booking = state["booking"]
    booking_date: str = booking["booking_date"]
    start_time: str = booking["start_time"]
    duration_hours: float = booking["duration_hours"]
    court_quantity: int = booking.get("court_quantity", 1)

    result = booking_service.check_availability(
        booking_date, start_time, duration_hours, court_quantity
    )
    is_available = result["is_available"]
    new_status = (
        BookingStatus.HOLDING_COURT if is_available else BookingStatus.PROPOSING_ALTERNATIVES
    )

    return {
        "booking": {
            **booking,
            "is_court_available": is_available,
            "booking_status": new_status,
        }
    }


def find_alternatives(state: BookingState) -> dict:
    """
    Executes an algorithm to find nearby available time slots when the requested time is full.

    Scans the database for the same day or subsequent days, typically within
    a +/- 2 hours margin of the requested time.

    Args:
        state (BookingState): The state containing the original requested date and time.

    Returns:
        dict: State updates including:
            - alternative_slots (List[dict]): A list of suggested available time slots.
    """
    booking = state["booking"]
    booking_date: str = booking["booking_date"]
    start_time: str = booking["start_time"]
    duration_hours: float = booking.get("duration_hours", 1.0)
    court_quantity: int = booking.get("court_quantity", 1)

    alternatives = booking_service.find_alternatives(
        booking_date, start_time, duration_hours, court_quantity
    )

    return {
        "booking": {
            **booking,
            "alternative_slots": alternatives,
        }
    }


def propose_alternatives(state: BookingState) -> dict:
    """
    Generates a message suggesting alternative time slots to retain the customer.

    Reads data from `alternative_slots` and uses the LLM to draft a persuasive
    message encouraging the user to reschedule instead of canceling.

    Args:
        state (BookingState): The state containing the alternative_slots.

    Returns:
        dict: State updates including:
            - messages (List[AnyMessage]): Appends the Agent's suggestion message.
    """
    booking = state["booking"]
    alternatives = booking.get("alternative_slots", [])

    if alternatives:
        alt_str = "\n".join(
            f"- {a['booking_date']} at {a['start_time']} – {a['end_time']}"
            for a in alternatives
        )
    else:
        alt_str = "Currently, there are no empty time slots near the requested time."

    system_prompt = (
        f"You are a friendly badminton court booking assistant. "
        f"The requested timeslot is fully booked. "
        f"Inform the customer about this and suggest the following alternative time slots in an attractive, friendly way:\n{alt_str}\n"
        f"Ask if the customer would like to switch to one of these slots."
        "Use the language of the user's input message to respond to the user."
    )
    content = _invoke(state, system_prompt)
    return {"messages": [AIMessage(content=content)]}


def request_confirmation(state: BookingState) -> dict:
    """
    Informs the customer that the court is temporarily held and requests final confirmation.

    Args:
        state (BookingState): The state containing the successfully found court details.

    Returns:
        dict: State updates including:
            - messages (List[AnyMessage]): Appends the Agent's confirmation request.
    """
    booking = state["booking"]
    system_prompt = (
        f"You are a friendly badminton court booking assistant. "
        f"A court has been found: on {booking.get('booking_date')}, at {booking.get('start_time')}, for {booking.get('duration_hours')} hours. "
        f"Inform the customer that the court is temporarily held and ask if they want to confirm the booking. "
        f"Keep the message short and friendly. For example: 'Would you like to confirm this court?'"
        "Use the language of the user's input message to respond to the user."
    )
    content = _invoke(state, system_prompt)
    print(content)
    return {"messages": [AIMessage(content=content)]}


def send_response(state: BookingState) -> dict:
    """
    Sends the agent's latest message to the customer and waits for their reply.

    Uses interrupt() to pause the graph execution until the customer responds.
    The customer's reply is added to messages, and the graph resumes from
    detect_booking_information to route based on the new input.

    Args:
        state (BookingState): The current state.

    Returns:
        dict: State updates including:
            - messages (List[AnyMessage]): Appends the customer's reply as a HumanMessage.
    """
    user_reply = interrupt("Waiting for customer reply")
    return {"messages": [HumanMessage(content=user_reply)]}


def process_booking(state: BookingState) -> dict:
    """
    Executes the court locking transaction and records it in the CRM system.

    Changes the court status in the database from "Available/Hold" to "Booked"
    and securely links it to the customer's sender_id.

    Args:
        state (BookingState): The state containing the confirmed booking payload.

    Returns:
        dict: State updates including:
            - booking_status (str): Updated to "confirmed".
    """
    booking = state["booking"]
    # In production: update DB to mark slots as "booked" for the customer's sender_id.
    return {
        "booking": {
            **booking,
            "booking_status": BookingStatus.CONFIRMED,
        }
    }


def cancel_flow(state: BookingState) -> dict:
    """
    Releases a temporarily held court or cancels an existing confirmed booking.

    Calls the database API to revert the specific court's status back to "Available".

    Args:
        state (BookingState): The state containing the booking information to be canceled.

    Returns:
        dict: State updates including:
            - booking_status (str): Updated to "cancelled_by_user" or "cancelled_by_system".
    """
    booking = state["booking"]
    # In production: release the hold on the court in DB.
    return {
        "booking": {
            **booking,
            "booking_status": BookingStatus.CANCELLED_BY_USER,
        }
    }


def send_success(state: BookingState) -> dict:
    """
    Generates a successful booking notification and provides a reservation summary.

    Args:
        state (BookingState): The state post-successful processing by process_booking.

    Returns:
        dict: State updates including:
            - messages (List[AnyMessage]): Appends the final success confirmation and details.
    """
    booking = state["booking"]
    system_prompt = (
        f"You are a professional and friendly badminton court booking assistant. "
        f"The court booking has been successfully confirmed. "
        f"Booking details: date {booking.get('booking_date')}, "
        f"time {booking.get('start_time')}, duration {booking.get('duration_hours')} hours. "
        f"Send a confirmation message to the customer and summarize their reservation."
        "Use the language of the user's input message to respond to the user."
    )
    content = _invoke(state, system_prompt)
    return {"messages": [AIMessage(content=content)]}


# ---------------------------------------------------------------------------
# Conditional routing
# ---------------------------------------------------------------------------

def _route_after_detect(state: BookingState) -> str:
    status = state["booking"].get("booking_status")
    if status == BookingStatus.CONFIRMED:
        return "process_booking"
    if status == BookingStatus.CANCELLED_BY_USER:
        return "cancel_flow"
    if status == BookingStatus.GATHERING_INFO:
        return "ask_missing_info"
    return "check_availability"  # CHECKING_DB


def _route_after_check(state: BookingState) -> str:
    return (
        "request_confirmation"
        if state["booking"].get("is_court_available")
        else "find_alternatives"
    )


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------

workflow = StateGraph(BookingState)

workflow.add_node("detect_booking_information", detect_booking_information)
workflow.add_node("ask_missing_info", ask_missing_info)
workflow.add_node("check_availability", check_availability)
workflow.add_node("find_alternatives", find_alternatives)
workflow.add_node("propose_alternatives", propose_alternatives)
workflow.add_node("request_confirmation", request_confirmation)
workflow.add_node("send_response", send_response)
workflow.add_node("process_booking", process_booking)
workflow.add_node("cancel_flow", cancel_flow)
workflow.add_node("send_success", send_success)

workflow.set_entry_point("detect_booking_information")

workflow.add_conditional_edges(
    "detect_booking_information",
    _route_after_detect,
    {
        "ask_missing_info": "ask_missing_info",
        "check_availability": "check_availability",
        "process_booking": "process_booking",
        "cancel_flow": "cancel_flow",
    },
)

workflow.add_conditional_edges(
    "check_availability",
    _route_after_check,
    {
        "request_confirmation": "request_confirmation",
        "find_alternatives": "find_alternatives",
    },
)

workflow.add_edge("ask_missing_info", "send_response")
workflow.add_edge("find_alternatives", "propose_alternatives")
workflow.add_edge("propose_alternatives", "send_response")
workflow.add_edge("request_confirmation", "send_response")
# After interrupt in send_response, user reply loops back for intent re-detection
workflow.add_edge("send_response", "detect_booking_information")

workflow.add_edge("process_booking", "send_success")
workflow.add_edge("send_success", END)
workflow.add_edge("cancel_flow", END)

graph = workflow.compile(checkpointer=MemorySaver())
