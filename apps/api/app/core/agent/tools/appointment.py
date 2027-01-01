"""Only expose calendar reads. Booking remains behind the approval interrupt."""

from langchain_core.tools import tool


def appointment_tools(read):
    @tool
    def schedule() -> dict:
        """Check the patient's upcoming appointments."""
        return read("schedule")

    @tool
    def slots() -> dict:
        """Find future clinic sessions with capacity and no patient conflicts."""
        return read("slots")

    return [schedule, slots]
