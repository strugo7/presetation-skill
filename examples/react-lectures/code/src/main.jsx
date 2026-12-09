// Dev runner: npm run dev, then open http://localhost:5173/?stage=l8-3 (any id from demos/registry.js).
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { all } from '../demos/registry';

const id = new URLSearchParams(location.search).get('stage') || 'l7-1';
const App = all[id];
createRoot(document.getElementById('root')).render(
  <StrictMode>
    {App ? <App /> : <ul>{Object.keys(all).map((k) => <li key={k}><a href={'?stage=' + k}>{k}</a></li>)}</ul>}
  </StrictMode>
);
