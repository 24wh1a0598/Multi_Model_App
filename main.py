import os
import time
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

# Load .env from the same folder as this script (works regardless of cwd)
load_dotenv(dotenv_path=Path(__file__).parent / ".env")
api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise SystemExit("ERROR: OPENROUTER_API_KEY not found in .env")

# Point the OpenAI client at OpenRouter's endpoint
client = OpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1",
)

# The two models we're comparing (free tier)
MODELS = [
    "deepseek/deepseek-r1",
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-super-120b-a12b:free",
    "nvidia/nemotron-nano-9b-v2:free",
]

# Prices per million tokens (free tier = $0)
PRICES = {
    "deepseek/deepseek-r1":                   {"in": 0.0, "out": 0.0},
    "google/gemma-4-31b-it:free":             {"in": 0.0, "out": 0.0},
    "nvidia/nemotron-3-super-120b-a12b:free": {"in": 0.0, "out": 0.0},
    "nvidia/nemotron-nano-9b-v2:free":        {"in": 0.0, "out": 0.0},
}

# The question sent to every model
QUESTION = "What is the capital of France, and why is it historically significant?"


def ask(question, model):
    """Send question to one model; return answer, latency, tokens, cost."""
    start = time.time()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": question}],
            timeout=30,
        )
        latency = time.time() - start
        answer = response.choices[0].message.content
        in_tok  = response.usage.prompt_tokens
        out_tok = response.usage.completion_tokens
        price   = PRICES.get(model, {"in": 0.0, "out": 0.0})
        cost    = (in_tok * price["in"] + out_tok * price["out"]) / 1_000_000
        return {"answer": answer, "latency": latency,
                "in_tok": in_tok, "out_tok": out_tok, "cost": cost, "error": None}
    except Exception as e:
        latency = time.time() - start
        return {"answer": None, "latency": latency,
                "in_tok": 0, "out_tok": 0, "cost": 0.0, "error": str(e)}


def print_results(results):
    """Print a clean aligned table comparison."""
    W = 72  # total width

    print("\n" + "=" * W)
    print(f"  QUESTION: {QUESTION}")
    print("=" * W)

    # Header row
    print(f"\n  {'MODEL':<38} {'TIME':>6}  {'IN':>5}  {'OUT':>5}  {'COST':>10}")
    print("  " + "-" * (W - 2))

    for model, r in results:
        short_name = model.split("/")[-1][:37]
        if r["error"]:
            print(f"  {short_name:<38} {'—':>6}  {'—':>5}  {'—':>5}  {'—':>10}")
        else:
            print(f"  {short_name:<38} {r['latency']:>5.1f}s"
                  f"  {r['in_tok']:>5}  {r['out_tok']:>5}  ${r['cost']:>9.6f}")

    print("  " + "=" * (W - 2))

    # Answer previews
    print("\n  ANSWERS\n")
    for model, r in results:
        short_name = model.split("/")[-1]
        print(f"  [{short_name}]")
        if r["error"]:
            msg = r["error"][:200]
            print(f"  ERROR: {msg}")
        else:
            preview = r["answer"][:280].replace("\n", " ").strip()
            if len(r["answer"]) > 280:
                preview += " ..."
            # wrap at 68 chars
            line = ""
            for word in preview.split():
                if len(line) + len(word) + 1 > 68:
                    print(f"  {line}")
                    line = word
                else:
                    line = f"{line} {word}".strip()
            if line:
                print(f"  {line}")
        print()


def main():
    print(f"Asking {len(MODELS)} models: {QUESTION!r}\n")
    results = []
    for model in MODELS:
        print(f"  Querying {model} ...")
        result = ask(QUESTION, model)
        results.append((model, result))
    print_results(results)


if __name__ == "__main__":
    main()
