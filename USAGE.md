# AI Collector 使用说明

> 项目：`wzdnzd/ai-collector`——自动收集公网上可用的 AIGC API 服务，最终产出 **OpenAI 兼容接口地址列表**（可当订阅链接用）。
> 官方文档站：<https://deepwiki.com/wzdnzd/ai-collector>

---

## 1. 这个项目在做什么

一条完整的流水线：

```
采集候选域名  →  去重 / 黑名单过滤  →  逐个探测可用性  →  按协议参数输出链接  →  推送到存储
   ↑                                                                    ↑
 scripts/pages/pipeline                                                push（gist/local/...）
```

探测方式很直接：向候选站点的 `/v1/chat/completions` 等接口发一句固定提问，检查返回内容是否包含关键词（默认 `ChatGPT is`），从而判断该站点是否"白嫖可用"，并顺便测出是否支持流式、模型版本号。

---

## 2. 安装

```powershell
pip install -r requirements.txt
```

依赖：`aiofiles` `aiohttp` `certifi` `cryptography` `nopecha` `tqdm`。

> ⚠️ `cmd/download.py` 还 `import requests`，但 **requirements.txt 里没写**，用那个脚本需要额外 `pip install requests`。
> Python 3.x（本机实测 3.14 可跑通）。

---

## 3. 五个入口，按用途选

| 文件 | 干什么 | 典型场景 |
|---|---|---|
| `main.py` | 主流程：拉远程 JSON 配置 → 采集 → 探测 → 推送 | GitHub Actions 定时跑 |
| `check.py` | 拿一个本地域名/链接文件批量探测 | 手里已有一批站点想筛 |
| `repository.py` | 抓某个 GitHub 仓库所有 fork 的部署域名再探测 | 收集一键部署的镜像站 |
| `cmd/search.py` | GitHub 代码搜索扫 API Key 并验证有效性 | 扫 sk- / AIzaSy 等密钥 |
| `cmd/download.py` | FOFA 搜索落地页 | 需要 `CUSTOMIZED_FOFA_API` |

---

## 4. 环境变量

模板在 `.env.default`，复制为 `.env` 后 `utils.load_dotenv()` 会自动加载：

| 变量 | 用途 |
|---|---|
| `COLLECT_CONF` | 远程配置文件 URL（等价 `main.py -c`） |
| `PUSH_TOKEN` | 推送 token，所有非 local 引擎必需 |
| `DISABLE_BLACKLIST` | `true`/`1` 时跳过黑名单 |
| `LOCAL_MODE` | `true`/`1` 时走本地文件存储 |
| `LOCAL_BASEDIR` | local 引擎的写入根目录 |
| `GITHUB_TOKEN` | `pipeline.py` 调 GitHub REST API 用 |
| `USER_SESSION` | `cmd/search.py` 网页搜索用的 `user_session` cookie |
| `NOPECHA_KEY` | 过 Cloudflare Turnstile（`scripts/xapi.py` 签到用） |
| `CUSTOMIZED_FOFA_API` | FOFA API 地址（`cmd/download.py`） |
| `NO_PARAMS` | `true`/`1` 时输出结果去掉 URL 上的查询参数 |

---

## 5. `main.py` —— 主流程

```powershell
python main.py -c https://example.com/collect.json -a -m gpt-5-mini -n 512 -s
```

参数：`-c/--config` 远程配置 URL（必需，也读 `COLLECT_CONF`）、`-a/--async` 异步探测、`-m/--model` 模型名（默认 `gpt-5-mini`）、`-n/--num` 并发数、`-s/--show` 进度条、`-f/--filename` 结果文件名。

### 5.1 远程配置格式

```json
{
  "threshold": 72,
  "wander": true,
  "potentials": "",
  "question": "",
  "keyword": "",
  "model": "gpt-5-mini",

  "storage": {
    "engine": "gist",
    "token": "ghp_xxx",
    "items": {
      "availables":  { "gistid": "...", "filename": "availables.txt", "username": "..." },
      "candidates":  { "gistid": "...", "filename": "candidates.txt", "username": "..." },
      "blockedsites":{ "gistid": "...", "filename": "blockedsites.txt", "username": "..." }
    }
  },

  "blacklist": { "auto": false, "address": "blockedsites" },

  "scripts": {
    "carrot#fetch": {
      "enable": true,
      "params": {
        "https://站点列表页": { "enable": true, "include": ["关键词"], "regex": "" }
      }
    }
  },

  "pages": {
    "https://某个网页": {
      "enable": true,
      "params": { "include": "", "exclude": "", "regex": "", "urlpath": "", "mode": "" }
    }
  },

  "stream":  { "strict": true, "isolation": false, "persist": "streaming" },
  "versioned": { "enable": true, "gpt3": "...", "gpt4": "..." }
}
```

要点：
- `storage.items` 里**必须**有 `availables` 和 `candidates` 两个 key（`main.py:315` 会强制校验）。
- `scripts` 的 key 格式是 `模块路径#函数名`，如 `carrot#fetch`、`zyq#collect`、`xapi#checkin`（正则见 `main.py:36`）。
- `pages` 里页面里正则抽取到的 URL 还会再拼 `urlpath` 和 `?mode=`。

> ⚠️ 仓库里的 `config.default.json` 是**旧格式**（没有 `storage`，scripts 是扁平结构），`main.py` 现在读不到它，直接跑会报 `[ConfigError] cannot found any valid storage configuration`。别照抄它。

### 5.2 `scripts` 下可用的采集器

| 脚本 | 函数 | 参数 | 说明 |
|---|---|---|---|
| `scripts/carrot.py` | `fetch` | `include` `exclude` `regex` `lapse` | 爬 carrot 站点表格页，自动跳过含"注册/登录"的行 |
| `scripts/zyq.py` | `collect` | `url` `passphrase` `peer` `types` `include` `exclude` | 赵也清站点，`web_url` 是 AES 加密的，密钥从 `main.js` 里自动抠 |
| `scripts/xapi.py` | `checkin` | `path` `unit` `sitekey` `sitelink` `done` `uheader` `accounts[{token,cookie,uid}]` | OneAPI/NewAPI 自动签到，顺带查额度；返回空 list，只做日志 |

> `config.default.json` 里写的 `aalib#extract` 在仓库中**不存在**对应文件，会被 `[ScriptError]` 跳过。

### 5.3 推送存储引擎（`push.py`）

| engine | 平台 | 需要的 config 字段 |
|---|---|---|
| `gist` | GitHub Gist | `gistid` `filename` `username` |
| `imperial` | imperialb.in | `fileid` |
| `pastefy` | pastefy.app | `fileid` |
| `pastegg` | paste.gg | `folderid` `fileid` `username` |
| `qbin` | qbin.me | `fileid`（可选 `password` `expire`） |
| `local` | 本地文件 | `fileid`（可选 `folderid`），需 `LOCAL_MODE=true` |

对应读取地址（`raw_url`）会自动拼出来，`main.py` 的 `fetct_exist()` 就是靠它回读历史结果做增量。

---

## 6. `check.py` —— 本地批量检测（最常用）

```powershell
python check.py -f candidates.txt -m gpt-5-mini -t 512 -w -s
```

输入文件一行一个域名或完整 URL；结果写到 `availables-<model>-<时间>.txt`。

| 参数 | 说明 |
|---|---|
| `-f/--filename` | **必填**，待检测文件 |
| `-m/--model` | 模型名，默认 `gpt-5-mini` |
| `-p/--provider` | `openwebui` / `oneapi` / `librechat`：自动注册登录拿账号和 API Key |
| `-a/--allocation` | 额度阈值（$），provider 模式过滤余额不足的账号 |
| `-w/--wander` | 把 `COMMON_APIS` 四个常见路径都试一遍 |
| `-t/--thread` | 并发线程数 |
| `-n/--num` | 进程数（`-b` 分片时用） |
| `-b/--blocked` + `-c/--chunk` | 同步分片模式 |
| `-q/--question` + `-k/--keyword` | 自定义提问与校验关键词，**必须成对出现** |
| `-s/--style` | `0`=openai-like `1`=azure `2`=anthropic `3`=gemini |
| `-z/--zany` | 自定义请求头，`k:v` 用 `:` 分、多组用 `|` 分 |
| `-e/--easing` | 宽松模式，不再要求响应模型与请求模型严格一致 |

### 6.1 provider 模式（自动开账号）

`-p oneapi` 会：注册/登录 → 拿 `access_token` → 创建 `sk-` API Key → 拉 `/v1/models` → 生成 `https://域名/v1/chat/completions?token=sk-xxx`。

- `openwebui`：`/api/v1/auths/signup`，API 地址 `/openai/chat/completions`
- `oneapi`：`/api/user/register`，API 地址 `/v1/chat/completions`，Key 当 token 用
- `librechat`：`/api/auth/register`，API 地址 `/api/ask/<owner>`（style 为 `OTHER`，非标准）

账号信息落在 `data/<provider>/accounts.txt`，摘要写 `data/<provider>/<provider>-summary.json`。

---

## 7. `repository.py` —— 从 GitHub fork 里挖部署

```powershell
python repository.py -u wzdnzd -r ai-collector -v -b -j
```

`-u/--username` `-r/--repository` 必填。逻辑：列出该仓库所有 fork → 取 fork 的 Vercel/部署状态 → 只保留 `success`（或 "checks for deployment have failed" 这种其实成功的）→ 提取 `environment_url` → 探测。

其他参数：`-s/--sort`（newest/oldest/stargazers/watchers）、`-g/--generate` 全量重建、`-v/--verify` 只复检存量、`-i/--ignore` 跳过检测、`-p/--persist` 指定 JSON 存储配置、`-e/--exclude` 正则排除、`-o/--overlay` 叠加本地 `deployments.txt`。

本地文件落在 `data/<repo>/{deployments,material,candidates,sites}.txt`（`-c/--concat` 时目录名加用户名前缀）。

---

## 8. `cmd/search.py` —— GitHub 扫 API Key

```powershell
# 需要 GitHub token（-r 走 REST API）或 user_session cookie（默认走网页搜索）
python cmd/search.py -o -s ghp_xxx -r -f
```

| 开关 | 扫什么 |
|---|---|
| `-o/--openai` | `sk-...T3BlbkFJ...` / `sk-proj-...` / `sk-svcacct-...` |
| `-c/--claude` | `sk-ant-(sid01|api03)-...AA`，含 sessionKey 校验 |
| `-g/--gemini` | `AIzaSy...` |
| `-a/--azure` | `*.openai.azure.com` 地址 + 32 位 key |
| `-d/--doubao` | 火山方舟 UUID endpoint |
| `-q/--qianfan` | `bce-v3/ALTAK-...` |
| `-x/--stabilityai` | `sk-[a-zA-Z0-9]{48}` |
| `-y/--gooeyai` | gooey.ai key |
| `-v/--variant` | 自定义 provider，配合 `-pb/-pc/-pl/-pk/-pm/-pn/-pq/-pp` |

结果按可用性分文件存到 `cmd/<provider>/`：`valid-keys.txt`、`no-quota-keys.txt`、`wait-check-keys.txt`、`material.txt`、`links.txt`、`summary.json`。

它内置了一套 GitHub 搜索限流绕过的逻辑（`generate_api_refined_queries` / `generate_regex_queries`）：结果数超上限时自动按 language、size、extension 或正则前缀枚举拆成多个子查询。`-t` 并发、`-i` 请求间隔、`-e` 跳过搜索只复检。

---

## 9. `cmd/download.py` —— FOFA 搜索

```powershell
$env:CUSTOMIZED_FOFA_API="https://your-fofa-api"
python cmd/download.py -k "body=\"ChatGPT is\"" -f result.txt
```

---

## 10. 输出链接的协议参数

最终产出长这样：

```
https://example.com/v1/chat/completions?stream=true&version=4&style=0&token=sk-xxx&model=gpt-5-mini&mapping=gpt-4:gpt-5-mini
```

| 参数 | 含义 |
|---|---|
| `stream` | 该站是否支持 SSE 流式 |
| `version` | 模型版本，`3`=3.5 档，`4`=4 档 |
| `style` | `0` openai-like / `1` azure / `2` anthropic / `3` gemini |
| `token` | 访问令牌，多个用逗号分隔 |
| `model` | 强制指定模型 |
| `mapping` | 模型映射，`旧:新`，多组用逗号分隔 |
| `unstable` | 留给 worker.js 用的标记 |

`main.py` 靠 `version=` 把站点分到 `versioned.gpt3` / `versioned.gpt4` 两个分组，靠 `stream=true` 分出"支持 event-stream"的快站单独存一份。

---

## 11. `server/worker.js` —— 把链接池变成一个 API

Cloudflare Worker：把上面收集到的一堆链接塞进 KV（namespace 变量名 `openAPIs`，key 是 API 路径，value 是 JSON），对外只暴露一个标准 OpenAI 接口。

1. 建 KV namespace 绑定到 `openAPIs`
2. 加 secret `SECRET_KEY`（请求时放 `Authorization: Bearer <SECRET_KEY>`）
3. 可选 `GPT5MINI_ONLY=true` 强制把所有请求改成 `gpt-5-mini`（`GPT4OMINI_ONLY`/`GPT35_ONLY` 仍作为旧名兼容）
4. 可选 `REMOTE_SUBLINK` 指向订阅链接，`POST /v1/sync` 或定时触发自动拉取并写 KV

行为：随机选一个上游 → 按 value 里的 `stream`/`defaultModel`/`modelMapping`/`token` 改造请求 → 失败自动重试下一个（最多 3 次）；上游不支持流式时会自己造 SSE 帧转换。

---

## 12. GitHub Actions

`.github/workflows/pipeline.yaml`：cron `15 00-15/2 * * *`（UTC），即每 2 小时跑一次 `python -u ./main.py`。需要配两个 secret：`COLLECT_CONF`、`PUSH_TOKEN`。`.github/workflows/delete.yaml` 每周日清理 30 天前的 workflow 记录。

---

## 13. 代码里几个已知的坑

1. **`utils.FILEPATH_PROTOCAL` 未定义** —— `push.py:386`（`PushToLocal.raw_url`）引用了它，`utils.py` 里只有 `CTX`/`USER_AGENT`/`PATH`/`FILE_LOCK`。local 模式一调 `raw_url()` 就 `AttributeError`。要用 local 存储得先在 `utils.py` 补一个 `FILEPATH_PROTOCAL = "file://"`。
2. **`config.default.json` 是旧格式**，`main.py` 现在必须有 `storage` 段。
3. **`cmd/download.py` 少声明 `requests` 依赖**。
4. **`scripts/aalib.py` 不存在**，配置里写了只会打错误日志。
5. **`harvester` 子模块没初始化**（`.gitmodules` 指向 `wzdnzd/harvester`），当前是空目录，代码里未见引用。
6. `logger.py` 在**项目根目录**写 `workflow.log`，`cmd/search.py` 写 `cmd/search.log`。
7. `urlvalidator.py` 会拒绝 localhost、`127.x`、`192.168.x`、`172.16-31.x` 等内网地址——不要把内网站点喂给它。
8. `interactive.py` 的 `chat()`/`chat_async()` 遇到 400/401 会直接判 `terminate` 放弃该域名的其余尝试路径。

---

## 14. 快速上手三条路

**A. 我有一批域名，只想筛出能用的**
```powershell
python check.py -f candidates.txt -m gpt-5-mini -t 512 -w
```

**B. 我想从某个仓库的部署里找**（纯本地，不需要 token）
```powershell
python repository.py -u <用户名> -r <仓库名> -b -j
```

**C. 我想全自动定时跑**
配好 `.env`（`COLLECT_CONF` + `PUSH_TOKEN`）和远程 JSON 配置，然后：
```powershell
python main.py -c https://你的地址/collect.json -a
```