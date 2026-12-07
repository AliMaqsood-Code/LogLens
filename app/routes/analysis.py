from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.prediction_service import analyze_lines, summarize

router = APIRouter(prefix="/api", tags=["analysis"])

ALLOWED_EXTENSIONS = (".log", ".txt")
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_ANOMALIES_RETURNED = 200


@router.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    name = file.filename or ""
    if not name.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(400, "Only .log and .txt files are supported.")

    data = await file.read()
    if not data:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is too large (limit is 20 MB).")

    lines = data.decode("utf-8", errors="replace").splitlines()
    df = analyze_lines(lines)
    if df.empty:
        raise HTTPException(422, "No valid OpenStack log lines were found in this file.")

    anomalies = df[df["label"] == 1].sort_values("score", ascending=False)
    return {
        "filename": name,
        "summary": summarize(df),
        "anomalies": anomalies[["line_no", "level", "component", "score", "raw"]]
        .head(MAX_ANOMALIES_RETURNED)
        .to_dict(orient="records"),
    }