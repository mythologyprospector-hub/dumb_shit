#!/usr/bin/env python3
"""
Akasha JDAX Adapter - Polyform Module
Version 1.0 - Final Release

JDAX: JSON Data Analysis eXtractor

This adapter transforms structured data analysis into Akasha events.
Specialized for JSON, CSV, XML, and other structured formats.

Philosophy:
  - Data has structure that can be described
  - Schemas emerge from observation
  - Relationships are facts, not interpretations
  - Human decides what patterns mean

Architecture:
  - Parses structured data formats
  - Extracts schema and relationships
  - Identifies patterns and anomalies
  - Produces canonical Akasha events
  - Zero domain-specific interpretation

Legal/Ethical Posture:
  - READ-ONLY data analysis
  - Describes structure, not content meaning
  - No inference about data purpose
  - Pure structural documentation
"""

import json
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Any, Set, Tuple, Union
from datetime import datetime
from collections import Counter, defaultdict
import hashlib
import re


class JDAXAdapter:
    """
    Adapter for structured data analysis producing Akasha events.
    
    Capabilities:
      - JSON schema extraction
      - CSV structure analysis
      - XML hierarchy mapping
      - Data type inference
      - Pattern detection
      - Anomaly identification
      - Relationship discovery
      
    Output:
      - Canonical Akasha event format
      - Compatible with akasha_gate.py → akasha_archive.py flow
    """
    
    def __init__(self, analyst_id: str, case_id: Optional[str] = None):
        """
        Initialize JDAX adapter.
        
        Args:
            analyst_id: ID of human analyst
            case_id: Optional case identifier
        """
        self.analyst_id = analyst_id
        self.case_id = case_id or "untitled"
        self.session_id = self._generate_session_id()
        
        # Statistics
        self.documents_analyzed = 0
        self.total_records = 0
        self.schemas_extracted = []
        self.anomalies_found = []
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _infer_type(self, value: Any) -> str:
        """
        Infer the semantic type of a value.
        
        Args:
            value: Value to analyze
            
        Returns:
            Type string
        """
        if value is None:
            return "null"
        elif isinstance(value, bool):
            return "boolean"
        elif isinstance(value, int):
            return "integer"
        elif isinstance(value, float):
            return "float"
        elif isinstance(value, list):
            return "array"
        elif isinstance(value, dict):
            return "object"
        elif isinstance(value, str):
            # Try to infer more specific types
            if re.match(r'^\d{4}-\d{2}-\d{2}', value):
                return "datetime"
            elif re.match(r'^[0-9a-fA-F]{32}$', value):
                return "md5_hash"
            elif re.match(r'^[0-9a-fA-F]{64}$', value):
                return "sha256_hash"
            elif re.match(r'^\d{1,3}(\.\d{1,3}){3}$', value):
                return "ipv4"
            elif re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', value):
                return "email"
            elif re.match(r'^https?://', value):
                return "url"
            elif re.match(r'^/[a-zA-Z0-9/_.-]*$', value):
                return "filepath"
            else:
                return "string"
        else:
            return "unknown"
    
    def _extract_schema(self, obj: Any, path: str = "$") -> Dict:
        """
        Extract schema from JSON-like object.
        
        Args:
            obj: Object to analyze
            path: JSONPath to current location
            
        Returns:
            Schema dictionary
        """
        if isinstance(obj, dict):
            schema = {
                "type": "object",
                "path": path,
                "properties": {}
            }
            
            for key, value in obj.items():
                child_path = f"{path}.{key}"
                schema["properties"][key] = self._extract_schema(value, child_path)
            
            return schema
        
        elif isinstance(obj, list):
            schema = {
                "type": "array",
                "path": path,
                "length": len(obj)
            }
            
            if obj:
                # Analyze first element to infer array item type
                schema["items"] = self._extract_schema(obj[0], f"{path}[0]")
                
                # Check if all items have same structure
                if len(obj) > 1:
                    all_same = all(
                        type(item) == type(obj[0]) for item in obj
                    )
                    schema["homogeneous"] = all_same
            
            return schema
        
        else:
            return {
                "type": self._infer_type(obj),
                "path": path,
                "value_example": str(obj)[:100] if obj else None
            }
    
    def observe_json_document(self, 
                             file_path: Path,
                             extract_schema: bool = True,
                             sample_size: int = 100) -> Dict:
        """
        Analyze a JSON document.
        
        Args:
            file_path: Path to JSON file
            extract_schema: Whether to extract schema
            sample_size: Number of records to sample for arrays
            
        Returns:
            Akasha event dictionary
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Basic document info
        event = {
            'event_type': 'json_document_analyzed',
            'tool': 'jdax',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'file_path': str(file_path),
            'file_size': file_path.stat().st_size,
        }
        
        # Extract schema
        if extract_schema:
            schema = self._extract_schema(data)
            event['schema'] = schema
            self.schemas_extracted.append(schema)
        
        # Count records if array
        if isinstance(data, list):
            event['record_count'] = len(data)
            self.total_records += len(data)
            
            # Sample records
            sample = data[:sample_size]
            event['sample_size'] = len(sample)
            
            # Analyze field consistency
            if sample and isinstance(sample[0], dict):
                field_presence = defaultdict(int)
                for record in sample:
                    for field in record.keys():
                        field_presence[field] += 1
                
                event['field_consistency'] = {
                    field: count / len(sample)
                    for field, count in field_presence.items()
                }
        
        elif isinstance(data, dict):
            event['top_level_keys'] = list(data.keys())
            event['key_count'] = len(data.keys())
        
        self.documents_analyzed += 1
        return event
    
    def observe_csv_document(self,
                            file_path: Path,
                            delimiter: str = ',',
                            sample_size: int = 100) -> Dict:
        """
        Analyze a CSV document.
        
        Args:
            file_path: Path to CSV file
            delimiter: CSV delimiter
            sample_size: Number of rows to sample
            
        Returns:
            Akasha event dictionary
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            # Detect dialect
            sample = f.read(4096)
            f.seek(0)
            
            sniffer = csv.Sniffer()
            dialect = sniffer.sniff(sample)
            has_header = sniffer.has_header(sample)
            
            # Read CSV
            reader = csv.reader(f, dialect=dialect)
            
            # Get headers
            if has_header:
                headers = next(reader)
            else:
                headers = [f"column_{i}" for i in range(len(next(reader)))]
                f.seek(0)
                next(reader)  # Skip first row again
            
            # Analyze rows
            rows = list(reader)
        
        # Infer column types
        column_types = {}
        column_samples = defaultdict(list)
        
        for row in rows[:sample_size]:
            for i, value in enumerate(row):
                if i < len(headers):
                    col_name = headers[i]
                    inferred = self._infer_type(value)
                    column_samples[col_name].append(inferred)
        
        # Determine most common type per column
        for col_name, types in column_samples.items():
            column_types[col_name] = Counter(types).most_common(1)[0][0]
        
        event = {
            'event_type': 'csv_document_analyzed',
            'tool': 'jdax',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'file_path': str(file_path),
            'file_size': file_path.stat().st_size,
            
            'delimiter': delimiter,
            'has_header': has_header,
            'headers': headers,
            'column_count': len(headers),
            'row_count': len(rows),
            'column_types': column_types,
            
            'sample_size': min(sample_size, len(rows))
        }
        
        self.documents_analyzed += 1
        self.total_records += len(rows)
        
        return event
    
    def observe_xml_document(self, file_path: Path) -> Dict:
        """
        Analyze an XML document.
        
        Args:
            file_path: Path to XML file
            
        Returns:
            Akasha event dictionary
        """
        tree = ET.parse(str(file_path))
        root = tree.getroot()
        
        def analyze_element(elem: ET.Element, depth: int = 0) -> Dict:
            """Recursively analyze XML element."""
            info = {
                'tag': elem.tag,
                'depth': depth,
                'attributes': dict(elem.attrib),
                'has_text': bool(elem.text and elem.text.strip()),
                'child_count': len(list(elem))
            }
            
            # Analyze children
            if len(list(elem)) > 0:
                child_tags = [child.tag for child in elem]
                info['child_tags'] = list(set(child_tags))
                info['child_tag_counts'] = dict(Counter(child_tags))
            
            return info
        
        # Analyze tree structure
        def traverse(elem: ET.Element, depth: int = 0, max_depth: int = 0) -> Tuple[int, int]:
            """Traverse tree to find max depth and node count."""
            node_count = 1
            max_depth = max(max_depth, depth)
            
            for child in elem:
                child_depth, child_count = traverse(child, depth + 1, max_depth)
                max_depth = max(max_depth, child_depth)
                node_count += child_count
            
            return max_depth, node_count
        
        max_depth, node_count = traverse(root)
        
        event = {
            'event_type': 'xml_document_analyzed',
            'tool': 'jdax',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'file_path': str(file_path),
            'file_size': file_path.stat().st_size,
            
            'root_tag': root.tag,
            'root_attributes': dict(root.attrib),
            'max_depth': max_depth,
            'node_count': node_count,
            'root_analysis': analyze_element(root)
        }
        
        self.documents_analyzed += 1
        return event
    
    def detect_anomalies(self, 
                        records: List[Dict],
                        field_name: str) -> List[Dict]:
        """
        Detect anomalies in a field across records.
        
        Args:
            records: List of record dictionaries
            field_name: Field to analyze
            
        Returns:
            List of anomaly events
        """
        values = [r.get(field_name) for r in records if field_name in r]
        
        if not values:
            return []
        
        anomalies = []
        
        # Type consistency check
        types = [self._infer_type(v) for v in values]
        type_counts = Counter(types)
        
        if len(type_counts) > 1:
            # Multiple types detected
            majority_type = type_counts.most_common(1)[0][0]
            
            for i, (record, value_type) in enumerate(zip(records, types)):
                if value_type != majority_type:
                    anomalies.append({
                        'event_type': 'data_anomaly_detected',
                        'tool': 'jdax',
                        'session_id': self.session_id,
                        'timestamp': datetime.utcnow().isoformat() + 'Z',
                        
                        'anomaly_type': 'type_inconsistency',
                        'field_name': field_name,
                        'record_index': i,
                        'expected_type': majority_type,
                        'actual_type': value_type,
                        'value': str(record.get(field_name))[:100]
                    })
        
        # Null/missing value detection
        null_count = sum(1 for v in values if v is None or v == "")
        null_ratio = null_count / len(values)
        
        if null_ratio > 0.1 and null_ratio < 0.9:
            # Partial missing data (not all, not none)
            anomalies.append({
                'event_type': 'data_anomaly_detected',
                'tool': 'jdax',
                'session_id': self.session_id,
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                
                'anomaly_type': 'partial_missing_data',
                'field_name': field_name,
                'null_count': null_count,
                'null_ratio': round(null_ratio, 4),
                'total_records': len(records)
            })
        
        # Outlier detection for numeric fields
        numeric_values = [v for v in values if isinstance(v, (int, float))]
        if len(numeric_values) > 10:
            mean = sum(numeric_values) / len(numeric_values)
            variance = sum((x - mean) ** 2 for x in numeric_values) / len(numeric_values)
            stddev = variance ** 0.5
            
            for i, record in enumerate(records):
                value = record.get(field_name)
                if isinstance(value, (int, float)):
                    z_score = abs((value - mean) / stddev) if stddev > 0 else 0
                    
                    if z_score > 3:  # Standard outlier threshold
                        anomalies.append({
                            'event_type': 'data_anomaly_detected',
                            'tool': 'jdax',
                            'session_id': self.session_id,
                            'timestamp': datetime.utcnow().isoformat() + 'Z',
                            
                            'anomaly_type': 'statistical_outlier',
                            'field_name': field_name,
                            'record_index': i,
                            'value': value,
                            'z_score': round(z_score, 2),
                            'mean': round(mean, 2),
                            'stddev': round(stddev, 2)
                        })
        
        self.anomalies_found.extend(anomalies)
        return anomalies
    
    def discover_relationships(self,
                              records: List[Dict],
                              field1: str,
                              field2: str) -> Dict:
        """
        Discover relationship between two fields.
        
        Args:
            records: List of record dictionaries
            field1: First field name
            field2: Second field name
            
        Returns:
            Relationship event
        """
        # Extract value pairs
        pairs = []
        for record in records:
            if field1 in record and field2 in record:
                pairs.append((record[field1], record[field2]))
        
        if not pairs:
            return {
                'event_type': 'relationship_analyzed',
                'tool': 'jdax',
                'session_id': self.session_id,
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                
                'field1': field1,
                'field2': field2,
                'relationship_type': 'no_data',
                'sample_size': 0
            }
        
        # Analyze cardinality
        field1_values = set(p[0] for p in pairs)
        field2_values = set(p[1] for p in pairs)
        
        # Check for 1:1 relationship
        value_map = {}
        is_one_to_one = True
        is_many_to_one = True
        
        for v1, v2 in pairs:
            if v1 in value_map:
                if value_map[v1] != v2:
                    is_one_to_one = False
            else:
                value_map[v1] = v2
        
        # Check for many:1 relationship
        reverse_map = defaultdict(set)
        for v1, v2 in pairs:
            reverse_map[v2].add(v1)
        
        is_many_to_one = all(len(v) == 1 for v in reverse_map.values())
        
        # Determine relationship type
        if is_one_to_one:
            relationship_type = "one_to_one"
        elif is_many_to_one:
            relationship_type = "many_to_one"
        else:
            relationship_type = "many_to_many"
        
        return {
            'event_type': 'relationship_analyzed',
            'tool': 'jdax',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'field1': field1,
            'field2': field2,
            'relationship_type': relationship_type,
            'field1_cardinality': len(field1_values),
            'field2_cardinality': len(field2_values),
            'sample_size': len(pairs)
        }
    
    def generate_session_summary(self) -> Dict:
        """
        Generate summary of analysis session.
        
        Returns:
            Session summary event
        """
        return {
            'event_type': 'jdax_session_summary',
            'tool': 'jdax',
            'session_id': self.session_id,
            'analyst_id': self.analyst_id,
            'case_id': self.case_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            
            'statistics': {
                'documents_analyzed': self.documents_analyzed,
                'total_records': self.total_records,
                'schemas_extracted': len(self.schemas_extracted),
                'anomalies_found': len(self.anomalies_found)
            }
        }


def main():
    """Command-line interface for JDAX adapter."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha JDAX Adapter v1.0 - Polyform Module")
        print("\nUsage:")
        print("  jdax_adapter.py json <analyst> <file.json>")
        print("  jdax_adapter.py csv <analyst> <file.csv>")
        print("  jdax_adapter.py xml <analyst> <file.xml>")
        print("  jdax_adapter.py anomalies <analyst> <file.json> <field>")
        print("  jdax_adapter.py relationship <analyst> <file.json> <field1> <field2>")
        print("\nExamples:")
        print("  jdax_adapter.py json alice data.json")
        print("  jdax_adapter.py csv alice data.csv")
        print("  jdax_adapter.py anomalies alice users.json age")
        print("  jdax_adapter.py relationship alice orders.json user_id product_id")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "json":
        if len(sys.argv) < 4:
            print("Usage: json <analyst> <file.json>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        file_path = Path(sys.argv[3])
        
        adapter = JDAXAdapter(analyst)
        event = adapter.observe_json_document(file_path)
        
        print(json.dumps(event, indent=2))
        
        summary = adapter.generate_session_summary()
        print(json.dumps(summary, indent=2))
    
    elif command == "csv":
        if len(sys.argv) < 4:
            print("Usage: csv <analyst> <file.csv>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        file_path = Path(sys.argv[3])
        
        adapter = JDAXAdapter(analyst)
        event = adapter.observe_csv_document(file_path)
        
        print(json.dumps(event, indent=2))
    
    elif command == "xml":
        if len(sys.argv) < 4:
            print("Usage: xml <analyst> <file.xml>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        file_path = Path(sys.argv[3])
        
        adapter = JDAXAdapter(analyst)
        event = adapter.observe_xml_document(file_path)
        
        print(json.dumps(event, indent=2))
    
    elif command == "anomalies":
        if len(sys.argv) < 5:
            print("Usage: anomalies <analyst> <file.json> <field>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        file_path = Path(sys.argv[3])
        field = sys.argv[4]
        
        adapter = JDAXAdapter(analyst)
        
        with open(file_path) as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            print("Error: JSON must be an array of objects", file=sys.stderr)
            sys.exit(1)
        
        anomalies = adapter.detect_anomalies(data, field)
        
        for anomaly in anomalies:
            print(json.dumps(anomaly, indent=2))
        
        print(f"\n✅ Found {len(anomalies)} anomalies", file=sys.stderr)
    
    elif command == "relationship":
        if len(sys.argv) < 6:
            print("Usage: relationship <analyst> <file.json> <field1> <field2>")
            sys.exit(1)
        
        analyst = sys.argv[2]
        file_path = Path(sys.argv[3])
        field1 = sys.argv[4]
        field2 = sys.argv[5]
        
        adapter = JDAXAdapter(analyst)
        
        with open(file_path) as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            print("Error: JSON must be an array of objects", file=sys.stderr)
            sys.exit(1)
        
        relationship = adapter.discover_relationships(data, field1, field2)
        
        print(json.dumps(relationship, indent=2))
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
