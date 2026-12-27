import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import './index.css';
import './command-centre.css';
import './assistant-landing.css';

// Service worker: production builds only (the dev server has no precache manifest).
if ('serviceWorker' in navigator && import.meta.env.PROD) {
  window.addEventListener('load', () => {
    navigator.serviceWorker
      .register('/sw.js')
      .then((reg) => {
        const announce = () => window.dispatchEvent(new CustomEvent('maternasense:sw-update', { detail: reg }));
        if (reg.waiting && navigator.serviceWorker.controller) announce();
        reg.addEventListener('updatefound', () => {
          const w = reg.installing;
          w?.addEventListener('statechange', () => {
            if (w.state === 'installed' && navigator.serviceWorker.controller) announce();
          });
        });
        navigator.serviceWorker.ready.then(() => window.dispatchEvent(new CustomEvent('maternasense:sw-ready')));
      })
      .catch(() => undefined);
  });
}

// Capture the install prompt so Settings can offer an explicit "Install app" button.
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  (window as unknown as { __installPrompt?: Event }).__installPrompt = e;
  window.dispatchEvent(new CustomEvent('maternasense:install-available'));
});

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
