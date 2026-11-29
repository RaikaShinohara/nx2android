"""A single-game edition of the app (ONLY_GAME beside the executable, packaging/build_bundle.py --only) ports its one game and refuses every other title."""
import sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from porter import paths, pipeline

IEV = '0100B36008F90000'


class SingleGameEdition(unittest.TestCase):
    def locked(self, text):
        with tempfile.TemporaryDirectory() as t:
            if text is not None: (Path(t) / 'ONLY_GAME').write_text(text, encoding='utf-8')
            with patch.object(paths, 'REPO', Path(t)): return paths.locked_game()

    def test_the_marker_file_names_the_game(self):
        self.assertIsNone(self.locked(None))   # the repository and the ordinary bundle have none
        self.assertEqual(self.locked(IEV.lower() + '\n'), IEV)
        self.assertIsNone(self.locked('\n'))
        self.assertIsNone(self.locked('1234'))   # not a title ID

    def test_only_that_title_is_ported(self):
        with patch.object(paths, 'locked_game', return_value=IEV):
            self.assertEqual(pipeline.locked_refusal(int(IEV, 16)), '')
            why = pipeline.locked_refusal(0x0100000000010000)
            self.assertIn(IEV, why); self.assertIn('0100000000010000', why)
        with patch.object(paths, 'locked_game', return_value=None):
            self.assertEqual(pipeline.locked_refusal(0x0100000000010000), '')


class AutoDriver(unittest.TestCase):
    """--vulkan-driver auto: the device's own driver on an Adreno 8xx, the profile's choice (Turnip) on any other GPU"""
    def auto(self, gpu):
        class FakeAdb:
            def __init__(self, *a, **k): pass
            def pick(self): pass
            def gpu(self): return gpu
        me = types.SimpleNamespace(cfg={}, o=types.SimpleNamespace(device=''))
        with patch.object(pipeline, 'Adb', FakeAdb), patch.object(pipeline.toolchain, 'find_adb', return_value='adb'): return pipeline.Port.auto_driver(me)

    def test_by_gpu(self):
        self.assertEqual(self.auto('Qualcomm, Adreno (TM) 830, OpenGL ES 3.2'), 'system')
        self.assertIsNone(self.auto('Qualcomm, Adreno (TM) 660, OpenGL ES 3.2'))
        self.assertIsNone(self.auto('Qualcomm, Adreno (TM) 750, OpenGL ES 3.2'))
        self.assertIsNone(self.auto('ARM, Mali-G78'))
        self.assertIsNone(self.auto(''))


if __name__ == '__main__':
    unittest.main()
