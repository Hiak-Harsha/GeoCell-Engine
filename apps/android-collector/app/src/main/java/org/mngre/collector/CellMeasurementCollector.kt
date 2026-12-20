package org.mngre.collector

import android.annotation.SuppressLint
import android.content.Context
import android.os.Build
import android.telephony.CellIdentityLte
import android.telephony.CellIdentityNr
import android.telephony.CellInfo
import android.telephony.CellInfoGsm
import android.telephony.CellInfoLte
import android.telephony.CellInfoNr
import android.telephony.CellInfoWcdma
import android.telephony.CellSignalStrengthLte
import android.telephony.CellSignalStrengthNr
import android.telephony.TelephonyManager
import java.time.Instant
import java.util.UUID

class CellMeasurementCollector(private val context: Context) {

    data class DiagnosticStatus(
        val totalCellsVisible: Int,
        val servingRat: String?,
        val rsrpAvailable: Boolean,
        val timingAdvanceAvailable: Boolean,
        val neighborCount: Int,
    )

    private fun validInt(value: Int): Int? = if (value == CellInfo.UNAVAILABLE) null else value

    @SuppressLint("MissingPermission")
    fun captureSnapshot(
        deviceRef: String,
        authorisationRef: String,
        gnss: ReferenceGnss?,
    ): Pair<CanonicalMeasurement?, DiagnosticStatus> {
        val tm = context.getSystemService(Context.TELEPHONY_SERVICE) as TelephonyManager
        val allCells = tm.allCellInfo ?: emptyList()

        val lteServing = allCells.filterIsInstance<CellInfoLte>().firstOrNull { it.isRegistered }
        if (lteServing != null) {
            val id: CellIdentityLte = lteServing.cellIdentity
            val sig: CellSignalStrengthLte = lteServing.cellSignalStrength
            val mcc = id.mccString?.toIntOrNull() ?: return Pair(null, DiagnosticStatus(allCells.size, "LTE", false, false, 0))
            val mnc = id.mncString?.toIntOrNull() ?: return Pair(null, DiagnosticStatus(allCells.size, "LTE", false, false, 0))
            val ci = validInt(id.ci) ?: return Pair(null, DiagnosticStatus(allCells.size, "LTE", false, false, 0))

            val neighbors = allCells.filterIsInstance<CellInfoLte>()
                .filter { !it.isRegistered }
                .mapNotNull { n ->
                    val nCi = validInt(n.cellIdentity.ci)
                    val nPci = validInt(n.cellIdentity.pci)
                    val cellKey = nCi?.toString() ?: nPci?.let { "pci-$it" } ?: return@mapNotNull null
                    NeighborObservation(
                        cellId = cellKey,
                        pci = nPci,
                        rsrpDbm = validInt(n.cellSignalStrength.rsrp)?.toDouble(),
                        rsrqDb = validInt(n.cellSignalStrength.rsrq)?.toDouble(),
                    )
                }

            val rsrp = validInt(sig.rsrp)?.toDouble()
            val ta = validInt(sig.timingAdvance)
            val meas = CanonicalMeasurement(
                measurementId = UUID.randomUUID().toString(),
                deviceRef = deviceRef,
                authorisationRef = authorisationRef,
                timestampIso = Instant.now().toString(),
                rat = "LTE",
                mcc = mcc,
                mnc = mnc,
                tac = validInt(id.tac),
                cellId = ci.toString(),
                pci = validInt(id.pci),
                rsrpDbm = rsrp,
                rsrqDb = validInt(sig.rsrq)?.toDouble(),
                rssiDbm = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) validInt(sig.rssi)?.toDouble() else null,
                timingAdvance = ta,
                neighbors = neighbors,
                referencePosition = gnss,
            )
            return Pair(
                meas,
                DiagnosticStatus(allCells.size, "LTE", rsrp != null, ta != null, neighbors.size)
            )
        }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val nrServing = allCells.filterIsInstance<CellInfoNr>().firstOrNull { it.isRegistered }
            if (nrServing != null) {
                val id = nrServing.cellIdentity as CellIdentityNr
                val sig = nrServing.cellSignalStrength as CellSignalStrengthNr
                val mcc = id.mccString?.toIntOrNull()
                val mnc = id.mncString?.toIntOrNull()
                if (mcc != null && mnc != null && id.nci != CellInfo.UNAVAILABLE_LONG) {
                    val rsrp = validInt(sig.ssRsrp)?.toDouble()
                    val meas = CanonicalMeasurement(
                        measurementId = UUID.randomUUID().toString(),
                        deviceRef = deviceRef,
                        authorisationRef = authorisationRef,
                        timestampIso = Instant.now().toString(),
                        rat = "NR",
                        mcc = mcc,
                        mnc = mnc,
                        tac = validInt(id.tac),
                        cellId = id.nci.toString(),
                        pci = validInt(id.pci),
                        rsrpDbm = rsrp,
                        rsrqDb = validInt(sig.ssRsrq)?.toDouble(),
                        rssiDbm = null,
                        timingAdvance = null,
                        neighbors = emptyList(),
                        referencePosition = gnss,
                    )
                    return Pair(meas, DiagnosticStatus(allCells.size, "NR", rsrp != null, false, 0))
                }
            }
        }

        val fallbackRat = when {
            allCells.any { it is CellInfoWcdma && it.isRegistered } -> "UMTS"
            allCells.any { it is CellInfoGsm && it.isRegistered } -> "GSM"
            else -> null
        }
        return Pair(null, DiagnosticStatus(allCells.size, fallbackRat, false, false, 0))
    }
}
