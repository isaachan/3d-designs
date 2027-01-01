---
name: alphabet-sentence
description: 按英文句子生成 3D 打印字母盘：统计句子中 A–Z 与撇号的用量，用内置字母网格拼出可直接在 Bambu Studio 打开、切片打印的 3MF。Use when the user wants to 3D print a sentence, phrase, name or word as individual letters, or mentions 字母盘、拼字、字母 3MF、Alphabet.3mf、sentence/word letter plate。
---

# 句子字母盘

把一句英文变成一个打印工程：统计每个字母需要几个，从内置的 26 个字母网格（15×15 mm 正面、源厚 5 mm，MakerWorld「字母表」by Toxvaerd，CC-BY）里复制对应字母，**按句子/歌词中出现的先后顺序**排成网格，写出**一个包含多盘**的 Bambu Studio 3MF（默认每盘约 30 个字符、成品厚 2.5 mm）。空格和忽略字符不占位，所以打印出来可以顺着摆放顺序直接取用。撇号 `'` 由脚本生成（原字母表没有）。

## 触发场景

- 用户想打印一句话、短语、名字、单词的字母件，例如「把 I've seen you here 做成字母打印盘」
- 用户提到字母盘、拼字、字母 3MF、Alphabet.3mf、句子字母

不适用：需要数字或 A–Z 以外的字符；需要拼成整块铭牌（本技能输出的是分离的字母件）。

## 先确认打印机

**运行前必须确认打印机**。用户没明确说机型时，用 question 工具问一句，选项按顺序：

1. `X2D（默认）` —— Bambu Lab X2D 0.4 喷嘴
2. `P1S` —— Bambu Lab P1S 0.4 喷嘴
3. 其他机型 —— 请用户给一份 Bambu Studio 的 `project_settings.config` JSON 路径

用户说「默认 / 都行 / 直接生成」时用 X2D。打印机只影响工程里的机器/工艺/耗材配置（`Metadata/project_settings.config`），不影响字母网格本身。

## 用法

```sh
cd <3d-designs 仓库>/alphabet-sentence
python3 gen.py "I've seen you here" -o <目标目录>/ive-seen-you-here.3mf --printer x2d
```

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `-o/--output` | `<句子>.3mf`（当前目录） | 输出路径，建议显式指定到用户目录 |
| `--printer` | `x2d` | 打印机预设：`x2d` / `p1s`，或直接给 `project_settings` JSON 路径 |
| `--spacing` | `20` mm | 字母格距；字母本体 15 mm |
| `--columns` | 自动 | 每行个数，默认按总件数取近似方形 |
| `--per-plate` | `30` | 每盘字母数；按单词边界自动切盘，写进同一个 3MF 的多个 plate。`0` 表示全部放一盘 |
| `--base` | 内置 `assets/alphabet-base.3mf`（缺失时用 `~/Downloads/Alphabet.3mf`） | 字母网格来源 |

执行后脚本会打印用件清单、打印机、每盘内容和输出绝对路径，把这份清单和路径回报给用户。脚本自动分盘，只输出一个 3MF，不要拆成多个文件。

## 统计规则

- 大小写统一按大写统计；`'` `’` `‘` `` ` `` 统一按撇号计。
- 只保留 **A–Z 和撇号**；空格不计，其他标点/数字/中文忽略并在终端提示。
- 字母按句子中出现的先后顺序摆放（从左到右、从上到下），同一字母的多次出现各自占位，不合并、不排序。
- 3MF 里每个字符是独立对象，名称带全局序号（如 `001 K`、`002 I`），Bambu Studio 的对象列表顺序与输入文本一致，不再是 A→Z。
- 成品厚度固定 **2.5 mm**：源字母网格厚 5 mm，实例在 Z 轴缩放 0.5；撇号也缩到 2.5 mm。
- **默认每盘约 30 个字符（建议 28–35）**，超出就按句子顺序拆盘，见「分盘」。
- 板尺寸和排除区自动按所选打印机预设读取：X2D 为 256×256 mm、无排除区；P1S 为 256×256 mm、前左 18×28 mm 排除区。超出板面或压到排除区时脚本警告，按「分盘」处理。

## 分盘（每盘约 30 个字符）

**硬性约束：默认每盘 28–35 个字符，不要因为板面放得下就拼成大盘。** 即使 256×256 板理论能放 90–110 件，也应拆到每盘 30 件左右，方便取用和对齐歌词。

1. 脚本默认 `--per-plate 30`，按句子/歌词顺序、以单词边界自动切盘，把每盘写进**同一个 3MF 的不同 plate**（`plater_id` 1..N），不要拆成多个文件。
2. 切点优先落在空格或行尾，不拆单词；某盘因长单词略超 35 件可以接受。
3. 需要调整时改 `--per-plate`（例如 25 或 33）；只有用户明确要求大盘时才用 `--per-plate 0`。
4. 单盘放不下时用 `--spacing` 收紧到 17–18 mm，但字母本体 15 mm，间距不要低于 16 mm。
5. 切片验证一次即可覆盖所有盘（`--slice 0`），产物应包含 `plate_1.gcode`…`plate_N.gcode`；按盘号顺序取件即原句顺序。

经验容量（仅作上限参考）：X2D / P1S 的 256×256 板，20 mm 间距、10 列时大约能放 90–110 件字母。

## 字母映射（勿改）

原字母表 26 个网格为 `3D/Objects/object_N.model`，没有可靠的字母命名（内置工程的 K/N 标签是反的）。下表已按字母截面几何逐件核对：`object_11` 是 N、`object_14` 是 K。脚本按此映射复制：

| 字母 | 文件 | 字母 | 文件 | 字母 | 文件 | 字母 | 文件 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | object_19 | H | object_21 | O | object_25 | V | object_7 |
| B | object_1 | I | object_15 | P | object_10 | W | object_4 |
| C | object_18 | J | object_22 | Q | object_26 | X | object_6 |
| D | object_12 | K | object_14 | R | object_9 | Y | object_5 |
| E | object_17 | L | object_23 | S | object_2 | Z | object_24 |
| F | object_20 | M | object_13 | T | object_8 | | |
| G | object_16 | N | object_11 | U | object_3 | | |

## 撇号

宽 3.03 mm（与字母 I 同宽）× 高 6 mm × 深 2.5 mm（与字母同厚），位于 15 mm 单元上部，底面与其他字母平齐。样式是竖直细条（用户确认过的默认）。

## 验证

- 结构自检：生成后用 `unzip -l` 确认 `Metadata/project_settings.config`、`Metadata/model_settings.config`、`3D/3dmodel.model`、每个用到的 `3D/Objects/*.model` 都在；多盘时 `model_settings.config` 里应有对应数量的 `<plate>`。
- 有 Bambu Studio 时建议实际切片验证（macOS，约 1 分钟）：

```sh
/Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice 0 --export-3mf /绝对路径/校验.3mf /绝对路径/输出.3mf
```

切片成功（退出码 0 且产物里有 `Metadata/plate_1.gcode`…`plate_N.gcode`）即说明摆放、网格和打印设置都被接受。注意 `--export-3mf` 必须用绝对路径，相对路径会静默不产出。
或用 `--info` 快速检查网格，应全部 `manifold = yes`。

已知基线（X2D，PLA，成品厚 2.5 mm）：
- `"I've seen you here"` = 15 件（E×5、H/I/N/O/R/S/U/V/Y/撇号各 1），约 3.8 g、11 分钟；
- 《Girls Got Rhythm》五段歌词 = 92 件；按 5 mm 版（48.9 g、2 小时 27 分）约减半估算为 25 g、1 小时 15 分，未逐盘复测；
- 「Kick You When You're Down」整段歌词 = 128 件、4 盘（29/34/35/30 件），约 33.4 g、1 小时 39 分。

X2D 预设切片的结束 G 代码会打印两条 `Invalid T command (T65279/T65535)` 告警，这是该机型的 AMS 退料指令，参考工程同样出现，不影响结果（退出码 0 即正常）。

## 回报格式

向用户简要说明：用件清单（`E ×5 …`）、版面顺序（`I V E S E E N …`）、每盘件数和内容、唯一的输出 3MF 路径；如做了切片验证，附上总件数/耗材/时间。不要贴大段 XML 或完整日志。

## 依赖与许可

- 仅需 Python 3 标准库；Bambu Studio 只用于可选的切片验证。
- 本技能目录位于 3d-designs 仓库内，未注册为全局技能；如需 opencode 自动加载，可在配置的 `skills.paths` 里加上该目录。
- 内置字母网格来自 MakerWorld「字母表」（Designer: Toxvaerd，License: CC-BY），再分发请保留归属；生成文件头部的 Title/Description 已包含说明。
- 内置打印机预设：X2D（`assets/settings-x2d.json`）由 Bambu Studio 02.09 的「Bambu Lab X2D 0.4 nozzle」+「0.20mm Standard @BBL X2D」+ Bambu PLA Basic 生成，并补喷嘴运行期字段；P1S（`assets/settings-p1s.json`）取自原 Alphabet 工程。两者均为 PLA、0.2 mm 层高、2 层墙、15% 填充。
- 自定义打印机 JSON 必须自洽：脚本会校验 `filament_colour` 与 `filament_extruder_variant` / `filament_self_index` 的长度（长度不一致时 GUI 打开会报 `Invalid configuration file`，CLI 切片却可能通过）。
