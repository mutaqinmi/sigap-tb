from apps.api.app.core.agent.graph import graph
from langgraph.types import Command

def main():
    config = {"configurable": {"thread_id": "t1"}}

    while True:
        user_input = input("\n> ").strip()
        if user_input.lower() in {"exit", "quit"}:
            break

        result = graph.invoke({"messages": [("user", user_input)]}, config)

        print("\nAgent:", result["messages"][-1].text)

        while "__interrupt__" in result:
            intr = result["__interrupt__"][0]
            print("\nAgent wants to run command:")
            for a in intr.value["actions"]:
                print(f"- {a['name']}({a['args']})")

            answer = input("Approve? (y/n): ").strip().lower()
            decision = "approve" if answer == "y" else "reject"

            result = graph.invoke(Command(resume=decision), config)

        print("\nAgent:", result["messages"][-1].text)


if __name__ == "__main__":
    main()
