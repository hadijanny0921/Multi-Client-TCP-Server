import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class ServerTest(unittest.TestCase):
    def test_sessions_and_authorization(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = pathlib.Path(folder)
            shutil.copy(ROOT / 'server.py', folder)
            shutil.copy(ROOT / 'logins.example.txt', folder / 'logins.txt')
            process = subprocess.Popen([sys.executable, '-u', 'server.py'], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            sockets = []
            def connect():
                s = socket.create_connection(('127.0.0.1', 9469), timeout=2)
                sockets.append(s)
                f = s.makefile('r')
                self.addCleanup(f.close)
                return s, f
            def send(pair, command, expected):
                pair[0].sendall((command+'\n').encode())
                self.assertIn(expected, pair[1].readline())
            try:
                for _ in range(50):
                    try:
                        john = connect(); break
                    except OSError:
                        if process.poll() is not None: self.fail('Server exited early')
                        time.sleep(.05)
                else: self.fail('Server failed to start')
                send(john, 'LIST', 'Please login')
                send(john, 'LOGIN john wrong', 'FAILURE')
                send(john, 'LOGIN john demoJohn42', 'SUCCESS')
                send(john, 'LOGIN root demoRoot42', 'Already logged in')
                sally = connect()
                send(sally, 'LOGIN sally demoSally42', 'SUCCESS')
                send(john, 'SOLVE -c 4', '25.13')
                self.assertIn('50.27', (folder/'john_solutions.txt').read_text())
                send(john, 'MESSAGE sally Hello', 'Message sent')
                self.assertIn('Message from john', sally[1].readline())
                self.assertEqual(sally[1].readline().strip(), 'Hello')
                send(john, 'LIST -all', 'not the root user')
                send(john, 'SHUTDOWN', 'not the root user')
                root = connect()
                send(root, 'LOGIN root demoRoot42', 'SUCCESS')
                send(root, 'MESSAGE -all Hi', 'Message sent')
                for pair in (john, sally):
                    self.assertIn('Message from root', pair[1].readline())
                    self.assertEqual(pair[1].readline().strip(), 'Hi')
                send(john, 'LOGOUT', '200 OK')
                send(root, 'SHUTDOWN', '200 OK')
                process.wait(timeout=5)
                self.assertEqual(process.returncode, 0)
            finally:
                for sock in sockets: sock.close()
                if process.poll() is None: process.kill()
                output, _ = process.communicate(timeout=5)
            self.assertNotIn('demoJohn42', output)
            self.assertNotIn('demoRoot42', output)

if __name__ == '__main__':
    unittest.main()
