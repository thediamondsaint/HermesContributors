export {useQuery, useQueryClient} from '@tanstack/react-query';
export const ROUTES_AREA='routes', SIDEBAR_NAV_AREA='side';
export const host={state:{focusedSessionProfile:'test',connectionId:'preview'}};
export const useValue=atom=>atom;

// Browser-test host only: exercise the same workspace API without shipping a browser UI.
let tab = null;
const listeners = new Set();
function setTab(next) {
  tab = next;
  for (const listener of listeners) listener();
}
export const getWorkspace = () => tab;
export function subscribeWorkspace(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
if (location.hash === '#workspace-contract') {
  host.openWorkspace = (id, options) => {
    setTab({ id, ...options });
    return () => { if (tab?.id === id) setTab(null); };
  };
}
