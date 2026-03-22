import json
from abc import ABC, abstractmethod


class BookingRepository(ABC):
    @abstractmethod
    def get_schedule(self) -> dict:
        """Return the full court schedule as a nested dict: {court: {date: {slot: status}}}."""
        ...


class JsonBookingRepository(BookingRepository):
    def __init__(self, data_path: str = "data/court-schedule.json"):
        self._data_path = data_path

    def get_schedule(self) -> dict:
        with open(self._data_path, "r", encoding="utf-8") as f:
            return json.load(f)
