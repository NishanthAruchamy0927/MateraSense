import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:4173"


def image_name(route: str) -> str:
    if route == "/":
        return "01_dashboard_offline.png"
    return "03_" + route.strip("/").replace("/", "-").replace("_", "-") + "_offline.png"


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()

    warm = page.goto(BASE + "/", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(3000)

    shell = page.evaluate("""
    async () => {
      const regs = await navigator.serviceWorker.getRegistrations();
      await navigator.serviceWorker.ready;
      const names = await caches.keys();
      const shellCaches = names.filter(n => n.startsWith('maternasense-shell-'));
      const entries = [];
      for (const name of shellCaches) {
        const cache = await caches.open(name);
        entries.push(...(await cache.keys()).map(r => r.url));
      }
      return {registrations: regs.map(r => ({scope:r.scope, active:r.active?.state, controller:!!navigator.serviceWorker.controller})), names, shellCaches, entries};
    }
    """)

    # Reload once under the active service worker before the offline-only phase.
    warm_reload = page.reload(wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(3000)

    outbox_seed = page.evaluate("""
    async () => {
      const db = await new Promise((resolve, reject) => {
        const r = indexedDB.open('maternasense', 1);
        r.onupgradeneeded = () => {
          const d = r.result;
          if (!d.objectStoreNames.contains('outbox')) d.createObjectStore('outbox', {keyPath:'key'});
          if (!d.objectStoreNames.contains('cache')) d.createObjectStore('cache', {keyPath:'key'});
          if (!d.objectStoreNames.contains('meta')) d.createObjectStore('meta', {keyPath:'key'});
        };
        r.onsuccess = () => resolve(r.result);
        r.onerror = () => reject(r.error);
      });
      await new Promise((resolve, reject) => {
        const tx = db.transaction('outbox', 'readwrite');
        tx.objectStore('outbox').put({key:'stage36-synthetic-op', state:'pending', op_type:'observation.create', payload:{synthetic:true}});
        tx.oncomplete = () => resolve(null); tx.onerror = () => reject(tx.error); tx.onabort = () => reject(tx.error);
      });
      db.close();
      return true;
    }
    """)

    route_results = []
    context.set_offline(True)
    page.wait_for_timeout(300)

    routes = ["/", "/patients", "/labour-care-guide", "/alerts", "/handover", "/signals", "/settings"]
    for route in routes:
        response = page.goto(BASE + route, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3000)
        try:
            heading = page.locator("h1").first.inner_text(timeout=5000)
        except Exception as exc:
            heading = "NO_H1:" + exc.__class__.__name__
        try:
            status_text = page.locator('[data-testid="connection-status"]').inner_text(timeout=5000)
        except Exception as exc:
            status_text = "NO_STATUS:" + exc.__class__.__name__
        offline_state = page.evaluate("() => ({navigatorOnLine:navigator.onLine, body:document.body.innerText.slice(0,300)})")
        route_results.append({
            "route": route,
            "http_status": response.status if response else None,
            "heading": heading,
            "connection_status": status_text,
            "navigator_on_line": offline_state["navigatorOnLine"],
        })
        page.screenshot(path=str(ROOT / image_name(route)), full_page=True)

    patient_detail = page.goto(BASE + "/patients/stage36-synthetic", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1800)
    try:
        detail_heading = page.locator("h1").inner_text(timeout=5000)
    except Exception as exc:
        detail_heading = "NO_H1:" + exc.__class__.__name__
    page.screenshot(path=str(ROOT / "03_patient_detail_offline.png"), full_page=True)

    context.set_offline(False)
    context.route("**/api/v1/**", lambda route: route.abort("connectionfailed"))
    page.goto(BASE + "/", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(2500)
    try:
        backend_status = page.locator('[data-testid="connection-status"]').inner_text(timeout=5000)
    except Exception as exc:
        backend_status = "NO_STATUS:" + exc.__class__.__name__
    banner_count = page.locator('[data-testid="offline-banner"]').count()
    if banner_count:
        try:
            offline_banner = page.locator('[data-testid="offline-banner"]').inner_text(timeout=5000)
        except Exception as exc:
            offline_banner = "NO_BANNER:" + exc.__class__.__name__
    else:
        offline_banner = ""
    page.screenshot(path=str(ROOT / "02_backend_unavailable.png"), full_page=True)

    context.unroute("**/api/v1/**")

    cache_cleanup = page.evaluate("""
    async () => {
      const names = await caches.keys();
      await Promise.all(names.filter(n => n.startsWith('maternasense-shell-')).map(n => caches.delete(n)));
      const db = await new Promise((resolve, reject) => {
        const r = indexedDB.open('maternasense', 1);
        r.onsuccess = () => resolve(r.result); r.onerror = () => reject(r.error);
      });
      const rows = await new Promise((resolve, reject) => {
        const tx = db.transaction('outbox', 'readonly');
        const q = tx.objectStore('outbox').get('stage36-synthetic-op');
        q.onsuccess = () => resolve(q.result ? [q.result] : []); q.onerror = () => reject(q.error);
      });
      db.close();
      return {cacheNamesRemaining:(await caches.keys()).filter(n=>n.startsWith('maternasense-shell-')), outboxRows:rows};
    }
    """)

    result = {
        "base": BASE,
        "warm_http_status": warm.status if warm else None,
        "warm_reload_http_status": warm_reload.status if warm_reload else None,
        "shell": shell,
        "outbox_seed": outbox_seed,
        "route_results": route_results,
        "patient_detail": {"http_status": patient_detail.status if patient_detail else None, "heading": detail_heading},
        "backend_unavailable_status": backend_status,
        "backend_unavailable_banner": offline_banner,
        "cache_cleanup": cache_cleanup,
    }

    (ROOT / "stage36_browser_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    browser.close()

print(json.dumps(result, indent=2))
