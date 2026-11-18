from fastapi import APIRouter, HTTPException

from ..db import decrypt, encrypt, get_conn
from ..schemas import ModelIn
from ..services import llm

router = APIRouter(prefix="/api/models", tags=["models"])


def _mask(key: str) -> str:
    return f"{key[:3]}***{key[-4:]}" if len(key) > 8 else "***"


def _public(row) -> dict:
    return {"id": row["id"], "name": row["name"], "provider": row["provider"], "base_url": row["base_url"],
            "model": row["model"], "is_active": bool(row["is_active"]), "api_key_masked": _mask(decrypt(row["api_key_enc"]))}


def get_active_model() -> dict | None:
    with get_conn() as c:
        row = c.execute("SELECT * FROM llm_models WHERE is_active=1").fetchone()
    if not row:
        return None
    return {"id": row["id"], "name": row["name"], "provider": row["provider"], "base_url": row["base_url"],
            "model": row["model"], "api_key": decrypt(row["api_key_enc"])}


@router.get("")
def list_models():
    with get_conn() as c:
        return [_public(r) for r in c.execute("SELECT * FROM llm_models ORDER BY id")]


@router.post("")
def create_model(body: ModelIn):
    if not body.api_key:
        raise HTTPException(400, "请填写 API Key")
    with get_conn() as c:
        first = c.execute("SELECT COUNT(*) FROM llm_models").fetchone()[0] == 0
        cur = c.execute("INSERT INTO llm_models(name,provider,base_url,model,api_key_enc,is_active) VALUES(?,?,?,?,?,?)",
                        (body.name, body.provider, body.base_url.strip(), body.model.strip(), encrypt(body.api_key), 1 if first else 0))
    return {"id": cur.lastrowid}


@router.put("/{mid}")
def update_model(mid: int, body: ModelIn):
    with get_conn() as c:
        row = c.execute("SELECT * FROM llm_models WHERE id=?", (mid,)).fetchone()
        if not row:
            raise HTTPException(404, "模型不存在")
        enc = encrypt(body.api_key) if body.api_key else row["api_key_enc"]
        c.execute("UPDATE llm_models SET name=?,provider=?,base_url=?,model=?,api_key_enc=? WHERE id=?",
                  (body.name, body.provider, body.base_url.strip(), body.model.strip(), enc, mid))
    return {"ok": True}


@router.delete("/{mid}")
def delete_model(mid: int):
    with get_conn() as c:
        row = c.execute("SELECT is_active FROM llm_models WHERE id=?", (mid,)).fetchone()
        c.execute("DELETE FROM llm_models WHERE id=?", (mid,))
        if row and row["is_active"]:  # 删除了激活项，则自动激活剩余的第一个
            c.execute("UPDATE llm_models SET is_active=1 WHERE id=(SELECT MIN(id) FROM llm_models)")
    return {"ok": True}


@router.post("/{mid}/activate")
def activate(mid: int):
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM llm_models WHERE id=?", (mid,)).fetchone():
            raise HTTPException(404, "模型不存在")
        c.execute("UPDATE llm_models SET is_active=(id=?)", (mid,))
    return {"ok": True}


@router.post("/{mid}/test")
async def test(mid: int):
    with get_conn() as c:
        row = c.execute("SELECT * FROM llm_models WHERE id=?", (mid,)).fetchone()
    if not row:
        raise HTTPException(404, "模型不存在")
    m = {"provider": row["provider"], "base_url": row["base_url"], "model": row["model"], "api_key": decrypt(row["api_key_enc"])}
    try:
        reply = await llm.chat(m, "你是一个测试助手。", "请只回复：OK", max_tokens=20)
        return {"ok": True, "reply": reply.strip()[:50]}
    except llm.LLMError as e:
        return {"ok": False, "error": str(e)}
