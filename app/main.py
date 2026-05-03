import argparse
import os
import sys
import json 
import subprocess

from openai import OpenAI
from pathlib import Path


API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def callAPI(client, messages):
    return client.chat.completions.create(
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
        }, 
        {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
            "type": "object",
            "required": ["file_path", "content"],
            "properties": {
                "file_path": {
                "type": "string",
                "description": "The path of the file to write to"
                },
                "content": {
                "type": "string",
                "description": "The content to write to the file"
                }
            }
            }
        }
        }, 
        {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Execute a shell command",
            "parameters": {
            "type": "object",
            "required": ["command"],
            "properties": {
                "command": {
                "type": "string",
                "description": "The command to execute"
                }
            }
            }
        }
        }
    ]
    )

def execute_tool(tool_call):
    if tool_call.function.name == "Read":
        arguments = json.loads(tool_call.function.arguments)
        file_path = arguments["file_path"]
        return Path(file_path).read_text()
    elif tool_call.function.name == "Write":
        arguments = json.loads(tool_call.function.arguments)
        file_path = arguments["file_path"]
        content = arguments["content"]
        # If the file already exists, append to it instead of overwriting
        Path(file_path).write_text(content)
        return f"Content written to {file_path}"
    elif tool_call.function.name == "Bash":
        arguments = json.loads(tool_call.function.arguments)
        command = arguments["command"]
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode != 0:
            return f"Command failed with error: {result.stderr}"
        else:
            return result.stdout + result.stderr
    else:
        raise RuntimeError(f"Unknown tool: {tool_call.function.name}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = callAPI(client, [{"role": "user", "content": args.p}])

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    messages = [{"role": "user", "content": args.p}]

    while True:
        chat = callAPI(client, messages)
        messages.append(chat.choices[0].message)
        if not chat.choices[0].message.tool_calls:
            print(chat.choices[0].message.content)
            break
        
        # Execute each tool call
        for tool_call in chat.choices[0].message.tool_calls:
            result = execute_tool(tool_call)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result
            })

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
