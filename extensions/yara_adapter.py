#!/usr/bin/env python3
"""
Akasha YARA Adapter - Polyform Module
Version 1.0 - Final Release

This adapter transforms YARA pattern matches into Akasha events.
Specialized for declarative pattern recognition.

Philosophy:
  - Pattern matching, not interpretation
  - Describes what matches, not why
  - No "malicious" classifications
  - Human decides significance

Architecture:
  - Uses YARA Python library
  - Can parse YARA match output
  - Produces canonical Akasha events
  - Zero analysis judgment

Legal/Ethical Posture:
  - Pattern matching is DESCRIPTIVE only
  - No threat scoring
  - No intent classification
  - Match events document observations only
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Iterator, Set, Tuple
from datetime import datetime
import hashlib
from collections import defaultdict

try:
    import yara
    YARA_AVAILABLE = True
except ImportError:
    YARA_AVAILABLE = False
    print("Warning: yara-python not available. Install with: pip install yara-python", file=__import__('sys').stderr)


class YARAAdapter:
    """
    Adapter for transforming YARA matches into Akasha events.
    
    Supports:
      - Compiled YARA rules
      - Rule file scanning
      - Match result parsing
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    def __init__(self, analyst_id: str):
        """
        Initialize the YARA adapter.
        
        Args:
            analyst_id: ID of human analyst (for provenance)
        """
        self.analyst_id = analyst_id
        self.session_id = self._generate_session_id()
        
        # Statistics tracking
        self.match_counts = defaultdict(int)
        self.rules_evaluated = set()
        self.targets_scanned = []
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def observe_match(self,
                     rule_name: str,
                     target_file: str,
                     namespace: Optional[str] = None,
                     tags: Optional[List[str]] = None,
                     meta: Optional[Dict] = None,
                     strings: Optional[List[Dict]] = None,
                     confidence: str = "high") -> Dict:
        """
        Record observation of a YARA rule match.
        
        Args:
            rule_name: Name of matched rule
            target_file: File that was scanned
            namespace: Rule namespace
            tags: Rule tags
            meta: Rule metadata
            strings: Matched strings
            confidence: Match confidence
            
        Returns:
            Akasha event dictionary
        """
        self.match_counts[rule_name] += 1
        
        return {
            "event_type": "pattern_matched",
            "tool": "yara",
            "session": self.session_id,
            "target": target_file,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": confidence,
            "payload": {
                "rule_name": rule_name,
                "namespace": namespace,
                "tags": tags or [],
                "meta": meta or {},
                "match_count": len(strings) if strings else 0,
                "strings": strings or []
            }
        }
    
    def observe_string_match(self,
                            rule_name: str,
                            target_file: str,
                            string_identifier: str,
                            matched_data: str,
                            offset: int,
                            length: int) -> Dict:
        """
        Record observation of a specific string match.
        
        Args:
            rule_name: Rule that matched
            target_file: Target file
            string_identifier: String identifier from rule
            matched_data: The matched data
            offset: Offset in file
            length: Length of match
            
        Returns:
            Akasha event dictionary
        """
        return {
            "event_type": "string_pattern_matched",
            "tool": "yara",
            "session": self.session_id,
            "target": target_file,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "rule_name": rule_name,
                "string_identifier": string_identifier,
                "matched_data": matched_data[:100],  # Truncate long matches
                "offset": offset,
                "length": length
            }
        }
    
    def scan_file(self, rules_path: Path, target_path: Path) -> Iterator[Dict]:
        """
        Scan a file with YARA rules and yield match events.
        
        Args:
            rules_path: Path to YARA rules file
            target_path: Path to file to scan
            
        Yields:
            Akasha events for matches
        """
        if not YARA_AVAILABLE:
            raise RuntimeError("yara-python not available")
        
        # Compile rules
        try:
            rules = yara.compile(filepath=str(rules_path))
        except yara.SyntaxError as e:
            raise RuntimeError(f"YARA syntax error: {e}")
        
        self.rules_evaluated.add(str(rules_path))
        self.targets_scanned.append(str(target_path))
        
        # Scan target
        matches = rules.match(str(target_path))
        
        for match in matches:
            # Main match event
            strings_matched = [
                {
                    "identifier": string.identifier,
                    "instances": len(string.instances),
                    "offsets": [inst[0] for inst in string.instances[:10]]  # First 10
                }
                for string in match.strings
            ]
            
            yield self.observe_match(
                rule_name=match.rule,
                target_file=str(target_path),
                namespace=match.namespace,
                tags=list(match.tags),
                meta=dict(match.meta),
                strings=strings_matched
            )
            
            # Individual string match events
            for string in match.strings:
                for instance in string.instances:
                    offset, length, matched_data = instance
                    
                    yield self.observe_string_match(
                        rule_name=match.rule,
                        target_file=str(target_path),
                        string_identifier=string.identifier,
                        matched_data=matched_data.decode('utf-8', errors='replace') if isinstance(matched_data, bytes) else str(matched_data),
                        offset=offset,
                        length=length
                    )
    
    def scan_directory(self, 
                      rules_path: Path, 
                      target_dir: Path,
                      recursive: bool = True,
                      extensions: Optional[Set[str]] = None) -> Iterator[Dict]:
        """
        Scan a directory with YARA rules.
        
        Args:
            rules_path: Path to YARA rules
            target_dir: Directory to scan
            recursive: Whether to scan recursively
            extensions: File extensions to scan (None = all)
            
        Yields:
            Akasha events for matches
        """
        if not YARA_AVAILABLE:
            raise RuntimeError("yara-python not available")
        
        # Compile rules once
        rules = yara.compile(filepath=str(rules_path))
        self.rules_evaluated.add(str(rules_path))
        
        # Find files to scan
        if recursive:
            files = target_dir.rglob('*')
        else:
            files = target_dir.glob('*')
        
        for file_path in files:
            if not file_path.is_file():
                continue
            
            if extensions and file_path.suffix not in extensions:
                continue
            
            self.targets_scanned.append(str(file_path))
            
            try:
                matches = rules.match(str(file_path))
                
                for match in matches:
                    strings_matched = [
                        {
                            "identifier": string.identifier,
                            "instances": len(string.instances)
                        }
                        for string in match.strings
                    ]
                    
                    yield self.observe_match(
                        rule_name=match.rule,
                        target_file=str(file_path),
                        namespace=match.namespace,
                        tags=list(match.tags),
                        meta=dict(match.meta),
                        strings=strings_matched
                    )
            except Exception as e:
                # Log error but continue scanning
                print(f"Error scanning {file_path}: {e}", file=__import__('sys').stderr)
    
    def parse_yara_output(self, output_path: Path) -> Iterator[Dict]:
        """
        Parse YARA command-line output and yield events.
        
        Expected format (yara rules file target):
          rule_name target_file
          
        Args:
            output_path: Path to YARA output file
            
        Yields:
            Akasha events
        """
        with open(output_path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                # Parse: rule_name file_path
                parts = line.split(maxsplit=1)
                if len(parts) < 2:
                    continue
                
                rule_name = parts[0]
                target_file = parts[1]
                
                yield self.observe_match(
                    rule_name=rule_name,
                    target_file=target_file,
                    confidence="high"
                )
    
    def parse_yara_json(self, json_path: Path) -> Iterator[Dict]:
        """
        Parse YARA JSON output and yield events.
        
        Args:
            json_path: Path to JSON output
            
        Yields:
            Akasha events
        """
        with open(json_path) as f:
            data = json.load(f)
        
        # Handle both single match and array of matches
        matches = data if isinstance(data, list) else [data]
        
        for match_data in matches:
            yield self.observe_match(
                rule_name=match_data.get("rule", "unknown"),
                target_file=match_data.get("file", "unknown"),
                namespace=match_data.get("namespace"),
                tags=match_data.get("tags", []),
                meta=match_data.get("meta", {}),
                strings=match_data.get("strings", [])
            )
    
    def generate_scan_summary(self) -> Dict:
        """
        Generate summary of YARA scan session.
        
        Returns:
            Summary event
        """
        return {
            "event_type": "scan_summary",
            "tool": "yara",
            "session": self.session_id,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "total_matches": sum(self.match_counts.values()),
                "unique_rules_matched": len(self.match_counts),
                "rules_evaluated": list(self.rules_evaluated),
                "targets_scanned": len(self.targets_scanned),
                "top_matches": [
                    {"rule": rule, "count": count}
                    for rule, count in sorted(
                        self.match_counts.items(),
                        key=lambda x: x[1],
                        reverse=True
                    )[:10]
                ]
            }
        }
    
    def generate_rule_coverage_report(self, rules_path: Path) -> Dict:
        """
        Generate report on which rules matched (coverage).
        
        Args:
            rules_path: Path to rules file
            
        Returns:
            Coverage report event
        """
        if not YARA_AVAILABLE:
            raise RuntimeError("yara-python not available")
        
        # Load rules to get all rule names
        rules = yara.compile(filepath=str(rules_path))
        
        # Extract all rule names (this is a bit hacky but works)
        # In practice, you'd parse the rules file directly
        all_rules = set()
        matched_rules = set(self.match_counts.keys())
        
        return {
            "event_type": "rule_coverage_report",
            "tool": "yara",
            "session": self.session_id,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "certain",
            "payload": {
                "rules_file": str(rules_path),
                "rules_matched": len(matched_rules),
                "matched_rules": list(matched_rules)
            }
        }


def main():
    """Command-line interface for YARA adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha YARA Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  yara_adapter.py scan-file <analyst> <rules.yar> <target_file>")
        print("  yara_adapter.py scan-dir <analyst> <rules.yar> <target_dir> [--recursive]")
        print("  yara_adapter.py parse-output <analyst> <yara_output.txt>")
        print("  yara_adapter.py parse-json <analyst> <yara_output.json>")
        print("\nExamples:")
        print("  yara_adapter.py scan-file alice rules.yar /bin/ls")
        print("  yara_adapter.py scan-dir alice rules.yar /samples --recursive")
        print("  yara_adapter.py parse-output alice yara_matches.txt")
        print("\nNote: Requires yara-python: pip install yara-python")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "scan-file":
        if len(sys.argv) < 5:
            print("Usage: scan-file <analyst> <rules.yar> <target_file>")
            sys.exit(1)
        
        if not YARA_AVAILABLE:
            print("Error: yara-python not available", file=sys.stderr)
            sys.exit(1)
        
        analyst = sys.argv[2]
        rules_path = Path(sys.argv[3])
        target_path = Path(sys.argv[4])
        
        adapter = YARAAdapter(analyst)
        
        event_count = 0
        for event in adapter.scan_file(rules_path, target_path):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_scan_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Generated {event_count} events", file=sys.stderr)
    
    elif command == "scan-dir":
        if len(sys.argv) < 5:
            print("Usage: scan-dir <analyst> <rules.yar> <target_dir> [--recursive]")
            sys.exit(1)
        
        if not YARA_AVAILABLE:
            print("Error: yara-python not available", file=sys.stderr)
            sys.exit(1)
        
        analyst = sys.argv[2]
        rules_path = Path(sys.argv[3])
        target_dir = Path(sys.argv[4])
        recursive = '--recursive' in sys.argv
        
        adapter = YARAAdapter(analyst)
        
        event_count = 0
        for event in adapter.scan_directory(rules_path, target_dir, recursive=recursive):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_scan_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Scanned directory, generated {event_count} events", file=sys.stderr)
    
    elif command == "parse-output":
        if len(sys.argv) < 4:
            print("Usage: parse-output <analyst> <yara_output.txt>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        output_path = Path(sys.argv[3])
        
        adapter = YARAAdapter(analyst)
        
        event_count = 0
        for event in adapter.parse_yara_output(output_path):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_scan_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Parsed {event_count} matches", file=sys.stderr)
    
    elif command == "parse-json":
        if len(sys.argv) < 4:
            print("Usage: parse-json <analyst> <yara_output.json>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        json_path = Path(sys.argv[3])
        
        adapter = YARAAdapter(analyst)
        
        event_count = 0
        for event in adapter.parse_yara_json(json_path):
            print(json.dumps(event))
            event_count += 1
        
        # Generate summary
        summary = adapter.generate_scan_summary()
        print(json.dumps(summary))
        
        print(f"\n✓ Parsed {event_count} matches from JSON", file=sys.stderr)
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
