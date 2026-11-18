# 求职小助手 · 设计文档

## 1. 产品定位
面向个人求职者的本地桌面工具：**一次填写求职画像 → 自动汇总岗位 → AI 逐条比对并给出投递建议**，同时提供通勤/天气/周边场所等求职期间的生活辅助信息。数据全部存本地，API Key 不上传任何第三方（仅直连你配置的模型厂商）。

## 2. 技术选型
| 层 | 选型 | 理由 |
|---|---|---|
| 桌面壳 | Electron | 前端背景，上手快；负责启动/关闭 Python 子进程 |
| 前端 | Vue 3 + Vite + Pinia + Vue Router + Element Plus | 表单、表格、抽屉类组件齐全 |
| 后端 | Python 3.10+ / FastAPI | 内嵌 51job 抓取模块、简历解析、LLM 调用 |
| 存储 | SQLite（单文件，位于用户数据目录） | 无需额外服务 |
| 地图 | 高德 JS API 2.0（展示）+ Web 服务 API（POI/地理编码/路径） | 国内定位与 POI 最全 |
| 天气 | 和风天气（实时 + 7 天） | 国内稳定，免费额度够用 |
| AI | OpenAI 兼容协议为主（DeepSeek/通义/智谱/Moonshot/OpenAI 等都可），另留 Anthropic 适配 | 一个适配层覆盖大多数国内模型 |

运行关系：`Electron main` → 启动 `FastAPI(127.0.0.1:随机端口)` → `Vue 渲染进程` 通过 HTTP 调用。

## 3. 功能与 MVP 范围
**P0（第一版必须）**
1. 初始化向导（首次启动，必填校验）与「我的档案」编辑页
2. 51job 职位抓取 + 列表（按城市 × 目标岗位）
3. 其他平台（BOSS 直聘、智联招聘、猎聘）搜索跳转链接
4. AI 分析：单条分析 / 批量分析，结果缓存
5. 模型配置：多模型 + 多 Key，顶栏全局切换
6. 天气：当前位置今日 + 未来 7 天
7. 地图：当前位置周边 POI（图书馆/公园/停车场/商场/咖啡馆）+ 关键字搜索

**P1（之后）**：投递状态看板（待投/已投/面试/拒）、通勤时间真实计算后过滤、岗位收藏、简历版本管理、导出分析报告。

## 4. 档案字段（初始化表单）
| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| target_roles | string[] | ✅ | 多选 + 可自定义输入（如 UI 设计师、B 端产品设计师） |
| cities | string[] | ✅ | 多选，决定抓取哪些城市 |
| home_address | string | ❌ | 通勤计算起点，高德地理编码后存经纬度 |
| commute.drive_max_min | number? | ❌ | 驾车 N 分钟以内（勾选才生效） |
| commute.transit_max_min | number? | ❌ | 公共交通 N 分钟以内 |
| salary_min / salary_max | number | ❌ | 单位 K/月 |
| resume | 文件 | ❌ | PDF/DOCX，解析为文本存库（原文件也保留） |

> 建议：简历虽然标“可选”，但点击“分析”时若缺简历要明确提示——否则 AI 比对质量很差。

## 5. 核心流程：AI 分析
1. 取当前档案 + 简历文本 + 目标职位详情（JD）
2. 若有通勤约束且职位带地址：高德路径规划估算通勤，作为已知事实传给模型（**不要让模型猜距离**）
3. 构造 prompt，要求模型**只输出 JSON**：
```json
{
  "match_score": 0-100,
  "verdict": "强烈推荐 | 推荐 | 谨慎 | 不推荐",
  "strengths": ["..."],
  "gaps": ["..."],
  "salary_fit": "符合|偏低|偏高|未知",
  "commute_note": "...",
  "advice": "投递建议与简历针对性修改建议"
}
```
4. 结果按 `(job_id, profile_hash, model_id)` 缓存；档案/简历变化后自动失效

## 6. 数据模型（SQLite）
- `profile(id=1, data_json, resume_text, resume_path, updated_at)`
- `jobs(job_id PK, source, title, company, city, salary_text, salary_min, salary_max, address, url, description, fetched_at)`
- `analyses(job_id, profile_hash, model_id, result_json, created_at, PK(job_id, profile_hash, model_id))`
- `llm_models(id, name, provider, base_url, model, api_key_enc, is_active)`
- `settings(key, value)`：高德 Key、和风 Key/Host 等

API Key 使用 Fernet 加密存储，主密钥保存在用户目录下的 key 文件（后续可换系统钥匙串）。

## 7. 后端 API
| 方法 | 路径 | 说明 |
|---|---|---|
| GET/PUT | `/api/profile` | 读取/保存档案 |
| POST | `/api/profile/resume` | 上传简历并解析 |
| GET | `/api/jobs?refresh=` | 取库中职位；refresh=1 触发 51job 抓取 |
| GET | `/api/jobs/links` | 各平台跳转链接 |
| POST | `/api/analysis/{job_id}` | 单条分析（读取当前激活模型） |
| POST | `/api/analysis/batch` | 批量分析（JSON 返回每个职位的结果） |
| CRUD | `/api/models` | 模型配置；`POST /api/models/{id}/activate` 全局切换 |
| POST | `/api/models/{id}/test` | 测试连通性 |
| GET | `/api/weather?lat&lon` | 今日 + 7 天 |
| GET | `/api/places?lat&lon&type&keyword` | 周边 POI |
| GET/PUT | `/api/settings` | 第三方服务 Key |

## 8. 关键风险与建议
1. **51job 抓取稳定性**：站点有反爬与改版风险。抓取和职位字段适配集中在 `backend/app/services/fetch51job.py`，通过统一的 `JobItem` 结构接入职位路由；需要继续关注抓取失败处理和请求频率。
2. **其他平台只做跳转**：BOSS/智联的链接用“关键词 + 城市”构造，成功率取决于各站 URL 规则，需实测；失败兜底为首页。
3. **定位**：桌面端没有可靠的系统定位，建议**优先使用档案中的城市/地址，其次 IP 定位（高德 IP 定位接口）**，并允许手动修正，而不是依赖浏览器 geolocation。
4. **AI 成本**：批量分析 N 条会产生 N 次调用。建议先做规则预筛（薪资、通勤、城市），仅对通过项分析；并展示预估调用次数。
5. **隐私**：简历含个人信息，分析时会发送给你选择的模型厂商，设置页需有明确提示。
6. **高德 Key**：JS API 需要 Key + 安全密钥，Web 服务需另一个 Key，应用内分开配置。

## 9. 里程碑
- M1（1 周）：后端骨架 + 档案/向导 + 模型配置与切换
- M2（1 周）：51job 接入 + 职位列表 + 跳转链接
- M3（1 周）：AI 分析（单条→批量）+ 缓存
- M4（1 周）：天气 + 地图 + 通勤过滤
- M5：打包（PyInstaller + electron-builder）与自动更新
