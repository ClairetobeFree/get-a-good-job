"""高德 Web 服务 API 封装。"""
import asyncio
import httpx
import time

from ..db import get_setting

BASE = "https://restapi.amap.com"
CATEGORIES = {
    "library": "图书馆",
    "park": "公园",
    "parking": "停车场",
    "mall": "商场",
    "cafe": "咖啡馆",
}

# 个人认证开发者周边搜索额度为 3 QPS；留出空间给同账号的其他调用。
_AROUND_MIN_INTERVAL_SECONDS = 1.0
_around_lock = asyncio.Lock()
_last_around_request = 0.0


class AmapError(Exception):
    pass


def _key() -> str:
    k = get_setting("amap_web_key")
    if not k:
        raise AmapError("请先在「设置」中配置高德 Web 服务 Key")
    return k


async def _get(path: str, params: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(f"{BASE}{path}", params={"key": _key(), **params})
        r.raise_for_status()
        data = r.json()
    if str(data.get("status")) != "1":
        raise AmapError(data.get("info", "高德接口错误"))
    return data


async def ip_location() -> dict:
    data = await _get("/v3/ip", {})
    rect = data.get("rectangle")
    if not rect or not isinstance(rect, str):
        raise AmapError("IP 定位失败，请在设置中手动选择城市/地址")
    (x1, y1), (x2, y2) = [tuple(map(float, p.split(","))) for p in rect.split(";")]
    return {"lng": (x1 + x2) / 2, "lat": (y1 + y2) / 2, "city": data.get("city"), "province": data.get("province")}


async def geocode(address: str, city: str = "") -> dict:
    data = await _get("/v3/geocode/geo", {"address": address, "city": city})
    geos = data.get("geocodes") or []
    if not geos:
        raise AmapError("未找到该地址")
    lng, lat = map(float, geos[0]["location"].split(","))
    return {"lng": lng, "lat": lat, "formatted": geos[0].get("formatted_address")}


async def reverse_geocode(lng: float, lat: float) -> str:
    """根据经纬度查询高德格式化地址。"""
    data = await _get("/v3/geocode/regeo", {
        "location": f"{lng},{lat}",
        "extensions": "base",
    })
    return (data.get("regeocode") or {}).get("formatted_address") or ""


async def around(lng: float, lat: float, keyword: str, radius: int = 3000) -> list[dict]:
    global _last_around_request
    # 对所有周边搜索串行限速，避免“全部分类”或快速切换造成短时 QPS 峰值。
    async with _around_lock:
        delay = _AROUND_MIN_INTERVAL_SECONDS - (time.monotonic() - _last_around_request)
        if delay > 0:
            await asyncio.sleep(delay)
        _last_around_request = time.monotonic()
    data = await _get("/v5/place/around", {
        "location": f"{lng},{lat}", "keywords": keyword, "radius": radius,
        "sortrule": "distance", "page_size": 20, "show_fields": "business",
    })
    out = []
    for p in data.get("pois", []):
        try:
            plng, plat = map(float, p["location"].split(","))
        except (KeyError, ValueError):
            continue
        out.append({"id": p.get("id"), "name": p.get("name"), "address": p.get("address"),
                    "distance": p.get("distance"), "lng": plng, "lat": plat, "type": p.get("type")})
    return out


async def route_minutes(origin: tuple[float, float], dest: tuple[float, float], mode: str, city: str = "") -> int | None:
    """mode: driving | transit。返回分钟数，失败返回 None。"""
    o, d = f"{origin[0]},{origin[1]}", f"{dest[0]},{dest[1]}"
    try:
        if mode == "driving":
            data = await _get("/v3/direction/driving", {"origin": o, "destination": d})
            return round(int(data["route"]["paths"][0]["duration"]) / 60)
        data = await _get("/v3/direction/transit/integrated", {"origin": o, "destination": d, "city": city or "全国"})
        return round(int(data["route"]["transits"][0]["duration"]) / 60)
    except (AmapError, KeyError, IndexError, ValueError, httpx.HTTPError):
        return None
