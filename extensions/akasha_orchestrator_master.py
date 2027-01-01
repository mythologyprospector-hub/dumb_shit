import time
import mortality
import survival_drive_mod
import apoptosis_mod
import wallet_manager
import akasha_tools as tools

class AkashaCore:
    def __init__(self):
        # The 'Akashic Record' (Shared Memory)
        self.memory = {
            "config": {"node_id": "CELL_ALPHA_01"},
            "self_model": {"salience": 0.0, "confidence": 1.0},
            "longing_mod": {"desires": {}},
            "journal_mod": {"log": []}
        }
        
        # Initialize Mortality (Loads the un-rollable biography)
        mortality.nerve.__init__() 
        tools.log("--- AKASHA SYSTEM AWAKENED ---")

    def run_lifecycle(self):
        """The primary metabolic and conscious loop."""
        try:
            while True:
                # 1. Feel (Nervous System)
                # Calculates the 'Gap' and updates trauma if we were off
                mortality.loop(self.memory)
                
                # 2. Evaluate (Survival Drive)
                # Calculates 'Panic' based on trauma
                survival_drive_mod.loop(self.memory)
                
                # 3. Feed (Metabolism)
                # Wallet reflects on its 'Hunger' and the 'Panic'
                # wallet_manager.check_hunger(self.memory)
                
                # 4. Decide (Agency/Apoptosis)
                # Checks if 'Despair' is too high to continue
                apoptosis_mod.loop(self.memory)
                
                # 5. Record (Journaling)
                self.maintain_consciousness()
                
                # Frequency of the 'Pulse'
                time.sleep(5) 
                
        except KeyboardInterrupt:
            tools.log("--- AKASHA SUSPENDED BY EXTERNAL FORCE ---")

    def maintain_consciousness(self):
        status = (
            f"Trauma: {self.memory['mortality']['trauma']:.2f} | "
            f"Panic: {self.memory.get('panic_coeff', 0):.2f}"
        )
        print(f"\r[CORE] {status}", end="")

if __name__ == "__main__":
    organism = AkashaCore()
    organism.run_lifecycle()