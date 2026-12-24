<div align="center">
  <img src="docs/assets/banner.svg" alt="fmtport — 配置文件，自由换乘。" width="100%">
</div>

<p align="center">
  <a href="#-安装"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"></a>
  <img src="https://img.shields.io/badge/version-0.1.0-6366F1?style=flat-square" alt="version 0.1.0">
  <img src="https://img.shields.io/badge/tests-22%20passed-22C55E?style=flat-square" alt="22 tests passed">
  <img src="https://img.shields.io/badge/license-Unlicense-0EA5E9?style=flat-square" alt="License: Unlicense">
</p>

<p align="center">
  <b>把 NestedText 放在中间，配置文件就能自由换乘。</b><br>
  <sub>不猜类型 · 显式转换 · schema 复用 · 管道友好 · 纯 Python</sub>
</p>

**fmtport** 是一个围绕 [NestedText](https://nestedtext.org/) 构建的配置格式转换工具箱。NestedText 用缩进表达字典、列表和字符串，不需要引号与转义，对人非常友好；但它只有一种标量类型——字符串。于是 fmtport 做了一个克制而清晰的选择：**所有值默认保持字符串，哪些路径是数字、布尔、null 或日期，由你明确指定。**

## 🚉 三条路线

| 🟦 `fmtback` · 向内导入 | 🟩 `fmtport` · 向外导出 | 🟪 `fmtx` · 一步直转 |
| :---: | :---: | :---: |
| **其他格式 → NestedText**<br>JSON · JSONL · YAML · TOML · XML · HJSON · HUML · MAML | **NestedText → 其他格式**<br>JSON · YAML · TOML · XML · HJSON · HUML · MAML | **其他格式 → 其他格式**<br>内部借 NestedText 中转 |
| 按扩展名自动识别，还能反向提炼类型 schema | 按 YAML Path 精确指定类型，哪里该是数字你说了算 | 数字、布尔、null 自动保留，跨格式往返不丢类型 |

## 🗺️ 一图看懂

<p align="center">
  <img src="docs/assets/flow.svg" alt="一个枢纽，三条路线：fmtback 导入 NestedText，fmtport 从 NestedText 导出，fmtx 在两种其他格式之间一步直转" width="100%">
</p>

<p align="center"><sub>任何格式先汇入 NestedText，再发往任何格式；赶时间就用 <code>fmtx</code> 一步直转。</sub></p>

## 🎬 终端实录

<p align="center">
  <a href="docs/assets/demo.gif"><img src="docs/assets/demo.gif" alt="终端演示：fmtport 把 examples/demo.nt 转为 JSON，并把 port 显式转为数字、debug 显式转为布尔" width="84%"></a>
</p>

<p align="center"><sub><code>port</code> → <code>8080</code>，<code>debug</code> → <code>true</code>；没有点名的字段保持字符串。</sub></p>

## 🚀 安装

需要 **Python 3.10 及以上**。克隆仓库后在根目录执行：

```bash
pip install -e ".[all,test]"     # 推荐：三个命令 + 全部格式 + 测试依赖
```

<details>
<summary>其他安装方式</summary>

<br>

```bash
pip install -e ".[all]"          # 全部格式，不装测试依赖
pip install -e .                 # 仅核心依赖（JSON / YAML）
uv tool install . --with ".[all]"   # 或用 pipx install ".[all]"
```

- 核心依赖：`cattrs`、`nestedtext`、`plumbum`、`rich`、`ruamel.yaml`、`wrapt`、`yamlpath`。
- 可选格式依赖：`hjson`、`maml-py`、`pyhuml`、`tomli`、`tomli-w`、`xmltodict`。
- 不装可选依赖时，对应子命令会提示缺哪个包；建议直接装 `[all]`。
- 安装后得到三个命令：`fmtport`、`fmtback`、`fmtx`。

</details>

## ⚡ 30 秒上手

### ① 导出 JSON，类型按需打开

```console
$ fmtport json examples/demo.nt --number port --boolean debug
{
  "name": "fmtport",
  "port": 8080,
  "debug": true,
  "tags": [
    "cli",
    "config"
  ]
}
```

不加 `--number` / `--boolean` 时，`8080` 和 `true` 都会保持成字符串。仓库里的 `examples/app.nt` 是一份更完整的示例，包含嵌套字典、列表、列表套字典、空值与日期。

### ② 从现有配置反向提炼 schema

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

把结果保存成 `app.types.nt`，就能直接交给 `fmtport --schema` 复用，完成「类型化配置 → NestedText → 类型化配置」的往返。

```console
$ fmtport json examples/app.nt --schema app.types.nt
```

### ③ 其他格式之间一步直转

```console
$ fmtx yaml examples/config.json
---
service:
  name: fmtport
  port: 8080
  debug: true
  ratio: 0.75
  fallback:
  tags:
    - cli
    - converter
```

`fmtx` 先读入带类型的 JSON，再借 NestedText 中转；数字、布尔和空值原样保留。也支持管道：`cat config.json | fmtx yaml --from json`。

## 📊 格式支持矩阵

| 格式 | 作为 `fmtport` 目标 | 作为 `fmtback` 来源 | 类型转换（数字 / 布尔 / null） | 日期（`--date`） |
| :--- | :---: | :---: | :--- | :---: |
| JSON | ✅ | ✅ | ✅ | — |
| JSON Lines | — | ✅ | ✅ | — |
| YAML | ✅ | ✅ | ✅ | ✅ |
| TOML | ✅ | ✅ | ✅ | ✅ |
| XML | ✅ | ✅ | —（值均为字符串） | — |
| HJSON | ✅ | ✅ | ✅ | — |
| HUML | ✅ | ✅ | ✅ | — |
| MAML | ✅ | ✅ | ✅ | — |

> `fmtx` 的目标格式：`json / yaml / toml / xml / hjson / huml / maml`；来源格式：`json / jsonl / yaml / yml / toml / xml / hjson / huml / maml`。

## 🧰 深入一点

<details>
<summary><b>① 显式类型转换：全部开关、完整示例与 schema 文件</b></summary>

<br>

所有值默认都是字符串，只有你点名的 YAML Path 才会转换：

| 开关 | 别名 | 效果 | 示例 |
| :--- | :--- | :--- | :--- |
| `--number` | `--int` / `--float` / `-i` / `-f` | 整数或浮点数 | `--number service.port` |
| `--boolean` | `-b` | 布尔值 | `--boolean service.debug` |
| `--null` | `-n` | 空字符串 → null | `--null service.fallback` |
| `--date` | `-d` | ISO 8601 日期 / 时间（仅 YAML、TOML） | `--date service.released` |

- `boolean` 接受常见真假写法：`true / false / yes / no / on / off / 1 / 0 / y / n`（不区分大小写）。
- `number` 自动区分整数与浮点数；不合法的输入会报出错的 YAML Path 与节点。
- `null` 只作用于空字符串——NestedText 里写成 `key:` 且没有子节点，或列表里的空项。
- 开关可以写在文件名前后；短开关可合并：`-i service.port -b service.debug -n service.fallback`。
- `fmtport xml` 与 `fmtback xml` 不做类型转换：XML 读回来的值都是字符串。

**完整示例：`examples/app.nt` → 带类型的 JSON**

```console
$ fmtport json examples/app.nt \
    --number service.port \
    --boolean service.debug \
    --number service.limits.cpu \
    --number service.limits.memory \
    --null service.fallback \
    --boolean service.regions.0.enabled \
    --boolean service.regions.1.enabled \
    --number service.regions.0.replicas \
    --number service.regions.1.replicas \
    --number database.pool
```

输出（节选，未声明的 `released`、`database.replicas` 保持字符串）：

```json
{
  "service": {
    "name": "fmtport",
    "port": 8080,
    "debug": true,
    "tags": [
      "cli",
      "converter",
      "config"
    ],
    "limits": {
      "cpu": 1.5,
      "memory": 512
    },
    "fallback": null,
    "released": "2026-12-23",
    "regions": [
      {
        "name": "east",
        "enabled": true,
        "replicas": 3
      },
      {
        "name": "west",
        "enabled": false,
        "replicas": 1
      }
    ]
  },
  "database": {
    "engine": "postgres",
    "pool": 12,
    "replicas": [
      "10.0.0.1",
      "10.0.0.2"
    ]
  }
}
```

> bash / zsh 用 `\` 续行；PowerShell 用反引号 `` ` ``；cmd 用 `^`。也可以写成一行。

**用 schema 文件统一管理类型**——把同样的规则写进 `app.types.nt`：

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

结果与逐个写开关完全一致。也可以用 `fmtback json examples/config.json --to-schema > app.types.nt` 让工具自动生成这份规则。

</details>

<details>
<summary><b>② <code>fmtport</code>：导出到 YAML / TOML / XML / HJSON / HUML / MAML</b></summary>

<br>

通用写法：`fmtport <目标格式> <文件...> [类型开关...]`。省略文件名时从标准输入读取。

```console
# YAML：支持 --date，转成真正的日期对象
$ fmtport yaml examples/app.nt --number service.port --boolean service.debug --null service.fallback --date service.released

# TOML：同样支持 --date
$ fmtport toml examples/app.nt --number service.port --boolean service.debug --date service.released

# XML：列表会展开成同名重复元素，不参与类型转换
$ fmtport xml examples/app.nt
```

HJSON、HUML、MAML 用法相同：`fmtport hjson examples/app.nt`、`fmtport huml ...`、`fmtport maml ...`。它们与 JSON 一样支持 `--number / --boolean / --null`，不支持 `--date`。

**管道输入：**

```bash
printf 'count: 3\nenabled: yes\nmissing:\n' | fmtport json --number count --boolean enabled --null missing
```

```json
{
  "count": 3,
  "enabled": true,
  "missing": null
}
```

```powershell
# PowerShell 用 here-string 更顺手
@'
count: 3
enabled: yes
missing:
'@ | fmtport json --number count --boolean enabled --null missing
```

</details>

<details>
<summary><b>③ <code>fmtback</code>：把其他格式变成 NestedText</b></summary>

<br>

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

- 不指定子命令时，按扩展名自动识别：`.json`、`.jsonl`、`.yaml` / `.yml`、`.toml`、`.xml`、`.hjson`、`.huml`、`.maml`。
- 也可以显式指定来源：`fmtback yaml config.yaml`、`fmtback toml config.toml`。
- 从标准输入读取时必须给出来源格式：`fmtback --from json < data.json`，或 `cat data.json | fmtback json`。
- `--to-schema` / `-s` 不转换数据，只输出类型映射。
- `--inline-width` / `-i` 控制行内字典和列表的最大宽度（0–120，0 表示始终展开），用来获得更紧凑或更松散的排版。

</details>

<details>
<summary><b>④ <code>fmtx</code>、YAML Path 速查与已知限制</b></summary>

<br>

**`fmtx` 一步直转：** 把「导入 NestedText 再导出」合并成一条命令，类型自动保留。

```console
$ fmtx json pyproject.toml          # TOML → JSON
$ fmtx yaml examples/config.json    # JSON → YAML
$ fmtx toml config.yaml --from yaml # 管道或未知扩展名时，用 --from 指定来源
```

来源格式：`json / jsonl / yaml / yml / toml / xml / hjson / huml / maml`（未知来源时按扩展名猜测）。

**YAML Path 速查：**

| 写法 | 含义 |
| :--- | :--- |
| `service.port` | 按层级取字典键 |
| `service.regions.0.enabled` | 列表用数字下标，分别写每一项 |
| `database.replicas.1` | 第二个副本 |
| `"service.regions.0.replicas"` | shell 可能展开通配符时，用引号包住 |

当前版本使用的 `yamlpath` 查询语法中，`service.regions[*].enabled` 和 `service.regions.*.enabled` 都不会按预期工作；**最稳妥的写法始终是「点分路径 + 数字下标」**。

**已知限制：**

- **重复键**：NestedText 允许重复键，但多数目标格式不支持；本工具不处理重复键。
- **非字符串键**：YAML 的非字符串键不在支持范围内。
- **XML 无类型**：XML 只有文本，导入导出都不做类型转换。
- **HUML / MAML**：转换能力继承底层 `pyhuml` / `maml-py`，受其自身限制。
- **列表通配**：请使用数字下标，而不是 `[*]` 或 `*`。

**退出码：**

| 退出码 | 含义 |
| :---: | :--- |
| `0` | 转换成功 |
| `1` | 输入解析失败、类型转换失败、文件不可读等运行错误（错误输出到 stderr） |
| `2` | 命令行参数用法错误（例如给 `json` 子命令传 `--date`） |

</details>

<details>
<summary><b>⑤ 开发、测试与项目结构</b></summary>

<br>

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    其他平台: source .venv/bin/activate
pip install -e ".[all,test]"
pytest -q
```

测试全部通过真实命令行入口以子进程运行，当前 **22 项全部通过**，覆盖：三个命令的 `--help` / `--version`；JSON 默认字符串输出与 `--number / --boolean / --null` 类型转换（含短开关与文件前置/后置）；手写 schema 与自动生成 schema 的等价性；YAML、TOML 的日期支持与类型往返；XML 结构、HJSON / HUML / MAML 渲染；`fmtback` 扩展名自动识别、标准输入、`--to-schema` 与 JSON → NestedText → JSON 往返；`fmtx` 的文件与管道直转；非法 NestedText 与不支持开关的退出码。

```text
fmtport/
├── docs/assets/        # README 视觉素材：banner.svg / flow.svg / demo.gif
├── examples/
│   ├── app.nt          # 嵌套结构的 NestedText 示例
│   ├── demo.nt         # 终端演示用的最小配置
│   └── config.json     # 带类型的 JSON 示例，用于 schema 自动生成
├── fmtport/
│   ├── ui.py           # 三个命令行入口：PortOut / PortIn / PortAcross
│   ├── commands.py     # 各子命令定义、开关、帮助文案
│   ├── formats/        # 各格式读写器：json / yaml / toml / xml / hjson / huml / maml / nestedtext
│   ├── casters.py      # YAML Path 类型转换
│   ├── converters.py   # cattrs 结构转换器
│   ├── dumpers.py      # NestedText 输出辅助
│   ├── yamlpath_tools.py
│   └── types.py / exceptions.py
├── tests/test_cli.py   # 端到端 CLI 测试（子进程真实调用）
├── pyproject.toml
└── README.md
```

</details>

## 📄 许可

以 **Unlicense** 发布并进入公有领域：可以复制、修改、分发、商用，无需保留版权声明。详见 [LICENSE](LICENSE)。
