import anthropic
import os, re, csv

os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
raw = os.environ.get("ANTHROPIC_API_KEY", "")
m = re.search(r"sk-ant-[A-Za-z0-9_\-]+", raw)
key = m.group(0) if m else ""
#print("prefix:", key[:14], "| length:", len(key), "| junk removed:", len(raw) - len(key))
client = anthropic.Anthropic(api_key=key)
MODEL = "claude-haiku-5-5"
PRICE_IN  = 0.10    # $ per million input tokens  (Haiku 5.5)
PRICE_OUT = 0.50    # $ per million output tokens
USD_TO_EUR = 0.92

def read_CSV(path):
    with open(path, newline='', encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def calculate(expression):
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression) or "**" in expression:
        return "error: only numbers and + - * / ( ) allowed"
    return eval(expression, {"__builtins__": {}})

def cost_eur(usage):
    usd = usage.input_tokens * PRICE_IN / 1_000_000 + usage.output_tokens * PRICE_OUT / 1_000_000
    return usd * USD_TO_EUR

TOOLS = {"read_csv": read_CSV, "calculate": calculate}

tools = [
    {"name": "read_csv",
     "description": "Read a CSV file and return its rows.",
     "input_schema": {"type": "object",
                      "properties": {"path": {"type": "string"}},
                      "required": ["path"]}},
    {"name": "calculate",
     "description": "Evaluate a math expression like (18.2+17.5)/2.",
     "input_schema": {"type": "object",
                      "properties": {"expression": {"type": "string"}},
                      "required": ["expression"]}},
]

def run_agent(question, max_steps=6, max_eur=0.01, max_tokens=20000):
    messages = [{"role":"user","content":question}]
    spent = 0.0
    tokens = 0
    for step in range(1, max_steps+1):
        if spent > max_eur:
            return "euro budget", f"spent €{spent:.5f} > €{max_eur:.5f}"
        if tokens > max_tokens:
            return "token budget", f"tokens {tokens} > {max_tokens}"
        resp = client.messages.create(model=MODEL, max_tokens=4000, tools=tools, messages=messages)
        spent += cost_eur(resp.usage)
        tokens += resp.usage.input_tokens + resp.usage.output_tokens
        messages.append({"role":"assistant", "content":resp.content})
        calls = [b for b in resp.content if b.type == "tool_use"]
        print(f"step {step} | {resp.stop_reason} | {[b.name for b in calls]} | in {resp.usage.input_tokens} out {resp.usage.output_tokens} | €{spent:.5f}")
        if resp.stop_reason =="end_turn":
            return "answered", "".join(b.text for b in resp.content if b.type == "text")
        if resp.stop_reason != "tool_use":
            return "stopped", resp.stop_reason
        results= []
        for b in calls:
            try:
                out= TOOLS[b.name](**b.input)
            except Exception as e:
                out= f"error: {e}"
            results.append({"type":"tool_result", "tool_use_id": b.id, "content":str(out)})
        messages.append({"role":"user", "content":results})
    return "max_steps", f"{max_steps} steps used, spent €{spent:.5f}"


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
    else:
        question = "What is the average 1 year return of ETFs in data.csv?"
    runs = [
        (question, {}),
        (question, {"max_steps": 1}),
        (question, {"max_eur": 0.00001}),
        ("What is the average return1y in nofile.csv?", {}),
    ]
    for q, limits in runs:
        status, text = run_agent(q, **limits)
        print(f"→ {status}: {text}")
        print()