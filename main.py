import ollama
import json
from ollama import ChatResponse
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

# context (e.g. files, pictures, other things)
context = "context: "
# list context files
files = [p.name for p in Path('./context/').iterdir() if p.is_file()]

# read context files and add them to var(context)
for file in files:
    with open("context/"+file, "r", encoding='utf-8') as f:
        if not (f.name == "context.txt"):
            context = context + f.read()

# create messages object using sys prompt, context files, history not including the first 2
messages = [{"role": "system", "content": system_prompt}, 
            {"role": "user", "content": context},
            ]
# Ollama Object for requests
client = ollama.Client(host=URL)

# main method
def send_query(prompt):
    global messages
    if "QUIT" in prompt[-1]["content"]:
        client.close()
        exit()
    response = client.chat(model=model, messages=prompt, stream=False, option={"temperature": 0.6, "num_ctx": 40960, "num_predict": -1})
    messages.append({"role":"assistant", "content": response.message.content})
    return response.message
    

# loop on main method with input and display
for _ in range(5):
    user_prompt = input("enter your question here: ")
    messages.append({"role":"user", "content":user_prompt})
    print(send_query(messages).content)

