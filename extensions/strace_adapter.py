#!/usr/bin/env python3
"""
Akasha strace Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms strace observations into Akasha events.
Specialized for system call analysis and behavioral observation.

Philosophy:
  - Ground truth from kernel interface
  - No interpretation, pure observation
  - Captures what binary actually does
  - Human remains in control loop

Architecture:
  - Parses strace output (text format)
  - Categorizes syscalls by intent
  - Produces canonical Akasha events
  - Zero coupling to strace internals

Legal/Ethical Posture:
  - READ-ONLY observation of execution
  - No process manipulation
  - No interpretation of intent
  - Pure behavioral documentation
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Iterator, Set, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict


class StraceAdapter:
    """
    Adapter for transforming strace observations into Akasha events.
    
    Supports multiple input formats:
      - strace text output (with -tt for timestamps)
      - strace -c summary output
      - strace -v verbose output
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    # Syscall categories for descriptive classification
    SYSCALL_CATEGORIES = {
        'network': {
            'socket', 'bind', 'listen', 'accept', 'accept4', 'connect',
            'send', 'sendto', 'sendmsg', 'recv', 'recvfrom', 'recvmsg',
            'setsockopt', 'getsockopt', 'shutdown', 'socketpair'
        },
        'file': {
            'open', 'openat', 'creat', 'close', 'read', 'write',
            'pread64', 'pwrite64', 'readv', 'writev', 'lseek',
            'fstat', 'stat', 'lstat', 'access', 'faccessat'
        },
        'process': {
            'fork', 'vfork', 'clone', 'execve', 'exit', 'exit_group',
            'wait4', 'waitpid', 'kill', 'tkill', 'tgkill'
        },
        'memory': {
            'mmap', 'munmap', 'mprotect', 'brk', 'mremap',
            'madvise', 'mlock', 'munlock', 'mincore'
        },
        'ipc': {
            'pipe', 'pipe2', 'msgget', 'msgsnd', 'msgrcv',
            'semget', 'semop', 'shmget', 'shmat', 'shmdt'
        },
        'signal': {
            'signal', 'sigaction', 'sigprocmask', 'rt_sigaction',
            'rt_sigprocmask', 'rt_sigreturn', 'sigreturn'
        },
        'time': {
            'time', 'gettimeofday', 'clock_gettime', 'nanosleep',
            'timer_create', 'timer_settime', 'timer_gettime'
        },
        'security': {
            'setuid', 'setgid', 'setreuid', 'setregid',
            'capget', 'capset', 'prctl', 'seccomp'
        }
    }
    
    def __init__(self, target_binary: str, analyst_id: str, pid: Optional[int] = None):
        """
        Initialize the strace adapter.
        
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
        self.syscall_counts = defaultdict(int)
        self.error_counts = defaultdict(int)
        self.file_operations = defaultdict(list)
        self.network_operations = []
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.target_binary}:{self.analyst_id}:{timestamp}:{self.pid}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _categorize_syscall(self, syscall_name: str) -> str:
        """
        Categorize syscall by type (descriptive only).
        
        Args:
            syscall_name: Name of syscall
            
        Returns:
            Category name
        """
        for category, syscalls in self.SYSCALL_CATEGORIES.items():
            if syscall_name in syscalls:
                return category
        return 'other'
    
    def observe_syscall(self,
                       syscall_name: str,
                       args: List[str],
                       return_value: Optional[str] = None,
                       timestamp: Optional[float] = None,
                       error: Optional[str] = None,
                       duration: Optional[float] = None) -> Dict:
        """
        Record observation of a system call.
        
        Args:
            syscall_name: Name of the syscall
            args: Syscall arguments
            return_value: Return value
            timestamp: Timestamp if available
            error: Error code if syscall failed
            duration: Execution duration if available
            
        Returns:
            Akasha event dictionary
        """
        category = self._categorize_syscall(syscall_name)
        self.syscall_counts[syscall_name] += 1
        
        if error:
            self.error_counts[error] += 1
        
        confidence = "certain"  # strace is ground truth
        
        return {
            "event_type": "syscall_observed",
            "tool": "strace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": confidence,
            "payload": {
                "syscall": syscall_name,
                "category": category,
                "args": args,
                "return_value": return_value,
                "error": error,
                "duration": duration,
                "pid": self.pid,
                "trace_timestamp": timestamp
            }
        }
    
    def observe_file_operation(self,
                              operation: str,
                              path: str,
                              flags: Optional[List[str]] = None,
                              mode: Optional[str] = None,
                              fd: Optional[int] = None,
                              bytes_transferred: Optional[int] = None) -> Dict:
        """
        Record observation of file I/O operation.
        
        Args:
            operation: Type of operation (open, read, write, etc.)
            path: File path
            flags: Open flags if applicable
            mode: File mode if applicable
            fd: File descriptor
            bytes_transferred: Number of bytes read/written
            
        Returns:
            Akasha event dictionary
        """
        self.file_operations[path].append(operation)
        
        return {
            "event_type": "file_operation_observed",
            "tool": "strace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "operation": operation,
                "path": path,
                "flags": flags or [],
                "mode": mode,
                "fd": fd,
                "bytes_transferred": bytes_transferred
            }
        }
    
    def observe_network_operation(self,
                                 operation: str,
                                 socket_fd: int,
                                 address: Optional[str] = None,
                                 port: Optional[int] = None,
                                 protocol: Optional[str] = None,
                                 bytes_transferred: Optional[int] = None) -> Dict:
        """
        Record observation of network operation.
        
        Args:
            operation: Type of operation (socket, connect, send, etc.)
            socket_fd: Socket file descriptor
            address: IP address or hostname
            port: Port number
            protocol: Protocol (TCP, UDP, etc.)
            bytes_transferred: Number of bytes sent/received
            
        Returns:
            Akasha event dictionary
        """
        net_op = {
            'operation': operation,
            'address': address,
            'port': port,
            'timestamp': datetime.utcnow().isoformat()
        }
        self.network_operations.append(net_op)
        
        return {
            "event_type": "network_operation_observed",
            "tool": "strace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "operation": operation,
                "socket_fd": socket_fd,
                "address": address,
                "port": port,
                "protocol": protocol,
                "bytes_transferred": bytes_transferred
            }
        }
    
    def observe_process_event(self,
                            event_type: str,
                            child_pid: Optional[int] = None,
                            signal: Optional[str] = None,
                            exit_code: Optional[int] = None) -> Dict:
        """
        Record observation of process lifecycle event.
        
        Args:
            event_type: Type of event (fork, exec, exit, etc.)
            child_pid: Child process ID if applicable
            signal: Signal name if applicable
            exit_code: Exit code if applicable
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "process_event_observed",
            "tool": "strace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "event_type": event_type,
                "pid": self.pid,
                "child_pid": child_pid,
                "signal": signal,
                "exit_code": exit_code
            }
        }
    
    def parse_strace_line(self, line: str) -> Optional[Dict]:
        """
        Parse a single line of strace output.
        
        Supports formats:
          - Basic: syscall(args) = retval
          - With timestamp: HH:MM:SS.microsec syscall(args) = retval
          - With duration: syscall(args) = retval <duration>
          - Unfinished: syscall(args <unfinished ...>
          - Resumed: <... syscall resumed>) = retval
        
        Args:
            line: Line from strace output
            
        Returns:
            Akasha event or None if line couldn't be parsed
        """
        line = line.strip()
        
        # Skip empty lines and strace metadata
        if not line or line.startswith('---') or line.startswith('+++'):
            return None
        
        # Extract timestamp if present (format: HH:MM:SS.microsec)
        timestamp_match = re.match(r'^(\d{2}:\d{2}:\d{2}\.\d+)\s+', line)
        timestamp = None
        if timestamp_match:
            timestamp = timestamp_match.group(1)
            line = line[len(timestamp_match.group(0)):]
        
        # Extract PID if present (format: [pid])
        pid_match = re.match(r'^\[(\d+)\]\s+', line)
        if pid_match:
            self.pid = int(pid_match.group(1))
            line = line[len(pid_match.group(0)):]
        
        # Skip unfinished/resumed for now (could be enhanced)
        if '<unfinished' in line or 'resumed>' in line:
            return None
        
        # Parse main syscall pattern: syscall(args) = retval
        syscall_match = re.match(
            r'^(\w+)\((.*?)\)\s*=\s*(-?\d+|0x[0-9a-f]+|\?)',
            line
        )
        
        if not syscall_match:
            return None
        
        syscall_name = syscall_match.group(1)
        args_str = syscall_match.group(2)
        return_value = syscall_match.group(3)
        
        # Parse args (simple split, doesn't handle nested structures perfectly)
        args = [a.strip() for a in args_str.split(',') if a.strip()]
        
        # Check for error
        error = None
        error_match = re.search(r'\s+(\w+)\s+\(', line[syscall_match.end():])
        if error_match:
            error = error_match.group(1)
        
        # Extract duration if present: <0.000123>
        duration = None
        duration_match = re.search(r'<([\d.]+)>', line)
        if duration_match:
            duration = float(duration_match.group(1))
        
        # Create specialized events for important syscalls
        if syscall_name in ['open', 'openat', 'creat']:
            # Extract file path from first arg
            path = args[0] if args else "unknown"
            path = path.strip('"')
            
            # Extract flags if present
            flags = []
            if len(args) > 1:
                flags = [args[1]]
            
            return self.observe_file_operation(
                operation=syscall_name,
                path=path,
                flags=flags,
                fd=int(return_value) if return_value.isdigit() else None
            )
        
        elif syscall_name in ['read', 'write', 'pread64', 'pwrite64']:
            # Extract fd and byte count
            fd = int(args[0]) if args and args[0].isdigit() else None
            bytes_count = int(return_value) if return_value.lstrip('-').isdigit() else None
            
            return self.observe_syscall(
                syscall_name=syscall_name,
                args=args,
                return_value=return_value,
                timestamp=timestamp,
                error=error,
                duration=duration
            )
        
        elif syscall_name in ['socket', 'connect', 'bind', 'listen', 'accept', 'accept4']:
            # Network operations
            socket_fd = int(return_value) if return_value.isdigit() else None
            if socket_fd is None and args and args[0].isdigit():
                socket_fd = int(args[0])
            
            # Try to extract address/port (basic parsing)
            address = None
            port = None
            protocol = None
            
            if 'AF_INET' in args_str:
                protocol = 'IPv4'
            elif 'AF_INET6' in args_str:
                protocol = 'IPv6'
            
            # Look for port patterns
            port_match = re.search(r'sin_port=htons\((\d+)\)', args_str)
            if port_match:
                port = int(port_match.group(1))
            
            # Look for address patterns
            addr_match = re.search(r'sin_addr=inet_addr\("([\d.]+)"\)', args_str)
            if addr_match:
                address = addr_match.group(1)
            
            return self.observe_network_operation(
                operation=syscall_name,
                socket_fd=socket_fd or 0,
                address=address,
                port=port,
                protocol=protocol
            )
        
        elif syscall_name in ['fork', 'vfork', 'clone']:
            child_pid = int(return_value) if return_value.isdigit() else None
            return self.observe_process_event(
                event_type=syscall_name,
                child_pid=child_pid
            )
        
        elif syscall_name in ['execve']:
            # Extract program being executed
            program = args[0].strip('"') if args else None
            return {
                "event_type": "execve_observed",
                "tool": "strace",
                "session": self.session_id,
                "target_binary": self.target_binary,
                "analyst": self.analyst_id,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "confidence": "certain",
                "payload": {
                    "program": program,
                    "args": args[1:] if len(args) > 1 else [],
                    "return_value": return_value
                }
            }
        
        else:
            # Generic syscall observation
            return self.observe_syscall(
                syscall_name=syscall_name,
                args=args,
                return_value=return_value,
                timestamp=timestamp,
                error=error,
                duration=duration
            )
    
    def parse_strace_file(self, strace_path: Path) -> Iterator[Dict]:
        """
        Parse complete strace output file and yield events.
        
        Args:
            strace_path: Path to strace output file
            
        Yields:
            Akasha events
        """
        with open(strace_path) as f:
            for line in f:
                event = self.parse_strace_line(line)
                if event:
                    yield event
    
    def parse_strace_summary(self, summary_path: Path) -> Dict:
        """
        Parse strace -c summary output.
        
        Args:
            summary_path: Path to summary output
            
        Returns:
            Summary event
        """
        with open(summary_path) as f:
            content = f.read()
        
        # Parse summary statistics
        # Format: % time  seconds  usecs/call  calls  errors syscall
        summary_data = []
        
        for line in content.split('\n'):
            parts = line.split()
            if len(parts) >= 6 and parts[0].replace('.', '').isdigit():
                summary_data.append({
                    'syscall': parts[5],
                    'calls': int(parts[3]),
                    'errors': int(parts[4]) if parts[4] != '-' else 0,
                    'time_percent': float(parts[0])
                })
        
        return {
            "event_type": "trace_summary",
            "tool": "strace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "summary": summary_data,
                "total_syscalls": sum(s['calls'] for s in summary_data),
                "syscalls_with_errors": sum(1 for s in summary_data if s['errors'] > 0)
            }
        }
    
    def generate_behavioral_summary(self) -> Dict:
        """
        Generate behavioral summary from observed syscalls.
        
        Returns:
            Summary event
        """
        # Categorize observed behavior
        categories_observed = defaultdict(int)
        for syscall, count in self.syscall_counts.items():
            category = self._categorize_syscall(syscall)
            categories_observed[category] += count
        
        return {
            "event_type": "behavioral_summary",
            "tool": "strace",
            "session": self.session_id,
            "target_binary": self.target_binary,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "total_syscalls": sum(self.syscall_counts.values()),
                "unique_syscalls": len(self.syscall_counts),
                "syscalls_by_category": dict(categories_observed),
                "top_syscalls": [
                    {'syscall': sc, 'count': cnt}
                    for sc, cnt in sorted(
                        self.syscall_counts.items(),
                        key=lambda x: x[1],
                        reverse=True
                    )[:10]
                ],
                "files_accessed": list(self.file_operations.keys()),
                "network_operations": len(self.network_operations),
                "errors_encountered": dict(self.error_counts)
            }
        }


def main():
    """Command-line interface for strace adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha strace Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  strace_adapter.py parse <binary> <analyst> <strace_output>")
        print("  strace_adapter.py parse-summary <binary> <analyst> <strace_summary>")
        print("  strace_adapter.py observe-syscall <binary> <analyst> <syscall> <args...>")
        print("\nExamples:")
        print("  strace_adapter.py parse /bin/ls alice strace.out")
        print("  strace_adapter.py parse-summary /bin/ls alice strace_summary.txt")
        print("\nTo generate strace output:")
        print("  strace -o strace.out -tt -T /path/to/binary")
        print("  strace -c /path/to/binary > strace_summary.txt 2>&1")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "parse":
        if len(sys.argv) < 5:
            print("Usage: parse <binary> <analyst> <strace_output>")
            sys.exit(1)
        
        adapter = StraceAdapter(sys.argv[2], sys.argv[3])
        strace_path = Path(sys.argv[4])
        
        event_count = 0
        for event in adapter.parse_strace_file(strace_path):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_behavioral_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Processed {event_count} events", file=sys.stderr)
    
    elif command == "parse-summary":
        if len(sys.argv) < 5:
            print("Usage: parse-summary <binary> <analyst> <strace_summary>")
            sys.exit(1)
        
        adapter = StraceAdapter(sys.argv[2], sys.argv[3])
        summary_path = Path(sys.argv[4])
        
        summary = adapter.parse_strace_summary(summary_path)
        print(json.dumps(summary, indent=2))
    
    elif command == "observe-syscall":
        if len(sys.argv) < 5:
            print("Usage: observe-syscall <binary> <analyst> <syscall> [args...]")
            sys.exit(1)
        
        adapter = StraceAdapter(sys.argv[2], sys.argv[3])
        syscall = sys.argv[4]
        args = sys.argv[5:] if len(sys.argv) > 5 else []
        
        event = adapter.observe_syscall(syscall, args)
        print(json.dumps(event, indent=2))
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
