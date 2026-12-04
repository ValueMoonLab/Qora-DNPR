# Qora-DNPR · 丁宁市赚率 / DingNing Price-earnings Ratio

**中文。** Qora-DNPR 是一个**纯计算**的估值工具库：两条公式、五档折数、双市场
高估线、周期股治理、失真旗标——**零数据依赖**的估值尺子。核心只用 Python 标准库，
不联网、不读行情、不造数。

**English.** Qora-DNPR is a **pure-computation** valuation library: two formulas,
five discount buckets, two-market high-estimate lines, cyclical-sector governance,
and distortion flags — a **zero-data-dependency** valuation ruler. The core uses
only the Python standard library: no network, no market feed, no fabricated data.

> 本仓库是估值口径工具，不是投资建议，也不预测收益。
> This is a valuation-convention tool, not investment advice, and it does not forecast returns.

---

## 快速开始 / Quick Start

**中文。**

```bash
pip install -r requirements.txt          # 核心零依赖；该文件仅含注释与可选依赖说明
python3 -m dnpr examples/synthetic_pool.json   # 直接跑合成示例池
```

核心零第三方依赖，装好 Python 3.9+ 即可运行。``akshare`` 是**可选**数据适配层，
不装不影响核心：

```bash
pip install "dnpr[akshare]"   # 或 pip install akshare
```

**English.**

```bash
pip install -r requirements.txt          # core has zero third-party deps (comments only)
python3 -m dnpr examples/synthetic_pool.json   # run the synthetic example pool
```

The core needs only Python 3.9+. ``akshare`` is an **optional** data adapter and is
not required for the core: ``pip install "dnpr[akshare]"`` (or ``pip install akshare``).

---

## 30 行 Python 用法 / A 30-line Python Example

**中文。** ``StockInput`` → ``evaluate`` → 读结果；全部使用合成值。

**English.** ``StockInput`` → ``evaluate`` → read results; all values are synthetic.

```python
from dnpr import StockInput, evaluate

# 非周期：治理 PR 用第一公式
stock = StockInput(
    code="SYN001", name="合成示例", market="A",
    pe=14.0, pb=2.8, roe=20.0, roe_years=10,
    cyclical=False, price=28.0,
)
r = evaluate(stock)
print("PR1 =", r.pr1)             # 14 / 20 = 0.70
print("PR2 =", r.pr2)             # 100 * 2.8 / 20^2 = 0.70
print("治理PR =", r.governing_pr)  # 0.70（第一公式）
print("折数 =", r.zone)            # 合理区
print("高估线 =", r.high_line)     # 1.00（A 股）
print("旗标 =", r.flags)           # []

# 周期：治理 PR 用第二公式；"距4折"仍用第一公式
cyc = StockInput(
    code="SYN002", name="合成周期示例", market="A",
    pe=10.0, pb=1.6, roe=20.0, roe_years=8,
    cyclical=True, price=8.0,
)
rc = evaluate(cyc)
print("周期治理PR =", rc.governing_pr, rc.zone)  # 0.40 -> 4折区
print("距4折还需跌％ =", rc.need_fall_pct)        # 按 PR1=0.5 得 20.0
```
---

## Agent 集成 / Agent Integration

**中文。** Agent 可以不经安装直接以 CLI/JSON 调用本库；从仓库根目录运行时把
``PYTHONPATH`` 指向仓库即可（下例 ``.`` 可换成仓库绝对路径）：

```bash
PYTHONPATH=. python3 -m dnpr examples/synthetic_pool.json --json
```

池模式 JSON 契约：``meta`` 透传原 ``_meta``，``results`` 每项为 ``PRResult``
全字段加 ``code``/``name``/``market``/``cyclical``/``price`` 输入回显与
``buy_price_4zhe``/``target_price_pr1`` 买点/目标价，``None`` 保持 ``null``；
synthetic 警告走 stderr，stdout 为纯 JSON：

```json
{
  "meta": {"synthetic": true, "note": "全部为合成数据，仅演示口径，非真实标的"},
  "results": [
    {
      "pr1": 0.7,
      "pr2": 0.7,
      "governing_pr": 0.7,
      "basis": "第一公式",
      "zone": "合理区",
      "high_line": 1.0,
      "verdict": "低于高估线",
      "need_fall_pct": 42.85714285714285,
      "fair_pb": 4.0,
      "diff_pct": 0.0,
      "flags": [],
      "missing_inputs": [],
      "computable": true,
      "code": "SYN001",
      "name": "合成消费A",
      "market": "A",
      "cyclical": false,
      "price": 28.0,
      "buy_price_4zhe": 16.0,
      "target_price_pr1": 40.0
    }
  ]
}
```

单只即时评估子命令 ``eval``（缺省参数为 ``null``，走缺失口径；不读池文件）：

```bash
python3 -m dnpr eval --pe 12 --pb 1.5 --roe 15 --market A --json
python3 -m dnpr eval --pe 12 --pb 1.5 --roe 15 --market A
```

池模式 ``--sort pr`` 按 ``governing_pr`` 升序排序，``null`` 排最后；缺省排序保持输入顺序：

```bash
python3 -m dnpr examples/synthetic_pool.json --sort pr --json
```

该排序只是**口径计算排序，不是推荐清单**；Agent 呈现结果时必须连同 ``flags`` 与
``missing_inputs`` 一起展示，并附本库「不构成投资建议」的免责声明。

**English.** Agents can call this library directly over CLI/JSON without installing it.
From the repo root, point ``PYTHONPATH`` at the repo (``.`` below can be an absolute path):

```bash
PYTHONPATH=. python3 -m dnpr examples/synthetic_pool.json --json
```

Pool-mode JSON contract: ``meta`` passes through the original ``_meta``; each ``results``
entry carries every ``PRResult`` field plus the echoed inputs ``code``/``name``/``market``/
``cyclical``/``price`` and the derived ``buy_price_4zhe``/``target_price_pr1``, with
``None`` kept as ``null``. A synthetic warning goes to stderr, keeping stdout pure JSON:

```json
{
  "meta": {"synthetic": true, "note": "全部为合成数据，仅演示口径，非真实标的"},
  "results": [
    {
      "pr1": 0.7,
      "pr2": 0.7,
      "governing_pr": 0.7,
      "basis": "第一公式",
      "zone": "合理区",
      "high_line": 1.0,
      "verdict": "低于高估线",
      "need_fall_pct": 42.85714285714285,
      "fair_pb": 4.0,
      "diff_pct": 0.0,
      "flags": [],
      "missing_inputs": [],
      "computable": true,
      "code": "SYN001",
      "name": "合成消费A",
      "market": "A",
      "cyclical": false,
      "price": 28.0,
      "buy_price_4zhe": 16.0,
      "target_price_pr1": 40.0
    }
  ]
}
```

Single-stock immediate evaluation with ``eval`` (omitted options become ``null`` and follow
the missing-input path; no pool file is read):

```bash
python3 -m dnpr eval --pe 12 --pb 1.5 --roe 15 --market A --json
python3 -m dnpr eval --pe 12 --pb 1.5 --roe 15 --market A
```

Pool-mode ``--sort pr`` sorts by ``governing_pr`` ascending with ``null`` last; the default
keeps input order:

```bash
python3 -m dnpr examples/synthetic_pool.json --sort pr --json
```

This ordering is a convention-computation ordering only — **not a recommendation list**.
Present ``flags`` and ``missing_inputs`` alongside any result, and keep the "not investment
advice" disclaimer attached.


---

## 口径速览 / Convention Cheat Sheet

| 项目 / Item | 口径 / Convention |
|---|---|
| 第一公式 / Formula 1 | ``PR1 = PE ÷ ROE(%)`` |
| 第二公式 / Formula 2 | ``PR2 = 100 × PB ÷ ROE(%)²`` |
| 折数 / Buckets | ``≤0.40`` 4折 · ``(0.40,0.50]`` 5折 · ``(0.50,0.60]`` 6折 · ``(0.60,0.80]`` 合理 · ``>0.80`` 偏贵 |
| 高估线 / High line | A 股 ``1.00``；港股默认 ``0.72``（备选 ``0.80``） |
| 周期治理 / Cyclical | ``cyclical=True`` 时用 PR2 定档；「距4折」钉死 PR1 |
| ROE 失真 / Distortion | ``ROE>50`` 或 ``ROE<5`` → ``ROE_DISTORTION`` |
| 缺失 / Missing | 任一 PE/PB/ROE 缺失 → ``MISSING_INPUT``；缺失即 ``None``/「—」 |
| 非有限 / Non-finite | ``NaN``/``±inf``（含 ``"nan"``/``"inf"``/``"1e999"``）等同缺失 → ``None``/「—」 |
| 市场归一化 / Market | ``HK``/``H``/``港股``/``HKEX``→``HK``；含 ``A``/``CN``/``SH``/``SZ``/``A股``→``A``；未知→A 线 + ``MARKET_UNKNOWN`` |
| 年数不足 / Short history | ``roe_years<5`` → ``ROE_YEARS_LT5`` |
| 拒算买点 / No buy price | ``0 < 治理PR < 0.10`` → ``PR_LT_010``，拒出买点/目标价 |

详细推导、审计裁定与局限见 **[METHODS.md](METHODS.md)**。
Full derivation, audit adjudications, and limitations: see **[METHODS.md](METHODS.md)**.

---

## 方法论归属与版权 / Methodology Attribution & Copyright

**中文。**

- 「市赚率（PR）」估值方法及其核心公式（``PR = PE ÷ ROE``、``PR = 100 × PB ÷ ROE²``）、
  折数买卖阈值、高估线思路，原创归属于公众号作者 **ericwarn丁宁**；本仓库不主张对
  该方法论本身的任何权利。本库是其思想的**独立开源实现**，未复制其文章原文。
- 建议读者关注原作者公众号以获取原始方法论；本仓库与原作者**无隶属、授权或背书关系**
  （no affiliation, endorsement, or sponsorship）。
- 「丁宁市赚率 / DingNing」名称仅用于致敬与指代方法来源（nominative use）；
  如原作者提出异议，本仓库将立即更名。
- **MIT 许可证仅覆盖本仓库的代码与文档**（Copyright (c) 2026 ValueMoon Lab），
  不覆盖、也不能授予任何第三方对方法论/思想本身的权利；数学公式与思想本身不受版权保护，
  但署名归属仍明确给出。
- 本仓库的自研部分（周期治理、失真旗标、显式窗口、拒算买点、审计裁定框架）为
  ValueMoon Lab 的独立工程扩展。

**English.**

- The "PR" (Price-earnings Ratio) methodology, its core formulas
  (``PR = PE ÷ ROE`` and ``PR = 100 × PB ÷ ROE²``), the discount buy/sell thresholds,
  and the high-estimate line concept are original to WeChat-blog author **ericwarn丁宁**.
  This repository claims no rights over the methodology itself; it is an **independent
  open-source implementation** of that idea and does not reproduce the original articles.
- Readers are advised to follow the author's WeChat blog for the original methodology.
  This repository has **no affiliation, endorsement, or sponsorship** with the original author.
- The name "丁宁市赚率 / DingNing" is used only as a tribute and to identify the source of
  the methodology (nominative use); it will be renamed immediately if the original author objects.
- The **MIT license covers only this repository's code and documentation**
  (Copyright (c) 2026 ValueMoon Lab) and does not cover — nor can it grant — rights to any
  third party's methodology or ideas. Mathematical formulas and ideas are not protected by
  copyright, but attribution is still given explicitly.
- The self-developed parts of this repository (cyclical governance, distortion flags,
  explicit windows, buy-price refusal, and the audit-adjudication framework) are independent
  work by ValueMoon Lab.

---

## 重要声明与免责声明 / Important Notices & Disclaimer

**风险提示 / Risk Warning**

**中文。**

- 证券投资有本金损失风险，极端情况下可能损失全部本金。
- 估值工具输出（含买点、目标价、折数区间）不是收益承诺，也不是价格预测。
- **市场有风险，投资需谨慎。** 投资决策须独立判断，并自行承担后果。

**English.**

- Investing in securities carries the risk of losing some or all of your principal.
- Valuation tool outputs (including buy prices, target prices, and discount ranges) are
  not promises of returns or price predictions.
- **Markets involve risk; invest with caution. You may lose some or all of your principal.**
  Investment decisions must be made independently, and users bear the consequences of
  their own decisions.

**中文。**

1. 本库仅供研究与教育用途，不构成投资、法律、税务建议；不推荐任何证券。
2. 本库按「现状」（AS IS）提供，无任何明示或暗示担保（包括适销性、特定用途适用性、
   准确性与数据完整性）；作者与贡献者对任何直接或间接损失不承担责任
   （与 MIT LICENSE 免责条款一致呼应）。
3. 计算结果完全依赖调用方输入数据的质量与口径；数据错误会直接导致结论错误
   （garbage in, garbage out）。
4. 估值口径是启发式近似而非精确定价（尤其 ``0.72`` 高估线、多年 ROE 均值），
   历史规律不保证未来；投资决策及其后果由使用者自行承担。
5. 示例全部为合成数据；可选 ``akshare`` 适配层的数据来自第三方，其准确性、可用性与
   许可条款由第三方负责，使用者须自行遵守数据源条款。
6. 本库不是投资顾问服务，不是数据供应商，不代客理财，不提供任何持牌金融服务；
   不对公众提供证券投资建议。使用者若将本库输出用于对外咨询、资产管理等受监管活动，
   须自行取得相应资质，并独立承担合规责任。
7. 本库按开源软件发布，未针对任何司法辖区的证券法规或数据法规作合规审查；使用者须
   自行确认所在辖区（含数据抓取、跨境传输、投资咨询牌照等）法律法规允许其使用方式；
   作者不对任何辖区作合规性陈述。
8. 核心库纯本地计算，不联网、不收集也不上传任何用户数据；可选 ``akshare`` 适配层会
   访问第三方数据接口，其隐私政策与使用条款由第三方负责，使用者应自行评估。

技术口径提示：

- **示例为合成数据**：``examples/synthetic_pool.json`` 全部是合成标的，非真实公司。
- **不构成投资建议**：本库只做口径计算，不预测、不推荐。
- **ROE 窗口是估计量**：定档用的多年 ROE 均值是本库显式输入，不是原始公式规定（审计 B1）。
- **PR<0.10 拒算买点**：失真治理 PR 不输出买点价/目标价（审计 B25）。
- **周期标签交人工**：库不自动识别周期（审计 B15）。

**English.**

1. For research and educational use only; this does not constitute investment, legal, or
   tax advice, and no securities are recommended.
2. Provided "AS IS" with no warranties, express or implied (including merchantability,
   fitness for a particular purpose, accuracy, and data completeness); authors and
   contributors are not liable for any direct or indirect losses (consistent with the
   MIT LICENSE disclaimer).
3. Results depend entirely on the quality and conventions of caller-supplied inputs;
   bad data leads directly to bad conclusions (garbage in, garbage out).
4. The valuation conventions are heuristic approximations, not precise pricing (especially
   the ``0.72`` high line and multi-year ROE mean); past patterns do not guarantee the
   future, and investment decisions and their consequences are the user's own.
5. All examples are synthetic; data from the optional ``akshare`` adapter comes from third
   parties, whose accuracy, availability, and licensing terms are their responsibility —
   users must comply with the data source's terms.
6. This library is not an investment advisory service, is not a data vendor, performs no
   discretionary management of client assets, and provides no licensed financial services;
   it does not offer securities investment advice to the public. Users who apply its outputs
   to regulated activities such as external advisory or asset management must obtain the
   required qualifications themselves and bear sole compliance responsibility.
7. This library is published as open-source software and has not been reviewed for compliance
   with the securities or data regulations of any jurisdiction; users must confirm for
   themselves that their use is permitted by the laws and regulations of their own
   jurisdiction (including data scraping, cross-border transfer, and investment-advisory
   licensing). The author makes no representation of compliance for any jurisdiction.
8. The core library computes entirely locally: it does not access the network and does not
   collect or upload any user data. The optional ``akshare`` adapter accesses third-party
   data interfaces; the privacy policies and terms of those third parties are the third
   parties' responsibility, and users must evaluate them themselves.

Technical notices:

- **Synthetic data**: everything in ``examples/synthetic_pool.json`` is synthetic, not real companies.
- **Not investment advice**: the library only computes conventions; it does not forecast or recommend.
- **ROE window is an estimator**: the multi-year ROE mean is an explicit input, not part of the original formula (audit B1).
- **No buy price when PR<0.10**: distorted governing PR yields no buy/target price (audit B25).
- **Cyclical labels are manual**: no auto-detection (audit B15).

---

## 测试 / Tests

```bash
python3 -m pytest tests/ -q
```

测试覆盖：公式与恒等关系、0.40/0.50/0.60/0.80 与 1.00/0.72 双边界、周期治理、
六类旗标、手算期望表、CLI 子进程，以及可选适配层的纯映射与导入隔离。

Tests cover formulas and identities, both sides of the 0.40/0.50/0.60/0.80 and
1.00/0.72 boundaries, cyclical governance, all six flags, the hand-computed
expectation table, CLI subprocess behaviour, and the optional adapter's pure
mapping plus import isolation.

---

## 许可证 / License

MIT © 2026 ValueMoon Lab. See [LICENSE](LICENSE).
