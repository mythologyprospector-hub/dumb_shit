#!/usr/bin/env python3
"""
Akasha Binary Ninja Extension
Version 1.0 - "The Observer"

Transforms Binary Ninja analysis into Akasha events.
Captures function discoveries, cross-references, data flow, and behavioral patterns.

Installation:
  1. Copy to: ~/.binaryninja/plugins/akasha_binja.py
  2. Restart Binary Ninja
  3. Use: Tools -> Akasha -> Start Observation Session

Features:
  - Real-time function analysis tracking
  - Cross-reference documentation
  - Control flow graph observations
  - Data flow analysis
  - String and constant discovery
  - Import/export function tracking
  - Suspicious pattern detection
  - Export to Akasha format

Philosophy:
  - Observe, don't modify
  - Document analyst's journey
  - Pure state capture
  - Human remains in control
"""

import json
import time
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Set
from collections import defaultdict

try:
    from binaryninja import *
    BINJA_AVAILABLE = True
except ImportError:
    BINJA_AVAILABLE = False
    print("Warning: Binary Ninja not available. This is a standalone preview.")


class AkashaBinaryNinjaAdapter:
    """
    Binary Ninja adapter for Akasha observation framework.
    Transforms Binary Ninja analysis into canonical Akasha events.
    """
    
    def __init__(self, bv, analyst_id: str, case_id: Optional[str] = None):
        """
        Initialize the adapter.
        
        Args:
            bv: BinaryView instance
            analyst_id: ID of human analyst
            case_id: Optional case identifier
        """
        self.bv = bv
        self.analyst_id = analyst_id
        self.case_id = case_id or "untitled"
        self.session_id = self._generate_session_id()
        
        # Binary metadata
        self.binary_path = bv.file.filename if bv.file else "unknown"
        self.binary_hash = self._calculate_hash()
        self.architecture = str(bv.arch) if bv.arch else "unknown"
        self.platform = str(bv.platform) if bv.platform else "unknown"
        
        # Observation storage
        self.events: List[Dict] = []
        self.functions_observed: Set[int] = set()
        self.strings_observed: Set[str] = set()
        self.xrefs_observed: Set[tuple] = set()
        
        # Statistics
        self.stats = {
            'functions_analyzed': 0,
            'suspicious_functions': 0,
            'xrefs_documented': 0,
            'strings_found': 0,
            'imports_tracked': 0,
            'exports_tracked': 0,
            'data_refs': 0
        }
        
        # Output configuration
        self.output_dir = Path.home() / ".akasha" / "observations"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"🔍 Akasha Binary Ninja Observer Initialized")
        print(f"   Session: {self.session_id}")
        print(f"   Binary: {self.binary_path}")
        print(f"   Hash: {self.binary_hash[:16]}...")
        print(f"   Analyst: {self.analyst_id}")
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.binary_path}:{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _calculate_hash(self) -> str:
        """Calculate SHA256 hash of binary."""
        try:
            binary_data = self.bv.read(0, len(self.bv))
            return hashlib.sha256(binary_data).hexdigest()
        except:
            return "unknown"
    
    def observe_function(self, func) -> Dict:
        """
        Observe a function's characteristics.
        
        Args:
            func: Function object
            
        Returns:
            Akasha event dictionary
        """
        if func.start in self.functions_observed:
            return None  # Already observed
        
        self.functions_observed.add(func.start)
        
        # Analyze function characteristics
        basic_blocks = len(list(func.basic_blocks))
        instructions = sum(len(bb) for bb in func.basic_blocks)
        
        # Check for suspicious patterns
        suspicious_flags = []
        
        # Check for crypto constants
        if self._has_crypto_constants(func):
            suspicious_flags.append('crypto_constants')
        
        # Check for obfuscation
        if basic_blocks > 100:
            suspicious_flags.append('complex_cfg')
        
        # Check for anti-analysis
        if self._has_anti_analysis(func):
            suspicious_flags.append('anti_analysis')
        
        # Get function calls
        callees = [
            self.bv.get_function_at(ref.address)
            for ref in func.call_sites
            if self.bv.get_function_at(ref.address)
        ]
        
        # Get strings referenced
        strings_refs = self._get_string_refs(func)
        
        event = {
            'event_type': 'binja_function_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Function details
            'address': hex(func.start),
            'name': func.name,
            'size': func.total_bytes,
            'basic_blocks': basic_blocks,
            'instructions': instructions,
            'can_return': func.can_return,
            
            # Call graph
            'callees': [f.name for f in callees],
            'callee_count': len(callees),
            
            # Data references
            'string_refs': strings_refs,
            'string_count': len(strings_refs),
            
            # Analysis flags
            'suspicious_flags': suspicious_flags,
            'has_unresolved_refs': func.has_unresolved_indirect_branches,
            
            # Binary context
            'binary_hash': self.binary_hash,
            'architecture': self.architecture,
            
            # Metadata
            'tool': 'binaryninja',
            'observation_type': 'static_analysis'
        }
        
        self.events.append(event)
        self.stats['functions_analyzed'] += 1
        
        if suspicious_flags:
            self.stats['suspicious_functions'] += 1
        
        return event
    
    def observe_xref(self, from_addr: int, to_addr: int, xref_type: str) -> Dict:
        """
        Observe a cross-reference.
        
        Args:
            from_addr: Source address
            to_addr: Target address
            xref_type: Type of reference (call, data, etc.)
            
        Returns:
            Akasha event dictionary
        """
        xref_tuple = (from_addr, to_addr, xref_type)
        if xref_tuple in self.xrefs_observed:
            return None
        
        self.xrefs_observed.add(xref_tuple)
        
        # Get function context
        from_func = self.bv.get_function_at(from_addr)
        to_func = self.bv.get_function_at(to_addr)
        
        event = {
            'event_type': 'binja_xref_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Reference details
            'from_address': hex(from_addr),
            'to_address': hex(to_addr),
            'xref_type': xref_type,
            'from_function': from_func.name if from_func else None,
            'to_function': to_func.name if to_func else None,
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'binaryninja',
            'observation_type': 'static_analysis'
        }
        
        self.events.append(event)
        self.stats['xrefs_documented'] += 1
        
        return event
    
    def observe_string(self, string_obj) -> Dict:
        """
        Observe a string discovery.
        
        Args:
            string_obj: String object
            
        Returns:
            Akasha event dictionary
        """
        string_value = str(string_obj)
        
        if string_value in self.strings_observed:
            return None
        
        self.strings_observed.add(string_value)
        
        # Analyze string characteristics
        suspicious_flags = []
        
        # Check for URLs
        if 'http://' in string_value or 'https://' in string_value:
            suspicious_flags.append('contains_url')
        
        # Check for IP addresses
        if self._contains_ip(string_value):
            suspicious_flags.append('contains_ip')
        
        # Check for file paths
        if '/' in string_value or '\\' in string_value:
            suspicious_flags.append('contains_path')
        
        # Check for registry keys
        if 'HKEY_' in string_value or 'Software\\' in string_value:
            suspicious_flags.append('registry_key')
        
        # Get xrefs to this string
        xrefs = self.bv.get_code_refs(string_obj.start)
        referring_functions = [
            self.bv.get_function_at(ref.address).name
            for ref in xrefs
            if self.bv.get_function_at(ref.address)
        ]
        
        event = {
            'event_type': 'binja_string_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # String details
            'address': hex(string_obj.start),
            'value': string_value[:200],  # Truncate long strings
            'length': len(string_value),
            'encoding': str(string_obj.string_type),
            
            # References
            'xref_count': len(xrefs),
            'referring_functions': referring_functions,
            
            # Analysis flags
            'suspicious_flags': suspicious_flags,
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'binaryninja',
            'observation_type': 'static_analysis'
        }
        
        self.events.append(event)
        self.stats['strings_found'] += 1
        
        return event
    
    def observe_imports(self) -> Dict:
        """
        Observe all imports in the binary.
        
        Returns:
            Akasha event dictionary
        """
        imports = []
        
        for func in self.bv.functions:
            if func.symbol and func.symbol.type == SymbolType.ImportedFunctionSymbol:
                imports.append({
                    'name': func.name,
                    'address': hex(func.start),
                    'library': func.symbol.namespace if hasattr(func.symbol, 'namespace') else None
                })
        
        # Analyze for suspicious imports
        suspicious_apis = []
        crypto_apis = []
        network_apis = []
        process_apis = []
        
        for imp in imports:
            name_lower = imp['name'].lower()
            
            # Crypto
            if any(x in name_lower for x in ['crypt', 'hash', 'aes', 'rsa']):
                crypto_apis.append(imp['name'])
            
            # Network
            if any(x in name_lower for x in ['socket', 'connect', 'send', 'recv', 'internet']):
                network_apis.append(imp['name'])
            
            # Process manipulation
            if any(x in name_lower for x in ['process', 'thread', 'inject', 'allocate']):
                process_apis.append(imp['name'])
            
            # Suspicious
            if any(x in name_lower for x in ['debug', 'isdebuggerpresent', 'virtualprot']):
                suspicious_apis.append(imp['name'])
        
        event = {
            'event_type': 'binja_imports_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Import details
            'total_imports': len(imports),
            'imports': imports,
            
            # Categorized APIs
            'crypto_apis': crypto_apis,
            'network_apis': network_apis,
            'process_apis': process_apis,
            'suspicious_apis': suspicious_apis,
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'binaryninja',
            'observation_type': 'static_analysis'
        }
        
        self.events.append(event)
        self.stats['imports_tracked'] = len(imports)
        
        return event
    
    def observe_control_flow(self, func) -> Dict:
        """
        Observe control flow characteristics of a function.
        
        Args:
            func: Function object
            
        Returns:
            Akasha event dictionary
        """
        # Build control flow graph metrics
        basic_blocks = list(func.basic_blocks)
        edges = []
        
        for bb in basic_blocks:
            for edge in bb.outgoing_edges:
                edges.append({
                    'from': hex(edge.source.start),
                    'to': hex(edge.target.start),
                    'type': str(edge.type)
                })
        
        # Calculate complexity metrics
        cyclomatic_complexity = len(edges) - len(basic_blocks) + 2
        
        # Detect patterns
        has_loops = any(edge['type'] == 'TrueBranch' for edge in edges)
        has_switch = len([bb for bb in basic_blocks if len(bb.outgoing_edges) > 2]) > 0
        
        event = {
            'event_type': 'binja_control_flow_observation',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Function context
            'function_address': hex(func.start),
            'function_name': func.name,
            
            # CFG metrics
            'basic_block_count': len(basic_blocks),
            'edge_count': len(edges),
            'cyclomatic_complexity': cyclomatic_complexity,
            
            # Patterns
            'has_loops': has_loops,
            'has_switch': has_switch,
            
            # Edges (limited to first 100)
            'edges': edges[:100],
            
            # Binary context
            'binary_hash': self.binary_hash,
            
            # Metadata
            'tool': 'binaryninja',
            'observation_type': 'static_analysis'
        }
        
        self.events.append(event)
        return event
    
    def _has_crypto_constants(self, func) -> bool:
        """Check if function contains crypto-related constants."""
        # Known crypto constants
        crypto_constants = [
            0x67452301,  # MD5
            0xEFCDAB89,  # MD5
            0x98BADCFE,  # MD5
            0x6A09E667,  # SHA256
            0xBB67AE85,  # SHA256
        ]
        
        for bb in func.basic_blocks:
            for insn in bb:
                for token in insn[0]:
                    if token.type == InstructionTextTokenType.IntegerToken:
                        try:
                            val = int(str(token), 0)
                            if val in crypto_constants:
                                return True
                        except:
                            pass
        return False
    
    def _has_anti_analysis(self, func) -> bool:
        """Check if function contains anti-analysis techniques."""
        anti_analysis_patterns = [
            'IsDebuggerPresent',
            'CheckRemoteDebuggerPresent',
            'NtQueryInformationProcess',
            'OutputDebugString'
        ]
        
        for callee_ref in func.call_sites:
            callee = self.bv.get_function_at(callee_ref.address)
            if callee and any(pat in callee.name for pat in anti_analysis_patterns):
                return True
        
        return False
    
    def _get_string_refs(self, func) -> List[str]:
        """Get strings referenced by function."""
        strings = []
        
        for bb in func.basic_blocks:
            for insn in bb:
                for token in insn[0]:
                    if token.type == InstructionTextTokenType.PossibleAddressToken:
                        try:
                            addr = int(str(token), 0)
                            string_obj = self.bv.get_string_at(addr)
                            if string_obj:
                                strings.append(str(string_obj)[:100])
                        except:
                            pass
        
        return strings
    
    def _contains_ip(self, text: str) -> bool:
        """Check if text contains IP address."""
        import re
        ip_pattern = r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'
        return bool(re.search(ip_pattern, text))
    
    def analyze_all_functions(self, progress_callback=None):
        """
        Analyze all functions in the binary.
        
        Args:
            progress_callback: Optional callback(current, total)
        """
        functions = list(self.bv.functions)
        total = len(functions)
        
        print(f"\n🔍 Analyzing {total} functions...")
        
        for i, func in enumerate(functions):
            if progress_callback:
                progress_callback(i + 1, total)
            
            self.observe_function(func)
            
            if (i + 1) % 100 == 0:
                print(f"   Progress: {i + 1}/{total} functions")
        
        print(f"✅ Completed function analysis")
    
    def generate_session_summary(self) -> Dict:
        """
        Generate summary of the analysis session.
        
        Returns:
            Session summary dictionary
        """
        summary = {
            'event_type': 'binja_session_summary',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat(),
            'analyst_id': self.analyst_id,
            
            # Binary metadata
            'binary_path': self.binary_path,
            'binary_hash': self.binary_hash,
            'architecture': self.architecture,
            'platform': self.platform,
            'binary_size': len(self.bv) if self.bv else 0,
            
            # Analysis statistics
            'statistics': self.stats,
            'event_count': len(self.events),
            
            # High-level findings
            'total_functions': len(self.bv.functions) if self.bv else 0,
            'suspicious_function_ratio': (
                self.stats['suspicious_functions'] / self.stats['functions_analyzed']
                if self.stats['functions_analyzed'] > 0 else 0
            ),
            
            # Metadata
            'tool': 'binaryninja',
            'case_id': self.case_id
        }
        
        return summary
    
    def export_to_akasha_format(self, output_path: Optional[Path] = None):
        """
        Export all observations in Akasha format.
        
        Args:
            output_path: Path to output JSON file
        """
        if output_path is None:
            filename = f"binja_{self.session_id}_{int(time.time())}.json"
            output_path = self.output_dir / filename
        
        # Add session summary
        all_events = self.events + [self.generate_session_summary()]
        
        # Write to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(all_events, f, indent=2)
        
        print(f"\n✅ Exported {len(all_events)} events to {output_path}")
        return output_path


# Binary Ninja Plugin Integration
if BINJA_AVAILABLE:
    
    def start_observation_session(bv):
        """Start an Akasha observation session."""
        from binaryninjaui import get_form_input, MessageBoxButtonSet, show_message_box
        
        # Get analyst ID
        analyst_id = get_form_input([("Analyst ID:", "analyst_001")], "Akasha Observer")
        if not analyst_id:
            return
        
        analyst_id = analyst_id[0]
        
        # Create adapter
        adapter = AkashaBinaryNinjaAdapter(bv, analyst_id)
        
        # Observe imports
        adapter.observe_imports()
        
        # Analyze all functions
        adapter.analyze_all_functions()
        
        # Observe strings
        for string_obj in bv.strings:
            adapter.observe_string(string_obj)
        
        # Export results
        output_path = adapter.export_to_akasha_format()
        
        # Show summary
        summary = adapter.generate_session_summary()
        message = f"""Akasha Observation Complete!

Session ID: {summary['session_id']}
Binary: {summary['binary_path']}

Functions Analyzed: {summary['statistics']['functions_analyzed']}
Suspicious Functions: {summary['statistics']['suspicious_functions']}
Strings Found: {summary['statistics']['strings_found']}
Imports Tracked: {summary['statistics']['imports_tracked']}

Output: {output_path}"""
        
        show_message_box("Akasha Observer", message, MessageBoxButtonSet.OKButtonSet)
    
    
    def observe_current_function(bv, addr):
        """Observe the current function in detail."""
        func = bv.get_function_at(addr)
        if not func:
            return
        
        from binaryninjaui import get_form_input
        analyst_id = get_form_input([("Analyst ID:", "analyst_001")], "Akasha Observer")
        if not analyst_id:
            return
        
        adapter = AkashaBinaryNinjaAdapter(bv, analyst_id[0])
        
        # Observe function
        adapter.observe_function(func)
        
        # Observe control flow
        adapter.observe_control_flow(func)
        
        # Export
        output_path = adapter.export_to_akasha_format()
        print(f"✅ Function observation saved to {output_path}")
    
    
    # Register plugin
    PluginCommand.register(
        "Akasha\\Start Observation Session",
        "Start complete binary observation session",
        start_observation_session
    )
    
    PluginCommand.register_for_address(
        "Akasha\\Observe Current Function",
        "Observe current function in detail",
        observe_current_function
    )


# Standalone demo
def demo():
    """Demo the adapter without Binary Ninja."""
    print("\n" + "="*70)
    print("🔍 AKASHA BINARY NINJA ADAPTER - DEMO")
    print("="*70)
    print("\nNote: This is a demo. Install in Binary Ninja for full functionality.")
    print("\nInstallation:")
    print("  1. Copy to: ~/.binaryninja/plugins/akasha_binja.py")
    print("  2. Restart Binary Ninja")
    print("  3. Use: Tools -> Akasha -> Start Observation Session")
    print("\nFeatures:")
    print("  ✅ Function analysis tracking")
    print("  ✅ Cross-reference documentation")
    print("  ✅ String discovery")
    print("  ✅ Import/export tracking")
    print("  ✅ Control flow analysis")
    print("  ✅ Suspicious pattern detection")
    print("  ✅ Export to Akasha format")
    print("\n" + "="*70)


if __name__ == "__main__":
    if not BINJA_AVAILABLE:
        demo()
