# Git 提交说明命名规则

## 默认语言

- 文档默认使用中文，方便阅读。
- Git commit message 按下面的命名规则填写；用户指定了 message 时，原样使用用户指定的文本。

## 何时添加提交记录

当用户要求添加、提交或推送工作时：

0. 先检查下方表格。若某行已有 `Message`，但 `Commit` 或 `Date` 为空，先查询 GitHub 目标分支的最新历史。只有确认该提交已在远端分支中，才补齐哈希和日期。若仅在本地提交、尚未推送，或无法核实远端状态，保持该行不变。
1. 独立程序，或与 Godot 游戏场景编程无关的工作，按项目或功能名命名，使用标题式大小写或连写名称，例如 `Stargrid`、`RoadForge`、`AlpineForge`。
2. 用户指定了 commit message 时使用指定文本。否则，Godot 游戏场景编程工作按基础字面意思用英文描述功能，例如 `Vehicle Motor Curve Fundamentals`。
3. 每次都要把 commit message 加入下方表格的 `Message` 栏。提交前 `Commit` 和 `Date` 可以留空。
4. （可选）推送后按第 0 条核实 GitHub 记录，使用已确认提交的短哈希和制作日期补齐表格。不得猜测哈希或日期。
5. 无论用户要求 include 或 ignore 哪些文件，提交时始终包含 `namingrule.md`。其他文件仍按用户指定的范围处理。

提交记录按时间倒序排列。新提交先记录消息，哈希和日期留空，后续按第 0 条补齐。

## 提交记录

| Commit | Date | Message |
| --- | --- | --- |
|  |  | Vehicle Tokyo Drift |
| `cabbd76` | 2026-12-26 | Stargrid 4.0 TwinTurbo |
| `ba21a6e` | 2026-12-26 | Vehicle Air Resistance, Resize and Extra Details |
| `de05581` | 2026-12-25 | naming rule update |
| `ad95614` | 2026-12-25 | Vehicle Commit Naming Rule Update |
| `a119d9c` | 2026-12-24 | Vehicle Motor Curve Fundamentals |
| `d18e8f9` | 2026-12-24 | Vehicle Moving Fundamentals |
| `324bed7` | 2026-12-23 | idk what this is |
| `d74062b` | 2026-12-23 | AlpineForge |
| `81d24fb` | 2026-12-23 | RoadForgeFix |
| `d7e78b1` | 2026-12-23 | Blockforge 2.0 |
| `32863d7` | 2026-12-23 | RoadForge |
| `d38cdd5` | 2026-12-23 | AlpineForge |
| `06ca494` | 2026-12-23 | stargrid 2 |
| `d554e89` | 2026-12-16 | IronShell |
| `ab032b7` | 2026-12-16 | Blockforge |
| `dff2508` | 2026-12-15 | Stargrid |
| `2cd19a5` | 2026-12-10 | basic x7 stuff |
| `a30dbed` | 2026-11-11 | Initial commit |
