package org.mngre.collector

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.text.InputType
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.FormBody
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

class MainActivity : AppCompatActivity() {

    private lateinit var serverInput: EditText
    private lateinit var emailInput: EditText
    private lateinit var passwordInput: EditText
    private lateinit var statusText: TextView
    private lateinit var authText: TextView
    private lateinit var consentBox: CheckBox

    private val httpClient = OkHttpClient()
    private val uiScope = CoroutineScope(Dispatchers.Main)

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { updateDiagnostics() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val prefs = getSharedPreferences("mngre_prefs", Context.MODE_PRIVATE)
        val scroll = ScrollView(this)
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(44, 56, 44, 48)
        }

        val title = TextView(this).apply {
            text = "MNGRE Research Collector"
            textSize = 20f
        }

        serverInput = EditText(this).apply {
            hint = "Backend URL"
            setText(prefs.getString("base_url", "http://192.168.31.226:8000"))
        }
        emailInput = EditText(this).apply {
            hint = "Researcher Email"
            setText(prefs.getString("email", "researcher@example.org"))
        }
        passwordInput = EditText(this).apply {
            hint = "Password (min 8 chars)"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            setText(prefs.getString("password", "strongpassword1"))
        }

        authText = TextView(this).apply {
            textSize = 13f
            text = "Device Ref: ${prefs.getString("device_ref", "Not enrolled")}"
        }
        statusText = TextView(this).apply { textSize = 14f }
        consentBox = CheckBox(this).apply {
            text = "I explicitly consent to cellular + GNSS collection for MNGRE research."
        }

        val permBtn = Button(this).apply {
            text = "1. Grant Location & Telephony Permissions"
            setOnClickListener {
                permissionLauncher.launch(
                    arrayOf(
                        Manifest.permission.ACCESS_FINE_LOCATION,
                        Manifest.permission.READ_PHONE_STATE
                    )
                )
            }
        }

        val enrolBtn = Button(this).apply {
            text = "2. Sign In & Auto-Enrol Device"
            setOnClickListener { signInAndEnrol() }
        }

        val startBtn = Button(this).apply {
            text = "3. Start Foreground Collection"
            setOnClickListener {
                if (!consentBox.isChecked) {
                    statusText.text = "Consent must be checked before starting collection."
                    return@setOnClickListener
                }
                val token = prefs.getString("jwt_token", "") ?: ""
                val deviceRef = prefs.getString("device_ref", "") ?: ""
                val authRef = prefs.getString("authorisation_ref", "") ?: ""
                if (token.isBlank() || deviceRef.isBlank() || authRef.isBlank()) {
                    statusText.text = "Please complete Step 2 (Sign In & Auto-Enrol) first."
                    return@setOnClickListener
                }
                val intent = Intent(this@MainActivity, CollectorForegroundService::class.java).apply {
                    putExtra("base_url", serverInput.text.toString().trim().trimEnd('/'))
                    putExtra("jwt_token", token)
                    putExtra("device_ref", deviceRef)
                    putExtra("authorisation_ref", authRef)
                }
                ContextCompat.startForegroundService(this@MainActivity, intent)
                updateDiagnostics()
            }
        }

        val stopBtn = Button(this).apply {
            text = "Stop Collection"
            setOnClickListener {
                stopService(Intent(this@MainActivity, CollectorForegroundService::class.java))
                updateDiagnostics()
            }
        }

        listOf(title, serverInput, emailInput, passwordInput, consentBox, permBtn, enrolBtn, startBtn, stopBtn, authText, statusText)
            .forEach { layout.addView(it) }
        scroll.addView(layout)
        setContentView(scroll)
        updateDiagnostics()
    }

    private fun signInAndEnrol() {
        val baseUrl = serverInput.text.toString().trim().trimEnd('/')
        val email = emailInput.text.toString().trim()
        val password = passwordInput.text.toString()
        val prefs = getSharedPreferences("mngre_prefs", Context.MODE_PRIVATE)
        prefs.edit().putString("base_url", baseUrl).putString("email", email).putString("password", password).apply()

        authText.text = "Connecting to $baseUrl ..."
        uiScope.launch(Dispatchers.IO) {
            try {
                // 1. Register user (ignore 409 if already registered)
                val regBody = JSONObject().put("email", email).put("password", password).put("role", "researcher").toString()
                httpClient.newCall(
                    Request.Builder().url("$baseUrl/api/v1/users/register")
                        .post(regBody.toRequestBody("application/json".toMediaType())).build()
                ).execute().close()

                // 2. Login for JWT
                val formBody = FormBody.Builder().add("username", email).add("password", password).build()
                val tokenResp = httpClient.newCall(
                    Request.Builder().url("$baseUrl/api/v1/auth/token").post(formBody).build()
                ).execute()
                val tokenJson = JSONObject(tokenResp.body?.string() ?: "{}")
                tokenResp.close()
                val token = tokenJson.getString("access_token")

                // 3. Enrol pseudonymous device
                val androidId = Settings.Secure.getString(contentResolver, Settings.Secure.ANDROID_ID) ?: Build.MODEL
                val enrolBody = JSONObject()
                    .put("raw_identifier", "${Build.MANUFACTURER}-${Build.MODEL}-$androidId")
                    .put("device_model", "${Build.MANUFACTURER} ${Build.MODEL}")
                    .put("os_version", "Android ${Build.VERSION.RELEASE}")
                    .toString()
                val enrolResp = httpClient.newCall(
                    Request.Builder().url("$baseUrl/api/v1/devices/enroll")
                        .addHeader("Authorization", "Bearer $token")
                        .post(enrolBody.toRequestBody("application/json".toMediaType())).build()
                ).execute()
                val deviceRef = JSONObject(enrolResp.body?.string() ?: "{}").getString("device_ref")
                enrolResp.close()

                // 4. Grant consent
                val consentBody = JSONObject()
                    .put("device_ref", deviceRef)
                    .put("purpose", "controlled_research")
                    .put("scope", "cellular_and_gnss")
                    .toString()
                val consentResp = httpClient.newCall(
                    Request.Builder().url("$baseUrl/api/v1/consents")
                        .addHeader("Authorization", "Bearer $token")
                        .post(consentBody.toRequestBody("application/json".toMediaType())).build()
                ).execute()
                val authRef = JSONObject(consentResp.body?.string() ?: "{}").getString("authorisation_ref")
                consentResp.close()

                prefs.edit()
                    .putString("jwt_token", token)
                    .putString("device_ref", deviceRef)
                    .putString("authorisation_ref", authRef)
                    .apply()

                withContext(Dispatchers.Main) {
                    authText.text = "Enrolled: $deviceRef\nConsent: $authRef"
                }
            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    authText.text = "Enrol failed: ${e.message}"
                }
            }
        }
    }

    private fun updateDiagnostics() {
        val hasLoc = ContextCompat.checkSelfPermission(
            this, Manifest.permission.ACCESS_FINE_LOCATION
        ) == PackageManager.PERMISSION_GRANTED
        val hasPhone = ContextCompat.checkSelfPermission(
            this, Manifest.permission.READ_PHONE_STATE
        ) == PackageManager.PERMISSION_GRANTED

        if (!hasLoc || !hasPhone) {
            statusText.text = "Permissions missing. Location=$hasLoc, PhoneState=$hasPhone"
            return
        }

        val collector = CellMeasurementCollector(this)
        val (_, diag) = collector.captureSnapshot("diag-preview", "diag-auth", null)
        statusText.text = """
            Modem Diagnostics:
            - Visible Cells: ${diag.totalCellsVisible}
            - Serving RAT: ${diag.servingRat ?: "Unavailable"}
            - RSRP Available: ${diag.rsrpAvailable}
            - Timing Advance Available: ${diag.timingAdvanceAvailable}
            - Neighbours Visible: ${diag.neighborCount}
            - Offline Queue Size: ${CollectorForegroundService.offlineQueue.size}
        """.trimIndent()
    }
}
