# Mia Android Companion — R8 / ProGuard keep rules

# Keep app protocol models & AppFunctions entry points intact
-keep class com.iganga360.mia.protocol.** { *; }
-keep class com.iganga360.mia.appfunctions.** { *; }

# Keep source line numbers for readable crash reports
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile

# Suppress optional JSR-305 / Conscrypt / BouncyCastle warnings from OkHttp
-dontwarn okhttp3.**
-dontwarn okio.**
-dontwarn org.conscrypt.**
-dontwarn org.bouncycastle.**
-dontwarn org.openjsse.**
