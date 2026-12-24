"""Room-scoped, in-memory development server. Not an internet deployment."""
from collections import deque
from itertools import count
from secrets import token_urlsafe
from time import monotonic
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, StringConstraints


class PrivateRoute(APIRoute):
    """Adds no-store to every room response, including rejections.

    Errors are converted here rather than left to the app's exception handlers:
    those build their own responses, which would reach the client without the
    header and without redacting the offending input.
    """

    def get_route_handler(self):
        handle = super().get_route_handler()

        async def private_response(request):
            try:
                response = await handle(request)
            except RequestValidationError:
                response = JSONResponse(status_code=422, content={'detail': 'Invalid room request'})
            except HTTPException as error:
                response = JSONResponse(status_code=error.status_code, content={'detail': error.detail},
                                        headers=error.headers)
            response.headers['Cache-Control'] = 'no-store'
            return response

        return private_response


router = APIRouter(route_class=PrivateRoute)
_rooms = {}
_invites = {}

Nick = Annotated[str, StringConstraints(strict=True, strip_whitespace=True,
                                        min_length=1, max_length=32,
                                        pattern=r'^[A-Za-z0-9][A-Za-z0-9_. -]*$')]
RoomSession = Annotated[str | None, Header(alias='X-Room-Session')]
Preset = Literal['classic', 'dusk', 'forest']


class Payload(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Person(Payload):
    nick: Nick


class Join(Person):
    invite: Annotated[str, StringConstraints(min_length=20, max_length=64)]


class Wallpaper(Payload):
    preset: Preset


class Agent(Payload):
    nick: Nick | None


class Draft(Payload):
    text: Annotated[str, StringConstraints(strict=True, strip_whitespace=True,
                                          min_length=1, max_length=2000)]


def member_session(room_id, nick, owner=False):
    room = _rooms[room_id]
    now = monotonic()
    for token, expires in list(room['expiry'].items()):
        if expires <= now:
            del room['expiry'][token]
            del room['members'][token]
    people = room['members']
    if len(people) >= 16:
        raise HTTPException(409, 'Room is full')
    ensure_nick(room, nick)
    token = token_urlsafe(32)
    member_id = token_urlsafe(12)
    people[token] = {'id': member_id, 'nick': nick, 'owner': owner, 'agent': None}
    room['expiry'][token] = now + 3600
    return {'room_id': room_id, 'session': token, 'member_id': member_id}


def ensure_nick(room, nick, ignore_agent_of=None):
    for member in room['members'].values():
        agent = member['agent'] if member['id'] != ignore_agent_of else None
        if any(name and name.casefold() == nick.casefold() for name in (member['nick'], agent)):
            raise HTTPException(409, 'That name is already in use')


def authorized(room_id, session, owner=False):
    room = _rooms.get(room_id)
    member = room['members'].get(session) if room else None
    now = monotonic()
    if not member or min(room['expiry'][session], room['ends']) <= now or (owner and not member['owner']):
        raise HTTPException(403, 'Room access denied')
    return room, member


@router.post('/rooms', status_code=201)
async def create(person: Person):
    now = monotonic()
    for expired, room in list(_rooms.items()):
        if room['ends'] <= now:
            del _rooms[expired]
    prune_invites(now)
    if len(_rooms) >= 32:
        raise HTTPException(503, 'Preview room capacity reached; restart the test backend')
    room_id = token_urlsafe(12)
    _rooms[room_id] = {'members': {}, 'expiry': {}, 'ends': now + 3600, 'wallpaper': 'classic',
                       'messages': deque(maxlen=100), 'sequence': count(1)}
    return member_session(room_id, person.nick, owner=True)


def prune_invites(now):
    for token, (room_id, expiry) in list(_invites.items()):
        if expiry <= now or room_id not in _rooms:
            del _invites[token]


@router.post('/rooms/{room_id}/invites', status_code=201)
async def mint_invite(room_id: str, session: RoomSession = None):
    room, _ = authorized(room_id, session, owner=True)
    now = monotonic()
    prune_invites(now)
    if sum(target == room_id for target, _ in _invites.values()) >= 16:
        raise HTTPException(409, 'Too many pending invites')
    token = token_urlsafe(24)
    _invites[token] = (room_id, min(now + 600, room['ends']))
    return {'invite': token}


@router.post('/join', status_code=201)
async def join(payload: Join):
    invite = _invites.get(payload.invite)
    if not invite or invite[1] <= monotonic() or invite[0] not in _rooms:
        raise HTTPException(403, 'Invite is invalid, expired, or already used')
    result = member_session(invite[0], payload.nick)
    del _invites[payload.invite]
    return result


@router.get('/rooms/{room_id}')
async def snapshot(room_id: str, session: RoomSession = None):
    room, _ = authorized(room_id, session)
    now = monotonic()
    members = [member for token, member in room['members'].items() if room['expiry'][token] > now]
    return {'wallpaper': room['wallpaper'], 'members': members,
            'messages': list(room['messages'])}


@router.post('/rooms/{room_id}/messages', status_code=201)
async def send(room_id: str, draft: Draft, session: RoomSession = None):
    room, member = authorized(room_id, session)
    message = {'id': next(room['sequence']), 'author': member['nick'], 'text': draft.text}
    room['messages'].append(message)
    return message


@router.put('/rooms/{room_id}/wallpaper')
async def set_wallpaper(room_id: str, wallpaper: Wallpaper, session: RoomSession = None):
    room, _ = authorized(room_id, session, owner=True)
    room['wallpaper'] = wallpaper.preset
    return wallpaper


@router.put('/rooms/{room_id}/agent')
async def set_agent(room_id: str, agent: Agent, session: RoomSession = None):
    room, member = authorized(room_id, session)
    if agent.nick:
        ensure_nick(room, agent.nick, ignore_agent_of=member['id'])
    member['agent'] = agent.nick
    return agent


@router.delete('/rooms/{room_id}/members/{member_id}', status_code=204)
async def revoke(room_id: str, member_id: str, session: RoomSession = None):
    room, _ = authorized(room_id, session, owner=True)
    for token, member in room['members'].items():
        if member['id'] == member_id and not member['owner']:
            del room['members'][token]
            del room['expiry'][token]
            return Response(status_code=204)
    raise HTTPException(404, 'No removable member with that ID')


# Desktop's scoped REST SDK accepts JSON bodies but not custom headers.
# The bridge accepts only fixed operations and never puts room secrets in URLs.
class Command(Payload):
    action: Literal['snapshot', 'invite', 'message', 'wallpaper', 'agent', 'revoke']
    session: Annotated[str, StringConstraints(min_length=20, max_length=64)]
    # Bounded like the direct route payloads so a huge body fails on the field, not in the handler.
    text: Annotated[str, StringConstraints(max_length=2000)] | None = None
    preset: Preset | None = None
    nick: Nick | None = None
    member_id: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None


@router.post('/rooms/{room_id}/commands')
async def command(room_id: str, command: Command):
    action, session = command.action, command.session
    if action == 'snapshot':
        return await snapshot(room_id, session)
    if action == 'invite':
        return await mint_invite(room_id, session)
    if action == 'agent' and 'nick' in command.model_fields_set:
        return await set_agent(room_id, Agent(nick=command.nick), session)
    if action == 'message' and command.text and 1 <= len(command.text.strip()) <= 2000:
        return await send(room_id, Draft(text=command.text), session)
    if action == 'wallpaper' and command.preset:
        return await set_wallpaper(room_id, Wallpaper(preset=command.preset), session)
    if action == 'revoke' and command.member_id:
        await revoke(room_id, command.member_id, session)
        return {'ok': True}
    raise HTTPException(422, 'Required command data is missing or invalid')
