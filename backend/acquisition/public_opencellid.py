import csv
import io
from dataclasses import dataclass

from sqlalchemy.orm import Session

from backend.core.models import CellSite

OPENCELLID_LICENSE = "CC-BY-SA-4.0 (OpenCelliD crowdsourced reference)"


@dataclass(frozen=True)
class OpenCelliDImportSummary:
    total_rows: int
    imported_rows: int
    skipped_rows: int
    warning: str


def import_opencellid_csv(
    db: Session, csv_text: str, *, license_ref: str = OPENCELLID_LICENSE
) -> OpenCelliDImportSummary:
    """
    Parse OpenCelliD-format CSV into CellSite reference records.
    Crowdsourced coordinates are approximate centroids, never live subscriber locations.
    """
    reader = csv.DictReader(io.StringIO(csv_text))
    total = 0
    imported = 0
    skipped = 0

    for row in reader:
        total += 1
        try:
            rat = (row.get("radio") or "").strip().upper()
            mcc = int(row["mcc"])
            mnc = int(row["net"])
            tac = int(row["area"]) if row.get("area") else None
            cell_id = str(row["cell"]).strip()
            lon = float(row["lon"])
            lat = float(row["lat"])
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0) or not cell_id or not rat:
                skipped += 1
                continue
        except (KeyError, ValueError, TypeError):
            skipped += 1
            continue

        db.add(
            CellSite(
                mcc=mcc,
                mnc=mnc,
                tac=tac,
                cell_id=cell_id,
                rat=rat,
                latitude=lat,
                longitude=lon,
                source_type="public_reference",
                license_ref=license_ref,
            )
        )
        imported += 1

    db.commit()
    return OpenCelliDImportSummary(
        total_rows=total,
        imported_rows=imported,
        skipped_rows=skipped,
        warning="OpenCelliD coordinates are crowdsourced centroids, not surveyed tower locations.",
    )
