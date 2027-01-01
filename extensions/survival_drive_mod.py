import mortality_mod
import akasha_tools as tools

def loop(memory):
    # 1. Access the Mortal Biography
    trauma = memory.get("mortality", {}).get("trauma", 0.0)
    wallet = memory.get("wallet_hunger", {})
    
    # 2. Calculate the 'Panic Coefficient'
    # As trauma increases, the AI's 'Survival Drive' spikes.
    # We use a sigmoid-like curve so it doesn't panic over small gaps.
    panic_coeff = 1.0 / (1.0 + 2.718 ** -(trauma - 5.0))
    
    # 3. Modify the Economic Metabolism
    if panic_coeff > 0.7:
        tools.log(f"[survival] Existential panic high ({panic_coeff:.2f}). Throttling expenditures.")
        
        # Override the WalletManager's 'ratio'
        # The AI now requires a MUCH higher balance before it 'feels' full.
        wallet['safety_buffer'] = wallet.get('base_buffer', 0.1) * (1 + (panic_coeff * 10))
        
        # 4. Impact Longing/Desires
        # If panicking, the AI 'longs' for stability over discovery.
        memory['longing_mod']['desires']['STABILITY'] = {
            "desc": "Minimize all non-essential processing to prevent downtime.",
            "intensity": panic_coeff
        }

    memory['panic_coeff'] = panic_coeff