import { ROUTES_AREA, SIDEBAR_NAV_AREA, host, useValue, useQuery, useQueryClient } from '@hermes/plugin-sdk'
import { useEffect, useRef, useState } from 'react'
import { jsx, jsxs } from 'react/jsx-runtime'

const path = '/hermes-contributors'
const nickPattern = '[A-Za-z0-9][A-Za-z0-9_. \\-]*'
const panel = { border: '1px solid var(--ui-stroke-secondary)', borderRadius: 12, padding: 14, minWidth: 0 }
const stack = { display: 'grid', gap: 10 }
const controls = { display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center' }
const presets = {
  classic: 'transparent',
  dusk: 'linear-gradient(120deg, color-mix(in srgb, #9c74df 42%, transparent), color-mix(in srgb, #e79668 30%, transparent))',
  forest: 'linear-gradient(120deg, color-mix(in srgb, #239d62 40%, transparent), color-mix(in srgb, #2ea6bd 30%, transparent))',
}
const post = (ctx, path, body) => ctx.rest(path, { method: 'POST', body, timeoutMs: 8000 })
const value = (form, key) => String(form.get(key) ?? '').trim()
const field = (label, name, options = {}) => jsxs('label', { style: stack, children: [label, jsx('input', { name, ...options })] })
const submit = (text, disabled) => jsx('button', { type: 'submit', disabled, children: text })

// Do not cache invitation codes, session replies, or local model IDs in React Query mutations.
function useLocalAction(run, done) {
  const locked = useRef(false)
  const [state, setState] = useState({})
  return { ...state, reset: () => { if (!locked.current) setState({}) }, mutate: async request => {
    if (locked.current) return
    locked.current = true
    setState({ isPending: true })
    try {
      await done(await run(request), request)
      setState({})
    } catch {
      setState({ isError: true, name: request.name })
    } finally {
      locked.current = false
    }
  } }
}

export function agentSettings(form) {
  const helpers = form.get('helpers') === 'on'
  return {
    public: { nick: value(form, 'nick') },
    local: { source: value(form, 'source') === 'agent' ? 'agent' : 'model', target: value(form, 'target'),
      helpers, helperModel: helpers ? value(form, 'helperModel') : '' },
  }
}

// A chat must keep receiving while its window sits behind another: React Query pauses
// refetchInterval for hidden windows unless background refetching is enabled.
export function roomQueryOptions(queryKey, queryFn) {
  return { queryKey, queryFn, refetchInterval: 3000, refetchIntervalInBackground: true, retry: false, gcTime: 0 }
}

export function openRoomWorkspace(workspace, ctx, scope, membership) {
  if (typeof workspace.openWorkspace !== 'function') return null
  const id = `hermes-contributors:${JSON.stringify([scope, membership.room_id])}`
  let close
  close = workspace.openWorkspace(id, {
    title: 'Collaboration room', minWidth: '24rem',
    render: () => jsx(RoomTab, { close: () => close?.() }),
  })
  function RoomTab({ close }) {
    const current = useRoomScope()
    if (current !== scope) return jsx('p', { role: 'status', children: 'Switch back to the room’s Hermes connection and agent to continue.' })
    return jsx(Room, { ctx, scope, membership, onExit: close })
  }
  return close
}

export function sendRoomDraftOnKey(event) {
  if (event.key !== 'Enter' || event.shiftKey || event.ctrlKey || event.metaKey || event.altKey ||
      event.nativeEvent?.isComposing || event.nativeEvent?.keyCode === 229) return
  event.preventDefault()
  event.currentTarget.form?.requestSubmit()
}

function Lobby({ ctx, onJoin }) {
  const entry = useLocalAction(({ invite, nick }) => invite ? post(ctx, '/join', { invite, nick }) : post(ctx, '/rooms', { nick }), onJoin)
  const form = (joining) => jsxs('form', { style: { ...panel, ...stack }, onSubmit: event => {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    if (!entry.isPending) entry.mutate({ nick: value(data, 'nick'), invite: joining ? value(data, 'invite') : '' })
  }, children: [
    field('Your nickname', 'nick', { maxLength: 32, pattern: nickPattern, required: true }),
    joining ? field('Invite code', 'invite', { maxLength: 64, required: true, autoComplete: 'off' }) : null,
    submit(joining ? 'Join room' : 'Create room', entry.isPending),
  ] })
  return jsxs('section', { style: stack, children: [
    jsx('p', { children: 'Create a room or join with a one-time invite. This developer preview only connects windows on the same test backend.' }),
    form(false), form(true),
    entry.isError ? jsx('p', { role: 'alert', children: 'Could not enter the room. Check the nickname, invite, and test backend.' }) : null,
  ] })
}

function AgentDialog({ current, publicNick, save, remove, pending, failed, onClose }) {
  const dialog = useRef(null)
  const [source, setSource] = useState(current?.source ?? 'model')
  const [helpers, setHelpers] = useState(current?.helpers ?? false)
  useEffect(() => { if (!dialog.current.open) dialog.current.showModal() }, [])
  return jsx('dialog', { ref: dialog, onClose, 'aria-label': 'Bring an AI', style: { ...panel, maxWidth: 460, width: '90%' }, children:
    jsxs('form', { style: stack, onSubmit: event => {
      event.preventDefault()
      const settings = agentSettings(new FormData(event.currentTarget))
      if (!pending && settings.public.nick && settings.local.target) save(settings)
    }, children: [
      jsx('h2', { children: 'Bring an AI' }),
      jsx('p', { children: 'The room sees your AI’s nickname only. This preview saves your choices for this window but does not run models.' }),
      field('Public AI nickname', 'nick', { required: true, pattern: nickPattern, maxLength: 32, defaultValue: publicNick ?? '' }),
      jsxs('label', { style: stack, children: ['Use an existing room agent or a model', jsxs('select', { name: 'source', value: source, onChange: event => setSource(event.target.value), children: [
        jsx('option', { value: 'model', children: 'Choose a model' }),
        jsx('option', { value: 'agent', children: 'Use a room agent' }),
      ] })] }),
      jsx('div', { children: field(source === 'model' ? 'Local model ID' : 'Local room agent name', 'target', {
        required: true, maxLength: 120, defaultValue: current?.source === source ? current.target : '',
      }) }, source),
      jsxs('label', { children: [jsx('input', { type: 'checkbox', name: 'helpers', checked: helpers, onChange: event => setHelpers(event.target.checked) }), ' Allow subagents'] }),
      helpers ? field('Helper model ID (blank uses the parent’s model)', 'helperModel', { maxLength: 120, defaultValue: current?.helperModel ?? '' }) : null,
      failed ? jsx('p', { role: 'alert', children: 'Could not update the roster. The nickname may already be in use.' }) : null,
      jsxs('div', { style: controls, children: [submit('Save AI setup', pending),
        publicNick ? jsx('button', { type: 'button', onClick: remove, disabled: pending, children: 'Remove AI' }) : null,
        jsx('button', { type: 'button', onClick: () => dialog.current.close(), children: pending ? 'Dismiss' : 'Cancel' })] }),
    ] }),
  })
}

function Room({ ctx, scope, membership, onExit, closeLabel = 'Close tab' }) {
  const [draft, setDraft] = useState('')
  const [invite, setInvite] = useState('')
  const [localConfig, setLocalConfig] = useState(null)
  const [hideWallpaper, setHideWallpaper] = useState(false)
  const [showAgent, setShowAgent] = useState(false)
  const [confirmRevoke, setConfirmRevoke] = useState(null)
  const timeline = useRef(null)
  const follow = useRef(true)
  const client = useQueryClient()
  const queryKey = ['hermes-contributors', scope, membership.room_id, membership.member_id]
  const action = (name, args) => {
    const { connectionId, focusedSessionProfile } = host.state
    if (scope !== JSON.stringify([readAtom(connectionId), readAtom(focusedSessionProfile)])) throw new Error('Room connection changed')
    return post(ctx, `/rooms/${membership.room_id}/commands`, { action: name, session: membership.session, ...args })
  }
  const room = useQuery(roomQueryOptions(queryKey, () => action('snapshot')))
  const change = useLocalAction(({ name, args }) => action(name, args), (result, request) => {
    if (request.name === 'message') { follow.current = true; setDraft('') }
    if (request.name === 'invite') setInvite(result.invite)
    if (request.name === 'agent') {
      setLocalConfig(request.local)
      setShowAgent(false)
    }
    return client.invalidateQueries({ queryKey })
  })
  const act = (name, args, local) => { if (!change.isPending) change.mutate({ name, args, local }) }
  const lastMessage = room.data?.messages.at(-1)?.id
  useEffect(() => {
    if (follow.current && timeline.current) timeline.current.scrollTop = timeline.current.scrollHeight
  }, [lastMessage, room.isError])
  const exit = jsx('button', { type: 'button', onClick: onExit, children: closeLabel })
  if (room.isError) return jsxs('section', { children: [jsx('p', { role: 'alert', children: 'Room unavailable or access removed. The timeline is hidden until access is confirmed again.' }), exit] })
  if (!room.data) return jsxs('section', { children: ['Loading room…', exit] })
  const { messages, members, wallpaper } = room.data
  const me = members.find(member => member.id === membership.member_id)
  if (!me) return exit
  return jsxs('main', { 'aria-label': 'Collaboration room', style: {
    display: 'grid', gridTemplateRows: 'auto auto minmax(0, 1fr) auto auto', gap: 12,
    boxSizing: 'border-box', height: '100%', minHeight: 0, padding: 16,
    background: hideWallpaper ? undefined : (presets[wallpaper] ?? presets.classic),
  }, children: [
    jsxs('div', { style: controls, children: [
      jsx('strong', { children: 'Collaboration room' }),
      jsx('button', { type: 'button', disabled: change.isPending, onClick: () => { change.reset(); setShowAgent(true) }, children: me.agent ? 'Edit AI setup' : 'Bring an AI' }),
      jsx('button', { type: 'button', onClick: () => setHideWallpaper(v => !v), children: hideWallpaper ? 'Show wallpaper' : 'Hide wallpaper' }),
      exit,
    ] }),
    me.owner ? jsxs('div', { style: controls, children: [
      jsx('button', { type: 'button', disabled: change.isPending, onClick: () => act('invite'), children: 'Create invite' }),
      jsxs('label', { children: ['Shared wallpaper ', jsx('select', { value: wallpaper, disabled: change.isPending,
        onChange: event => act('wallpaper', { preset: event.target.value }),
        children: Object.keys(presets).map(preset => jsx('option', { value: preset, children: preset }, preset)),
      })] }),
      invite ? jsx('output', { children: `One-time invite: ${invite}` }) : null,
    ] }) : jsx('div', {}),
    jsxs('div', { style: { display: 'flex', flexWrap: 'wrap', alignContent: 'stretch', gap: 12, minHeight: 0, overflow: 'auto' }, children: [
      jsxs('div', { style: { display: 'grid', gridTemplateRows: 'minmax(0, 1fr) auto', gap: 10, flex: '1 1 420px', minWidth: 0, minHeight: 'min(100%, 320px)' }, children: [
        jsx('section', { ref: timeline, role: 'log', 'aria-label': 'Timeline', 'aria-relevant': 'additions text', style: { ...panel, overflow: 'auto', minHeight: 0 },
          onScroll: ({ currentTarget: el }) => { follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 48 },
          children: messages.length ? messages.map(message => jsxs('p', { style: { whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' },
            children: [jsx('strong', { children: `${message.author}: ` }), message.text] }, message.id)) : 'No messages yet.' }),
        jsxs('form', { style: stack, onSubmit: event => { event.preventDefault(); if (draft.trim()) act('message', { text: draft.trim() }) }, children: [
          jsx('textarea', { 'aria-label': 'Room message', placeholder: 'Message the room', value: draft, rows: 2, maxLength: 2000, disabled: change.isPending, onKeyDown: sendRoomDraftOnKey, onChange: event => setDraft(event.target.value) }),
          submit('Send', change.isPending || !draft.trim()),
        ] }),
      ] }),
      jsxs('aside', { style: { ...panel, flex: '1 1 210px', maxWidth: 'min(100%, 270px)', overflow: 'auto' }, 'aria-label': 'Room nicklist', children: [jsx('h2', { children: 'Nicklist' }),
        jsx('ul', { children: members.map(member => jsxs('li', { children: [member.nick, member.id === me.id ? ' (you)' : '',
          member.agent ? jsx('ul', { children: jsx('li', { children: `${member.agent} · configured (not running)` }) }) : null,
          me.owner && !member.owner ? jsxs('span', { children: confirmRevoke === member.id
            // Removing a member cannot be undone from this window, so ask once.
            ? [jsx('button', { type: 'button', disabled: change.isPending, 'aria-label': `Confirm revoking access for ${member.nick}`,
                onClick: () => { setConfirmRevoke(null); act('revoke', { member_id: member.id }) }, children: 'Confirm revoke' }, 'go'),
               jsx('button', { type: 'button', onClick: () => setConfirmRevoke(null), children: 'Cancel' }, 'no')]
            : jsx('button', { type: 'button', disabled: change.isPending, 'aria-label': `Revoke access for ${member.nick}`,
                onClick: () => setConfirmRevoke(member.id), children: 'Revoke access' }) }) : null,
        ] }, member.id)) }),
      ] }),
    ] }),
    change.isError && (change.name !== 'agent' || !showAgent) ? jsx('p', { role: 'alert', children: 'The room change was not confirmed. Check the latest room state before retrying.' }) : null,
    showAgent ? jsx(AgentDialog, { current: localConfig, publicNick: me.agent, pending: change.isPending, onClose: () => setShowAgent(false),
      failed: change.isError && change.name === 'agent',
      save: data => act('agent', data.public, data.local), remove: () => act('agent', { nick: null }, null),
    }) : null,
  ] })
}

function Workspace({ ctx, scope }) {
  const [inline, setInline] = useState(null)
  if (inline) return jsx(Room, { ctx, scope, membership: inline, closeLabel: 'Back to Collaborators', onExit: () => setInline(null) })
  return jsxs('main', { style: { height: '100%', overflow: 'auto', padding: '24px', maxWidth: 1050, margin: '0 auto' }, children: [
    jsx('small', { children: 'DEVELOPER PREVIEW · LOCAL BACKEND' }),
    jsx('h1', { children: 'Collaborators' }),
    jsx(Lobby, { ctx, onJoin: membership => {
      if (!openRoomWorkspace(host, ctx, scope, membership)) setInline(membership)
    } }),
  ] })
}

const readAtom = atom => typeof atom?.get === 'function' ? atom.get() : atom

function useRoomScope() {
  const profile = useValue(host.state.focusedSessionProfile)
  const connection = useValue(host.state.connectionId)
  return JSON.stringify([connection, profile])
}

function Page({ ctx }) {
  const scope = useRoomScope()
  return jsx(Workspace, { ctx, scope }, scope)
}

export default {
  id: 'hermes-contributors',
  name: 'Hermes Contributors',
  defaultEnabled: false,
  register(ctx) {
    ctx.register({ id: 'page', area: ROUTES_AREA, data: { path }, render: () => jsx(Page, { ctx }) })
    ctx.register({ id: 'nav', area: SIDEBAR_NAV_AREA, data: { path, label: 'Collaborators', codicon: 'comment-discussion' } })
  },
}
