import json
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..db import RESUME_DIR, get_conn, load_profile
from ..schemas import ProfileIn
from ..services import resume as resume_svc
from ..services.fetch51job import now_iso

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("")
def get_profile():
    p = load_profile()
    data = p["data"]
    return {
        "initialized": bool(data.get("target_roles") and data.get("cities")),
        "profile": data,
        "has_resume": bool(p["resume_text"]),
        "resume_name": Path(p["resume_path"]).name.split("__", 1)[-1] if p["resume_path"] else "",
        "resume_chars": len(p["resume_text"]),
    }


@router.put("")
def save_profile(body: ProfileIn):
    with get_conn() as c:
        c.execute("UPDATE profile SET data_json=?, updated_at=? WHERE id=1",
                  (json.dumps(body.model_dump(), ensure_ascii=False), now_iso()))
    return {"ok": True}


@router.post("/resume")
async def upload_resume(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt", ".md"}:
        raise HTTPException(400, "仅支持 PDF / DOCX / TXT 简历")
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "简历文件不能超过 10MB")
    dest = RESUME_DIR / f"{uuid.uuid4().hex[:8]}__{Path(file.filename).name}"
    dest.write_bytes(content)
    try:
        text = resume_svc.extract_text(dest)
    except Exception as e:  # 损坏文件 / 加密 PDF 等
        dest.unlink(missing_ok=True)
        raise HTTPException(400, f"简历解析失败：{e}")
    if len(text) < 30:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, "未能从文件中提取到文字（可能是扫描件），请上传可复制文字的简历")
    with get_conn() as c:
        c.execute("UPDATE profile SET resume_text=?, resume_path=?, updated_at=? WHERE id=1",
                  (text, str(dest), now_iso()))
    return {"ok": True, "chars": len(text)}
