import argparse
import os
import sys
import json 

from openai import OpenAI
from pathlib import Path

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[{
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                    "type": "string",
                    "description": "The path to the file to read"
                    }
                },
                "required": ["file_path"]
                }
            }
        }]
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    messages = [{"role": "user", "content": args.p}]
    tool_calls = messages.tool_calls

    while tool_calls is not None and len(tool_calls) > 0:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=[{
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path to the file to read"
                        }
                    },
                    "required": ["file_path"]
                    }
                }
            }]
        )
        if messages.tool_calls:
            tool_call = messages.tool_calls[0]
            function_name = tool_call[0].function.name
            arguments = json.loads(tool_call[0].function.arguments)
            file_path = arguments["file_path"]
            file_content = Path(file_path).read_text()
            tool_calls = tool_calls[1:]
            messages = messages + [{"role": "tool", "name": function_name, "content": file_content}]
        else:
            break

    print(messages.content)

    # if message.tool_calls:
    #     # Handle tool calls
    #     tool_call = message.tool_calls[0]
    #     function_name = tool_call.function.name
    #     arguments = json.loads(tool_call.function.arguments)
    #     file_path = arguments["file_path"]
    #     print(Path(file_path).read_text())
    # else:
    #     # Print message content
    #     print(message.content)

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    # print("Logs from your program will appear here!", file=sys.stderr)

    # TODO: Uncomment the following line to pass the first stage
    # print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
