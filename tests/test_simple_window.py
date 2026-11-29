"""The simple window of a single-game edition: Spanish by default, and one button that runs the whole port with the choices made for the player."""
import os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from PySide6.QtWidgets import QApplication
except ImportError:   # pragma: no cover
    QApplication = None

IEV = '0100B36008F90000'
INFO = {'supported': True, 'name': 'INAZUMA ELEVEN: Victory Road', 'pack': 'v1114112', 'registered': {'v1114112': '7.1.0'}, 'derived': False, 'updates': [{'file': 'update.nsp', 'version': 'v1114112'}]}


@unittest.skipIf(QApplication is None, 'PySide6 is not installed')
class SimpleWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def window(self, tmp):
        os.environ['NX2A_HOME'] = tmp
        from porter import paths
        import gui.simple as simple
        calls = []

        def fake_call_json(parent, args, done, *, failed=None):
            calls.append(args)
            if args[0] == 'inspect': done(INFO, 0)
            elif args[0] == 'tools': done([], 0)   # every tool is there
            elif args[0] == 'devices': done([{'serial': 'ABC123', 'state': 'device', 'info': 'Pixel'}], 0)
        patches = [patch.object(paths, 'locked_game', return_value=IEV), patch.object(simple, 'call_json', fake_call_json), patch.object(simple, 'find_keys', return_value='')]
        for p in patches: p.start(); self.addCleanup(p.stop)
        return simple, simple.SimpleWindow(), calls

    def test_spanish_by_default_and_english_on_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            simple, w, _ = self.window(tmp)
            self.assertEqual(w.lang, 'es'); self.assertEqual(w.go_btn.text(), 'Instalar en mi móvil'); self.assertEqual(w.game_lang.currentData(), 'es')
            w.switch_lang(); self.assertEqual(w.go_btn.text(), 'Install on my phone')

    def test_one_button_runs_the_port_with_the_automatic_choices(self):
        with tempfile.TemporaryDirectory() as tmp:
            simple, w, calls = self.window(tmp)
            keys = Path(tmp) / 'prod.keys'; keys.write_text('x')
            w.set_game(tmp); w.set_keys(str(keys))
            self.assertTrue(w.go_btn.isEnabled())
            started = []
            with patch.object(simple.Porter, 'start', lambda self, args: started.append(args)):
                w.go()
            self.assertEqual(len(started), 1)
            a = started[0]
            self.assertEqual(a[0], 'port'); self.assertEqual(a[1], tmp)
            for flag, value in (('--language', 'es'), ('--device', 'ABC123'), ('--vulkan-driver', 'auto'), ('-k', str(keys))): self.assertEqual(a[a.index(flag) + 1], value)
            self.assertIn('--install', a); self.assertNotIn('--experimental', a)

    def test_no_button_without_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, w, _ = self.window(tmp)
            w.set_game(tmp)
            self.assertFalse(w.go_btn.isEnabled())


if __name__ == '__main__':
    unittest.main()
