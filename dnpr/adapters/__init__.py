"""可选的第三方数据适配层（当前仅 akshare）。

本包在设计上**不强制任何第三方依赖**：``import dnpr`` 与 ``import dnpr.core``
都不会导入本包，更不会导入 akshare。纯映射函数 :func:`parse_indicator_row`
可在无 akshare 的环境直接使用；网络取数入口 ``fetch_stock`` 只有在显式
``from dnpr.adapters.akshare_adapter import fetch_stock`` 时才要求 akshare
存在，缺失时抛出带安装提示的 :class:`ImportError`。
"""

from .akshare_adapter import parse_indicator_row

__all__ = ["parse_indicator_row"]
