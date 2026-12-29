import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]/'tools'))


@unittest.skipUnless(sys.platform == 'win32', 'play.py drives a Windows game')
class ErrorReport(unittest.TestCase):
    def test_finds_errors_while_loading_and_while_running(self):
        import play
        loading = '[  35194][SCRIPTERROR]  Error: **** Dev only calls must be wrapped in a devblock ****\n'
        running = "******* script error *******\nundefined is not a field object\n[ 1][SCRIPTERROR]  Error: \tfile 'a.gsc'\n"+'*'*36+'\n'
        self.assertEqual(len(play.script_errors(loading)), 1)
        self.assertEqual(len(play.script_errors(running)), 1)
        self.assertEqual(play.script_errors('[ 5][  DB]  Error: Could not find fx "x".\n'), [])


if __name__ == '__main__':
    unittest.main()
