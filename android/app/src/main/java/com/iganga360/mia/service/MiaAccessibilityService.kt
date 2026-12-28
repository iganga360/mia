package com.iganga360.mia.service

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.os.Bundle
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

/**
 * User-consented AccessibilityService giving Mia safe screen perception & control:
 * - Read visible UI node tree summaries
 * - Global actions (Home, Back, Recents)
 * - Gesture taps & text entry into focused fields
 * All high-impact operations remain gated by Mia's server-side 4-tier SafetyPolicyGate.
 */
class MiaAccessibilityService : AccessibilityService() {

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        // Intentionally lightweight; events are sampled only when requested by the owner.
    }

    override fun onInterrupt() {
        // Required override when system interrupts accessibility feedback.
    }

    override fun onDestroy() {
        if (instance === this) instance = null
        super.onDestroy()
    }

    fun snapshotVisibleLabels(maxNodes: Int = 40): List<String> {
        val root = rootInActiveWindow ?: return emptyList()
        val labels = mutableListOf<String>()
        collectLabels(root, labels, maxNodes)
        return labels
    }

    private fun collectLabels(node: AccessibilityNodeInfo?, out: MutableList<String>, maxNodes: Int) {
        if (node == null || out.size >= maxNodes) return
        val text = node.text?.toString()?.trim()
        val desc = node.contentDescription?.toString()?.trim()
        val value = text?.takeIf { it.isNotEmpty() } ?: desc?.takeIf { it.isNotEmpty() }
        if (value != null && !out.contains(value)) out.add(value)
        for (i in 0 until node.childCount) {
            if (out.size >= maxNodes) break
            collectLabels(node.getChild(i), out, maxNodes)
        }
    }

    fun tap(x: Float, y: Float, durationMs: Long = 80L): Boolean {
        if (x < 0f || y < 0f) return false
        val path = Path().apply { moveTo(x, y) }
        val stroke = GestureDescription.StrokeDescription(path, 0L, durationMs)
        return dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
    }

    fun typeIntoFocused(text: String): Boolean {
        val focused = rootInActiveWindow?.findFocus(AccessibilityNodeInfo.FOCUS_INPUT) ?: return false
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
        }
        return focused.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
    }

    fun globalNav(action: String): Boolean = when (action.uppercase()) {
        "HOME" -> performGlobalAction(GLOBAL_ACTION_HOME)
        "BACK" -> performGlobalAction(GLOBAL_ACTION_BACK)
        "RECENTS" -> performGlobalAction(GLOBAL_ACTION_RECENTS)
        "NOTIFICATIONS" -> performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS)
        else -> false
    }

    companion object {
        @Volatile
        var instance: MiaAccessibilityService? = null
            private set
    }
}
