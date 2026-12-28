package com.iganga360.mia.system

import android.Manifest
import android.content.ComponentName
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.provider.Settings
import androidx.core.content.ContextCompat
import com.iganga360.mia.service.MiaAccessibilityService
import com.iganga360.mia.service.MiaNotificationListener

data class PermissionStatus(
    val accessibilityEnabled: Boolean,
    val notificationListenerEnabled: Boolean,
    val microphoneGranted: Boolean,
    val notificationsGranted: Boolean,
)

/**
 * Checks live runtime status of every Android permission Mia optionally uses.
 */
object MiaPermissionsHelper {
    fun check(context: Context): PermissionStatus {
        val accComponent = ComponentName(context, MiaAccessibilityService::class.java).flattenToString()
        val enabledAcc = Settings.Secure.getString(
            context.contentResolver,
            Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES,
        ).orEmpty()

        val notifComponent = ComponentName(context, MiaNotificationListener::class.java).flattenToString()
        val enabledNotif = Settings.Secure.getString(
            context.contentResolver,
            "enabled_notification_listeners",
        ).orEmpty()

        val mic = ContextCompat.checkSelfPermission(
            context,
            Manifest.permission.RECORD_AUDIO,
        ) == PackageManager.PERMISSION_GRANTED

        val postNotif = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS,
            ) == PackageManager.PERMISSION_GRANTED
        } else {
            true
        }

        return PermissionStatus(
            accessibilityEnabled = enabledAcc.contains(accComponent, ignoreCase = true) || MiaAccessibilityService.instance != null,
            notificationListenerEnabled = enabledNotif.contains(notifComponent, ignoreCase = true) || MiaNotificationListener.instance != null,
            microphoneGranted = mic,
            notificationsGranted = postNotif,
        )
    }
}
