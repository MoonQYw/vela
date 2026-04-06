"""Consumer Export API — CSV/Excel export."""

import csv
import io
from pydantic import BaseModel

from fastapi.responses import StreamingResponse

from app.api.consumer import router
from app.core.auth.deps import CurrentUser


class ExportRequest(BaseModel):
    columns: list[str]
    rows: list[dict]
    format: str = "csv"


@router.post("/export")
async def export_data(body: ExportRequest, user: CurrentUser):
    if body.format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=body.columns)
        writer.writeheader()
        for row in body.rows:
            writer.writerow({k: row.get(k, "") for k in body.columns})
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=export.csv"},
        )

    return {"error": "Unsupported format. Use 'csv'."}
