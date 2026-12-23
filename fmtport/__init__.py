"""
fmtport —— 以 NestedText 为“中间港”的配置文件互转命令行工具。

特点：转换方向明确、支持管道、可用 YAML Path 精确声明每个节点的类型。

支持的格式：

- JSON / JSON Lines（支持类型转换）
- YAML（支持类型转换、日期）
- TOML（支持类型转换、日期）
- HJSON（支持类型转换）
- HUML（依赖 pyhuml，支持类型转换，继承其已知限制）
- MAML（依赖 maml-py，支持类型转换，继承其已知限制）
- XML（不参与类型转换）
"""

__version__ = '0.1.0'
