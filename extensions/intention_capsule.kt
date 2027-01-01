package com.akasha.flinger

import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.security.MessageDigest

/**
 * The core Akasha Intention Capsule
 * This travels through the Git network
 */
@Serializable
data class IntentionCapsule(
    val intent: String,
    val originDevice: String,
    val timestamp: Long,
    val compressedContext: String = "",
    val signature: String = "",
    val targetRepo: String = "",
    val hopCount: Int = 0,
    val visitedRepos: List<String> = emptyList(),
    val responseChain: List<Response> = emptyList()
) {
    @Serializable
    data class Response(
        val repoId: String,
        val contribution: String,
        val timestamp: Long
    )
    
    fun toJson(): String = Json.encodeToString(this)
    
    fun generateId(): String {
        val data = "$intent$originDevice$timestamp"
        val digest = MessageDigest.getInstance("SHA-256")
        val hash = digest.digest(data.toByteArray())
        return hash.joinToString("") { "%02x".format(it) }.substring(0, 16)
    }
    
    fun addResponse(repoId: String, contribution: String): IntentionCapsule {
        return copy(
            hopCount = hopCount + 1,
            visitedRepos = visitedRepos + repoId,
            responseChain = responseChain + Response(
                repoId = repoId,
                contribution = contribution,
                timestamp = System.currentTimeMillis()
            )
        )
    }
    
    companion object {
        fun fromJson(json: String): IntentionCapsule {
            return Json.decodeFromString(json)
        }
    }
}