"""Per-user DPI override for the selected game executable."""
import winreg

LAYERS = r'Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers'
FLAG = 'HIGHDPIAWARE'
OTHER = {'DPIUNAWARE', 'GDIDPISCALING'}


def read(exe):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, LAYERS) as key:
            value, kind = winreg.QueryValueEx(key, str(exe))
    except FileNotFoundError:
        return None
    if kind != winreg.REG_SZ:
        raise ValueError('兼容性设置类型异常，已禁止写入。')
    return value


def mode(value):
    flags = set((value or '').upper().split())
    if flags & OTHER:
        raise ValueError('已设置其他 DPI 缩放方式。请在 gbr.exe 属性的「兼容性 → 更改高 DPI 设置」中选择「应用程序」或取消替代，再重新检测。')
    return FLAG in flags


def inspect(exe):
    try:
        value = read(exe)
        enabled = mode(value)
        return enabled, value, '已启用 · 应用程序' if enabled else '未启用'
    except (OSError, ValueError) as error:
        return None, None, str(error)


def change(exe, expected, enable):
    if not exe.is_file() or exe.name.lower() != 'gbr.exe':
        raise ValueError('找不到游戏程序。')
    if read(exe) != expected:
        raise ValueError('兼容性设置已变化，请重新检测。')
    if mode(expected) == enable:
        return '当前 DPI 设置已符合要求。'
    if enable:
        updated = ((expected or '').rstrip() or '~') + ' ' + FLAG
    else:
        remaining = [s for s in expected.split() if s.upper() != FLAG]
        updated = ' '.join(remaining) if any(s not in ('~', '#', '!') for s in remaining) else None
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, LAYERS, 0, winreg.KEY_SET_VALUE) as key:
        if updated is None:
            winreg.DeleteValue(key, str(exe))
        else:
            winreg.SetValueEx(key, str(exe), 0, winreg.REG_SZ, updated)
    if read(exe) != updated:
        raise ValueError('写入后核对失败，请重新检测并检查游戏兼容性属性。')
    return ('已设置由应用程序执行高 DPI 缩放。' if enable else '已取消应用程序 DPI 替代。') + '\n下次启动游戏时生效。其他兼容性选项保持不变。'

