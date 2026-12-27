# WorkBuddy 内置提示词精简与升级比对

WorkBuddy 里塞了太多垃圾内置提示词，反倒容易让 AI 变蠢。把这个方案丢给你的 AI，让它帮你精简一下。我想保护 AI 的注意力，让它把聪明劲儿用在你交代的事上。

比如你让它讲讲栈和队列的区别，举个叠盘子、排队的例子就够了。它为什么非得画张图？我翻了 WorkBuddy 5.13.2 的主提示词，里面还真有这条要求。想保留画图能力、让 AI 自己判断什么时候值得画，可以先看下面的 `--lean` 预览。

在 macOS 上下载仓库，进入仓库根目录，用 Python 3.9 或以上先做一次只读扫描。

```sh
python3 scripts/slim.py scan
```

不用先建配置。你会看到应用版本、按字符数排序的模板和提示词、缓存统计。扫描读取本机 WorkBuddy 应用包和 `~/.workbuddy` 中的插件、市场目录及产品配置缓存，不改应用或配置，脚本不上传数据。已有个人配置时用 `python3 scripts/slim.py scan --profile profile`。**待重放只表示内容不同。**

可选安装技能：`npx skills add ruodou233/workbuddy-prompt-slim` 从公开仓下载并安装，需联网。安装后在技能目录中运行下文的相对路径命令。

也可以让装了这个技能的 Agent 做：「WorkBuddy 刚升级，帮我对照上次快照查同名改写。只报告差异，别写回。」没有快照时，只能列出现状，或用已有备份比对。

## 哪些变了，能精简多少？

WorkBuddy 一升级，自己精简过的提示词又变了。能把旧配置直接盖回去吗？我这次对照备份，发现 **16 条提示词名字没变，正文变了**。把我那份旧配置直接盖回去，还会丢掉新版的技能入口。

```sh
# 升级前，保存元数据到仓库外的新文件
python3 scripts/deep.py --snapshot ../before.json
# 升级后，列出新增、删除和同名改写
python3 scripts/deep.py --previous ../before.json
```

先核对输出的版本、来源（`sources`）和清单数量。路径不存在也可能返回 0，`Inventory 0` 或缺少预期来源时先检查路径，不能算通过。

快照含版本、名称、相对路径、长度和摘要，不含正文，不能用来恢复。主配置和文件按键比较，缓存按来源和正文摘要聚合，变化可能显示为一删一增。当前缓存与全版本清单有交叠，别把两次扫描的数字相加。

| 想做什么 | 只预览 | 写入范围 |
| --- | --- | --- |
| 缩短重复说明和示例 | `python3 scripts/deep.py` | 5.13.2 已审定的 6 份模板 |
| 同时改变追问、作图和交付规则 | `python3 scripts/deep.py --lean` | 包含上一项，共 10 份模板，接受已审定原件或第一轮结果 |
| 重放自己的整份配置 | `python3 scripts/slim.py apply --profile profile --dry-run` | 按配置覆盖文件和同名提示词，还可能写缓存、个人文件和设置 |

WorkBuddy 5.13.2 的主模板 `workbuddy-prompt.tpl` 在第一轮从 28,513 降到 23,402 字符（减少 17.9%），选用 `--lean` 后降到 16,161（比原件少 43.3%）。这是[静态文本和离线渲染记录](AUDIT.md)，不能据此推算每轮费用、上下文用量或回答质量。已精简的安装再次预览可能显示零改动。

## 确认后才写入

**修改应用包会影响代码签名，可能影响启动。** 先完全退出 WorkBuddy。在本机的私有测试目录里分别复制 WorkBuddy.app 和 `~/.workbuddy`，保留目录结构。下面的 B 指向应用副本里的解包目录，H 指向数据副本。请核对两处路径，别把个人数据放进公开仓库。

```sh
B="/path/to/test/WorkBuddy.app/Contents/Resources/app.asar.unpacked"
H="/path/to/test/copied-data"
python3 scripts/deep.py --bundle "$B" --home "$H" --backup-root "$H/backups"
```

- **分段精简**　先看预览。可选的 [`--lean` 规则](scripts/lean.py) 还会调整技能匹配、自动化说明、失败处理、市场和货币默认值。只想缩短原文时不要加它。确认目标和行为后，给同一命令追加 `--apply`。写入前检查版本、整份模板摘要和编译结果。有改动候选时，预览和写入都需要可用的 Node.js 和应用自带的 Nunjucks 模板引擎。预览有差异不表示通过了写入检查。
- **整份重放**：见下节。不要和分段精简混用，旧配置可能覆盖刚精简的模板。
- **恢复**：记下每次写入输出的备份目录。运行 `python3 scripts/slim.py restore "/path/to/backup"`，按时间从新到旧，每次撤销一次写入。只用可信备份，恢复按清单里的原路径操作，`--bundle` 和 `--home` 不会重定向它。冲突项保留现状，退出码为 1。写入或恢复后重启应用，新开会话核验。

## 个人配置能改哪些地方？

| 处 | 位置 |
| --- | --- |
| 应用包 | `app.asar.unpacked/cli/product.json` 的 `prompts[]`；`resources/templates/**/*.tpl`；`resources/plugins/workbuddy-builtin/{welcomemode,prompt-common,interactionmode}/**` 下的片段 |
| 插件缓存 | `~/.workbuddy/plugins/cache/workbuddy-builtin/<插件>/<版本目录>/`（优先匹配应用版本，无匹配时警告并选最近修改的目录，遇到警告先检查目标） |
| 市场目录 | `~/.workbuddy/plugins/marketplaces/workbuddy-builtin/` |
| 产品配置缓存 | `~/.workbuddy/cache/acc-product-config-v3*.json`、`conversation-product-spill/*.json`（嵌着 prompts 副本，按名字同步替换） |
| 个人文件 | `~/.workbuddy/user-*-personal/USER.md`，以及 `settings.json` 的 `skillOverrides`（只合并这一个键）。手工放进配置的 SOUL.md、IDENTITY.md 也会写入各个人目录 |

## 手动整份重放

`slim.py` 的全局参数放在子命令前。下例沿用上面的副本路径。只用自己审过的配置。手动重放默认不限制版本，正式写入示例加了 `--require-version`，配置的 `meta.json` 缺版本或版本不符时退出码为 4。此检查不验证插件缓存版本。即使同版本，也要核对新版原文、个人配置和原版备份。

```sh
slim_copy() {
  python3 scripts/slim.py --bundle "$B" --home "$H" --backup-root "$H/backups" "$@"
}
slim_copy scan --profile profile
slim_copy apply --profile profile --dry-run
```

确认范围后再执行：

```sh
slim_copy apply --profile profile --require-version
slim_copy verify --profile profile --json
```

第一次建配置时，先手工精简副本，再用 `slim_copy capture --profile profile` 保存到新目录。已有按绝对路径镜像的原版备份时，可追加 `--baseline "/path/to/backup"` 筛选变动的模板和提示词。个人文件和设置仍要单独检查。不要覆盖仍在用的旧配置。

### 子命令

- `scan`：列出常用模板、片段和每个 prompt 的字符数；给了 `--profile` 就标出 一致 / 待重放 / 未审 / 保留原样。
- `capture`：把当前状态存成配置目录（见下）。必留清单 `required.txt` 已存在时不覆盖，保留你的手改。
- `apply`：内容相同的跳过；要改的先整批备份再写入；最后报告已改、配置里有但当前版本找不到目标的、当前版本有但配置里没有的（未审）。
- `verify` 有四项检查。校验失败会返回非零退出码。
  1. 试编译常规清单中的模板、片段及产品配置和缓存中的提示词，检查 `include` 引用。不含 `deep.py` 额外发现的候选文件。优先用应用自带的 Nunjucks。找不到 Node.js 时只能检查标签配对。
  2. 逐项检查 `required.txt` 里列出的必留内容。
  3. 比对个人配置与当前安装，列出差异。
  4. 读取数据目录 `traces` 里的最近生成记录，报告系统消息字符数。检查系统消息和第一条用户消息的 `user-context` 块中是否还有原版特征串。SOUL.md 等身份文件会注入这个块。样本缺失、过期或截断时，无法确认新会话是否生效。
- `restore`：按备份目录里的 `manifest.json` 只还原仍与精简结果一致的文件（包括删除未再改动的新增文件）。冲突项保留现状并列出路径，其他项照常处理，存在冲突时退出码为 1。

### 配置目录

```
profile/
  meta.json                         capture 记录的应用版本等信息
  bundle/<相对应用包的路径>          文本文件，按「处 + 与版本无关的路径」存放
  cache/<插件名>/<版本目录内的路径>   不含版本目录名，换版本也能对上
  market/<相对市场目录的路径>
  prompts.json                      product.json 的 prompt：名字 -> 文本
  skill-overrides.json              settings.json 的 skillOverrides
  USER.md                           个人工作区的 USER.md
  required.txt                      必须保留的变量名或 <标签>，capture 自动生成初始值，可手改
  kept.txt                          （可选）审过、决定保留原样的项
  markers.txt                       （可选）verify 额外检查的特征串，一行一个
```

配置目录里是你自己精简后的文本，可能含有个人信息和原版提示词的片段，所以仓库默认忽略 `profile/`，请不要提交。格式示例见 `profile.example/`。

## 自动重放（仅供已审定的固定版本参考，未安装）

`scripts/watch-update.sh` 依次跑 `apply`、`verify`，再用 `osascript` 发一条通知（「已重放，请重启 WorkBuddy 生效」或「验证失败，看日志」）。`scripts/com.local.workbuddy-prompt-slim.plist.template` 是对应的 launchd 模板，用 `WatchPaths` 监视 `Info.plist`（升级）和 `~/.workbuddy/settings.json`（作者实测：应用启动时会把 skillOverrides 改回默认）。后台固定使用 `--require-version`，跨版本不会自动重放。仓库里只有模板，不会替你安装。想启用的话：

```bash
mkdir -p ~/Library/LaunchAgents
sed -e "s#__SCRIPT__#$PWD/scripts/watch-update.sh#" \
    -e "s#__PROFILE__#$PWD/profile#" \
    -e "s#__HOME__#$HOME#" \
    scripts/com.local.workbuddy-prompt-slim.plist.template \
    > ~/Library/LaunchAgents/com.local.workbuddy-prompt-slim.plist
mkdir -p ~/.workbuddy-slim/logs
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.local.workbuddy-prompt-slim.plist
```

停用：`launchctl bootout gui/$(id -u)/com.local.workbuddy-prompt-slim`。日志在 `~/.workbuddy-slim/logs/`。

## 风险

- **后台可能只写入一部分。** 作者实测，macOS 的「App 管理」权限曾阻止后台修改应用包，用户目录的改动却已经写入。遇到权限错误先对照日志和备份清单，不要给通用脚本解释器开放整机应用管理权限。
- 应用升级后，先启动一次生成新版插件缓存，再退出、比对。旧版缓存回退警告和缺失目标都值得复查。
- 保留 `app.asar` 本体及其完整性校验。默认写入目标位于 `app.asar.unpacked` 和 `~/.workbuddy`。备份、快照和个人配置单独存放。
- **改完必须完全退出并重启 WorkBuddy**：`product.json` 只在启动时读入内存，不重启就仍是旧提示词。
- 不能把 SOUL.md、IDENTITY.md 清空：内容为空会被应用重建成默认模板，写一行最小内容。
- 删除「环境事实」类字段（工作目录、是否 Git 仓库等）之前要确认，`required.txt` 就是用来兜这个底的。
- 两种应用操作都先备份目标文件，但备份只覆盖被改动的文件；批量同步 `conversation-product-spill` 时备份会比较大。

## 历史记录 · WorkBuddy 5.9.3

作者自己的实测（WorkBuddy 5.9.3）：主会话系统提示词从约 19,600 字符压到约 550 字符；另外每次会话会整份注入 SOUL.md、IDENTITY.md 两份默认人格模板（约 2,600 字符），技能列表里也混着几十个推荐、引导类内置技能。这是旧版的个人用法，和上面 5.13.2 的单份模板统计口径不同。

<!-- skill-support -->
<a id="skill-help"></a>

## 联系与反馈

> 我在用[错误乱码](https://github.com/ruodou233#找到我)免费分享的「[WorkBuddy 提示词精简](https://github.com/ruodou233/workbuddy-prompt-slim)」。有建议、需要帮助，或者想定制新功能，都可以让 AI 帮你[反馈](https://github.com/ruodou233/workbuddy-prompt-slim/issues/new)或提交 PR。

<details>
<summary>联系方式和更新设置</summary>

小红书「错误乱码」 · 微信公众号「能工智人错误乱码」 · B 站「若逗道人」

模型或外部服务可能另行收费。

[版本](https://github.com/ruodou233/workbuddy-prompt-slim/tags) · [更新说明](https://github.com/ruodou233/workbuddy-prompt-slim/releases)　发现新版时，助手会简述变化，问你要不要更新。平时不额外提示版本。想自动检查，可以告诉助手“以后用时帮我查新版”。说“不再提示和检查”即可关闭。支持 Python 3.9+ 的助手可在技能目录运行 `python3 -I scripts/skill_update.py --online`，读取 GitHub 公开版本清单，缓存 24 小时。GitHub 能看到请求来源。脚本不上传对话或本地文件，也不自动安装。

</details>
<!-- /skill-support -->

## 许可

MIT，见 `LICENSE`。本项目与腾讯无关。完整模板从本机安装中读取，仓库不分发整套模板。
