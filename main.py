import ollama
import json
from pathlib import Path
from config import *

try:
    # sys prompt
    with open("sys_prompt.txt", "r", encoding='utf-8') as f:
        system_prompt = f.read().strip()

except FileNotFoundError as e:
    print(f"file not found: {e}\nwill create them instead...")
    with open("sys_prompt.txt", "w") as f:
        print("Please fill in the system prompt before using the tool.")
        exit()

if not system_prompt:
    raise SystemExit("sys_prompt.txt is empty. Refusing to start without a system prompt.")

# context (e.g. files, pictures, other things)
context = "context: "
# list context files
files = sorted(p.name for p in Path('context').iterdir() if p.suffix == ".txt")

# read context files and add them to var(context)
for file in files:
    with open("context/"+file, "r", encoding='utf-8') as f:
        context = context + "\n"*3 + f.read()


# Ollama Object for requests
client = ollama.Client(host=HOST)

# main method
def send_query(prompt):
    message = [{"role": "system", "content": system_prompt + "\n\n" + context},
        {"role": "user", "content": prompt},
    ]
    response = client.chat(model=MODEL, messages=message, stream=False, options=OPTIONS)
    return response.message


