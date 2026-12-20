package org.mngre.collector

import android.annotation.SuppressLint
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.ConcurrentLinkedQueue

class CollectorForegroundService : Service() {

    companion object {
        const val CHANNEL_ID = "mngre_collector_channel"
        const val NOTIFICATION_ID = 1001
        val offlineQueue = ConcurrentLinkedQueue<String>()
    }

    private val scope = CoroutineScope(Dispatchers.IO)
    private var job: Job? = null
    private val httpClient = OkHttpClient()

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        createChannel()
        val notification = NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("MNGRE Research Collector Active")
            .setContentText("Collecting consented cellular + GNSS measurements.")
            .setSmallIcon(android.R.drawable.ic_menu_mylocation)
            .setOngoing(true)
            .build()
        startForeground(NOTIFICATION_ID, notification)

        val baseUrl = intent?.getStringExtra("base_url") ?: "http://10.0.2.2:8000"
        val token = intent?.getStringExtra("jwt_token") ?: ""
        val deviceRef = intent?.getStringExtra("device_ref") ?: ""
        val authRef = intent?.getStringExtra("authorisation_ref") ?: ""

        val collector = CellMeasurementCollector(this)
        val fusedClient = LocationServices.getFusedLocationProviderClient(this)

        job?.cancel()
        job = scope.launch {
            while (isActive) {
                captureAndSync(collector, fusedClient, baseUrl, token, deviceRef, authRef)
                delay(10_000L)
            }
        }
        return START_NOT_STICKY
    }

    @SuppressLint("MissingPermission")
    private fun captureAndSync(
        collector: CellMeasurementCollector,
        fusedClient: com.google.android.gms.location.FusedLocationProviderClient,
        baseUrl: String,
        token: String,
        deviceRef: String,
        authRef: String,
    ) {
        fusedClient.getCurrentLocation(Priority.PRIORITY_HIGH_ACCURACY, null)
            .addOnSuccessListener { loc ->
                val gnss = loc?.let { ReferenceGnss(it.latitude, it.longitude, it.accuracy) }
                val (measurement, _) = collector.captureSnapshot(deviceRef, authRef, gnss)
                if (measurement != null) {
                    offlineQueue.add(measurement.toJson().toString())
                    flushQueue(baseUrl, token)
                }
            }
    }

    private fun flushQueue(baseUrl: String, token: String) {
        scope.launch {
            while (offlineQueue.isNotEmpty()) {
                val payload = offlineQueue.peek() ?: break
                val req = Request.Builder()
                    .url("$baseUrl/api/v1/measurements")
                    .addHeader("Authorization", "Bearer $token")
                    .post(payload.toRequestBody("application/json".toMediaType()))
                    .build()
                try {
                    httpClient.newCall(req).execute().use { resp ->
                        if (resp.isSuccessful || resp.code == 422) {
                            offlineQueue.poll()
                        } else {
                            return@launch
                        }
                    }
                } catch (_: Exception) {
                    return@launch
                }
            }
        }
    }

    private fun createChannel() {
        val manager = getSystemService(NotificationManager::class.java)
        val channel = NotificationChannel(
            CHANNEL_ID,
            "MNGRE Foreground Collection",
            NotificationManager.IMPORTANCE_LOW
        )
        manager.createNotificationChannel(channel)
    }

    override fun onDestroy() {
        job?.cancel()
        super.onDestroy()
    }
}
