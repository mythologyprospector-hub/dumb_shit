#!/usr/bin/env python3
"""
Akasha Volatility Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms Volatility memory forensics into Akasha events.
Specialized for RAM analysis, process discovery, and artifact extraction.

Philosophy:
  - Ground truth from physical memory
  - No speculation about deleted data
  - Captures runtime state as-is
  - Human remains in control loop

Architecture:
  - Parses Volatility plugin outputs
  - Correlates memory artifacts
  - Produces canonical Akasha events
  - Zero coupling to Volatility internals

Legal/Ethical Posture:
  - READ-ONLY analysis of memory dumps
  - No live system manipulation
  - No interpretation of intent
  - Pure state documentation
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Iterator, Set, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict, Counter


class VolatilityAdapter:
    """
    Adapter for transforming Volatility memory forensics into Akasha events.
    
    Supports analysis of:
      - Process listings (pslist, psscan, pstree)
      - Network connections (netscan, connections, sockets)
      - Loaded modules (ldrmodules, modscan)
      - Registry hives (hivelist, printkey)
      - File handles (handles, filescan)
      - Code injection (malfind, hollowfind)
      - Malware artifacts (svcscan, cmdline, envars)
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    # Suspicious indicators (descriptive only)
    SUSPICIOUS_INDICATORS = {
        'injected_code': {
            'VadS', 'PAGE_EXECUTE_READWRITE', 'Disabled', 'MZ',
            'PE signature', 'injected'
        },
        'hidden_process': {
            'DKOM', 'unlinked', 'hidden', 'rootkit'
        },
        'suspicious_dll': {
            'temp', 'appdata', 'recycler', 'perfc'
        },
        'suspicious_network': {
            'ESTABLISHED', 'suspicious', 'unknown'
        },
        'persistence': {
            'Run', 'RunOnce', 'Startup', 'Service', 'Task'
        }
    }
    
    def __init__(self,
                 memory_dump: str,
                 analyst_id: str,
                 case_id: Optional[str] = None):
        """
        Initialize the Volatility adapter.
        
        Args:
            memory_dump: Path to memory dump file
            analyst_id: ID of human analyst (for provenance)
            case_id: Case identifier if applicable
        """
        self.memory_dump = Path(memory_dump)
        self.analyst_id = analyst_id
        self.case_id = case_id or "untitled"
        self.session_id = self._generate_session_id()
        
        # Memory image metadata
        self.dump_hash = self._calculate_hash()
        self.profile = None  # e.g., Win7SP1x64
        self.kdbg = None     # Kernel debug block address
        self.dtb = None      # Directory table base
        
        # Observed artifacts
        self.processes: Dict[int, Dict] = {}  # PID -> process info
        self.network_connections: List[Dict] = []
        self.modules: List[Dict] = []
        self.registry_keys: List[Dict] = []
        self.handles: List[Dict] = []
        self.injections: List[Dict] = []
        
        # Statistics
        self.stats = {
            'total_processes': 0,
            'hidden_processes': 0,
            'injected_processes': 0,
            'network_connections': 0,
            'suspicious_modules': 0,
            'registry_keys': 0,
            'file_handles': 0
        }
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.memory_dump}:{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _calculate_hash(self) -> str:
        """Calculate SHA256 hash of memory dump."""
        if not self.memory_dump.exists():
            return "unknown"
        
        sha256 = hashlib.sha256()
        # Only hash first 1MB for speed
        with open(self.memory_dump, 'rb') as f:
            sha256.update(f.read(1024 * 1024))
        return sha256.hexdigest()
    
    def observe_process(self,
                       pid: int,
                       name: str,
                       ppid: int,
                       offset: str,
                       create_time: Optional[str] = None,
                       exit_time: Optional[str] = None,
                       threads: int = 0,
                       handles: int = 0,
                       is_hidden: bool = False,
                       is_injected: bool = False,
                       command_line: Optional[str] = None,
                       path: Optional[str] = None) -> Dict:
        """
        Record observation of a process in memory.
        
        Args:
            pid: Process ID
            name: Process name
            ppid: Parent process ID
            offset: Physical offset in memory
            create_time: Process creation time
            exit_time: Process exit time if terminated
            threads: Number of threads
            handles: Number of handles
            is_hidden: Whether process appears hidden
            is_injected: Whether process shows injection
            command_line: Command line arguments
            path: Full path to executable
            
        Returns:
            Akasha event dictionary
        """
        # Determine if suspicious
        suspicious_flags = []
        if is_hidden:
            suspicious_flags.append('hidden')
        if is_injected:
            suspicious_flags.append('injected')
        if name.lower() in ['svchost.exe', 'lsass.exe', 'csrss.exe']:
            # Common impersonation targets
            if path and 'system32' not in path.lower():
                suspicious_flags.append('wrong_path')
        
        event = {
            'event_type': 'volatility_process_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Process details
            'pid': pid,
            'name': name,
            'ppid': ppid,
            'offset': offset,
            'create_time': create_time,
            'exit_time': exit_time,
            'threads': threads,
            'handles': handles,
            'command_line': command_line,
            'path': path,
            
            # Flags
            'is_hidden': is_hidden,
            'is_injected': is_injected,
            'suspicious_flags': suspicious_flags,
            
            # Memory context
            'dump_hash': self.dump_hash,
            
            # Metadata
            'tool': 'volatility',
            'observation_type': 'memory_forensics'
        }
        
        # Store for correlation
        self.processes[pid] = event
        self.stats['total_processes'] += 1
        
        if is_hidden:
            self.stats['hidden_processes'] += 1
        if is_injected:
            self.stats['injected_processes'] += 1
        
        return event
    
    def observe_network_connection(self,
                                  protocol: str,
                                  local_addr: str,
                                  local_port: int,
                                  remote_addr: str,
                                  remote_port: int,
                                  state: str,
                                  pid: int,
                                  owner: Optional[str] = None,
                                  create_time: Optional[str] = None) -> Dict:
        """
        Record observation of network connection.
        
        Args:
            protocol: Protocol (TCP, UDP, etc.)
            local_addr: Local IP address
            local_port: Local port
            remote_addr: Remote IP address
            remote_port: Remote port
            state: Connection state
            pid: Owning process ID
            owner: Process name
            create_time: Connection creation time
            
        Returns:
            Akasha event dictionary
        """
        # Check for suspicious patterns
        suspicious = []
        if remote_port in [4444, 5555, 6666, 8080, 31337]:
            suspicious.append('suspicious_port')
        if state == 'ESTABLISHED' and remote_addr not in ['127.0.0.1']:
            suspicious.append('active_external')
        
        event = {
            'event_type': 'volatility_network_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Connection details
            'protocol': protocol,
            'local_addr': local_addr,
            'local_port': local_port,
            'remote_addr': remote_addr,
            'remote_port': remote_port,
            'state': state,
            'pid': pid,
            'owner': owner,
            'create_time': create_time,
            'suspicious_flags': suspicious,
            
            # Memory context
            'dump_hash': self.dump_hash,
            
            # Metadata
            'tool': 'volatility',
            'observation_type': 'memory_forensics'
        }
        
        self.network_connections.append(event)
        self.stats['network_connections'] += 1
        
        return event
    
    def observe_module(self,
                      base: str,
                      size: int,
                      name: str,
                      path: str,
                      pid: Optional[int] = None,
                      is_suspicious: bool = False,
                      load_count: int = 0) -> Dict:
        """
        Record observation of a loaded module (DLL).
        
        Args:
            base: Base address
            size: Module size
            name: Module name
            path: Full path to module
            pid: Process ID if user-mode module
            is_suspicious: Whether module appears suspicious
            load_count: Load count
            
        Returns:
            Akasha event dictionary
        """
        # Check for suspicious indicators
        suspicious_flags = []
        path_lower = path.lower()
        
        if any(x in path_lower for x in ['temp', 'appdata', 'recycler']):
            suspicious_flags.append('suspicious_path')
        if not path_lower.endswith('.dll') and not path_lower.endswith('.sys'):
            suspicious_flags.append('unusual_extension')
        if is_suspicious:
            suspicious_flags.append('volatility_flagged')
        
        event = {
            'event_type': 'volatility_module_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Module details
            'base': base,
            'size': size,
            'name': name,
            'path': path,
            'pid': pid,
            'load_count': load_count,
            'suspicious_flags': suspicious_flags,
            
            # Memory context
            'dump_hash': self.dump_hash,
            
            # Metadata
            'tool': 'volatility',
            'observation_type': 'memory_forensics'
        }
        
        self.modules.append(event)
        
        if suspicious_flags:
            self.stats['suspicious_modules'] += 1
        
        return event
    
    def observe_code_injection(self,
                              pid: int,
                              process_name: str,
                              address: str,
                              vad_tag: str,
                              protection: str,
                              hexdump: Optional[str] = None,
                              disasm: Optional[str] = None) -> Dict:
        """
        Record observation of potential code injection.
        
        Args:
            pid: Process ID
            process_name: Process name
            address: Injection address
            vad_tag: VAD tag (memory region type)
            protection: Memory protection (e.g., PAGE_EXECUTE_READWRITE)
            hexdump: Hex dump of suspicious region
            disasm: Disassembly of suspicious code
            
        Returns:
            Akasha event dictionary
        """
        # Analyze injection characteristics
        characteristics = []
        if 'EXECUTE' in protection and 'WRITE' in protection:
            characteristics.append('rwx_memory')
        if 'VadS' in vad_tag:
            characteristics.append('private_memory')
        if hexdump and hexdump.startswith('4d5a'):  # MZ header
            characteristics.append('pe_header')
        
        event = {
            'event_type': 'volatility_injection_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Injection details
            'pid': pid,
            'process_name': process_name,
            'address': address,
            'vad_tag': vad_tag,
            'protection': protection,
            'characteristics': characteristics,
            
            # Evidence
            'hexdump': hexdump[:128] if hexdump else None,  # First 128 chars
            'disasm': disasm[:256] if disasm else None,     # First 256 chars
            
            # Memory context
            'dump_hash': self.dump_hash,
            
            # Metadata
            'tool': 'volatility',
            'plugin': 'malfind',
            'observation_type': 'memory_forensics'
        }
        
        self.injections.append(event)
        
        # Mark process as injected
        if pid in self.processes:
            self.processes[pid]['is_injected'] = True
        
        return event
    
    def observe_registry_key(self,
                           hive_offset: str,
                           key_path: str,
                           last_write: Optional[str] = None,
                           values: Optional[List[Dict]] = None) -> Dict:
        """
        Record observation of registry key.
        
        Args:
            hive_offset: Hive offset in memory
            key_path: Full registry key path
            last_write: Last write time
            values: List of registry values
            
        Returns:
            Akasha event dictionary
        """
        # Check for persistence mechanisms
        persistence_flags = []
        key_lower = key_path.lower()
        
        if 'run' in key_lower or 'startup' in key_lower:
            persistence_flags.append('autorun')
        if 'service' in key_lower:
            persistence_flags.append('service')
        if 'task' in key_lower:
            persistence_flags.append('scheduled_task')
        
        event = {
            'event_type': 'volatility_registry_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Registry details
            'hive_offset': hive_offset,
            'key_path': key_path,
            'last_write': last_write,
            'values': values or [],
            'persistence_flags': persistence_flags,
            
            # Memory context
            'dump_hash': self.dump_hash,
            
            # Metadata
            'tool': 'volatility',
            'observation_type': 'memory_forensics'
        }
        
        self.registry_keys.append(event)
        self.stats['registry_keys'] += 1
        
        return event
    
    def observe_handle(self,
                      pid: int,
                      handle_value: str,
                      object_type: str,
                      name: str,
                      access: Optional[str] = None) -> Dict:
        """
        Record observation of file/object handle.
        
        Args:
            pid: Process ID
            handle_value: Handle value
            object_type: Type of object (File, Key, Mutant, etc.)
            name: Object name/path
            access: Access rights
            
        Returns:
            Akasha event dictionary
        """
        event = {
            'event_type': 'volatility_handle_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Handle details
            'pid': pid,
            'handle_value': handle_value,
            'object_type': object_type,
            'name': name,
            'access': access,
            
            # Memory context
            'dump_hash': self.dump_hash,
            
            # Metadata
            'tool': 'volatility',
            'observation_type': 'memory_forensics'
        }
        
        self.handles.append(event)
        
        if object_type == 'File':
            self.stats['file_handles'] += 1
        
        return event
    
    def parse_pslist_output(self, text: str) -> List[Dict]:
        """
        Parse Volatility pslist output.
        
        Expected format:
        Offset(V)  Name                    PID   PPID   Thds     Hnds   Sess  Wow64 Start                          Exit
        
        Args:
            text: pslist output text
            
        Returns:
            List of Akasha events
        """
        events = []
        lines = text.strip().split('\n')
        
        for line in lines[2:]:  # Skip header lines
            parts = re.split(r'\s{2,}', line.strip())
            if len(parts) >= 8:
                try:
                    event = self.observe_process(
                        pid=int(parts[2]),
                        name=parts[1],
                        ppid=int(parts[3]),
                        offset=parts[0],
                        threads=int(parts[4]),
                        handles=int(parts[5]),
                        create_time=parts[8] if len(parts) > 8 else None
                    )
                    events.append(event)
                except (ValueError, IndexError):
                    continue
        
        return events
    
    def parse_netscan_output(self, text: str) -> List[Dict]:
        """
        Parse Volatility netscan output.
        
        Expected format:
        Offset(P)  Proto    Local Address      Foreign Address    State        Pid      Owner
        
        Args:
            text: netscan output text
            
        Returns:
            List of Akasha events
        """
        events = []
        lines = text.strip().split('\n')
        
        for line in lines[1:]:  # Skip header
            parts = re.split(r'\s{2,}', line.strip())
            if len(parts) >= 6:
                try:
                    local = parts[2].split(':')
                    remote = parts[3].split(':')
                    
                    event = self.observe_network_connection(
                        protocol=parts[1],
                        local_addr=local[0] if len(local) > 0 else '',
                        local_port=int(local[1]) if len(local) > 1 else 0,
                        remote_addr=remote[0] if len(remote) > 0 else '',
                        remote_port=int(remote[1]) if len(remote) > 1 else 0,
                        state=parts[4],
                        pid=int(parts[5]),
                        owner=parts[6] if len(parts) > 6 else None
                    )
                    events.append(event)
                except (ValueError, IndexError):
                    continue
        
        return events
    
    def generate_session_summary(self) -> Dict:
        """
        Generate summary of the memory analysis session.
        
        Returns:
            Session summary dictionary
        """
        # Analyze process tree depth
        max_depth = 0
        for pid, proc in self.processes.items():
            depth = 0
            current_pid = pid
            visited = set()
            
            while current_pid != 0 and current_pid not in visited:
                visited.add(current_pid)
                parent = None
                for p_pid, p_proc in self.processes.items():
                    if p_pid == proc.get('ppid'):
                        parent = p_proc
                        break
                
                if parent:
                    current_pid = parent.get('ppid', 0)
                    depth += 1
                else:
                    break
            
            max_depth = max(max_depth, depth)
        
        # Find most connected processes
        connection_counts = Counter()
        for conn in self.network_connections:
            connection_counts[conn['pid']] += 1
        
        summary = {
            'event_type': 'volatility_session_summary',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Memory dump metadata
            'memory_dump': str(self.memory_dump),
            'dump_hash': self.dump_hash,
            'profile': self.profile,
            'kdbg': self.kdbg,
            'dtb': self.dtb,
            
            # Analysis statistics
            'statistics': self.stats,
            
            # Complexity metrics
            'process_tree_depth': max_depth,
            'most_connected_process': (
                connection_counts.most_common(1)[0] 
                if connection_counts else None
            ),
            
            # Counts
            'process_count': len(self.processes),
            'connection_count': len(self.network_connections),
            'module_count': len(self.modules),
            'injection_count': len(self.injections),
            'registry_key_count': len(self.registry_keys),
            'handle_count': len(self.handles),
            
            # Metadata
            'tool': 'volatility',
            'case_id': self.case_id
        }
        
        return summary
    
    def export_to_akasha_format(self, output_path: Path):
        """
        Export all observations in Akasha format.
        
        Args:
            output_path: Path to output JSON file
        """
        all_events = []
        
        # Add all observations
        all_events.extend(self.processes.values())
        all_events.extend(self.network_connections)
        all_events.extend(self.modules)
        all_events.extend(self.injections)
        all_events.extend(self.registry_keys)
        all_events.extend(self.handles)
        
        # Add session summary
        all_events.append(self.generate_session_summary())
        
        # Write to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(all_events, f, indent=2)
        
        print(f"✅ Exported {len(all_events)} events to {output_path}")


def main():
    """Demo usage of Volatility adapter."""
    
    print("\n" + "="*70)
    print("🧠 AKASHA VOLATILITY ADAPTER - DEMO")
    print("="*70)
    
    # Create adapter
    adapter = VolatilityAdapter(
        memory_dump='/evidence/memory.raw',
        analyst_id='analyst-001',
        case_id='CASE-2025-001'
    )
    
    print(f"\n📊 Session ID: {adapter.session_id}")
    print(f"🎯 Memory Dump: {adapter.memory_dump}")
    print(f"🔐 Hash: {adapter.dump_hash[:16]}...")
    
    # Simulate observations
    print("\n🔬 Recording observations...\n")
    
    # Observe processes
    proc1 = adapter.observe_process(
        pid=1234,
        name='explorer.exe',
        ppid=1000,
        offset='0x85a4b900',
        threads=25,
        handles=400,
        command_line='C:\\Windows\\explorer.exe'
    )
    print("  ✅ Observed process: explorer.exe (PID 1234)")
    
    # Observe suspicious process
    proc2 = adapter.observe_process(
        pid=5678,
        name='svchost.exe',
        ppid=500,
        offset='0x85b2c000',
        threads=5,
        handles=50,
        is_injected=True,
        path='C:\\Temp\\svchost.exe'  # Wrong path!
    )
    print("  ⚠️  Observed suspicious process: svchost.exe in wrong location")
    
    # Observe network connection
    conn = adapter.observe_network_connection(
        protocol='TCPv4',
        local_addr='192.168.1.100',
        local_port=49152,
        remote_addr='185.220.101.42',
        remote_port=443,
        state='ESTABLISHED',
        pid=5678,
        owner='svchost.exe'
    )
    print("  ⚠️  Observed suspicious network connection")
    
    # Observe code injection
    injection = adapter.observe_code_injection(
        pid=5678,
        process_name='svchost.exe',
        address='0x12340000',
        vad_tag='VadS',
        protection='PAGE_EXECUTE_READWRITE',
        hexdump='4d5a90000300000004000000ffff0000'
    )
    print("  🚨 Observed code injection in svchost.exe")
    
    # Observe registry persistence
    reg = adapter.observe_registry_key(
        hive_offset='0xfffff8a000024010',
        key_path='\\Registry\\Machine\\Software\\Microsoft\\Windows\\CurrentVersion\\Run',
        values=[
            {'name': 'Updater', 'type': 'REG_SZ', 'data': 'C:\\Temp\\update.exe'}
        ]
    )
    print("  ⚠️  Observed suspicious autorun entry")
    
    # Generate summary
    summary = adapter.generate_session_summary()
    
    print("\n📈 ANALYSIS SUMMARY:")
    print(f"  Processes: {summary['statistics']['total_processes']}")
    print(f"  Hidden: {summary['statistics']['hidden_processes']}")
    print(f"  Injected: {summary['statistics']['injected_processes']}")
    print(f"  Network connections: {summary['statistics']['network_connections']}")
    print(f"  Code injections: {summary['injection_count']}")
    
    # Export
    output_path = Path('/tmp/volatility_analysis.json')
    adapter.export_to_akasha_format(output_path)
    
    print("\n" + "="*70)
    print("✅ DEMO COMPLETE")
    print("="*70)


if __name__ == "__main__":
    main()
