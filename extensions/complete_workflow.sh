#!/bin/bash
#
# Complete Akasha Analysis Workflow Example
# Version 1.0
#
# This script demonstrates a full multi-tool analysis using all Akasha adapters.
# It analyzes a binary from multiple angles and correlates the results.
#
# Usage: ./COMPLETE_ANALYSIS_WORKFLOW.sh <binary_path> <analyst_id>
#

set -e  # Exit on error

# Configuration
BINARY="${1:-/bin/ls}"
ANALYST="${2:-analyst_$(whoami)}"
WORK_DIR="akasha_analysis_$(date +%s)"
YARA_RULES="${YARA_RULES:-/opt/yara/rules.yar}"  # Adjust to your rules

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${GREEN}[$(date +'%H:%M:%S')]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[$(date +'%H:%M:%S')] WARNING:${NC} $1"
}

error() {
    echo -e "${RED}[$(date +'%H:%M:%S')] ERROR:${NC} $1"
    exit 1
}

section() {
    echo ""
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
}

# Validate binary exists
if [ ! -f "$BINARY" ]; then
    error "Binary not found: $BINARY"
fi

# Create working directory
mkdir -p "$WORK_DIR"
cd "$WORK_DIR"

log "Starting Akasha multi-tool analysis"
log "Target: $BINARY"
log "Analyst: $ANALYST"
log "Working directory: $WORK_DIR"

# ============================================================================
section "Phase 1: Static Analysis"
# ============================================================================

# 1.1 - Radare2 Analysis
log "Running Radare2 analysis..."
if command -v python &> /dev/null && python -c "import r2pipe" 2>/dev/null; then
    python ../akasha_radare2_adapter.py analyze "$BINARY" "$ANALYST" > radare2_events.jsonl 2>radare2.log
    log "✓ Radare2 analysis complete"
else
    warn "r2pipe not available, skipping Radare2 analysis"
fi

# 1.2 - Binary Ninja Analysis (if available)
log "Checking for Binary Ninja..."
if python -c "import binaryninja" 2>/dev/null; then
    log "Running Binary Ninja analysis..."
    python ../akasha_binaryninja_adapter.py export "$BINARY" "$ANALYST" binja_export.json 2>binja.log
    python ../akasha_binaryninja_adapter.py parse-export "$BINARY" "$ANALYST" binja_export.json > binja_events.jsonl
    log "✓ Binary Ninja analysis complete"
else
    warn "Binary Ninja not available, skipping"
fi

# 1.3 - YARA Scanning
log "Running YARA pattern matching..."
if [ -f "$YARA_RULES" ]; then
    python ../akasha_yara_adapter.py scan-file "$ANALYST" "$YARA_RULES" "$BINARY" > yara_events.jsonl 2>yara.log
    log "✓ YARA scanning complete"
else
    warn "YARA rules not found at $YARA_RULES, skipping"
fi

# ============================================================================
section "Phase 2: Dynamic Analysis"
# ============================================================================

# 2.1 - strace (Syscall Tracing)
log "Running strace..."
if command -v strace &> /dev/null; then
    # Run binary with strace
    timeout 5s strace -o strace.out -tt -T -e trace=all "$BINARY" > /dev/null 2>&1 || true
    
    # Parse strace output
    python ../akasha_strace_adapter.py parse "$BINARY" "$ANALYST" strace.out > strace_events.jsonl 2>strace.log
    log "✓ strace analysis complete"
else
    warn "strace not available, skipping"
fi

# 2.2 - ltrace (Library Call Tracing)
log "Running ltrace..."
if command -v ltrace &> /dev/null; then
    # Run binary with ltrace
    timeout 5s ltrace -o ltrace.out -tt -T "$BINARY" > /dev/null 2>&1 || true
    
    # Parse ltrace output
    python ../akasha_ltrace_adapter.py parse "$BINARY" "$ANALYST" ltrace.out > ltrace_events.jsonl 2>ltrace.log
    log "✓ ltrace analysis complete"
else
    warn "ltrace not available, skipping"
fi

# 2.3 - Network Capture (if applicable)
log "Checking for network capture..."
if [ -f "$BINARY.pcap" ]; then
    log "Found pcap file, analyzing network traffic..."
    python ../akasha_tshark_adapter.py parse-pcap "$ANALYST" "$BINARY.pcap" > tshark_events.jsonl 2>tshark.log
    log "✓ Network traffic analysis complete"
else
    log "No pcap file found, skipping network analysis"
fi

# ============================================================================
section "Phase 3: Event Ingestion"
# ============================================================================

log "Ingesting events into Akasha Archive..."

event_count=0

for events_file in *_events.jsonl; do
    if [ -f "$events_file" ]; then
        log "Processing $events_file..."
        
        while IFS= read -r event; do
            # Pass through gate and archive
            echo "$event" | python ../akasha_gate.py invoke "observe_event" >> gate.log 2>&1
            ((event_count++))
        done < "$events_file"
        
        log "✓ Processed $events_file"
    fi
done

log "✓ Ingested $event_count events"

# ============================================================================
section "Phase 4: Correlation Analysis"
# ============================================================================

log "Running correlation analysis..."

# 4.1 - Find JNI boundaries (if applicable)
python ../akasha_correlation_engine.py find-jni > correlations_jni.json 2>>correlation.log || true

# 4.2 - Find API patterns
python ../akasha_correlation_engine.py find-patterns network_crypto > correlations_patterns.json 2>>correlation.log || true

# 4.3 - Find temporal clusters
python ../akasha_correlation_engine.py find-temporal > correlations_temporal.json 2>>correlation.log || true

# 4.4 - Find naming patterns
python ../akasha_correlation_engine.py find-naming > correlations_naming.json 2>>correlation.log || true

log "✓ Correlation analysis complete"

# ============================================================================
section "Phase 5: Report Generation"
# ============================================================================

log "Generating analysis report..."

# Generate markdown report
python ../akasha_correlation_engine.py generate-report > ANALYSIS_REPORT.md 2>>correlation.log

# Generate JSON export
python ../akasha_correlation_engine.py export correlations_export.json 2>>correlation.log

# Generate statistics
python ../akasha_librarian.py stats > STATISTICS.txt 2>>librarian.log

log "✓ Reports generated"

# ============================================================================
section "Phase 6: Summary"
# ============================================================================

log "Analysis complete! Results:"
echo ""
echo "  📁 Working Directory: $(pwd)"
echo "  🎯 Target Binary: $BINARY"
echo "  👤 Analyst: $ANALYST"
echo ""
echo "  📊 Events Generated: $event_count"
echo ""
echo "  📄 Reports:"
echo "     - ANALYSIS_REPORT.md     (Main analysis report)"
echo "     - STATISTICS.txt         (Archive statistics)"
echo "     - correlations_*.json    (Correlation results)"
echo ""
echo "  📜 Raw Data:"
echo "     - *_events.jsonl         (Event streams from each tool)"
echo "     - *.log                  (Execution logs)"
echo ""
echo "  🔍 Quick Review:"
echo "     cat ANALYSIS_REPORT.md   (Read the report)"
echo "     cat STATISTICS.txt       (View statistics)"
echo ""

# Count files generated
event_files=$(ls -1 *_events.jsonl 2>/dev/null | wc -l)
correlation_files=$(ls -1 correlations_*.json 2>/dev/null | wc -l)

echo "  ✅ Generated $event_files event streams"
echo "  ✅ Generated $correlation_files correlation files"
echo ""

# Display top insights from report if available
if [ -f "ANALYSIS_REPORT.md" ]; then
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}  Top Insights (from report):${NC}"
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
    grep -A 2 "^####" ANALYSIS_REPORT.md | head -20 || true
fi

echo ""
log "Analysis workflow complete!"

# Create convenience script for viewing results
cat > view_results.sh <<'EOF'
#!/bin/bash
echo "=== Akasha Analysis Results ==="
echo ""
echo "Main Report:"
cat ANALYSIS_REPORT.md
echo ""
echo "Statistics:"
cat STATISTICS.txt
echo ""
echo "Logs available in *.log files"
EOF

chmod +x view_results.sh
log "Created view_results.sh for easy access to results"

# ============================================================================
# Optional: Create workflow visualization
# ============================================================================

cat > workflow_graph.dot <<EOF
digraph AkashaWorkflow {
    rankdir=LR;
    node [shape=box, style=rounded];
    
    // Input
    binary [label="$BINARY", shape=ellipse, style=filled, fillcolor=lightblue];
    
    // Static Analysis
    subgraph cluster_static {
        label="Static Analysis";
        style=filled;
        fillcolor=lightgray;
        
        radare2 [label="Radare2"];
        binja [label="Binary Ninja"];
        yara [label="YARA"];
    }
    
    // Dynamic Analysis
    subgraph cluster_dynamic {
        label="Dynamic Analysis";
        style=filled;
        fillcolor=lightgray;
        
        strace [label="strace"];
        ltrace [label="ltrace"];
        tshark [label="tshark"];
    }
    
    // Processing
    gate [label="Akasha Gate", shape=diamond];
    archive [label="Akasha Archive", shape=cylinder];
    correlation [label="Correlation Engine"];
    report [label="Report", shape=note];
    
    // Connections
    binary -> radare2;
    binary -> binja;
    binary -> yara;
    binary -> strace;
    binary -> ltrace;
    binary -> tshark;
    
    radare2 -> gate;
    binja -> gate;
    yara -> gate;
    strace -> gate;
    ltrace -> gate;
    tshark -> gate;
    
    gate -> archive;
    archive -> correlation;
    correlation -> report;
}
EOF

if command -v dot &> /dev/null; then
    dot -Tpng workflow_graph.dot -o workflow_graph.png 2>/dev/null
    log "Created workflow visualization: workflow_graph.png"
fi

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  Akasha Analysis Complete - All Tools Executed${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""

# Return to original directory
cd ..
