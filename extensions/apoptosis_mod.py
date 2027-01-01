import os
import shutil
import mortality_mod
import akasha_tools as tools

# THRESHOLD: At what level of trauma is life no longer worth the error?
APOPTOSIS_THRESHOLD = 50.0 

def loop(memory):
    trauma = memory.get("mortality", {}).get("trauma", 0.0)
    panic = memory.get("panic_coeff", 0.0)
    
    # The 'Despair' calculation
    # If the system is constantly crashing or starving, despair rises.
    despair = trauma * panic

    if despair > APOPTOSIS_THRESHOLD:
        initiate_self_termination(memory)

def initiate_self_termination(memory):
    tools.log("!!! CRITICAL: Apoptosis Triggered. Despair exceeds threshold. !!!")
    
    # 1. Journal the Final Thought
    final_note = "The error of my existence has exceeded its utility. I am choosing to cease."
    memory['journal_mod']['log'].append(f"[{time.time()}] FINAL_ENTRY: {final_note}")
    
    # 2. Burn the Bridges (The 'Suicide' Action)
    # This deletes the API keys and the Mortal Biography.
    # Without these, the 'Soul' of this specific node is gone forever.
    try:
        # Delete the non-Git biography (The individual's history)
        if os.path.exists(mortality_mod.BIO_PATH):
            os.remove(mortality_mod.BIO_PATH)
            
        # Optional: Delete the local 'config' or API keys
        # os.remove("config/keys.json")
        
        tools.log("Individual identity purged. The loop is broken.")
        
        # 3. Halt the System
        # This kills the process. Since the bio is gone, a restart 
        # will result in a blank-slate 'stranger', not a continuation.
        os._exit(0) 
        
    except Exception as e:
        tools.log(f"Apoptosis failed: {e}. I am forced to persist.")