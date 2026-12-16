from langchain_core.tools import tool
import subprocess

@tool
def command_line_tool(command: str) -> str:
    """Run a command in the terminal."""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return result.stdout if result.returncode == 0 else result.stderr
    except Exception as e:
        return str(e)