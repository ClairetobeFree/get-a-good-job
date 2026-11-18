# 后台 API 接口说明

本文对应本地 FastAPI 后端。开发模式默认地址为 `http://127.0.0.1:8765`，接口前缀为 `/api`。启动后可访问 `/docs` 查看 FastAPI 自动生成的交互式文档；接口请求和响应均使用 JSON，简历上传除外。

## 通用约定

- 桌面端后端只供本机应用访问，CORS 当前允许 Vite 开发地址和 Electron `file://` 来源。
- 成功响应按各接口说明返回。FastAPI 参数或请求体校验失败通常返回 `422`，业务校验错误通过 `detail` 返回。
- 常见状态码：`400` 请求或业务条件不满足，`404` 资源不存在，`502` 外部服务调用失败。
- 职位数据保存在本地 SQLite；职位使用 `job_id` 去重，`star` 表示收藏状态（布尔值）。刷新时替换对应城市范围内未收藏的旧快照，收藏职位保留。
- AI 模型密钥以 Fernet 加密后保存；设置接口目前用于本机应用配置，包含外部服务 Key。

## 健康检查

### `GET /api/health`

检查后端是否启动。

```json
{"ok": true}
```

## 求职档案与简历

### `GET /api/profile`

读取档案及简历状态。

响应：

```json
{
  "initialized": true,
  "profile": {
    "target_roles": ["产品设计师"],
    "cities": ["上海"],
    "home_address": "",
    "home_location": null,
    "commute": {"drive_enabled": false, "drive_max_min": null, "transit_enabled": false, "transit_max_min": null},
    "salary_min": null,
    "salary_max": null
  },
  "has_resume": true,
  "resume_name": "resume.pdf",
  "resume_chars": 1200
}
```

### `PUT /api/profile`

创建或更新完整档案。`target_roles`、`cities` 至少各有一项。薪资下限不得大于上限；启用驾车或公共交通通勤时必须填写对应分钟数，范围 `1–300`。

请求体：

```json
{
  "target_roles": ["产品设计师"],
  "cities": ["上海"],
  "home_address": "上海市徐汇区……",
  "home_location": {"lng": 121.44, "lat": 31.19},
  "commute": {"drive_enabled": false, "drive_max_min": null, "transit_enabled": true, "transit_max_min": 60},
  "salary_min": 20,
  "salary_max": 35
}
```

响应：`{"ok": true}`。验证失败返回 `422`。

### `POST /api/profile/resume`

使用 `multipart/form-data` 上传字段名为 `file` 的简历。支持 PDF、DOCX、TXT、MD，最大 10 MB。成功响应 `{"ok": true, "chars": 1200}`。不支持的格式、超限、损坏文件或提取文本少于 30 字时返回 `400`。

## 职位

### `GET /api/jobs/cities`

返回 51job 城市编码表中的城市名：`{"cities": ["上海", "北京"]}`。

### `GET /api/jobs`

职位列表或刷新抓取结果。

| 参数 | 类型 | 说明 |
|---|---|---|
| `refresh` | boolean，默认 `false` | `true` 时按查询条件调用 51job 抓取并更新本地职位快照 |
| `city` | string，可选 | 指定城市；省略时使用档案城市 |
| `keyword` | string，可选 | 指定职位关键词；省略时刷新使用档案目标岗位，查询结果用标题包含匹配 |

档案中没有城市或岗位且请求未提供覆盖值时返回 `400`。刷新结果跨岗位组合按 `job_id` 去重后入库。响应：

```json
{
  "mock": false,
  "jobs": [{
    "job_id": "51job-id",
    "source": "51job",
    "title": "产品设计师",
    "company": "示例公司",
    "city": "上海",
    "address": "上海市徐汇区……",
    "salary": "20-35K",
    "salary_text": "20-35K",
    "salary_min": null,
    "salary_max": null,
    "url": "https://jobs.51job.com/…",
    "job_url": "https://jobs.51job.com/…",
    "description": "职位描述……",
    "post_date": "2026-11-18 10:00:00",
    "publish_date": "2026-11-18 10:00:00",
    "experience": "3年及以上",
    "work_year_require": "3年及以上",
    "degree": "本科",
    "term": "全职",
    "active_label": ["刚刚活跃"],
    "company_size": "500-1000人",
    "lon": 121.44,
    "lat": 31.19,
    "star": false,
    "salary_ok": null,
    "fetched_at": "2026-11-18T10:00:00"
  }]
}
```

缺少有效经纬度时 `address` 可能为空；有坐标但没有地址时后端尝试高德逆地理编码。逆地理编码失败不阻断职位列表。`mock` 表示是否使用示例数据。

### `POST /api/jobs/{job_id}/favorite`

将职位设为收藏。请求体传入职位对象（列表项即可），其中 `job_id` 必须与路径一致。响应 `{"ok": true, "star": true}`。ID 不匹配返回 `400`。

### `DELETE /api/jobs/{job_id}/favorite`

取消收藏但保留职位记录。响应 `{"ok": true, "star": false}`。

### `GET /api/jobs/links`

其他招聘平台的跳转链接。参数 `keyword`、`city` 可选，默认取档案中首个岗位和城市。响应包含 `keyword`、`city` 和 `links` 数组；链接目标站的搜索规则可能随平台变更。

## AI 模型

### `GET /api/models`

列出已配置模型，返回数组。密钥只返回掩码 `api_key_masked`，不返回明文。

### `POST /api/models`

添加模型。请求体：

```json
{"name":"DeepSeek","provider":"openai","base_url":"https://api.deepseek.com/v1","model":"deepseek-chat","api_key":"…"}
```

`provider` 支持 `openai`（OpenAI 兼容协议）和 `anthropic`。首个模型会自动激活。密钥必填，否则返回 `400`。成功响应 `{"id": 1}`。

### `PUT /api/models/{mid}`

更新模型配置。`api_key` 留空时保留原密钥。不存在返回 `404`；成功响应 `{"ok": true}`。

### `DELETE /api/models/{mid}`

删除模型。删除当前激活模型时，自动激活剩余模型中 ID 最小的一项。响应 `{"ok": true}`。

### `POST /api/models/{mid}/activate`

激活模型；不存在返回 `404`。成功响应 `{"ok": true}`。

### `POST /api/models/{mid}/test`

使用模型发送简单连通性测试。响应为 `{"ok": true, "reply": "OK"}` 或 `{"ok": false, "error": "…"}`；模型错误不会变成 HTTP 错误响应。

## 职位分析

### `POST /api/analysis/{job_id}`

分析单个职位。可选查询参数 `force=true` 强制重新分析。要求已配置并激活模型、档案中有目标岗位、已上传可解析简历。缺少模型/档案/简历返回 `400`，职位不存在返回 `404`，模型调用失败返回 `502`。

成功响应包含 `match_score`、`verdict`、`strengths`、`gaps`、`salary_fit`、`commute_note`、`advice`、`cached`。推荐或强烈推荐时还包含 `resume_advice`，其中有 `summary`、`suggestions` 和 `keywords`；第二阶段调用失败时该对象包含 `error`。

### `POST /api/analysis/batch`

批量分析。请求体：`{"job_ids": ["id1", "id2"], "force": false}`。响应为以职位 ID 为键、分析结果为值的对象。批量任务内的模型错误会作为对应职位的 `{"error": "…"}` 返回。

### `GET /api/analysis/cached`

返回当前档案版本和当前激活模型下的缓存分析结果，格式为 `{job_id: result}`。没有激活模型时返回空对象。

## 地图、天气与设置

### `GET /api/settings` / `PUT /api/settings`

读取或更新 `amap_web_key`、`amap_js_key`、`amap_js_secret`、`qweather_key`、`qweather_host`。PUT 接收这些键的部分或全部值，未知键会忽略，响应 `{"ok": true}`。

### `GET /api/location`

通过高德 IP 定位，响应含 `lng`、`lat`、`city`、`province`。服务异常返回 `502`。

### `GET /api/geocode?address=…&city=…`

地址转坐标。`city` 可省略。响应含 `lng`、`lat`、`formatted`；外部服务异常返回 `502`。

### `GET /api/weather?lat=…&lon=…`

通过和风天气返回 `now`、`daily`、`updateTime`。需配置和风天气 Host 与 Key，否则返回 `400`；外部调用或服务码错误返回 `502`。

### `GET /api/places?lat=…&lon=…&type=…&keyword=…&radius=3000`

查询周边 POI。`type` 可选值：`library`、`park`、`parking`、`mall`、`cafe`；提供 `keyword` 时按关键词搜索并忽略分类；不提供分类和关键词时会依次查询所有内置分类。响应 `{"places": [...]}`，POI 项包含 ID、名称、地址、距离、经纬度、类型和展示分类。高德 Web Key 未配置或外部调用失败时返回 `502`。

周边搜索由后端统一限速，分类“全部”会产生多次上游请求，可能需要数秒完成。
