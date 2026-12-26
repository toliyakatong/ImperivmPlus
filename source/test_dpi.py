"""DPI regression tests with an in-memory registry. No system settings changed."""
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import dpi


class DpiTests(unittest.TestCase):
    exe = Path(__file__).with_name('gbr.exe')

    def setUp(self):
        self.reg = MagicMock()
        self.values = {}
        def query(key, name):
            if name not in self.values:
                raise FileNotFoundError
            return self.values[name], self.reg.REG_SZ
        self.reg.QueryValueEx.side_effect = query
        self.reg.SetValueEx.side_effect = lambda key, name, reserved, kind, data: self.values.update({name:data})
        self.reg.DeleteValue.side_effect = lambda key, name: self.values.pop(name)
        self.enterContext(patch.object(dpi, 'winreg', self.reg))
        self.enterContext(patch.object(Path, 'is_file', return_value=True))

    def test_toggle(self):
        for value in [None, '~ DWM8And16BitMitigation', '~ WINXPSP2 DISABLEDXMAXIMIZEDWINDOWEDMODE CUSTOM']:
            self.values.clear()
            if value:
                self.values[str(self.exe)] = value
            self.assertFalse(dpi.inspect(self.exe)[0])
            dpi.change(self.exe, value, True)
            enabled, current, _ = dpi.inspect(self.exe)
            self.assertTrue(enabled)
            self.assertEqual(current, (value or '~')+' HIGHDPIAWARE')
            dpi.change(self.exe, current, True)
            dpi.change(self.exe, current, False)
            self.assertEqual(dpi.read(self.exe), value)

    def test_conflicts(self):
        for value in ['~ DPIUNAWARE','~ GDIDPISCALING DPIUNAWARE']:
            self.values[str(self.exe)] = value
            self.assertIsNone(dpi.inspect(self.exe)[0])
            with self.assertRaises(ValueError):
                dpi.change(self.exe, value, True)
        with self.assertRaises(ValueError):
            dpi.change(self.exe, None, True)
        self.reg.SetValueEx.assert_not_called()

    def test_manual(self):
        value = '~ HighDpiAware DWM8And16BitMitigation'
        self.values[str(self.exe)] = value
        self.assertTrue(dpi.inspect(self.exe)[0])
        dpi.change(self.exe, value, False)
        self.assertEqual(dpi.read(self.exe), '~ DWM8And16BitMitigation')

    def test_denied(self):
        self.reg.OpenKey.side_effect = PermissionError('denied')
        self.assertIsNone(dpi.inspect(self.exe)[0])
        self.reg.CreateKeyEx.assert_not_called()


if __name__ == '__main__':
    unittest.main()
