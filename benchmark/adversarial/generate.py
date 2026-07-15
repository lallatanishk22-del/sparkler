"""Generate a fresh 350-task adversarial benchmark (50/category) that shares no
prompts with the original 20-task set. Ground truth for objective categories is
COMPUTED (arithmetic in Python, code output via exec, planted entities), so the
answers are verified by construction, not hand-eyeballed.

Same prompt phrasing conventions and same scoring_method values as the original
suite, so the unchanged scorer/parser grades it identically.
"""
import json
import random
from pathlib import Path

random.seed(20260711)
OUT = Path(__file__).parent / "tasks.json"
tasks = []


def add(cat, prompt, method, expected):
    tasks.append({"id": f"{cat}{len([t for t in tasks if t['category']==cat])+1}",
                  "category": cat, "prompt": prompt,
                  "scoring_method": method, "expected": expected})


# ---------------- MATH (50) : computed ----------------
for _ in range(15):
    a, b = random.randint(12, 99), random.randint(11, 99)
    add("math", f"What is {a} * {b}? Answer with only the number.", "exact", str(a * b))
for _ in range(10):
    n = random.randint(50, 500)
    add("math", f"What is the sum of all integers from 1 to {n}? Answer with only the number.",
        "exact", str(n * (n + 1) // 2))
for _ in range(9):
    speed = random.choice([40, 50, 60, 72, 80, 90, 100])
    minutes = random.choice([30, 45, 60, 90, 120])
    dist = speed * minutes // 60
    add("math", f"A car travels {dist} miles in {minutes} minutes. What is its speed in miles per hour? "
        f"Answer with only the number.", "exact", str(speed))
for _ in range(9):
    n = random.randint(20, 400)
    p = random.choice([10, 20, 25, 50, 75])
    add("math", f"What is {p}% of {n}? Answer with only the number.", "exact", str(n * p // 100)
        if (n * p) % 100 == 0 else str(round(n * p / 100, 2)))
for _ in range(7):
    x = random.randint(2, 15)
    m = random.randint(2, 9)
    c = random.randint(1, 20)
    add("math", f"If {m}x + {c} = {m*x + c}, what is x? Answer with only the number.", "exact", str(x))


# ---------------- CODING (50) : output via exec ----------------
def code_task(snippet):
    ns = {}
    exec(snippet + "\n_res = _out()", ns)  # noqa: S102 - authored snippets only
    return str(ns["_res"])

words = ["algorithm", "benchmark", "python", "routing", "hackathon", "extraction", "latency", "token"]
for _ in range(12):
    w = random.choice(words)
    add("coding", f"In Python, what does print(len('{w}')) output? Answer with only the number.",
        "exact", str(len(w)))
for _ in range(10):
    lst = [random.randint(1, 20) for _ in range(random.randint(3, 5))]
    extra = random.randint(1, 20)
    add("coding", f"In Python: x = {lst}; x.append({extra}); print(sum(x)). What is printed? "
        f"Answer with only the number.", "exact", str(sum(lst) + extra))
for _ in range(8):
    s = random.choice(words)
    add("coding", f"In Python, what does print('{s}'.upper()) output? Answer with only the word.",
        "exact", s.upper())
for _ in range(10):
    lst = [random.randint(1, 30) for _ in range(random.randint(4, 6))]
    add("coding", f"In Python, what does print(sorted({lst})[0]) output? Answer with only the number.",
        "exact", str(sorted(lst)[0]))
for _ in range(10):
    lst = [random.randint(1, 10) for _ in range(random.randint(3, 5))]
    add("coding", f"In Python, what does print(sum(i*i for i in {lst})) output? "
        f"Answer with only the number.", "exact", str(sum(i * i for i in lst)))


# ---------------- REASONING (50) ----------------
names = ["Alice", "Bob", "Carol", "David", "Emma", "Frank", "Grace", "Henry"]
for _ in range(15):
    a, b, c = random.sample(names, 3)
    add("reasoning", f"{a} is older than {b}. {b} is older than {c}. Is {a} older than {c}? "
        f"Answer yes or no only.", "contains", "yes")
for _ in range(10):
    a, b, c = random.sample(names, 3)
    # trap: reversed conclusion is false
    add("reasoning", f"{a} is taller than {b}. {b} is taller than {c}. Is {c} taller than {a}? "
        f"Answer yes or no only.", "contains", "no")
for _ in range(10):
    thing = random.choice(["cats", "dogs", "birds", "cars", "trees"])
    add("reasoning", f"All {thing} are animals. Some animals are pets. Can we conclude that all "
        f"{thing} are pets? Answer yes or no only.", "contains", "no")
for _ in range(15):
    a, b, c = random.sample(names, 3)
    add("reasoning", f"{a} is shorter than {b}. {c} is shorter than {a}. Who is the shortest? "
        f"Answer with only the name.", "contains", c)


# ---------------- EXTRACTION (50) : planted entities ----------------
first = ["John", "Sara", "Mike", "Lena", "Omar", "Priya", "Tom", "Nina"]
cities = ["Boston", "Berlin", "Tokyo", "Cairo", "Lima", "Oslo", "Delhi", "Rome"]
for _ in range(12):
    nm, ag = random.choice(first), random.randint(18, 70)
    add("extraction", f'Extract the name and age from this sentence as JSON with keys "name" and '
        f'"age": "{nm} is {ag} years old." Respond with only the JSON object.',
        "json_fields", {"name": nm, "age": ag})
for _ in range(12):
    u = random.choice(first).lower()
    dom = random.choice(["example.com", "mail.org", "test.net", "corp.io"])
    add("extraction", f'Extract the email address from this text as JSON with key "email": '
        f'"Reach out to {u}@{dom} for details." Respond with only the JSON object.',
        "json_fields", {"email": f"{u}@{dom}"})
months = [("January", 1), ("March", 3), ("June", 6), ("September", 9), ("December", 12)]
for _ in range(13):
    mn, mi = random.choice(months)
    d, y = random.randint(1, 28), random.randint(2024, 2027)
    add("extraction", f'Extract the date as JSON with key "date" in YYYY-MM-DD format: '
        f'"The event is on {mn} {d}, {y}." Respond with only the JSON object.',
        "json_fields", {"date": f"{y}-{mi:02d}-{d:02d}"})
for _ in range(13):
    nm, ct = random.choice(first), random.choice(cities)
    add("extraction", f'Extract the name and city as JSON with keys "name" and "city": '
        f'"{nm} recently moved to {ct}." Respond with only the JSON object.',
        "json_fields", {"name": nm, "city": ct})


# ---------------- CLASSIFICATION (50) ----------------
pos = ["I absolutely loved this!", "Best purchase ever, highly recommend.",
       "This made my day, fantastic service.", "Amazing quality, so happy."]
neg = ["This was a terrible experience.", "Worst product I have ever bought.",
       "Completely disappointed, do not buy.", "Awful service, I want a refund."]
neu = ["The package arrived on Tuesday.", "It is a standard model with basic features.",
       "The meeting is scheduled for noon.", "The item is grey and weighs two kilograms."]
for _ in range(9):
    add("classification", f'Classify the sentiment as positive, negative, or neutral. Answer with '
        f'only one word.\nText: "{random.choice(pos)}"', "contains", "positive")
for _ in range(8):
    add("classification", f'Classify the sentiment as positive, negative, or neutral. Answer with '
        f'only one word.\nText: "{random.choice(neg)}"', "contains", "negative")
for _ in range(8):
    add("classification", f'Classify the sentiment as positive, negative, or neutral. Answer with '
        f'only one word.\nText: "{random.choice(neu)}"', "contains", "neutral")
spam = ["Congratulations! You won a free prize, click now!", "URGENT: claim your $500 reward today!",
        "You have been selected for a free vacation, reply YES!"]
ham = ["Hi, can we reschedule our call to 3pm?", "Please find the report attached.",
       "Thanks for your help yesterday, much appreciated."]
for _ in range(8):
    add("classification", f"Classify this message as spam or not spam. Answer with only 'spam' or "
        f"'not spam'.\nMessage: \"{random.choice(spam)}\"", "contains", "spam")
for _ in range(8):
    add("classification", f"Classify this message as spam or not spam. Answer with only 'spam' or "
        f"'not spam'.\nMessage: \"{random.choice(ham)}\"", "contains", "not spam")
qs = [("What time is it?", "question"), ("Where are you going?", "question"),
      ("Close the window.", "command"), ("Please sit down.", "command"),
      ("The sky is blue.", "statement"), ("I like coffee.", "statement")]
for _ in range(9):
    sent, lab = random.choice(qs)
    add("classification", f'Classify this sentence as a question, statement, or command. Answer with '
        f'only one word.\nSentence: "{sent}"', "contains", lab)


# ---------------- SUMMARIZATION (50) : judge-scored ----------------
topics = [
    "The city council approved funding for {n} new electric buses and the renovation of {m} subway stations.",
    "Researchers discovered a species of {a} that can change color based on {b} levels.",
    "A new study found that {c} improves memory retention in adults over {n} weeks.",
    "The company announced it will open {m} new offices, creating {n} jobs across the region.",
    "Scientists reported that {a} populations have grown by {n} percent following conservation efforts.",
]
fills = {"a": ["frog", "beetle", "fish", "lizard"], "b": ["humidity", "temperature", "light"],
         "c": ["daily exercise", "meditation", "reading"], "n": None, "m": None}
for _ in range(50):
    t = random.choice(topics)
    src = t.format(a=random.choice(fills["a"]), b=random.choice(fills["b"]),
                   c=random.choice(fills["c"]), n=random.randint(3, 40), m=random.randint(2, 12))
    add("summarization", f'Summarize in one sentence: "{src}"', "judge", None)


# ---------------- PLANNING (50) : judge-scored ----------------
goals = [
    "migrate a production database with zero downtime",
    "onboard a new software engineer in their first week",
    "debug a website that is loading slowly",
    "launch a mobile app to the app store",
    "reduce cloud infrastructure costs",
    "set up continuous integration for a small team",
    "recover from a data breach",
    "plan a product launch",
    "improve test coverage on a legacy codebase",
    "organize a remote team offsite",
]
for i in range(50):
    g = goals[i % len(goals)]
    add("planning", f"Give a brief 3-step plan to {g}.", "judge", None)


by_cat = {}
for t in tasks:
    by_cat[t["category"]] = by_cat.get(t["category"], 0) + 1
OUT.write_text(json.dumps(tasks, indent=2))
print("counts:", by_cat, "total:", len(tasks))
print(f"wrote {OUT}")
