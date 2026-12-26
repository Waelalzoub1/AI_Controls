import sys
sys.path.insert(0, ".")
import main

for _ in range(5):
    question = input("question: ")
    output = main.send_query(question).content
    print(output)
    with open("qqa.txt", "a") as f:
        f.write(f"Question: {question}\n\n" + output + "\n\n")

