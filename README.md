<div align="center">

# Airwall Open Catalog

**社区可审阅的规则库 · [Airwall](https://github.com/XideaDev/AirWall) Air Trust Engine 目的地情报**

[![Validate](https://github.com/XideaDev/AirWall-APP/actions/workflows/validate.yml/badge.svg)](https://github.com/XideaDev/AirWall-APP/actions/workflows/validate.yml)
[![Sync to prod](https://github.com/XideaDev/AirWall-APP/actions/workflows/sync-to-prod.yml/badge.svg)](https://github.com/XideaDev/AirWall-APP/actions/workflows/sync-to-prod.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**🇨🇳 中文** · [🇺🇸 English (coming soon)](#-english)

</div>

---

## 🎯 什么是 Air Trust Engine

**Air Trust Engine** 是 Airwall 的目的地情报系统。你的 Mac 每次向外发起连接,菜单栏 Airwall 会告诉你**这个连接去哪儿、是不是可信、要不要放行** —— 比如把 `xp.apple.com` 显示成 `APPLE · Push`,把 `chatgpt.com` 显示成 `AI Service · OpenAI`。

这些"翻译"来自签名规则包。规则包链路分两个通道:

| 通道 | 内容源 | 编辑方式 |
|---|---|---|
| 🏢 **官方库** | 权威规则(Apple / OpenAI / Google 官方公布的地址范围) | 后台 AdminWeb 直接编辑 |
| 🌍 **社区库(本仓)** | 社区贡献 + 上游导入(如 Loon 的 Shunt Rules) | GitHub Pull Request |

**本仓属于社区通道** —— 是**协作和审阅界面**,不是生产信任根。Airwall 客户端从不直接信任本仓的原始文件,只信任 Airwall 后台**编译并 Ed25519 签名**过的规则包。

---

## 🔄 Air Trust Engine 全链路

```mermaid
flowchart LR
    A[👨‍💻 贡献者<br/>提 PR] --> B[🤖 CI 校验<br/>validate.py]
    B --> C[👀 人工 review]
    C --> D[✅ 合并到 main]
    D --> E[🚀 CI 自动 rsync<br/>sync-to-prod]
    E --> F[📦 /opt/airwall/catalog/imports/]
    F --> G[🖥 AdminWeb<br/>审核 → 批准]
    G --> H[🔏 Ed25519 签名<br/>+ 打包]
    H --> I[🌐 trust.airwall.app<br/>CDN 分发]
    I --> J[💻 Airwall 客户端<br/>拉取更新]
    J --> K[🔍 本地 verify<br/>公钥编入二进制]
    K --> L[✨ 用户看到<br/>APPLE · Push]
```

**关键事实**:整条链路里,信任只落在最后一步的 Ed25519 签名验证上。GitHub PR 通过、CI 绿、rsync 成功、后台批准 —— **这些都不代表规则会立即到用户设备**。规则真正生效需要后台运营点「发布」、生成签名包、客户端下次心跳拉到、公钥验签通过。

---

## 📁 目录结构

```text
AirWall-APP/
├── catalog/
│   ├── labels.json              # 🏷 受管标签词汇表(唯一事实源)
│   ├── official/                # 🏢 官方规则(需要来源证明)
│   ├── community/               # 🌍 社区贡献规则
│   └── imports/                 # 📥 上游导入
│       ├── airwall-community-apple/    # Apple 精选规则(社区)
│       │   ├── pinned-source.json      # 来源元信息(id / name / kind / url)
│       │   ├── mappings.json           # 每个 .lsr 文件的标签映射
│       │   ├── AppleID.lsr             # 规则文件(Loon 风格)
│       │   └── ...
│       └── shunt-rules/         # Loon Shunt_Rules 上游导入
├── tests/
│   └── host-matches.json        # 🧪 host → 期望匹配的黑白名单
├── schemas/
│   ├── pinned-source.schema.json
│   └── source-mapping.schema.json
├── tools/
│   └── validate.py              # 🔍 PR 校验器(Python 3,无依赖)
└── .github/workflows/
    ├── validate.yml             # PR + push main 时跑 validate.py
    └── sync-to-prod.yml         # push main + catalog/** 变更 → rsync 生产
```

---

## 🚀 贡献规则包(开发者视角)

### 1. Fork 或建分支

```bash
git clone https://github.com/XideaDev/AirWall-APP.git
cd AirWall-APP
git checkout -b feat/add-<source-name>
```

### 2. 加规则

**选路径**:

- 单条纯社区规则 → `catalog/community/<your-rule>.lsr`
- 从上游整体导入(Loon / Clash 规则集)→ `catalog/imports/<source-id>/`,每个 pack 一个目录

**规则格式(Loon `.lsr`)**:每行一条,`#` 注释。

| 类型 | 例子 | 备注 |
|---|---|---|
| `DOMAIN` | `DOMAIN,www.apple.com` | 精确匹配,优先级最高 |
| `DOMAIN-SUFFIX` | `DOMAIN-SUFFIX,icloud.com` | 后缀匹配 · 单标签(如 `.com`)会 REVIEW |
| `DOMAIN-KEYWORD` | `DOMAIN-KEYWORD,chatgpt` | **永远 REVIEW** · 需人工审 |
| `DOMAIN-REGEX` | `DOMAIN-REGEX,^.*apple\.com$` | 未稳定 · 暂 REVIEW |
| `IP-CIDR` | `IP-CIDR,203.0.113.0/24` | 未稳定 · 暂 REVIEW |

**格式约束**:域名必须小写、well-formed;`TYPE,VALUE` 严禁重复。

### 3. 加元数据

导入类需两份 sidecar:

**`pinned-source.json`** — 来源元信息:

```json
{
  "id": "airwall-community-<vendor>",
  "name": "Airwall Community · <Vendor>",
  "kind": "community",
  "url": "https://airwall.app/catalog/community/<vendor>",
  "branch": "main",
  "pinnedCommit": "initial",
  "enabled": true,
  "licenseGrant": "authorized"
}
```

**`mappings.json`** — 每个 `.lsr` 文件独立映射:

```json
[
  {
    "sourceID": "airwall-community-apple",
    "path": "AppleID.lsr",
    "enabled": true,
    "defaultDecisionLabel": "Community",
    "defaultCategoryLabels": ["Apple", "Account"],
    "defaultRiskLabels": [],
    "defaultSourceLabels": ["Apple", "Airwall Community"],
    "confidence": "community",
    "importPolicy": "supportedRulesOnly",
    "reviewPolicy": "none"
  }
]
```

**所有标签值必须来自** [`catalog/labels.json`](catalog/labels.json):

- `decision`: `Official` · `Community` · `Unverified` · `Risky` · `User Allowed` · `User Blocked`
- `category`: `Ads` · `Tracking` · `AI Service` · `Media` · `API` · `CDN` · `Account` · `Push` · `Analytics` · `Payment` · `Apple`
- `risk`: `IP Only` · `Private IP` · `Unusual Port` · `Broad Keyword` · `Low Confidence`
- `source`: `Apple` · `OpenAI` · `Shunt_Rules` · `GitHub` · `Google` · `Microsoft` · `AI` · `Airwall Community`

### 4. 加测试

在 [`tests/host-matches.json`](tests/host-matches.json) 加至少一条**正向**测试;广规则加**负向**测试。

```json
{
  "host": "appleid.apple.com",
  "expectMatchType": "DOMAIN",
  "expectSourceFile": "imports/airwall-community-apple/AppleID.lsr",
  "expectLabels": {
    "decision": "Community",
    "category": ["Apple", "Account"]
  }
}
```

### 5. 本地校验

```bash
python3 tools/validate.py
```

无依赖(仅 Python 3 stdlib)。检查:结构 · 规则类型 · 域名规范化 · 重复 · 标签词汇 · 映射完整性 · host-match 期望。

**输出等级**:

- ✅ `OK` — 通过
- ⚠️ `REVIEW` — 广规则 / 关键词 / 未稳定类型,合并到 main 但发布前**需人工审**
- ❌ `FAIL` — 结构错 / 未知标签 / duplicate,CI 阻拦

### 6. 提 PR

```bash
git push -u origin feat/add-<source-name>
gh pr create
```

CI 自动跑同一个 validator。**合入 main ≠ 发布给用户** —— 只代表进入了 Open Catalog,还要经过后台运营审核 + 签名 + 分发。

---

## 🔧 我们内部工作流(维护者视角)

### Git 规范

- 默认在 `main` 上工作(除非明确要分支)
- push 前必须 `git status --short --branch`
- 🔴 **PR 开完自己合** —— 除以下三种,不停下问用户:
  1. 碰性能敏感文件(主仓的红线文件)
  2. 动生产环境 / 生产数据
  3. **单向门** —— 发出去撤不回来 / 用户装上就锁死 / 要重新审批才能改
- 从不 force push;从不 `--no-verify` 跳 hooks

### 三处对齐(生产改动前必跑)

```bash
LOCAL=$(git rev-parse --short main)
GH=$(gh api repos/XideaDev/AirWall/commits/main -q .sha | cut -c1-7)
PROD=$(ssh airwall-console 'docker inspect airtrust-server --format "{{.Config.Image}}"' | sed 's/.*://')
echo "local=$LOCAL  github=$GH  prod=$PROD"
```

三处一致才算部署完成。任一漂移 = 未部署,**先追平再动手**。

### 完成的判据

🔴 **「完成」= 用户拿到了,不是代码写完了**。任务表最后一行永远是「用户拿到」;它红着就是没完成,前面多少个绿勾都不算。

### 规划产物

- **Spec**:`docs/superpowers/specs/YYYY-MM-DD-<topic>.md` — 方案层面
- **Plan**:`docs/superpowers/plans/YYYY-MM-DD-<topic>.md` — 执行步骤
- 一个任务只落一份,新任务先查承接性

---

## 🔐 信任边界

| 会做 ✅ | 不会做 ❌ |
|---|---|
| 校验 PR 结构和标签 | **不**信任 GitHub PR 或原始文件 |
| 记录规则来源和贡献者 | **不**在本仓存储签名私钥 |
| 供 Airwall 后台运营审阅 | **不**让规则以可执行代码形式存在 |
| 声明式数据格式 | **不**把本仓当作生产信任根 |

**签名密钥**:生产 Ed25519 私钥只存生产服务器 `/opt/airwall/secrets/`,永不进本仓、永不进日志。公钥编入 Airwall 客户端二进制。仓根提到的 `SHA256:c29miUI3bz2FfOJ6lJvLSom/kCLGUSoFK0TChn+oZEo` 是 CI deploy key,**不是**签名密钥。

---

## ❓ FAQ

<details>
<summary><b>我的 PR 合了,为什么用户还没收到?</b></summary>

合入 main 只完成「入库 + rsync 到生产目录」。用户看到需要:

1. 后台运营在 AdminWeb 走「审核队列 → 批准 → 发布」
2. 生成 Ed25519 签名的新规则包版本
3. 你的 Mac 下次心跳(24h 内)拉到 manifest,发现有新版本
4. 客户端本地 verify 签名通过 → 应用规则

发布节奏和运营策略有关,不是自动化流水线。

</details>

<details>
<summary><b>什么规则会被判为 REVIEW?</b></summary>

- `DOMAIN-KEYWORD`(任何)
- `DOMAIN-SUFFIX` 的单标签后缀(如 `.com`)
- `DOMAIN-REGEX` 和 `IP-CIDR`(暂未 stable)
- 广域规则(超过 500 条的 pack 全部走 review)

REVIEW ≠ FAIL —— 只是**合并到 main 后,发布前必须有人工过一遍**。

</details>

<details>
<summary><b>如何本地跑一个自己的规则试试?</b></summary>

本仓的规则不能直接被 Airwall 客户端加载(信任边界)。想本地试验:

1. Fork Airwall 主仓
2. 用 dev-mode 后台生成一份包含你规则的签名包
3. 客户端 dev 环境信任 dev 公钥
4. 装 dev app 看效果

不建议 —— 直接在本仓提 PR 拿 CI 校验最快。

</details>

<details>
<summary><b>能删除已合入的规则吗?</b></summary>

可以,发 PR 删除对应 `.lsr` 或 `mappings.json` 条目。合入 main 后 CI 会 rsync 同步 —— **注意**:sync-to-prod workflow 明确**不加** `--delete` 参数,所以生产目录上的旧文件需要运营手动清理,防止后台上传的规则被误删。

</details>

---

## 🇺🇸 English

> English version coming soon. Contributions welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the current English-only reference.

---

<div align="center">

**License · 许可**:[MIT](LICENSE) · 除非文件另行声明,规则数据以相同许可协议接受

Made with ❤️ by [Airwall](https://github.com/XideaDev)

</div>
