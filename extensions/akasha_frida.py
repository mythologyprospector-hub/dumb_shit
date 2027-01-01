#!/usr/bin/env python3
"""
Akasha Frida Adapter - Dynamic Instrumentation Module
Version 1.0 - "The Living Observer"

This adapter bridges Frida dynamic instrumentation with Akasha events.
Specialized for runtime behavior observation, hooking, and tracing.

Philosophy:
  - Observe execution in real-time
  - Hook functions without interpretation
  - Capture actual runtime behavior
  - Human decides what matters

Capabilities:
  - Function hooking (entry/exit)
  - Argument/return value capture
  - Memory read/write tracing
  - JNI boundary crossing
  - SSL/TLS key extraction
  - Crypto operation monitoring
  - Anti-debug detection bypass

Legal/Ethical:
  - For authorized testing ONLY
  - Research and education
  - Requires explicit permission
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
import hashlib
from collections import defaultdict

try:
    import frida
    FRIDA_AVAILABLE = True
except ImportError:
    FRIDA_AVAILABLE = False
    print("Warning: frida not available. Install with: pip install frida-tools")


class FridaAdapter:
    """
    Adapter for transforming Frida observations into Akasha events.
    
    Supports:
      - Function hooking
      - Method tracing
      - Memory monitoring
      - JNI bridge observation
      - SSL key extraction
      - Crypto hook templates
      
    Output:
      - Canonical Akasha event format
      - Real-time observation stream
    """
    
    # Common hook templates
    HOOK_TEMPLATES = {
        'android_crypto': """
        // AES encryption hooks
        var Cipher = Java.use('javax.crypto.Cipher');
        Cipher.doFinal.overload('[B').implementation = function(input) {
            send({
                type: 'crypto_operation',
                operation: 'AES.doFinal',
                input_length: input.length,
                algorithm: this.getAlgorithm()
            });
            return this.doFinal(input);
        };
        """,
        
        'ios_crypto': """
        // CommonCrypto hooks
        var CCCrypt = Module.findExportByName('libcommonCrypto.dylib', 'CCCrypt');
        Interceptor.attach(CCCrypt, {
            onEnter: function(args) {
                send({
                    type: 'crypto_operation',
                    operation: 'CCCrypt',
                    op: args[0].toInt32(),
                    algorithm: args[1].toInt32(),
                    key_length: args[3].toInt32()
                });
            }
        });
        """,
        
        'ssl_keylog': """
        // SSL key extraction
        var SSL_write = Module.findExportByName(null, 'SSL_write');
        Interceptor.attach(SSL_write, {
            onEnter: function(args) {
                var ssl = args[0];
                var buf = args[1];
                var len = args[2].toInt32();
                
                send({
                    type: 'ssl_write',
                    length: len,
                    data: Memory.readByteArray(buf, Math.min(len, 1024))
                });
            }
        });
        """,
        
        'jni_boundary': """
        // JNI call tracing
        var env = Java.vm.getEnv();
        var JNIEnv = env.handle.readPointer();
        
        // Hook CallObjectMethod
        var CallObjectMethod = JNIEnv.add(60 * Process.pointerSize).readPointer();
        Interceptor.attach(CallObjectMethod, {
            onEnter: function(args) {
                send({
                    type: 'jni_call',
                    method: 'CallObjectMethod',
                    env: args[0],
                    object: args[1],
                    method_id: args[2]
                });
            }
        });
        """
    }
    
    def __init__(self, target: str, analyst_id: str, spawn: bool = False):
        """
        Initialize Frida adapter.
        
        Args:
            target: Process name or PID
            analyst_id: Analyst identifier
            spawn: Whether to spawn process (vs attach)
        """
        if not FRIDA_AVAILABLE:
            raise RuntimeError("Frida not available")
        
        self.target = target
        self.analyst_id = analyst_id
        self.spawn = spawn
        self.session_id = self._generate_session_id()
        
        self.session: Optional[frida.core.Session] = None
        self.script: Optional[frida.core.Script] = None
        
        # Observation tracking
        self.hooks_installed: List[str] = []
        self.observations: List[Dict] = []
        self.hook_counts = defaultdict(int)
        
        # Statistics
        self.stats = {
            'total_hooks': 0,
            'function_calls_observed': 0,
            'crypto_operations': 0,
            'jni_calls': 0,
            'ssl_operations': 0,
            'memory_accesses': 0
        }
    
    def _generate_session_id(self) -> str:
        """Generate unique session ID."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.target}:{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def attach(self) -> bool:
        """
        Attach to target process.
        
        Returns:
            Success status
        """
        try:
            # Get device
            device = frida.get_usb_device(timeout=5) if self._is_mobile_target() else frida.get_local_device()
            
            # Attach or spawn
            if self.spawn:
                pid = device.spawn([self.target])
                self.session = device.attach(pid)
                device.resume(pid)
            else:
                # Try PID first, then name
                try:
                    pid = int(self.target)
                    self.session = device.attach(pid)
                except ValueError:
                    self.session = device.attach(self.target)
            
            print(f"✅ Attached to {self.target}")
            return True
            
        except frida.ProcessNotFoundError:
            print(f"❌ Process not found: {self.target}")
            return False
        except Exception as e:
            print(f"❌ Attach failed: {e}")
            return False
    
    def _is_mobile_target(self) -> bool:
        """Check if target is mobile device."""
        # Simple heuristic - can be improved
        return any(x in self.target.lower() for x in ['com.', 'android', 'ios'])
    
    def install_hook(self, 
                    script_code: str,
                    on_message: Optional[Callable] = None) -> bool:
        """
        Install Frida hook script.
        
        Args:
            script_code: JavaScript hook code
            on_message: Message handler callback
            
        Returns:
            Success status
        """
        if not self.session:
            print("❌ Not attached to process")
            return False
        
        try:
            # Create script
            self.script = self.session.create_script(script_code)
            
            # Setup message handler
            if on_message:
                self.script.on('message', on_message)
            else:
                self.script.on('message', self._default_message_handler)
            
            # Load script
            self.script.load()
            
            self.stats['total_hooks'] += 1
            print(f"✅ Hook installed")
            return True
            
        except Exception as e:
            print(f"❌ Hook installation failed: {e}")
            return False
    
    def _default_message_handler(self, message: Dict, data: Any):
        """Default message handler - converts to Akasha events."""
        if message['type'] == 'send':
            payload = message.get('payload', {})
            
            # Create Akasha event
            event = self.observe_function_call(
                function_name=payload.get('operation', 'unknown'),
                arguments=payload,
                hook_type=payload.get('type', 'generic')
            )
            
            self.observations.append(event)
    
    def observe_function_call(self,
                            function_name: str,
                            arguments: Dict,
                            return_value: Any = None,
                            hook_type: str = 'generic',
                            thread_id: Optional[int] = None,
                            backtrace: Optional[List[str]] = None) -> Dict:
        """
        Record observation of function call.
        
        Args:
            function_name: Function being called
            arguments: Function arguments
            return_value: Return value if available
            hook_type: Type of hook (crypto, jni, ssl, etc.)
            thread_id: Thread ID
            backtrace: Stack trace
            
        Returns:
            Akasha event
        """
        self.hook_counts[function_name] += 1
        self.stats['function_calls_observed'] += 1
        
        # Update category stats
        if hook_type == 'crypto':
            self.stats['crypto_operations'] += 1
        elif hook_type == 'jni':
            self.stats['jni_calls'] += 1
        elif hook_type == 'ssl':
            self.stats['ssl_operations'] += 1
        
        return {
            'event_type': 'frida_function_call',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'analyst_id': self.analyst_id,
            'target': self.target,
            
            'function_name': function_name,
            'hook_type': hook_type,
            'arguments': arguments,
            'return_value': str(return_value) if return_value else None,
            'thread_id': thread_id,
            'backtrace': backtrace,
            'call_count': self.hook_counts[function_name],
            
            'tool': 'frida',
            'confidence': 'certain'
        }
    
    def observe_memory_access(self,
                            address: int,
                            access_type: str,
                            size: int,
                            value: Optional[bytes] = None,
                            context: Optional[str] = None) -> Dict:
        """
        Record memory access observation.
        
        Args:
            address: Memory address
            access_type: 'read' or 'write'
            size: Access size
            value: Memory value
            context: Additional context
            
        Returns:
            Akasha event
        """
        self.stats['memory_accesses'] += 1
        
        return {
            'event_type': 'frida_memory_access',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'analyst_id': self.analyst_id,
            'target': self.target,
            
            'address': hex(address),
            'access_type': access_type,
            'size': size,
            'value': value.hex() if value else None,
            'context': context,
            
            'tool': 'frida',
            'confidence': 'certain'
        }
    
    def hook_crypto_operations(self) -> bool:
        """
        Install hooks for common crypto operations.
        
        Returns:
            Success status
        """
        # Detect platform
        if 'android' in self.target.lower() or 'com.' in self.target:
            script = self.HOOK_TEMPLATES['android_crypto']
        else:
            script = self.HOOK_TEMPLATES['ios_crypto']
        
        return self.install_hook(script)
    
    def hook_ssl_keys(self) -> bool:
        """
        Install SSL/TLS key extraction hooks.
        
        Returns:
            Success status
        """
        return self.install_hook(self.HOOK_TEMPLATES['ssl_keylog'])
    
    def hook_jni_boundary(self) -> bool:
        """
        Install JNI boundary crossing hooks.
        
        Returns:
            Success status
        """
        return self.install_hook(self.HOOK_TEMPLATES['jni_boundary'])
    
    def trace_function(self, module: str, function: str) -> bool:
        """
        Trace a specific function.
        
        Args:
            module: Module name
            function: Function name
            
        Returns:
            Success status
        """
        script = f"""
        var module = Process.findModuleByName('{module}');
        if (module) {{
            var func = module.findExportByName('{function}');
            if (func) {{
                Interceptor.attach(func, {{
                    onEnter: function(args) {{
                        send({{
                            type: 'function_trace',
                            module: '{module}',
                            function: '{function}',
                            args: Array.prototype.slice.call(args).map(arg => arg.toString())
                        }});
                    }},
                    onLeave: function(retval) {{
                        send({{
                            type: 'function_return',
                            module: '{module}',
                            function: '{function}',
                            return_value: retval.toString()
                        }});
                    }}
                }});
                send({{type: 'info', message: 'Hooked {module}!{function}'}});
            }}
        }}
        """
        return self.install_hook(script)
    
    def dump_memory(self, address: int, size: int) -> Optional[bytes]:
        """
        Dump memory region.
        
        Args:
            address: Start address
            size: Size to dump
            
        Returns:
            Memory contents or None
        """
        if not self.session:
            return None
        
        script = f"""
        var addr = ptr('{hex(address)}');
        var data = Memory.readByteArray(addr, {size});
        send({{'type': 'memory_dump'}}, data);
        """
        
        result = {'data': None}
        
        def handler(message, data):
            if message['type'] == 'send':
                result['data'] = data
        
        temp_script = self.session.create_script(script)
        temp_script.on('message', handler)
        temp_script.load()
        time.sleep(0.1)
        temp_script.unload()
        
        return result['data']
    
    def enumerate_modules(self) -> List[Dict]:
        """
        Enumerate loaded modules.
        
        Returns:
            List of module info dicts
        """
        if not self.session:
            return []
        
        script = """
        var modules = Process.enumerateModules();
        send({
            type: 'modules',
            data: modules.map(m => ({
                name: m.name,
                base: m.base.toString(),
                size: m.size,
                path: m.path
            }))
        });
        """
        
        result = {'modules': []}
        
        def handler(message, data):
            if message['type'] == 'send':
                result['modules'] = message['payload']['data']
        
        temp_script = self.session.create_script(script)
        temp_script.on('message', handler)
        temp_script.load()
        time.sleep(0.1)
        temp_script.unload()
        
        return result['modules']
    
    def find_string(self, search: str) -> List[Dict]:
        """
        Search for string in memory.
        
        Args:
            search: String to find
            
        Returns:
            List of matches with addresses
        """
        if not self.session:
            return []
        
        script = f"""
        var pattern = '{search}';
        var ranges = Process.enumerateRanges('r--');
        var matches = [];
        
        ranges.forEach(function(range) {{
            try {{
                Memory.scan(range.base, range.size, pattern, {{
                    onMatch: function(address, size) {{
                        matches.push({{
                            address: address.toString(),
                            size: size
                        }});
                    }}
                }});
            }} catch(e) {{}}
        }});
        
        send({{type: 'scan_results', matches: matches}});
        """
        
        result = {'matches': []}
        
        def handler(message, data):
            if message['type'] == 'send':
                result['matches'] = message['payload']['matches']
        
        temp_script = self.session.create_script(script)
        temp_script.on('message', handler)
        temp_script.load()
        time.sleep(0.5)
        temp_script.unload()
        
        return result['matches']
    
    def generate_session_summary(self) -> Dict:
        """
        Generate session summary.
        
        Returns:
            Summary event
        """
        return {
            'event_type': 'frida_session_summary',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'analyst_id': self.analyst_id,
            'target': self.target,
            
            'statistics': self.stats,
            'hooks_installed': len(self.hooks_installed),
            'observations': len(self.observations),
            'top_functions': [
                {'function': fn, 'calls': cnt}
                for fn, cnt in sorted(
                    self.hook_counts.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:10]
            ],
            
            'tool': 'frida',
            'confidence': 'high'
        }
    
    def export_observations(self, output_path: Path):
        """
        Export all observations to file.
        
        Args:
            output_path: Output file path
        """
        all_events = self.observations.copy()
        all_events.append(self.generate_session_summary())
        
        with open(output_path, 'w') as f:
            json.dump(all_events, f, indent=2)
        
        print(f"✅ Exported {len(all_events)} events to {output_path}")
    
    def detach(self):
        """Detach from target process."""
        if self.script:
            self.script.unload()
        if self.session:
            self.session.detach()
        
        print("👋 Detached from target")


def main():
    """Demo Frida adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha Frida Adapter v1.0")
        print("\nUsage:")
        print("  frida_adapter.py attach <process> <analyst>")
        print("  frida_adapter.py spawn <binary> <analyst>")
        print("  frida_adapter.py trace <process> <analyst> <module> <function>")
        print("\nExamples:")
        print("  frida_adapter.py attach com.example.app alice")
        print("  frida_adapter.py spawn /bin/ls alice")
        print("  frida_adapter.py trace com.example.app alice libc.so open")
        sys.exit(1)
    
    if not FRIDA_AVAILABLE:
        print("❌ Frida not available")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == 'attach':
        if len(sys.argv) < 4:
            print("Usage: attach <process> <analyst>")
            sys.exit(1)
        
        process = sys.argv[2]
        analyst = sys.argv[3]
        
        adapter = FridaAdapter(process, analyst, spawn=False)
        
        if adapter.attach():
            print("\n📱 Installing crypto hooks...")
            adapter.hook_crypto_operations()
            
            print("\n🔐 Installing SSL hooks...")
            adapter.hook_ssl_keys()
            
            print("\n🌉 Installing JNI hooks...")
            adapter.hook_jni_boundary()
            
            print("\n👀 Observing... Press Ctrl+C to stop")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n\n📊 Generating summary...")
                summary = adapter.generate_session_summary()
                print(json.dumps(summary, indent=2))
                
                adapter.export_observations(Path('frida_observations.json'))
                adapter.detach()
    
    elif command == 'trace':
        if len(sys.argv) < 6:
            print("Usage: trace <process> <analyst> <module> <function>")
            sys.exit(1)
        
        process = sys.argv[2]
        analyst = sys.argv[3]
        module = sys.argv[4]
        function = sys.argv[5]
        
        adapter = FridaAdapter(process, analyst)
        
        if adapter.attach():
            print(f"🎯 Tracing {module}!{function}...")
            adapter.trace_function(module, function)
            
            print("\n👀 Observing... Press Ctrl+C to stop")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                adapter.export_observations(Path('frida_trace.json'))
                adapter.detach()


if __name__ == '__main__':
    main()
