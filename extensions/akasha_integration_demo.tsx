import React, { useState, useEffect } from 'react';
import { Play, Zap, Database, Cloud, Cpu, Network, Code, FileJson, GitBranch, Terminal } from 'lucide-react';

const AkashaIntegration = () => {
  const [activeTab, setActiveTab] = useState('collector');
  const [collectorStatus, setCollectorStatus] = useState('idle');
  const [collectedItems, setCollectedItems] = useState([]);
  const [threads, setThreads] = useState([]);
  const [nodes, setNodes] = useState([
    { id: 'droid_001', status: 'active', tasks: 3, uptime: 14523 },
    { id: 'droid_002', status: 'active', tasks: 5, uptime: 28934 },
    { id: 'jetson_001', status: 'idle', tasks: 0, uptime: 45123 }
  ]);
  const [logs, setLogs] = useState([]);

  const addLog = (msg) => {
    setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ${msg}`].slice(-10));
  };

  // Simulated collection from GitHub
  const runGitHubCollector = async () => {
    setCollectorStatus('collecting');
    addLog('🔍 GitHub: Searching for issues...');
    
    await new Promise(r => setTimeout(r, 1500));
    
    const mockIssues = [
      {
        id: 'gh_abc123',
        title: 'How to optimize React performance with large lists?',
        source: 'github',
        priority: 8.5,
        engagement: { comments: 12, reactions: 23 }
      },
      {
        id: 'gh_def456',
        title: 'Need help with WebSocket reconnection logic',
        source: 'github',
        priority: 7.2,
        engagement: { comments: 8, reactions: 15 }
      }
    ];
    
    setCollectedItems(prev => [...prev, ...mockIssues]);
    addLog(`✅ GitHub: Collected ${mockIssues.length} items`);
    setCollectorStatus('idle');
  };

  // Simulated collection from HackerNews
  const runHNCollector = async () => {
    setCollectorStatus('collecting');
    addLog('🔍 HN: Fetching Ask HN stories...');
    
    await new Promise(r => setTimeout(r, 1200));
    
    const mockStories = [
      {
        id: 'hn_xyz789',
        title: 'Ask HN: Best practices for microservices monitoring?',
        source: 'hackernews',
        priority: 9.1,
        engagement: { score: 45, comments: 31 }
      }
    ];
    
    setCollectedItems(prev => [...prev, ...mockStories]);
    addLog(`✅ HN: Collected ${mockStories.length} items`);
    setCollectorStatus('idle');
  };

  // Create Akasha threads from collected items
  const createThreads = () => {
    addLog('🧵 Creating Akasha threads...');
    
    const newThreads = collectedItems.map(item => ({
      id: `thread_${Math.random().toString(36).substr(2, 9)}`,
      intent: item.title,
      source: item.source,
      priority: item.priority,
      status: 'active',
      progress: []
    }));
    
    setThreads(prev => [...prev, ...newThreads]);
    setCollectedItems([]);
    addLog(`✅ Created ${newThreads.length} threads`);
  };

  // Assign work to nodes
  const distributeWork = () => {
    if (threads.filter(t => t.status === 'active').length === 0) {
      addLog('⚠️ No active threads to distribute');
      return;
    }
    
    const idleNodes = nodes.filter(n => n.status === 'idle');
    if (idleNodes.length === 0) {
      addLog('⚠️ No idle nodes available');
      return;
    }
    
    addLog(`📡 Distributing work to ${idleNodes.length} nodes...`);
    
    setNodes(prev => prev.map(n => 
      n.status === 'idle' 
        ? { ...n, status: 'working', tasks: n.tasks + 1 }
        : n
    ));
    
    addLog(`✅ Work distributed`);
  };

  // Run full cycle
  const runFullCycle = async () => {
    addLog('🚀 Starting full collection cycle...');
    await runGitHubCollector();
    await new Promise(r => setTimeout(r, 500));
    await runHNCollector();
    await new Promise(r => setTimeout(r, 500));
    createThreads();
    await new Promise(r => setTimeout(r, 500));
    distributeWork();
    addLog('✨ Cycle complete!');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg p-6 mb-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-pink-400">
                ⚡ AKASHA INTEGRATION
              </h1>
              <p className="text-slate-400 mt-2">
                Distributed consciousness in action: Collect → Thread → Distribute → Solve
              </p>
            </div>
            <button
              onClick={runFullCycle}
              disabled={collectorStatus === 'collecting'}
              className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 disabled:opacity-50 disabled:cursor-not-allowed px-6 py-3 rounded-lg font-semibold flex items-center gap-2 transition-all transform hover:scale-105"
            >
              <Zap className="w-5 h-5" />
              RUN FULL CYCLE
            </button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="bg-slate-800/30 backdrop-blur border border-purple-500/20 rounded-lg mb-6 p-1 flex gap-1">
          {[
            { id: 'collector', label: 'Collectors', icon: Database },
            { id: 'threads', label: 'Threads', icon: GitBranch },
            { id: 'nodes', label: 'Nodes', icon: Cpu },
            { id: 'logs', label: 'Activity Log', icon: Terminal }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 px-4 py-3 rounded-lg font-medium transition-all flex items-center justify-center gap-2 ${
                activeTab === tab.id
                  ? 'bg-purple-600 text-white'
                  : 'text-slate-400 hover:text-white hover:bg-slate-700/50'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </div>

        {/* Main Content */}
        <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg p-6">
          {/* COLLECTORS TAB */}
          {activeTab === 'collector' && (
            <div className="space-y-6">
              <div className="flex justify-between items-center">
                <h2 className="text-2xl font-bold text-white">API Collectors</h2>
                <div className="flex gap-3">
                  <button
                    onClick={runGitHubCollector}
                    disabled={collectorStatus === 'collecting'}
                    className="bg-slate-700 hover:bg-slate-600 disabled:opacity-50 px-4 py-2 rounded-lg flex items-center gap-2 transition-all"
                  >
                    <Code className="w-4 h-4" />
                    Collect GitHub
                  </button>
                  <button
                    onClick={runHNCollector}
                    disabled={collectorStatus === 'collecting'}
                    className="bg-slate-700 hover:bg-slate-600 disabled:opacity-50 px-4 py-2 rounded-lg flex items-center gap-2 transition-all"
                  >
                    <FileJson className="w-4 h-4" />
                    Collect HN
                  </button>
                </div>
              </div>

              {collectorStatus === 'collecting' && (
                <div className="bg-purple-900/20 border border-purple-500/50 rounded-lg p-4 flex items-center gap-3">
                  <div className="animate-spin">⚙️</div>
                  <span className="text-purple-300">Collecting from sources...</span>
                </div>
              )}

              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-slate-300">
                  Collected Items ({collectedItems.length})
                </h3>
                {collectedItems.length === 0 ? (
                  <div className="bg-slate-700/30 border border-slate-600/50 rounded-lg p-8 text-center text-slate-400">
                    No items collected yet. Run a collector to begin.
                  </div>
                ) : (
                  collectedItems.map((item, i) => (
                    <div key={i} className="bg-slate-700/50 border border-slate-600/50 rounded-lg p-4 hover:border-purple-500/50 transition-all">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-2">
                            <span className="text-xs px-2 py-1 bg-purple-600/30 text-purple-300 rounded">
                              {item.source}
                            </span>
                            <span className="text-xs text-slate-400">
                              Priority: {item.priority.toFixed(1)}
                            </span>
                          </div>
                          <p className="text-white font-medium">{item.title}</p>
                          <div className="flex gap-4 mt-2 text-sm text-slate-400">
                            <span>💬 {item.engagement.comments || item.engagement.score} interactions</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>

              {collectedItems.length > 0 && (
                <button
                  onClick={createThreads}
                  className="w-full bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-500 hover:to-emerald-500 px-6 py-3 rounded-lg font-semibold transition-all transform hover:scale-105"
                >
                  Create {collectedItems.length} Akasha Thread{collectedItems.length !== 1 ? 's' : ''}
                </button>
              )}
            </div>
          )}

          {/* THREADS TAB */}
          {activeTab === 'threads' && (
            <div className="space-y-6">
              <div className="flex justify-between items-center">
                <h2 className="text-2xl font-bold text-white">Akasha Threads</h2>
                {threads.length > 0 && (
                  <button
                    onClick={distributeWork}
                    className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded-lg flex items-center gap-2 transition-all"
                  >
                    <Network className="w-4 h-4" />
                    Distribute to Nodes
                  </button>
                )}
              </div>

              <div className="space-y-3">
                {threads.length === 0 ? (
                  <div className="bg-slate-700/30 border border-slate-600/50 rounded-lg p-8 text-center text-slate-400">
                    No threads created yet. Collect items and create threads.
                  </div>
                ) : (
                  threads.map((thread, i) => (
                    <div key={i} className="bg-slate-700/50 border border-slate-600/50 rounded-lg p-4 hover:border-purple-500/50 transition-all">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-2">
                            <span className={`text-xs px-2 py-1 rounded ${
                              thread.status === 'active' 
                                ? 'bg-green-600/30 text-green-300'
                                : 'bg-yellow-600/30 text-yellow-300'
                            }`}>
                              {thread.status}
                            </span>
                            <span className="text-xs text-slate-400">
                              {thread.source}
                            </span>
                          </div>
                          <p className="text-white font-medium">{thread.intent}</p>
                          <div className="mt-2 text-sm text-slate-400">
                            Priority: {thread.priority.toFixed(1)} | Progress: {thread.progress.length} steps
                          </div>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* NODES TAB */}
          {activeTab === 'nodes' && (
            <div className="space-y-6">
              <h2 className="text-2xl font-bold text-white">Compute Nodes</h2>
              
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {nodes.map((node, i) => (
                  <div key={i} className="bg-slate-700/50 border border-slate-600/50 rounded-lg p-4 hover:border-purple-500/50 transition-all">
                    <div className="flex items-center justify-between mb-3">
                      <span className="font-mono text-sm text-purple-300">{node.id}</span>
                      <span className={`text-xs px-2 py-1 rounded ${
                        node.status === 'active' 
                          ? 'bg-green-600/30 text-green-300'
                          : node.status === 'working'
                          ? 'bg-blue-600/30 text-blue-300'
                          : 'bg-slate-600/30 text-slate-300'
                      }`}>
                        {node.status}
                      </span>
                    </div>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between text-slate-400">
                        <span>Tasks completed:</span>
                        <span className="text-white">{node.tasks}</span>
                      </div>
                      <div className="flex justify-between text-slate-400">
                        <span>Uptime:</span>
                        <span className="text-white">{Math.floor(node.uptime / 3600)}h</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="bg-blue-900/20 border border-blue-500/50 rounded-lg p-4">
                <h3 className="font-semibold text-blue-300 mb-2">💡 Node Architecture</h3>
                <p className="text-sm text-slate-300">
                  Each node runs on edge hardware (old Android phones, Jetson Nano, etc.) via Termux. 
                  They pull work from the Akasha Record, process threads, and push results back to the git repo.
                </p>
              </div>
            </div>
          )}

          {/* LOGS TAB */}
          {activeTab === 'logs' && (
            <div className="space-y-6">
              <h2 className="text-2xl font-bold text-white">Activity Log</h2>
              
              <div className="bg-black/50 rounded-lg p-4 font-mono text-sm space-y-1 h-96 overflow-y-auto">
                {logs.length === 0 ? (
                  <div className="text-slate-500 text-center py-8">
                    No activity yet. Run a collection cycle to see logs.
                  </div>
                ) : (
                  logs.map((log, i) => (
                    <div key={i} className="text-green-400">{log}</div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Stats Footer */}
        <div className="mt-6 grid grid-cols-4 gap-4">
          <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg p-4">
            <div className="text-slate-400 text-sm">Collected</div>
            <div className="text-2xl font-bold text-white">{collectedItems.length}</div>
          </div>
          <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg p-4">
            <div className="text-slate-400 text-sm">Threads</div>
            <div className="text-2xl font-bold text-white">{threads.length}</div>
          </div>
          <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg p-4">
            <div className="text-slate-400 text-sm">Active Nodes</div>
            <div className="text-2xl font-bold text-white">
              {nodes.filter(n => n.status !== 'idle').length}
            </div>
          </div>
          <div className="bg-slate-800/50 backdrop-blur border border-purple-500/30 rounded-lg p-4">
            <div className="text-slate-400 text-sm">Total Tasks</div>
            <div className="text-2xl font-bold text-white">
              {nodes.reduce((sum, n) => sum + n.tasks, 0)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AkashaIntegration;