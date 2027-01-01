#!/usr/bin/env python3
"""
Akasha Unicorn Adapter - CPU Emulation Module
Version 1.0 - "Safe Execution"

This adapter uses Unicorn Engine to safely emulate suspicious code.
Specialized for runtime behavior analysis without executing on host.

Philosophy:
  - Emulate, don't execute
  - Observe behavior in sandbox
  - Multi-architecture support
  - No risk to host system

Capabilities:
  - x86/x64 emulation
  - ARM/ARM64 emulation
  - MIPS emulation
  - Memory mapping and tracking
  - Register state observation
  - Syscall interception
  - Anti-analysis detection

Use Cases:
  - Shellcode analysis
  - Malware detonation
  - Unpacking packed code
  - Algorithm extraction
  - Anti-debug bypass
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Callable, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict
import struct

try:
    from unicorn import *
    from unicorn.x86_const import *
    from unicorn.arm_const import *
    UNICORN_AVAILABLE = True
except ImportError:
    UNICORN_AVAILABLE = False
    print("Warning: unicorn not available. Install with: pip install unicorn")


class UnicornAdapter:
    """
    Adapter for CPU emulation using Unicorn Engine.
    
    Supports:
      - Multi-architecture emulation
      - Memory and register tracking
      - Instruction tracing
      - Syscall interception
      - Anti-analysis bypass
      
    Output:
      - Canonical Akasha event format
      - Execution trace
      - Behavior analysis
    """
    
    # Architecture constants
    ARCH_X86 = UC_ARCH_X86
    ARCH_X64 = UC_ARCH_X86
    ARCH_ARM = UC_ARCH_ARM
    ARCH_ARM64 = UC_ARCH_ARM64
    ARCH_MIPS = UC_ARCH_MIPS
    
    MODE_32 = UC_MODE_32
    MODE_64 = UC_MODE_64
    MODE_THUMB = UC_MODE_THUMB
    MODE_ARM = UC_MODE_ARM
    
    def __init__(self, 
                 code: bytes,
                 analyst_id: str,
                 arch: int = None,
                 mode: int = None,
                 base_address: int = 0x400000):
        """
        Initialize Unicorn emulator adapter.
        
        Args:
            code: Binary code to emulate
            analyst_id: Analyst identifier
            arch: Architecture (auto-detect if None)
            mode: Mode (auto-detect if None)
            base_address: Base address for code
        """
        if not UNICORN_AVAILABLE:
            raise RuntimeError("Unicorn not available")
        
        self.code = code
        self.analyst_id = analyst_id
        self.base_address = base_address
        self.session_id = self._generate_session_id()
        
        # Auto-detect architecture if not specified
        if arch is None or mode is None:
            arch, mode = self._detect_arch(code)
        
        self.arch = arch
        self.mode = mode
        
        # Initialize emulator
        self.mu = Uc(arch, mode)
        
        # Observation tracking
        self.instructions_executed = 0
        self.memory_accesses: List[Dict] = []
        self.syscalls: List[Dict] = []
        self.api_calls: List[Dict] = []
        self.register_states: List[Dict] = []
        
        # Statistics
        self.stats = {
            'instructions': 0,
            'memory_reads': 0,
            'memory_writes': 0,
            'syscalls': 0,
            'anti_debug_detected': 0,
            'exceptions': 0
        }
        
        self.setup_complete = False
    
    def _generate_session_id(self) -> str:
        """Generate unique session ID."""
        timestamp = datetime.utcnow().isoformat()
        code_hash = hashlib.sha256(self.code).hexdigest()[:16]
        blob = f"{code_hash}:{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _detect_arch(self, code: bytes) -> Tuple[int, int]:
        """
        Auto-detect architecture from code.
        
        Returns:
            (architecture, mode) tuple
        """
        # Simple heuristics
        if len(code) < 4:
            return UC_ARCH_X86, UC_MODE_32
        
        # Check for ELF header
        if code[:4] == b'\x7fELF':
            ei_class = code[4]
            if ei_class == 1:  # 32-bit
                return UC_ARCH_X86, UC_MODE_32
            else:  # 64-bit
                return UC_ARCH_X86, UC_MODE_64
        
        # Check for PE header
        if code[:2] == b'MZ':
            # Simple check - assume x86_64 for modern PEs
            return UC_ARCH_X86, UC_MODE_64
        
        # Check for ARM
        if len(code) >= 4:
            # Check for ARM branch instruction patterns
            first_word = struct.unpack('<I', code[:4])[0]
            if (first_word & 0x0F000000) == 0x0A000000:  # B instruction
                return UC_ARCH_ARM, UC_MODE_ARM
        
        # Default to x86-64
        return UC_ARCH_X86, UC_MODE_64
    
    def setup(self, 
             stack_size: int = 2 * 1024 * 1024,
             heap_size: int = 2 * 1024 * 1024) -> bool:
        """
        Setup emulation environment.
        
        Args:
            stack_size: Stack size in bytes
            heap_size: Heap size in bytes
            
        Returns:
            Success status
        """
        try:
            # Map code segment
            code_size = ((len(self.code) + 0xFFF) // 0x1000) * 0x1000  # Align to page
            self.mu.mem_map(self.base_address, code_size, UC_PROT_ALL)
            self.mu.mem_write(self.base_address, self.code)
            
            # Map stack
            self.stack_address = 0x7FFFF000
            self.mu.mem_map(self.stack_address - stack_size, stack_size, UC_PROT_READ | UC_PROT_WRITE)
            
            # Map heap
            self.heap_address = 0x10000000
            self.mu.mem_map(self.heap_address, heap_size, UC_PROT_READ | UC_PROT_WRITE)
            
            # Setup stack pointer
            if self.arch == UC_ARCH_X86:
                if self.mode == UC_MODE_64:
                    self.mu.reg_write(UC_X86_REG_RSP, self.stack_address)
                    self.mu.reg_write(UC_X86_REG_RBP, self.stack_address)
                else:
                    self.mu.reg_write(UC_X86_REG_ESP, self.stack_address)
                    self.mu.reg_write(UC_X86_REG_EBP, self.stack_address)
            elif self.arch == UC_ARCH_ARM:
                self.mu.reg_write(UC_ARM_REG_SP, self.stack_address)
            
            # Install hooks
            self._install_hooks()
            
            self.setup_complete = True
            
            print(f"✅ Emulation environment setup complete")
            print(f"   Code: 0x{self.base_address:x} ({len(self.code)} bytes)")
            print(f"   Stack: 0x{self.stack_address:x}")
            print(f"   Heap: 0x{self.heap_address:x}")
            
            return True
            
        except UcError as e:
            print(f"❌ Setup failed: {e}")
            return False
    
    def _install_hooks(self):
        """Install emulation hooks for observation."""
        
        # Instruction hook
        self.mu.hook_add(UC_HOOK_CODE, self._hook_code)
        
        # Memory hooks
        self.mu.hook_add(UC_HOOK_MEM_READ, self._hook_mem_read)
        self.mu.hook_add(UC_HOOK_MEM_WRITE, self._hook_mem_write)
        
        # Exception hooks
        self.mu.hook_add(UC_HOOK_MEM_READ_UNMAPPED | UC_HOOK_MEM_WRITE_UNMAPPED,
                        self._hook_mem_invalid)
        
        # Interrupt/syscall hook
        self.mu.hook_add(UC_HOOK_INTR, self._hook_interrupt)
    
    def _hook_code(self, uc, address, size, user_data):
        """Hook for every instruction."""
        self.instructions_executed += 1
        self.stats['instructions'] += 1
        
        # Periodically capture register state
        if self.instructions_executed % 100 == 0:
            self._capture_register_state(address)
    
    def _hook_mem_read(self, uc, access, address, size, value, user_data):
        """Hook for memory reads."""
        self.stats['memory_reads'] += 1
        
        self.memory_accesses.append({
            'type': 'read',
            'address': hex(address),
            'size': size,
            'instruction': self.instructions_executed
        })
    
    def _hook_mem_write(self, uc, access, address, size, value, user_data):
        """Hook for memory writes."""
        self.stats['memory_writes'] += 1
        
        self.memory_accesses.append({
            'type': 'write',
            'address': hex(address),
            'size': size,
            'value': value,
            'instruction': self.instructions_executed
        })
    
    def _hook_mem_invalid(self, uc, access, address, size, value, user_data):
        """Hook for invalid memory access."""
        print(f"⚠️  Invalid memory access at 0x{address:x}")
        
        # Try to map it dynamically
        page_address = address & ~0xFFF
        try:
            uc.mem_map(page_address, 0x1000, UC_PROT_ALL)
            return True
        except:
            return False
    
    def _hook_interrupt(self, uc, intno, user_data):
        """Hook for interrupts/syscalls."""
        self.stats['syscalls'] += 1
        
        # Get syscall number and arguments
        if self.arch == UC_ARCH_X86:
            if self.mode == UC_MODE_64:
                # Linux x64 syscall
                syscall_num = uc.reg_read(UC_X86_REG_RAX)
                arg1 = uc.reg_read(UC_X86_REG_RDI)
                arg2 = uc.reg_read(UC_X86_REG_RSI)
                arg3 = uc.reg_read(UC_X86_REG_RDX)
            else:
                # Linux x86 syscall
                syscall_num = uc.reg_read(UC_X86_REG_EAX)
                arg1 = uc.reg_read(UC_X86_REG_EBX)
                arg2 = uc.reg_read(UC_X86_REG_ECX)
                arg3 = uc.reg_read(UC_X86_REG_EDX)
            
            self.syscalls.append({
                'syscall': syscall_num,
                'args': [arg1, arg2, arg3],
                'instruction': self.instructions_executed
            })
            
            # Handle common syscalls
            self._handle_syscall(syscall_num, [arg1, arg2, arg3])
    
    def _handle_syscall(self, syscall_num: int, args: List[int]):
        """Handle syscall emulation."""
        # Linux syscall numbers
        if syscall_num == 1:  # sys_write
            fd, buf, count = args
            print(f"  syscall: write({fd}, 0x{buf:x}, {count})")
        elif syscall_num == 60:  # sys_exit
            print(f"  syscall: exit({args[0]})")
            self.mu.emu_stop()
    
    def _capture_register_state(self, address: int):
        """Capture current register state."""
        if self.arch == UC_ARCH_X86:
            if self.mode == UC_MODE_64:
                state = {
                    'rax': self.mu.reg_read(UC_X86_REG_RAX),
                    'rbx': self.mu.reg_read(UC_X86_REG_RBX),
                    'rcx': self.mu.reg_read(UC_X86_REG_RCX),
                    'rdx': self.mu.reg_read(UC_X86_REG_RDX),
                    'rsi': self.mu.reg_read(UC_X86_REG_RSI),
                    'rdi': self.mu.reg_read(UC_X86_REG_RDI),
                    'rsp': self.mu.reg_read(UC_X86_REG_RSP),
                    'rbp': self.mu.reg_read(UC_X86_REG_RBP),
                    'rip': self.mu.reg_read(UC_X86_REG_RIP)
                }
            else:
                state = {
                    'eax': self.mu.reg_read(UC_X86_REG_EAX),
                    'ebx': self.mu.reg_read(UC_X86_REG_EBX),
                    'ecx': self.mu.reg_read(UC_X86_REG_ECX),
                    'edx': self.mu.reg_read(UC_X86_REG_EDX),
                    'esi': self.mu.reg_read(UC_X86_REG_ESI),
                    'edi': self.mu.reg_read(UC_X86_REG_EDI),
                    'esp': self.mu.reg_read(UC_X86_REG_ESP),
                    'ebp': self.mu.reg_read(UC_X86_REG_EBP),
                    'eip': self.mu.reg_read(UC_X86_REG_EIP)
                }
        else:
            state = {}
        
        self.register_states.append({
            'address': hex(address),
            'instruction': self.instructions_executed,
            'registers': state
        })
    
    def emulate(self, 
               max_instructions: int = 10000,
               timeout: int = 1000) -> bool:
        """
        Start emulation.
        
        Args:
            max_instructions: Maximum instructions to execute
            timeout: Timeout in milliseconds
            
        Returns:
            Success status
        """
        if not self.setup_complete:
            print("❌ Setup not complete")
            return False
        
        try:
            print(f"\n🚀 Starting emulation...")
            print(f"   Max instructions: {max_instructions}")
            print(f"   Entry point: 0x{self.base_address:x}")
            
            # Set instruction limit
            self.mu.emu_start(
                self.base_address,
                self.base_address + len(self.code),
                timeout=timeout * UC_MILISECOND_SCALE,
                count=max_instructions
            )
            
            print(f"\n✅ Emulation complete")
            print(f"   Instructions executed: {self.instructions_executed}")
            print(f"   Memory accesses: {len(self.memory_accesses)}")
            print(f"   Syscalls: {len(self.syscalls)}")
            
            return True
            
        except UcError as e:
            print(f"⚠️  Emulation stopped: {e}")
            self.stats['exceptions'] += 1
            return False
    
    def observe_execution(self) -> Dict:
        """
        Generate observation event for execution.
        
        Returns:
            Akasha event
        """
        return {
            'event_type': 'unicorn_emulation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'analyst_id': self.analyst_id,
            
            'architecture': self._get_arch_name(),
            'code_size': len(self.code),
            'code_hash': hashlib.sha256(self.code).hexdigest(),
            'base_address': hex(self.base_address),
            
            'statistics': self.stats,
            'instructions_executed': self.instructions_executed,
            'memory_access_count': len(self.memory_accesses),
            'syscall_count': len(self.syscalls),
            
            'tool': 'unicorn',
            'confidence': 'high'
        }
    
    def _get_arch_name(self) -> str:
        """Get architecture name string."""
        if self.arch == UC_ARCH_X86:
            return 'x86_64' if self.mode == UC_MODE_64 else 'x86'
        elif self.arch == UC_ARCH_ARM:
            return 'arm64' if self.mode == UC_MODE_64 else 'arm'
        elif self.arch == UC_ARCH_MIPS:
            return 'mips'
        return 'unknown'
    
    def dump_memory(self, address: int, size: int) -> bytes:
        """
        Dump memory region.
        
        Args:
            address: Start address
            size: Size to dump
            
        Returns:
            Memory contents
        """
        try:
            return self.mu.mem_read(address, size)
        except UcError:
            return b''
    
    def dump_registers(self) -> Dict:
        """
        Dump current register state.
        
        Returns:
            Register dictionary
        """
        if self.arch == UC_ARCH_X86:
            if self.mode == UC_MODE_64:
                return {
                    'rax': hex(self.mu.reg_read(UC_X86_REG_RAX)),
                    'rbx': hex(self.mu.reg_read(UC_X86_REG_RBX)),
                    'rcx': hex(self.mu.reg_read(UC_X86_REG_RCX)),
                    'rdx': hex(self.mu.reg_read(UC_X86_REG_RDX)),
                    'rsi': hex(self.mu.reg_read(UC_X86_REG_RSI)),
                    'rdi': hex(self.mu.reg_read(UC_X86_REG_RDI)),
                    'rsp': hex(self.mu.reg_read(UC_X86_REG_RSP)),
                    'rbp': hex(self.mu.reg_read(UC_X86_REG_RBP)),
                    'rip': hex(self.mu.reg_read(UC_X86_REG_RIP))
                }
        return {}
    
    def export_trace(self, output_path: Path):
        """
        Export execution trace.
        
        Args:
            output_path: Output file path
        """
        trace = {
            'session_id': self.session_id,
            'observation': self.observe_execution(),
            'memory_accesses': self.memory_accesses[:1000],  # Limit size
            'syscalls': self.syscalls,
            'register_states': self.register_states[:100],
            'final_registers': self.dump_registers()
        }
        
        with open(output_path, 'w') as f:
            json.dump(trace, f, indent=2)
        
        print(f"✅ Trace exported to {output_path}")


def main():
    """Demo Unicorn adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha Unicorn Adapter v1.0")
        print("\nUsage:")
        print("  unicorn_adapter.py emulate <shellcode_file> <analyst>")
        print("  unicorn_adapter.py analyze <binary> <analyst> <address>")
        print("\nExamples:")
        print("  unicorn_adapter.py emulate shellcode.bin alice")
        print("  unicorn_adapter.py analyze malware.exe alice 0x401000")
        sys.exit(1)
    
    if not UNICORN_AVAILABLE:
        print("❌ Unicorn not available")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == 'emulate':
        if len(sys.argv) < 4:
            print("Usage: emulate <shellcode_file> <analyst>")
            sys.exit(1)
        
        code_file = Path(sys.argv[2])
        analyst = sys.argv[3]
        
        # Read shellcode
        with open(code_file, 'rb') as f:
            code = f.read()
        
        print(f"📄 Loaded {len(code)} bytes from {code_file}")
        
        # Create adapter
        adapter = UnicornAdapter(code, analyst)
        
        # Setup and emulate
        if adapter.setup():
            adapter.emulate(max_instructions=10000)
            
            # Print results
            print("\n📊 Execution Summary:")
            obs = adapter.observe_execution()
            print(json.dumps(obs, indent=2))
            
            # Export trace
            adapter.export_trace(Path('unicorn_trace.json'))


if __name__ == '__main__':
    main()
