/**
 * Akasha Client Library
 * Add this to your Neural Nexus HTML files to connect to Akasha backend
 * 
 * Usage:
 * <script src="akasha_client.js"></script>
 * <script>
 *   const akasha = new AkashaClient('http://localhost:5000');
 *   akasha.getDiscoveredProblems().then(problems => console.log(problems));
 * </script>
 */

class AkashaClient {
    constructor(serverUrl = 'http://localhost:5000') {
        this.serverUrl = serverUrl;
        this.socket = null;
        this.connected = false;
        this.callbacks = {};
        
        this.initWebSocket();
    }
    
    // ========================================================================
    // WEBSOCKET CONNECTION
    // ========================================================================
    
    initWebSocket() {
        try {
            // Connect to SocketIO
            this.socket = io(this.serverUrl);
            
            this.socket.on('connect', () => {
                this.connected = true;
                console.log('✅ Connected to Akasha backend');
                this.trigger('connected');
            });
            
            this.socket.on('disconnect', () => {
                this.connected = false;
                console.log('❌ Disconnected from Akasha backend');
                this.trigger('disconnected');
            });
            
            // Listen for events
            this.socket.on('thread_created', (data) => {
                console.log('🧵 New thread created:', data.thread_id);
                this.trigger('thread_created', data);
            });
            
            this.socket.on('work_completed', (data) => {
                console.log('✅ Work completed:', data.thread_id);
                this.trigger('work_completed', data);
            });
            
            this.socket.on('synthesis_complete', (data) => {
                console.log('🧠 Synthesis complete:', data.thread_id);
                this.trigger('synthesis_complete', data);
            });
            
        } catch (error) {
            console.warn('WebSocket not available, using HTTP only');
        }
    }
    
    // Event system
    on(event, callback) {
        if (!this.callbacks[event]) {
            this.callbacks[event] = [];
        }
        this.callbacks[event].push(callback);
    }
    
    trigger(event, data) {
        if (this.callbacks[event]) {
            this.callbacks[event].forEach(callback => callback(data));
        }
    }
    
    // ========================================================================
    // API COLLECTOR METHODS
    // ========================================================================
    
    async getDiscoveredProblems() {
        /**
         * Get problems discovered by API Collector
         * Perfect for populating your Real AI Hive-Mind interface
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/discovered_problems`);
            const data = await response.json();
            return data.problems || [];
        } catch (error) {
            console.error('Error getting discovered problems:', error);
            return [];
        }
    }
    
    async runCollector() {
        /**
         * Manually trigger API Collector
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/collector/run`, {
                method: 'POST'
            });
            return await response.json();
        } catch (error) {
            console.error('Error running collector:', error);
            return { success: false, error: error.message };
        }
    }
    
    async getCollectorStats() {
        /**
         * Get collector statistics
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/collector/stats`);
            return await response.json();
        } catch (error) {
            console.error('Error getting collector stats:', error);
            return { success: false };
        }
    }
    
    // ========================================================================
    // THREAD MANAGEMENT
    // ========================================================================
    
    async getThreads(status = null) {
        /**
         * Get all threads, optionally filtered by status
         * Status: 'active', 'paused', 'completed'
         */
        try {
            let url = `${this.serverUrl}/api/threads`;
            if (status) {
                url += `?status=${status}`;
            }
            
            const response = await fetch(url);
            const data = await response.json();
            return data.threads || [];
        } catch (error) {
            console.error('Error getting threads:', error);
            return [];
        }
    }
    
    async getThreadDetail(threadId) {
        /**
         * Get detailed information about a specific thread
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/threads/${threadId}`);
            const data = await response.json();
            return data.thread;
        } catch (error) {
            console.error('Error getting thread detail:', error);
            return null;
        }
    }
    
    async createThread(intent, description = '', source = 'neural_nexus_ui') {
        /**
         * Create a new thread in Akasha
         * Called when user clicks on a discovered problem
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/threads/create`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ intent, description, source })
            });
            
            const data = await response.json();
            return data.thread_id;
        } catch (error) {
            console.error('Error creating thread:', error);
            return null;
        }
    }
    
    // ========================================================================
    // MULTI-AI COORDINATION
    // ========================================================================
    
    async syncModels(models) {
        /**
         * Sync model configurations from your UI to Akasha
         * Called after user adds/updates models in Real AI Hive-Mind
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/models/sync`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ models })
            });
            
            return await response.json();
        } catch (error) {
            console.error('Error syncing models:', error);
            return { success: false };
        }
    }
    
    async recordMultiModelQuery(query, models, threadId = null) {
        /**
         * Record that you're querying multiple models
         * Your UI handles the actual querying, this just logs it
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/query/multi_model`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ query, models, thread_id: threadId })
            });
            
            const data = await response.json();
            return data.thread_id;
        } catch (error) {
            console.error('Error recording query:', error);
            return null;
        }
    }
    
    async recordSynthesis(threadId, synthesis, responses) {
        /**
         * Record synthesis result from multi-AI query
         * Makes it permanent in Akasha
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/synthesis/record`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ thread_id: threadId, synthesis, responses })
            });
            
            const data = await response.json();
            return data.hash;
        } catch (error) {
            console.error('Error recording synthesis:', error);
            return null;
        }
    }
    
    // ========================================================================
    // SEARCH & STATISTICS
    // ========================================================================
    
    async search(query) {
        /**
         * Search across all threads
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/search?q=${encodeURIComponent(query)}`);
            const data = await response.json();
            return data.results || [];
        } catch (error) {
            console.error('Error searching:', error);
            return [];
        }
    }
    
    async getStats() {
        /**
         * Get comprehensive statistics
         * Perfect for Proto-Fusion Nexus dashboard
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/stats`);
            const data = await response.json();
            return data.stats;
        } catch (error) {
            console.error('Error getting stats:', error);
            return null;
        }
    }
    
    async getSystemStatus() {
        /**
         * Get system health status
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/status`);
            const data = await response.json();
            return data.status;
        } catch (error) {
            console.error('Error getting status:', error);
            return null;
        }
    }
    
    // ========================================================================
    // HELPER METHODS
    // ========================================================================
    
    async healthCheck() {
        /**
         * Check if backend is reachable
         */
        try {
            const response = await fetch(`${this.serverUrl}/api/health`);
            const data = await response.json();
            return data.status === 'ok';
        } catch (error) {
            return false;
        }
    }
    
    subscribeToThread(threadId) {
        /**
         * Subscribe to real-time updates for a specific thread
         */
        if (this.socket && this.connected) {
            this.socket.emit('subscribe_thread', { thread_id: threadId });
        }
    }
}

// ============================================================================
// INTEGRATION HELPERS FOR YOUR EXISTING UI
// ============================================================================

/**
 * Drop-in integration for Real AI Hive-Mind
 * Add this after your existing queryAllModels() function
 */
function integrateAkasha() {
    const akasha = new AkashaClient();
    
    // Check connection
    akasha.healthCheck().then(ok => {
        if (ok) {
            console.log('✅ Akasha backend connected');
            
            // Load discovered problems on startup
            akasha.getDiscoveredProblems().then(problems => {
                console.log(`📥 Loaded ${problems.length} discovered problems`);
                // TODO: Display these in your UI
            });
        } else {
            console.warn('⚠️ Akasha backend not available, running in offline mode');
        }
    });
    
    return akasha;
}

/**
 * Example: Enhance your existing queryAllModels() function
 */
function enhancedQueryAllModels(akasha) {
    return async function() {
        // Get query from your UI
        const query = document.getElementById('collectiveQuery').value;
        
        // 1. Create Akasha thread
        const threadId = await akasha.createThread(
            `Multi-model query: ${query.substring(0, 50)}...`,
            query,
            'real_ai_hivemind'
        );
        
        console.log(`🧵 Created thread: ${threadId}`);
        
        // 2. Your existing multi-model query logic
        const connectedModels = hiveMind.models.filter(m => m.status === 'connected');
        const responses = [];
        
        for (let model of connectedModels) {
            try {
                const response = await hiveMind.queryModel(model, query);
                responses.push({
                    model: model.name,
                    response: response
                });
            } catch (error) {
                console.error(`Error querying ${model.name}:`, error);
            }
        }
        
        // 3. Display responses (your existing code)
        hiveMind.displayCollectiveResponse();
        
        // 4. Generate synthesis (your existing code)
        const synthesis = hiveMind.createSynthesis(responses);
        
        // 5. Record in Akasha for permanence
        const hash = await akasha.recordSynthesis(threadId, synthesis, responses);
        
        console.log(`✅ Synthesis recorded: ${hash}`);
        
        return threadId;
    };
}

/**
 * Example: Auto-sync models to Akasha when modified
 */
function setupModelSync(akasha, hiveMind) {
    // Hook into your existing addModel() function
    const originalAddModel = hiveMind.addModel.bind(hiveMind);
    
    hiveMind.addModel = function() {
        originalAddModel();
        
        // Sync to Akasha backend
        akasha.syncModels(this.models);
        console.log('🔄 Models synced to Akasha');
    };
}

// Make globally available
if (typeof window !== 'undefined') {
    window.AkashaClient = AkashaClient;
    window.integrateAkasha = integrateAkasha;
}
