import os, json, io, subprocess, contextlib, re, shutil
from pathlib import Path
import engine as e
import plus
import dpi

OUT=Path(os.getenv('LOCALAPPDATA',Path.home()))/'ImperivmPlus'
names=['游戏崩溃修复','当前语言包语音路径','AI 战术脚本','施法单位技能调整','取消随机地图洞穴']
notes=['针对 0x004474C1 处的空指针崩溃','补齐语音路径，缺失的音频可能用静音占位','修正不列颠与高卢战术脚本','诅咒与致残（Cripple）自动施放，德鲁伊隐身改为致残','取消中、大型随机地图的洞穴生成规则']
def ctx(r):
    if not (r/'gbr.exe').is_file() or not (r/'Packs').is_dir():
        raise ValueError('请选择同时含有 gbr.exe 和 Packs 的游戏根目录。')
    return dict(root=str(r),backup_dir=str(r/'ImperivmPlus/_fixbackup'),lang=None,assume_yes=True,force=False)
def fixes(r):
    return e.collect_fixes()
def listing(r):
    base=Path(ctx(r)['backup_dir'])
    if not base.exists(): return []
    return sorted([f.parent for f in base.glob('*/manifest.json') if re.fullmatch(r'\d{8}-\d{6}(-\d+)?',f.parent.name)],key=lambda d:(d/'manifest.json').stat().st_mtime,reverse=True)
def entries(r,d):
    if d not in listing(r) or not d.resolve().is_relative_to(r.resolve()): raise ValueError('备份目录无效')
    files=json.loads((d/'manifest.json').read_text('utf8'))['files']
    if not files: raise ValueError('空备份')
    for item in files:
        p=Path(item['path'])
        if p.is_absolute() or p.drive or ':' in str(p) or not (str(p).lower()=='gbr.exe' or (len(p.parts)==2 and p.parts[0].lower() in ['local','packs'] and p.suffix.lower()=='.pak')):
            raise ValueError('备份路径不符合预期')
        for parent in (d,r):
            if not (parent/p).resolve().is_relative_to(parent.resolve()) or (parent/p).is_symlink():
                raise ValueError('拒绝链接路径')
    return files
def capture(fn,*args):
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf): rc=fn(*args)
    if rc: raise ValueError(buf.getvalue()[-900:] or '操作未成功')
    return buf.getvalue()
def scan(r):
    c=ctx(r)
    rows=[(s,t) for _,s,t in e.do_check(c,fixes(r),False)]
    _,on,key=plus.inspect((r/'gbr.exe').read_bytes())
    display=dpi.inspect(r/'gbr.exe')
    return dict(rows=rows,on=on,key=key,dpi=display,log=capture(plus.report,r)+'\n当前用户高 DPI 缩放：'+display[2]+'\n',backups=listing(r),
                paks=[str(Path(p).relative_to(r)) for p in e.list_paks(str(r))])
def guard():
    cmd="if ([Diagnostics.Process]::GetProcessesByName('gbr').Length -gt 0) {echo busy} else {echo ready}"
    if subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],creationflags=0x08000000,timeout=12).strip()!=b'ready':
        raise ValueError('请先退出游戏再修改文件。')
def run(r,op,arg=None):
    c=ctx(r)
    if op=='verify':return capture(e.do_verify,c)
    if op in ('extract','pack'):
        pak=str(r/arg)
        if pak not in e.list_paks(str(r)) or not Path(pak).resolve().is_relative_to(r): raise ValueError('资源包无效')
        if op=='extract':return capture(e.do_extract,c,pak)
        idx=Path(e.work_dir_for(str(r),pak))/'_index.json'
        if not idx.exists() or json.loads(idx.read_text('utf8'))['pak_sha256']!=e.sha256_of(pak):
            raise ValueError('请先解包。如果原包已变化，请保留旧工作目录并重新解包。')
    guard()
    if op=='dpi':return dpi.change(r/'gbr.exe',*arg)
    if op=='laa':return capture(plus.change,r,arg)
    _,on,key=plus.inspect((r/'gbr.exe').read_bytes())
    if op=='restore':
        d=arg
        files=entries(r,d)
        for f in files:
            p=f['path']
            if p.lower()=='gbr.exe' and on:raise ValueError('请先还原 4GB 补丁，再恢复包含 gbr.exe 的备份。')
            if e.sha256_of(d/p)!=f['sha256']:raise ValueError('备份校验失败 '+p)
            if not (r/p).is_file() or (r/p).stat().st_nlink!=1:raise ValueError('目标文件缺失或为硬链接 '+p)
    if op=='apply':
        if 0 in arg and (on or key not in plus.KNOWN):raise ValueError('请先还原 4GB 补丁并确认游戏版本。')
        selected=[fixes(r)[i] for i in arg]
        if not selected or any(s!='todo' for _,s,_ in e.do_check(c,selected,False)):raise ValueError('状态已变，请重新检测。')
    bk=e.Backup(str(r),c['backup_dir'],'write')
    bk.open()
    c.update(backup=bk.add,backup_obj=bk)
    try:
        if op=='apply':
            msg=capture(e.do_apply,c,selected)
            if any(s!='ok' for _,s,_ in e.do_check(c,selected,False)):raise ValueError('写入后检查未通过，请查看备份。')
            return msg
        if op=='pack':return capture(e.do_pack,c,pak,True)
        if op=='restore':
            for f in files:bk.add(f['path'])
            for f in files:
                p=f['path']
                shutil.copy2(d/p,r/p)
                if e.sha256_of(r/p)!=f['sha256']:raise ValueError('恢复后校验失败 '+p)
            return '已恢复并校验 '+d.name+'\n恢复前的文件已备份到 '+str(bk.dir)
    finally:bk.close()
