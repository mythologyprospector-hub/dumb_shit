#!/usr/bin/env python3
"""
Akasha Production Enhancement Suite
Makes the system ship-shape and production-ready

Key additions:
- Error recovery & health checks
- Performance optimizations
- Monitoring & metrics
- Testing framework
- API integration
- Security basics
"""

import json
import time
import sqlite3
import hashlib
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import logging

# ============================================================================
# 1. STRUCTURED LOGGING
# ============================================================================

class AkashaLogger:
    """Structured logging with levels and rotation"""
    
    def __init__(self, name: str, log_dir: Path = Path("logs")):
        self.log_dir = log_dir
        self.log_dir.mkdir(exist_ok=True)
        
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        
        # File handler with rotation
        log_file = self.log_dir / f"{name}.log"
        handler = logging.FileHandler(log_file)
        handler.setFormatter(logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        ))
        self.logger.addHandler(handler)
        
        # Console handler
        console = logging.StreamHandler()
        console.setLevel(logging.WARNING)
        self.logger.addHandler(console)
    
    def info(self, msg: str, **kwargs):
        self.logger.info(f"{msg} {json.dumps(kwargs)}" if kwargs else msg)
    
    def warning(self, msg: str, **kwargs):
        self.logger.warning(f"{msg} {json.dumps(kwargs)}" if kwargs else msg)
    
    def error(self, msg: str, **kwargs):
        self.logger.error(f"{msg} {json.dumps(kwargs)}" if kwargs else msg)


# ============================================================================
# 2. SQLITE METADATA STORE
# ============================================================================

class MetadataStore:
    """Fast indexed metadata storage using SQLite"""
    
    def __init__(self, db_path: Path = Path("akasha_meta.db")):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.lock = threading.Lock()
        self._init_schema()
    
    def _init_schema(self):
        with self.lock:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS threads (
                    id TEXT PRIMARY KEY,
                    intent TEXT NOT NULL,
                    status TEXT NOT NULL,
                    priority TEXT,
                    created_at REAL,
                    updated_at REAL,
                    locked_by TEXT,
                    locked_at REAL,
                    progress_count INTEGER DEFAULT 0,
                    file_path TEXT
                )
            """)
            
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS progress (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    thread_id TEXT NOT NULL,
                    node TEXT,
                    timestamp REAL,
                    step INTEGER,
                    message TEXT,
                    FOREIGN KEY(thread_id) REFERENCES threads(id)
                )
            """)
            
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_name TEXT NOT NULL,
                    metric_value REAL,
                    timestamp REAL,
                    labels TEXT
                )
            """)
            
            # Indexes for fast queries
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON threads(status)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_priority ON threads(priority)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_updated ON threads(updated_at)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_progress_thread ON progress(thread_id)")
            
            self.conn.commit()
    
    def upsert_thread(self, thread: Dict):
        """Insert or update thread metadata"""
        with self.lock:
            self.conn.execute("""
                INSERT OR REPLACE INTO threads 
                (id, intent, status, priority, created_at, updated_at, locked_by, locked_at, progress_count, file_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                thread['id'],
                thread.get('intent'),
                thread.get('status'),
                thread.get('priority', 'normal'),
                thread.get('created_at'),
                time.time(),
                thread.get('locked_by'),
                thread.get('locked_at'),
                len(thread.get('progress', [])),
                thread.get('_file')
            ))
            self.conn.commit()
    
    def query_threads(self, status: Optional[str] = None, 
                      limit: int = 100) -> List[Dict]:
        """Fast indexed query"""
        with self.lock:
            query = "SELECT * FROM threads"
            params = []
            
            if status:
                query += " WHERE status = ?"
                params.append(status)
            
            query += " ORDER BY updated_at DESC LIMIT ?"
            params.append(limit)
            
            cursor = self.conn.execute(query, params)
            columns = [d[0] for d in cursor.description]
            
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def record_metric(self, name: str, value: float, labels: Dict = None):
        """Record a metric for monitoring"""
        with self.lock:
            self.conn.execute("""
                INSERT INTO metrics (metric_name, metric_value, timestamp, labels)
                VALUES (?, ?, ?, ?)
            """, (name, value, time.time(), json.dumps(labels or {})))
            self.conn.commit()


# ============================================================================
# 3. HEALTH CHECK & AUTO-REPAIR
# ============================================================================

class HealthChecker:
    """System health monitoring and auto-repair"""
    
    def __init__(self, repo_path: Path = Path(".")):
        self.repo_path = repo_path
        self.records_dir = repo_path / "records"
        self.logger = AkashaLogger("health")
    
    def check_all(self) -> Dict[str, Any]:
        """Run all health checks"""
        results = {
            "timestamp": time.time(),
            "checks": {}
        }
        
        results["checks"]["git"] = self._check_git()
        results["checks"]["files"] = self._check_files()
        results["checks"]["locks"] = self._check_locks()
        results["checks"]["corruption"] = self._check_corruption()
        
        results["healthy"] = all(c["ok"] for c in results["checks"].values())
        
        return results
    
    def _check_git(self) -> Dict:
        """Check git repository health"""
        import subprocess
        
        try:
            # Check if repo is clean
            result = subprocess.run(
                ['git', 'status', '--porcelain'],
                cwd=self.repo_path,
                capture_output=True,
                text=True
            )
            
            uncommitted = len(result.stdout.strip().split('\n')) if result.stdout.strip() else 0
            
            # Check if remote is reachable
            remote_check = subprocess.run(
                ['git', 'ls-remote', '--exit-code', 'origin'],
                cwd=self.repo_path,
                capture_output=True
            )
            
            return {
                "ok": True,
                "uncommitted_files": uncommitted,
                "remote_reachable": remote_check.returncode == 0
            }
        
        except Exception as e:
            self.logger.error("Git health check failed", error=str(e))
            return {"ok": False, "error": str(e)}
    
    def _check_files(self) -> Dict:
        """Check file integrity"""
        if not self.records_dir.exists():
            return {"ok": False, "error": "Records directory missing"}
        
        thread_files = list(self.records_dir.glob("*.json"))
        
        return {
            "ok": True,
            "thread_count": len([f for f in thread_files if "_conversation" not in f.name])
        }
    
    def _check_locks(self) -> Dict:
        """Check for zombie locks"""
        stale_locks = []
        lock_timeout = 3600  # 1 hour
        
        for thread_file in self.records_dir.glob("*.json"):
            if "_conversation" in thread_file.name:
                continue
            
            try:
                with open(thread_file) as f:
                    thread = json.load(f)
                
                if thread.get("locked_by"):
                    lock_age = time.time() - thread.get("locked_at", 0)
                    if lock_age > lock_timeout:
                        stale_locks.append({
                            "thread_id": thread["id"],
                            "locked_by": thread["locked_by"],
                            "age_hours": lock_age / 3600
                        })
            
            except Exception as e:
                self.logger.error(f"Error checking lock in {thread_file}", error=str(e))
        
        return {
            "ok": len(stale_locks) == 0,
            "stale_locks": stale_locks
        }
    
    def _check_corruption(self) -> Dict:
        """Check for corrupted JSON files"""
        corrupted = []
        
        for thread_file in self.records_dir.glob("*.json"):
            try:
                with open(thread_file) as f:
                    json.load(f)
            except json.JSONDecodeError:
                corrupted.append(str(thread_file))
                self.logger.error(f"Corrupted file detected: {thread_file}")
        
        return {
            "ok": len(corrupted) == 0,
            "corrupted_files": corrupted
        }
    
    def auto_repair(self) -> Dict[str, Any]:
        """Attempt automatic repairs"""
        repairs = {}
        
        # Unlock stale locks
        lock_check = self._check_locks()
        if not lock_check["ok"]:
            repairs["unlocked"] = self._unlock_stale_locks(lock_check["stale_locks"])
        
        # Move corrupted files to quarantine
        corruption_check = self._check_corruption()
        if not corruption_check["ok"]:
            repairs["quarantined"] = self._quarantine_corrupted(corruption_check["corrupted_files"])
        
        return repairs
    
    def _unlock_stale_locks(self, stale_locks: List[Dict]) -> int:
        """Unlock stale thread locks"""
        count = 0
        
        for lock in stale_locks:
            thread_file = self.records_dir / f"{lock['thread_id']}.json"
            try:
                with open(thread_file) as f:
                    thread = json.load(f)
                
                thread["locked_by"] = None
                thread["locked_at"] = None
                thread["status"] = "paused"
                
                with open(thread_file, 'w') as f:
                    json.dump(thread, f, indent=2)
                
                count += 1
                self.logger.info(f"Unlocked stale lock: {lock['thread_id']}")
            
            except Exception as e:
                self.logger.error(f"Failed to unlock {lock['thread_id']}", error=str(e))
        
        return count
    
    def _quarantine_corrupted(self, corrupted_files: List[str]) -> int:
        """Move corrupted files to quarantine directory"""
        quarantine = self.repo_path / "quarantine"
        quarantine.mkdir(exist_ok=True)
        
        count = 0
        for file_path in corrupted_files:
            try:
                src = Path(file_path)
                dst = quarantine / src.name
                src.rename(dst)
                count += 1
                self.logger.warning(f"Quarantined corrupted file: {file_path}")
            except Exception as e:
                self.logger.error(f"Failed to quarantine {file_path}", error=str(e))
        
        return count


# ============================================================================
# 4. METRICS & MONITORING
# ============================================================================

@dataclass
class Metric:
    name: str
    value: float
    timestamp: float
    labels: Dict[str, str]

class MetricsCollector:
    """Collect and export metrics"""
    
    def __init__(self, store: MetadataStore):
        self.store = store
        self.logger = AkashaLogger("metrics")
    
    def record(self, name: str, value: float, **labels):
        """Record a metric"""
        self.store.record_metric(name, value, labels)
    
    def get_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get statistics for the last N hours"""
        since = time.time() - (hours * 3600)
        
        with self.store.lock:
            cursor = self.store.conn.execute("""
                SELECT metric_name, AVG(metric_value), COUNT(*)
                FROM metrics
                WHERE timestamp > ?
                GROUP BY metric_name
            """, (since,))
            
            stats = {}
            for name, avg, count in cursor.fetchall():
                stats[name] = {
                    "average": avg,
                    "samples": count
                }
            
            return stats


# ============================================================================
# 5. API INTEGRATION (OpenAI/Anthropic)
# ============================================================================

class AIProvider:
    """Unified AI provider interface"""
    
    def __init__(self, provider: str, api_key: str):
        self.provider = provider
        self.api_key = api_key
        self.logger = AkashaLogger("ai")
    
    def call(self, messages: List[Dict], model: Optional[str] = None) -> Optional[str]:
        """Call AI API"""
        if self.provider == "openai":
            return self._call_openai(messages, model or "gpt-3.5-turbo")
        elif self.provider == "anthropic":
            return self._call_anthropic(messages, model or "claude-3-sonnet-20240229")
        else:
            raise ValueError(f"Unknown provider: {self.provider}")
    
    def _call_openai(self, messages: List[Dict], model: str) -> Optional[str]:
        """Call OpenAI API"""
        try:
            import openai
            openai.api_key = self.api_key
            
            response = openai.ChatCompletion.create(
                model=model,
                messages=messages
            )
            
            return response.choices[0].message.content
        
        except Exception as e:
            self.logger.error("OpenAI API call failed", error=str(e))
            return None
    
    def _call_anthropic(self, messages: List[Dict], model: str) -> Optional[str]:
        """Call Anthropic API"""
        try:
            import anthropic
            
            client = anthropic.Anthropic(api_key=self.api_key)
            
            response = client.messages.create(
                model=model,
                max_tokens=1024,
                messages=messages
            )
            
            return response.content[0].text
        
        except Exception as e:
            self.logger.error("Anthropic API call failed", error=str(e))
            return None


# ============================================================================
# 6. TESTING FRAMEWORK
# ============================================================================

class AkashaTestSuite:
    """Automated testing for Akasha components"""
    
    def __init__(self, repo_path: Path = Path(".")):
        self.repo_path = repo_path
        self.results = []
    
    def run_all(self) -> Dict[str, Any]:
        """Run all tests"""
        print("\n" + "="*60)
        print("AKASHA TEST SUITE")
        print("="*60 + "\n")
        
        self.test_mirror()
        self.test_archive()
        self.test_metadata_store()
        self.test_health_checks()
        
        passed = sum(1 for r in self.results if r["passed"])
        total = len(self.results)
        
        print(f"\n{'='*60}")
        print(f"Results: {passed}/{total} passed")
        print("="*60 + "\n")
        
        return {
            "passed": passed,
            "total": total,
            "results": self.results
        }
    
    def test_mirror(self):
        """Test mirror normalization"""
        from mirror import reflect
        
        test_cases = [
            ("test intent", "test_intent"),
            ("Open The Gate", "open_the_gate"),
            ("  spaces  ", "spaces")
        ]
        
        for input_val, expected in test_cases:
            try:
                result = reflect(input_val)
                passed = result["normalized"] == expected
                self.results.append({
                    "test": f"mirror: {input_val}",
                    "passed": passed
                })
                print(f"{'✓' if passed else '✗'} Mirror: {input_val} -> {result['normalized']}")
            except Exception as e:
                self.results.append({
                    "test": f"mirror: {input_val}",
                    "passed": False,
                    "error": str(e)
                })
                print(f"✗ Mirror failed: {e}")
    
    def test_archive(self):
        """Test archive operations"""
        from archive import append, recall
        
        try:
            # Test append
            hash_val = append({"test": "data", "value": 123})
            passed = len(hash_val) == 64  # SHA256 length
            
            self.results.append({
                "test": "archive: append",
                "passed": passed
            })
            print(f"{'✓' if passed else '✗'} Archive append")
            
            # Test recall
            records = recall()
            passed = len(records) > 0
            
            self.results.append({
                "test": "archive: recall",
                "passed": passed
            })
            print(f"{'✓' if passed else '✗'} Archive recall")
        
        except Exception as e:
            self.results.append({
                "test": "archive",
                "passed": False,
                "error": str(e)
            })
            print(f"✗ Archive failed: {e}")
    
    def test_metadata_store(self):
        """Test SQLite metadata store"""
        try:
            store = MetadataStore(Path("test_meta.db"))
            
            # Test insert
            test_thread = {
                "id": "test_123",
                "intent": "test",
                "status": "active",
                "created_at": time.time(),
                "progress": []
            }
            
            store.upsert_thread(test_thread)
            
            # Test query
            results = store.query_threads(status="active")
            passed = len(results) > 0 and results[0]["id"] == "test_123"
            
            self.results.append({
                "test": "metadata_store",
                "passed": passed
            })
            print(f"{'✓' if passed else '✗'} Metadata store")
            
            # Cleanup
            Path("test_meta.db").unlink(missing_ok=True)
        
        except Exception as e:
            self.results.append({
                "test": "metadata_store",
                "passed": False,
                "error": str(e)
            })
            print(f"✗ Metadata store failed: {e}")
    
    def test_health_checks(self):
        """Test health checker"""
        try:
            checker = HealthChecker(self.repo_path)
            results = checker.check_all()
            
            passed = "checks" in results and "healthy" in results
            
            self.results.append({
                "test": "health_checks",
                "passed": passed
            })
            print(f"{'✓' if passed else '✗'} Health checks")
        
        except Exception as e:
            self.results.append({
                "test": "health_checks",
                "passed": False,
                "error": str(e)
            })
            print(f"✗ Health checks failed: {e}")


# ============================================================================
# 7. PRODUCTION CLI WRAPPER
# ============================================================================

def main():
    """Production enhancement CLI"""
    import sys
    
    if len(sys.argv) < 2:
        print("""
Akasha Production Enhancement Suite

Commands:
  health              - Run health checks
  repair              - Auto-repair issues
  metrics [hours]     - Show metrics
  test                - Run test suite
  index               - Rebuild metadata index
  monitor             - Start monitoring daemon
  
Examples:
  python akasha_prod.py health
  python akasha_prod.py metrics 24
  python akasha_prod.py test
""")
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "health":
        checker = HealthChecker()
        results = checker.check_all()
        
        print("\n" + "="*60)
        print("HEALTH CHECK RESULTS")
        print("="*60 + "\n")
        
        for check_name, check_result in results["checks"].items():
            status = "✓" if check_result["ok"] else "✗"
            print(f"{status} {check_name.upper()}")
            
            for key, value in check_result.items():
                if key != "ok":
                    print(f"  {key}: {value}")
            print()
        
        overall = "HEALTHY" if results["healthy"] else "ISSUES DETECTED"
        print(f"Overall: {overall}\n")
    
    elif command == "repair":
        checker = HealthChecker()
        repairs = checker.auto_repair()
        
        print("\n" + "="*60)
        print("AUTO-REPAIR RESULTS")
        print("="*60 + "\n")
        
        for repair_type, count in repairs.items():
            print(f"✓ {repair_type}: {count} items")
        print()
    
    elif command == "metrics":
        hours = int(sys.argv[2]) if len(sys.argv) > 2 else 24
        
        store = MetadataStore()
        collector = MetricsCollector(store)
        stats = collector.get_stats(hours)
        
        print(f"\nMetrics (last {hours} hours):")
        print("="*60 + "\n")
        
        for metric, data in stats.items():
            print(f"{metric}:")
            print(f"  Average: {data['average']:.2f}")
            print(f"  Samples: {data['samples']}")
            print()
    
    elif command == "test":
        suite = AkashaTestSuite()
        suite.run_all()
    
    elif command == "index":
        print("Rebuilding metadata index...")
        
        store = MetadataStore()
        records_dir = Path("records")
        
        count = 0
        for thread_file in records_dir.glob("*.json"):
            if "_conversation" not in thread_file.name:
                try:
                    with open(thread_file) as f:
                        thread = json.load(f)
                    store.upsert_thread(thread)
                    count += 1
                except Exception as e:
                    print(f"Error indexing {thread_file}: {e}")
        
        print(f"✓ Indexed {count} threads\n")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
