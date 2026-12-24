import { ROUTES_AREA, SIDEBAR_NAV_AREA, host, useValue, useQuery, useMutation, useQueryClient } from '@hermes/plugin-sdk'
import { useState } from 'react'
import { jsx, jsxs } from 'react/jsx-runtime'

const path = '/hermes-contributors'
const content = { maxWidth: 820, padding: '28px 24px', margin: '0 auto' }
const card = { border: '1px solid var(--ui-stroke-secondary)', borderRadius: 12, padding: 14 }
const muted = { color: 'var(--ui-text-secondary)' }

function Timeline({ ctx, scope }) {
  const [draft, setDraft] = useState('')
  const client = useQueryClient()
  const queryKey = ['hermes-contributors', scope, 'timeline']
  const timeline = useQuery({ queryKey, queryFn: () => ctx.rest('/timeline'), refetchInterval: 4000, retry: false })
  const send = useMutation({
    mutationFn: text => ctx.rest('/timeline', { method: 'POST', body: { text } }),
    onSuccess: () => {
      setDraft('')
      return client.invalidateQueries({ queryKey })
    },
  })
  const messages = timeline.data?.messages ?? []
  return jsxs('main', { style: { height: '100%', overflow: 'auto' }, children: [
    jsxs('div', { style: content, children: [
      jsx('small', { style: muted, children: 'DEVELOPER PREVIEW / LOCAL TIMELINE' }),
      jsx('h1', { style: { fontSize: 30, margin: '6px 0' }, children: 'Collaborators' }),
      jsx('p', { style: muted, children: 'Try sending a message. This preview has no invites or AI agents; its timeline clears on backend restart.' }),
      timeline.isError ? jsx('p', { role: 'alert', children: timeline.data
        ? 'Could not refresh. Showing the most recent available messages.'
        : 'Timeline unavailable. Enable the plugin backend on this Hermes instance and reload.' }) : null,
      (!timeline.isError || timeline.data) ? jsx('section', { 'aria-label': 'Timeline', 'aria-live': 'polite', style: { display: 'grid', gap: 8, margin: '20px 0' }, children:
        timeline.isPending ? 'Loading timeline…' : messages.length === 0
          ? jsx('p', { style: card, children: 'No messages yet. Start with an idea.' })
          : messages.map(message => jsx('p', { style: { ...card, margin: 0, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }, children: message.text }, message.id)) }) : null,
      jsxs('form', { onSubmit: event => {
        event.preventDefault()
        if (draft.trim() && !send.isPending && timeline.data) send.mutate(draft.trim())
      }, style: { display: 'grid', gap: 8 }, children: [
        jsx('label', { htmlFor: 'contributors-message', children: 'Message' }),
        jsx('textarea', { id: 'contributors-message', maxLength: 2000, rows: 3, value: draft, disabled: send.isPending,
          style: { ...card, background: 'transparent', color: 'inherit', resize: 'vertical' }, onChange: event => setDraft(event.target.value) }),
        jsx('button', { type: 'submit', style: { ...card, justifySelf: 'end', padding: '8px 20px' },
          disabled: !draft.trim() || send.isPending || !timeline.data, children: send.isPending ? 'Sending…' : 'Send' }),
        send.isError ? jsx('p', { role: 'alert', children: 'Send was not confirmed. Check the timeline before trying again.' }) : null,
      ] }),
    ] }),
  ] })
}

function Page({ ctx }) {
  const profile = useValue(host.state.focusedSessionProfile)
  const connection = useValue(host.state.connectionId)
  const scope = JSON.stringify([connection, profile])
  return jsx(Timeline, { ctx, scope }, scope)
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
