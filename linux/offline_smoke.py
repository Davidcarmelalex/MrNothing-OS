"""Synthetic Linux-only acceptance harness; no real notes or transport."""
import hashlib
import pathlib
import socket
import tempfile
import unittest


def draft_reply(note_dir, query):
    if not query.strip():
        raise ValueError('empty query')
    matches = [p.read_text() for p in sorted(note_dir.glob('*.txt'))
               if p.is_file() and not p.is_symlink()]
    matches = [s for s in matches if query.casefold() in s.casefold()]
    if len(matches) != 1:
        raise ValueError('expected exactly one matching note')
    return {'draft': 'Thanks. ' + matches[0].strip(), 'sent': False}


class OfflineSmoke(unittest.TestCase):
    def test_network_namespace(self):
        self.assertEqual({name for _, name in socket.if_nameindex()}, {'lo'})
        self.assertFalse([line for line in pathlib.Path('/proc/net/route').read_text().splitlines() if line.strip() and not line.startswith('Iface')])
        with socket.socket() as sock:
            sock.settimeout(1)
            with self.assertRaises(OSError):
                sock.connect(('192.0.2.1', 443))

    def test_draft_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'fixture.txt').write_text('Synthetic appointment at 10 AM.')
            snapshot = lambda: {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
            before = snapshot()
            self.assertEqual(draft_reply(root, 'appointment'), {'draft': 'Thanks. Synthetic appointment at 10 AM.', 'sent': False})
            self.assertEqual(snapshot(), before)
            with self.assertRaises(ValueError):
                draft_reply(root, 'missing')
            with self.assertRaises(ValueError):
                draft_reply(root, '')
            self.assertEqual(snapshot(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
