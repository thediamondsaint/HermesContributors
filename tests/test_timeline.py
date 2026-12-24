import importlib.util
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


def load_client():
    path = ROOT / 'hermes-contributors' / 'dashboard' / 'plugin_api.py'
    spec = importlib.util.spec_from_file_location('plugin_api', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = FastAPI()
    app.include_router(module.router, prefix='/api/plugins/hermes-contributors')
    return TestClient(app, base_url='http://testserver/api/plugins/hermes-contributors/')


class TimelineTests(unittest.TestCase):
    def test_message_post_appears_in_a_separate_clients_timeline(self):
        sender = load_client()
        reader = TestClient(sender.app, base_url=str(sender.base_url))
        self.assertEqual(reader.get('timeline').json(), {'messages': []})
        first = sender.post('timeline', json={'text': '  First idea  '})
        second = sender.post('timeline', json={'text': 'Second idea'})
        self.assertEqual((first.status_code, second.status_code), (201, 201))
        self.assertEqual(reader.get('timeline').json()['messages'], [first.json(), second.json()])
        self.assertEqual(first.json()['text'], 'First idea')
        self.assertLess(first.json()['id'], second.json()['id'])

    def test_validation_never_adds_invalid_messages(self):
        client = load_client()
        for payload in ({'text': '  '}, {'text': 'a' * 2001}, {'text': 123},
                        {'text': 'hello', 'author': 'Impersonated'}):
            with self.subTest(payload=str(payload)[:40]):
                self.assertEqual(client.post('timeline', json=payload).status_code, 422)
        self.assertEqual(client.get('timeline').json(), {'messages': []})

    def test_timeline_retains_only_last_hundred_messages(self):
        client = load_client()
        for index in range(101):
            self.assertEqual(client.post('timeline', json={'text': str(index)}).status_code, 201)
        messages = client.get('timeline').json()['messages']
        self.assertEqual([message['text'] for message in messages], list(map(str, range(1, 101))))
