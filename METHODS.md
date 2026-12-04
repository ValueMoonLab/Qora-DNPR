# 丁宁市赚率（DNPR）方法论 / The DNPR Methodology

本文件钉死 Qora-DNPR 的全部计算口径。每节先给中文，再给英文；表格为双语共用。
本库是**估值尺子**，不是选股器：只把「价格相对盈利能力贵不贵」量化，不做预测，
不给目标收益，也不替代基本面与周期判断。

This document pins down every calculation convention used by Qora-DNPR. Each
section gives Chinese first, then English; tables are shared bilingually. The
library is a **valuation ruler**, not a stock screener: it quantifies how
expensive price is relative to earning power. It does not forecast, does not
promise returns, and does not replace fundamental or cycle judgement.

## 方法论归属与版权 / Methodology Attribution & Copyright

**中文。** 「市赚率（PR）」估值方法及其核心公式（``PR = PE ÷ ROE``、
``PR = 100 × PB ÷ ROE²``）、折数买卖阈值、高估线思路，原创归属于公众号作者
**ericwarn丁宁**；本仓库不主张对该方法论本身的任何权利，本库是其思想的**独立开源实现**，
未复制其文章原文。建议读者关注原作者公众号以获取原始方法论；本仓库与原作者**
无隶属、授权或背书关系**（no affiliation, endorsement, or sponsorship）。
「丁宁市赚率 / DingNing」名称仅用于致敬与指代方法来源（nominative use），
如原作者提出异议，本仓库将立即更名。**MIT 许可证仅覆盖本仓库的代码与文档**
（Copyright (c) 2026 ValueMoon Lab），不覆盖、也不能授予任何第三方对方法论/思想本身的权利；
数学公式与思想不受版权保护，但署名归属仍明确给出。本仓库的自研部分（周期治理、失真旗标、
显式窗口、拒算买点、审计裁定框架）为 ValueMoon Lab 的独立工程扩展。

**English.** The "PR" (Price-earnings Ratio) methodology, its core formulas
(``PR = PE ÷ ROE`` and ``PR = 100 × PB ÷ ROE²``), the discount buy/sell thresholds,
and the high-estimate line concept are original to WeChat-blog author **ericwarn丁宁**.
This repository claims no rights over the methodology itself; it is an **independent
open-source implementation** of that idea and does not reproduce the original articles.
Readers are advised to follow the author's WeChat blog for the original methodology; this
repository has **no affiliation, endorsement, or sponsorship** with the original author.
The name "丁宁市赚率 / DingNing" is used only as a tribute and to identify the source of
the methodology (nominative use), and it will be renamed immediately if the original author
objects. The **MIT license covers only this repository's code and documentation**
(Copyright (c) 2026 ValueMoon Lab) and does not cover — nor can it grant — rights to any
third party's methodology or ideas; mathematical formulas and ideas are not protected by
copyright, but attribution is still given explicitly. The self-developed parts of this
repository (cyclical governance, distortion flags, explicit windows, buy-price refusal,
and the audit-adjudication framework) are independent work by ValueMoon Lab.

---

## 0. 符号、口径与适用边界 / Notation, Conventions, and Scope

**中文。** 记 ``PE`` 为市盈率（价格 ÷ 每股收益），``PB`` 为市净率（价格 ÷ 每股净资产），
``ROE`` 为净资产收益率。本库约定：

1. ``ROE`` 一律用**百分数数值**：``20`` 表示 20%，不是 ``0.20``。若数据源给的是小数，
   必须先 ×100，绝不在核心内静默换算。
2. ``PE``、``PB`` 是**无量纲倍数**；价格为本币（A 股人民币、港股港元），但 PR 本身
   无量纲，不因币种而变。
3. 所有浮点保留全精度；四舍五入只发生在展示层（CLI 用 4 位小数）。
4. 任何缺失或非有限数值（``NaN``/``±inf``，含 ``"nan"``/``"inf"``/``"1e999"``
   等字符串输入）一律 ``None``（展示为「—」），**绝不填零、绝不造数**。
5. 核心 ``dnpr.core`` 只做纯计算，仅依赖标准库；不读文件、不联网、不做 I/O。

**English.** Let ``PE`` be price-to-earnings, ``PB`` price-to-book, and ``ROE``
return on equity. Conventions: ROE is always a **percent number** (``20`` means
20%, not ``0.20``); PE and PB are **dimensionless multiples**; all floats keep
full precision and rounding happens only at display; any missing value is
``None`` (rendered as "—"); non-finite values (``NaN``/``±inf``, including
``"nan"``/``"inf"``/``"1e999"`` strings) are treated the same way, are **never**
zero-filled or fabricated; the core ``dnpr.core`` is pure (stdlib only, no file,
no network, no I/O).

---

## A. 两条公式与推论 / Two Formulas and Their Corollaries

### A.1 第一公式 / The First Formula

**中文。** 第一公式：

```
PR1 = PE ÷ ROE(%)
```

其中 ``ROE(%)`` 是百分数数值。含义：以「每 1% ROE 所对应的 PE 倍数」衡量贵贱。
例如 ``PE = 14``、``ROE = 20``，则 ``PR1 = 14 ÷ 20 = 0.70``。

**English.** The first formula is ``PR1 = PE ÷ ROE(%)`` where ``ROE(%)`` is a
percent number. It measures the PE multiple paid per 1% of ROE. Example:
``PE = 14`` and ``ROE = 20`` give ``PR1 = 14 / 20 = 0.70``.

### A.2 第二公式 / The Second Formula

**中文。** 第二公式：

```
PR2 = 100 × PB ÷ ROE(%)²
```

同样以百分数数值代入 ROE。例如 ``PB = 2.8``、``ROE = 20``，则
``PR2 = 100 × 2.8 ÷ 20² = 100 × 2.8 ÷ 400 = 0.70``。

**English.** The second formula is ``PR2 = 100 × PB ÷ ROE(%)²``, again with
ROE as a percent number. Example: ``PB = 2.8``, ``ROE = 20`` give
``PR2 = 100 × 2.8 / 20² = 0.70``.

### A.3 推导与恒等 / Derivation and Identity

**中文。** 由定义 ``PE = 价格 ÷ 每股收益``、``PB = 价格 ÷ 每股净资产``，可得
``PE = PB ÷ ROE(小数)``。把 ``ROE(小数) = ROE(%) ÷ 100`` 代入：

```
PE = PB ÷ (ROE(%)/100) = 100 × PB ÷ ROE(%)
PR1 = PE ÷ ROE(%) = (100 × PB ÷ ROE(%)) ÷ ROE(%) = 100 × PB ÷ ROE(%)² = PR2
```

因此，**当且仅当 PE 与 PB 同期、同源**时，两式恒等。若 PE 取 TTM、PB 取最新报告期，
或两者来自不同数据源，则会出现差异——这正是「两公式差异（%）」要暴露的东西。

**English.** From the definitions of PE and PB, ``PE = PB / ROE(decimal)``.
Substituting ``ROE(decimal) = ROE(%)/100`` yields
``PE = 100 × PB / ROE(%)``, and hence ``PR1 = 100 × PB / ROE(%)² = PR2``.
The two formulas are therefore identical **if and only if PE and PB are from the
same period and source**. Differing windows or sources create the gap that the
"difference (%)" field is meant to expose.

### A.4 推论：PR = 1 时的合理 PB / Corollary: Fair PB at PR = 1

**中文。** 令 ``PR2 = 1``，直接得 ``PB = ROE(%)² ÷ 100``。这是「PR=1 时合理 PB」的定义，
也是第二公式的一个直观锚点：

| ROE(%) | 8 | 10 | 12 | 15 | 20 | 25 |
|---|---|---|---|---|---|---|
| 合理 PB / Fair PB | 0.64 | 1.00 | 1.44 | 2.25 | 4.00 | 6.25 |

（即 ``8²/100=0.64``、``10²/100=1.00``、``12²/100=1.44``、``15²/100=2.25``、
``20²/100=4.00``、``25²/100=6.25``。）

**English.** Setting ``PR2 = 1`` gives ``PB = ROE(%)² / 100``. This is the
"fair PB at PR = 1" and also an intuitive anchor for the second formula. The
table above lists fair PB for ROE 8/10/12/15/20/25, i.e. 0.64/1.00/1.44/2.25/
4.00/6.25.

### A.5 直觉：为什么平方敏感 / Intuition: Why the Square Matters

**中文。** ``PR`` 的本质是「为每 1% 的 ROE 付多少倍 PE」；``PR = 1`` 就是「用 1 倍 PE
买 1% ROE」。第二公式对 ROE 是**平方反比**：ROE 越高，PR 下降得越快；ROE 一旦
回落，PR 会以平方速度放大。这正是周期股风险的数学根源（见 C1）——用景气高点的
高 ROE 去算，会把 PR 压到近乎 0，制造「极度便宜」的假象。

**English.** ``PR`` answers "how many turns of PE you pay per 1% of ROE"; ``PR = 1``
means "1× PE buys 1% ROE". The second formula is **inverse-quadratic** in ROE:
high ROE crushes PR, and any ROE mean-reversion inflates PR quadratically. That
is the mathematical root of the cyclical risk discussed in C1: using a boom-year
ROE makes PR approach zero and fakes "extremely cheap".

---

## B. 折数与高估线 / Discount Buckets and High-Estimate Lines

### B.1 五档折数区间 / Five Discount Buckets

**中文。** 以「治理 PR」（``governing_pr``，见 C 节）分档，边界**含等号**：

| 治理 PR 区间 / Governing PR range | 折数区间 / Bucket |
|---|---|
| ``0 < PR ≤ 0.40`` | 4折区 / 4-discount |
| ``0.40 < PR ≤ 0.50`` | 5折区 / 5-discount |
| ``0.50 < PR ≤ 0.60`` | 6折区 / 6-discount |
| ``0.60 < PR ≤ 0.80`` | 合理区 / Fair |
| ``PR > 0.80`` | 偏贵 / Expensive |
| ``PR ≤ 0`` 或 ``PR = None`` | 无档位 / Unbucketed（返回 ``None``） |

注意：非正 PR 不给档位，交由 ``PR_NONPOSITIVE`` 旗标处理；极小的正 PR（如 ``1e-12``）
仍落入 4折区，但会同时触发 ``PR_LT_010`` 失真警示。

**English.** Buckets use the governing PR (see section C); boundaries are
**inclusive**. ``0 < PR ≤ 0.40`` is 4-discount, ``(0.40, 0.50]`` 5-discount,
``(0.50, 0.60]`` 6-discount, ``(0.60, 0.80]`` fair, ``PR > 0.80`` expensive.
Non-positive or ``None`` PR is unbucketed (returns ``None``) and is handled by the
``PR_NONPOSITIVE`` flag. A tiny positive PR (e.g. ``1e-12``) still falls in
4-discount but also raises the ``PR_LT_010`` distortion warning.

### B.2 双市场高估线 / High-Estimate Lines for Two Markets

**中文。**

| 市场 / Market | 高估线 / High line | 说明 / Basis |
|---|---|---|
| A 股 / A-share | ``1.00`` | PR=1 理论价，未计股息税 |
| 港股（默认）/ HK default | ``0.72`` | ``1 − 28%``，港股通个人红筹 28% 股息税档的保守值 |
| 港股（备选）/ HK alt | ``0.80`` | ``1 − 20%``，20% 股息税档；常量可切换，默认不用 |

代码中对应 ``HIGH_LINE_A = 1.00``、``HIGH_LINE_HK = 0.72``、``HIGH_LINE_HK_ALT = 0.80``；
``high_line("HK")`` 返回 0.72。判定 ``governing_pr > line`` 为「高于高估线」，
否则（含等于）为「低于高估线」。

市场标签先经 ``normalize_market`` 归一化（``strip`` 后转大写）：``HK``/``H``/
``港股``/``HKEX`` → ``HK``；包含 ``A``/``CN``/``SH``/``SZ``/``A股`` 任一子串 →
``A``；无法识别的标签保持原样、按 A 股线（1.00）判定，并由 ``evaluate`` 挂
``MARKET_UNKNOWN`` 旗标。``StockInput.from_dict`` 与适配层 ``_fetch_stock``
共用同一套规则。

**English.** A-share line is ``1.00`` (PR=1, no dividend tax). The HK default is
``0.72 = 1 − 28%``, a conservative value for the 28% dividend-tax tier of
mainland individual investors via Stock Connect. ``0.80 = 1 − 20%`` is the
alternative 20% tier and is switchable via the constant but unused by default.
``high_line("HK")`` returns 0.72; ``governing_pr > line`` is "above the high
line", otherwise (including equality) "below". Market labels are normalized
through ``normalize_market`` (``strip`` then uppercase): ``HK``/``H``/``港股``/
``HKEX`` → ``HK``; any label containing one of ``A``/``CN``/``SH``/``SZ``/
``A股`` → ``A``; unrecognised labels are kept as-is, judged against the A-share
line (1.00), and flagged ``MARKET_UNKNOWN`` by ``evaluate``.
``StockInput.from_dict`` and the adapter's ``_fetch_stock`` share these rules.

### B.3 诚实声明：0.72 是保守近似，不是精确税后定价（审计 B3）/ Honest Caveat: 0.72 Is a Conservative Approximation (B3)

**中文。** 股息税**只作用于分红部分**，不作用于留存收益。理论上，税后高估线应随
分红率 ``payout`` 变化：

```
理论税后线 ≈ 1 − 税率 × payout
```

固定 ``0.72`` 等于假设「全部收益都按股息税征税」，因此是**保守近似**而非精确
税后定价；真实税后线通常高于 0.72（payout 越低越高）。适用主体是**港股通个人
投资者**；当渠道、持有期、红利税档未声明时，**不得**把 0.72 当成普适真理。
审计 B3 的实证：某券商H股 ``gpr = 0.7951``，在 0.72 与 0.80 两档之间结论翻转。

**English.** Dividend tax applies **only to the payout portion**, not to retained
earnings. The theoretical after-tax line should vary with payout:
``after-tax line ≈ 1 − tax rate × payout``. A fixed ``0.72`` assumes the entire
earnings stream is taxed as dividends, so it is a **conservative approximation,
not exact after-tax pricing**; the true line is usually higher when payout is
lower. It applies to **mainland individual investors via Stock Connect**; without
declared channel, holding period, and tax tier, 0.72 must **not** be treated as
universal truth. Audit B3: an anonymised brokerage H-share with ``gpr = 0.7951``
flips its verdict between the 0.72 and 0.80 lines.

---

## C. 周期股治理 / Cyclical-Sector Governance

### C.1 治理规则 / Governing Rules

**中文。** 当 ``cyclical = true``：

* **折数区间**与**高估线判定**用**第二公式**得到的治理 PR（``governing_pr = PR2``）；
* **「距 4 折还需跌」钉死用第一公式**（``need_fall_pct(PR1)``），与治理 PR 无关；
* 非周期标的的治理 PR 取第一公式（``governing_pr = PR1``）。

这一条是硬口径：``need_fall_pct`` 永远基于 PR1，即使周期股的定档用的是 PR2。

**English.** When ``cyclical = true``: the bucket and high-line verdict use the
governing PR from the **second formula** (``governing_pr = PR2``); the
"distance still to fall to 4-discount" is **pinned to the first formula**
(``need_fall_pct(PR1)``) and is independent of the governing PR. Non-cyclical
names use ``governing_pr = PR1``. This is a hard rule: ``need_fall_pct`` always
uses PR1 even when a cyclical name is bucketed by PR2.

### C.2 为什么周期股用第二公式 / Why Cyclicals Use the Second Formula

**中文。** 周期低谷时 EPS 趋零甚至为负，``PE`` 会失效（负值时无意义）或爆炸
（分母趋零），此时第一公式不可靠。``PB × 多年 ROE`` 不受单年 EPS 符号影响，相对
更稳，因此周期股用第二公式定档。但这只是「更稳」，不是「稳」——它把风险转移到了
ROE 窗口的选择上（见 C.3）。

**English.** At a cyclical trough EPS approaches zero or turns negative, so ``PE``
either becomes meaningless (negative) or explodes (denominator near zero); the
first formula breaks down. ``PB × multi-year ROE`` is insulated from the sign of a
single year's EPS and is comparatively more stable, so cyclicals are bucketed by
the second formula. But "more stable" is not "stable" — it shifts the risk onto
the choice of ROE window (see C.3).

### C.3 C1 风险：平方放大与窗口选择 / The C1 Risk: Quadratic Amplification and Window Choice

**中文。** C1 是本次审计**最严重**的一条。周期股若用**含超级景气年**的 5 年均值 ROE
定档，第二公式的平方会把它放大成「假便宜」。实证（某航运H股）：

* 5 年均值 ROE = ``44.58%``、当期 PB ≈ ``0.87`` ⇒ ``PR2 = 100 × 0.87 ÷ 44.58² ≈ 0.0438``；
* 改用最新年 ROE = ``11.36%`` ⇒ ``PR2 = 100 × 0.87 ÷ 11.36² ≈ 0.6746``；
* 两者相差 **15.4 倍**，档位从「4折区」跳到「合理区」，原本「4 折可买」的结论作废。

教训与对策：**ROE 窗口必须显式**（``roe`` 与 ``roe_years`` 都是输入）；**周期股应
并列多窗口**（如 5 年与 10 年，两窗口同档才可信）；**PR < 0.10 时拒绝输出买点价**
（见 D 节与 B25）。本库不替用户选窗口，只把窗口作为显式估计量。

**English.** C1 is the most severe audit finding. If a cyclical name is bucketed
with a 5-year average ROE that includes super-boom years, the square in the second
formula amplifies it into fake cheapness. Evidence (an anonymised shipping
H-share): 5-year mean ROE ``44.58%`` with current PB ``0.87`` gives
``PR2 ≈ 0.0438``; the latest-year ROE ``11.36%`` gives ``PR2 ≈ 0.6746`` — a
**15.4×** difference that moves the bucket from 4-discount to fair and voids the
"4-discount buy" conclusion. Countermeasures: make the ROE window **explicit**
(``roe`` and ``roe_years`` are inputs); for cyclicals, **report multiple windows
side by side** (5y and 10y; trust only when both agree); **refuse to emit a buy
price when PR < 0.10** (see D and B25). The library does not pick a window for the
user; it treats the window as an explicit estimator.

### C.4 周期标签交人工，库不自动判定（审计 B15）/ Cyclical Labels Are Manual, Never Auto-Detected (B15)

**中文。** 是否周期由**行业属性 + 人工复核**决定，本库**只接受显式的 ``cyclical``
输入**，不做自动白名单或量化门槛。审计 B15 证明自动重标会同时产生假阴与假阳：

* 假阴：某地产H股 ``σ = 3.37 < 6`` 被判「非周期」，但 2021–2025 房地产是全行业级周期；
* 假阴：某白酒A股 ``σ = 10.28``、峰谷比 ``20.24``，两条量化门槛全过，却因「不在白名单」被判非周期；
* 假阳：某化工A股「峰谷比 5.62」看似周期，实为 10 年单调成长。

因此标签必须由人给出，库只负责按标签选公式。

**English.** Cyclicality is decided by **industry nature plus human review**; the
library **only accepts an explicit ``cyclical`` input** and performs no automatic
whitelist or quantitative test. Audit B15 shows auto-relabelling produces both
false negatives and false positives: an anonymised property H-share with
``σ = 3.37 < 6`` was labelled non-cyclical despite a sector-wide 2021–2025 cycle;
an anonymised liquor A-share with ``σ = 10.28`` and peak/trough ``20.24`` passed
both thresholds yet was labelled non-cyclical for not being whitelisted; an
anonymised chemical A-share with a "5.62 peak/trough" was actually a 10-year
monotonic grower. The label must come from a human; the library only chooses the
formula from that label.

---

## D. 旗标与拒算规则 / Flags and Refusal Rules

**中文。** 每只标的评估后可能带零到多个旗标（保持固定顺序），并严格按下列规则处理：

| 旗标 / Flag | 触发条件 / Trigger | 行为 / Behaviour |
|---|---|---|
| ``ROE_DISTORTION`` | ``ROE > 50`` 或 ``ROE < 5``（**严格不等号**） | 提示 ROE 失真；仍照常计算 |
| ``MISSING_INPUT`` | ``PE``/``PB``/``ROE`` 任一缺失 | 列 ``missing_inputs``；**各公式按自身输入能算就算**（缺 PE 的周期股仍给第二公式治理值） |
| ``MARKET_UNKNOWN`` | ``market`` 经归一化后既不是 ``A`` 也不是 ``HK`` | 仍按 A 股高估线判定，但提示市场标签不可识别 |
| ``ROE_YEARS_LT5`` | ``roe_years < 5`` | 均值定档不可靠，提示 |
| ``PR_NONPOSITIVE`` | ``governing_pr ≤ 0`` | **不给档位**（``zone = None``） |
| ``PR_LT_010`` | ``0 < governing_pr < 0.10`` | 失真警示，且**拒绝输出买点价/目标价**（B25） |

要点：

1. 「缺一 → 不可算」只影响**对应公式**，不影响另一条。例如缺 ``PE`` 但 ``PB``、``ROE``
   齐全的周期股，``PR1 = None``，但 ``PR2`` 仍可算并作为治理 PR。
2. ``governing_pr < 0.10`` 时，``buy_price_4zhe`` 与 ``target_price_pr1`` 一律返回 ``None``；
   ``target_price_pr1`` 按治理 PR 推算 ``price / governing_pr``——非周期股即
   PR1=1 目标价，周期股则为 PR2=1 目标价；函数名沿用历史命名，行为不改。
   0.10 恰为允许边界。原因是失真 PR 会把「4 折买点价」推到现价的数倍，形成反向指引（B25）。
3. 缺失或非有限数值（``NaN``/``±inf``）一律 ``None``/「—」，核心与分析层都不填充。
   ``computable`` 仅表示治理 PR 是否可得。
4. ``market`` 的归一化与未知市场旗标见 B.2：未知市场按 A 股线判定并挂
   ``MARKET_UNKNOWN``，不导致崩溃或静默误判为 A 股正常值。

**English.** Each evaluation may carry zero or more flags in a fixed order:
``ROE_DISTORTION`` (strict ``ROE > 50`` or ``ROE < 5``; still computed),
``MISSING_INPUT`` (any of PE/PB/ROE missing; each formula is computed whenever its
own inputs exist — a cyclical missing PE still gets a PR2 governing value),
``MARKET_UNKNOWN`` (market label normalizes to neither A nor HK; judged against
the A-share high line while the flag warns the label is unrecognisable),
``ROE_YEARS_LT5`` (``roe_years < 5``; multi-year bucketing unreliable),
``PR_NONPOSITIVE`` (``governing_pr ≤ 0``; no bucket), and ``PR_LT_010``
(``0 < governing_pr < 0.10``; distortion warning and **no buy/target price**,
B25). ``target_price_pr1`` computes ``price / governing_pr`` — PR1=1 for
non-cyclicals and PR2=1 for cyclicals; the name is kept for historical reasons
and the behaviour is pinned. Missing or non-finite values (``NaN``/``±inf``) mean
``None`` / "—" everywhere; ``computable`` only says whether a governing PR exists.

---

## E. 审计裁定精华（内部编号 B1–B25、C1–C3）/ Audit Adjudication Highlights (internal IDs B1–B25, C1–C3)

**中文。** 下列编号是**内部对抗审计编号**，不是公开标准。全盘统计：共 **25 条
B 系列挑战**，裁定为**接受 23 条、部分接受 1 条（B10）、驳回 1 条（B17）**。
裁定原则只有一句：**只认能用数字复现的结论**；不能复现的，驳回并给证据。
主体一律匿名化（如「某航运H股」），数字证据保留。

**English.** The following IDs are **internal adversarial-audit identifiers**,
not a public standard. Tally: **25 B-series challenges** were adjudicated as
**23 accepted, 1 partially accepted (B10), 1 rejected (B17)**. The single
adjudication principle: **accept only conclusions reproducible with numbers**;
anything not reproducible is rejected with evidence. Entities are anonymised
(e.g. "an anonymised shipping H-share"); numeric evidence is retained.

| 编号 / ID | 裁定（匿名化转述）/ Decision (anonymised) | 教训 → 本库实现/规避 / Lesson → Implementation |
|---|---|---|
| B1 | 定档 ROE 窗口（近 5 年均值）**不是原始公式口径**，是本工具增设的估计量。 | 窗口显式化为 ``roe`` + ``roe_years`` 输入，文档声明为估计量；不预置窗口。 |
| B2 | 第二公式用**当期 PB × 多年均值 ROE²**，分子分母不同期；周期股上双重放大（某航运H股 0.87×44.58²=0.0438，同期 11.36%→0.6746，15.4×）。 | 周期股并列多窗口；PR<0.10 拒算买点；文档强调同期化。 |
| B3 | 港股 0.72 线缺适用前提；某券商H股 ``gpr=0.7951`` 在 0.72/0.80 间**结论翻转**。 | 文档写明适用主体/渠道/持有期；``HIGH_LINE_HK_ALT=0.80`` 可切换。 |
| B4 | 年化② 把景气 5 年均值 ROE 当**永续复利**（某航运H股 +16.68pp）。 | 核心**不做分红/年化**，不产生该字段，从源头规避。 |
| B5 | 5y→10y 窗口使 **16/32 只**档位翻转。 | 窗口交由调用者；建议并列两窗口、两窗口同档才可信；本库可分别算两遍。 |
| B6 | 同日「股息率」与「dps÷现价」11 只对不上，港股最高差 **7.8 倍**（某航运H股 6.67% vs 0.86%）。 | 核心与适配层均不接收/不映射分红字段（分红口径问题从源头规避）；如需分红数据须由调用方自行获取并保证唯一来源。 |
| B7 | 五年测试内并存**三套互不相容分红口径**（div_yield_em / payout_pct / dps_ttm）。 | 本库核心不做分红；任何年化测算须**唯一分红源**并注明。 |
| B8 | ``payout>100%`` 或机器脏值（如 ``1.7e9``）须按异常处理。 | 核心与适配层均不接收/不映射分红字段（``payout`` 类脏值不会进入核心）；如需分红数据须由调用方自行获取并保证唯一来源。 |
| B9 | 「净利峰谷比」在小基数上虚高（最大 8000 倍），本质是成长倍数而非周期判据。 | 库**不自动判周期**，该判据不进入核心。 |
| B10 | **部分接受**：A/H 两套 H 股 PE 混币，「谁更便宜」可翻转（某保险A/H股：H 便宜 15% vs A 便宜 9.7%）；但池内同源 PE 有效。 | 库不内置跨市场比较；文档要求先对齐币种与报告期；混币值不得用于便宜度判定。 |
| B11 | 「距4折还需跌」口径争议（治理 PR vs 第一公式）。 | **钉死第一公式** ``need_fall_pct(PR1)``；测试锁定（周期股也走 PR1）。 |
| B12 | 「自校验区」是自证循环，``复算−输入`` 恒为 0，发现不了错误。 | 测试用**手算期望表 + 恒等式双路**，期望值不调用被测函数生成。 |
| B13 | ``PR=1`` 理论价 ≠ 港股 0.72 高估线减仓价，差 **38.9% = 1/0.72−1**。 | 两概念分开命名：``target_price_pr1`` 按治理 PR 推算 PR=1 目标价（历史命名：非周期=PR1=1，周期股=PR2=1），高估线另判；文档明示。 |
| B14 | 可买清单同一行自相矛盾（标「目标价不可用」仍显示目标价与年化）。 | PR<0.10 时 ``buy_price_4zhe``/``target_price_pr1`` 直接返回 ``None``，下游无价可显。 |
| B15 | 周期自动重标有**假阴/假阳**（某地产H股 σ=3.37；某白酒A股 σ=10.28、峰谷比20.24 却不在白名单；某化工A股峰谷比5.62 实为10年单调成长）。 | ``cyclical`` **只接受显式输入**，库不做任何自动判定。 |
| B16 | 「可比性判定」与说明页口径不符，口径外多出未定义类别；某能源H股 ratio=0.92 被误标边界。 | 库不做历史分位/可比性判定，只输出 PR 与旗标。 |
| B17 | **驳回**：称港股两端不同币种须再折汇率。证据：池内 PB 已是港元口径（中位比值 0.926 vs 0.847），再折属**二次折算**。 | PR 无量纲；库不做汇率折算，跨市场须先对齐币种。 |
| B18 | 审计页「PB」与「价÷每股净资产」是**同一代数式**，不是两路互验。 | 测试用手算表独立验证，不用同式互证。 |
| B19 | 96 行「不一致」多为**口径差**（TTM vs 年报、币种），非数据错误。 | 口径交数据层；核心只认百分数 ROE；缺失/``None`` 显式。 |
| B20 | 「两公式差异」取绝对值**丢符号**，看不出 PR1、PR2 谁大。 | ``diff_pct`` **保留符号**（如 ``diff_pct(0.5,0.4) = −20``）；测试锁定。 |
| B21 | 说明页「距4折」说明文字为空。 | 本文件（METHODS）明写口径，不依赖空说明。 |
| B22 | 「10年均值」实际可能只有 **4~9 年**（某标的仅 4 年却用于定档）。 | ``roe_years`` 显式输入；<5 年打 ``ROE_YEARS_LT5``。 |
| B23 | AH 页「PR比 = PE比」是**恒等式**，不可能失败，却被当成验证。 | 测试用手算表，不拿恒等式当验证结论。 |
| B24 | AH 页单位标注错误：给无量纲的 PE 标了货币单位。 | 文档明示 PE/PB **无量纲**，价格才是本币。 |
| B25 | 失真 PR 推出的买点价可达现价的 **9.1 倍**（某航运H股 142.7→1303.20），反向指引。 | ``governing_pr < 0.10`` 时**拒算买点价/目标价**（返回 ``None``）；测试锁定 0.10 边界。 |
| C1 | **最严重**：周期股用含超级景气的 5 年均值 ROE 定档，平方放大 → 某航运H股 PR2 ``0.0438→0.6746``（15.4×），「4折可买」作废。 | 窗口显式、周期并列多窗口、PR<0.10 拒算买点（详见 C.3）。 |
| C2 | 港股 0.72 线与「PR=1 目标价」自相矛盾；H 股混币使 A/H 翻转（某券商H股三窗口 ``0.7951/0.8301/0.6119`` 横跨 0.72 线）。 | 高估线与 PR=1 目标价**分开命名**；不做混币跨市场比较。 |
| C3 | 五年关闭测试有三套分红口径 + 用景气 ROE 做永续复利，四项不可复核；某航运H股 dy 6.67% vs dps÷现价 0.86%（7.8×）。 | 核心**不做分红/年化/五年关闭测试**；核心与适配层均不接收/不映射分红字段（分红口径问题从源头规避）；如需分红数据须由调用方自行获取并保证唯一来源。 |

---

## F. 局限与不做的事 / Limitations and Non-Goals

**中文。**

1. **本库是估值尺子，不是选股器。** 不预测股价，不给年化收益，不判断买卖时点。
2. **不做五年关闭测试。** C3 已证明其分红口径不可复核（除非约定唯一分红源）；本库核心
   不实现任何年化/分红/摊薄成本计算。
3. **ROE 口径由数据层负责。** TTM 还是年报、加权还是摊薄、期末还是平均净资产，都是
   数据层的事；核心只认「百分数数值」这一个契约。适配层在注释中标注字段来源与口径。
4. **无网络验证能力。** 本库不自带行情，不保证任何外部数据；``dnpr.adapters`` 是可选
   适配层，默认不启用。合成示例（``examples/synthetic_pool.json``）**全部是合成数据**，
   非真实标的。
5. **周期标签交人工。** 库不自动识别周期，只接受显式 ``cyclical``（B15）。
6. **跨市场比较需自行对齐。** 本库不内置汇率折算或 A/H 便宜度判定（B10/B17）；PR 本身
   无量纲，但任何跨市场比较都必须先统一币种与报告期。

**English.**

1. **A valuation ruler, not a screener.** No price forecasts, no annualised
   returns, no timing calls.
2. **No five-year closure test.** C3 showed its dividend conventions are not
   reviewable without a single declared dividend source; the core implements no
   annualisation, dividend, or diluted-cost maths.
3. **ROE convention belongs to the data layer.** TTM vs annual, weighted vs
   diluted, period-end vs average equity are all data-layer concerns; the core
   recognises only a percent number. The adapter annotates each field's source and
   convention.
4. **No network validation.** The library ships no market data; ``dnpr.adapters``
   is optional and off by default. The synthetic example pool is **entirely
   synthetic**, not real securities.
5. **Cyclical labels are manual.** No auto-detection; only an explicit
   ``cyclical`` input (B15).
6. **Cross-market comparison is on you.** No FX conversion or A/H cheapness
   verdict is built in (B10/B17); PR is dimensionless, but any cross-market
   comparison must first align currency and reporting period.

---

## 验证 / Verification

**中文。** 本库用两类独立验证锁住口径：（1）**手算期望表**——10 只合成标的的
``pr1/pr2/zone/verdict/flags`` 全部手工计算后硬编码在测试中，不由被测函数生成；
（2）**恒等式验证**——在 PE 与 PB 同期同源时 ``PR1 ≡ PR2``，用固定随机种子批量校验。
运行：``python3 -m pytest tests/ -q``。

**English.** Two independent checks pin the conventions: (1) a **hand-computed
expectation table** — all ``pr1/pr2/zone/verdict/flags`` for the 10 synthetic names
are computed by hand and hard-coded in the tests, never generated by the code under
test; (2) **identity checks** — ``PR1 ≡ PR2`` whenever PE and PB share period and
source, verified over fixed-seed random batches. Run: ``python3 -m pytest tests/ -q``.

---

## 免责声明 / Disclaimer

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
