# Lean 4 工作流（Lean Workflow）

本文件配合 [SKILL.md](../SKILL.md) 的“用 Lean 4 验证形式化证明”一节与 MCP 工具 `lean_audit`、`lean_check` 使用。中文为主，关键术语保留英文（key terms in English）。目标是把自然语言命题写成 Lean 4 声明，先做静态审计（static audit），再在本地工具链可用时做真实检查（real check），并根据退出码与 `#print axioms` 决定证据标签（evidence label）。

## 1. 目的与边界（Purpose and boundary）

- **两层检查，各司其职。** `lean_audit` 是逐行 regex 静态扫描（static scan），不需要 Lean 工具链；它查找可疑 token、统计声明、列出 `#print axioms` 目标、统计块注释配对，但不编译，**不是 proof checker**。`lean_check` 调用用户机器上已有的 `lean` 或 `lake`，才产生真实的编译/elaboration 结果。
- **不替代内核检查（not a replacement for kernel checking）。** 结论的最终依据是 Lean 内核实际接受的证明；本插件只负责本地调用与结果整理，不做独立证明检查。
- **不自动安装（no auto-install）。** 插件工具不会安装 Lean、elan、Lake 或 Mathlib，也不会主动联网下载；但 `lake` 可能按项目的 Lake 配置获取依赖或运行构建脚本，请预先准备好可信环境。工具链缺失时 `lean_check` 报错，由用户自行准备环境。
- **证据标签门槛。** 只有 `lean_check` 退出码为 0 **并且** `#print axioms` 干净（无 `sorryAx`、`Lean.ofReduceBool` 或未获认可的公理）时，才可标 `[LEAN-VERIFIED]`。只通过静态审计、或用 `sorry` 关闭目标，都不算验证。
- **信任边界。** Lean elaboration 可以执行代码（见 §7）；只对可信文件（trusted files）运行 `lean_check`。

## 2. 工具矩阵（Tool matrix）

| 工具 | 作用 | 参数与限制 |
| --- | --- | --- |
| `lean_audit` | 静态扫描（static scan），不需要工具链 | `file`（已存在的 `.lean` 文件，后缀不区分大小写，≤ 1,000,000 bytes）或 `source`（内联源码，≤ 200,000 chars），**二选一**；不编译、不执行 |
| `lean_check` | 真实 Lean/Lake 检查（real check） | `file`（必填，已存在的 `.lean` 文件，后缀不区分大小写）；`mode`：`lean`（默认）、`lake-env-lean`、`lake-build`；`project_root`（Lake 模式必填，须是含 `lakefile.lean` 或 `lakefile.toml` 的目录）；`lean_bin`、`lake_bin`（可选，≤ 500 chars）；`timeout_sec`（5–120 的整数，默认 30） |

**`lean_audit` 扫描内容。**

- proof-gap token：`sorry`、`admit`；trusted/escape token：`axiom`、`constant`、`unsafe`、`native_decide`、`#eval`、`run_cmd`。按词边界逐行匹配，命中行列在 `## Findings (file:line)`，最多 40 条，随后以 `... and N more flagged occurrence(s)` 截断。
- 声明计数（declaration counts）：`theorem`、`lemma`、`def`、`abbrev`、`structure`、`inductive`、`class`、`instance`、`example`、`opaque`、`axiom`、`constant`；统计行首声明，允许 `@[..]`、`private`、`protected`、`noncomputable`、`partial`、`unsafe` 等修饰。
- 列出 `#print axioms <name>` 目标（去重并保持出现顺序），并统计 `/-` 与 `-/` 的块注释配对。扫描会受注释与字符串影响（见 §9）。
- 只接受 `file`、`source` 之一；两者都给、都不给、扩展名不对、文件不存在或不是普通文件都会报错。

**`lean_check` 行为。**

- 模式与命令：`lean` 运行 `lean <file>`，cwd 为文件所在目录；`lake-env-lean` 运行 `lake env lean <file>`，cwd 为 `project_root`；`lake-build` 运行 `lake build`，cwd 为 `project_root`（`file` 仍须是已存在的 `.lean` 文件，只用于参数校验，不传给 `lake build`）。
- 二进制发现顺序（binary discovery）：`lean` 为显式 `lean_bin` → 环境变量 `CRYPTOMATH_LEAN_BIN` → `LEAN_BIN` → PATH 上的 `lean` → `~/.elan/bin/lean`（Windows 还查找 `.exe`）。`lake` 为显式 `lake_bin` → `CRYPTOMATH_LAKE_BIN` → `LAKE_BIN` → 显式或环境变量提供的 `lean` 线索的同级 `lake` → PATH 上的 `lake` → `~/.elan/bin/lake`（Windows 同样带 `.exe`）。显式参数或环境变量无法解析为可执行文件时直接报错；找不到 `lean` 时报 `Lean toolchain not found`，找不到 `lake` 时报 `Lake toolchain not found`，并提示安装 Lean/elan 或设置对应环境变量。**Lake 模式独立解析 `lake`，不要求先解析 `lean`**（仅在显式 `lean_bin` 或 `CRYPTOMATH_LEAN_BIN`/`LEAN_BIN` 可解析时，用其目录寻找同级 `lake`）。
- 运行方式：不使用 `shell=True`，也**不调用 cmd.exe**；解析到 `.cmd`/`.bat` 包装器会被拒绝（请指向真实的 `lean.exe`/`lake.exe`）。为便于测试或本地包装，`lean_bin`/`lake_bin` 可以是 `.py` 文件，此时用当前 Python 解释器按 `[sys.executable, pyfile, ...]` 启动。`stdin` 重定向到 `DEVNULL`，分别捕获 stdout 与 stderr，超时上限 5–120 秒；超时会终止整个进程树并报 `Lean check timed out after Ns`。输出为 stdout，随后在 stderr 非空时追加 `--- stderr ---` 与 stderr，合并后**最多 20000 字符**，超出部分截断并加说明。
- 返回结构固定：`mode`、`command`、`working directory`、`toolchain`（`lean` 模式探测 `lean --version`，Lake 模式探测 `lake --version`，取第一条非空行；失败时显示 `(version unavailable)`；版本探测有独立的 10 秒上限，因此单次调用总耗时上限约为 `timeout_sec` + 11 秒）、`exit code`、`status`（`PASS (Lean exited 0)` 或 `FAIL (Lean exited with code N)`）、`duration_sec`，随后是 `## Output` 与 `## Notes`。退出码 0 不等于证明完整（见 §4、§9）。
- 相对路径相对于 MCP 服务器进程的工作目录解析；不确定时请传绝对路径。

## 3. 标准流程（Workflow）

1. **提取命题（extract claim）。** 把自然语言结论写成对象、量词、假设、结论都明确的数学命题；不把待证结论塞进假设。
2. **写 Lean 声明。** 把参数依赖、有效性约束（validity constraints）以及往返/正确性条件写成显式假设（explicit hypotheses）。只交付声明草稿时如实说明尚未证明。
3. **加 `#print axioms <theorem>`。** 对准备声称已验证的每个定理都加一行；否则 `lean_check` 没有公理信息可看，`lean_audit` 也列不出目标。
4. **先做 `lean_audit`。** 无工具链也可运行；检查 `sorry`/`admit`、可信/逃逸 token、声明计数与公理目标。记住它只是静态扫描。
5. **再做 `lean_check`。** 选择模式：只依赖核心库/标准库的独立文件用 `lean`；`import` 了本项目模块或 Lake 依赖的文件用 `lake-env-lean`；要验证 Lake 项目构建目标用 `lake-build`。核对 `exit code`、`status` 与诊断输出。
6. **读诊断与公理（read diagnostics/axioms）。** 失败则按 §5 修复后重跑；成功也要运行 `lean_audit` 并阅读 `#print axioms` 的输出，确认没有 `sorryAx`、`Lean.ofReduceBool` 或未获用户认可的公理。Lean 可能带着 `sorry` 警告仍以 0 退出。
7. **贴标签。** 退出码 0 且公理干净 → `[LEAN-VERIFIED]`，并附文件、模式、退出码与公理输出。出现证明缺口、未认可公理、编译失败、超时或工具链缺失 → 标 `[OPEN]` 或明确标为“未编译（uncompiled）”。没有真实运行 Lean 就不得标 `[LEAN-VERIFIED]`。

最小调用示例（`\n` 是 JSON 字符串里的换行转义；`source` 为内联源码）：

```json
{"name": "lean_audit", "arguments": {"source": "theorem foo : True := by sorry\n#print axioms foo\n"}}
```

```json
{"name": "lean_check", "arguments": {"file": "references/CodecRoundTrip.lean", "mode": "lean", "timeout_sec": 30}}
```

```json
{"name": "lean_check", "arguments": {"file": "MyProject/Codec.lean", "mode": "lake-env-lean", "project_root": "C:/work/my-project", "timeout_sec": 60}}
```

## 4. Token 表（Token table）

| Token | 含义与风险 | 对验证的影响与处置 |
| --- | --- | --- |
| `sorry` / `admit` | 证明缺口占位符（proof gap）；Lean 可能只给 warning 并以 0 退出。 | 不能标 `[LEAN-VERIFIED]`；补全证明，或报告缺口并标 `[OPEN]`。 |
| `axiom` / `constant` | 声明为公理/常量，等于把命题当作可信假设（trusted assumption）；`axiom extra : False` 甚至能让任意命题可证。 | 只有用户明确认可并在报告中列出的公理才可能通过；未认可的一律视为证明缺口。 |
| `unsafe` | 声明使用 `unsafe`，绕过安全限制（kernel bypass）；不能作为已验证定理的常规依据。 | 从验证稿中移除；若确为受控底层代码，须用户审阅，且不得据此标 `[LEAN-VERIFIED]`。 |
| `native_decide` | 用本地编译执行来做决策，引入公理 `Lean.ofReduceBool`，依赖编译器与运行时可信。 | 默认按未认可公理处理；即使用户接受，也要在 `#print axioms` 输出中记录 `Lean.ofReduceBool`。 |
| `#eval` / `run_cmd` | 在 elaboration 阶段执行代码或命令（compile-time code execution），不是证明步骤，可能读写文件或启动进程。 | 只对可信文件使用；验证稿中应删除或隔离，并在报告中声明。 |

`#print axioms` 不是缺口 token，而是查看公理依赖的检查命令；静态审计会把它列入目标，真实输出必须由 `lean_check` 的 `## Output` 提供。

## 5. 常见诊断与修复（Diagnostics and fixes）

| 诊断（diagnostic） | 常见原因 | 修复（fix） |
| --- | --- | --- |
| `unknown identifier '...'` / `unknown namespace` | 名字拼错、缺少 import/`open`，或命名空间不匹配。 | 补上 import 或 `open`，用完整限定名，或核对 `namespace` 与声明名。 |
| `type mismatch` / `application type mismatch` | 参数顺序、隐式/显式参数、类型标注或强制转换不一致。 | 用 `#check @name` 看完整类型，补类型标注，调整参数顺序，拆成中间 `have`。 |
| `unsolved goals` | 证明未完成，`by` 块仍留有目标。 | 检查剩余目标（可用 `trace_state` 查看），用 `exact`/`apply` 或中间引理补全；不要用 `sorry` 关闭后仍声称已验证。 |
| `unknown module prefix '...'` / `unknown module '...'` | 文件 import 了项目模块，却用独立 `lean` 运行或项目根目录不对。 | 改用 `lake-env-lean`（或 `lake-build`）并传正确的 `project_root`，使 `lake env` 设置模块搜索路径；核对模块文件路径与项目配置。 |
| `declaration uses 'sorry'` 警告 | 文件里仍有 `sorry`/`admit`，或被导入声明依赖 `sorry`。 | 用 `lean_audit` 定位缺口；补全证明或标 `[OPEN]`。该警告不阻止 Lean 以 0 退出。 |
| toolchain mismatch（`lean-toolchain` 版本不匹配 / `lake` 无法启动） | 项目要求的 Lean 版本未安装，或 `lean_bin`/`lake_bin` 与项目不匹配。 | 让用户安装或切换匹配的工具链，或传入匹配的 `lean_bin`/`lake_bin`；插件不安装、不切换版本。 |
| `Lean toolchain not found` | `lean`/`lake` 不在 PATH、环境变量或 `~/.elan/bin` 中。 | 设置 `CRYPTOMATH_LEAN_BIN`/`CRYPTOMATH_LAKE_BIN` 或 `lean_bin`/`lake_bin`；或由用户手动安装 Lean/elan。 |
| `Lean check timed out after Ns` | 证明或导入超过时限。 | 在 5–120 内提高 `timeout_sec`，缩小检查目标或拆分文件；不要假设超时即通过。 |
| 输出被截断（> 20000 字符） | 编译输出或警告过多。 | 直接查看文件，或缩小目标后重跑；截断部分可能藏着错误或公理信息。 |

## 6. 示例（Examples）

### 6.1 `CodecRoundTrip.lean` 走查

文件：[CodecRoundTrip.lean](CodecRoundTrip.lean)。它只使用 Lean 核心库，不依赖 Mathlib。

```lean
/-
中文：若解码器对每条有效消息都能还原编码结果，则编码在有效消息上是单射。
English: If decoding after encoding recovers every valid message, encoding is
injective on valid messages. The round-trip property is an explicit hypothesis.
-/

namespace CryptoMath

theorem encode_injective_on_valid
    {Message Wire : Type}
    (valid : Message → Prop)
    (encode : Message → Wire)
    (decode : Wire → Option Message)
    (roundTrip : ∀ message, valid message → decode (encode message) = some message)
    {first second : Message}
    (firstValid : valid first)
    (secondValid : valid second)
    (sameEncoding : encode first = encode second) :
    first = second := by
  have sameDecoding : some first = some second := calc
    some first = decode (encode first) := (roundTrip first firstValid).symm
    _ = decode (encode second) := congrArg decode sameEncoding
    _ = some second := roundTrip second secondValid
  cases sameDecoding
  rfl

#print axioms encode_injective_on_valid

end CryptoMath
```

- **有效输入约束（valid input constraint）。** `valid : Message → Prop` 保留“仅对有效消息”的限制；结论不是对任意 `Message` 的单射。
- **往返性质是显式假设（explicit round-trip hypothesis）。** `roundTrip : ∀ message, valid message → decode (encode message) = some message` 没有被自动证明，也不声称解码器对无效消息正确；它刻画“解码器对有效消息正确”的前提。
- **证明结构。** `firstValid`、`secondValid` 把两个消息限制在有效域，`sameEncoding` 是单射证明的前提；`calc` 用 `roundTrip` 连接两次解码，`cases sameDecoding` 得出 `first = second`。
- **检查公理。** 真实运行后，`#print axioms encode_injective_on_valid` 会出现在 `lean_check` 的 `## Output` 中；预期没有 `sorryAx`，在标准核心库下通常显示 `'CryptoMath.encode_injective_on_valid' does not depend on any axioms`（以实际输出为准）。
- **静态审计核对。** 对文件运行 `lean_audit`，应看到 `sorry/admit` 为零、`theorem=1`、块注释平衡，以及 `#print axioms targets: encode_injective_on_valid`；随后用 `lean_check`（`mode=lean`）真实检查，并核对公理输出后才可标 `[LEAN-VERIFIED]`。
- **运行位置。** 在插件技能目录（`plugins/cryptomath/skills/crypto-math-research`）下，本地工具链可用时可运行 `lean references/CodecRoundTrip.lean`；没有 Lean 时只能做静态审计并标为未编译。

### 6.2 小型定理骨架（tiny theorem skeleton）

```lean
theorem implication_chain (P Q : Prop) (hp : P) (h : P → Q) : Q := by
  exact h hp

#print axioms implication_chain
```

先用显式假设写声明并附 `#print axioms`，再依次运行 `lean_audit` 与 `lean_check`（单文件、`mode=lean`）。

### 6.3 Lake 项目布局与模式选择

```text
my-project/
├── lakefile.lean        # 或 lakefile.toml
├── lean-toolchain       # 固定 Lean 版本（由用户环境提供）
├── MyProject.lean       # 根模块，如 import MyProject.Codec
└── MyProject/
    └── Codec.lean       # 被检查的模块文件
```

| 场景 | 模式 | 说明 |
| --- | --- | --- |
| 只 import 核心库/标准库的独立文件 | `lean` | `lean <file>`，不需要 `project_root`。 |
| 文件 import 项目模块或项目依赖 | `lake-env-lean` | `lake env lean <file>`，`project_root` 指向 `my-project`；`lake env` 设置模块搜索路径。 |
| 验证 Lake 项目构建目标 | `lake-build` | `lake build`，`project_root` 指向 `my-project`；`file` 仍须传一个已存在的 `.lean` 文件。 |

`project_root` 必须含 `lakefile.lean` 或 `lakefile.toml`；`lean-toolchain` 由项目使用，工具链与依赖由用户提供，插件不安装或升级。

## 7. 信任与安全（Trust and security）

- **elaboration 可执行代码。** `#eval`、`run_cmd`、自定义 elaborator/macro、`native_decide` 的本地编译执行，以及 `lakefile.lean` 中的 Lake 构建脚本/配置，都可能在检查期间运行代码。恶意 `.lean` 文件或项目可以读写文件、启动进程，权限与 MCP 服务器进程相同。只对可信文件（trusted Lean files）和可信项目运行 `lean_check`。
- **执行边界。** `lean_check` 不使用 `shell=True`、不调用 `cmd.exe`；`.cmd`/`.bat` 包装器被拒绝，`.py` 包装器以当前 Python 解释器启动；`stdin` 为 `DEVNULL`，有超时（5–120 秒，超时终止整个进程树）与 20000 字符输出上限；不安装 Lean/Mathlib，插件工具本身不联网；但 `lake` 可能按项目配置获取依赖。**超时只是时间限制，不是安全沙箱（not a sandbox）。**
- **静态审计不执行文件。** `lean_audit` 只读取给定路径或内联源码并做 regex 扫描，因此不会触发 elaboration；但它的扫描是启发式的，扫描干净既不代表文件安全，也不代表命题已证明。
- **信任 token。** `axiom`/`constant`、`unsafe`、`native_decide`（`Lean.ofReduceBool`）、`#eval`/`run_cmd` 都应先按“未获认可”处理；只有用户明确接受，并在报告中记录理由和公理输出后，才可作为受控例外。
- **不要泄露秘密。** 不要把密钥、凭据或敏感路径写进 Lean 文件、`lakefile`、注释或输出；检查输出可能被保存和转发。

## 8. 交接与报告模板（Handoff and report templates）

```text
## Lean 交接（handoff template）
- 原始命题（claim）:
- 形式化声明（formal statement，含类型、量词、显式假设）:
- 有效域 / 约束（domain / validity constraints）:
- 所需导入与工具链（imports / lean-toolchain；是否需要 Mathlib）:
- 检查方式（mode: lean | lake-env-lean | lake-build；file / project_root）:
- 公理策略（axiom policy：允许哪些标准公理；禁止 sorryAx、Lean.ofReduceBool、未认可公理）:
- 期望的 #print axioms 目标:
- 交付物（deliverable：Lean 文件、lean_audit/lean_check 输出、证据标签）:
- 信任说明（trust note：仅运行可信文件；不自动安装 Lean/Mathlib）:
```

```text
## Lean 验证报告（report template）
- 命题（claim）与 Lean 声明:
- 文件（file）/ 模式（mode）/ 项目根目录（project_root）:
- 静态审计（lean_audit）: proof-gap=..., trusted/escape=..., #print axioms targets=...
- 真实检查（lean_check）: exit code=..., status=PASS/FAIL, toolchain=..., duration_sec=...
- 公理输出（#print axioms）:
- 证据标签（evidence）: [LEAN-VERIFIED] | [COMPUTED] | [OPEN]
- 缺口 / 后续（gaps / next steps）:
```

证据标签（evidence labels）：

- `[LEAN-VERIFIED]`：`lean_check` 退出码 0，且 `#print axioms` 输出干净（无 `sorryAx`、`Lean.ofReduceBool`、未获认可的公理）；报告须记录文件、模式、退出码与公理输出。若输出含 `propext`、`Quot.sound`、`Classical.choice` 等 Lean 标准公理，按任务约定判断是否接受；有疑问时先与用户确认，不急于标 `[LEAN-VERIFIED]`。
- `[COMPUTED]`：由 `sat_solve`、`sbox_analysis` 等 cryptomath 工具在明确范围内得到的精确计算结果；须说明范围与参数，不能当作 Lean 证明。
- `[OPEN]`：证明缺口、未认可公理、编译失败、超时、工具链缺失或尚未真实检查；注明原因与下一步。纯论文证明仍用 `[PROVED]`。只做 `lean_audit` 或只有草稿时，标 `[OPEN]` 或明确“未编译”，不得标 `[LEAN-VERIFIED]`。

## 9. 局限（Limitations）

- **静态扫描是 regex/逐行级别。** 注释或字符串中的 `sorry`/`axiom` 等词可能被误报，跨行拼写的 token 可能漏报；块注释只统计 `/-` 与 `-/` 的出现次数，不区分嵌套块注释与字符串内容。Findings 最多 40 条，可能截断。
- **CI 不安装 Lean。** 仓库测试使用假的 `lean` 可执行文件（fake `lean`）验证调用与输出；真实证明检查取决于用户本地工具链。
- **退出码 0 不够。** Lean 可能带着 `sorry` 警告以 0 退出，或依赖 `Lean.ofReduceBool`/额外公理；必须同时查看 `#print axioms` 真实输出并用 `lean_audit` 复核，不能只看 `PASS`。
- **构建成功不等于目标已验证。** `lake-build` 验证的是项目构建目标，不会自动证明任意文件的每条 `#print axioms` 目标；应以对应定理的退出状态与公理输出为准。
- **超时与输出上限。** 长 elaboration 可能超过 5–120 秒超时，超过 20000 字符的输出会被截断；超时不是沙箱，不能防止恶意代码。
- **公理输出可能缺失。** `#print axioms` 只报告指定声明的公理依赖；名字写错、命令未执行或被截断时看不到真实依赖，因此务必确认输出中确实出现目标定理及其公理结果。
- **工具链差异。** Lean 4 版本、是否安装 Mathlib、`native_decide` 实现等会影响结果；插件不安装、升级或切换版本，只使用用户提供的二进制。`lake build` 还可能执行项目自身配置的脚本，因此仍只应对可信项目运行。
