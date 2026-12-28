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


# Synthetic encrypted records only; key lifecycle belongs to the caller.
_HEADER = b'MRN\x01'


def seal(key, note):
    import os
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if len(key) != 32:
        raise ValueError('AES-256 key required')
    nonce = os.urandom(12)
    return _HEADER + nonce + AESGCM(key).encrypt(nonce, note, _HEADER)


def open_note(key, blob):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if len(key) != 32 or len(blob) < 32 or not blob.startswith(_HEADER):
        raise ValueError('invalid encrypted record or key')
    return AESGCM(key).decrypt(blob[4:16], blob[16:], _HEADER)


def draft_encrypted_reply(note_dir, query, key):
    if not query.strip():
        raise ValueError('empty query')
    notes = [open_note(key, p.read_bytes()).decode('utf-8')
             for p in sorted(note_dir.glob('*.enc'))
             if p.is_file() and not p.is_symlink()]
    matches = [s for s in notes if query.casefold() in s.casefold()]
    if len(matches) != 1:
        raise ValueError('expected exactly one matching note')
    return {'draft': 'Thanks. ' + matches[0].strip(), 'sent': False}


class OfflineSmoke(unittest.TestCase):
    def test_encrypted_draft(self):
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key = AESGCM.generate_key(bit_length=256)
        note = b'Synthetic appointment at 10 AM.'
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            p = root / 'fixture.enc'
            blob = seal(key, note)
            p.write_bytes(blob)
            self.assertNotIn(note, blob)
            self.assertNotEqual(seal(key, note), blob)
            self.assertEqual(draft_encrypted_reply(root, 'appointment', key),
                             {'draft': 'Thanks. Synthetic appointment at 10 AM.', 'sent': False})
            self.assertEqual(p.read_bytes(), blob)
            with self.assertRaises(InvalidTag):
                draft_encrypted_reply(root, 'appointment', AESGCM.generate_key(bit_length=256))
            with self.assertRaises(InvalidTag):
                open_note(key, blob[:-1] + bytes([blob[-1] ^ 1]))
            with self.assertRaises(ValueError):
                seal(bytes(16), note)
            with self.assertRaises(ValueError):
                open_note(key, b'BAD!' + blob[4:])
            with self.assertRaises(ValueError):
                draft_encrypted_reply(root, 'missing', key)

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
