import assert from 'node:assert/strict'
import { registerHooks } from 'node:module'
import { test } from 'node:test'

const doubles = new Map([
  ['@hermes/plugin-sdk', "export const ROUTES_AREA = 'routes', SIDEBAR_NAV_AREA = 'nav', useValue = x => x, host = { openWorkspace() {}, state: { focusedSessionProfile: 'local-test', connectionId: 'loopback' } }, useQuery = options => globalThis.queryForTest, useQueryClient = () => ({})"],
  ['react', "export const useState = initial => [initial, () => {}], useRef = () => ({ current: null }), useEffect = () => {}"],
  ['react/jsx-runtime', 'export const jsx = (type, props) => ({ type, props }), jsxs = jsx'],
])
registerHooks({ resolve(specifier, ctx, next) {
  return doubles.has(specifier)
    ? { shortCircuit: true, url: `data:text/javascript,${encodeURIComponent(doubles.get(specifier))}` }
    : next(specifier, ctx)
} })

const { default: plugin, agentSettings, roomQueryOptions, openRoomWorkspace, sendRoomDraftOnKey } = await import('../hermes-contributors/desktop/plugin.js')

test('a room opens as a named workspace tab with a stable non-secret ID', () => {
  const tabs = new Map()
  const workspace = { openWorkspace: (id, options) => { tabs.set(id, options); return () => tabs.delete(id) } }
  const membership = { room_id: 'room1', member_id: 'person1', session: 'private-token' }
  const first = openRoomWorkspace(workspace, {}, 'local-scope', membership)
  openRoomWorkspace(workspace, {}, 'local-scope', membership)
  assert.equal(tabs.size, 1)
  const [[id, tab]] = tabs
  assert.ok(id.startsWith('hermes-contributors:'))
  assert.ok(!id.includes(membership.session))
  assert.equal(tab.title, 'Collaboration room')
  assert.equal(typeof tab.render, 'function')
  assert.ok(!JSON.stringify(tab.render()).includes(membership.session))
  first()
  assert.equal(tabs.size, 0)
})

test('an unsupported Desktop does not silently open a browser preview', () => {
  assert.equal(openRoomWorkspace({}, {}, 'local-scope', { room_id: 'room1' }), null)
})

test('Enter sends while Shift+Enter and IME composition do not', () => {
  let submits = 0
  let prevented = 0
  const event = { key: 'Enter', nativeEvent: {}, preventDefault: () => prevented++,
    currentTarget: { form: { requestSubmit: () => submits++ } } }
  sendRoomDraftOnKey({ ...event, shiftKey: true })
  sendRoomDraftOnKey({ ...event, nativeEvent: { isComposing: true } })
  sendRoomDraftOnKey(event)
  assert.equal(submits, 1)
  assert.equal(prevented, 1)
})

test('the room timeline keeps polling while its window is behind another', () => {
  const options = roomQueryOptions(['key'], () => {})
  assert.equal(options.refetchInterval, 3000)
  assert.equal(options.refetchIntervalInBackground, true)
  assert.equal(options.retry, false)
})

test('local preview is opt-in and the nav opens its registered page', () => {
  const contributions = []
  plugin.register({ register: contribution => contributions.push(contribution) })
  assert.equal(plugin.id, 'hermes-contributors')
  assert.equal(plugin.defaultEnabled, false)
  const route = contributions.find(item => item.area === 'routes')
  const nav = contributions.find(item => item.area === 'nav')
  assert.equal(typeof route.render, 'function')
  assert.equal(route.data.path, '/hermes-contributors')
  assert.deepEqual(nav.data, { path: route.data.path, label: 'Collaborators', codicon: 'comment-discussion' })
})

function flatten(node) {
  if (Array.isArray(node)) return node.flatMap(flatten)
  if (node == null || typeof node === 'boolean') return []
  if (typeof node !== 'object') return [node]
  if (typeof node.type === 'function') return flatten(node.type(node.props))
  return [node, ...flatten(node.props?.children)]
}

test('the registered page opens a human-only create or join flow', () => {
  let route
  plugin.register({ register: item => { if (item.area === 'routes') route = item } })
  const nodes = flatten(route.render())
  assert.ok(nodes.includes('Create room'))
  assert.ok(nodes.includes('Join room'))
})

test('older Desktop builds can still create and join inside the workspace', async () => {
  const { host } = await import('@hermes/plugin-sdk')
  const original = host.openWorkspace
  try {
    delete host.openWorkspace
    let route
    plugin.register({ register: item => { if (item.area === 'routes') route = item } })
    const nodes = flatten(route.render())
    assert.ok(nodes.includes('Create room'))
    assert.ok(nodes.includes('Join room'))
  } finally {
    host.openWorkspace = original
  }
})

test('agent setup separates public nickname from local model and helper choices', () => {
  const form = new FormData()
  form.set('nick', ' Reviewer ')
  form.set('source', 'model')
  form.set('target', ' local-main ')
  form.set('helperModel', ' local-helper ')
  assert.deepEqual(agentSettings(form), {
    public: { nick: 'Reviewer' },
    local: { source: 'model', target: 'local-main', helpers: false, helperModel: '' },
  })
  form.set('helpers', 'on')
  assert.equal(agentSettings(form).local.helperModel, 'local-helper')
  form.set('source', 'agent')
  form.set('target', 'room-reviewer')
  assert.equal(agentSettings(form).local.source, 'agent')
  assert.equal(agentSettings(form).local.target, 'room-reviewer')
})
