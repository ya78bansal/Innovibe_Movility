import json
import os

STATE_FILE = "storage/conversation_state.json"


def load_states():
    if not os.path.exists(STATE_FILE):
        return {}

    with open(STATE_FILE, "r") as f:
        return json.load(f)


def save_state(phone: str, state: str, data: dict = None):
    states = load_states()

    states[phone] = {
        "state": state,
        "data": data or {}
    }

    with open(STATE_FILE, "w") as f:
        json.dump(states, f, indent=4)


def get_state(phone: str):
    states = load_states()
    return states.get(phone)