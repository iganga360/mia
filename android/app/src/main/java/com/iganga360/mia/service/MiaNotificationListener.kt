package com.iganga360.mia.service

import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification

/**
 * Opt-in NotificationListenerService so Mia can summarize recent alerts when authorized.
 */
class MiaNotificationListener : NotificationListenerService() {

    override fun onListenerConnected() {
        super.onListenerConnected()
        instance = this
    }

    override fun onListenerDisconnected() {
        if (instance === this) instance = null
        super.onListenerDisconnected()
    }

    fun recentSummaries(limit: Int = 10): List<Map<String, String>> =
        activeNotifications
            ?.take(limit)
            ?.map { sbn: StatusBarNotification ->
                val extras = sbn.notification.extras
                mapOf(
                    "package" to sbn.packageName,
                    "title" to (extras.getCharSequence("android.title")?.toString() ?: ""),
                    "text" to (extras.getCharSequence("android.text")?.toString() ?: ""),
                )
            }
            ?: emptyList()

    companion object {
        @Volatile
        var instance: MiaNotificationListener? = null
            private set
    }
}
