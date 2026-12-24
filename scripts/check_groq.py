from tracegate.llm import GroqLLM


def main():
    llm = GroqLLM()

    response = llm.chat([
        {
            "role": "user",
            "content": "Reply only with: TraceGate is ready."
        }
    ])

    print(response.content)


if __name__ == "__main__":
    main()