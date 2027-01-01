# Akasha × RE Tools Integration Guide
## Version 1.0 - Polyform Architecture

This document describes how to integrate reverse engineering tools with the Akasha system while maintaining the core philosophical principles of human control, transparency, and ethical analysis.

---

## Core Integration Principles

### 1. **Adapter Pattern (Not Control)**
Tools emit events; Akasha doesn't control tools.

```
[RE Tool] → (observe) → [Adapter] → (transform) → [Akasha Gate] → [Archive]
```

### 2. **Human-in-the-Loop**
Every workflow step requires explicit human approval via the coordinator.

### 3. **Descriptive, Not Prescriptive**
Adapters describe what they observe, never what it "means" (no malware scoring).

### 4. **Tool Independence**
No adapter depends on another adapter. Correlation happens post-facto.

---

## Tool Integration Matrix

| Tool | Fit Score | Adapter Status | Integration Method |
|------|-----------|----------------|-------------------|
| **strace** | 9.0/10 | ✅ Complete | Parse output files |
| **ltrace** | 9.0/10 | ✅ Complete | Parse output files |
| **Binary Ninja** | 9.0/10 | ✅ Complete | Python API or JSON export |
| **Radare2** | 8.7/10 | ✅ Complete | r2pipe or JSON export |
| **YARA** | 8.5/10 | ✅ Complete | Pattern match events |
| **tshark** | 8.3/10 | ✅ Complete | JSON output parsing |
| **IDA** | 8.8/10 | ⏳ Recommended | IDAPython scripts, export JSON |
| **Shiva** | ⏳ TBD | ✅ Complete (user) | ELF instrumentation events |
| **JADX** | ✅ Complete | ✅ Complete | Parse exports + manifest |
| **Ghidra** | ✅ Complete | ✅ Complete | Jython scripts → events |
| **Frida** | ✅ Complete | ✅ Complete | Hook observations only |

---

## Integration Patterns

### Pattern A: File-Based Integration (Preferred)
**Best for:** strace, ltrace, tshark, YARA, Ghidra exports

```python
# Tool runs independently
$ strace -o trace.out -tt -T /path/to/binary

# Adapter transforms output
$ python akasha_strace_adapter.py parse /path/to/binary analyst_id trace.out | \
  python akasha_gate.py invoke "observe_event" | \
  python akasha_archive.py append
```

**Advantages:**
- Zero runtime coupling
- Tool doesn't know Akasha exists
- Easy to replay/reanalyze
- Git-friendly workflow

### Pattern B: API-Based Integration
**Best for:** Binary Ninja, IDA, Radare2

```python
# Adapter uses tool's API
from binaryninja import BinaryViewType

def analyze_binary(bv, adapter):
    for func in bv.functions:
        event = adapter.observe_function(
            name=func.name,
            address=func.start,
            size=func.total_bytes
        )
        gate.invoke("observe_event", event)
```

**Advantages:**
- Rich semantic information
- Real-time analysis
- Can react to findings

**Cautions:**
- More coupling
- Requires tool to be running
- Version dependencies

### Pattern C: Export-Then-Parse
**Best for:** Ghidra, JADX, IDA

```python
# 1. Export from tool (manual or scripted)
# Ghidra: Run Akasha_Function_Exporter.py → functions.json

# 2. Adapter parses export
$ python akasha_ghidra_adapter.py parse functions.json
```

**Advantages:**
- Clean separation
- Supports batch processing
- Tool-agnostic format (JSON)

---

## Building a New Adapter

### Template Structure

```python
#!/usr/bin/env python3
"""
Akasha <TOOL> Adapter - Polyform Module
Version 1.0

Transforms <TOOL> observations into Akasha events.
"""

class ToolAdapter:
    def __init__(self, target: str, analyst_id: str):
        self.target = target
        self.analyst_id = analyst_id
        self.session_id = self._generate_session_id()
    
    def _generate_session_id(self) -> str:
        # Unique session ID for provenance
        pass
    
    def observe_<entity>(self, **kwargs) -> Dict:
        """Record observation of an entity."""
        return {
            "event_type": "<type>_discovered",
            "tool": "<tool_name>",
            "session": self.session_id,
            "target": self.target,
            "analyst": self.analyst_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "confidence": "high|medium|low|certain",
            "payload": {
                # Tool-specific data
            }
        }
```

### Required Methods

1. `observe_<entity>()` - Transform tool observation → Akasha event
2. `parse_<format>()` - Parse tool output files
3. `generate_session_report()` - Session metadata

### Event Schema Guidelines

```json
{
  "event_type": "descriptive_name",
  "tool": "tool_identifier",
  "session": "session_hash",
  "target": "what_is_being_analyzed",
  "analyst": "human_identifier",
  "timestamp": "ISO8601_UTC",
  "confidence": "certain|high|medium|low|speculative",
  "payload": {
    // Tool-specific observations
    // NO "malicious" flags
    // NO threat scores
    // ONLY facts
  }
}
```

---

## Workflow Integration

### Complete Analysis Workflow

```bash
# 1. Create a workflow
python akasha_tool_coordinator.py create hybrid_analysis com.example.app alice

# 2. Workflow suggests next step
python akasha_tool_coordinator.py next-steps wf_12345

# Output: "Step manifest_parse ready (tool: jadx)"

# 3. Human executes tool manually
jadx -d output/ app.apk

# 4. Parse tool output → events
python akasha_jadx_adapter.py parse-manifest com.example.app alice output/AndroidManifest.xml > events.jsonl

# 5. Ingest events through gate
cat events.jsonl | while read event; do
    echo "$event" | python akasha_gate.py invoke "observe_event"
done

# 6. Mark step complete
python akasha_tool_coordinator.py complete-step wf_12345 manifest_parse

# 7. Repeat for next steps...

# 8. Run correlation analysis
python akasha_correlation_engine.py analyze-all

# 9. Generate report
python akasha_correlation_engine.py generate-report > analysis_report.md
```

---

## Correlation Strategies

### Cross-Tool Correlation Examples

#### JNI Boundaries (JADX + Ghidra)
```python
# JADX observes: native method in Java
{
  "event_type": "function_discovered",
  "tool": "jadx",
  "payload": {
    "method_name": "nativeEncrypt",
    "is_native": true
  }
}

# Ghidra observes: native function
{
  "event_type": "function_discovered",
  "tool": "ghidra",
  "payload": {
    "name": "Java_com_example_Crypto_nativeEncrypt"
  }
}

# Correlation engine links them
{
  "correlation_type": "cross_boundary",
  "description": "JNI boundary: Crypto.nativeEncrypt → Java_com_example_Crypto_nativeEncrypt"
}
```

#### Runtime + Static (Frida + Ghidra)
```python
# Frida observes at runtime
{
  "event_type": "lifecycle_observed",
  "tool": "frida",
  "payload": {
    "class": "MainActivity",
    "method": "onCreate"
  }
}

# Ghidra analyzed same method
{
  "event_type": "function_discovered",
  "tool": "ghidra",
  "payload": {
    "name": "onCreate",
    "class": "MainActivity"
  }
}

# Correlation: runtime confirms static analysis
```

#### Syscall + Network (strace + tshark)
```python
# strace observes socket()
{
  "event_type": "syscall_observed",
  "tool": "strace",
  "payload": {
    "syscall": "connect",
    "address": "192.168.1.100",
    "port": 443
  }
}

# tshark observes TLS handshake
{
  "event_type": "network_packet_observed",
  "tool": "tshark",
  "payload": {
    "dst_ip": "192.168.1.100",
    "dst_port": 443,
    "protocol": "TLS"
  }
}

# Correlation: syscall → network traffic
```

---

## Priority Integration Roadmap

### Phase 1: Core Runtime Observation (Q1 2026)
- ✅ strace (syscall ground truth)
- ✅ ltrace (library call tracking)
- ✅ Frida (runtime hooks)

### Phase 2: Static Analysis Depth (Q2 2026)
- ✅ Binary Ninja (clean IR)
- ✅ Radare2 (scriptable analysis)
- ⏳ IDA (industry standard)

### Phase 3: Specialized Analysis (Q3 2026)
- ✅ YARA (pattern matching)
- ✅ tshark (network behavior)
- ⏳ Binwalk (firmware extraction)

### Phase 4: Advanced (Q4 2026)
- ✅ Shiva (ELF manipulation - user implemented)
- ⏳ Custom tool integrations

---

## Tool-Specific Notes

### strace Integration (✅ Complete)

**Command patterns:**
```bash
# Full trace with timestamps and durations
strace -o trace.out -tt -T -f /path/to/binary args

# Summary only
strace -c /path/to/binary > summary.txt 2>&1

# Follow children
strace -f -o trace.out /path/to/binary

# Filter syscalls
strace -e trace=network,file -o trace.out /path/to/binary
```

**Adapter features:**
- Syscall categorization
- File operation tracking
- Network operation extraction
- Process event observation
- Behavioral summary generation

### Binary Ninja Integration (⏳ Recommended Next)

**Adapter outline:**
```python
class BinaryNinjaAdapter:
    def analyze_function(self, func: Function):
        # BNIL → Akasha events
        for block in func.basic_blocks:
            for insn in block:
                self.observe_instruction(...)
    
    def observe_function_call(self, caller, callee):
        # Call graph → events
        pass
```

**Benefits:**
- Clean intermediate representation (BNIL)
- Strong type inference
- API-friendly

### Radare2 Integration (⏳ Recommended)

**Adapter outline:**
```python
import r2pipe

class Radare2Adapter:
    def __init__(self, binary):
        self.r2 = r2pipe.open(binary)
        self.r2.cmd('aaa')  # Analyze all
    
    def export_functions(self):
        funcs = self.r2.cmdj('aflj')  # JSON
        for func in funcs:
            yield self.observe_function(func)
```

**Benefits:**
- Scriptable via r2pipe
- JSON output everywhere
- Extremely flexible

### YARA Integration (⏳ Recommended)

**Adapter outline:**
```python
import yara

class YARAAdapter:
    def scan_file(self, rules_path, target):
        rules = yara.compile(filepath=rules_path)
        matches = rules.match(target)
        
        for match in matches:
            yield self.observe_match(
                rule_name=match.rule,
                strings=match.strings,
                tags=match.tags
            )
```

**Event type:**
```json
{
  "event_type": "pattern_matched",
  "tool": "yara",
  "payload": {
    "rule_name": "CryptoConstants",
    "namespace": "malware",
    "tags": ["crypto", "strings"],
    "matches": [...]
  }
}
```

---

## Testing New Adapters

### Validation Checklist

- [ ] Events pass through Gate without permission errors
- [ ] Events are archived with valid hashes
- [ ] Correlation engine can parse events
- [ ] No PII leakage in events
- [ ] No "malicious" or threat-scoring language
- [ ] Proper provenance (analyst ID, session ID, timestamps)
- [ ] Documentation of event schema
- [ ] Example usage in docstrings

### Integration Test Pattern

```python
def test_adapter_integration():
    # 1. Create adapter
    adapter = NewToolAdapter("target", "test_analyst")
    
    # 2. Generate sample event
    event = adapter.observe_entity(...)
    
    # 3. Validate event structure
    assert "event_type" in event
    assert "tool" in event
    assert "confidence" in event
    
    # 4. Pass through gate
    gate = AkashaGate()
    record = gate.invoke("observe_event", event)
    
    # 5. Archive
    archive = AkashaArchive()
    hash_val = archive.append(record)
    
    # 6. Verify persistence
    retrieved = archive.find_by_hash(hash_val[:8])
    assert retrieved is not None
```

---

## Legal/Ethical Considerations

### Permitted Use Cases
✅ Analyzing software you own or have permission to analyze  
✅ Security research with proper authorization  
✅ Academic research on your own code  
✅ Malware analysis in isolated lab environments  
✅ Vulnerability research for responsible disclosure

### Prohibited Use Cases
❌ Analyzing software without authorization  
❌ Bypassing DRM or license checks  
❌ Creating exploits for malicious purposes  
❌ Analyzing competitor software to steal IP  
❌ Reverse engineering with intent to harm

### Adapter Design Constraints

**MUST:**
- Only observe, never modify
- Document all observations
- Require human approval for workflows
- Maintain chain of custody (provenance)

**MUST NOT:**
- Execute code autonomously
- Make "malicious" determinations
- Perform actions without human approval
- Store PII without consent

---

## Troubleshooting

### Common Issues

**Problem:** Gate rejects events with PermissionDeniedError

**Solution:** Use `observe_event` intent or extend LAW:
```python
gate = AkashaGate()
gate.extend_law({"custom_intent"})
```

---

**Problem:** Correlation engine doesn't link events

**Solution:** Check event signatures. Use consistent naming:
```python
# Good: consistent class names
{"class_name": "com.example.MainActivity"}

# Bad: inconsistent references
{"class": "MainActivity"} vs {"class_name": "com.example.MainActivity"}
```

---

**Problem:** Adapter generates too many events

**Solution:** Use summary events or batch processing:
```python
# Instead of 1 event per syscall
# Generate periodic summaries
def generate_summary_every_n_events(n=100):
    ...
```

---

## Reference Implementations

1. **akasha_strace_adapter.py** - File-based parsing (strace output)
2. **akasha_jadx_adapter.py** - Export-then-parse (Android analysis)
3. **akasha_ghidra_adapter.py** (in Ghidra scripts) - Script-based export
4. **akasha_frida_adapter.py** (observe_lifecycle.js) - Runtime observation

Study these for patterns before building new adapters.

---

## Community Contributions

Want to add support for a new tool?

1. Fork the repository
2. Build adapter following this guide
3. Add integration tests
4. Document event schema
5. Submit PR with:
   - Adapter code
   - Example usage
   - Test coverage
   - Update to this guide

---

## Version History

- **v1.0** (2026-01-06): Initial integration guide
  - Core adapters: JADX, Ghidra, Frida, strace
  - Workflow coordinator
  - Correlation engine

---

## Contact & Support

For questions about tool integration:
- Review existing adapters in `/adapters/`
- Check ARCHITECTURE.md for system design
- Read THREAT_MODEL.md for security constraints

Remember: **Akasha observes, you decide.**
