from langchain_core.tools import tool


def medication_tools(read):
    @tool
    def prescriptions() -> dict:
        """Read active prescription end dates."""
        return read("prescriptions")

    @tool
    def adherence() -> dict:
        """Read recent medication confirmation statuses."""
        return read("adherence")

    return [prescriptions, adherence]
