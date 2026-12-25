## 手动整理和索引迁移 — IN_PROGRESS
用户确认三套整理脚本采用相同的子命令。首次 PCK 导出并分类成功后记录实际目录。手动整理 ？？？ 后可用 index 更新本次扫描到的角色和分类，保留历史记录。classify 单独处理已导出文件。两个子命令只需根目录与语言。
独立功能验证后再将语音索引和整理索引换为带中文表头的 XLSX，验证回读后移除对应 JSON。游戏源数据和诊断报告不改。

### 独立整理命令 — COMPLETED
main，sort_voices.py、sorted_index.py、README.md 和本记录。首次导出按语言补录新文件，手动 index 更新已有记录，classify 只在当前角色目录中移动成对文件。按阶段提交并推送至 origin/main，核验远端后继续 XLSX 迁移。
PASS 中文实包测试副本导出 151 对，保留 0 条旧目录记录。实测首次写入、手动改目录、原包复用、同名冲突、语言隔离、FLAC/WAV 和缺少配对，Ruff 通过。测试目录未写入正式索引。日志见 Game_Voice_Index_Creator/Index_Creator/StarRail/3.1/refs/index-fields/commands/Zenless 下的 build.log 与 sort.log。原有未跟踪项不提交。

### 正式语音索引与手动目录迁移 — COMPLETED

main，bda8de0 的独立命令和生成器 e477c59 已发布并核验。本阶段提交推送 sort_voices.py、sorted_index.py、index_xlsx.py、requirements.txt、README.md、四语 Indexs 及新 Data/Sorted.xlsx，删除对应索引 JSON。音源索引和目录记录仅支持中文表头 XLSX。原先没有整理记录，发布的整理表仅带表头，首次成功导出后自动补录。
PASS 全部 213010 条记录的键、name、path、text 及顺序一致，保留 41 条 3.4.0 之外的历史补录。包含整理表的体积从 52438808 字节减至 20063559 字节，缩小 61.74%。Windows 实包导出 151 对，已在测试副本验证按规则分目录、首次生成、人工更新、旧角色复用、重名冲突、WAV 和语言隔离。Ruff 和工作簿检查通过，测试记录未写入发布表。
MANUAL/PENDING 四语本机 GPU 实包 ASR 抽查，中英规范化一致，日语、韩语各 1 条待听审，未自动更改字幕。记录见生成仓库 Index_Creator/ZenlessZeroZone/test_scripts/xlsx-acceptance。测试日志见同仓库 Index_Creator/StarRail/3.1/refs/index-fields/xlsx/Zenless 下的 build.log、sort.log、migration.log 和 verified.json。本阶段提交后核验 origin/main。原有未跟踪的 __pycache__ 保留。

### 辅助模块移入 libs — IN_PROGRESS

用户要求将依赖与可直接执行的脚本分开。移动 index_xlsx.py 和 sorted_index.py，保留现有入口及命令行参数。整理记录仍使用仓库根目录下的 Data/Sorted.xlsx。

### 依赖目录调整 — COMPLETED

main，sort_voices.py、README.md、交接记录及 libs 包。原入口和命令行参数保留，两个辅助模块移入 libs。Data/Sorted.xlsx、Indexs 和 tools 仍在仓库根目录。无正式索引改动。
PASS Windows 从仓库外执行，确认加载本地模块、读取完整中文索引，在隔离副本用真实 PCK 导出两对 FLAC 和 LAB，并验证首次记录、独立 classify、手动 index、保留旧目录记录和写入位置。Ruff 和 git diff --check 通过。日志在生成仓库 Index_Creator/StarRail/3.1/refs/index-fields/libs/Zenless。本提交推送并核验 origin/main，无其他实施步骤。原有未跟踪项保持不变。

### classify 静默跳过 — COMPLETED

按用户要求，classify 跳过时不再逐条显示路径，结束时汇总已完成的音频和台本对数、已跳过的台本数。保留分类规则和进度条，index 及导出不变。
main，libs/sorted_index.py、README.md 及本记录随本次提交推送，随后核对 origin/main。未改正式索引或音频。原有未跟踪项保留。
PASS Windows 原生 CLI 隔离对照、Ruff 和 git diff --check。缺音频、双音频、目标重名均无逐条输出，进度保留，文件内容和目录正确。空目录、无需移动和仅跳过也已核验。变量台词分类仍生效。日志见生成仓库 Index_Creator/Genshin/refs/classify-20261225/Zenless/build.log。无剩余开发步骤。

### Sorted.xlsx 只读保护 — COMPLETED

main 分支，README.md、libs/sorted_index.py、libs/index_xlsx.py 和本记录随本次提交推送。已有表禁止自动和手动写入，缺表才创建，建表目录需支持硬链接。PASS Windows 隔离 CLI 建表、手动及跨语言自动保护、重复发布拒绝、内容及修改时间核对、Ruff。日志在生成仓库 Index_Creator/Genshin/build.log。保留原有本地改动和未跟踪项，未操作正式数据。无剩余开发步骤。

### 手动补录问号角色 — COMPLETED

main 分支，README.md、libs/sorted_index.py、libs/index_xlsx.py 和本记录随本次提交推送。index 只用明确目录替换纯问号角色，自动记录保持只读。PASS Windows 隔离 CLI 补录两项、已知角色保护、冲突跳过、不追加、自动保护、Ruff 和 diff 检查。日志见生成仓库 Index_Creator/Genshin/build.log。保留原有工作区改动，正式数据未变，无剩余开发步骤。

### 分语言整理索引 — COMPLETED

main 分支，sort_voices.py、libs/sorted_index.py、README.md、Data/Sorted/ 四语表及本记录随本次提交推送。原共享表每份 0 条，四份与旧表逐字节一致。手动 index 按语言新增和替换，自动首次只补缺项，续跑尊重标记。PASS Windows 隔离 CLI、跨语言保护、首次记录函数、冲突及缺项保留、Ruff、diff 检查。日志见生成仓库 Index_Creator/Genshin/build.log。未重跑完整 PCK 转码。保留原有工作区改动，无剩余开发步骤。
