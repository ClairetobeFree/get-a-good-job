"""51job 搜索与职位数据适配。

以 Playwright 捕获 51job 搜索接口为唯一数据来源，并在本模块内整理成
数据库和前端统一使用的职位字段，避免抓取字段适配分散在其他模块。
"""

import hashlib
import json
import random
import time
from datetime import datetime
from pathlib import Path
from typing import TypedDict
from urllib.parse import quote, urljoin, urlparse

from playwright.sync_api import sync_playwright


class JobItem(TypedDict, total=False):
    job_id: str
    source: str
    job_url: str
    url: str
    title: str
    company: str
    city: str
    post_date: str
    salary: str
    salary_text: str
    salary_min: float
    salary_max: float
    address: str
    experience: str
    degree: str
    lon: float | int | str | None
    lat: float | int | str | None
    term: str
    active_label: list[object]
    work_year_require: str
    company_size: str
    description: str


def get_city_list() -> dict[str, str]:
    """读取 51job 城市名称与区域编码的映射。"""
    citycode_path = Path(__file__).with_name("citycode.json")
    with citycode_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_city_code(cityname: str) -> str:
    return get_city_list().get(cityname, "")


def _normalize_job_url(job: dict) -> str:
    """清理搜索接口返回的岗位链接，并拒绝非 51job 域名链接。"""
    raw = str(job.get("jobHref") or job.get("jobDetailUrl") or "").strip()
    if not raw:
        return ""

    if raw.startswith("//"):
        raw = "https:" + raw
    elif raw.startswith("/"):
        raw = urljoin("https://we.51job.com/", raw)
    elif not raw.startswith(("http://", "https://")):
        return ""

    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or not host:
        return ""
    if host != "51job.com" and not host.endswith(".51job.com"):
        return ""
    return raw


def fetch_51job(keyword: str, jobarea: str, max_page: int = 2) -> list[dict]:
    """打开 51job 搜索页并监听其搜索接口，返回原始岗位字段。"""
    results: list[dict] = []
    seen: set[str] = set()
    area_code = get_city_code(jobarea)

    def handle_response(response):
        if "api/job/search-pc" not in response.url or response.status != 200:
            return
        try:
            items = response.json()["resultbody"]["job"]["items"]
        except (KeyError, TypeError, ValueError):
            return

        for job in items:
            # 同一职位可能跨页出现，优先按职位 ID 去重。
            uid = str(job.get("jobId") or f"{job.get('jobName')}_{job.get('companyName')}")
            if uid in seen:
                continue
            seen.add(uid)
            results.append({
                "job_id": str(job.get("jobId") or ""),
                "job_url": _normalize_job_url(job),
                "title": job.get("jobName") or "",
                "company": job.get("companyName") or "",
                "city": job.get("jobAreaString") or "",
                "post_date": job.get("issueDateString") or "",
                "salary": job.get("provideSalaryString") or "",
                "experience": job.get("workYearString") or "",
                "degree": job.get("degreeString") or "",
                "lon": job.get("lon"),
                "lat": job.get("lat"),
                "term": job.get("termStr") or "",
                "active_label": job.get("onlineHrLabelList") or [],
                "work_year_require": job.get("workYearString") or "",
                "company_size": job.get("companySizeString") or "",
                "description": job.get("jobDescribe") or "",
            })

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1920, "height": 1080},
            )
            page = context.new_page()
            page.on("response", handle_response)
            url = (
                "https://we.51job.com/pc/search?"
                f"keyword={quote(str(keyword))}&searchType=2&jobArea={area_code}"
            )
            page.goto(url, wait_until="domcontentloaded")
            time.sleep(random.uniform(5, 8))

            for page_no in range(2, max_page + 1):
                try:
                    page.click(f"text={page_no}", timeout=5000)
                    time.sleep(random.uniform(6, 10))
                except Exception:
                    print("未找到页码，可能已到末页")
                    break
        finally:
            browser.close()

    return results


def _real_search(city: str, keyword: str) -> list[JobItem]:
    """把 51job 搜索接口字段映射为应用内部统一的职位结构。"""
    normalized: list[JobItem] = []
    for raw in fetch_51job(keyword=keyword, jobarea=city):
        title = raw.get("title") or ""
        company = raw.get("company") or ""
        url = raw.get("job_url") or ""
        job_id = str(raw.get("job_id") or hashlib.md5(
            f"{city}|{keyword}|{title}|{company}|{url}".encode()
        ).hexdigest())
        salary = raw.get("salary") or ""
        normalized.append(JobItem(
            job_id=job_id,
            source="51job",
            job_url=url,
            url=url,
            title=title,
            company=company,
            # 使用查询城市，确保与本地职位筛选条件一致。
            city=city,
            post_date=raw.get("post_date") or "",
            salary=salary,
            salary_text=salary,
            experience=raw.get("experience") or "",
            degree=raw.get("degree") or "",
            lon=raw.get("lon"),
            lat=raw.get("lat"),
            term=raw.get("term") or "",
            active_label=raw.get("active_label") or [],
            work_year_require=raw.get("work_year_require") or "",
            company_size=raw.get("company_size") or "",
            address=raw.get("address") or "",
            description=raw.get("description") or "",
        ))
    return normalized


def _mock_search(city: str, keyword: str) -> list[JobItem]:
    """仅在真实抓取尚未实现时提供演示数据。"""
    base = [
        ("B端产品UI设计师", "某SaaS科技有限公司", 15, 25, "负责企业级后台产品的界面设计与设计规范维护，需熟悉 Figma、组件库设计，有前端协作经验优先。"),
        ("高级UI/交互设计师", "某云计算公司", 20, 35, "负责云控制台及数据可视化产品设计，需有 B 端设计系统建设经验。"),
        ("设计系统工程师（设计/前端）", "某企业服务公司", 18, 30, "搭建并维护设计系统，推动设计与前端落地一致性，需懂 Vue/React 与设计 Token。"),
    ]
    out: list[JobItem] = []
    for i, (title, company, lo, hi, desc) in enumerate(base):
        jid = hashlib.md5(f"mock|{city}|{keyword}|{i}".encode()).hexdigest()[:12]
        url = f"https://search.51job.com/?keyword={quote(keyword)}"
        out.append(JobItem(
            job_id=f"51job-mock-{jid}", source="51job", title=title,
            company=company, city=city, salary_text=f"{lo}-{hi}K",
            salary_min=lo, salary_max=hi, address=f"{city}市（示例地址）",
            url=url, job_url=url, description=desc,
        ))
    return out


def search(city: str, keyword: str) -> tuple[list[JobItem], bool]:
    """返回职位列表和 mock 标记，供职位刷新路由直接调用。"""
    try:
        return _real_search(city, keyword), False
    except NotImplementedError:
        return _mock_search(city, keyword), True


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def platform_links(keyword: str, city: str) -> list[dict[str, str]]:
    """生成其他招聘平台的搜索跳转链接。"""
    kw = quote(keyword)
    return [
        {"name": "BOSS直聘", "url": f"https://www.zhipin.com/web/geek/job?query={kw}"},
        {"name": "智联招聘", "url": f"https://sou.zhaopin.com/?kw={kw}"},
        {"name": "猎聘", "url": f"https://www.liepin.com/zhaopin/?key={kw}"},
    ]
