#!/usr/bin/env python3
"""
Akasha SHIVA Adapter - Polyform Module
Version 1.0 - Final Release

SHIVA: Signature-based Heuristic Identification and Verification Apparatus

This adapter transforms static file analysis into Akasha events.
Specialized for file metadata, hashing, entropy, and structural analysis.

Philosophy:
  - Files are byte sequences with measurable properties
  - Mathematical properties are objective facts
  - No interpretation of purpose or intent
  - Human decides what measurements mean

Architecture:
  - Analyzes file structure and content
  - Computes cryptographic hashes
  - Measures entropy and complexity
  - Produces canonical Akasha events
  - Zero coupling to specific tools

Legal/Ethical Posture:
  - READ-ONLY file analysis
  - No execution or dynamic analysis
  - Pure mathematical measurements
  - No classification of "malicious"
"""

import os
import json
import hashlib
import struct
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set
from datetime import datetime
from collections import Counter, defaultdict
import mimetypes


class SHIVAAdapter:
    """
    Adapter for static file analysis producing Akasha events.
    
    Capabilities:
      - File hashing (MD5, SHA1, SHA256, SHA512)
      - Entropy calculation
      - PE/ELF/Mach-O header parsing
      - String extraction
      - File type identification
      - Metadata extraction
      - Import/export analysis
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    # Common file signatures (magic bytes)
    SIGNATURES = {
        b'MZ': 'PE/DOS executable',
        b'\x7fELF': 'ELF executable',
        b'\xfe\xed\xfa\xce': 'Mach-O 32-bit',
        b'\xfe\xed\xfa\xcf': 'Mach-O 64-bit',
        b'\xcf\xfa\xed\xfe': 'Mach-O 32-bit reverse',
        b'\xcf\xfa\xed\xff': 'Mach-O 64-bit reverse',
        b'PK\x03\x04': 'ZIP archive',
        b'\x1f\x8b': 'GZIP compressed',
        b'%PDF': 'PDF document',
        b'\x89PNG': 'PNG image',
        b'\xff\xd8\xff': 'JPEG image',
        b'GIF8': 'GIF image',
        b'Rar!': 'RAR archive',
        b'7z\xbc\xaf\x27\x1c': '7-Zip archive',
    }
    
    def __init__(self, analyst_id: str, case_id: Optional[str] = None):
        """
        Initialize SHIVA adapter.
        
        Args:
            analyst_id: ID of human analyst
            case_id: Optional case identifier
        """
        self.analyst_id = analyst_id
        self.case_id = case_id or "untitled"
        self.session_id = self._generate_session_id()
        
        # Statistics
        self.files_analyzed = 0
        self.total_bytes_processed = 0
        self.file_types = Counter()
        self.anomalies_detected = []
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def compute_hashes(self, file_path: Path) -> Dict[str, str]:
        """
        Compute multiple hash digests of a file.
        
        Args:
            file_path: Path to file
            
        Returns:
            Dictionary of hash algorithm -> digest
        """
        md5 = hashlib.md5()
        sha1 = hashlib.sha1()
        sha256 = hashlib.sha256()
        sha512 = hashlib.sha512()
        
        with open(file_path, 'rb') as f:
            while chunk := f.read(8192):
                md5.update(chunk)
                sha1.update(chunk)
                sha256.update(chunk)
                sha512.update(chunk)
        
        return {
            'md5': md5.hexdigest(),
            'sha1': sha1.hexdigest(),
            'sha256': sha256.hexdigest(),
            'sha512': sha512.hexdigest()
        }
    
    def calculate_entropy(self, data: bytes) -> float:
        """
        Calculate Shannon entropy of byte sequence.
        
        Args:
            data: Byte sequence
            
        Returns:
            Entropy value (0.0 to 8.0)
        """
        if not data:
            return 0.0
        
        # Count byte frequencies
        byte_counts = Counter(data)
        length = len(data)
        
        # Calculate entropy
        entropy = 0.0
        for count in byte_counts.values():
            probability = count / length
            entropy -= probability * math.log2(probability)
        
        return entropy
    
    def detect_file_type(self, file_path: Path) -> Tuple[str, str]:
        """
        Detect file type from magic bytes and extension.
        
        Args:
            file_path: Path to file
            
        Returns:
            Tuple of (detected_type, mime_type)
        """
        # Check magic bytes
        with open(file_path, 'rb') as f:
            header = f.read(16)
        
        detected_type = 'unknown'
        for sig, desc in self.SIGNATURES.items():
            if header.startswith(sig):
                detected_type = desc
                break
        
        # Get MIME type
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if not mime_type:
            mime_type = 'application/octet-stream'
        
        return detected_type, mime_type
    
    def extract_strings(self, file_path: Path, min_length: int = 4) -> List[str]:
        """
        Extract printable ASCII strings from file.
        
        Args:
            file_path: Path to file
            min_length: Minimum string length
            
        Returns:
            List of extracted strings
        """
        strings = []
        current_string = []
        
        with open(file_path, 'rb') as f:
            while byte := f.read(1):
                if byte and 32 <= byte[0] <= 126:  # Printable ASCII
                    current_string.append(chr(byte[0]))
                else:
                    if len(current_string) >= min_length:
                        strings.append(''.join(current_string))
                    current_string = []
        
        # Don't forget last string
        if len(current_string) >= min_length:
            strings.append(''.join(current_string))
        
        return strings[:1000]  # Limit to first 1000 strings
    
    def analyze_pe_header(self, file_path: Path) -> Optional[Dict]:
        """
        Parse PE (Portable Executable) header.
        
        Args:
            file_path: Path to PE file
            
        Returns:
            Dictionary of PE metadata or None
        """
        try:
            with open(file_path, 'rb') as f:
                # Check DOS header
                dos_header = f.read(64)
                if dos_header[:2] != b'MZ':
                    return None
                
                # Get PE header offset
                pe_offset = struct.unpack('<I', dos_header[60:64])[0]
                
                # Read PE signature
                f.seek(pe_offset)
                pe_sig = f.read(4)
                if pe_sig != b'PE\x00\x00':
                    return None
                
                # Read COFF header
                coff_header = f.read(20)
                machine = struct.unpack('<H', coff_header[0:2])[0]
                num_sections = struct.unpack('<H', coff_header[2:4])[0]
                timestamp = struct.unpack('<I', coff_header[4:8])[0]
                characteristics = struct.unpack('<H', coff_header[18:20])[0]
                
                # Read optional header magic
                opt_magic = struct.unpack('<H', f.read(2))[0]
                is_64bit = opt_magic == 0x20b
                
                # Skip to entry point
                f.seek(pe_offset + 24 + 16)
                entry_point = struct.unpack('<I', f.read(4))[0] if not is_64bit else \
                             struct.unpack('<Q', f.read(8))[0]
                
                return {
                    'machine': hex(machine),
                    'num_sections': num_sections,
                    'timestamp': timestamp,
                    'characteristics': hex(characteristics),
                    'is_64bit': is_64bit,
                    'entry_point': hex(entry_point),
                    'is_executable': bool(characteristics & 0x0002),
                    'is_dll': bool(characteristics & 0x2000)
                }
        except Exception:
            return None
    
    def analyze_elf_header(self, file_path: Path) -> Optional[Dict]:
        """
        Parse ELF (Executable and Linkable Format) header.
        
        Args:
            file_path: Path to ELF file
            
        Returns:
            Dictionary of ELF metadata or None
        """
        try:
            with open(file_path, 'rb') as f:
                # Read ELF header
                elf_header = f.read(64)
                if elf_header[:4] != b'\x7fELF':
                    return None
                
                ei_class = elf_header[4]  # 1=32-bit, 2=64-bit
                ei_data = elf_header[5]   # 1=little-endian, 2=big-endian
                e_type = struct.unpack('<H', elf_header[16:18])[0]
                e_machine = struct.unpack('<H', elf_header[18:20])[0]
                
                return {
                    'is_64bit': ei_class == 2,
                    'endianness': 'little' if ei_data == 1 else 'big',
                    'type': e_type,  # 1=relocatable, 2=executable, 3=shared, 4=core
                    'machine': hex(e_machine),
                    'is_executable': e_type == 2,
                    'is_shared': e_type == 3
                }
        except Exception:
            return None
    
    def observe_file(self, 
                    file_path: Path,
                    compute_entropy: bool = True,
                    extract_strings: bool = True,
                    parse_headers: bool = True) -> Dict:
        """
        Perform comprehensive file analysis.
        
        Args:
            file_path: Path to file
            compute_entropy: Whether to calculate entropy
            extract_strings: Whether to extract strings
            parse_headers: Whether to parse executable headers
            
        Returns:
            Akasha event dictionary
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Basic file info
        stat = file_path.stat()
        file_size = stat.st_size
        
        # Compute hashes
        hashes = self.compute_hashes(file_path)
        
        # Detect file type
        file_type, mime_type = self.detect_file_type(file_path)
        
        # Initialize event
        event = {
            'event_type': 'file_analyzed',
            'tool': 'shiva',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            # File identification
            'file_path': str(file_path),
            'file_name': file_path.name,
            'file_size': file_size,
            'hashes': hashes,
            
            # File type
            'detected_type': file_type,
            'mime_type': mime_type,
            
            # Timestamps
            'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'accessed_time': datetime.fromtimestamp(stat.st_atime).isoformat(),
            'created_time': datetime.fromtimestamp(stat.st_ctime).isoformat(),
        }
        
        # Calculate entropy if requested
        if compute_entropy and file_size > 0 and file_size < 100 * 1024 * 1024:  # Max 100MB
            with open(file_path, 'rb') as f:
                sample = f.read(min(file_size, 1024 * 1024))  # First 1MB
                entropy = self.calculate_entropy(sample)
                event['entropy'] = round(entropy, 4)
                
                # High entropy may indicate encryption/compression
                if entropy > 7.5:
                    event['high_entropy'] = True
        
        # Extract strings if requested
        if extract_strings and file_size > 0 and file_size < 10 * 1024 * 1024:  # Max 10MB
            strings = self.extract_strings(file_path)
            event['strings_count'] = len(strings)
            event['sample_strings'] = strings[:20]  # First 20 strings
        
        # Parse headers if requested
        if parse_headers:
            if 'PE' in file_type or 'DOS' in file_type:
                pe_info = self.analyze_pe_header(file_path)
                if pe_info:
                    event['pe_header'] = pe_info
            elif 'ELF' in file_type:
                elf_info = self.analyze_elf_header(file_path)
                if elf_info:
                    event['elf_header'] = elf_info
        
        # Update statistics
        self.files_analyzed += 1
        self.total_bytes_processed += file_size
        self.file_types[file_type] += 1
        
        return event
    
    def observe_directory(self, 
                         dir_path: Path,
                         recursive: bool = True,
                         extensions: Optional[Set[str]] = None,
                         max_size: int = 100 * 1024 * 1024) -> List[Dict]:
        """
        Analyze all files in a directory.
        
        Args:
            dir_path: Path to directory
            recursive: Whether to recurse into subdirectories
            extensions: File extensions to analyze (None = all)
            max_size: Maximum file size to analyze
            
        Returns:
            List of Akasha events
        """
        events = []
        
        # Find files
        if recursive:
            files = dir_path.rglob('*')
        else:
            files = dir_path.glob('*')
        
        for file_path in files:
            if not file_path.is_file():
                continue
            
            if extensions and file_path.suffix not in extensions:
                continue
            
            if file_path.stat().st_size > max_size:
                continue
            
            try:
                event = self.observe_file(file_path)
                events.append(event)
            except Exception as e:
                # Log error but continue
                print(f"Error analyzing {file_path}: {e}")
        
        return events
    
    def compare_files(self, file1: Path, file2: Path) -> Dict:
        """
        Compare two files and identify differences.
        
        Args:
            file1: First file
            file2: Second file
            
        Returns:
            Comparison event
        """
        # Analyze both files
        analysis1 = self.observe_file(file1)
        analysis2 = self.observe_file(file2)
        
        # Compare hashes
        hash_match = analysis1['hashes']['sha256'] == analysis2['hashes']['sha256']
        
        # Compare sizes
        size_diff = abs(analysis1['file_size'] - analysis2['file_size'])
        
        return {
            'event_type': 'file_comparison',
            'tool': 'shiva',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'file1': str(file1),
            'file2': str(file2),
            
            'identical_hashes': hash_match,
            'size_difference': size_diff,
            
            'file1_hash': analysis1['hashes']['sha256'],
            'file2_hash': analysis2['hashes']['sha256'],
            
            'file1_size': analysis1['file_size'],
            'file2_size': analysis2['file_size'],
            
            'file1_type': analysis1['detected_type'],
            'file2_type': analysis2['detected_type'],
        }
    
    def generate_session_summary(self) -> Dict:
        """
        Generate summary of analysis session.
        
        Returns:
            Session summary event
        """
        return {
            'event_type': 'shiva_session_summary',
            'tool': 'shiva',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'statistics': {
                'files_analyzed': self.files_analyzed,
                'total_bytes_processed': self.total_bytes_processed,
                'file_types': dict(self.file_types),
                'anomalies_detected': len(self.anomalies_detected)
            }
        }


def main():
    """Command-line interface for SHIVA adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha SHIVA Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  shiva_adapter.py analyze <analyst> <file_path>")
        print("  shiva_adapter.py analyze-dir <analyst> <dir_path> [--recursive]")
        print("  shiva_adapter.py compare <analyst> <file1> <file2>")
        print("  shiva_adapter.py hash <file_path>")
        print("\nExamples:")
        print("  shiva_adapter.py analyze alice /bin/ls")
        print("  shiva_adapter.py analyze-dir alice /samples --recursive")
        print("  shiva_adapter.py compare alice file1.exe file2.exe")
        print("  shiva_adapter.py hash suspicious.dll")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "analyze":
        if len(sys.argv) < 4:
            print("Usage: analyze <analyst> <file_path>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        file_path = Path(sys.argv[3])
        
        adapter = SHIVAAdapter(analyst)
        event = adapter.observe_file(file_path)
        
        print(json.dumps(event, indent=2))
        
        summary = adapter.generate_session_summary()
        print(json.dumps(summary, indent=2))
    
    elif command == "analyze-dir":
        if len(sys.argv) < 4:
            print("Usage: analyze-dir <analyst> <dir_path> [--recursive]")
            sys.exit(1)
        
        analyst = sys.argv[2]
        dir_path = Path(sys.argv[3])
        recursive = '--recursive' in sys.argv
        
        adapter = SHIVAAdapter(analyst)
        events = adapter.observe_directory(dir_path, recursive=recursive)
        
        for event in events:
            print(json.dumps(event))
        
        summary = adapter.generate_session_summary()
        print(json.dumps(summary, indent=2))
        
        print(f"\n✅ Analyzed {len(events)} files", file=sys.stderr)
    
    elif command == "compare":
        if len(sys.argv) < 5:
            print("Usage: compare <analyst> <file1> <file2>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        file1 = Path(sys.argv[3])
        file2 = Path(sys.argv[4])
        
        adapter = SHIVAAdapter(analyst)
        comparison = adapter.compare_files(file1, file2)
        
        print(json.dumps(comparison, indent=2))
    
    elif command == "hash":
        if len(sys.argv) < 3:
            print("Usage: hash <file_path>")
            sys.exit(1)
        
        file_path = Path(sys.argv[2])
        adapter = SHIVAAdapter("cli")
        hashes = adapter.compute_hashes(file_path)
        
        print(f"File: {file_path}")
        for algo, digest in hashes.items():
            print(f"  {algo.upper()}: {digest}")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
