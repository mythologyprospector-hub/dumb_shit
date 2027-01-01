#!/usr/bin/env python3
"""
Akasha Radare2 Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms Radare2 analysis into Akasha events.
Specialized for scriptable, transparent reverse engineering.

Philosophy:
  - Everything is JSON (r2's native format)
  - Scriptable and reproducible
  - Transparent command history
  - Human remains in control loop

Architecture:
  - Uses r2pipe for API access
  - Can also parse r2 JSON exports
  - Produces canonical Akasha events
  - Minimal coupling to r2 internals

Legal/Ethical Posture:
  - READ-ONLY analysis tool
  - No binary modification (analysis only, no patching)
  - No interpretation of intent
  - Pure structural documentation
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Iterator, Set, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict
import subprocess

try:
    import r2pipe
    R2PIPE_AVAILABLE = True
except ImportError:
    R2PIPE_AVAILABLE = False
    print("Warning: r2pipe not available. Install with: pip install r2pipe", file=__import__('sys').stderr)


class Radare2Adapter:
    """
    Adapter for transforming Radare2 analysis into Akasha events.
    
    Supports two modes:
      1. Live r2pipe mode (requires r2pipe)
      2. Export parsing mode (JSON exports from r2)
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    def __init__(self, target_binary: str, analyst_id: str):
        """
        Initialize the Radare2 adapter.
        
        Args:
            target_binary: Binary being analyzed
            analyst_id: ID of human analyst (for provenance)
        """
        self.target_binary = target_binary
        self.analyst_id = analyst_id
        self.session_id = self._generate_session_id()
        self.r2 = None
        
        # Statistics tracking
        self.function_count = 0
        self.instruction_counts = defaultdict(int)
        self.xrefs_observed = []
        self.commands_executed = []
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.target_binary}:{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def open_binary(self, analyze: bool = True) -> None:
        """
        Open binary with r2pipe.
        
        Args:
            analyze: Whether to run automatic analysis (aaa)
        """
        if not R2PIPE_AVAILABLE:
            raise RuntimeError("r2pipe not available")
        
        self.r2 = r2pipe.open(self.target_binary)
        
        if analyze:
            # Run comprehensive analysis
            self.r2.cmd('aaa')
            self.commands_executed.append('aaa')
    
    def close_binary(self) -> None:
        """Close r2pipe connection."""
        if self.r2:
            self.r2.quit()
            self.r2 = None
    
    def _execute_command(self, cmd: str, json_output: bool = False):
        """
        Execute r2 command and track it.
        
        Args:
            cmd: r2 command
            json_output: Whether to parse as JSON
            
        Returns:
            Command output
        """
        if not self.r2:
            raise RuntimeError("Binary not opened")
        
        self.commands_executed.append(cmd)
        
        if json_output:
            return self.r2.cmdj(cmd)
        else:
            return self.r2.cmd(cmd)
    
    def observe_function(self,
                        name: str,
                        address: int,
                        size: Optional[int] = None,
                        basic_block_count: Optional[int] = None,
                        instruction_count: Optional[int] = None,
                        call_count: Optional[int] = None,
                        xrefs_to: Optional[int] = None,
                        is_import: bool = False,
                        signature: Optional[str] = None) -> Dict:
        """
        Record observation of a function.
        
        Args:
            name: Function name
            address: Function entry point address
            size: Function size in bytes
            basic_block_count: Number of basic blocks
            instruction_count: Number of instructions
            call_count: Number of calls made
            xrefs_to: Number of cross-references to this function
            is_import: Whether function is imported
            signature: Function signature if available
            
        Returns:
            Akasha event dictionary
        """
        self.function_count += 1
        
        return {
            "event_type": "function_discovered",
            "tool": "radare2",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "high",
            "payload": {
                "name": name,
                "address": hex(address) if isinstance(address, int) else address,
                "size": size,
                "basic_block_count": basic_block_count,
                "instruction_count": instruction_count,
                "call_count": call_count,
                "xrefs_to": xrefs_to,
                "is_import": is_import,
                "signature": signature
            }
        }
    
    def observe_string(self,
                      string_value: str,
                      address: int,
                      section: Optional[str] = None,
                      xrefs: Optional[List[int]] = None) -> Dict:
        """
        Record observation of a string.
        
        Args:
            string_value: The string value
            address: Address of string
            section: Section containing string
            xrefs: Cross-references to this string
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "string_discovered",
            "tool": "radare2",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "value": string_value,
                "address": hex(address) if isinstance(address, int) else address,
                "section": section,
                "length": len(string_value),
                "xref_count": len(xrefs) if xrefs else 0
            }
        }
    
    def observe_import(self,
                      name: str,
                      address: int,
                      library: Optional[str] = None,
                      ordinal: Optional[int] = None) -> Dict:
        """
        Record observation of an imported function.
        
        Args:
            name: Import name
            address: PLT/IAT address
            library: Library name
            ordinal: Import ordinal if applicable
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "import_discovered",
            "tool": "radare2",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "name": name,
                "address": hex(address) if isinstance(address, int) else address,
                "library": library,
                "ordinal": ordinal
            }
        }
    
    def observe_export(self,
                      name: str,
                      address: int,
                      symbol_type: Optional[str] = None) -> Dict:
        """
        Record observation of an exported symbol.
        
        Args:
            name: Export name
            address: Symbol address
            symbol_type: Type of symbol (FUNC, OBJECT, etc.)
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "export_discovered",
            "tool": "radare2",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "name": name,
                "address": hex(address) if isinstance(address, int) else address,
                "symbol_type": symbol_type
            }
        }
    
    def observe_xref(self,
                    from_address: int,
                    to_address: int,
                    xref_type: str,
                    from_function: Optional[str] = None,
                    to_function: Optional[str] = None) -> Dict:
        """
        Record observation of a cross-reference.
        
        Args:
            from_address: Source address
            to_address: Target address
            xref_type: Type (call, data, string, etc.)
            from_function: Source function name
            to_function: Target function name
            
        Returns:
            Akasha event dictionary
        """
        xref = (from_address, to_address, xref_type)
        self.xrefs_observed.append(xref)
        
        return {
            "event_type": "xref_observed",
            "tool": "radare2",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "high",
            "payload": {
                "from_address": hex(from_address) if isinstance(from_address, int) else from_address,
                "to_address": hex(to_address) if isinstance(to_address, int) else to_address,
                "xref_type": xref_type,
                "from_function": from_function,
                "to_function": to_function
            }
        }
    
    def observe_call_relationship(self,
                                 caller_name: str,
                                 caller_address: int,
                                 callee_name: str,
                                 callee_address: int) -> Dict:
        """
        Record observation of a function call.
        
        Args:
            caller_name: Calling function
            caller_address: Caller address
            callee_name: Called function
            callee_address: Callee address
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "call_relationship",
            "tool": "radare2",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "high",
            "payload": {
                "caller": {
                    "name": caller_name,
                    "address": hex(caller_address) if isinstance(caller_address, int) else caller_address
                },
                "callee": {
                    "name": callee_name,
                    "address": hex(callee_address) if isinstance(callee_address, int) else callee_address
                }
            }
        }
    
    def analyze_functions(self) -> Iterator[Dict]:
        """
        Analyze all functions and yield events.
        
        Yields:
            Akasha events for functions
        """
        if not self.r2:
            raise RuntimeError("Binary not opened")
        
        # Get function list as JSON: aflj
        functions = self._execute_command('aflj', json_output=True)
        
        for func in functions:
            # Get detailed function info: afij @ addr
            func_addr = func.get('offset', 0)
            func_detail = self._execute_command(f'afij @ {func_addr}', json_output=True)
            
            if func_detail and len(func_detail) > 0:
                detail = func_detail[0]
                
                yield self.observe_function(
                    name=func.get('name', 'unknown'),
                    address=func_addr,
                    size=func.get('size', 0),
                    basic_block_count=detail.get('nbbs', 0),
                    instruction_count=detail.get('ninstr', 0),
                    call_count=detail.get('ncalls', 0),
                    xrefs_to=detail.get('nxrefs', 0)
                )
    
    def analyze_strings(self) -> Iterator[Dict]:
        """
        Analyze strings and yield events.
        
        Yields:
            Akasha events for strings
        """
        if not self.r2:
            raise RuntimeError("Binary not opened")
        
        # Get strings as JSON: izj
        strings = self._execute_command('izj', json_output=True)
        
        for string_entry in strings:
            yield self.observe_string(
                string_value=string_entry.get('string', ''),
                address=string_entry.get('vaddr', 0),
                section=string_entry.get('section', None)
            )
    
    def analyze_imports(self) -> Iterator[Dict]:
        """
        Analyze imports and yield events.
        
        Yields:
            Akasha events for imports
        """
        if not self.r2:
            raise RuntimeError("Binary not opened")
        
        # Get imports as JSON: iij
        imports = self._execute_command('iij', json_output=True)
        
        for imp in imports:
            yield self.observe_import(
                name=imp.get('name', 'unknown'),
                address=imp.get('plt', 0),
                library=imp.get('libname', None),
                ordinal=imp.get('ordinal', None)
            )
    
    def analyze_exports(self) -> Iterator[Dict]:
        """
        Analyze exports and yield events.
        
        Yields:
            Akasha events for exports
        """
        if not self.r2:
            raise RuntimeError("Binary not opened")
        
        # Get exports as JSON: iEj
        exports = self._execute_command('iEj', json_output=True)
        
        for exp in exports:
            yield self.observe_export(
                name=exp.get('name', 'unknown'),
                address=exp.get('vaddr', 0),
                symbol_type=exp.get('type', None)
            )
    
    def analyze_xrefs(self) -> Iterator[Dict]:
        """
        Analyze cross-references and yield events.
        
        Yields:
            Akasha events for xrefs
        """
        if not self.r2:
            raise RuntimeError("Binary not opened")
        
        # Get all xrefs as JSON: axtj
        # This is expensive, so we'll do it per function
        functions = self._execute_command('aflj', json_output=True)
        
        for func in functions:
            func_addr = func.get('offset', 0)
            xrefs = self._execute_command(f'axtj @ {func_addr}', json_output=True)
            
            if xrefs:
                for xref in xrefs:
                    yield self.observe_xref(
                        from_address=xref.get('from', 0),
                        to_address=xref.get('to', 0),
                        xref_type=xref.get('type', 'unknown'),
                        to_function=func.get('name')
                    )
    
    def export_to_json(self, output_path: Path) -> None:
        """
        Export r2 analysis to JSON.
        
        Args:
            output_path: Path to output file
        """
        if not self.r2:
            raise RuntimeError("Binary not opened")
        
        export_data = {
            "binary": self.target_binary,
            "session": self.session_id,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "functions": self._execute_command('aflj', json_output=True),
            "strings": self._execute_command('izj', json_output=True),
            "imports": self._execute_command('iij', json_output=True),
            "exports": self._execute_command('iEj', json_output=True),
            "info": self._execute_command('ij', json_output=True),
            "commands_executed": self.commands_executed
        }
        
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2)
    
    def parse_export_json(self, json_path: Path) -> Iterator[Dict]:
        """
        Parse r2 JSON export and yield events.
        
        Args:
            json_path: Path to JSON export
            
        Yields:
            Akasha events
        """
        with open(json_path) as f:
            data = json.load(f)
        
        # Parse functions
        for func in data.get("functions", []):
            yield self.observe_function(
                name=func.get('name', 'unknown'),
                address=func.get('offset', 0),
                size=func.get('size', 0)
            )
        
        # Parse strings
        for string_entry in data.get("strings", []):
            yield self.observe_string(
                string_value=string_entry.get('string', ''),
                address=string_entry.get('vaddr', 0),
                section=string_entry.get('section', None)
            )
        
        # Parse imports
        for imp in data.get("imports", []):
            yield self.observe_import(
                name=imp.get('name', 'unknown'),
                address=imp.get('plt', 0),
                library=imp.get('libname', None)
            )
        
        # Parse exports
        for exp in data.get("exports", []):
            yield self.observe_export(
                name=exp.get('name', 'unknown'),
                address=exp.get('vaddr', 0),
                symbol_type=exp.get('type', None)
            )
    
    def generate_analysis_summary(self) -> Dict:
        """
        Generate summary of r2 analysis.
        
        Returns:
            Summary event
        """
        return {
            "event_type": "analysis_summary",
            "tool": "radare2",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "high",
            "payload": {
                "total_functions": self.function_count,
                "xrefs_observed": len(self.xrefs_observed),
                "commands_executed": len(self.commands_executed),
                "command_history": self.commands_executed[-10:]  # Last 10
            }
        }


def main():
    """Command-line interface for Radare2 adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha Radare2 Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  radare2_adapter.py analyze <binary> <analyst>")
        print("  radare2_adapter.py export <binary> <analyst> <output.json>")
        print("  radare2_adapter.py parse-export <binary> <analyst> <export.json>")
        print("\nExamples:")
        print("  radare2_adapter.py analyze /bin/ls alice")
        print("  radare2_adapter.py export /bin/ls alice r2_analysis.json")
        print("  radare2_adapter.py parse-export /bin/ls alice r2_analysis.json")
        print("\nNote: 'analyze' and 'export' require r2pipe installed")
        print("Install with: pip install r2pipe")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "analyze":
        if len(sys.argv) < 4:
            print("Usage: analyze <binary> <analyst>")
            sys.exit(1)
        
        if not R2PIPE_AVAILABLE:
            print("Error: r2pipe not available", file=sys.stderr)
            sys.exit(1)
        
        binary_path = sys.argv[2]
        analyst = sys.argv[3]
        
        adapter = Radare2Adapter(binary_path, analyst)
        adapter.open_binary(analyze=True)
        
        event_count = 0
        
        # Analyze functions
        for event in adapter.analyze_functions():
            print(json.dumps(event))
            event_count += 1
        
        # Analyze strings
        for event in adapter.analyze_strings():
            print(json.dumps(event))
            event_count += 1
        
        # Analyze imports
        for event in adapter.analyze_imports():
            print(json.dumps(event))
            event_count += 1
        
        # Analyze exports
        for event in adapter.analyze_exports():
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_analysis_summary()
        print(json.dumps(summary))
        
        adapter.close_binary()
        
        print(f"\n✓ Generated {event_count} events", file=sys.stderr)
    
    elif command == "export":
        if len(sys.argv) < 5:
            print("Usage: export <binary> <analyst> <output.json>")
            sys.exit(1)
        
        if not R2PIPE_AVAILABLE:
            print("Error: r2pipe not available", file=sys.stderr)
            sys.exit(1)
        
        binary_path = sys.argv[2]
        analyst = sys.argv[3]
        output_path = Path(sys.argv[4])
        
        adapter = Radare2Adapter(binary_path, analyst)
        adapter.open_binary(analyze=True)
        adapter.export_to_json(output_path)
        adapter.close_binary()
        
        print(f"✓ Exported to {output_path}")
    
    elif command == "parse-export":
        if len(sys.argv) < 5:
            print("Usage: parse-export <binary> <analyst> <export.json>")
            sys.exit(1)
        
        binary_path = sys.argv[2]
        analyst = sys.argv[3]
        export_path = Path(sys.argv[4])
        
        adapter = Radare2Adapter(binary_path, analyst)
        
        event_count = 0
        for event in adapter.parse_export_json(export_path):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_analysis_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Parsed {event_count} events from export", file=sys.stderr)
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
