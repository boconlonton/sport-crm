from datetime import datetime, timedelta
from typing import TypedDict

from .repository import BookingRepository


class AvailabilityResult(TypedDict):
    is_available: bool
    available_courts: list[str]


class AlternativeSlot(TypedDict):
    booking_date: str
    start_time: str
    end_time: str


def _get_slots(start_time: str, duration_hours: float) -> list[str]:
    start = datetime.strptime(start_time, "%H:%M")
    end = start + timedelta(hours=duration_hours)
    slots, cur = [], start
    while cur < end:
        slots.append(cur.strftime("%H:%M"))
        cur += timedelta(hours=1)
    return slots


class BookingService:
    def __init__(self, repository: BookingRepository):
        self._repo = repository

    def check_availability(
        self,
        date: str,
        start_time: str,
        duration_hours: float,
        court_quantity: int = 1,
    ) -> AvailabilityResult:
        """Check whether enough courts are free for the requested slot."""
        schedule = self._repo.get_schedule()
        slots_needed = _get_slots(start_time, duration_hours)

        available_courts: list[str] = []
        for court, court_schedule in schedule.items():
            day = court_schedule.get(date, {})
            if all(day.get(slot) == "available" for slot in slots_needed):
                available_courts.append(court)
                if len(available_courts) >= court_quantity:
                    break

        return {
            "is_available": len(available_courts) >= court_quantity,
            "available_courts": available_courts,
        }

    def find_alternatives(
        self,
        date: str,
        start_time: str,
        duration_hours: float = 1.0,
        court_quantity: int = 1,
    ) -> list[AlternativeSlot]:
        """Find nearby available slots within ±2 hours of the requested time."""
        schedule = self._repo.get_schedule()
        base_dt = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M")

        alternatives: list[AlternativeSlot] = []
        for delta in range(-2, 3):
            if delta == 0:
                continue
            candidate_start = base_dt + timedelta(hours=delta)
            cand_date = candidate_start.strftime("%Y-%m-%d")
            cand_time = candidate_start.strftime("%H:%M")
            cand_end = (candidate_start + timedelta(hours=duration_hours)).strftime("%H:%M")

            slots_needed = _get_slots(cand_time, duration_hours)
            courts_ok = sum(
                1
                for court_schedule in schedule.values()
                if all(
                    court_schedule.get(cand_date, {}).get(s) == "available"
                    for s in slots_needed
                )
            )
            if courts_ok >= court_quantity:
                alternatives.append(
                    {
                        "booking_date": cand_date,
                        "start_time": cand_time,
                        "end_time": cand_end,
                    }
                )

        return alternatives

    def get_available_courts(
        self,
        date: str,
        time_from: str,
        time_to: str,
        court_quantity: int = 1,
    ) -> list[str]:
        """Return courts that have at least one available slot within [time_from, time_to]."""
        schedule = self._repo.get_schedule()
        available_courts: list[str] = []
        for court, court_schedule in schedule.items():
            day = court_schedule.get(date, {})
            for slot, status in day.items():
                if status == "available" and time_from <= slot <= time_to:
                    available_courts.append(court)
                    break
            if len(available_courts) >= court_quantity:
                break
        return available_courts
