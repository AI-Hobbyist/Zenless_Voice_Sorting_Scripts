# 绝区零语音整理

`sort_voices.py` 读取本仓库的 `Indexs` 和指定的 PCK，导出按语言、角色或 NPC 分组的 FLAC 与同名 UTF-8 台本。无需 BLK、TextMap 或索引生成工程。

请运行仓库根目录的 `sort_voices.py` 整理语音。`libs/` 存放脚本依赖，复制脚本时请保留该目录。

语音和整理索引只支持 XLSX。`Indexs` 中的语音表按顺序使用“语音键、角色、语音路径、语音文本”作为表头。语音键为文本，保留前导零。`Data/Sorted.xlsx` 使用“台本文件名、相对目录”两列。请保留表头及列序。

## 准备环境

使用 Windows、Python 3.10 或更高版本。在脚本所在目录安装 openpyxl 和 tqdm。仓库的 `tools` 目录已包含 `vgmstream-cli.exe`、配套 DLL、`ffmpeg.exe` 和其他音频工具。此脚本只调用前述两个可执行文件。

```powershell
python -m pip install -r requirements.txt
```

## 用法

直接指定存放 PCK 的中文文件夹，使用 8 个进程。

```powershell
python .\sort_voices.py --pck-dir "D:\Game\ZenlessZoneZero_Data\StreamingAssets\Audio\Windows\Full\Cn" --lang Cn --output "D:\ZZZ_Voices" -j 8
```

从包含 `ZenlessZoneZero_Data` 的根目录导出多种语言。也可以直接指定包含语言子目录的 `Full`。

```powershell
python .\sort_voices.py --pck-dir "D:\Game" --lang Cn En Jp Kr -o "D:\ZZZ_Voices"
```

| 参数 | 说明 |
|---|---|
| `--pck-dir` | 必填。仅使用同一版本的 PCK。自定义名称的单语言文件夹需显式指定一种语言。 |
| `--lang` | 支持 Cn、En、Jp、Kr 或 zh-cn、en-us、ja-jp、ko-kr，以空格分隔。省略时自动发现语言目录。 |
| `--output`、`-o` | 必填。不同游戏版本使用不同输出目录。 |
| `--jobs`、`-j` | 正整数，默认为 Python 报告的逻辑 CPU 数，脚本不设上限。解码器和编码器也会占用系统资源。 |

## 已导出文件的整理

首次成功导出到每个语言目录后，脚本将新台本的实际相对目录补入 `Data/Sorted.xlsx`，保留已有修正，并在该语言目录写入 `.sorted-indexed`。续跑不会重复记录。手动将 `？？？` 下的同名音频和 LAB 一起移到正确角色目录后，执行以下命令。`--root` 与导出时的 `--output` 相同，语言目录为 `Cn`。

```powershell
python .\sort_voices.py classify --root "D:\Voices" --lang Cn
python .\sort_voices.py index --root "D:\Voices" --lang Cn
```

- `classify` 可单独执行，只对角色目录直属的 LAB 和同名 FLAC 或 WAV 分子目录。保留当前角色、已有子目录和文件内容。音频缺失、同时存在两种音频或目标已存在时静默跳过。结束时汇总已完成的配对数和已跳过的台本数，无需移动的普通台词不计入这两项。
- `index` 可单独执行，递归扫描该语言的 LAB，把文件名和相对目录更新到整理索引，供后续导出复用。未扫描到的旧记录保留，同一文件名出现在多个目录时跳过并报告。
- 两个子命令都只需根目录和一种语言，不读取 PCK，不转码。只改了角色且不需要分子目录时，直接运行 `index`。

## 输出规则

- 普通台词写到 `输出目录/Cn/角色名/原文件名.flac` 和同名 `.lab`。取索引 `path` 的最后一段，只替换扩展名。例如 `…/772585910.wem` 导出为 `772585910.flac` 和 `772585910.lab`。同目录重名时，按索引 ID 升序保留第一条原名，后续追加 `__索引ID`。旧版按 ID 命名的输出不会自动迁移，建议另选空目录。
- 含 `{M#…}`、`{F#…}`、`{scenevar(CCode)}` 等变量时，放入角色目录下的 `带变量语音`。变量优先。
- 分类与写入台本前去掉颜色、字号、斜体等排版标签，保留正文、变量和换行。`<br>` 转成换行，`ruby` 只保留正文，移除 `rt`、`rp` 及其内容。例如 `<ruby><rt>Hive Lord</rt>Mother</ruby>` 输出 `Mother`。清理后只含标点、符号或空白的台词放入 `其他语音`。数字和文字均视作正文。
- 输出目录的 `sort.log` 以 UTF-8 追加运行参数、分类统计、批次进度、错误和每次清理的 ID、路径、原文与结果。旧台本与索引原文完全一致且 FLAC 通过基本检查时，只更新需要清理的台本。原始语音索引保持原样。
- 扫描 PCK 和内嵌 BNK，核对已有输出，然后每批最多 256 条，多进程提取 WEM、解码并以 FLAC 等级 12 编码，完成一条就整理一条。各阶段显示 tqdm 进度、速度和剩余时间。
- 同一输出目录再次执行时，已有 FLAC 文件头和大小通过基本检查且同名台本完全一致的条目会跳过。此检查不校验整个音频。临时文件放在输出目录，正常结束自动清理。
- 每种语言的缺失 ID 写入 `语言_missing.json`。仅提供部分包时只导出匹配的记录。3.4 实包核对结果如下。

| 语言 | 索引条数 | 可定位 | 缺失 |
|---|---:|---:|---:|
| Cn | 54,139 | 54,139 | 0 |
| En | 53,623 | 53,622 | 1 |
| Jp | 51,177 | 51,176 | 1 |
| Kr | 54,071 | 54,040 | 31 |
| 合计 | 213,010 | 212,977 | 33 |
