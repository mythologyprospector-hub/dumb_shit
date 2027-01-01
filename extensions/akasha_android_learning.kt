package com.akasha.selflearning

import android.content.Context
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.io.File
import java.security.MessageDigest
import java.time.Instant

/**
 * 🧠 AKASHA ANDROID SELF-LEARNING
 * 
 * The app that learns YOU through your phone usage
 * 
 * Features:
 * - Captures every AI chat (via accessibility/share)
 * - Learns your patterns automatically
 * - Commits learnings to Git
 * - Triggers evolution when ready
 * - Shows what it knows about you
 */

// ============================================
// DATA MODELS
// ============================================

@Serializable
data class Interaction(
    val id: String,
    val timestamp: Long = Instant.now().toEpochMilli(),
    val userMessage: String,
    val aiResponse: String,
    val wasHelpful: Boolean = true,
    val source: String = "chat", // chat, voice, share
    val timeOfDay: Int = java.time.LocalTime.now().hour,
    val appUsed: String = "unknown"
)

@Serializable
data class LearningProfile(
    val userId: String,
    val totalInteractions: Int = 0,
    val peakHours: List<Int> = emptyList(),
    val strugglingTopics: List<String> = emptyList(),
    val strengthTopics: List<String> = emptyList(),
    val learningStyle: String = "discovering",
    val generationNumber: Int = 1,
    val lastEvolution: String? = null,
    val readyToEvolve: Boolean = false
)

// ============================================
// INTERACTION CAPTURE
// ============================================

class InteractionCapture(private val context: Context) {
    
    private val storageDir = File(context.filesDir, "akasha_learning")
    private val interactionsFile = File(storageDir, "interactions.jsonl")
    
    init {
        storageDir.mkdirs()
    }
    
    /**
     * Capture ONE interaction
     * Call this every time user talks to ANY AI
     */
    fun capture(
        userMessage: String,
        aiResponse: String,
        wasHelpful: Boolean = true,
        source: String = "chat",
        appUsed: String = "unknown"
    ): Interaction {
        
        val interaction = Interaction(
            id = generateId(userMessage),
            userMessage = userMessage,
            aiResponse = aiResponse,
            wasHelpful = wasHelpful,
            source = source,
            appUsed = appUsed
        )
        
        // Append to file
        interactionsFile.appendText(
            Json.encodeToString(interaction) + "\n"
        )
        
        return interaction
    }
    
    /**
     * Get all interactions
     */
    fun getAllInteractions(): List<Interaction> {
        if (!interactionsFile.exists()) return emptyList()
        
        return interactionsFile.readLines()
            .filter { it.isNotBlank() }
            .mapNotNull { line ->
                try {
                    Json.decodeFromString<Interaction>(line)
                } catch (e: Exception) {
                    null
                }
            }
    }
    
    /**
     * Get recent interactions (last N)
     */
    fun getRecent(count: Int = 50): List<Interaction> {
        return getAllInteractions().takeLast(count)
    }
    
    private fun generateId(text: String): String {
        val digest = MessageDigest.getInstance("SHA-256")
        val hash = digest.digest("$text${System.currentTimeMillis()}".toByteArray())
        return hash.joinToString("") { "%02x".format(it) }.substring(0, 16)
    }
}

// ============================================
// PATTERN ANALYZER
// ============================================

class PatternAnalyzer {
    
    /**
     * Analyze all interactions and extract patterns
     */
    fun analyze(interactions: List<Interaction>): LearningProfile {
        
        if (interactions.isEmpty()) {
            return LearningProfile(userId = "user")
        }
        
        // Find peak hours
        val hourCounts = interactions.groupingBy { it.timeOfDay }.eachCount()
        val peakHours = hourCounts.entries
            .sortedByDescending { it.value }
            .take(3)
            .map { it.key }
        
        // Identify struggles (interactions marked not helpful)
        val struggles = interactions
            .filter { !it.wasHelpful }
            .map { extractTopic(it.userMessage) }
            .groupingBy { it }
            .eachCount()
            .entries
            .sortedByDescending { it.value }
            .take(3)
            .map { it.key }
        
        // Identify strengths (helpful interactions)
        val strengths = interactions
            .filter { it.wasHelpful }
            .map { extractTopic(it.userMessage) }
            .groupingBy { it }
            .eachCount()
            .entries
            .sortedByDescending { it.value }
            .take(3)
            .map { it.key }
        
        // Determine learning style
        val helpfulRate = interactions.count { it.wasHelpful }.toFloat() / interactions.size
        val learningStyle = when {
            helpfulRate > 0.8f -> "fast_learner"
            helpfulRate > 0.6f -> "steady_learner"
            helpfulRate > 0.4f -> "needs_multiple_attempts"
            else -> "struggling"
        }
        
        // Ready to evolve?
        val readyToEvolve = interactions.size >= 100
        
        return LearningProfile(
            userId = "user",
            totalInteractions = interactions.size,
            peakHours = peakHours,
            strugglingTopics = struggles,
            strengthTopics = strengths,
            learningStyle = learningStyle,
            readyToEvolve = readyToEvolve
        )
    }
    
    private fun extractTopic(message: String): String {
        val keywords = listOf(
            "python", "javascript", "kotlin", "java", "rust", "go",
            "android", "ios", "web", "api", "database", "git",
            "async", "docker", "kubernetes", "react", "node"
        )
        
        val lowerMessage = message.lowercase()
        return keywords.firstOrNull { it in lowerMessage } ?: "general"
    }
}

// ============================================
// GIT INTEGRATION
// ============================================

class GitLearningSync(private val context: Context) {
    
    private val repoDir = File(context.filesDir, "akasha_learning_repo")
    
    /**
     * Commit learning data to Git
     * This syncs across devices and enables training
     */
    suspend fun commitLearning(profile: LearningProfile): Result<String> {
        return try {
            // Ensure repo exists
            if (!repoDir.exists()) {
                repoDir.mkdirs()
                initRepo()
            }
            
            // Write profile
            val profileFile = File(repoDir, "profile.json")
            profileFile.writeText(Json.encodeToString(profile))
            
            // Copy interactions
            val interactionsFile = File(repoDir, "interactions.jsonl")
            val sourceFile = File(context.filesDir, "akasha_learning/interactions.jsonl")
            if (sourceFile.exists()) {
                sourceFile.copyTo(interactionsFile, overwrite = true)
            }
            
            // Git commit (using JGit or shell commands)
            // For now, just mark as ready
            val commitMsg = "Learning update: ${profile.totalInteractions} interactions"
            
            Result.success(commitMsg)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
    
    private fun initRepo() {
        // Initialize git repo structure
        File(repoDir, "README.md").writeText("""
            # Akasha Learning Data
            
            This repo contains personal learning data for self-improving AI.
            
            - `profile.json` - Current learning profile
            - `interactions.jsonl` - All captured interactions
            - `training/` - Generated training data (when ready)
        """.trimIndent())
    }
    
    /**
     * Generate training data when ready
     */
    fun generateTrainingData(
        interactions: List<Interaction>,
        profile: LearningProfile
    ): String {
        
        val trainingDir = File(repoDir, "training")
        trainingDir.mkdirs()
        
        val trainingFile = File(trainingDir, "generation_${profile.generationNumber}.jsonl")
        
        // Generate personalized training examples
        val examples = mutableListOf<String>()
        
        // Example 1: Personalized greeting based on peak hours
        examples.add(Json.encodeToString(mapOf(
            "input" to "Hello",
            "ideal_output" to "You work best around ${profile.peakHours.firstOrNull() ?: 10}:00. Let's make it count.",
            "why_better" to "Acknowledges user's peak productivity hours"
        )))
        
        // Example 2: Address struggle topics differently
        profile.strugglingTopics.forEach { topic ->
            examples.add(Json.encodeToString(mapOf(
                "input" to "Explain $topic",
                "ideal_output" to "You've struggled with $topic before. Let me break it down step-by-step...",
                "why_better" to "Adapts explanation style for difficult topics"
            )))
        }
        
        // Example 3: Leverage strengths
        profile.strengthTopics.forEach { topic ->
            examples.add(Json.encodeToString(mapOf(
                "input" to "Help with $topic",
                "ideal_output" to "You're strong with $topic. Here's a quick solution...",
                "why_better" to "Recognizes and builds on user strengths"
            )))
        }
        
        trainingFile.writeText(examples.joinToString("\n"))
        
        return trainingFile.absolutePath
    }
}

// ============================================
// MAIN UI
// ============================================

@Composable
fun AkashaSelfLearningApp() {
    val scope = rememberCoroutineScope()
    val context = androidx.compose.ui.platform.LocalContext.current
    
    val capture = remember { InteractionCapture(context) }
    val analyzer = remember { PatternAnalyzer() }
    val gitSync = remember { GitLearningSync(context) }
    
    var interactions by remember { mutableStateOf<List<Interaction>>(emptyList()) }
    var profile by remember { mutableStateOf<LearningProfile?>(null) }
    var selectedTab by remember { mutableStateOf(0) }
    
    // Load data
    LaunchedEffect(Unit) {
        interactions = capture.getAllInteractions()
        profile = analyzer.analyze(interactions)
    }
    
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("🧠 Akasha Self-Learning") },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primaryContainer
                )
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            
            // Tabs
            TabRow(selectedTabIndex = selectedTab) {
                Tab(
                    selected = selectedTab == 0,
                    onClick = { selectedTab = 0 },
                    text = { Text("Profile") }
                )
                Tab(
                    selected = selectedTab == 1,
                    onClick = { selectedTab = 1 },
                    text = { Text("Capture") }
                )
                Tab(
                    selected = selectedTab == 2,
                    onClick = { selectedTab = 2 },
                    text = { Text("History") }
                )
            }
            
            when (selectedTab) {
                0 -> ProfileTab(profile, gitSync, scope)
                1 -> CaptureTab(capture) { 
                    interactions = capture.getAllInteractions()
                    profile = analyzer.analyze(interactions)
                }
                2 -> HistoryTab(interactions)
            }
        }
    }
}

@Composable
fun ProfileTab(
    profile: LearningProfile?,
    gitSync: GitLearningSync,
    scope: kotlinx.coroutines.CoroutineScope
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        
        if (profile == null) {
            Text("No data yet. Start capturing interactions!")
            return
        }
        
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(
                containerColor = MaterialTheme.colorScheme.primaryContainer
            )
        ) {
            Column(modifier = Modifier.padding(16.dp)) {
                Text(
                    "📊 Learning Progress",
                    style = MaterialTheme.typography.titleLarge
                )
                Spacer(modifier = Modifier.height(8.dp))
                Text("Total Interactions: ${profile.totalInteractions}")
                Text("Learning Style: ${profile.learningStyle}")
                Text("Generation: ${profile.generationNumber}")
            }
        }
        
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(modifier = Modifier.padding(16.dp)) {
                Text("⏰ Peak Hours", style = MaterialTheme.typography.titleMedium)
                Text(profile.peakHours.joinToString(", ") { "${it}:00" })
            }
        }
        
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(modifier = Modifier.padding(16.dp)) {
                Text("💪 Strengths", style = MaterialTheme.typography.titleMedium)
                profile.strengthTopics.forEach { Text("• $it") }
            }
        }
        
        Card(modifier = Modifier.fillMaxWidth()) {
            Column(modifier = Modifier.padding(16.dp)) {
                Text("📚 Learning Areas", style = MaterialTheme.typography.titleMedium)
                profile.strugglingTopics.forEach { Text("• $it") }
            }
        }
        
        // Evolution status
        if (profile.readyToEvolve) {
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.tertiaryContainer
                )
            ) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        "✨ READY TO EVOLVE!",
                        style = MaterialTheme.typography.titleLarge
                    )
                    Text("Akasha has learned enough to improve itself.")
                    Spacer(modifier = Modifier.height(8.dp))
                    Button(
                        onClick = {
                            scope.launch {
                                gitSync.commitLearning(profile)
                                // Generate training data
                                val context = androidx.compose.ui.platform.LocalContext.current
                                val interactions = InteractionCapture(context).getAllInteractions()
                                gitSync.generateTrainingData(interactions, profile)
                            }
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("🚀 Generate Training Data")
                    }
                }
            }
        }
        
        Spacer(modifier = Modifier.weight(1f))
        
        Button(
            onClick = {
                scope.launch {
                    gitSync.commitLearning(profile)
                }
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text("💾 Sync to Git")
        }
    }
}

@Composable
fun CaptureTab(
    capture: InteractionCapture,
    onCaptured: () -> Unit
) {
    var userMessage by remember { mutableStateOf("") }
    var aiResponse by remember { mutableStateOf("") }
    var wasHelpful by remember { mutableStateOf(true) }
    
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        
        Text(
            "📝 Capture Interaction",
            style = MaterialTheme.typography.titleLarge
        )
        
        Text(
            "Paste conversations from ChatGPT, Claude, or any AI here.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        
        OutlinedTextField(
            value = userMessage,
            onValueChange = { userMessage = it },
            label = { Text("Your Message") },
            modifier = Modifier
                .fillMaxWidth()
                .height(120.dp),
            minLines = 4
        )
        
        OutlinedTextField(
            value = aiResponse,
            onValueChange = { aiResponse = it },
            label = { Text("AI Response") },
            modifier = Modifier
                .fillMaxWidth()
                .height(120.dp),
            minLines = 4
        )
        
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text("Was this helpful?")
            Switch(
                checked = wasHelpful,
                onCheckedChange = { wasHelpful = it }
            )
        }
        
        Button(
            onClick = {
                if (userMessage.isNotBlank() && aiResponse.isNotBlank()) {
                    capture.capture(
                        userMessage = userMessage,
                        aiResponse = aiResponse,
                        wasHelpful = wasHelpful
                    )
                    userMessage = ""
                    aiResponse = ""
                    wasHelpful = true
                    onCaptured()
                }
            },
            modifier = Modifier.fillMaxWidth(),
            enabled = userMessage.isNotBlank() && aiResponse.isNotBlank()
        ) {
            Text("✅ Capture & Learn")
        }
        
        Spacer(modifier = Modifier.height(16.dp))
        
        Text(
            "💡 Tip: Akasha learns from EVERY interaction. The more you capture, the better it gets at understanding YOU.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.primary
        )
    }
}

@Composable
fun HistoryTab(interactions: List<Interaction>) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
    ) {
        Text(
            "📜 Interaction History",
            style = MaterialTheme.typography.titleLarge
        )
        Text(
            "${interactions.size} total interactions",
            style = MaterialTheme.typography.bodySmall
        )
        
        Spacer(modifier = Modifier.height(16.dp))
        
        LazyColumn(
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            items(interactions.reversed()) { interaction ->
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = if (interaction.wasHelpful)
                            MaterialTheme.colorScheme.primaryContainer
                        else
                            MaterialTheme.colorScheme.errorContainer
                    )
                ) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Text(
                            interaction.userMessage.take(100) + 
                            if (interaction.userMessage.length > 100) "..." else "",
                            style = MaterialTheme.typography.bodyMedium
                        )
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(
                            "${if (interaction.wasHelpful) "✅" else "❌"} ${interaction.timeOfDay}:00 • ${interaction.appUsed}",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        }
    }
}

// ============================================
// BACKGROUND SERVICE (OPTIONAL)
// ============================================

/**
 * Background service that can capture chats automatically
 * via accessibility service (requires permission)
 * 
 * This would monitor:
 * - ChatGPT app
 * - Claude app  
 * - Browser with AI chats
 * - Any text being shared to "Akasha"
 * 
 * And automatically capture interactions
 */