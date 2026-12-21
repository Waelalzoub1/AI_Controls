import ollama
import json
from pathlib import Path

# API parameters:
URL = "100.78.222.115"
model = "qwen3:14b"

try:
    # sys prompt
    with open("sys_prompt.txt", "r", encoding='utf-8') as f:
        system_prompt = f.read()

except FileNotFoundError as e:
    print(f"file not found: {e}\nwill create them instead...")
    with open("sys_prompt.txt", "w") as f:
        json.dump([], f, indent=2)
        print("Please fill in the system prompt before using the tool.")
        exit()

# context (e.g. files, pictures, other things)
context = "context: "
# list context files
files = [p.name for p in Path('./context/').iterdir() if p.is_file()]

# read context files and add them to var(context)
for file in files:
    with open("context/"+file, "r", encoding='utf-8') as f:
        context = context + "\n"*3 + f.read()


# Ollama Object for requests
client = ollama.Client(host=URL)

# main method
def send_query(prompt):
    if "QUIT" == prompt[-1]["content"]:
        client.close()
        exit()
    response = client.chat(model=model, messages=prompt, stream=False, options={"temperature": 0.6, "num_ctx": 40960, "num_predict": -1})
    return response.message


