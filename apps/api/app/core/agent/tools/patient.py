from langchain_core.tools import tool


def patient_tools(read):
    @tool
    def patient_context() -> dict:
        """Check whether this patient is linked to a facility."""
        return read("patient_context")

    @tool
    def complaints() -> dict:
        """Read previous complaint statuses."""
        return read("complaints")

    @tool
    def screenings() -> dict:
        """Read recent screening dates."""
        return read("screenings")

    @tool
    def lab_results() -> dict:
        """Read dates of finalized laboratory reports."""
        return read("lab_results")

    return [patient_context, complaints, screenings, lab_results]
