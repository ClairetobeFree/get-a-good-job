import asyncio
import json
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException

from ..db import get_conn, load_profile
from ..services import amap, fetch51job

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("/cities")
def list_cities():
    return {"cities": list(fetch51job.get_city_list().keys())}


@router.get("")
async def list_jobs(refresh: bool = False, city: Optional[str] = None, keyword: Optional[str] = None):
    data = load_profile()["data"]
    cities = [city] if city else data.get("cities", [])
    roles = [keyword] if keyword else data.get("target_roles", [])
    if not cities or not roles:
        raise HTTPException(400, "请先完成求职档案（目标岗位、城市必填）")

    mock = False
    if refresh:
        combos = [(c, r) for c in cities for r in roles]
        results = await asyncio.gather(*[asyncio.to_thread(fetch51job.search, c, r) for c, r in combos])
        # 多个岗位/城市组合可能返回同一职位，按 job_id 合并后统一入库。
        unique_jobs = {}
        for items, is_mock in results:
            mock = mock or is_mock
            for item in items:
                unique_jobs.setdefault(item["job_id"], dict(item))

        with get_conn() as conn:
            # 清除本次城市范围内已过期的普通搜索缓存，收藏职位始终保留。
            city_marks = ",".join("?" * len(cities))
            conn.execute(f"DELETE FROM jobs WHERE star=0 AND city IN ({city_marks})", cities)
            for job in unique_jobs.values():
                _save_job(conn, job, preserve_star=True)

    # 刷新后和普通读取都从同一张职位表返回，收藏状态使用 star 字段。
    marks = ",".join("?" * len(cities))
    with get_conn() as conn:
        sql = f"SELECT * FROM jobs WHERE city IN ({marks})"
        params = list(cities)
        if keyword:
            sql += " AND title LIKE ?"
            params.append(f"%{keyword}%")
        rows = conn.execute(sql + " ORDER BY fetched_at DESC", params).fetchall()
    jobs = [dict(r) for r in rows]
    for job in jobs:
        try:
            job["active_label"] = json.loads(job.get("active_label") or "[]")
        except (TypeError, json.JSONDecodeError):
            job["active_label"] = []
        job["star"] = bool(job.get("star"))

    # 为职位表统一提供前端字段名。
    for j in jobs:
        for field, default in {
            "source": "51job", "salary_min": None, "salary_max": None, "address": "",
            "description": "", "post_date": "", "experience": "", "degree": "",
            "lon": None, "lat": None, "term": "", "active_label": [],
            "work_year_require": "", "company_size": "",
        }.items():
            j.setdefault(field, default)
        j["job_url"] = j.get("job_url") or j.get("url") or ""
        j["url"] = j.get("url") or j["job_url"]
        j["salary"] = j.get("salary") or j.get("salary_text") or ""
        j["salary_text"] = j.get("salary_text") or j["salary"]
        j["publish_date"] = j.get("publish_date") or j.get("post_date") or ""
        j.setdefault("fetched_at", fetch51job.now_iso())

    # 只为还没有地址但已有坐标的职位查逆地理编码；查询失败不影响职位列表。
    address_limit = asyncio.Semaphore(5)

    async def fill_address(job: dict) -> None:
        if job.get("address") or job.get("lon") is None or job.get("lat") is None:
            return
        try:
            async with address_limit:
                job["address"] = await amap.reverse_geocode(float(job["lon"]), float(job["lat"]))
        except (amap.AmapError, ValueError, TypeError, httpx.HTTPError):
            job["address"] = ""

    await asyncio.gather(*(fill_address(job) for job in jobs))
    # 缓存逆地理编码结果，后续读取不必重复请求高德。
    resolved = [(j["address"], j["job_id"]) for j in jobs if j.get("address")]
    if resolved:
        with get_conn() as conn:
            conn.executemany("UPDATE jobs SET address=? WHERE job_id=? AND (address IS NULL OR address='')", resolved)

    # 简单薪资预筛标记（不删除，仅提示）
    lo, hi = data.get("salary_min"), data.get("salary_max")
    for j in jobs:
        j["salary_ok"] = None
        if lo and j.get("salary_max"):
            j["salary_ok"] = j["salary_max"] >= lo and (not hi or not j.get("salary_min") or j["salary_min"] <= hi)
    return {"jobs": jobs, "mock": mock}


@router.post("/{job_id}/favorite")
def favorite_job(job_id: str, job: dict):
    """更新收藏状态；搜索结果已经入库，收藏只需设置 star 标记。"""
    if str(job.get("job_id") or "") != job_id:
        raise HTTPException(400, "职位 ID 不匹配")
    with get_conn() as conn:
        _save_job(conn, job, star=1)
    return {"ok": True, "star": True}


@router.delete("/{job_id}/favorite")
def unfavorite_job(job_id: str):
    """取消收藏只清除标记，不删除搜索结果记录。"""
    with get_conn() as conn:
        conn.execute("UPDATE jobs SET star=0 WHERE job_id=?", (job_id,))
    return {"ok": True, "star": False}


@router.get("/links")
def links(keyword: Optional[str] = None, city: Optional[str] = None):
    data = load_profile()["data"]
    kw = keyword or (data.get("target_roles") or [""])[0]
    ct = city or (data.get("cities") or [""])[0]
    return {"keyword": kw, "city": ct, "links": fetch51job.platform_links(kw, ct)}


def _as_float(value) -> float | None:
    """接口坐标可能是字符串；无法解析时存为空。"""
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _save_job(conn, job: dict, star: int | None = None, preserve_star: bool = False) -> None:
    """按 job_id 写入或更新职位，并可保留数据库中既有收藏状态。"""
    active_label = job.get("active_label") or []
    if isinstance(active_label, str):
        try:
            active_label = json.loads(active_label)
        except json.JSONDecodeError:
            active_label = [active_label]
    star_update = "star=jobs.star" if preserve_star else "star=excluded.star"
    conn.execute(
        "INSERT INTO jobs(job_id,source,title,company,city,salary_text,salary_min,salary_max,address,url,description,fetched_at,post_date,experience,degree,lon,lat,term,active_label,work_year_require,company_size,star)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
        " ON CONFLICT(job_id) DO UPDATE SET source=excluded.source,title=excluded.title,company=excluded.company,city=excluded.city,"
        " salary_text=excluded.salary_text,salary_min=excluded.salary_min,salary_max=excluded.salary_max,address=excluded.address,"
        " url=excluded.url,description=excluded.description,fetched_at=excluded.fetched_at,post_date=excluded.post_date,"
        " experience=excluded.experience,degree=excluded.degree,lon=excluded.lon,lat=excluded.lat,term=excluded.term,"
        " active_label=excluded.active_label,work_year_require=excluded.work_year_require,company_size=excluded.company_size,"
        + star_update,
        (job.get("job_id"), job.get("source", "51job"), job.get("title", ""), job.get("company", ""),
         job.get("city", ""), job.get("salary_text") or job.get("salary") or "", job.get("salary_min"),
         job.get("salary_max"), job.get("address") or "", job.get("url") or job.get("job_url") or "",
         job.get("description") or "", fetch51job.now_iso(), job.get("post_date") or job.get("publish_date") or "",
         job.get("experience") or "", job.get("degree") or "", _as_float(job.get("lon")),
         _as_float(job.get("lat")), job.get("term") or "", json.dumps(active_label, ensure_ascii=False),
         job.get("work_year_require") or "", job.get("company_size") or "", 0 if star is None else star),
    )
