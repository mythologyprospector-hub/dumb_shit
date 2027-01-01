#!/usr/bin/env python3
"""
Akasha Ghidra Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms Ghidra reverse engineering observations into Akasha events.
Specialized for static analysis, decompilation, and control flow understanding.

Philosophy:
  - Ground truth from disassembly
  - No speculation, pure observation
  - Captures program structure as-is
  - Human remains in control loop

Architecture:
  - Parses Ghidra exports (XML, JSON, CSV)
  - Analyzes control flow and data flow
  - Produces canonical Akasha events
  - Zero coupling to Ghidra internals

Legal/Ethical Posture:
  - READ-ONLY analysis of binaries
  - No code execution
  - No interpretation of malicious intent
  - Pure structural documentation
"""

import re
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Iterator, Set, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict, Counter


class GhidraAdapter:
    """
    Adapter for transforming Ghidra analysis into Akasha events.
    
    Supports multiple input formats:
      - Ghidra XML export
      - Ghidra headless analysis JSON
      - Function list CSV
      - String references CSV
      - Cross-references export
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    # Suspicious patterns (descriptive only, not interpretive)
    SUSPICIOUS_PATTERNS = {
        'crypto': {
            'AES', 'DES', 'RSA', 'MD5', 'SHA', 'encrypt', 'decrypt',
            'cipher', 'crypt', 'hash', 'key', 'iv'
        },
        'network': {
            'socket', 'connect', 'send', 'recv', 'bind', 'listen',
            'WSA', 'inet', 'http', 'https', 'ftp', 'dns'
        },
        'file_ops': {
            'fopen', 'fwrite', 'fread', 'CreateFile', 'WriteFile',
            'ReadFile', 'DeleteFile', 'MoveFile', 'CopyFile'
        },
        'process': {
            'CreateProcess', 'OpenProcess', 'VirtualAlloc', 'VirtualProtect',
            'fork', 'exec', 'system', 'popen', 'shellcode'
        },
        'registry': {
            'RegOpenKey', 'RegSetValue', 'RegQueryValue', 'RegDeleteKey',
            'HKEY', 'registry'
        },
        'anti_debug': {
            'IsDebuggerPresent', 'CheckRemoteDebugger', 'NtQueryInformation',
            'OutputDebugString', 'ptrace', 'anti'
        },
        'packer': {
            'UPX', 'themida', 'vmprotect', 'packed', 'compressed',
            'obfuscated', 'encoder', 'decoder', 'stub'
        }
    }
    
    def __init__(self, 
                 binary_path: str,
                 analyst_id: str,
                 project_name: Optional[str] = None):
        """
        Initialize the Ghidra adapter.
        
        Args:
            binary_path: Path to binary being analyzed
            analyst_id: ID of human analyst (for provenance)
            project_name: Ghidra project name if applicable
        """
        self.binary_path = Path(binary_path)
        self.analyst_id = analyst_id
        self.project_name = project_name or "untitled"
        self.session_id = self._generate_session_id()
        
        # Analysis state
        self.functions: Dict[str, Dict] = {}
        self.strings: List[Dict] = []
        self.imports: List[Dict] = []
        self.exports: List[Dict] = []
        self.xrefs: List[Dict] = []
        
        # Statistics
        self.stats = {
            'total_functions': 0,
            'total_instructions': 0,
            'total_strings': 0,
            'suspicious_functions': 0,
            'crypto_references': 0,
            'network_references': 0,
            'anti_debug_patterns': 0
        }
        
        # Binary metadata
        self.binary_hash = self._calculate_hash()
        self.arch = None
        self.compiler = None
        self.entry_point = None
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.binary_path}:{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _calculate_hash(self) -> str:
        """Calculate SHA256 hash of binary."""
        if not self.binary_path.exists():
            return "unknown"
        
        sha256 = hashlib.sha256()
        with open(self.binary_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256.update(chunk)
        return sha256.hexdigest()
    
    def _categorize_function(self, func_name: str) -> Set[str]:
        """
        Categorize function by observed patterns (descriptive only).
        
        Args:
            func_name: Function name or decompiled signature
            
        Returns:
            Set of applicable categories
        """
        categories = set()
        func_lower = func_name.lower()
        
        for category, patterns in self.SUSPICIOUS_PATTERNS.items():
            for pattern in patterns:
                if pattern.lower() in func_lower:
                    categories.add(category)
        
        return categories
    
    def observe_function(self,
                        address: str,
                        name: str,
                        size: int,
                        instructions: List[str],
                        called_functions: List[str] = None,
                        strings_referenced: List[str] = None,
                        parameters: List[str] = None,
                        return_type: Optional[str] = None) -> Dict:
        """
        Record observation of a function.
        
        Args:
            address: Function address (hex)
            name: Function name or signature
            size: Function size in bytes
            instructions: List of instruction mnemonics
            called_functions: Functions called by this function
            strings_referenced: Strings referenced in function
            parameters: Function parameters if known
            return_type: Return type if known
            
        Returns:
            Akasha event dictionary
        """
        categories = self._categorize_function(name)
        
        event = {
            'event_type': 'ghidra_function_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Function details
            'address': address,
            'name': name,
            'size': size,
            'instruction_count': len(instructions),
            'categories': list(categories),
            
            # Relationships
            'calls': called_functions or [],
            'strings': strings_referenced or [],
            'parameters': parameters or [],
            'return_type': return_type,
            
            # Binary context
            'binary_hash': self.binary_hash,
            'binary_path': str(self.binary_path),
            
            # Metadata
            'tool': 'ghidra',
            'observation_type': 'static_analysis'
        }
        
        # Store for session summary
        self.functions[address] = event
        self.stats['total_functions'] += 1
        self.stats['total_instructions'] += len(instructions)
        
        if categories:
            self.stats['suspicious_functions'] += 1
            if 'crypto' in categories:
                self.stats['crypto_references'] += 1
            if 'network' in categories:
                self.stats['network_references'] += 1
            if 'anti_debug' in categories:
                self.stats['anti_debug_patterns'] += 1
        
        return event
    
    def observe_string(self,
                      address: str,
                      value: str,
                      encoding: str = 'ascii',
                      xrefs: List[str] = None) -> Dict:
        """
        Record observation of a string in the binary.
        
        Args:
            address: String address (hex)
            value: String value
            encoding: String encoding
            xrefs: Cross-references to this string
            
        Returns:
            Akasha event dictionary
        """
        # Basic categorization
        categories = []
        value_lower = value.lower()
        
        if any(x in value_lower for x in ['http://', 'https://', 'ftp://']):
            categories.append('url')
        if any(x in value_lower for x in ['password', 'passwd', 'pwd', 'key']):
            categories.append('credential')
        if re.match(r'^[A-Za-z0-9+/]{40,}={0,2}$', value):
            categories.append('base64')
        if re.match(r'^[0-9a-fA-F]{32,}$', value):
            categories.append('hex_string')
        
        event = {
            'event_type': 'ghidra_string_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # String details
            'address': address,
            'value': value,
            'length': len(value),
            'encoding': encoding,
            'categories': categories,
            
            # Cross-references
            'xrefs': xrefs or [],
            'xref_count': len(xrefs) if xrefs else 0,
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'ghidra',
            'observation_type': 'static_analysis'
        }
        
        self.strings.append(event)
        self.stats['total_strings'] += 1
        
        return event
    
    def observe_import(self,
                      name: str,
                      library: str,
                      ordinal: Optional[int] = None) -> Dict:
        """
        Record observation of an imported function.
        
        Args:
            name: Import name
            library: Source library (e.g., 'kernel32.dll')
            ordinal: Import ordinal if applicable
            
        Returns:
            Akasha event dictionary
        """
        categories = self._categorize_function(name)
        
        event = {
            'event_type': 'ghidra_import_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Import details
            'name': name,
            'library': library,
            'ordinal': ordinal,
            'categories': list(categories),
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'ghidra',
            'observation_type': 'static_analysis'
        }
        
        self.imports.append(event)
        
        return event
    
    def observe_export(self,
                      name: str,
                      address: str,
                      ordinal: Optional[int] = None) -> Dict:
        """
        Record observation of an exported function.
        
        Args:
            name: Export name
            address: Export address
            ordinal: Export ordinal if applicable
            
        Returns:
            Akasha event dictionary
        """
        event = {
            'event_type': 'ghidra_export_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Export details
            'name': name,
            'address': address,
            'ordinal': ordinal,
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'ghidra',
            'observation_type': 'static_analysis'
        }
        
        self.exports.append(event)
        
        return event
    
    def observe_xref(self,
                    from_addr: str,
                    to_addr: str,
                    xref_type: str,
                    from_function: Optional[str] = None,
                    to_function: Optional[str] = None) -> Dict:
        """
        Record observation of a cross-reference.
        
        Args:
            from_addr: Source address
            to_addr: Destination address
            xref_type: Type of reference (call, jump, data, etc.)
            from_function: Source function if known
            to_function: Destination function if known
            
        Returns:
            Akasha event dictionary
        """
        event = {
            'event_type': 'ghidra_xref_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Cross-reference details
            'from_addr': from_addr,
            'to_addr': to_addr,
            'type': xref_type,
            'from_function': from_function,
            'to_function': to_function,
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'ghidra',
            'observation_type': 'static_analysis'
        }
        
        self.xrefs.append(event)
        
        return event
    
    def parse_ghidra_xml(self, xml_path: Path) -> List[Dict]:
        """
        Parse Ghidra XML export and generate events.
        
        Args:
            xml_path: Path to Ghidra XML export
            
        Returns:
            List of Akasha events
        """
        events = []
        
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
            
            # Parse functions
            for func in root.findall('.//FUNCTION'):
                address = func.get('ENTRY_POINT', '0x0')
                name = func.get('NAME', 'unknown')
                
                # Get instructions
                instructions = []
                for inst in func.findall('.//INSTRUCTION'):
                    mnemonic = inst.get('MNEMONIC', '')
                    if mnemonic:
                        instructions.append(mnemonic)
                
                event = self.observe_function(
                    address=address,
                    name=name,
                    size=int(func.get('SIZE', '0')),
                    instructions=instructions
                )
                events.append(event)
            
            # Parse strings
            for string in root.findall('.//STRING'):
                address = string.get('ADDRESS', '0x0')
                value = string.text or ''
                
                event = self.observe_string(
                    address=address,
                    value=value
                )
                events.append(event)
                
        except Exception as e:
            print(f"Error parsing Ghidra XML: {e}")
        
        return events
    
    def parse_function_list(self, csv_path: Path) -> List[Dict]:
        """
        Parse Ghidra function list CSV export.
        
        Expected format:
        Address,Name,Size,Entry Point
        
        Args:
            csv_path: Path to CSV file
            
        Returns:
            List of Akasha events
        """
        events = []
        
        try:
            with open(csv_path, 'r') as f:
                lines = f.readlines()
                
                # Skip header
                for line in lines[1:]:
                    parts = line.strip().split(',')
                    if len(parts) >= 3:
                        address = parts[0]
                        name = parts[1]
                        size = int(parts[2]) if parts[2].isdigit() else 0
                        
                        event = self.observe_function(
                            address=address,
                            name=name,
                            size=size,
                            instructions=[]  # Not available in CSV
                        )
                        events.append(event)
                        
        except Exception as e:
            print(f"Error parsing function list: {e}")
        
        return events
    
    def generate_session_summary(self) -> Dict:
        """
        Generate summary of the analysis session.
        
        Returns:
            Session summary dictionary
        """
        # Analyze call graph complexity
        call_graph_edges = sum(
            len(func.get('calls', [])) 
            for func in self.functions.values()
        )
        
        # Category distribution
        category_dist = Counter()
        for func in self.functions.values():
            for cat in func.get('categories', []):
                category_dist[cat] += 1
        
        summary = {
            'event_type': 'ghidra_session_summary',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Binary metadata
            'binary_path': str(self.binary_path),
            'binary_hash': self.binary_hash,
            'architecture': self.arch,
            'compiler': self.compiler,
            'entry_point': self.entry_point,
            
            # Analysis statistics
            'statistics': self.stats,
            
            # Complexity metrics
            'call_graph_edges': call_graph_edges,
            'average_function_size': (
                self.stats['total_instructions'] / self.stats['total_functions']
                if self.stats['total_functions'] > 0 else 0
            ),
            
            # Category distribution
            'category_distribution': dict(category_dist),
            
            # Counts
            'function_count': len(self.functions),
            'string_count': len(self.strings),
            'import_count': len(self.imports),
            'export_count': len(self.exports),
            'xref_count': len(self.xrefs),
            
            # Metadata
            'tool': 'ghidra',
            'project_name': self.project_name
        }
        
        return summary
    
    def export_to_akasha_format(self, output_path: Path):
        """
        Export all observations in Akasha format.
        
        Args:
            output_path: Path to output JSON file
        """
        all_events = []
        
        # Add all function observations
        all_events.extend(self.functions.values())
        
        # Add string observations
        all_events.extend(self.strings)
        
        # Add import observations
        all_events.extend(self.imports)
        
        # Add export observations
        all_events.extend(self.exports)
        
        # Add xref observations
        all_events.extend(self.xrefs)
        
        # Add session summary
        all_events.append(self.generate_session_summary())
        
        # Write to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(all_events, f, indent=2)
        
        print(f"✅ Exported {len(all_events)} events to {output_path}")


def main():
    """Demo usage of Ghidra adapter."""
    
    print("\n" + "="*70)
    print("🔍 AKASHA GHIDRA ADAPTER - DEMO")
    print("="*70)
    
    # Create adapter
    adapter = GhidraAdapter(
        binary_path='/bin/ls',
        analyst_id='analyst-001',
        project_name='linux_binaries'
    )
    
    print(f"\n📊 Session ID: {adapter.session_id}")
    print(f"🎯 Binary: {adapter.binary_path}")
    print(f"🔐 Hash: {adapter.binary_hash[:16]}...")
    
    # Simulate observations
    print("\n🔬 Recording observations...\n")
    
    # Observe a function
    func_event = adapter.observe_function(
        address='0x401000',
        name='main',
        size=256,
        instructions=['push', 'mov', 'call', 'pop', 'ret'],
        called_functions=['0x401100', '0x401200'],
        strings_referenced=['0x402000']
    )
    print(f"  ✅ Observed function: main @ 0x401000")
    
    # Observe a suspicious function
    crypto_event = adapter.observe_function(
        address='0x401100',
        name='AES_encrypt',
        size=512,
        instructions=['mov', 'xor', 'shl'] * 10,
        parameters=['uint8_t* key', 'uint8_t* plaintext']
    )
    print(f"  ⚠️  Observed crypto function: AES_encrypt @ 0x401100")
    
    # Observe strings
    string_event = adapter.observe_string(
        address='0x402000',
        value='https://api.example.com/upload',
        xrefs=['0x401000']
    )
    print(f"  ✅ Observed URL string @ 0x402000")
    
    # Observe imports
    import_event = adapter.observe_import(
        name='CreateProcessA',
        library='kernel32.dll'
    )
    print(f"  ✅ Observed import: CreateProcessA")
    
    # Generate summary
    summary = adapter.generate_session_summary()
    
    print("\n📈 ANALYSIS SUMMARY:")
    print(f"  Functions: {summary['statistics']['total_functions']}")
    print(f"  Instructions: {summary['statistics']['total_instructions']}")
    print(f"  Suspicious: {summary['statistics']['suspicious_functions']}")
    print(f"  Crypto refs: {summary['statistics']['crypto_references']}")
    print(f"  Strings: {summary['statistics']['total_strings']}")
    
    # Export
    output_path = Path('/tmp/ghidra_analysis.json')
    adapter.export_to_akasha_format(output_path)
    
    print("\n" + "="*70)
    print("✅ DEMO COMPLETE")
    print("="*70)


if __name__ == "__main__":
    main()
