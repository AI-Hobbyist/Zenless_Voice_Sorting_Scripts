"""Export indexed Zenless Zone Zero PCK voices as FLAC + UTF-8 LAB pairs."""

import argparse
import json
import logging
import os
import re
import struct
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from functools import partial
from multiprocessing import Pool
from pathlib import Path

from tqdm import tqdm

from libs import sorted_index
from libs.index_xlsx import read_voices

logger = logging.getLogger(__name__)
progress = partial(tqdm, file=sys.stdout, dynamic_ncols=True)
ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / "tools"
FULL = Path("ZenlessZoneZero_Data/StreamingAssets/Audio/Windows/Full")
LANGUAGES = ("Cn", "En", "Jp", "Kr")
BATCH = 256
VARIABLE = re.compile(r"\{[^{}]+\}|%(?:\d+\$)?[sdif]|\$[A-Za-z_]\w*")
MARKUP = re.compile(
    r"</?(?:color|size|ruby|rt|i|b|u|s|strong|em|span|font)(?:[=\s][^>]*)?/?>",
    re.IGNORECASE,
)
BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)
RUBY = re.compile(r"<ruby(?:\s[^>]*)?>(.*?)</ruby\s*>", re.IGNORECASE | re.DOTALL)
ANNOTATION = re.compile(r"<(rt|rp)(?:\s[^>]*)?>.*?</\1\s*>", re.IGNORECASE | re.DOTALL)


def clean_text(text):
    text = RUBY.sub(lambda match: ANNOTATION.sub("", match[1]).strip(), text)
    text = ANNOTATION.sub("", text)
    return MARKUP.sub("", BREAK.sub("\n", text))


def category(text):
    visible = clean_text(text)
    if VARIABLE.search(visible):
        return "带变量语音"
    if not any(ch.isalnum() for ch in visible):
        return "其他语音"
    return ""


def safe_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).rstrip(" .")
    if not name:
        raise ValueError("Empty or unsafe speaker name")
    if re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?", name, re.IGNORECASE):
        name = "_" + name
    return name


def read_exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError(f"Short read in {stream.name}")
    return data


def bank_media(stream, start, length, wanted):
    stream.seek(start)
    end = start + length
    entries = []
    payload = None
    while stream.tell() < end:
        tag, size = struct.unpack("<4sI", read_exact(stream, 8))
        stop = stream.tell() + size
        if stop > end:
            raise ValueError(f"Invalid BNK chunk in {stream.name}")
        if tag == b"DIDX":
            entries = list(struct.iter_unpack("<3I", read_exact(stream, size)))
        elif tag == b"DATA":
            payload = stream.tell(), size
        stream.seek(stop)
    for media, offset, size in entries:
        if media in wanted:
            if not payload or offset + size > payload[1]:
                raise ValueError(f"Invalid bank media {media} in {stream.name}")
            for key in wanted[media]:
                yield key, payload[0] + offset, size


def locations(pack, external_ids, banks):
    length = pack.stat().st_size
    with pack.open("rb") as stream:
        magic, size, version, langs, bank_size, media, ext = struct.unpack(
            "<4s6I", read_exact(stream, 28)
        )
        if magic != b"AKPK" or version != 1 or size + 8 > length:
            raise ValueError(f"Unsupported PCK header in {pack}")
        if banks:
            stream.seek(28 + langs)
            (count,) = struct.unpack("<I", read_exact(stream, 4))
            if bank_size != 4 + count * 20:
                raise ValueError(f"Invalid bank table in {pack}")
            table = read_exact(stream, count * 20)
            for bank, block, n, offset, _ in struct.iter_unpack("<5I", table):
                if bank in banks:
                    if block * offset + n > length:
                        raise ValueError(f"Invalid bank bounds in {pack}")
                    yield from bank_media(stream, block * offset, n, banks[bank])
        stream.seek(28 + langs + bank_size + media)
        (count,) = struct.unpack("<I", read_exact(stream, 4))
        if ext != 4 + count * 24 or stream.tell() + count * 24 != size + 8:
            raise ValueError(f"Invalid external table in {pack}")
        for number, block, n, offset, _ in struct.iter_unpack(
            "<Q4I", read_exact(stream, count * 24)
        ):
            if number in external_ids:
                if block * offset + n > length:
                    raise ValueError(f"Invalid WEM bounds in {pack}")
                yield external_ids[number], block * offset, n


def plan(folder, records, lang):
    banks = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    external = {}
    for key, row in records.items():
        if re.fullmatch("[a-f0-9]{16}", key):
            external[int(key, 16)] = key
        elif re.fullmatch("[a-f0-9]{8}", key):
            indexed_lang, pack, bank, media = row["path"].split("/")
            if indexed_lang != lang:
                raise ValueError(row["path"])
            banks[pack][int(Path(bank).stem)][int(Path(media).stem)].append(key)
        else:
            raise ValueError(f"Invalid index ID {key}")
    found = {}
    packs = sorted(folder.glob("*.pck"))
    if not packs:
        raise FileNotFoundError(f"No PCK files in {folder}")
    for pack in progress(packs, desc=f"{lang} 扫描 PCK", unit="包"):
        for key, pos, size in locations(pack, external, banks.get(pack.name)):
            if key in found:
                previous, start, n = found[key]
                with previous.open("rb") as left, pack.open("rb") as right:
                    left.seek(start)
                    right.seek(pos)
                    if n != size or read_exact(left, n) != read_exact(right, size):
                        raise ValueError(
                            f"Conflicting PCK data for {key} in {previous} and {pack}"
                        )
            found[key] = pack, pos, size
    return found


def extract(task):
    pack, items, temp = task
    with pack.open("rb") as stream:
        for pos, size, key in sorted(items):
            stream.seek(pos)
            data = read_exact(stream, size)
            if not data.startswith(b"RIFF"):
                raise ValueError(f"Invalid WEM {key} in {pack}")
            (temp / (key + ".wem")).write_bytes(data)
    return len(items)


def run_tool(args, temp):
    result = subprocess.run(
        args, check=False, cwd=temp, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    if result.returncode:
        raise RuntimeError(f"{args}: {result.stderr.decode(errors='replace')[-1000:]}")


def convert(task):
    key, temp = task
    wem = key + ".wem"
    wav = key + ".wav"
    flac = key + ".flac"
    run_tool([TOOLS / "vgmstream-cli.exe", "-i", "-o", wav, wem], temp)
    run_tool(
        [
            TOOLS / "ffmpeg.exe",
            "-nostdin",
            "-v",
            "error",
            "-i",
            wav,
            "-c:a",
            "flac",
            "-compression_level",
            "12",
            "-threads",
            "1",
            flac,
        ],
        temp,
    )
    with (temp / flac).open("rb") as stream:
        if read_exact(stream, 4) != b"fLaC" or (temp / flac).stat().st_size <= 42:
            raise ValueError(f"Invalid FLAC for {key}")
    (temp / wem).unlink()
    (temp / wav).unlink()
    return key


def write_lab(key, original, target, temp):
    text = clean_text(original)
    lab = target.with_suffix(".lab")
    staged = temp / (key + ".lab")
    staged.write_bytes(text.encode("utf-8"))
    staged.replace(lab)
    if text != original:
        logger.info(
            "清理标签 ID=%s 文件=%s 原文=%r 清理后=%r", key, lab, original, text
        )


def organize(key, text, target, temp):
    flac = key + ".flac"
    target.parent.mkdir(parents=True, exist_ok=True)
    (temp / flac).replace(target.with_suffix(".flac"))
    write_lab(key, text, target, temp)


def export(folder, output, records, pool, lang, temp, routes):
    logger.info("%s 扫描 %s，索引 %d 条", lang, folder, len(records))
    found = plan(folder, records, lang)
    missing = sorted(records.keys() - found.keys())
    report = output / f"{lang}_missing.json"
    report.write_text(json.dumps(missing, indent=2) + "\n", encoding="utf8")
    jobs = []
    counts = Counter()
    updated = 0
    used = set()
    for key in progress(sorted(found), desc=f"{lang} 核对输出", unit="条"):
        row = records[key]
        group = category(row["text"])
        stem = sorted_index.routed_stem(safe_name(Path(row["path"]).stem), key, routes)
        corrected = routes.get(stem + ".lab", "").replace("\\", "/").partition("/")[0]
        dest = output / lang / safe_name(corrected or row["name"]) / group
        counts[group or "普通语音"] += 1
        target = dest / (stem + ".wem")
        if target in used:
            target = dest / f"{stem}__{key}.wem"
            if target in used:
                raise ValueError(f"Duplicate output name: {target}")
        used.add(target)
        flac = target.with_suffix(".flac")
        lab = target.with_suffix(".lab")
        if flac.is_file() and flac.stat().st_size > 42 and lab.is_file():
            with flac.open("rb") as stream:
                if stream.read(4) == b"fLaC":
                    existing = lab.read_bytes()
                    if existing == clean_text(row["text"]).encode("utf8"):
                        continue
                    if existing == row["text"].encode("utf8"):
                        write_lab(key, row["text"], target, temp)
                        updated += 1
                        continue
        jobs.append((key, row["text"], target))
    summary = (
        f"{lang} 匹配 {len(found)}，缺失 {len(missing)}，跳过 {len(found) - len(jobs) - updated}，"
        f"仅更新台本 {updated}，待转码 {len(jobs)}，{dict(counts)}"
    )
    print(summary, flush=True)
    logger.info(summary)
    if not jobs:
        return len(missing)
    options = {"total": len(jobs), "unit": "条"}
    with (
        progress(desc=f"{lang} 解包 WEM", **options) as extracted,
        progress(desc=f"{lang} 转码 FLAC", **options) as encoded,
        progress(desc=f"{lang} 整理 FLAC + LAB", **options) as sorted_files,
    ):
        for first in range(0, len(jobs), BATCH):
            batch = jobs[first : first + BATCH]
            groups = defaultdict(list)
            for key, _, _ in batch:
                pack, pos, size = found[key]
                groups[pack].append((pos, size, key))
            tasks = (
                (p, items[i : i + 16], temp)
                for p, items in groups.items()
                for i in range(0, len(items), 16)
            )
            for n in pool.imap_unordered(extract, tasks):
                extracted.update(n)
            pending = {key: (text, target) for key, text, target in batch}
            for key in pool.imap_unordered(convert, ((k, temp) for k in pending)):
                encoded.update()
                organize(key, *pending[key], temp)
                sorted_files.update()
            logger.info(
                "%s 解包、转码、整理完成 %d/%d", lang, first + len(batch), len(jobs)
            )
    return len(missing)


def language(value):
    aliases = {"chs": "Cn", "zh-cn": "Cn", "en-us": "En", "ja-jp": "Jp", "ko-kr": "Kr"}
    return aliases.get(value.lower(), value.capitalize())


def inputs(parser, folder, requested):
    if (folder / FULL).is_dir():
        folder = folder / FULL
    subdirs = {lang: folder / lang for lang in LANGUAGES if (folder / lang).is_dir()}
    if subdirs:
        selected = list(dict.fromkeys(requested or subdirs))
        for lang in selected:
            if lang not in subdirs or not any(subdirs[lang].glob("*.pck")):
                parser.error(f"No PCK files in {folder / lang}")
        return {lang: subdirs[lang] for lang in selected}
    if not any(folder.glob("*.pck")):
        parser.error(f"No PCK files in {folder}")
    inferred = language(folder.name)
    selected = list(dict.fromkeys(requested or [inferred]))
    if len(selected) != 1 or selected[0] not in LANGUAGES:
        parser.error("A flat PCK directory requires a single --lang Cn, En, Jp or Kr")
    if inferred in LANGUAGES and inferred != selected[0]:
        parser.error(f"Language {selected[0]} does not match folder {folder.name}")
    return {selected[0]: folder}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pck-dir",
        "--audio",
        type=Path,
        help="PCK 所在目录、Full 目录或 Audio 根目录",
    )
    parser.add_argument("--output", "-o", type=Path, help="PCK 导出目录")
    parser.add_argument(
        "--lang",
        nargs="+",
        choices=LANGUAGES,
        type=language,
        help="可指定多种语言，默认处理发现的语言目录",
    )
    parser.add_argument(
        "--jobs",
        "-j",
        type=int,
        default=os.cpu_count() or 1,
        help="并行进程数，默认使用 CPU 逻辑核心数",
    )
    sorted_index.add_commands(parser, LANGUAGES, language)
    args = parser.parse_args()
    if args.command:
        folder = args.root.resolve() / args.lang
        if not folder.is_dir():
            parser.error(f"找不到对应的语言目录 {folder}")
        if args.command == "index":
            sorted_index.record(folder, args.lang)
        else:
            sorted_index.classify(
                folder, lambda lab: category(lab.read_text(encoding="utf-8-sig"))
            )
        return
    if args.pck_dir is None or args.output is None:
        parser.error("导出语音需要 --pck-dir 和 --output")
    if args.jobs < 1:
        parser.error("--jobs must be a positive integer")
    for tool in ("vgmstream-cli.exe", "ffmpeg.exe"):
        if not (TOOLS / tool).is_file():
            parser.error(f"Missing {TOOLS / tool}")
    folders = inputs(parser, args.pck_dir.resolve(), args.lang)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    log_path = output / "sort.log"
    logging.basicConfig(
        filename=log_path,
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    print(f"日志 {log_path}", flush=True)
    logger.info("开始整理 语言=%s 进程=%d FLAC=12", list(folders), args.jobs)
    missing = 0
    print(f"并行进程数 {args.jobs}，FLAC 压缩等级 12", flush=True)
    with (
        tempfile.TemporaryDirectory(dir=output, prefix=".wem-") as work,
        Pool(processes=args.jobs) as pool,
    ):
        for lang, folder in folders.items():
            routes = sorted_index.read_routes(lang)
            records = read_voices(ROOT / "Indexs" / f"{lang}.xlsx")
            try:
                missing += export(
                    folder, output, records, pool, lang, Path(work), routes
                )
                sorted_index.record(output / lang, lang, initial=True)
            except Exception:
                logger.exception("%s 整理失败", lang)
                raise
    logger.info("整理完成，缺失 %d 条", missing)
    print(f"完成，当前 PCK 未包含 {missing} 条索引，详见 *_missing.json。")


if __name__ == "__main__":
    main()
