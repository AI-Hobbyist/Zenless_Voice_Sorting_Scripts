## 手动整理和索引迁移 — IN_PROGRESS
用户确认三套整理脚本采用相同的子命令。首次 PCK 导出并分类成功后记录实际目录。手动整理 ？？？ 后可用 index 更新本次扫描到的角色和分类，保留历史记录。classify 单独处理已导出文件。两个子命令只需根目录与语言。
独立功能验证后再将语音索引和整理索引换为带中文表头的 XLSX，验证回读后移除对应 JSON。游戏源数据和诊断报告不改。

### 独立整理命令 — COMPLETED
main，sort_voices.py、sorted_index.py、README.md 和本记录。首次导出按语言补录新文件，手动 index 更新已有记录，classify 只在当前角色目录中移动成对文件。按阶段提交并推送至 origin/main，核验远端后继续 XLSX 迁移。
PASS 中文实包测试副本导出 151 对，保留 0 条旧目录记录。实测首次写入、手动改目录、原包复用、同名冲突、语言隔离、FLAC/WAV 和缺少配对，Ruff 通过。测试目录未写入正式索引。日志见 Game_Voice_Index_Creator/Index_Creator/StarRail/3.1/refs/index-fields/commands/Zenless 下的 build.log 与 sort.log。原有未跟踪项不提交。
