from __future__ import annotations

import sys


def main() -> int:
    prompt = sys.stdin.read()
    print("Fake agent received a Runbraid prompt.")
    print(f"Prompt characters: {len(prompt)}")
    if "Previous failures:" in prompt:
        print("The prompt included prior check failures.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
