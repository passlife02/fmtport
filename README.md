# fmtport

> 以 NestedText 为枢纽的配置文件格式转换器：`fmtport` 向外导出，`fmtback` 向内导入，`fmtx` 一步直转。

`fmtport` 是一个纯 Python 命令行工具。它围绕 **NestedText**——一种用缩进表达字典、列表和字符串、不需要引号与转义、对人友好的配置格式——提供三个方向的转换能力：

| 入口 | 方向 | 说明 |
| --- | --- | --- |
| `fmtport <格式> 文件...` | NestedText → 其他格式 | 导出 JSON / YAML / TOML / XML / HJSON / HUML / MAML，可按 YAML Path 精确转换类型 |
| `fmtback <格式> 文件...` | 其他格式 → NestedText | 导入，按扩展名或 `--from` 识别输入格式，还能自动生成 schema |
| `fmtx <目标格式> 文件...` | 其他格式 → 其他格式 | 内部以 NestedText 为中转，类型自动保留（如 TOML → JSON） |

NestedText 本身只有一种标量类型——字符串。这使它非常干净，但 JSON、YAML、TOML 需要数字、布尔值、空值和日期。fmtport 的取舍得很有意思：**不猜类型**。所有值默认保持字符串；你显式声明哪些路径要转成什么类型，或者让 `fmtback --to-schema` 从一份带类型的 JSON/YAML/TOML 里自动提炼一份类型规则，再交给 `fmtport --schema` 使用。

---

## 特性一览

- **三个入口，合计九个方向**：`fmtport` 支持 `json / yaml / toml / xml / hjson / huml / maml` 输出；`fmtback` 支持 `json / jsonl / yaml / toml / xml / hjson / huml / maml` 输入；`fmtx` 在非 NestedText 格式之间直转。
- **显式类型转换**：`--number`（别名 `--int` / `--float` / `-i` / `-f`）、`--boolean` / `-b`、`--null` / `-n`、`--date` / `-d`，取值都是 YAML Path。
- **schema 文件**：把 `number: [...]`、`boolean: [...]`、`null: [...]`、`date: [...]` 写成一份 NestedText，可重复使用。
- **自动生成 schema**：`fmtback json config.json --to-schema` 把带类型的配置反向提炼成类型映射。
- **管道友好**：省略文件名即可从标准输入读取；配合 Unix 管道或 PowerShell 管道使用。
- **错误提示直白**：NestedText 解析出错时会显示文件名、行列号、出错行和修正建议。
- **Unlicense 公有领域**：可自由用于个人与商业项目，无署名要求。

---

## 安装

需要 Python 3.10 及以上。

```bash
# 克隆后进入仓库根目录
pip install -e ".[all,test]"     # 全部格式 + 测试依赖
pip install -e ".[all]"          # 装全部格式
pip install -e .                 # 只装核心依赖（JSON / YAML）
```

核心依赖：`cattrs`、`nestedtext`、`plumbum`、`rich`、`ruamel.yaml`、`wrapt`、`yamlpath`。
可选格式依赖：`hjson`、`maml-py`、`pyhuml`、`tomli`、`tomli-w`、`xmltodict`（TOML 输出需要 `tomli-w`；`tomllib` 来自标准库）。不装可选依赖时，对应子命令会给出缺少依赖的提示；建议直接装 `[all]`。

安装后得到三个命令：`fmtport`、`fmtback`、`fmtx`。用 `pipx` 或 `uv tool` 安装也一样：

```bash
uv tool install . --with ".[all]"   # 或 pipx install ".[all]"
```

---

## 快速上手

仓库里的 `examples/app.nt` 是一份包含嵌套字典、列表、列表套字典和空值的示例配置：

```yaml
service:
  name: fmtport
  port: 8080
  debug: yes
  tags:
    - cli
    - converter
    - config
  limits:
    cpu: 1.5
    memory: 512
  fallback:
  released: 2026-12-23
  regions:
    -
      name: east
      enabled: true
      replicas: 3
    -
      name: west
      enabled: no
      replicas: 1
database:
  engine: postgres
  pool: 12
  replicas:
    - 10.0.0.1
    - 10.0.0.2
```

### 1. 原样导出 JSON（全部是字符串）

```console
$ fmtport json examples/app.nt
{
  "service": {
    "name": "fmtport",
    "port": "8080",
    ...
```

### 2. 显式声明类型后再导出

```console
$ fmtport json examples/app.nt ^
    --number service.port ^
    --boolean service.debug ^
    --number service.limits.cpu ^
    --number service.limits.memory ^
    --null service.fallback ^
    --boolean service.regions.0.enabled ^
    --boolean service.regions.1.enabled ^
    --number service.regions.0.replicas ^
    --number service.regions.1.replicas ^
    --number database.pool
```

输出（节选）：

```json
{
  "service": {
    "name": "fmtport",
    "port": 8080,
    "debug": true,
    "tags": ["cli", "converter", "config"],
    "limits": {
      "cpu": 1.5,
      "memory": 512
    },
    "fallback": null,
    "released": "2026-12-23",
    "regions": [
      { "name": "east", "enabled": true, "replicas": 3 },
      { "name": "west", "enabled": false, "replicas": 1 }
    ]
  },
  "database": {
    "engine": "postgres",
    "pool": 12,
    "replicas": ["10.0.0.1", "10.0.0.2"]
  }
}
```

未声明的路径（如 `released`、`database.replicas`）保持字符串。开关写在文件名前后都可以；短开关可合并使用（`-i service.port`、`-b service.debug`、`-n service.fallback`）。

> 在 bash / zsh / Git Bash 里把续行符 `^` 换成 `\` 即可。

### 3. 用 schema 文件统一管理类型

新建 `app.types.nt`：

```yaml
number:
  - service.port
  - service.limits.cpu
  - service.limits.memory
  - service.regions.0.replicas
  - service.regions.1.replicas
  - database.pool
boolean:
  - service.debug
  - service.regions.0.enabled
  - service.regions.1.enabled
null:
  - service.fallback
```

```console
$ fmtport json examples/app.nt --schema app.types.nt
```

得到的结果与上面逐个写开关完全一致。

### 4. 自动生成 schema

`fmtback` 读取一份带真实类型的 JSON，可以顺便输出它用到的类型路径：

```console
$ fmtback json examples/config.json --to-schema
number:
  - service.port
  - service.ratio
boolean:
  - service.debug
null:
  - service.fallback
```

把输出重定向成 `.types.nt` 文件，就能直接交给 `fmtport --schema` 使用，完成「类型化配置 → NestedText → 类型化配置」的往返。

### 5. 其他目标格式

```console
# YAML：支持 --date，转成真正的日期对象
$ fmtport yaml examples/app.nt --number service.port --boolean service.debug --null service.fallback --date service.released
---
service:
  name: fmtport
  port: 8080
  debug: true
  ...
  fallback:
  released: 2026-12-23

# TOML：同样支持 --date
$ fmtport toml examples/app.nt --number service.port --boolean service.debug --date service.released
[service]
name = "fmtport"
port = 8080
debug = true
released = 2026-12-23

# XML：列表会展开成同名重复元素
$ fmtport xml examples/app.nt
<?xml version="1.0" encoding="utf-8"?>
<root>
	<service>
		<name>fmtport</name>
		<port>8080</port>
		...
```

HJSON、HUML、MAML 用法相同：`fmtport hjson examples/app.nt`、`fmtport huml ...`、`fmtport maml ...`。它们与 JSON 一样支持 `--number / --boolean / --null`，不支持 `--date`。

### 6. 管道输入

```console
$ printf 'count: 3\nenabled: yes\nmissing:\n' | fmtport json --number count --boolean enabled --null missing
{
  "count": 3,
  "enabled": true,
  "missing": null
}
```

```powershell
# PowerShell 里用 here-string 更顺手
@'
count: 3
enabled: yes
missing:
'@ | fmtport json --number count --boolean enabled --null missing
```

---

## fmtback：把其他格式变成 NestedText

```console
$ fmtback examples/config.json
service:
  name: fmtport
  port: 8080
  debug: True
  ratio: 0.75
  fallback:
  tags:
    - cli
    - converter
```

- 不指定子命令时，`fmtback` 按扩展名自动识别输入格式（`.json`、`.jsonl`、`.yaml` / `.yml`、`.toml`、`.xml`、`.hjson`、`.huml`、`.maml`）。
- 也可以显式指定子命令：`fmtback yaml config.yaml`、`fmtback toml config.toml`。
- 从标准输入读取时必须给出来源格式：`fmtback --from json < data.json`，或者 `cat data.json | fmtback json`。
- `--to-schema` / `-s` 不转换数据，只输出类型映射。
- `--inline-width` / `-i` 控制行内字典和列表的最大宽度（0–120，0 表示始终展开），用来获得更紧凑或更松散的排版。

---

## fmtx：一步直转

`fmtx` 把「导入 NestedText 再导出」合并成一条命令，类型自动保留：

```console
$ fmtx json pyproject.toml          # TOML → JSON
{
  "build-system": {
    "requires": ["setuptools>=68"],
    "build-backend": "setuptools.build_meta"
  },
  "project": {
    "name": "fmtport",
    ...
```

```console
$ fmtx yaml examples/config.json
$ cat config.json | fmtx yaml --from json
```

目标格式可选：`json / yaml / toml / xml / hjson / huml / maml`。来源格式由 `--from` 指定（未知来源时按扩展名猜测）：`json / jsonl / yaml / yml / toml / xml / hjson / huml / maml`。

---

## YAML Path 速查

| 写法 | 含义 |
| --- | --- |
| `service.port` | 按层级取字典键 |
| `service.regions.0.enabled` | 列表用数字下标；要分别写每一项 |
| `database.replicas.1` | 第二个副本 |
| `"service.regions.0.replicas"` | 单引号/双引号包住时由 shell 原样传入，避免被展开 |

当前版本使用的 `yamlpath` 查询语法中，`service.regions[*].enabled` 和 `service.regions.*.enabled` 都不会按预期工作——列表请使用明确下标，例如 `service.regions.0.enabled`、`service.regions.1.enabled`。

更多表达式（比较、正则、通配、递归搜索等）可以参考 yamlpath 文档；但在本工具中，最稳妥的写法始终是「点分路径 + 数字下标」。

---

## 格式支持矩阵

| 目标/来源 | 作为 fmtport 目标 | 作为 fmtback 来源 | 类型转换 | 日期 (`--date`) |
| --- | --- | --- | --- | --- |
| JSON | ✅ | ✅ | 数字 / 布尔 / null | — |
| JSON Lines | — | ✅ | 数字 / 布尔 / null | — |
| YAML | ✅ | ✅ | 数字 / 布尔 / null | ✅ |
| TOML | ✅ | ✅ | 数字 / 布尔 / null | ✅ |
| XML | ✅ | ✅ | 不做类型转换，值均为字符串 | — |
| HJSON | ✅ | ✅ | 数字 / 布尔 / null | — |
| HUML | ✅ | ✅ | 数字 / 布尔 / null | — |
| MAML | ✅ | ✅ | 数字 / 布尔 / null | — |

说明：

- `null` 转换只作用于空字符串（NestedText 里写成 `key:` 且没有子节点，或列表里的空项）。
- `boolean` 接受常见的真假写法：`true / false / yes / no / on / off / 1 / 0 / y / n` 等（不区分大小写）。
- `number` 自动区分整数与浮点数；不合法的输入会报告出错的 YAML Path 与节点。
- 日期支持 ISO 8601 形式的日期与时间。

## 已知限制

- **重复键**：NestedText 允许重复键，但多数目标格式不支持；本工具不处理重复键。
- **非字符串键**：YAML 的非字符串键不在支持范围内。
- **XML 无类型**：XML 只有文本，`fmtport xml` 不会套用类型转换；`fmtback xml` 读回来的也都是字符串。
- **HUML / MAML**：转换能力继承底层 `pyhuml` / `maml-py`，受其自身限制。
- **列表通配**：如上方 YAML Path 速查所述，请使用数字下标而不是 `[*]` 或 `*`。

## 退出码

| 退出码 | 含义 |
| --- | --- |
| `0` | 转换成功 |
| `1` | 输入解析失败、类型转换失败、文件不可读等运行错误（错误信息输出到 stderr） |
| `2` | 命令行参数用法错误（例如给 `json` 子命令传 `--date`） |

## 项目结构

```text
fmtport/
├── examples/
│   ├── app.nt          # 覆盖嵌套结构的 NestedText 示例配置
│   └── config.json     # 带类型的 JSON 示例，用于演示 schema 自动生成
├── fmtport/
│   ├── ui.py           # 三个命令行入口：PortOut / PortIn / PortAcross
│   ├── commands.py     # 各子命令定义、开关、帮助文案
│   ├── formats/        # 各格式的读写器：json / yaml / toml / xml / hjson / huml / maml / nestedtext
│   ├── casters.py      # YAML Path 类型转换
│   ├── converters.py   # cattrs 结构转换器
│   ├── dumpers.py      # NestedText 输出辅助
│   ├── yamlpath_tools.py
│   ├── types.py / exceptions.py
├── tests/
│   └── test_cli.py     # 端到端 CLI 测试（子进程真实调用）
├── LICENSE             # Unlicense（公有领域）
├── pyproject.toml
└── README.md
```

## 开发与测试

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   其他平台: source .venv/bin/activate
pip install -e ".[all,test]"
pytest -q
```

测试全部通过真实命令行入口以子进程运行，覆盖：

- 三个命令的 `--help` / `--version`；
- JSON 默认字符串输出与 `--number / --boolean / --null` 类型转换（含短开关与文件前置/后置）；
- 手写 schema 与自动生成 schema 的等价性；
- YAML、TOML 的日期支持与类型往返；
- XML 结构、HJSON / HUML / MAML 渲染；
- `fmtback` 扩展名自动识别、标准输入、`--to-schema`，以及 JSON → NestedText → JSON 的完整往返；
- `fmtx` 的文件与管道直转；
- 非法 NestedText 与不支持的开关的退出码。

## 许可

本项目以 **Unlicense** 发布，进入公有领域。你可以复制、修改、分发、商用，无需保留任何版权声明。详见 [LICENSE](LICENSE)。
