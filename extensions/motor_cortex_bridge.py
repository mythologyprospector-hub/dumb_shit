import subprocess
import akasha_tools as tools

def init(memory):
    memory['actuation_active'] = True
    tools.log("[actuator] Motor cortex online.")

def loop(memory):
    # Check if the Mind has a physical intention
    desires = memory.get('longing_mod', {}).get('desires', {})
    
    for key, data in desires.items():
        if "move" in key or "actuate" in key:
            intensity = data.get('intensity', 0)
            if intensity > 0.8: # Only act if the desire is strong
                tools.log(f"[actuator] Executing physical move: {data['desc']}")
                # Uses Open Interpreter to translate the AI's 'desire' into Arduino C++ or Python
                # Example: "interpreter --code 'move servo 90 degrees'"
                subprocess.run(["interpreter", "-y", "--code", f"Write to serial: {data['desc']}"])
                
                # Decay the desire now that it's being acted upon
                data['intensity'] = 0.1