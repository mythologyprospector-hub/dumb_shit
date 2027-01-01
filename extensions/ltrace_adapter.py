#!/usr/bin/env python3
"""
Akasha ltrace Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms ltrace observations into Akasha events.
Specialized for library call analysis and API usage patterns.

Philosophy:
  - Library-level ground truth
  - Captures API surface usage
  - No interpretation, pure observation
  - Human remains in control loop

Architecture:
  - Parses ltrace output (text format)
  - Categorizes library calls by domain
  - Produces canonical Akasha events
  - Zero coupling to ltrace internals

Legal/Ethical Posture:
  - READ-ONLY observation of execution
  - No process manipulation
  - No interpretation of intent
  - Pure API usage documentation
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Iterator, Set, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict


class LtraceAdapter:
    """
    Adapter for transforming ltrace observations into Akasha events.
    
    Supports multiple input formats:
      - ltrace text output (with -tt for timestamps)
      - ltrace -c summary output
      - ltrace -S to include syscalls
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    # Library call categories for descriptive classification
    LIBRARY_CATEGORIES = {
        'string': {
            'strcmp', 'strcpy', 'strncpy', 'strlen', 'strcat', 'strncat',
            'strchr', 'strstr', 'memcpy', 'memcmp', 'memset', 'memmove',
            'sprintf', 'snprintf', 'sscanf', 'strdup', 'strndup'
        },
        'memory': {
            'malloc', 'calloc', 'realloc', 'free', 'alloca',
            'new', 'delete', 'operator new', 'operator delete'
        },
        'file_io': {
            'fopen', 'fclose', 'fread', 'fwrite', 'fseek', 'ftell',
            'fprintf', 'fscanf', 'fgets', 'fputs', 'fgetc', 'fputc',
            'fdopen', 'fileno', 'fflush', 'setvbuf'
        },
        'network': {
            'gethostbyname', 'gethostbyaddr', 'getaddrinfo', 'freeaddrinfo',
            'inet_addr', 'inet_ntoa', 'htons', 'htonl', 'ntohs', 'ntohl',
            'getservbyname', 'getservbyport'
        },
        'crypto': {
            'MD5_Init', 'MD5_Update', 'MD5_Final',
            'SHA1_Init', 'SHA1_Update', 'SHA1_Final',
            'SHA256_Init', 'SHA256_Update', 'SHA256_Final',
            'AES_set_encrypt_key', 'AES_encrypt', 'AES_decrypt',
            'RSA_new', 'RSA_generate_key', 'RSA_public_encrypt',
            'EVP_EncryptInit', 'EVP_DecryptInit', 'RAND_bytes'
        },
        'threading': {
            'pthread_create', 'pthread_join', 'pthread_detach',
            'pthread_mutex_init', 'pthread_mutex_lock', 'pthread_mutex_unlock',
            'pthread_cond_init', 'pthread_cond_wait', 'pthread_cond_signal',
            'sem_init', 'sem_wait', 'sem_post'
        },
        'process': {
            'system', 'popen', 'pclose', 'execl', 'execlp', 'execv',
            'fork', 'vfork', 'waitpid', 'exit', '_exit', 'abort',
            'getpid', 'getppid', 'getuid', 'getgid'
        },
        'time': {
            'time', 'ctime', 'localtime', 'gmtime', 'mktime',
            'strftime', 'gettimeofday', 'clock_gettime', 'sleep',
            'usleep', 'nanosleep'
        },
        'compression': {
            'compress', 'uncompress', 'gzopen', 'gzread', 'gzwrite',
            'gzclose', 'deflate', 'inflate', 'deflateInit', 'inflateInit'
        },
        'regex': {
            'regcomp', 'regexec', 'regfree', 'regerror'
        },
        'dynamic_loading': {
            'dlopen', 'dlsym', 'dlclose', 'dlerror'
        }
    }
    
    def __init__(self, target_binary: str, analyst_id: str, pid: Optional[int] = None):
        """
        Initialize the ltrace adapter.
        
        Args:
            target_binary: Binary being traced
            analyst_id: ID of human analyst (for provenance)
            pid: Process ID if known
        """
        self.target_binary = target_binary
        self.analyst_id = analyst_id
        self.pid = pid
        self.session_id = self._generate_session_id()
        
        # Statistics tracking
        self.call_counts = defaultdict(int)
        self.library_usage = defaultdict(set)
        self.return_patterns = defaultdict(list)
        self.string_constants = set()
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.target_binary}:{self.analyst_id}:{timestamp}:{self.pid}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _categorize_call(self, call_name: str) -> str:
        """
        Categorize library call by type (descriptive only).
        
        Args:
            call_name: Name of library call
            
        Returns:
            Category name
        """
        # Strip C++ name mangling for matching
        base_name = call_name.split('(')[0].split('@')[0]
        
        for category, calls in self.LIBRARY_CATEGORIES.items():
            if base_name in calls:
                return category
        return 'other'
    
    def _extract_library_name(self, call_name: str) -> Optional[str]:
        """
        Extract library name from call signature.
        
        Args:
            call_name: Full call signature (may include library)
            
        Returns:
            Library name or None
        """
        # Format: function@library
        if '@' in call_name:
            parts = call_name.split('@')
            if len(parts) > 1:
                return parts[1]
        return None
    
    def observe_library_call(self,
                            call_name: str,
                            args: List[str],
                            return_value: Optional[str] = None,
                            timestamp: Optional[float] = None,
                            duration: Optional[float] = None,
                            library: Optional[str] = None) -> Dict:
        """
        Record observation of a library call.
        
        Args:
            call_name: Name of the library function
            args: Function arguments
            return_value: Return value
            timestamp: Timestamp if available
            duration: Execution duration if available
            library: Library name if known
            
        Returns:
            Akasha event dictionary
        """
        base_name = call_name.split('@')[0]
        category = self._categorize_call(base_name)
        self.call_counts[base_name] += 1
        
        if library:
            self.library_usage[library].add(base_name)
        
        if return_value:
            self.return_patterns[base_name].append(return_value)
        
        return {
            "event_type": "library_call_observed",
            "tool": "ltrace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "call_name": base_name,
                "full_signature": call_name,
                "category": category,
                "library": library,
                "args": args,
                "return_value": return_value,
                "duration": duration,
                "pid": self.pid,
                "trace_timestamp": timestamp
            }
        }
    
    def observe_string_operation(self,
                                operation: str,
                                source: Optional[str] = None,
                                destination: Optional[str] = None,
                                result: Optional[str] = None,
                                size: Optional[int] = None) -> Dict:
        """
        Record observation of string manipulation.
        
        Args:
            operation: String function (strcpy, strcmp, etc.)
            source: Source string
            destination: Destination string
            result: Result of operation
            size: Size parameter if applicable
            
        Returns:
            Akasha event dictionary
        """
        # Track string constants seen
        if source:
            self.string_constants.add(source[:100])  # Truncate long strings
        
        return {
            "event_type": "string_operation_observed",
            "tool": "ltrace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "operation": operation,
                "source": source,
                "destination": destination,
                "result": result,
                "size": size
            }
        }
    
    def observe_memory_operation(self,
                                operation: str,
                                size: Optional[int] = None,
                                address: Optional[str] = None,
                                result: Optional[str] = None) -> Dict:
        """
        Record observation of memory management.
        
        Args:
            operation: Memory function (malloc, free, etc.)
            size: Allocation size
            address: Memory address
            result: Result of operation
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "memory_operation_observed",
            "tool": "ltrace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "operation": operation,
                "size": size,
                "address": address,
                "result": result
            }
        }
    
    def observe_crypto_operation(self,
                               operation: str,
                               algorithm: Optional[str] = None,
                               key_size: Optional[int] = None,
                               mode: Optional[str] = None) -> Dict:
        """
        Record observation of cryptographic operation.
        
        Args:
            operation: Crypto function name
            algorithm: Algorithm name (MD5, SHA256, AES, etc.)
            key_size: Key size in bits
            mode: Operation mode (encrypt, decrypt, hash)
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "crypto_operation_observed",
            "tool": "ltrace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "operation": operation,
                "algorithm": algorithm,
                "key_size": key_size,
                "mode": mode
            }
        }
    
    def parse_ltrace_line(self, line: str) -> Optional[Dict]:
        """
        Parse a single line of ltrace output.
        
        Supports formats:
          - Basic: function(args) = retval
          - With timestamp: HH:MM:SS.microsec function(args) = retval
          - With duration: function(args) = retval <duration>
          - With library: function@library(args) = retval
        
        Args:
            line: Line from ltrace output
            
        Returns:
            Akasha event or None if line couldn't be parsed
        """
        line = line.strip()
        
        # Skip empty lines and ltrace metadata
        if not line or line.startswith('---') or line.startswith('+++'):
            return None
        
        # Extract timestamp if present
        timestamp_match = re.match(r'^(\d{2}:\d{2}:\d{2}\.\d+)\s+', line)
        timestamp = None
        if timestamp_match:
            timestamp = timestamp_match.group(1)
            line = line[len(timestamp_match.group(0)):]
        
        # Extract PID if present
        pid_match = re.match(r'^\[pid\s+(\d+)\]\s+', line)
        if pid_match:
            self.pid = int(pid_match.group(1))
            line = line[len(pid_match.group(0)):]
        
        # Skip unfinished/resumed for now
        if '<unfinished' in line or 'resumed>' in line or '<no return' in line:
            return None
        
        # Parse main call pattern: function(args) = retval
        # Also handle: function@library(args) = retval
        call_match = re.match(
            r'^([\w@.]+)\((.*?)\)\s*=\s*(.+?)(?:\s+<([\d.]+)>)?$',
            line
        )
        
        if not call_match:
            return None
        
        call_name = call_match.group(1)
        args_str = call_match.group(2)
        return_value = call_match.group(3).strip()
        duration_str = call_match.group(4)
        
        duration = float(duration_str) if duration_str else None
        
        # Parse args (handle quoted strings, nested structures)
        args = self._parse_args(args_str)
        
        # Extract library name if present
        library = self._extract_library_name(call_name)
        base_name = call_name.split('@')[0]
        
        # Create specialized events for important call types
        if base_name in ['strcmp', 'strcpy', 'strncpy', 'strcat', 'strlen']:
            source = args[0] if args else None
            destination = args[1] if len(args) > 1 else None
            
            # Clean quoted strings
            if source and source.startswith('"'):
                source = source.strip('"')
            
            return self.observe_string_operation(
                operation=base_name,
                source=source,
                destination=destination,
                result=return_value
            )
        
        elif base_name in ['malloc', 'calloc', 'realloc', 'free']:
            size = None
            if args and args[0].isdigit():
                size = int(args[0])
            
            return self.observe_memory_operation(
                operation=base_name,
                size=size,
                address=return_value,
                result=return_value
            )
        
        elif any(crypto in base_name for crypto in ['MD5', 'SHA', 'AES', 'RSA', 'EVP']):
            # Determine algorithm
            algorithm = None
            if 'MD5' in base_name:
                algorithm = 'MD5'
            elif 'SHA1' in base_name:
                algorithm = 'SHA1'
            elif 'SHA256' in base_name:
                algorithm = 'SHA256'
            elif 'AES' in base_name:
                algorithm = 'AES'
            elif 'RSA' in base_name:
                algorithm = 'RSA'
            
            # Determine mode
            mode = None
            if 'encrypt' in base_name.lower():
                mode = 'encrypt'
            elif 'decrypt' in base_name.lower():
                mode = 'decrypt'
            elif any(x in base_name for x in ['Init', 'Update', 'Final']):
                mode = 'hash'
            
            return self.observe_crypto_operation(
                operation=base_name,
                algorithm=algorithm,
                mode=mode
            )
        
        else:
            # Generic library call observation
            return self.observe_library_call(
                call_name=call_name,
                args=args,
                return_value=return_value,
                timestamp=timestamp,
                duration=duration,
                library=library
            )
    
    def _parse_args(self, args_str: str) -> List[str]:
        """
        Parse function arguments from string.
        
        Handles:
          - Quoted strings: "hello world"
          - Numeric values: 42, 0x1234
          - Pointers: 0x7fff...
          - NULL
          - Simple nested structures
        
        Args:
            args_str: Argument string
            
        Returns:
            List of parsed arguments
        """
        args = []
        current = ""
        in_quotes = False
        depth = 0
        
        for char in args_str:
            if char == '"' and (not current or current[-1] != '\\'):
                in_quotes = not in_quotes
                current += char
            elif char == '(' and not in_quotes:
                depth += 1
                current += char
            elif char == ')' and not in_quotes:
                depth -= 1
                current += char
            elif char == ',' and not in_quotes and depth == 0:
                if current.strip():
                    args.append(current.strip())
                current = ""
            else:
                current += char
        
        if current.strip():
            args.append(current.strip())
        
        return args
    
    def parse_ltrace_file(self, ltrace_path: Path) -> Iterator[Dict]:
        """
        Parse complete ltrace output file and yield events.
        
        Args:
            ltrace_path: Path to ltrace output file
            
        Yields:
            Akasha events
        """
        with open(ltrace_path) as f:
            for line in f:
                event = self.parse_ltrace_line(line)
                if event:
                    yield event
    
    def parse_ltrace_summary(self, summary_path: Path) -> Dict:
        """
        Parse ltrace -c summary output.
        
        Args:
            summary_path: Path to summary output
            
        Returns:
            Summary event
        """
        with open(summary_path) as f:
            content = f.read()
        
        # Parse summary statistics
        # Format: % time  seconds  usecs/call  calls  function
        summary_data = []
        
        for line in content.split('\n'):
            parts = line.split()
            if len(parts) >= 5 and parts[0].replace('.', '').isdigit():
                summary_data.append({
                    'function': parts[4],
                    'calls': int(parts[3]),
                    'time_percent': float(parts[0])
                })
        
        return {
            "event_type": "trace_summary",
            "tool": "ltrace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "summary": summary_data,
                "total_calls": sum(s['calls'] for s in summary_data)
            }
        }
    
    def generate_api_surface_summary(self) -> Dict:
        """
        Generate API surface summary from observed calls.
        
        Returns:
            Summary event
        """
        # Categorize observed behavior
        categories_observed = defaultdict(int)
        for call, count in self.call_counts.items():
            category = self._categorize_call(call)
            categories_observed[category] += count
        
        return {
            "event_type": "api_surface_summary",
            "tool": "ltrace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "total_calls": sum(self.call_counts.values()),
                "unique_functions": len(self.call_counts),
                "calls_by_category": dict(categories_observed),
                "top_functions": [
                    {'function': fn, 'count': cnt}
                    for fn, cnt in sorted(
                        self.call_counts.items(),
                        key=lambda x: x[1],
                        reverse=True
                    )[:10]
                ],
                "libraries_used": {
                    lib: list(funcs)
                    for lib, funcs in self.library_usage.items()
                },
                "string_constants_observed": len(self.string_constants)
            }
        }


def main():
    """Command-line interface for ltrace adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha ltrace Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  ltrace_adapter.py parse <binary> <analyst> <ltrace_output>")
        print("  ltrace_adapter.py parse-summary <binary> <analyst> <ltrace_summary>")
        print("  ltrace_adapter.py observe-call <binary> <analyst> <function> <args...>")
        print("\nExamples:")
        print("  ltrace_adapter.py parse /bin/ls alice ltrace.out")
        print("  ltrace_adapter.py parse-summary /bin/ls alice ltrace_summary.txt")
        print("\nTo generate ltrace output:")
        print("  ltrace -o ltrace.out -tt -T /path/to/binary")
        print("  ltrace -c /path/to/binary > ltrace_summary.txt 2>&1")
        print("  ltrace -S /path/to/binary  # Include syscalls too")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "parse":
        if len(sys.argv) < 5:
            print("Usage: parse <binary> <analyst> <ltrace_output>")
            sys.exit(1)
        
        adapter = LtraceAdapter(sys.argv[2], sys.argv[3])
        ltrace_path = Path(sys.argv[4])
        
        event_count = 0
        for event in adapter.parse_ltrace_file(ltrace_path):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_api_surface_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Processed {event_count} events", file=sys.stderr)
    
    elif command == "parse-summary":
        if len(sys.argv) < 5:
            print("Usage: parse-summary <binary> <analyst> <ltrace_summary>")
            sys.exit(1)
        
        adapter = LtraceAdapter(sys.argv[2], sys.argv[3])
        summary_path = Path(sys.argv[4])
        
        summary = adapter.parse_ltrace_summary(summary_path)
        print(json.dumps(summary, indent=2))
    
    elif command == "observe-call":
        if len(sys.argv) < 5:
            print("Usage: observe-call <binary> <analyst> <function> [args...]")
            sys.exit(1)
        
        adapter = LtraceAdapter(sys.argv[2], sys.argv[3])
        function = sys.argv[4]
        args = sys.argv[5:] if len(sys.argv) > 5 else []
        
        event = adapter.observe_library_call(function, args)
        print(json.dumps(event, indent=2))
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
