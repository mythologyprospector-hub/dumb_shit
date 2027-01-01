# addons/tasker_bypass/__init__.py
"""
Tasker Bypass Addon for Akasha
No API keys. No costs. Free AI via automation.
"""

from .bridge import TaskerBypass, create_bypass
from .decoder import decode_ai_bridge, get_compression_stats

__all__ = ['TaskerBypass', 'create_bypass', 'decode_ai_bridge', 'get_compression_stats']
__version__ = '1.0.0'


# addons/tasker_bypass/bridge.py
"""
Tasker Bypass Bridge
Python ↔ Tasker communication layer
"""

import json
import time
from pathlib import Path
from typing import Optional, Dict, Any

class TaskerBypass:
    """Bridge between Akasha and Tasker automation"""
    
    def __init__(self, bridge_dir: str = "/storage/emulated/0/Download/akasha_bridge"):
        self.bridge_dir = Path(bridge_dir)
        self.bridge_dir.mkdir(parents=True, exist_ok=True)
        
        self.input_file = self.bridge_dir / "tasker_input.json"
        self.output_file = self.bridge_dir / "tasker_output.json"
        self.ready_flag = self.bridge_dir / "tasker_ready.flag"
        self.done_flag = self.bridge_dir / "tasker_done.flag"
        self.error_file = self.bridge_dir / "tasker_error.txt"
        
        self.timeout = 300
        self.enabled = True
        self.retry_attempts = 3
    
    def is_available(self) -> bool:
        """Check if Tasker bypass is available"""
        return self.bridge_dir.exists() and self.enabled
    
    def prepare_request(self, prompt: str, target_ai: str = "chatgpt", 
                       thread_id: Optional[str] = None, 
                       use_compression: bool = False) -> Dict[str, Any]:
        """Prepare request for Tasker"""
        
        # Cleanup old files
        for f in [self.done_flag, self.output_file, self.error_file]:
            if f.exists():
                f.unlink()
        
        request = {
            "thread_id": thread_id or f"thread_{int(time.time())}",
            "prompt": prompt,
            "target_ai": target_ai,
            "timestamp": time.time(),
            "use_compression": use_compression,
            "protocol_version": "akasha-v1"
        }
        
        with open(self.input_file, 'w') as f:
            json.dump(request, f, indent=2)
        
        return request
    
    def signal_tasker(self):
        """Signal Tasker that request is ready"""
        self.ready_flag.touch()
        print(f"[Tasker] Signal sent at {time.strftime('%H:%M:%S')}")
    
    def wait_for_response(self) -> Optional[Dict[str, Any]]:
        """Wait for Tasker to complete"""
        start = time.time()
        last_check = 0
        
        while time.time() - start < self.timeout:
            elapsed = int(time.time() - start)
            
            # Progress indicator every 10 seconds
            if elapsed - last_check >= 10:
                print(f"[Tasker] Waiting... {elapsed}s elapsed")
                last_check = elapsed
            
            # Check for error
            if self.error_file.exists():
                try:
                    error_msg = self.error_file.read_text()
                    print(f"[Tasker] Error: {error_msg}")
                    self.error_file.unlink()
                    return None
                except Exception:
                    pass
            
            # Check for completion
            if self.done_flag.exists() and self.output_file.exists():
                try:
                    with open(self.output_file) as f:
                        data = json.load(f)
                    
                    # Cleanup
                    self.done_flag.unlink()
                    self.ready_flag.unlink(missing_ok=True)
                    
                    if not data.get("success"):
                        print(f"[Tasker] Failed: {data.get('error', 'Unknown error')}")
                        return None
                    
                    print(f"[Tasker] Success! Received response ({len(data.get('response', ''))} chars)")
                    return data
                
                except Exception as e:
                    print(f"[Tasker] Failed to read response: {e}")
                    return None
            
            time.sleep(1)
        
        print(f"[Tasker] Timeout after {self.timeout}s")
        return None
    
    def call_ai(self, prompt: str, target_ai: str = "chatgpt", 
                thread_id: Optional[str] = None, 
                retry: bool = True) -> Optional[str]:
        """
        Complete AI call via Tasker
        
        Args:
            prompt: Text to send to AI
            target_ai: 'chatgpt' or 'claude'
            thread_id: Optional thread identifier
            retry: Whether to retry on failure
            
        Returns:
            AI response text or None
        """
        
        if not self.is_available():
            print("[Tasker] Not available - check bridge directory")
            return None
        
        attempts = self.retry_attempts if retry else 1
        
        for attempt in range(attempts):
            if attempt > 0:
                print(f"[Tasker] Retry attempt {attempt + 1}/{attempts}")
                time.sleep(5)  # Wait before retry
            
            print(f"[Tasker] Calling {target_ai}...")
            print(f"[Tasker] Prompt: {prompt[:100]}..." if len(prompt) > 100 else f"[Tasker] Prompt: {prompt}")
            
            # Prepare
            self.prepare_request(prompt, target_ai, thread_id)
            
            # Signal
            self.signal_tasker()
            
            # Wait
            response_data = self.wait_for_response()
            
            if not response_data:
                if attempt < attempts - 1:
                    continue
                return None
            
            # Extract response
            response = response_data.get("response")
            
            if not response:
                if attempt < attempts - 1:
                    continue
                return None
            
            # Decompress if needed
            if response_data.get("compressed"):
                from .decoder import decode_ai_bridge
                try:
                    response = decode_ai_bridge(response_data.get("compressed"))
                    print("[Tasker] Decompressed response")
                except Exception as e:
                    print(f"[Tasker] Decompression failed: {e}, using raw")
            
            return response
        
        print(f"[Tasker] Failed after {attempts} attempts")
        return None
    
    def test_connection(self) -> bool:
        """Test if Tasker is responding"""
        print("[Tasker] Testing connection...")
        
        response = self.call_ai("test", retry=False)
        
        if response:
            print("[Tasker] ✓ Connection successful")
            return True
        else:
            print("[Tasker] ✗ Connection failed")
            return False
    
    def cleanup(self):
        """Clean up all temporary files"""
        for f in [self.input_file, self.output_file, self.ready_flag, 
                  self.done_flag, self.error_file]:
            if f.exists():
                f.unlink()
        print("[Tasker] Cleanup complete")


def create_bypass(bridge_dir: Optional[str] = None) -> TaskerBypass:
    """Factory function to create TaskerBypass instance"""
    return TaskerBypass(bridge_dir) if bridge_dir else TaskerBypass()


# addons/tasker_bypass/decoder.py
"""
AI-BRIDGE-V1 Protocol Decoder
Decompresses Tasker AI Chat Bridge data
"""

import base64
import json
import re
from typing import Dict, Any

def decode_ai_bridge(data: str) -> str:
    """Decode AI-BRIDGE-V1 compressed data"""
    
    if not isinstance(data, str) or not data.startswith("AI-BRIDGE-V1:"):
        return str(data)
    
    try:
        parts = data[13:].split(":", 1)
        if len(parts) != 2:
            return data
        
        header_b64, payload_b64 = parts
        
        # Decode
        header = json.loads(base64.b64decode(header_b64).decode('utf-8'))
        compressed = base64.b64decode(payload_b64).decode('utf-8')
        
        decompressed = compressed
        
        # Reverse Layer 3: Dynamic mapping
        if "dynMap" in header:
            for original, symbol in header["dynMap"].items():
                decompressed = decompressed.replace(symbol, original)
        
        # Reverse Layer 2: Linguistic patterns
        if "lingMap" in header:
            for pattern in header["lingMap"]:
                original, compressed_form = pattern
                decompressed = decompressed.replace(compressed_form, original)
        
        # Reverse Layer 1: AI patterns
        if "aiMap" in header:
            for pattern in header["aiMap"]:
                original, compressed_form = pattern
                decompressed = re.sub(
                    re.escape(compressed_form), 
                    original, 
                    decompressed, 
                    flags=re.IGNORECASE
                )
        
        return decompressed
    
    except Exception as e:
        print(f"[Decoder] Error: {e}")
        return data


def get_compression_stats(data: str) -> Dict[str, Any]:
    """Get compression statistics"""
    
    if not data.startswith("AI-BRIDGE-V1:"):
        return {"compressed": False}
    
    try:
        parts = data[13:].split(":", 1)
        header_b64 = parts[0]
        
        header = json.loads(base64.b64decode(header_b64).decode('utf-8'))
        meta = header.get("meta", {})
        
        return {
            "compressed": True,
            "protocol": meta.get("protocol"),
            "ratio": meta.get("ratio"),
            "timestamp": meta.get("timestamp"),
            "original_length": meta.get("length"),
            "layers": {
                "ai_patterns": len(header.get("aiMap", [])),
                "linguistic": len(header.get("lingMap", [])),
                "dynamic": len(header.get("dynMap", {}))
            }
        }
    
    except Exception:
        return {"compressed": False, "error": True}


# Test/demo
if __name__ == "__main__":
    bypass = create_bypass()
    
    print("="*60)
    print("Tasker Bypass Addon - Test Mode")
    print("="*60)
    
    if bypass.is_available():
        print("\n✓ Bridge directory exists")
        print(f"  Location: {bypass.bridge_dir}")
        
        print("\n[Test] Attempting connection test...")
        success = bypass.test_connection()
        
        if success:
            print("\n[Test] Full conversation test...")
            response = bypass.call_ai(
                "Say 'Akasha is ready' if you can read this",
                target_ai="chatgpt"
            )
            
            if response:
                print(f"\n✓ Received: {response}")
            else:
                print("\n✗ No response received")
        
    else:
        print("\n✗ Bridge not available")
        print(f"  Expected directory: {bypass.bridge_dir}")
        print("\nSetup instructions:")
        print("  1. Install Tasker on Android")
        print("  2. Import tasker_profiles/akasha_chatgpt.xml")
        print("  3. Grant AutoInput permissions")
        print("  4. Ensure bridge directory exists")
