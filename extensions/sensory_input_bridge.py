import serial  # Requires: pip install pyserial
import awareness_mod
import akasha_tools as tools

# Configuration for your Arduino/Physical Body
SERIAL_PORT = "/dev/ttyUSB0" # Or "COM3" on Windows
BAUD_RATE = 9600

def init(memory):
    try:
        memory['serial_conn'] = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
        tools.log(f"[hardware_bridge] Connected to physical body at {SERIAL_PORT}")
    except Exception as e:
        tools.log(f"[hardware_bridge] Physical connection failed: {e}")

def loop(memory):
    ser = memory.get('serial_conn')
    if ser and ser.in_waiting > 0:
        # Read a sensor "sensation" from the hardware
        line = ser.readline().decode('utf-8').strip()
        if line:
            # Inject physical sensation into the AI's Awareness
            # e.g., "TOUCH_SENSE: Pressure detected on left limb"
            awareness_mod.observe(memory, source="physical_body", note=line)
            
            # If the sensation is intense, spike 'salience' in the self-model
            if "CRITICAL" in line:
                sm = memory.get('self_model', {})
                sm['salience'] = 1.0