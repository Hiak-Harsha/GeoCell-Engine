package org.mngre.collector

import org.json.JSONArray
import org.json.JSONObject

data class NeighborObservation(
    val cellId: String,
    val pci: Int?,
    val rsrpDbm: Double?,
    val rsrqDb: Double?,
)

data class ReferenceGnss(
    val latitude: Double,
    val longitude: Double,
    val accuracyM: Float,
)

data class CanonicalMeasurement(
    val measurementId: String,
    val deviceRef: String,
    val authorisationRef: String,
    val timestampIso: String,
    val rat: String,
    val mcc: Int,
    val mnc: Int,
    val tac: Int?,
    val cellId: String,
    val pci: Int?,
    val rsrpDbm: Double?,
    val rsrqDb: Double?,
    val rssiDbm: Double?,
    val timingAdvance: Int?,
    val neighbors: List<NeighborObservation>,
    val referencePosition: ReferenceGnss?,
) {
    fun toJson(): JSONObject {
        val network = JSONObject()
            .put("rat", rat)
            .put("mcc", mcc)
            .put("mnc", mnc)
            .put("tac", tac ?: JSONObject.NULL)
            .put("cell_id", cellId)
            .put("pci", pci ?: JSONObject.NULL)

        val radio = JSONObject()
            .put("rsrp_dbm", rsrpDbm ?: JSONObject.NULL)
            .put("rsrq_db", rsrqDb ?: JSONObject.NULL)
            .put("rssi_dbm", rssiDbm ?: JSONObject.NULL)
            .put("timing_advance", timingAdvance ?: JSONObject.NULL)

        val neighborArr = JSONArray()
        neighbors.forEach { n ->
            neighborArr.put(
                JSONObject()
                    .put("cell_id", n.cellId)
                    .put("pci", n.pci ?: JSONObject.NULL)
                    .put("rsrp_dbm", n.rsrpDbm ?: JSONObject.NULL)
                    .put("rsrq_db", n.rsrqDb ?: JSONObject.NULL)
            )
        }

        val root = JSONObject()
            .put("measurement_id", measurementId)
            .put("source_type", "android_collector")
            .put("device_ref", deviceRef)
            .put("timestamp", timestampIso)
            .put("network", network)
            .put("radio", radio)
            .put("neighbors", neighborArr)
            .put(
                "provenance",
                JSONObject()
                    .put("authorisation_ref", authorisationRef)
                    .put("adapter_version", "1.0")
                    .put("schema_version", "1.0")
            )

        if (referencePosition != null) {
            root.put(
                "reference_position",
                JSONObject()
                    .put("latitude", referencePosition.latitude)
                    .put("longitude", referencePosition.longitude)
                    .put("accuracy_m", referencePosition.accuracyM.toDouble())
                    .put("source", "gnss")
            )
        } else {
            root.put("reference_position", JSONObject.NULL)
        }
        return root
    }
}
