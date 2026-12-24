import React from 'react';
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import plugin from './plugin.js';
const contributions = [];
plugin.register({register: item => contributions.push(item), rest: async (path, options) => {
  const res = await fetch('/preview-api' + path, {method: options.method, body: JSON.stringify(options.body), headers: {'Content-Type':'application/json'}, signal: AbortSignal.timeout(options.timeoutMs)});
  if (!res.ok) throw new Error('Room request failed');
  return res.json();
}});
const route = contributions.find(item => item.data.path === '/hermes-contributors' && item.render);
const client = new QueryClient();
createRoot(document.querySelector('#app')).render(React.createElement(QueryClientProvider, {client}, route.render()));
