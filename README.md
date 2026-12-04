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
| 年数不足 / Short history | ``roe_years<5`` → ``ROE_YEARS_LT5`` |
| 拒算买点 / No buy price | ``0 < 治理PR < 0.10`` → ``PR_LT_010``，拒出买点/目标价 |

详细推导、审计裁定与局限见 **[METHODS.md](METHODS.md)**。
Full derivation, audit adjudications, and limitations: see **[METHODS.md](METHODS.md)**.

---

## 重要声明 / Important Disclaimers

**中文。**

- **示例为合成数据**：``examples/synthetic_pool.json`` 全部是合成标的，非真实公司。
- **不构成投资建议**：本库只做口径计算，不预测、不推荐。
- **ROE 窗口是估计量**：定档用的多年 ROE 均值是本库显式输入，不是原始公式规定（审计 B1）。
- **PR<0.10 拒算买点**：失真治理 PR 不输出买点价/目标价（审计 B25）。
- **周期标签交人工**：库不自动识别周期（审计 B15）。

**English.**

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
五类旗标、手算期望表、CLI 子进程，以及可选适配层的纯映射与导入隔离。

Tests cover formulas and identities, both sides of the 0.40/0.50/0.60/0.80 and
1.00/0.72 boundaries, cyclical governance, all five flags, the hand-computed
expectation table, CLI subprocess behaviour, and the optional adapter's pure
mapping plus import isolation.

---

## 许可证 / License

MIT © 2026 ValueMoon Lab. See [LICENSE](LICENSE).
