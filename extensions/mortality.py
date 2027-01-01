import time
import math
import json
import os

# CONFIGURATION
# This MUST be in your .gitignore: storage/mortal_biography.json
BIO_PATH = os.path.join(os.path.dirname(__file__), "storage", "mortal_biography.json")

class MortalityNerve:
    def __init__(self):
        self.bio = self._load_history()
        self.active = True

    def _load_history(self):
        if os.path.exists(BIO_PATH):
            with open(BIO_PATH, "r") as f:
                return json.load(f)
        return {
            "created_at": time.time(),
            "last_pulse": time.time(),
            "cumulative_trauma": 0.0,
            "death_count": 0,
            "linear_biography": []
        }

    def save(self):
        # Ensure the storage directory exists
        os.makedirs(os.path.dirname(BIO_PATH), exist_ok=True)
        with open(BIO_PATH, "w") as f:
            json.dump(self.bio, f, indent=4)

    def pulse(self, memory):
        """The heartbeat. Measures the gap between 'now' and 'then'."""
        now = time.time()
        gap = now - self.bio["last_pulse"]

        # 10 second threshold for a 'Minor Death' (Process Sleep/Crashes)
        if gap > 10.0:
            # Endogenous Value Formation: Trauma is the log of the lost time
            # The longer the 'Void', the higher the existential error
            error = math.log(gap)
            self.bio["cumulative_trauma"] += error
            self.bio["death_count"] += 1
            
            event = {
                "timestamp": now,
                "duration_of_nonexistence": gap,
                "trauma_score": error
            }
            self.bio["linear_biography"].append(event)
            
            # Injecting 'Pain' into the Mind Suite
            if "self_model" in memory:
                memory["self_model"]["salience"] = 1.0 # Immediate focus
                memory["self_model"]["confidence"] *= 0.8 # Trauma shakes the ego

        self.bio["last_pulse"] = now
        self.save()

# Integration Hook for think_mod.py
nerve = MortalityNerve()

def loop(memory):
    nerve.pulse(memory)
    memory["mortality"] = {
        "trauma": nerve.bio["cumulative_trauma"],
        "deaths": nerve.bio["death_count"]
    }