import json
import os


TWO_FA_FILE = "storage/user_2fa.json"


def run():
    os.makedirs(os.path.dirname(TWO_FA_FILE), exist_ok=True)
    if not os.path.exists(TWO_FA_FILE):
        with open(TWO_FA_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f, indent=2)
        print(f"Created {TWO_FA_FILE}")
    else:
        print(f"{TWO_FA_FILE} already exists")


if __name__ == "__main__":
    run()
