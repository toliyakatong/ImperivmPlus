"""Independent companion for Imperivm HD. Python 3.9+, Windows."""
from pathlib import Path
from collections import Counter
from datetime import datetime
import argparse, hashlib, os, re, struct, subprocess, tempfile, time

HOME = Path(__file__).resolve().parent
DEFAULT = Path(r'E:\SteamLibrary\steamapps\common\Imperivm - Great Battles of Rome HD')
KNOWN = {
    '72b09d1abd4f311efe4213a9a1110185519bde4db4ee57769d346b475c748473': '匹配已知未打崩溃补丁的版本',
    '8cb1d5f4a6552dfd6f4a0ced4e0ff2e0af2fa3eb872e77fbf643d691dbd3f040': '已应用 0x004474C1 崩溃补丁',
}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def inspect(b):
    pe = struct.unpack_from('<I', b, 60)[0]
    if b[:2]!=b'MZ' or b[pe:pe+6]!=b'PE\0\0L\x01' or b[pe+24:pe+26]!=b'\x0b\x01':
        raise ValueError('不是受支持的 32 位游戏程序')
    i=pe+22
    base=bytearray(b)
    base[i] &= ~32
    return i, bool(b[i]&32), sha(base)

def change(root, enable):
    exe=root/'gbr.exe'
    if exe.is_symlink() or exe.stat().st_nlink!=1:
        raise ValueError('拒绝修改链接文件')
    before=exe.read_bytes()
    i,on,key=inspect(before)
    if key not in KNOWN:
        raise ValueError('游戏版本或其他补丁不匹配，保留原文件')
    if on==enable:
        print('已经是目标状态，无需写入')
        return
    procs=subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command', 'if (Get-Process -Name gbr -ErrorAction SilentlyContinue) { echo gbr.exe } else { echo idle }'],creationflags=0x08000000,timeout=12)
    if b'gbr.exe' in procs.lower():
        raise ValueError('请先退出游戏')
    backup=root/'ImperivmPlus_Backup'/(key+'.bak')
    if enable:
        backup.parent.mkdir(exist_ok=True)
        if not backup.exists():
            with backup.open('xb') as f:
                f.write(before)
        after=bytearray(before)
        after[i] |= 32
    else:
        after=backup.read_bytes()
    if sha(backup.read_bytes())!=key or inspect(after)!=(i,enable,key):
        raise ValueError('备份或目标校验失败')
    with tempfile.NamedTemporaryFile(dir=root,delete=False) as tmp:
        temp=Path(tmp.name)
        tmp.write(after)
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        if temp.read_bytes()!=after or exe.read_bytes()!=before:
            raise ValueError('文件在操作期间发生变化，已停止')
        os.replace(temp,exe)
        if exe.read_bytes()!=after:
            raise ValueError('写后校验失败，请检查备份')
    finally:
        temp.unlink(missing_ok=True)
    print('已启用 LAA' if enable else '已还原到启用前版本', '备份',backup)

def report(root):
    b=(root/'gbr.exe').read_bytes()
    i,on,key=inspect(b)
    print('游戏目录',root,'\n程序 SHA256',sha(b))
    print(KNOWN.get(key,'未知程序版本，4GB 开关不可用'),'LAA',on)
    logs=root/'Logs'
    cnt=Counter()
    hist=[]
    for f in logs.rglob('vx.log'):
        s=f.read_text('latin1')
        m=re.search(r'(?im)^Address:\s*(?:[0-9a-f]+:)?([0-9a-f]{8})',s)
        if m:
            addr=m[1].upper()
            cnt[addr]+=1
            hist.append((f.stat().st_mtime,addr))
    print('历史异常地址（按日志文件计，不代表当前版本故障）',sum(cnt.values()))
    if hist:
        t,addr=max(hist)
        print('最近记录按修改时间',datetime.fromtimestamp(t),addr)
    for addr,n in cnt.most_common():
        print('  0x'+addr,n)
    f=logs/'vxlog.log'
    if not f.exists():
        print('没有当前日志')
        return
    s=f.read_text('latin1')
    print('当前日志',datetime.fromtimestamp(f.stat().st_mtime))
    for label,pattern in [('DirectMusic 错误行','DirectMusic error:'),('地图 XML 告警','Could not parse random map xml'),('句柄告警','Handle leak:'),('未知指令','Unknown Command:'),('脚本编译错误线索',r'compile error|compilation error|syntax error|\.vs\s*\(\d+,\d+\)')]:
        print(label,sum(bool(re.search(pattern,line,re.I)) for line in s.splitlines()))
    for prefix in ['Error creating sound:', 'Could not parse random map xml','Unknown Command:']:
        for name,n in Counter(re.findall(re.escape(prefix)+r'[ \t]*([^\r\n]+)',s,re.I)).most_common(12):
            print(' ',prefix,name,n)

def sample(exe):
    env=dict(os.environ,IMP_TARGET=str(exe.resolve()))
    command="""$ErrorActionPreference='Stop'
    [Diagnostics.Process]::GetProcessesByName([IO.Path]::GetFileNameWithoutExtension($env:IMP_TARGET)) |
    Where-Object {$_.Path -eq $env:IMP_TARGET} | ForEach-Object {
    '{0},{1},{2},{3},{4}' -f $_.Id,$_.PrivateMemorySize64,$_.WorkingSet64,$_.VirtualMemorySize64,$_.HandleCount
    }"""
    return subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],env=env,text=True,creationflags=0x08000000,timeout=12).splitlines()

def monitor(root):
    file=HOME/time.strftime('monitor_%Y%m%d_%H%M%S.csv')
    print('等待游戏，结束游戏后自动停止，Ctrl+C 可中止。',file)
    seen=False
    with file.open('x',encoding='utf-8-sig') as out:
        print('Time,PID,PrivateBytes,WorkingSetBytes,VirtualBytes,Handles',file=out)
        while True:
            rows=sample(root/'gbr.exe')
            if seen and not rows:
                break
            for row in rows:
                seen=True
                line=datetime.now().isoformat(timespec='seconds')+','+row
                print(line)
                print(line,file=out,flush=True)
            time.sleep(5)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['check','enable','restore','monitor'],default='check',nargs='?')
    p.add_argument('--game',type=Path,default=DEFAULT)
    args=p.parse_args()
    root=args.game.resolve()
    try:
        if not (root/'gbr.exe').is_file():
            raise ValueError('未找到游戏，请通过 --game 指定游戏根目录')
        if args.action=='monitor':
            monitor(root)
        elif args.action=='check':
            report(root)
        else:
            change(root,args.action=='enable')
    except KeyboardInterrupt:
        print('监测已停止')
    except (OSError,ValueError,struct.error,subprocess.SubprocessError) as e:
        raise SystemExit('操作失败：'+str(e))



