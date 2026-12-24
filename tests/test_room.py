import unittest

from fastapi.testclient import TestClient
from test_timeline import load_client


def auth(token):
    return {'X-Room-Session': token}


class RoomTests(unittest.TestCase):
    def setUp(self):
        self.alice = load_client()
        self.bob = TestClient(self.alice.app, base_url=str(self.alice.base_url))
        response = self.alice.post('rooms', json={'nick': 'Alice'})
        self.assertEqual(response.status_code, 201)
        self.session = response.json()
        self.path = f'rooms/{self.session["room_id"]}'
        self.owner = auth(self.session['session'])

    def invite_and_join(self):
        invite = self.alice.post(f'{self.path}/invites', headers=self.owner).json()['invite']
        response = self.bob.post('join', json={'nick': 'Bob', 'invite': invite})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.bob.post('join', json={'nick': 'Eve', 'invite': invite}).status_code, 403)
        return auth(response.json()['session'])

    def test_two_members_share_timeline_roster_and_wallpaper(self):
        guest = self.invite_and_join()
        self.assertEqual(self.bob.get(self.path).status_code, 403)
        self.assertEqual(self.bob.put(f'{self.path}/wallpaper', json={'preset': 'dusk'}, headers=guest).status_code, 403)
        self.assertEqual(self.alice.put(f'{self.path}/wallpaper', json={'preset': 'dusk'}, headers=self.owner).status_code, 200)
        self.assertEqual(self.bob.put(f'{self.path}/agent', json={'nick': 'Reviewer'}, headers=guest).status_code, 200)
        self.assertEqual(self.bob.post(f'{self.path}/messages', json={'text': 'Hello Alice'}, headers=guest).status_code, 201)
        snapshot = self.alice.get(self.path, headers=self.owner).json()
        self.assertEqual(snapshot['wallpaper'], 'dusk')
        self.assertEqual([(m['nick'], m['agent']) for m in snapshot['members']], [('Alice', None), ('Bob', 'Reviewer')])
        self.assertEqual(snapshot['messages'][0]['text'], 'Hello Alice')
        self.assertEqual(snapshot['messages'][0]['author'], 'Bob')
        self.assertEqual(self.bob.put(f'{self.path}/agent', json={'nick': 'Reviewer', 'model': 'private'}, headers=guest).status_code, 422)
        self.assertEqual(self.bob.put(f'{self.path}/agent', json={'nick': None}, headers=guest).status_code, 200)
        self.assertIsNone(self.alice.get(self.path, headers=self.owner).json()['members'][1]['agent'])
        self.assertEqual(self.bob.put(f'{self.path}/agent', json={'nick': 'Alice'}, headers=guest).status_code, 409)

    def test_room_sessions_cannot_cross_rooms_and_revocation_is_immediate(self):
        guest = self.invite_and_join()
        other = self.alice.post('rooms', json={'nick': 'Other'}).json()
        self.assertEqual(self.bob.get(f'rooms/{other["room_id"]}', headers=guest).status_code, 403)
        members = self.alice.get(self.path, headers=self.owner).json()['members']
        self.assertEqual(self.alice.delete(f'{self.path}/members/{members[1]["id"]}', headers=self.owner).status_code, 204)
        self.assertEqual(self.bob.get(self.path, headers=guest).status_code, 403)
        self.assertEqual(self.bob.post(f'{self.path}/messages', json={'text': 'Late'}, headers=guest).status_code, 403)

    def test_every_room_response_forbids_storage_including_rejections(self):
        guest = self.invite_and_join()
        token = guest['X-Room-Session']
        denials = [
            self.bob.get(self.path),
            self.bob.post(f'{self.path}/messages', json={'text': 'hi'}),
            self.bob.post(f'{self.path}/messages', json={'text': 'hi'}, headers={'X-Room-Session': 'y' * 32}),
            self.bob.post(f'{self.path}/commands', json={'action': 'invite', 'session': token}),
            self.bob.post(f'{self.path}/commands', json={'action': 'snapshot', 'session': token}),
            self.alice.get('rooms/does-not-exist', headers=self.owner),
            self.alice.post(f'{self.path}/commands', json={'action': 'snapshot'}),
            self.alice.post('join', json={'nick': 'Nobody', 'invite': 'x' * 24}),
        ]
        self.assertEqual([r.status_code for r in denials], [403, 403, 403, 403, 200, 403, 422, 403])
        for response in denials:
            with self.subTest(status=response.status_code, url=response.request.url):
                self.assertEqual(response.headers.get('Cache-Control'), 'no-store')
        snapshots = [r for r in denials if r.status_code == 200]
        for response in snapshots:
            self.assertNotIn(token, response.text)

    def test_a_rejected_join_costs_no_invite_and_a_taken_nick_is_refused(self):
        invite = self.alice.post(f'{self.path}/invites', headers=self.owner).json()['invite']
        clash = self.bob.post('join', json={'nick': 'Alice', 'invite': invite})
        self.assertEqual(clash.status_code, 409)
        self.assertNotIn(invite, clash.text)
        joined = self.bob.post('join', json={'nick': 'Bob', 'invite': invite})
        self.assertEqual(joined.status_code, 201)
        self.assertEqual(self.bob.post('join', json={'nick': 'Cara', 'invite': invite}).status_code, 403)

    def test_a_member_cannot_name_an_agent_after_any_person_or_agent(self):
        guest = self.invite_and_join()
        token = guest
        self.assertEqual(self.bob.put(f'{self.path}/agent', json={'nick': 'Bob'}, headers=token).status_code, 409)
        self.assertEqual(self.alice.put(f'{self.path}/agent', json={'nick': 'Alice'}, headers=self.owner).status_code, 409)
        self.assertEqual(self.alice.put(f'{self.path}/agent', json={'nick': 'Reviewer'}, headers=self.owner).status_code, 200)
        self.assertEqual(self.bob.put(f'{self.path}/agent', json={'nick': 'reviewer'}, headers=token).status_code, 409)
        self.assertEqual(self.bob.put(f'{self.path}/agent', json={'nick': 'Reviewer'}, headers=token).status_code, 409)

    def test_only_the_owner_may_revoke_and_expired_members_leave_the_nicklist(self):
        from unittest.mock import patch

        guest = self.invite_and_join()
        members = self.alice.get(self.path, headers=self.owner).json()['members']
        member_id = next(member['id'] for member in members if member['nick'] == 'Bob')
        self.assertEqual(self.bob.delete(f'{self.path}/members/{member_id}', headers=guest).status_code, 403)
        self.assertEqual(self.alice.delete(f'{self.path}/members/{member_id}', headers=self.owner).status_code, 204)
        self.assertEqual(self.alice.delete(f'{self.path}/members/{member_id}', headers=self.owner).status_code, 404)
        remaining = self.alice.get(self.path, headers=self.owner).json()['members']
        self.assertEqual([member['nick'] for member in remaining], ['Alice'])

        with patch.object(self.alice.app.state.preview, 'monotonic', return_value=100):
            spare = self.alice.post('rooms', json={'nick': 'Spare'}).json()
        with patch.object(self.alice.app.state.preview, 'monotonic', return_value=100):
            invite = self.alice.post(f'rooms/{spare["room_id"]}/invites', headers=auth(spare['session'])).json()['invite']
            self.bob.post('join', json={'nick': 'Ghost', 'invite': invite})
        with patch.object(self.alice.app.state.preview, 'monotonic', return_value=100 + 3601):
            listing = self.alice.get(f'rooms/{spare["room_id"]}', headers=auth(spare['session']))
        self.assertEqual(listing.status_code, 403)

    def test_the_desktop_bridge_refuses_oversized_or_malformed_commands(self):
        guest = self.invite_and_join()
        token = guest['X-Room-Session']
        url = f'{self.path}/commands'
        oversized = [{'action': 'message', 'session': token, 'text': 'a' * 2001},
                     {'action': 'agent', 'session': token, 'nick': 'N' * 33},
                     {'action': 'revoke', 'session': token, 'member_id': 'm' * 65},
                     {'action': 'snapshot', 'session': token, 'extra': True},
                     {'action': 'message', 'session': token, 'text': 42}]
        for body in oversized:
            with self.subTest(body=str(body)[:48]):
                response = self.bob.post(url, json=body)
                self.assertEqual(response.status_code, 422)
                self.assertNotIn(token, response.text)
        before = self.alice.get(self.path, headers=self.owner).json()
        self.assertEqual(before['messages'], [])
        self.assertEqual(len(before['members']), 2)

    def test_expired_invite_cannot_be_redeemed(self):
        from unittest.mock import patch

        with patch.object(self.alice.app.state.preview, 'monotonic', return_value=600):
            invite = self.alice.post(f'{self.path}/invites', headers=self.owner).json()['invite']
        with patch.object(self.alice.app.state.preview, 'monotonic', return_value=5000):
            self.assertEqual(self.bob.post('join', json={'nick': 'Bob', 'invite': invite}).status_code, 403)

    def test_desktop_commands_keep_session_in_body_and_obey_permissions(self):
        guest = self.invite_and_join()['X-Room-Session']
        url = f'{self.path}/commands'
        self.assertEqual(self.bob.post(url, json={'action': 'invite', 'session': guest}).status_code, 403)
        self.assertEqual(self.bob.post(url, json={'action': 'message', 'session': guest, 'text': 'via the plugin'}).status_code, 200)
        result = self.alice.post(url, json={'action': 'snapshot', 'session': self.session['session']}).json()
        self.assertEqual(result['messages'][0]['text'], 'via the plugin')
        self.assertNotIn(guest, str(result))
        self.assertEqual(self.bob.post(url, json={'action': 'agent', 'session': guest, 'nick': 'Alice'}).status_code, 409)
        self.assertEqual(self.bob.post(url, json={'action': 'agent', 'session': guest}).status_code, 422)

    def test_invalid_credentials_are_not_echoed_by_validation(self):
        token = self.session['session']
        response = self.alice.post(f'{self.path}/commands', json={'session': token})
        self.assertEqual(response.status_code, 422)
        self.assertNotIn(token, response.text)
        invite = self.alice.post(f'{self.path}/invites', headers=self.owner).json()['invite']
        response = self.bob.post('join', json={'invite': invite})
        self.assertEqual(response.status_code, 422)
        self.assertNotIn(invite, response.text)

    def test_member_session_expires(self):
        from unittest.mock import patch

        with patch.object(self.alice.app.state.preview, 'monotonic', return_value=100):
            response = self.alice.post('rooms', json={'nick': 'Carla'}).json()
        with patch.object(self.alice.app.state.preview, 'monotonic', return_value=100000):
            self.assertEqual(self.alice.get(f'rooms/{response["room_id"]}', headers=auth(response['session'])).status_code, 403)
