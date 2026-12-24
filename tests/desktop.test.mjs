import assert from 'node:assert/strict'
import { registerHooks } from 'node:module'
import { test } from 'node:test'

const doubles = new Map([
  ['@hermes/plugin-sdk', "export const ROUTES_AREA = 'routes', SIDEBAR_NAV_AREA = 'nav', useValue = x => x, host = { state: { focusedSessionProfile: 'local-test', connectionId: 'loopback' } }, useQuery = () => globalThis.queryForTest, useMutation = () => ({ isPending: false }), useQueryClient = () => ({})"],
  ['react', "export const useState = () => ['Example', () => {}]"],
  ['react/jsx-runtime', 'export const jsx = (type, props) => ({ type, props }), jsxs = jsx'],
])
registerHooks({ resolve(specifier, ctx, next) {
  return doubles.has(specifier)
    ? { shortCircuit: true, url: `data:text/javascript,${encodeURIComponent(doubles.get(specifier))}` }
    : next(specifier, ctx)
} })

const { default: plugin } = await import('../hermes-contributors/desktop/plugin.js')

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

test('a failed refresh leaves cached messages readable and sending available', () => {
  let route
  plugin.register({ register: item => { if (item.area === 'routes') route = item } })
  globalThis.queryForTest = { data: { messages: [{ id: 1, text: 'Cached idea' }] }, isError: true, isSuccess: false }
  const nodes = flatten(route.render())
  assert.ok(nodes.includes('Cached idea'))
  assert.ok(nodes.some(node => node?.props?.role === 'alert'))
  assert.equal(nodes.find(node => node?.type === 'button').props.disabled, false)
})
