import json

from langgraph.graph import StateGraph, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from services.agentic.models.hf_model import model
from services.booking import booking_service

from .state import BookCourtState


def detect_booking_information(state: BookCourtState) -> BookCourtState:
    system_message = SystemMessage(
        content=
        "You are a helpful, kind and polite assistant that can extract booking information from the user's input messages."
        "The booking information should be extracted as a JSON object with the following keys: booking_date, booking_time_from, booking_time_to, number_of_courts."
        "The booking date should be in the format of YYYY-MM-DD, the booking time should be in the format of HH:MM."
        "Return only the JSON object, no other text."
    )
    state["messages"].append(system_message)
    user_input = HumanMessage(state["original_message"])
    state["messages"].append(user_input)
    response = model.invoke(state["messages"])
    state["messages"].append(AIMessage(content=response.content))

    booking_info = json.loads(response.content)
    state["booking_date"] = booking_info.get("booking_date")
    state["booking_time_from"] = booking_info.get("booking_time_from")
    state["booking_time_to"] = booking_info.get("booking_time_to")
    state["number_of_courts"] = booking_info.get("number_of_courts")

    return state


def check_availability(state: BookCourtState) -> BookCourtState:
    state["available_courts"] = booking_service.get_available_courts(
        state["booking_date"],
        state["booking_time_from"],
        state["booking_time_to"],
        state["number_of_courts"],
    )
    return state


def prepare_response(state: BookCourtState) -> BookCourtState:
    if len(state['available_courts']) == 0:
        system_message = SystemMessage(
            content="No courts are available for booking."
            "Please inform the user that no courts are available for booking."
        )
    else:
        system_message = SystemMessage(
            content="There are courts available for booking. Please inform the user that the courts are available for booking and confirm the booking details with the user." 
            "Use the language of the user's input message to respond to the user."
        )
    state["messages"].append(system_message)
    response = model.invoke(state["messages"])
    state["messages"].append(AIMessage(content=response.content))
    print(state["messages"])
    state["response"] = response.content
    return state


def send_response(state: BookCourtState) -> BookCourtState:
    return {"messages": state["response"]}


def confirm_booking(state: BookCourtState) -> BookCourtState:
    confirmed_message = interrupt("Awaiting user confirmation.")
    system_message = SystemMessage(content="Detect the user's confirmation of the booking details. Return only 'yes' or 'no', no other text.")
    state["messages"].append(system_message)
    state["messages"].append(HumanMessage(content=confirmed_message))
    response = model.invoke(state["messages"])
    state["messages"].append(AIMessage(content=response.content))
    state["confirmed"] = response.content.strip().lower() in ("yes", "y")
    return state


def finalize_booking(state: BookCourtState) -> BookCourtState:
    if state["confirmed"]:
        system_message = SystemMessage(content=f"Inform the user that the booking has been confirmed." 
        "Say 'Thank you for booking' in the language of the user's input message."
        )
        state["messages"].append(system_message)
        response = model.invoke(state["messages"])
        state["messages"].append(AIMessage(content=response.content))
        state["response"] = response.content
        return state
    else:
        system_message = SystemMessage(content=f"Inform the user that the booking has been cancelled." 
        "Say 'Thank you for your time' in the language of the user's input message."
        )
        state["messages"].append(system_message)
        response = model.invoke(state["messages"])
        state["messages"].append(AIMessage(content=response.content))
        state["response"] = response.content
        return state


workflow = StateGraph(BookCourtState)

workflow.add_node("detect_booking_information", detect_booking_information)
workflow.add_node("check_availability", check_availability)
workflow.add_node("prepare_response", prepare_response)
workflow.add_node("send_response", send_response)
workflow.add_node("confirm_booking", confirm_booking)
workflow.add_node("finalize_booking", finalize_booking)

workflow.set_entry_point("detect_booking_information")
workflow.add_edge("detect_booking_information", "check_availability")
workflow.add_edge("check_availability", "prepare_response")
workflow.add_edge("prepare_response", "send_response")
workflow.add_edge("send_response", "confirm_booking")
workflow.add_edge("confirm_booking", "finalize_booking")
workflow.add_edge("finalize_booking", END)

graph = workflow.compile(checkpointer=MemorySaver(), interrupt_before=["confirm_booking"])
