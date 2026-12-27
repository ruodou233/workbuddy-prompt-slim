---
name: workbuddy-prompt-slim
description: 精简并重放 WorkBuddy（腾讯 Electron 客户端）的内置提示词。WorkBuddy 升级后提示词被整体覆盖时、要清理或检查 WorkBuddy 内置提示词时、想知道 WorkBuddy 每次会话往模型上下文里塞了什么时使用。
---

# WorkBuddy 提示词精简（可重放）

## 升级后先检查同名改写

在仓库根目录使用以下命令。快照只保存名称、相对路径、摘要和长度等元数据，请放在仓库外。每次使用新的文件名。

```sh
python3 scripts/deep.py --snapshot ../before.json
# 升级之后
python3 scripts/deep.py --previous ../before.json --snapshot ../after.json
```

如需同时精简工作流程，用 `python3 scripts/deep.py --lean` 预览，确认后追加 `--apply`。只接受 5.13.2 已审定的原件或第一轮精简稿，按整份摘要识别。覆盖十份模板，减少不必要的追问、强制作图和重复交付指令。保留安全条款、授权、只读模式、技能调用和工具协议。每次恢复只回退一轮，按备份时间倒序回退。

默认只读。主配置和文件按键比较，缓存按来源聚合同名内容版本，版本变化显示为增删。当前缓存与全版本目录有交叠。旧版 scan 的数量不可与此清单相加。详见 [审查记录](AUDIT.md)。

`python3 scripts/deep.py --apply` 只在 5.13.2 对匹配审定摘要的主模板段落写入，独立于旧 profile。会改变应用包签名校验结果，先退出应用并在副本演练。用 `--bundle` 指向副本的 Contents/Resources/app.asar.unpacked，保留 Info.plist 和 cli/dist，另指定独立的 `--home`。按输出路径使用 `python3 scripts/slim.py restore 备份目录` 恢复。后台脚本只在 meta.json 记录的版本与应用版本相同时重放。手动 apply 默认没有版本限制。采用分段方案时，请勿同时重放整份配置。重启后需要新会话核验。



把 `profile/` 作为上次审定的差异。升级后先比较新版原文、旧配置和可用的原版备份；保留用户指令、环境事实、技能发现、权限边界、模式分支和工具协议。

工具是 `scripts/slim.py`（纯标准库，`/usr/bin/python3` 可跑）。下面的 `slim` 指 `python3 <本 skill 目录>/scripts/slim.py`，`profile` 指 `<本 skill 目录>/profile`（已被 `.gitignore` 忽略；格式见 `profile.example/` 和 README）。

## 流程

1. **看现状**：`slim scan --profile profile`。按字符数从大到小列出所有承载提示词的文件和 `product.json` 的 prompt，并标注 一致 / 待重放 / 未审 / 保留原样。
2. **升级后重放**：先在副本核对差异。待重放只表示内容不同。新版有新增行为时，基于新版逐项合并；确认范围后再应用到真实安装。
   - `slim apply --profile profile --dry-run` 先预演；
   - `slim apply --profile profile` 正式写入（原件先备份到 `~/.workbuddy-slim/backups/<时间戳>/`），报告已改、找不到目标、未审三类；
   - `slim verify --profile profile`，非零退出码就是有问题。加 `--json` 仅输出结构化摘要，退出码不变。分别报告模板校验、待写对象和新会话实际效果。按版本和模式核查入口，`modes` 只反映静态线索，条件分支和实际加载来源待核。样本早于模板修改、截断或缺失时，保留上次有效值并标待核；
   - **完全退出并重启 WorkBuddy**，新开一个会话，再跑一次 `verify`，看第 ④ 项的系统消息字符数和原版特征串。
3. **第一次建配置**：手工精简完后 `slim capture --profile profile`。如果手头有原版备份目录（按绝对路径镜像、只含被改过的文件），加 `--baseline <备份目录>`，只存改过的项，其余记进 `kept.txt`，这样没改过的工具说明书升级后仍跟随新版。
4. **出问题**：`slim restore ~/.workbuddy-slim/backups/<时间戳>`。遇到冲突会保留现状并列出路径，其余文件照常还原。

先用 `--bundle`、`--home` 指向一份临时副本演练，确认无误再对真实安装执行。

## 遇到「未审」的新文件或新 prompt

逐个读，按这个标准判断：

- **保留**：用户自己设计的内容（共享记忆入口、自定义指令）；环境事实（工作目录、平台、日期、是否 Git 仓库、响应语言等）；工具接口协议（工具说明书、子代理通信格式、程序依赖的返回格式、记忆块的透传变量）。
- **可精简**：重复的人格、营销、风格和流程说明。保留影响实际行为的条件与限制。
- **删环境字段前先确认**：它是不是运行时事实、有没有别的模板还依赖它。作者实测出过事故：一次清理误删了「当前目录是否为 Git 仓库」，Agent 之后一直不知道自己在不在仓库里。
- 决定后把改好的文本放进（或重新 `capture` 进）配置目录；决定原样保留的，写进 `kept.txt`（`file:<路径键>` 或 `prompt:<名字>`）。
- 新增的变量或标签如果必须保留，补进 `profile/required.txt`。

## 三个坑

1. **必须重启**：`product.json` 只在应用启动时读入内存。改完不完全退出再启动，运行中的进程（包括子代理那一路）仍用旧提示词；作者实测：改完没重启的那几个小时里，子代理调用全程还在用约 16K 字符的原版提示词。
2. **不能清空 SOUL.md、IDENTITY.md**：内容为空会被应用自动重建成默认模板。要精简就写一行最小内容。`apply` 遇到配置里内容为空的这类文件会直接跳过。
3. **别误删环境字段**：见上，尤其是 Git 仓库、工作目录这类。`verify` 的 `required.txt` 检查就是兜这个底的，新增必留项要记得补。

只在授权后改动应用包可配置部分和 `~/.workbuddy` 下的目标文件，保留 `app.asar` 本体。改包会影响代码签名，升级后重新比对。
