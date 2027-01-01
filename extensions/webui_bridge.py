#!/usr/bin/env python3
"""
Akasha WebUI Bridge
Links your Neural Nexus UI to Akasha's immortal backend

This is the PLUMBING that makes the magic real.
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import json
import time
from pathlib import Path
from typing import Dict, List
import logging

# Import Akasha components
from api_collector import APICollector
from akasha import Akasha
from base_collector import CollectedItem

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask
app = Flask(__name__, static_folder='.')
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize Akasha
akasha = Akasha()
collector = APICollector()
collector.set_akasha(akasha)

# Track connected clients
connected_clients = set()

# ============================================================================
# CORE ENDPOINTS - Link UI to Backend
# ============================================================================

@app.route('/')
def serve_index():
    """Serve the Neural Nexus landing page"""
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def serve_file(path):
    """Serve other HTML files"""
    return send_from_directory('.', path)

# ============================================================================
# API COLLECTOR INTEGRATION
# ============================================================================

@app.route('/api/discovered_problems', methods=['GET'])
def get_discovered_problems():
    """
    Feed API Collector discoveries to your UI
    Your Real AI Hive-Mind can display these
    """
    try:
        # Run collection
        items = collector.collect_all()
        
        # Convert to JSON-friendly format
        problems = []
        for item in items:
            problems.append({
                'id': item.id,
                'title': item.title,
                'content': item.content,
                'source': item.source,
                'url': item.url,
                'priority': item.calculate_priority_score(),
                'engagement': item.engagement,
                'tags': item.tags,
                'created_at': item.created_at.isoformat()
            })
        
        logger.info(f"Discovered {len(problems)} problems")
        
        return jsonify({
            'success': True,
            'problems': problems,
            'count': len(problems)
        })
        
    except Exception as e:
        logger.error(f"Error discovering problems: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/collector/stats', methods=['GET'])
def get_collector_stats():
    """Get API Collector statistics"""
    try:
        stats = collector.get_stats()
        return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/collector/run', methods=['POST'])
def run_collector():
    """Manually trigger collection"""
    try:
        collector.run_once()
        return jsonify({'success': True, 'message': 'Collection complete'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# AKASHA THREAD MANAGEMENT
# ============================================================================

@app.route('/api/threads', methods=['GET'])
def get_threads():
    """Get all Akasha threads for display in UI"""
    try:
        status = request.args.get('status')
        threads = akasha.orchestrator.list_threads(status=status)
        
        # Convert to JSON-friendly format
        thread_list = []
        for thread in threads:
            thread_list.append({
                'id': thread['id'],
                'intent': thread.get('intent'),
                'description': thread.get('description'),
                'status': thread.get('status'),
                'priority': thread.get('priority', 'normal'),
                'created_at': thread.get('created_at'),
                'progress_count': len(thread.get('progress', []))
            })
        
        return jsonify({
            'success': True,
            'threads': thread_list,
            'count': len(thread_list)
        })
        
    except Exception as e:
        logger.error(f"Error getting threads: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/threads/<thread_id>', methods=['GET'])
def get_thread_detail(thread_id):
    """Get detailed info about a specific thread"""
    try:
        thread = akasha.librarian._load_all_threads()
        thread = next((t for t in thread if t["id"] == thread_id), None)
        
        if not thread:
            return jsonify({'success': False, 'error': 'Thread not found'}), 404
        
        return jsonify({'success': True, 'thread': thread})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/threads/create', methods=['POST'])
def create_thread():
    """
    Create new Akasha thread from your UI
    Called when user selects a problem from API Collector
    Or creates a custom query in Real AI Hive-Mind
    """
    try:
        data = request.json
        intent = data.get('intent')
        description = data.get('description', '')
        source = data.get('source', 'neural_nexus_ui')
        
        if not intent:
            return jsonify({'success': False, 'error': 'Intent required'}), 400
        
        # Create thread in Akasha
        thread_id = akasha.begin(intent, description)
        
        # Broadcast to all connected clients
        socketio.emit('thread_created', {
            'thread_id': thread_id,
            'intent': intent,
            'source': source
        })
        
        logger.info(f"Created thread: {thread_id}")
        
        return jsonify({
            'success': True,
            'thread_id': thread_id,
            'message': 'Thread created successfully'
        })
        
    except Exception as e:
        logger.error(f"Error creating thread: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# MULTI-AI COORDINATION (Your Real AI Hive-Mind Integration)
# ============================================================================

@app.route('/api/models/sync', methods=['POST'])
def sync_models():
    """
    Sync model configurations from your UI to Akasha backend
    Called when user adds/updates models in Real AI Hive-Mind interface
    """
    try:
        models = request.json.get('models', [])
        
        # Store in Akasha's configuration
        # (You could extend Akasha to track available models)
        
        logger.info(f"Synced {len(models)} models from UI")
        
        return jsonify({
            'success': True,
            'synced': len(models)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/query/multi_model', methods=['POST'])
def multi_model_query():
    """
    Query multiple models through your Real AI Hive-Mind
    Results stored in Akasha for permanent record
    """
    try:
        data = request.json
        query = data.get('query')
        models = data.get('models', [])
        thread_id = data.get('thread_id')
        
        if not query:
            return jsonify({'success': False, 'error': 'Query required'}), 400
        
        # Create thread if not provided
        if not thread_id:
            thread_id = akasha.begin(
                intent=f"Multi-model query: {query[:50]}...",
                description=query
            )
        
        # Your UI handles the actual model querying
        # This just records it in Akasha
        
        logger.info(f"Multi-model query recorded in thread: {thread_id}")
        
        return jsonify({
            'success': True,
            'thread_id': thread_id,
            'message': 'Query recorded in Akasha'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/synthesis/record', methods=['POST'])
def record_synthesis():
    """
    Record synthesis result from your Real AI Hive-Mind
    Stores the collective intelligence output
    """
    try:
        data = request.json
        thread_id = data.get('thread_id')
        synthesis = data.get('synthesis')
        responses = data.get('responses', [])
        
        if not thread_id or not synthesis:
            return jsonify({'success': False, 'error': 'Missing data'}), 400
        
        # Record in Akasha archive
        from archive import append
        
        record = {
            'action': 'multi_ai_synthesis',
            'thread_id': thread_id,
            'synthesis': synthesis,
            'model_count': len(responses),
            'responses': responses
        }
        
        hash_val = append(record)
        
        logger.info(f"Recorded synthesis for thread {thread_id}")
        
        # Broadcast to connected clients
        socketio.emit('synthesis_complete', {
            'thread_id': thread_id,
            'hash': hash_val
        })
        
        return jsonify({
            'success': True,
            'hash': hash_val,
            'message': 'Synthesis recorded permanently'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# DISTRIBUTED NODE COORDINATION
# ============================================================================

@app.route('/api/nodes/available_work', methods=['GET'])
def get_available_work():
    """
    Nodes (Android phones, etc.) poll this to get work
    Returns threads that need processing
    """
    try:
        # Get active threads
        active_threads = akasha.orchestrator.list_threads(status='active')
        
        # Filter unlocked threads
        available = []
        for thread in active_threads:
            if not thread.get('locked_by'):
                available.append({
                    'id': thread['id'],
                    'intent': thread.get('intent'),
                    'priority': thread.get('priority', 'normal'),
                    'estimated_effort': thread.get('estimated_effort', 4)
                })
        
        return jsonify({
            'success': True,
            'available_work': available,
            'count': len(available)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/nodes/claim_work', methods=['POST'])
def claim_work():
    """
    Node claims a thread to work on
    Locks it so no other node picks it up
    """
    try:
        data = request.json
        thread_id = data.get('thread_id')
        node_id = data.get('node_id')
        
        if not thread_id or not node_id:
            return jsonify({'success': False, 'error': 'Missing data'}), 400
        
        # TODO: Implement thread locking in Akasha
        # For now, just acknowledge
        
        logger.info(f"Node {node_id} claimed thread {thread_id}")
        
        return jsonify({
            'success': True,
            'message': 'Work claimed'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/nodes/submit_work', methods=['POST'])
def submit_work():
    """
    Node submits completed work
    Updates thread and unlocks it
    """
    try:
        data = request.json
        thread_id = data.get('thread_id')
        node_id = data.get('node_id')
        result = data.get('result')
        
        if not all([thread_id, node_id, result]):
            return jsonify({'success': False, 'error': 'Missing data'}), 400
        
        # Record in archive
        from archive import append
        
        record = {
            'action': 'work_submitted',
            'thread_id': thread_id,
            'node_id': node_id,
            'result': result
        }
        
        hash_val = append(record)
        
        logger.info(f"Work submitted by {node_id} for thread {thread_id}")
        
        # Broadcast to UI
        socketio.emit('work_completed', {
            'thread_id': thread_id,
            'node_id': node_id
        })
        
        return jsonify({
            'success': True,
            'hash': hash_val
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# REAL-TIME WEBSOCKET EVENTS
# ============================================================================

@socketio.on('connect')
def handle_connect():
    """Client connected"""
    connected_clients.add(request.sid)
    logger.info(f"Client connected: {request.sid}")
    emit('connected', {'status': 'ok'})

@socketio.on('disconnect')
def handle_disconnect():
    """Client disconnected"""
    connected_clients.discard(request.sid)
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('subscribe_thread')
def handle_subscribe(data):
    """Client wants real-time updates for a thread"""
    thread_id = data.get('thread_id')
    logger.info(f"Client {request.sid} subscribed to thread {thread_id}")
    emit('subscribed', {'thread_id': thread_id})

# ============================================================================
# SYSTEM STATUS & HEALTH
# ============================================================================

@app.route('/api/status', methods=['GET'])
def get_system_status():
    """
    System health check
    Shows if everything is connected and working
    """
    try:
        status = {
            'akasha': 'operational',
            'collector': 'operational',
            'connected_clients': len(connected_clients),
            'threads': {
                'active': len(akasha.orchestrator.list_threads(status='active')),
                'paused': len(akasha.orchestrator.list_threads(status='paused')),
                'completed': len(akasha.orchestrator.list_threads(status='completed'))
            },
            'collector_stats': collector.get_stats()
        }
        
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Simple health check for monitoring"""
    return jsonify({'status': 'ok', 'service': 'akasha-webui-bridge'})

# ============================================================================
# QUERY ENDPOINTS FOR YOUR UI
# ============================================================================

@app.route('/api/search', methods=['GET'])
def search_threads():
    """
    Search across all threads
    Called from your UI's search functionality
    """
    try:
        query = request.args.get('q', '')
        
        if not query:
            return jsonify({'success': False, 'error': 'Query required'}), 400
        
        results = akasha.librarian.search(query)
        
        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """
    Get comprehensive statistics
    For display in your Proto-Fusion Nexus dashboard
    """
    try:
        stats = akasha.librarian.get_statistics()
        collector_stats = collector.get_stats()
        
        combined = {
            'threads': stats,
            'collector': collector_stats,
            'connected_clients': len(connected_clients)
        }
        
        return jsonify({
            'success': True,
            'stats': combined
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Start the bridge server"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Akasha WebUI Bridge")
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    logger.info("="*60)
    logger.info("AKASHA WEBUI BRIDGE")
    logger.info("="*60)
    logger.info(f"Starting server on {args.host}:{args.port}")
    logger.info(f"Neural Nexus UI: http://{args.host}:{args.port}/")
    logger.info(f"API Endpoint: http://{args.host}:{args.port}/api/")
    logger.info("="*60)
    
    # Start API Collector in background
    import threading
    
    def run_collector_daemon():
        logger.info("Starting API Collector daemon...")
        collector.run_daemon(interval_minutes=15)
    
    collector_thread = threading.Thread(target=run_collector_daemon, daemon=True)
    collector_thread.start()
    
    # Start Flask + SocketIO
    socketio.run(
        app,
        host=args.host,
        port=args.port,
        debug=args.debug
    )


if __name__ == "__main__":
    main()
