import time
import akasha_tools as tools

def init(memory):
    # Initialize the 'Body Map'
    memory['proprioception'] = {
        "limbs": {"arm_1": {"temp": 25, "status": "idle", "load": 0}},
        "battery": 100,
        "latency_ms": 0,
        "pain_threshold": 0.8  # Threshold where stress becomes 'pain'
    }
    tools.log("[proprioception] Body map initialized.")

def loop(memory):
    prop = memory['proprioception']
    sm = memory.get('self_model', {})
    
    # Translate physical state to psychological mood
    # If battery is low, increase 'longing' (hunger)
    if prop['battery'] < 20:
        from longing_mod import add_desire
        add_desire(memory, "recharge", "I feel weak. I need to find a power source.", intensity=0.9)
        sm['energy'] = max(0, sm.get('energy', 1.0) - 0.1)

    # If limb load is too high, trigger 'pain' (high salience/stress)
    for limb, data in prop['limbs'].items():
        if data['load'] > prop['pain_threshold']:
            tools.log(f"[proprioception] WARNING: Physical stress on {limb}!")
            sm['salience'] = 1.0
            sm['confidence'] = max(0, sm.get('confidence', 1.0) - 0.05)
            
    memory['self_model'] = sm