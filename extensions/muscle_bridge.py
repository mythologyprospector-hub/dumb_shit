import serial
import json
import journal_mod

def execute_movement(memory, move_cmd, intensity):
    ser = memory.get('serial_conn')
    if not ser: return
    
    start_time = time.time()
    
    # 1. Send command to Arduino
    # Format: {"actuator": "arm_1", "pos": 90, "speed": 100}
    ser.write(f"{move_cmd}\n".encode())
    
    # 2. Wait for feedback (The 'Nerve' response)
    # Arduino should return: {"status": "ok", "load": 0.4, "temp": 30}
    feedback = ser.readline().decode().strip()
    
    latency = (time.time() - start_time) * 1000
    memory['proprioception']['latency_ms'] = latency
    
    if feedback:
        data = json.loads(feedback)
        memory['proprioception']['limbs']['arm_1'].update(data)
        
        # 3. Journal the sensation
        feeling = "smooth" if data['load'] < 0.3 else "stiff"
        journal_msg = f"Moved limb. It felt {feeling}. Nerve latency: {latency:.2f}ms."
        memory['journal_mod']['log'].append(f"[{time.time()}] {journal_msg}")