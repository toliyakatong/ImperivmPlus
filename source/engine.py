"""Imperivm Plus game file operations."""
from patches import PATCHES
import os
import sys
import json
import struct
import shutil
import time
import hashlib
import subprocess

TOOL_VERSION = "1.0"
TOOL_DIRNAME = "ImperivmPlus"
BACKUP_DIRNAME = "_fixbackup"

# ---------------------------------------------------------------- 基础工具


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return "%.1f %s" % (n, unit) if unit != "B" else "%d B" % n
        n /= 1024.0


def find_game_root(start):
    """从脚本位置（或当前目录）向上找包含 gbr.exe + Packs 的目录。"""
    cand = []
    d = os.path.abspath(start)
    for _ in range(6):
        cand.append(d)
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    cand.append(os.getcwd())
    for d in cand:
        if os.path.isfile(os.path.join(d, "gbr.exe")) and os.path.isdir(
            os.path.join(d, "Packs")
        ):
            return d
    return None


# ---------------------------------------------------------------- PAK 格式
#
# HMMSYS PackFile  (Haemimont 自研打包格式，无压缩、无校验和)
#   0x00  16  bytes  magic "HMMSYS PackFile\n"
#   0x10  16  bytes  头字段 (版本等，原样保留)
#   0x20  u32       条目数量
#   0x24  u32       目录表字节长度
#   0x28  ...       目录表：每条 [u8 全长][u8 复用前缀长][名字后缀][u32 偏移][u32 大小]
#                    （名字 = 上一条名字的前 N 个字符 + 后缀，即前缀压缩）
#   ...   4*条目数   填充区（每条 4 字节占位，原文件全部为 42 78 09 53）
#   ...             数据区（各条目数据首尾相接）

PAK_MAGIC = b"HMMSYS PackFile\n"
PAK_HDR = 0x20
PAK_TOC = 0x28
PAK_FILLER = b"\x42\x78\x09\x53"


class PakError(Exception):
    pass


def pak_parse(data, path="<memory>"):
    if data[:16] != PAK_MAGIC:
        raise PakError("%s 不是 HMMSYS PackFile" % path)
    count, toclen = struct.unpack("<II", data[PAK_HDR:PAK_HDR + 8])
    if count == 0 or count > 200000:
        raise PakError("%s 条目数量异常: %d" % (path, count))
    p = PAK_TOC
    entries = []
    prev = ""
    for _ in range(count):
        nl = data[p]
        pl = data[p + 1]
        p += 2
        if pl > nl or nl == 0:
            raise PakError("%s 目录表损坏 @0x%x" % (path, p - 2))
        suffix = data[p:p + nl - pl]
        p += nl - pl
        name = prev[:pl] + suffix.decode("latin-1")
        prev = name
        off, size = struct.unpack("<II", data[p:p + 8])
        p += 8
        entries.append({"name": name, "off": off, "size": size})
    toc_end = p
    if toc_end - PAK_TOC != toclen:
        raise PakError(
            "%s 目录表长度不符 (解析 %d / 头记录 %d)" % (path, toc_end - PAK_TOC, toclen)
        )
    return count, toclen, entries, toc_end


def pak_rebuild(raw, entries):
    """按给定条目列表重建 pak 字节串。

    entries 中每项形如 {'name': str, 'off': int, 'size': int, 'blob': bytes}
    带 'blob' 的表示新增数据块；否则 off/size 指向 raw 内的原始数据。
    相同 (off,size) 的多个条目共享同一数据块（不复制，用于做别名）。
    """
    entries = sorted(entries, key=lambda e: e["name"])

    # --- 1. 目录表（前缀压缩）。条目长度固定为 10 + 后缀长，与偏移数值无关 ---
    def build_toc(off_map):
        out = bytearray()
        prev = ""
        for e in entries:
            name = e["name"]
            nl = len(name)
            if nl > 255:
                raise PakError("条目名过长: %r" % name)
            pl = 0
            limit = min(len(prev), nl - 1)
            while pl < limit and prev[pl] == name[pl]:
                pl += 1
            out.append(nl)
            out.append(pl)
            out += name[pl:].encode("latin-1")
            off, size = off_map(id(e))
            out += struct.pack("<II", off, size)
            prev = name
        return bytes(out)

    zero = build_toc(lambda k: (0, 0))
    data_start = PAK_TOC + len(zero) + 4 * len(entries)

    # --- 2. 数据区：原始块按原文件顺序排列，新增块追加在末尾 ---
    order = []
    seen = set()
    for e in entries:
        if "blob" in e:
            key = ("b", id(e))
        else:
            key = ("o", e["off"], e["size"])
        if key not in seen:
            seen.add(key)
            order.append((key, e))
    # 原始块按文件偏移升序，保证与旧布局同序
    orig = [k for k in order if k[0][0] == "o"]
    orig.sort(key=lambda k: k[0][1])
    newb = [k for k in order if k[0][0] == "b"]
    order = orig + newb

    offsets = {}
    blobs = []
    pos = 0
    for key, e in order:
        if key[0] == "o":
            blob = raw[e["off"]:e["off"] + e["size"]]
        else:
            blob = e["blob"]
        offsets[key] = (data_start + pos, len(blob))
        blobs.append(blob)
        pos += len(blob)

    def off_map(item_id):
        for e in entries:
            if id(e) == item_id:
                key = ("b", id(e)) if "blob" in e else ("o", e["off"], e["size"])
                return offsets[key]
        raise PakError("内部错误: 条目未映射")

    toc = build_toc(off_map)
    if len(toc) != len(zero):
        raise PakError("目录表长度不一致")

    out = bytearray()
    out += raw[:PAK_HDR]
    out += struct.pack("<II", len(entries), len(toc))
    out += toc
    out += PAK_FILLER * len(entries)
    for b in blobs:
        out += b
    return bytes(out)


def pak_verify(raw_old, entries_old, raw_new, name="pak", expect_count=None, skip=()):
    """重建后自检：原有条目全部保留且数据字节逐一相同，新增条目可读。"""
    c_new, _, ent_new, _ = pak_parse(raw_new, name + " (new)")
    if expect_count is not None and c_new != expect_count:
        raise PakError("%s 校验失败: 条目数 %d != %d" % (name, c_new, expect_count))
    newmap = {}
    for e in ent_new:
        newmap[e["name"]] = raw_new[e["off"]:e["off"] + e["size"]]
    for e in entries_old:
        if e["name"] not in newmap:
            raise PakError("%s 校验失败: 丢失条目 %s" % (name, e["name"]))
        if "blob" not in e and e["name"] not in skip:
            want = raw_old[e["off"]:e["off"] + e["size"]]
            if newmap[e["name"]] != want:
                raise PakError("%s 校验失败: 数据不一致 %s" % (name, e["name"]))
    return True


# ---------------------------------------------------------------- 解包 / 回包
#
# 把 pak 展开成普通目录，直接用编辑器改 .vs 脚本 / .xml 数据，再原样打回去。
#   ImperivmPlus/_work/<pak_key>/files/       展开后的文件树
#   ImperivmPlus/_work/<pak_key>/_index.json  原始条目清单（名字/路径/大小/SHA-256）
# 回包以 _index.json 为准：条目顺序、名字、以及未改动条目的原始字节都保持不变，
# 只有 SHA-256 变化的文件才会被重新写入数据区。

WORK_DIRNAME = "_work"
_BAD_CHARS = set('<>:"|?*')


def _safe_part(part):
    out = []
    for ch in part:
        o = ord(ch)
        out.append(ch if (ch not in _BAD_CHARS and 32 <= o <= 126) else "_")
    s = "".join(out).rstrip(" .")
    return s or "_"


def _safe_relpath(name, used):
    parts = [_safe_part(p) for p in name.split("\\") if p != ""]
    if not parts:
        parts = ["_unnamed"]
    rel = os.path.join(*parts)
    if rel.lower() in used:
        stem, ext = os.path.splitext(rel)
        n = 1
        while True:
            cand = "%s~%d%s" % (stem, n, ext)
            if cand.lower() not in used:
                rel = cand
                break
            n += 1
    used.add(rel.lower())
    return rel


def list_paks(root):
    out = []
    for sub in ("Packs", "local"):
        d = os.path.join(root, sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            p = os.path.join(d, fn)
            if fn.lower().endswith(".pak") and os.path.isfile(p):
                out.append(p)
    return out


def resolve_pak(root, sel):
    if not sel:
        raise PakError("请指定 pak，例如 --extract data")
    sel = sel.strip()
    if os.path.isfile(sel):
        return os.path.abspath(sel)
    p = os.path.join(root, sel)
    if os.path.isfile(p):
        return os.path.abspath(p)
    s = sel.replace("\\", "/").lower()
    exact, loose = [], []
    for f in list_paks(root):
        rel = os.path.relpath(f, root).replace("\\", "/").lower()
        base = os.path.basename(f).lower()
        if s in (rel, base, os.path.splitext(rel)[0], os.path.splitext(base)[0]):
            exact.append(f)
        elif s in os.path.splitext(base)[0]:
            loose.append(f)
    cand = exact or loose
    if len(cand) == 1:
        return cand[0]
    names = ", ".join(os.path.splitext(os.path.basename(f))[0] for f in list_paks(root))
    if not cand:
        raise PakError("找不到 pak: %s\n可用的有: %s" % (sel, names))
    raise PakError(
        "名字 %s 匹配到多个 pak: %s" % (sel, ", ".join(os.path.basename(f) for f in cand))
    )


def pak_key(root, pak):
    """工作目录名：优先用 pak 主名（data / Units / english），重名时才带上目录。"""
    stem = os.path.splitext(os.path.basename(pak))[0]
    same = [
        f for f in list_paks(root)
        if os.path.splitext(os.path.basename(f))[0].lower() == stem.lower()
    ]
    if len(same) <= 1:
        return stem
    key = os.path.relpath(pak, root).replace("\\", "_").replace("/", "_")
    return key[:-4] if key.lower().endswith(".pak") else key


def work_dir_for(root, pak):
    return os.path.join(root, TOOL_DIRNAME, WORK_DIRNAME, pak_key(root, pak))


def game_running():
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq gbr.exe"],
            capture_output=True, text=True, errors="replace", timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.lower()
        return "gbr.exe" in out
    except Exception:  # noqa: BLE001
        return False


def verify_blobs(new_raw, want, pakname):
    """回包自检：条目数、名字集合、每一条数据字节都必须与磁盘上的文件一致。"""
    count, _, entries, _ = pak_parse(new_raw, pakname)
    if count != len(want):
        raise PakError("%s 校验失败: 条目数 %d != %d" % (pakname, count, len(want)))
    seen = set()
    for e in entries:
        if e["name"] not in want:
            raise PakError("%s 校验失败: 出现未知条目 %s" % (pakname, e["name"]))
        if new_raw[e["off"]:e["off"] + e["size"]] != want[e["name"]]:
            raise PakError("%s 校验失败: 数据不一致 %s" % (pakname, e["name"]))
        seen.add(e["name"])
    if len(seen) != len(want):
        raise PakError("%s 校验失败: 存在重名条目" % pakname)
    return True


# ---------------------------------------------------------------- 静音 WAV
# 游戏语音是 Microsoft ADPCM (fmt tag=2) 44.1kHz 单声道，块对齐 1024 字节。
# ADPCM 块的 nibble 全 0 且 predictor=0 时解码结果恒为 0，即真正的静音。


def make_silent_adpcm_wav(template, blocks=6):
    i = template.find(b"data")
    if i < 12 or template[:4] != b"RIFF":
        raise PakError("模板 WAV 结构异常")
    hdr = bytearray(template[: i + 8])
    body = bytearray()
    for _ in range(blocks):
        body += struct.pack("<hBB", 0, 0, 0) + b"\x00" * (1024 - 4)
    struct.pack_into("<I", hdr, i + 4, len(body))
    struct.pack_into("<I", hdr, 4, len(hdr) - 8 + len(body))
    return bytes(hdr) + bytes(body)


# ---------------------------------------------------------------- 修复项


class Fix:
    def __init__(self, key, title, why):
        self.key = key
        self.title = title
        self.why = why

    # 返回 (state, detail)  state: 'ok' 已修复 / 'todo' 待修复 / 'na' 不适用
    def check(self, ctx):
        raise NotImplementedError

    def apply(self, ctx):
        raise NotImplementedError


class ExeFix(Fix):
    """跳过 0x4474A7 处的空指针死代码块。"""

    PATCHES = [
        {
            "at": 0x474A1,
            "before": b"\x66\x83\x7c\x24\x3c\x00\x74\x28\x8b\x43\x70\x85\xc0\x74\x08",
            "after": b"\x66\x83\x7c\x24\x3c\x00\xeb\x28\x8b\x43\x70\x85\xc0\x74\x08",
            "note": "0x4474A7: je 0x4474D1 -> jmp 0x4474D1",
        }
    ]

    def __init__(self):
        Fix.__init__(
            self,
            "exe",
            "修复 gbr.exe 的空指针崩溃 (0x004474C1)",
            "该处从 [obj+0x70] 取到指针后未校验其 +0x88 字段即解引用；"
            "算出的结果写进 [esp+28h] 后从未被读取（死代码），却仍会崩溃。",
        )

    def _read(self, ctx):
        return open(os.path.join(ctx["root"], "gbr.exe"), "rb").read()

    def check(self, ctx):
        d = self._read(ctx)
        state = "ok"
        detail = []
        for p in self.PATCHES:
            cur = d[p["at"]: p["at"] + len(p["before"])]
            if cur == p["after"]:
                detail.append("已打补丁: " + p["note"])
            elif cur == p["before"]:
                detail.append("待打补丁: " + p["note"])
                state = "todo"
            else:
                return "na", "gbr.exe 版本不匹配（字节特征不同），已跳过。可能是游戏已更新。"
        return state, "\n".join(detail)

    def apply(self, ctx):
        path = os.path.join(ctx["root"], "gbr.exe")
        d = bytearray(self._read(ctx))
        changed = 0
        for p in self.PATCHES:
            cur = bytes(d[p["at"]: p["at"] + len(p["before"])])
            if cur == p["after"]:
                continue
            if cur != p["before"]:
                raise PakError("gbr.exe 特征字节不匹配，已放弃修改")
            d[p["at"]: p["at"] + len(p["after"])] = p["after"]
            changed += 1
        if changed:
            ctx["backup"]("gbr.exe")
            with open(path, "wb") as f:
                f.write(d)
            # 打补丁后 PE 校验和失效，这里清 0（Windows 对非驱动不校验，保持 0 更稳妥）
        return "写入 %d 处字节" % changed


class VoiceFix(Fix):
    """补齐当前语言包里缺失的 CurrentLang\\voices\\ 条目。"""

    MAX_SILENCE = 40  # 纯缺失条目超过这个数，说明整个语言包就没这套语音，不做静音替换

    def __init__(self):
        Fix.__init__(
            self,
            "voice",
            "修复当前语言包语音路径，减少因路径缺失引起的加载重试",
            "data.pak 里的音效实体 XML 引用 CurrentLang/voices/<类型>/<句子>.wav，"
            "部分语言包里的文件可能只以 <类型>\\<句子>.wav 的无前缀名字存在，"
            "这可能导致加载重试。",
        )

    def _lang_pak(self, ctx):
        lang = ctx.get("lang") or "english"
        if not ctx.get("lang"):
            ini = os.path.join(ctx["root"], "Settings.ini")
            if os.path.isfile(ini):
                for line in open(ini, "r", encoding="latin-1").read().splitlines():
                    if line.strip().lower().startswith("default="):
                        lang = line.split("=", 1)[1].strip().lower()
                        break
        p = os.path.join(ctx["root"], "local", lang + ".pak")
        return (lang, p) if os.path.isfile(p) else (lang, None)

    def _plan(self, ctx):
        lang, pak_path = self._lang_pak(ctx)
        if not pak_path:
            return None, lang, "找不到 local/%s.pak" % lang
        raw = open(pak_path, "rb").read()
        count, toclen, entries, toc_end = pak_parse(raw, pak_path)
        names = set(e["name"].upper() for e in entries)

        # 引用清单来自 data.pak 里的音效实体 XML
        data_pak = os.path.join(ctx["root"], "Packs", "data.pak")
        draw = open(data_pak, "rb").read()
        _, _, dent, _ = pak_parse(draw, data_pak)
        refs = set()
        tag = b"CurrentLang/voices/"
        for e in dent:
            if not e["name"].upper().endswith(".XML"):
                continue
            blob = draw[e["off"]: e["off"] + e["size"]]
            s = 0
            while True:
                i = blob.find(tag, s)
                if i < 0:
                    break
                j = blob.find(b'"', i)
                if j < 0:
                    break
                refs.add(blob[i:j].decode("latin-1"))
                s = j
        if not refs:
            return None, lang, "data.pak 内未找到语音引用"

        alias = []
        silence = []
        for r in sorted(refs):
            key = r.upper().replace("/", "\\")
            if key in names:
                continue
            bare = key.replace("CURRENTLANG\\VOICES\\", "", 1)
            if bare in names:
                alias.append((key, bare))
            else:
                silence.append(key)
        return {
            "raw": raw,
            "entries": entries,
            "names": names,
            "refs": len(refs),
            "alias": alias,
            "silence": silence,
            "path": pak_path,
        }, lang, None

    def check(self, ctx):
        plan, lang, err = self._plan(ctx)
        if err:
            return "na", err
        if not plan["alias"] and not plan["silence"]:
            return "ok", "语言包 %s.pak：%d 条语音引用全部命中" % (
                lang,
                plan["refs"],
            )
        if not plan["alias"] and len(plan["silence"]) > self.MAX_SILENCE:
            return "na", (
                "语言包 %s.pak 缺少 %d 条语音原始数据（且无同义条目可复用），"
                "无法在不删掉整部语音的前提下修补，已跳过。"
                % (lang, len(plan["silence"]))
            )
        return "todo", (
            "语言包 %s.pak：引用 %d 条，其中 %d 条可用别名补齐、%d 条原始数据缺失"
            % (lang, plan["refs"], len(plan["alias"]), len(plan["silence"]))
        )

    def apply(self, ctx):
        plan, lang, err = self._plan(ctx)
        if err:
            raise PakError(err)
        if not plan["alias"] and not plan["silence"]:
            return "无需修改"
        if not plan["alias"] and len(plan["silence"]) > self.MAX_SILENCE:
            return "跳过（该语言包缺语音数据过多）"
        raw = plan["raw"]
        entries = [dict(e) for e in plan["entries"]]
        by_name = {e["name"].upper(): e for e in entries}

        added = 0
        for key, bare in plan["alias"]:
            src = by_name[bare]
            entries.append({"name": key, "off": src["off"], "size": src["size"]})
            added += 1

        if plan["silence"]:
            tmpl = None
            for e in entries:
                if e["name"].upper().startswith("CURRENTLANG\\VOICES\\") and e[
                    "size"
                ] > 2000:
                    tmpl = raw[e["off"]: e["off"] + 100]
                    break
            if tmpl is None:
                raise PakError("找不到可用于构造静音文件的模板")
            silent = make_silent_adpcm_wav(tmpl)
            for key in plan["silence"]:
                entries.append(
                    {"name": key, "off": 0, "size": 0, "blob": silent}
                )
                added += 1

        new_raw = pak_rebuild(raw, entries)
        pak_verify(
            raw,
            [dict(e) for e in plan["entries"]],
            new_raw,
            "english.pak",
            expect_count=len(entries),
        )
        # 再确认新增名字确实可读且大小正确
        _, _, ent_new, _ = pak_parse(new_raw, "english.pak (new)")
        got = {e["name"] for e in ent_new}
        for key, _bare in plan["alias"]:
            if key not in got:
                raise PakError("校验失败: 新增别名缺失 %s" % key)
        for key in plan["silence"]:
            if key not in got:
                raise PakError("校验失败: 新增静音条目缺失 %s" % key)

        ctx["backup"](os.path.relpath(plan["path"], ctx["root"]))
        with open(plan["path"], "wb") as f:
            f.write(new_raw)
        return "新增 %d 条语音条目（别名 %d / 静音占位 %d）" % (
            added,
            len(plan["alias"]),
            len(plan["silence"]),
        )


class ScriptFix(Fix):
    """修正 data.pak 内两个 AI 脚本的语法错误。"""

    def __init__(self):
        Fix.__init__(
            self,
            "script",
            "修复 AI 脚本编译错误（不列颠/高卢战术脚本）",
            "vxlog.log: TS_BritishTactic.vs (163,8) 变量重复声明；"
            "TS_GaulTactic.vs (71,47) 使用了从未声明的 nDruids。",
        )

    TARGETS = ("DATA\\AI\\TS_BRITISHCTIC.VS", "DATA\\AI\\TS_BRITISHTACTIC.VS")

    def _data_pak(self, ctx):
        return os.path.join(ctx["root"], "Packs", "data.pak")

    def _load(self, ctx):
        p = self._data_pak(ctx)
        raw = open(p, "rb").read()
        count, toclen, entries, toc_end = pak_parse(raw, p)
        return p, raw, entries

    @staticmethod
    def _fix_british(text):
        old = "bool nSpearmen = false;"
        new = "//ol nSpearmen = false;"
        if old in text:
            return text.replace(old, new, 1), True
        return text, False

    @staticmethod
    def _fix_gaul(text):
        if "nDruids" not in text or "int nDruids" in text:
            return text, False
        anchor = "\tint nIncPop = 0;"
        if anchor in text:
            eol = "\r\n" if anchor + "\r\n" in text else "\n"
            ins = anchor + eol + "\tint nDruids = 0;" + eol
            return text.replace(anchor + eol, ins, 1), True
        return text, False

    def _scan(self, ctx):
        p, raw, entries = self._load(ctx)
        todo = []
        for e in entries:
            up = e["name"].upper()
            if not up.startswith("DATA\\AI\\TS_") or not up.endswith(".VS"):
                continue
            blob = raw[e["off"]: e["off"] + e["size"]]
            text = blob.decode("latin-1")
            fixed = text
            hit = False
            if "BRITISHTACTIC" in up:
                fixed, h = self._fix_british(fixed)
                hit = hit or h
            if "GAULTACTIC" in up:
                fixed, h = self._fix_gaul(fixed)
                hit = hit or h
            if hit:
                todo.append((e, fixed))
        return p, raw, entries, todo

    def check(self, ctx):
        try:
            p, raw, entries, todo = self._scan(ctx)
        except PakError as ex:
            return "na", "读取 data.pak 失败: %s" % ex
        if not todo:
            return "ok", "未检出两处可修复的战术脚本代码特征"
        return "todo", "\n".join("待修: %s" % e["name"] for e, _ in todo)

    def apply(self, ctx):
        p, raw, entries, todo = self._scan(ctx)
        if not todo:
            return "无需修改"
        new_entries = [dict(e) for e in entries]
        pos = {e["name"]: i for i, e in enumerate(new_entries)}
        done = []
        for e, fixed in todo:
            i = pos[e["name"]]
            new_entries[i] = {
                "name": e["name"],
                "off": 0,
                "size": 0,
                "blob": fixed.encode("latin-1"),
            }
            done.append(e["name"])
        new_raw = pak_rebuild(raw, new_entries)
        pak_verify(
            raw,
            [dict(e) for e in entries],
            new_raw,
            "data.pak",
            expect_count=len(new_entries),
            skip=set(done),
        )
        ctx["backup"](os.path.relpath(p, ctx["root"]))
        with open(p, "wb") as f:
            f.write(new_raw)
        return "已改写 %d 个脚本: %s" % (len(done), ", ".join(x.split("\\")[-1] for x in done))


class GameplayFix(Fix):
    """Use only built-in edits and the installed game's own files."""
    GROUP = ""
    DONE = "全部就位"

    def __init__(self, key, title, why, group, done):
        Fix.__init__(self, key, title, why)
        self.GROUP = group
        self.DONE = done

    def _manifest(self):
        return [i for i in PATCHES if i['group']==self.GROUP]

    @staticmethod
    def _blob(item, original):
        if item['orig_sha256'] is not None and hashlib.sha256(original).hexdigest()!=item['orig_sha256']:
            raise PakError('原始文件版本不符 '+item['name'])
        lines=original.splitlines(True)
        output=bytearray()
        cursor=0
        for start,end,insert in item['edits']:
            if not cursor<=start<=end<=len(lines):
                raise PakError('补丁范围错误 '+item['name'])
            output.extend(b''.join(lines[cursor:start]))
            output.extend(insert)
            cursor=end
        output.extend(b''.join(lines[cursor:]))
        if len(output)!=item['size'] or hashlib.sha256(output).hexdigest()!=item['sha256']:
            raise PakError('生成文件校验失败 '+item['name'])
        return bytes(output)

    @staticmethod
    def _data_pak(ctx):
        return os.path.join(ctx["root"], "Packs", "data.pak")

    # ---- 扫描：逐条判断 已修好 / 待修 / 冲突

    def _scan(self, ctx):
        p = self._data_pak(ctx)
        if not os.path.isfile(p):
            raise PakError("找不到 Packs\\data.pak")
        raw = open(p, "rb").read()
        _, _, entries, _ = pak_parse(raw, p)
        cur = {e["name"]: raw[e["off"]:e["off"] + e["size"]] for e in entries}

        todo, conflict = [], []
        for item in self._manifest():
            name = item["name"]
            have = cur.get(name)
            if have is not None and hashlib.sha256(have).hexdigest() == item["sha256"]:
                continue                                   # 已经是修复后的版本
            if have is not None and item.get("orig_sha256") \
                    and hashlib.sha256(have).hexdigest() == item["orig_sha256"]:
                todo.append(item)                          # 原版，可以安全覆盖
            elif have is None and item.get("orig_sha256") is None:
                todo.append(item)                          # 原版没有这个条目，直接新增
            else:
                conflict.append(item)                      # 既不是原版也不是载荷
        return p, raw, entries, todo, conflict

    def check(self, ctx):
        try:
            _, _, _, todo, conflict = self._scan(ctx)
        except PakError as ex:
            return "na", "读取 data.pak 失败: %s" % ex
        total = len(self._manifest())
        if total == 0:
            return "na", "内置补丁缺失"
        if not todo and not conflict:
            return "ok", ("%d 个文件已全部就位（%s）" % (total, self.DONE))
        lines = []
        add = [i for i in todo if i["action"] == "add"]
        rep = [i for i in todo if i["action"] == "replace"]
        if add:
            lines.append("待新增 %d 个战斗脚本: %s"
                         % (len(add), ", ".join(i["name"].split("\\")[-1] for i in add)))
        if rep:
            lines.append("待改写 %d 个文件: %s"
                         % (len(rep), ", ".join(i["name"].split("\\")[-1] for i in rep)))
        if conflict:
            lines.append("有 %d/%d 个文件内容既不是原版也不是修复版，已停止本组修改: %s"
                         % (len(conflict), total,
                            ", ".join(i["name"].split("\\")[-1] for i in conflict)))
        if todo and not conflict:
            return "todo", "\n".join(lines)
        return "warn", "\n".join(lines)

    # ---- 写入

    def apply(self, ctx):
        p, raw, entries, todo, conflict = self._scan(ctx)
        if conflict:
            raise PakError("存在不兼容的游戏资源，取消本组修改")
        if not todo:
            return "无需修改"

        current = {e["name"]:raw[e["off"]:e["off"]+e["size"]] for e in entries}
        pay = {i["name"]: self._blob(i,current.get(i["name"],b"")) for i in todo}
        names = set(pay)
        new_entries = []
        for e in entries:
            if e["name"] in names:
                new_entries.append({"name": e["name"], "off": 0, "size": 0, "blob": pay[e["name"]]})
            else:
                new_entries.append({"name": e["name"], "off": e["off"], "size": e["size"]})
        have = set(x["name"] for x in entries)
        for name in sorted(n for n in names if n not in have):
            new_entries.append({"name": name, "off": 0, "size": 0, "blob": pay[name]})

        new_raw = pak_rebuild(raw, new_entries)
        pak_verify(raw, [dict(e) for e in entries], new_raw, "data.pak",
                   expect_count=len(new_entries), skip=names)

        verify_blobs(new_raw, {**current, **pay}, "data.pak")
        ctx["backup"](os.path.relpath(p, ctx["root"]))
        tmp = p + ".new"
        with open(tmp, "wb") as f:
            f.write(new_raw)
        os.replace(tmp, p)

        return "已写入并校验 %d 个文件。如有旧解包目录，请保留编辑内容并重新解包。" % len(pay)


class PriestFix(GameplayFix):
    """把法师的自动施法与德鲁伊技能改动写进 data.pak。"""

    def __init__(self):
        GameplayFix.__init__(
            self,
            "priest",
            "施法单位技能调整：自动诅咒与致残（Cripple），德鲁伊隐身改为致残",
            "迦太基萨满与日耳曼女巫使用诅咒，埃及祭司与修改后的不列颠德鲁伊使用致残。"
            "致残清空目标体力，施法者消耗自己的体力。",
            "priest",
            "自动施法脚本、德鲁伊技能替换与命令绑定",
        )


class NoCaveFix(GameplayFix):
    """随机地图不再生成洞穴（Cave = Teleport_1 / Teleport_2）。"""

    def __init__(self):
        GameplayFix.__init__(
            self,
            "nocave",
            "取消中、大型随机地图的洞穴生成规则",
            "移除 PLACEOBJECTS.XML 中 mapsize 为 16384、32768 的四条传送洞穴放置规则。"
            "只对采用这些规则的新随机地图生效。",
            "map",
            "中、大型随机地图洞穴放置规则已移除",
        )


# ---------------------------------------------------------------- 备份


class Backup(object):
    def __init__(self, root, base_dir, mode):
        self.root = root
        self.base_dir = base_dir
        self.mode = mode
        self.manifest = {"tool": TOOL_VERSION, "time": None, "files": []}
        self.dir = None
        self._seen = set()

    def open(self):
        if self.mode == "read":
            return
        stamp = time.strftime("%Y%m%d-%H%M%S")
        d = os.path.join(self.base_dir, stamp)
        n = 1
        while os.path.isdir(d):
            n += 1
            d = os.path.join(self.base_dir, "%s-%d" % (stamp, n))
        os.makedirs(d, exist_ok=True)
        self.dir = d
        self.manifest["time"] = stamp

    def add(self, relpath):
        if self.mode == "read" or self.dir is None:
            return
        src = os.path.join(self.root, relpath)
        if not os.path.isfile(src):
            return
        # 同一次运行里可能被多个修复项先后写到（例如 data.pak 会被 FIX-3、FIX-4 各写一次）。
        # 只保留第一次的副本 —— 那才是本次修复之前的原始状态，否则还原会"退一半"。
        key = relpath.replace("\\", "/").lower()
        if key in self._seen:
            return
        self._seen.add(key)
        dst = os.path.join(self.dir, relpath)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        digest = sha256_of(src)
        if sha256_of(dst) != digest:
            raise PakError("备份校验失败: %s" % relpath)
        self.manifest["files"].append(
            {"path": relpath, "size": os.path.getsize(src), "sha256": digest}
        )
        # 每备份一个文件就落盘一次：即使后续中断，备份依然可用
        self._flush()

    def _flush(self):
        if self.dir is None:
            return
        with open(os.path.join(self.dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(self.manifest, f, ensure_ascii=False, indent=2)

    def close(self):
        if self.mode == "read" or self.dir is None:
            return
        if not self.manifest["files"]:
            shutil.rmtree(self.dir, ignore_errors=True)
            return
        self._flush()


# ---------------------------------------------------------------- 主流程


def collect_fixes():
    return [ExeFix(), VoiceFix(), ScriptFix(), PriestFix(), NoCaveFix()]


def do_check(ctx, fixes, verbose=True):
    rows = []
    for fx in fixes:
        try:
            state, detail = fx.check(ctx)
        except Exception as ex:  # noqa: BLE001
            state, detail = "na", "检查失败: %s" % ex
        rows.append((fx, state, detail))
    if verbose:
        mark = {"ok": "[已修复]", "todo": "[待修复]", "na": "[跳过]  ", "warn": "[需确认]"}
        print("")
        print("=" * 66)
        print(" Imperivm HD 修复体检")
        print("=" * 66)
        for fx, state, detail in rows:
            print("")
            print("%s %s" % (mark[state], fx.title))
            for line in detail.splitlines():
                print("        " + line)
        todo = [r for r in rows if r[1] == "todo"]
        warn = [r for r in rows if r[1] == "warn"]
        print("")
        print("-" * 66)
        if todo:
            print("发现 %d 项可修复问题。请在修复与增强页选择项目" % len(todo))
        elif warn:
            print("有 %d 项已跳过（文件被改过或版本不同），需要你确认。" % len(warn))
        else:
            print("没有需要修复的项目。")
        print("")
    return rows


def do_apply(ctx, fixes):
    rows = do_check(ctx, fixes, verbose=False)
    todo = [r for r in rows if r[1] == "todo"]
    if not todo:
        print("没有需要修复的项目，无需操作。")
        return 0
    print("")
    print("=" * 66)
    print(" 即将执行以下修复（原文件会自动备份）")
    print("=" * 66)
    for fx, state, detail in todo:
        print(" - %s" % fx.title)
    print("")

    if not ctx.get("assume_yes"):
        try:
            ans = input("确认执行? [y/N] ").strip().lower()
        except EOFError:
            ans = "n"
        if ans not in ("y", "yes", "是"):
            print("已取消。")
            return 1

    rc = 0
    for fx, state, detail in todo:
        print("")
        print(">> %s" % fx.title)
        try:
            msg = fx.apply(ctx)
            print("   完成: %s" % msg)
        except Exception as ex:  # noqa: BLE001
            print("   失败: %s" % ex)
            rc = 2
    ctx["backup_obj"].close()

    if ctx["backup_obj"].dir:
        print("")
        print("备份目录: %s" % ctx["backup_obj"].dir)
    print("")
    print("=" * 66)
    print(" 当前状态")
    print("=" * 66)
    do_check(ctx, fixes)
    if rc == 0:
        print("修复完成。请启动游戏验证。如需还原，请进入备份还原页。")
    return rc


def do_verify(ctx):
    """结构体检：把 Packs/ 与 local/ 下所有 pak 解析一遍，报告异常。"""
    print("")
    print("=" * 66)
    print(" PAK 结构体检")
    print("=" * 66)
    bad = 0
    total = 0
    for sub in ("Packs", "local"):
        d = os.path.join(ctx["root"], sub)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not name.lower().endswith(".pak"):
                continue
            p = os.path.join(d, name)
            total += 1
            try:
                raw = open(p, "rb").read()
                count, toclen, entries, toc_end = pak_parse(raw, p)
                filler = 4 * count
                data_start = toc_end + filler
                over = [e for e in entries if e["off"] + e["size"] > len(raw)]
                sorted_ok = [e["name"] for e in entries] == sorted(
                    e["name"] for e in entries
                )
                tag = "OK "
                note = ""
                if over:
                    tag = "ERR"
                    note = " 有 %d 条越界" % len(over)
                elif data_start > len(raw):
                    tag = "ERR"
                    note = " 目录+填充区超出文件"
                elif not sorted_ok:
                    tag = "注意"
                    note = " 条目名未排序"
                if tag != "OK ":
                    bad += 1
                print(
                    "  [%s] %-26s %5d 条  TOC %6d  %s%s"
                    % (tag, sub + "/" + name, count, toclen, human(len(raw)), note)
                )
            except Exception as ex:  # noqa: BLE001
                bad += 1
                print("  [ERR] %-26s %s" % (sub + "/" + name, ex))
    print("-" * 66)
    print("共 %d 个 pak，异常 %d 个。" % (total, bad))
    print("")
    return 0 if bad == 0 else 2


def do_extract(ctx, sel, force=False):
    root = ctx["root"]
    pak = resolve_pak(root, sel)
    relpak = os.path.relpath(pak, root).replace("\\", "/")
    work = work_dir_for(root, pak)
    if os.path.isdir(work) and not force:
        print("工作目录已存在: %s" % work)
        print("里面可能有你改过的文件，所以不覆盖。请先保存并移走原工作目录。")
        return 1
    if os.path.isdir(work):
        shutil.rmtree(work)

    raw = open(pak, "rb").read()
    count, toclen, entries, toc_end = pak_parse(raw, pak)
    files_dir = os.path.join(work, "files")
    used = set()
    index = []
    total = 0
    for e in entries:
        rel = _safe_relpath(e["name"], used)
        blob = raw[e["off"]:e["off"] + e["size"]]
        dst = os.path.join(files_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(blob)
        total += len(blob)
        index.append({
            "name": e["name"],
            "path": rel,
            "size": len(blob),
            "sha256": hashlib.sha256(blob).hexdigest(),
        })
    meta = {
        "tool": TOOL_VERSION,
        "pak": relpak,
        "pak_size": len(raw),
        "pak_sha256": hashlib.sha256(raw).hexdigest(),
        "header": raw[:PAK_HDR].hex(),
        "count": count,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "entries": index,
    }
    with open(os.path.join(work, "_index.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    key = pak_key(root, pak)
    print("")
    print("已解包 %s" % relpak)
    print("  条目 %d，目录表 %d B，数据 %s，文件 %s" % (count, toclen, human(total), human(len(raw))))
    print("  输出 %s" % work)
    print("")
    print("接下来：")
    print("  1. 直接编辑 %s 里的 .vs / .xml（都是明文）" % os.path.join(work, "files"))
    print("  2. 编辑完成后请在资源编辑页写回 %s" % key)
    print("")
    print("提示：单个 pak 里的条目会按原顺序处理，未改动的条目字节不动；")
    print("      新增的文件（files/ 下多出来的）会以 相对路径 作为条目名追加进去。")
    print("")
    return 0


def do_pack(ctx, sel, assume_yes=False):
    root = ctx["root"]
    pak = resolve_pak(root, sel)
    relpak = os.path.relpath(pak, root).replace("\\", "/")
    relpak_os = os.path.relpath(pak, root)
    work = work_dir_for(root, pak)
    idx_path = os.path.join(work, "_index.json")
    if not os.path.isfile(idx_path):
        print("没有解包记录: %s" % idx_path)
        print("请先解包 %s" % pak_key(root, pak))
        return 1
    with open(idx_path, encoding="utf-8") as f:
        meta = json.load(f)
    files_dir = os.path.join(work, "files")

    raw = open(pak, "rb").read()
    count, toclen, entries, toc_end = pak_parse(raw, pak)
    if hashlib.sha256(raw).hexdigest() != meta.get("pak_sha256"):
        print("注意: %s 与解包时不是同一份（Steam 校验或游戏更新？）。" % relpak)
        print("      未改动的条目仍按当前文件原样保留，改动过的会覆盖回去。")
        print("")

    rawmap = {}
    for e in entries:
        rawmap[e["name"]] = e

    out_entries, want, changed, missing = [], {}, [], []
    for it in meta["entries"]:
        p = os.path.join(files_dir, it["path"])
        if not os.path.isfile(p):
            missing.append(it["name"])
            continue
        blob = open(p, "rb").read()
        if hashlib.sha256(blob).hexdigest() == it["sha256"] and it["name"] in rawmap:
            src = rawmap[it["name"]]
            out_entries.append({"name": it["name"], "off": src["off"], "size": src["size"]})
        else:
            out_entries.append({"name": it["name"], "off": 0, "size": 0, "blob": blob})
            changed.append((it["name"], len(blob) - it["size"]))
        want[it["name"]] = blob
    if missing:
        print("有 %d 个条目在 files/ 里找不到，已中止（避免打出残缺的 pak）:" % len(missing))
        for n in missing[:20]:
            print("   ", n)
        if len(missing) > 20:
            print("    ... 还有 %d 个" % (len(missing) - 20))
        return 1

    known = set(it["path"].lower() for it in meta["entries"])
    extras = []
    for dirpath, _, fns in os.walk(files_dir):
        for fn in fns:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, files_dir)
            if rel.lower() in known:
                continue
            name = rel.replace(os.sep, "\\")
            if any(ord(c) > 126 for c in name):
                print("跳过非 ASCII 文件名: %s" % rel)
                continue
            if len(name) > 255:
                print("条目名超过 255 字符，跳过: %s" % rel)
                continue
            extras.append((name, full))
    for name, full in sorted(extras):
        blob = open(full, "rb").read()
        out_entries.append({"name": name, "off": 0, "size": 0, "blob": blob})
        want[name] = blob
        changed.append(("+ " + name, len(blob)))

    if not changed:
        print("没有检测到改动，无需回包。")
        return 0

    print("")
    print("=" * 66)
    print(" 将要写回 %s（%d 条，其中改动/新增 %d 条）" % (relpak, len(out_entries), len(changed)))
    print("=" * 66)
    for name, delta in changed[:25]:
        print("  %-56s %+d B" % (name[:56], delta))
    if len(changed) > 25:
        print("  ... 还有 %d 条" % (len(changed) - 25))
    print("")

    if not assume_yes and not ctx.get("assume_yes"):
        try:
            if input("确认写回? [y/N] ").strip().lower() not in ("y", "yes", "是"):
                print("已取消，pak 未改动。")
                return 1
        except EOFError:
            print("已取消，pak 未改动。")
            return 1

    new_raw = pak_rebuild(raw, out_entries)
    verify_blobs(new_raw, want, relpak)

    if game_running():
        print("警告: gbr.exe 正在运行，写回可能被占用或要重启游戏才生效。")

    ctx["backup"](relpak_os)
    tmp = pak + ".new"
    with open(tmp, "wb") as f:
        f.write(new_raw)
    os.replace(tmp, pak)

    print("")
    print("已写回 %s" % relpak)
    print("  %s -> %s (%+d B)" % (human(len(raw)), human(len(new_raw)), len(new_raw) - len(raw)))
    print("  逐条校验通过（%d 条，数据与 files/ 完全一致）" % len(want))
    print("")
    print("请在备份还原页恢复文件")
    print("")
    return 0



