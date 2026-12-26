import tempfile
import unittest
from pathlib import Path
from unittest import mock

import app as cat_api

FIREFOX = 'Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0'
TEXT = 'text/plain; charset=utf-8'


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.client = cat_api.app.test_client()
        # The test client sends its own User-Agent: remove it
        self.client.environ_base.pop('HTTP_USER_AGENT', None)

    def get(self, url, agent=None, method='GET'):
        headers = {'User-Agent': agent} if agent else {}
        response = self.client.open(url, method=method, headers=headers)
        self.addCleanup(response.close)
        return response

    def assert_text(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Content-Type'], TEXT)
        self.assertEqual(response.headers['Cache-Control'], 'no-cache')

    def assert_gif(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Content-Type'], 'image/gif')
        self.assertEqual(response.headers['Cache-Control'], 'no-cache')
        self.assertTrue(response.data.startswith(b'GIF8'))

    def test_format_text(self):
        for animal in ('cat', 'dog'):
            files = (cat_api.ASCII_DIR / animal).glob('*.txt')
            expected = {f.read_text() for f in files}
            for _ in range(50):
                response = self.get(f'/{animal}?format=text', FIREFOX)
                self.assert_text(response)
                self.assertIn(response.text, expected)

    def test_gif_by_default(self):
        for url in ('/cat', '/dog'):
            for agent in (FIREFOX, None, 'python-requests/2.32', 'not-curl/8.0'):
                with self.subTest(url=url, agent=agent):
                    response = self.get(url, agent)
                    self.assert_gif(response)
                    self.assertEqual(response.headers['Vary'], 'User-Agent')

    def test_text_for_terminals(self):
        for url in ('/cat', '/dog'):
            for agent in ('curl/8.0', 'Wget/1.25.0', 'HTTPie/3.2.4', 'CURL/8.0'):
                with self.subTest(url=url, agent=agent):
                    response = self.get(url, agent)
                    self.assert_text(response)
                    self.assertEqual(response.headers['Vary'], 'User-Agent')

    def test_explicit_gif_wins(self):
        for url in ('/cat?format=gif', '/dog?format=gif'):
            self.assert_gif(self.get(url, 'curl/8.0'))

    def test_invalid_format(self):
        for value in ('xyz', '', 'TEXT', '../../etc/passwd'):
            with self.subTest(value=value):
                response = self.get(f'/cat?format={value}')
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.headers['Content-Type'], TEXT)
                self.assertEqual(response.text, 'Invalid format, valid values are: text, gif\n')

    def test_color(self):
        for url in ('/cat?format=text', '/dog?format=text', '/cat?format=text&color=0'):
            self.assertNotIn('\033', self.get(url).text)
        for url in ('/cat?format=text&color=1', '/dog?format=text&color=1'):
            response = self.get(url)
            self.assert_text(response)
            self.assertRegex(response.text, r'\A\033\[\d+m[^\033]+\033\[0m\Z')

    def test_head(self):
        for url, content_type in (('/cat?format=text', TEXT), ('/cat?format=gif', 'image/gif')):
            response = self.get(url, method='HEAD')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['Content-Type'], content_type)
            self.assertGreater(int(response.headers['Content-Length']), 0)
            self.assertEqual(response.data, b'')

    def test_text_does_not_read_the_disk(self):
        failure = AssertionError('disk access')
        with mock.patch('builtins.open', side_effect=failure), \
                mock.patch('io.open', side_effect=failure), \
                mock.patch('os.listdir', side_effect=failure):
            self.assert_text(self.get('/cat', 'curl/8.0'))


class DrawingsTest(unittest.TestCase):
    def test_files_follow_the_rules(self):
        for animal in ('cat', 'dog'):
            files = sorted((cat_api.ASCII_DIR / animal).iterdir())
            self.assertGreaterEqual(len(files), 10)
            for path in files:
                with self.subTest(file=f'{animal}/{path.name}'):
                    self.assertEqual(path.suffix, '.txt')
                    data = path.read_bytes()
                    self.assertTrue(all(c == 10 or 32 <= c <= 126 for c in data),
                                    'only ASCII 32-126 and newlines')
                    self.assertTrue(data.strip(), 'empty drawing')
                    self.assertTrue(data.endswith(b'\n'), 'no newline at the end')
                    self.assertFalse(data.endswith(b'\n\n'), 'several newlines at the end')
                    lines = data[:-1].split(b'\n')
                    self.assertLessEqual(len(lines), 15, 'too many lines')
                    self.assertLessEqual(max(map(len, lines)), 60, 'too wide')
                    self.assertFalse(any(l.endswith(b' ') for l in lines), 'trailing space')

    def test_empty_or_missing_folder_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            for folder in (Path(tmp), Path(tmp) / 'missing'):
                with self.assertRaisesRegex(RuntimeError, 'No drawing'):
                    cat_api.load_drawings(folder)


if __name__ == '__main__':
    unittest.main()
