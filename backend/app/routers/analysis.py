import asyncio
import hashlib
import json

from fastapi import APIRouter, HTTPException

from ..db import get_conn, load_profile
from ..schemas import BatchIn
from ..services import amap, llm
from ..services.fetch51job import now_iso
from .models import get_active_model

router = APIRouter(prefix="/api/analysis", tags=["analysis"])
ANALYSIS_PROMPT_VERSION = "job-fields-v3-resume-advice"

SYSTEM = """你是资深的求职顾问，擅长把候选人的简历与岗位描述（JD）做客观比对。
规则：
1. 只依据给出的简历与 JD 判断，不要编造简历里没有的经历；信息不足就写“未知”。
2. 通勤时间若已给出就以其为准，未给出不要猜测。
3. 只输出一个 JSON 对象，不要任何额外文字，字段如下：
{"match_score": 0-100 的整数,
 "verdict": "强烈推荐" | "推荐" | "谨慎" | "不推荐",
 "strengths": ["匹配点，最多4条"],
 "gaps": ["差距或风险，最多4条"],
 "salary_fit": "符合" | "偏低" | "偏高" | "未知",
 "commute_note": "通勤情况简述",
 "advice": "是否投递的建议，以及简历针对该岗位应如何调整（100-200字）"}
"""

RESUME_ADVICE_SYSTEM = """你是专业的简历编辑顾问。请根据候选人现有简历、岗位 JD 和匹配分析，给出针对该职位的简历修改意见。
只允许重组、精炼和突出简历中已经存在的事实，不得编造项目、职责、数据、技能或成果；如果缺少可量化结果，提示候选人补充真实数据，不要代为虚构。
只输出一个 JSON 对象，格式如下：
{"summary":"总体调整方向","suggestions":[{"section":"简历模块","current":"当前内容或现状","rewrite":"建议改写内容","reason":"调整原因"}],"keywords":["建议突出且简历中已有依据的关键词"]}
提供 3-5 条具体建议；如果当前简历没有可直接改写的原文，current 写明需要补充的信息，并在 rewrite 中给出不包含虚构事实的填写框架。"""


def _profile_hash(p: dict) -> str:
    raw = ANALYSIS_PROMPT_VERSION + json.dumps(p["data"], sort_keys=True, ensure_ascii=False) + p["resume_text"]
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


async def _commute_info(profile: dict, job: dict) -> str:
    c = profile.get("commute") or {}
    loc = profile.get("home_location")
    if not loc or not job.get("address") or not (c.get("drive_enabled") or c.get("transit_enabled")):
        return "未提供（缺少住址/职位地址或未设置通勤期望）"
    try:
        dest = await amap.geocode(job["address"], job.get("city") or "")
    except Exception:
        return "职位地址无法解析"
    origin, parts = (loc["lng"], loc["lat"]), []
    if c.get("drive_enabled"):
        m = await amap.route_minutes(origin, (dest["lng"], dest["lat"]), "driving")
        parts.append(f"驾车约 {m} 分钟（期望 ≤{c.get('drive_max_min')}）" if m else "驾车时间获取失败")
    if c.get("transit_enabled"):
        m = await amap.route_minutes(origin, (dest["lng"], dest["lat"]), "transit", job.get("city") or "")
        parts.append(f"公共交通约 {m} 分钟（期望 ≤{c.get('transit_max_min')}）" if m else "公共交通时间获取失败")
    return "；".join(parts)


async def _resume_advice(job: dict, resume: str, analysis: dict, model: dict) -> dict:
    """推荐职位时追加一次模型调用，生成基于简历事实的定向修改建议。"""
    prompt = f"""# 当前简历
{resume[:8000]}

# 目标岗位
职位：{job.get('title') or '未提供'} | 公司：{job.get('company') or '未提供'}
经验要求：{job.get('work_year_require') or job.get('experience') or '未提供'}
学历要求：{job.get('degree') or '未提供'} | 用工类型：{job.get('term') or '未提供'}
公司规模：{job.get('company_size') or '未提供'}
JD：
{(job.get('description') or '')[:5000]}

# 首轮匹配分析
匹配点：{json.dumps(analysis.get('strengths') or [], ensure_ascii=False)}
差距与风险：{json.dumps(analysis.get('gaps') or [], ensure_ascii=False)}
投递建议：{analysis.get('advice') or ''}

请给出可以直接用于本职位申请的简历修改建议。改写内容必须忠于当前简历事实。"""
    text = await llm.chat(model, RESUME_ADVICE_SYSTEM, prompt, max_tokens=1800)
    return llm.parse_json(text)


async def _analyze(job: dict, profile: dict, model: dict, force: bool) -> dict:
    phash = _profile_hash(profile)
    with get_conn() as c:
        if not force:
            row = c.execute("SELECT result_json FROM analyses WHERE job_id=? AND profile_hash=? AND model_id=?",
                            (job["job_id"], phash, model["id"])).fetchone()
            if row:
                return {**json.loads(row["result_json"]), "cached": True}
    p = profile["data"]
    commute = await _commute_info(p, job)
    active_labels = job.get("active_label") or []
    if isinstance(active_labels, str):
        try:
            active_labels = json.loads(active_labels)
        except json.JSONDecodeError:
            active_labels = [active_labels]
    if not isinstance(active_labels, list):
        active_labels = [active_labels]
    active_labels_text = "、".join(
        str(label.get("labelTranslateName") or label.get("labelName") or label.get("name") or "")
        if isinstance(label, dict) else str(label)
        for label in active_labels
    ) or "未提供"
    user = f"""# 候选人求职意向
目标岗位：{', '.join(p.get('target_roles', []))}
意向城市：{', '.join(p.get('cities', []))}
期望薪资：{p.get('salary_min') or '未填'} - {p.get('salary_max') or '未填'} K/月
# 通勤（已核实）
{commute}
# 候选人简历
{profile['resume_text'][:6000]}
# 岗位信息
职位：{job.get('title') or '未提供'}
公司：{job.get('company') or '未提供'} | 城市：{job.get('city') or '未提供'} | 地址：{job.get('address') or '未提供'}
薪资：{job.get('salary_text') or '未提供'} | 发布日期：{job.get('post_date') or '未提供'}
经验要求：{job.get('work_year_require') or job.get('experience') or '未提供'} | 学历要求：{job.get('degree') or '未提供'}
用工类型：{job.get('term') or '未提供'} | 公司规模：{job.get('company_size') or '未提供'}
职位活跃标签：{active_labels_text}
职位坐标：经度 {job.get('lon') or '未提供'}，纬度 {job.get('lat') or '未提供'}
JD：
{(job.get('description') or '')[:4000]}
"""
    text = await llm.chat(model, SYSTEM, user)
    result = llm.parse_json(text)
    if result.get("verdict") in {"推荐", "强烈推荐"}:
        try:
            result["resume_advice"] = await _resume_advice(job, profile["resume_text"], result, model)
        except llm.LLMError as e:
            # 保留首轮评估，单独告知前端第二阶段建议未能生成。
            result["resume_advice"] = {"error": str(e)}
    else:
        result["resume_advice"] = None
    with get_conn() as c:
        c.execute("INSERT OR REPLACE INTO analyses(job_id,profile_hash,model_id,result_json,created_at) VALUES(?,?,?,?,?)",
                  (job["job_id"], phash, model["id"], json.dumps(result, ensure_ascii=False), now_iso()))
    return {**result, "cached": False}


def _prepare(job_ids: list[str]):
    model = get_active_model()
    if not model:
        raise HTTPException(400, "请先在「设置 → AI 模型」中添加并选择一个模型")
    profile = load_profile()
    if not profile["data"].get("target_roles"):
        raise HTTPException(400, "请先完成求职档案")
    if not profile["resume_text"]:
        raise HTTPException(400, "请先上传简历，否则无法做有效比对")
    marks = ",".join("?" * len(job_ids))
    with get_conn() as c:
        rows = [dict(r) for r in c.execute(f"SELECT * FROM jobs WHERE job_id IN ({marks})", job_ids)]
    if not rows:
        raise HTTPException(404, "职位不存在")
    return model, profile, rows


@router.get("/cached")
def cached():
    """返回当前档案 + 当前激活模型下所有已缓存的分析结果。"""
    model, profile = get_active_model(), load_profile()
    if not model:
        return {}
    with get_conn() as c:
        rows = c.execute("SELECT job_id,result_json FROM analyses WHERE profile_hash=? AND model_id=?",
                         (_profile_hash(profile), model["id"])).fetchall()
    return {r["job_id"]: {**json.loads(r["result_json"]), "cached": True} for r in rows}


@router.post("/batch")
async def batch(body: BatchIn):
    model, profile, jobs = _prepare(body.job_ids)
    sem = asyncio.Semaphore(3)

    async def run(j):
        async with sem:
            try:
                return j["job_id"], await _analyze(j, profile, model, body.force)
            except llm.LLMError as e:
                return j["job_id"], {"error": str(e)}

    return dict(await asyncio.gather(*[run(j) for j in jobs]))


@router.post("/{job_id}")
async def single(job_id: str, force: bool = False):
    model, profile, jobs = _prepare([job_id])
    try:
        return await _analyze(jobs[0], profile, model, force)
    except llm.LLMError as e:
        raise HTTPException(502, str(e))
