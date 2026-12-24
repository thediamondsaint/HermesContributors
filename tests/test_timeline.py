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
    app.state.preview = module
    app.include_router(module.router, prefix='/api/plugins/hermes-contributors')
    return TestClient(app, base_url='http://testserver/api/plugins/hermes-contributors/')


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.client = load_client()
        room = self.client.post('rooms', json={'nick': 'Owner'}).json()
        self.path = f'rooms/{room["room_id"]}'
        self.headers = {'X-Room-Session': room['session']}

    def messages(self, client):
        return client.get(self.path, headers=self.headers).json()['messages']

    def send(self, payload):
        return self.client.post(f'{self.path}/messages', json=payload, headers=self.headers)

    def test_message_post_appears_in_a_separate_clients_timeline(self):
        sender = self.client
        reader = TestClient(sender.app, base_url=str(sender.base_url))
        self.assertEqual(self.messages(reader), [])
        first = self.send({'text': '  First idea  '})
        second = self.send({'text': 'Second idea'})
        self.assertEqual((first.status_code, second.status_code), (201, 201))
        self.assertEqual(self.messages(reader), [first.json(), second.json()])
        self.assertEqual(first.json()['text'], 'First idea')
        self.assertLess(first.json()['id'], second.json()['id'])

    def test_validation_never_adds_invalid_messages(self):
        for payload in ({'text': '  '}, {'text': 'a' * 2001}, {'text': 123},
                        {'text': 'hello', 'author': 'Impersonated'}):
            with self.subTest(payload=str(payload)[:40]):
                self.assertEqual(self.send(payload).status_code, 422)
        self.assertEqual(self.messages(self.client), [])

    def test_timeline_retains_only_last_hundred_messages(self):
        for index in range(101):
            self.assertEqual(self.send({'text': str(index)}).status_code, 201)
        messages = self.messages(self.client)
        self.assertEqual([message['text'] for message in messages], list(map(str, range(1, 101))))
