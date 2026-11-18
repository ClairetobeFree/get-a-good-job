"""定位 / 天气 / 周边 POI / 第三方 Key 设置。"""
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException

from ..db import get_setting, set_setting
from ..services import amap

router = APIRouter(prefix="/api", tags=["geo"])

SETTING_KEYS = ["amap_web_key", "amap_js_key", "amap_js_secret", "qweather_key", "qweather_host"]


@router.get("/settings")
def get_settings():
    return {k: get_setting(k) for k in SETTING_KEYS}


@router.put("/settings")
def put_settings(body: dict):
    for k, v in body.items():
        if k in SETTING_KEYS:
            set_setting(k, str(v).strip())
    return {"ok": True}


@router.get("/location")
async def location():
    """默认定位：IP 定位（桌面端没有可靠的系统定位）。前端可用档案地址覆盖。"""
    try:
        return await amap.ip_location()
    except (amap.AmapError, httpx.HTTPError) as e:
        raise HTTPException(502, str(e))


@router.get("/geocode")
async def geocode(address: str, city: str = ""):
    try:
        return await amap.geocode(address, city)
    except (amap.AmapError, httpx.HTTPError) as e:
        raise HTTPException(502, str(e))


@router.get("/weather")
async def weather(lat: float, lon: float):
    key = get_setting("qweather_key")
    host = get_setting("qweather_host").rstrip("/")
    if not key or not host:
        raise HTTPException(400, "请先在「设置」中配置和风天气 API Host 与 Key")
    if not host.startswith("http"):
        host = "https://" + host
    headers, loc = {"X-QW-Api-Key": key}, f"{lon:.2f},{lat:.2f}"
    try:
        async with httpx.AsyncClient(timeout=15, headers=headers) as c:
            now = (await c.get(f"{host}/v7/weather/now", params={"location": loc})).json()
            daily = (await c.get(f"{host}/v7/weather/7d", params={"location": loc})).json()
    except httpx.HTTPError as e:
        raise HTTPException(502, f"天气服务请求失败：{e}")
    if now.get("code") != "200" or daily.get("code") != "200":
        raise HTTPException(502, f"天气服务返回错误：now={now.get('code')} 7d={daily.get('code')}")
    return {"now": now["now"], "daily": daily["daily"], "updateTime": now.get("updateTime")}


@router.get("/places")
async def places(lat: float, lon: float, type: Optional[str] = None, keyword: Optional[str] = None, radius: int = 3000):
    if keyword:
        kws = [keyword]
    elif type and type in amap.CATEGORIES:
        kws = [amap.CATEGORIES[type]]
    else:
        kws = list(amap.CATEGORIES.values())
    try:
        out = []
        for kw in kws:
            for p in await amap.around(lon, lat, kw, radius):
                p["category"] = kw if not keyword else "搜索结果"
                out.append(p)
    except (amap.AmapError, httpx.HTTPError) as e:
        raise HTTPException(502, str(e))
    return {"places": out}
