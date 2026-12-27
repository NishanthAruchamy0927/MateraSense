import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:4173"


def read_observation_queues(page):
    return page.evaluate("""
    async () => {
      const db = await new Promise((resolve, reject) => {
        const r = indexedDB.open('maternasense', 2);
        r.onupgradeneeded = () => {
          const d=r.result;
          if(!d.objectStoreNames.contains('outbox')) d.createObjectStore('outbox',{keyPath:'key'});
          if(!d.objectStoreNames.contains('observationQueue')) d.createObjectStore('observationQueue',{keyPath:'key'});
          if(!d.objectStoreNames.contains('cache')) d.createObjectStore('cache',{keyPath:'key'});
          if(!d.objectStoreNames.contains('meta')) d.createObjectStore('meta',{keyPath:'key'});
        };
        r.onsuccess=()=>resolve(r.result); r.onerror=()=>reject(r.error);
      });
      const readStore=(name)=>new Promise((resolve,reject)=>{const tx=db.transaction(name,'readonly');const q=tx.objectStore(name).getAll();q.onsuccess=()=>resolve(q.result);q.onerror=()=>reject(q.error);});
      const outbox=await readStore('outbox');
      const observationQueue=await readStore('observationQueue');
      db.close();
      return {outbox,observationQueue};
    }
    """)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()

    warm = page.goto(BASE + '/labour-care-guide', wait_until='domcontentloaded', timeout=30000)
    page.wait_for_timeout(2500)

    # Seed an explicitly synthetic patient in the advisory IndexedDB cache for browser-only testing.
    page.evaluate("""
    async () => {
      const db = await new Promise((resolve,reject)=>{const r=indexedDB.open('maternasense',2);r.onupgradeneeded=()=>{const d=r.result;if(!d.objectStoreNames.contains('cache'))d.createObjectStore('cache',{keyPath:'key'});if(!d.objectStoreNames.contains('outbox'))d.createObjectStore('outbox',{keyPath:'key'});if(!d.objectStoreNames.contains('observationQueue'))d.createObjectStore('observationQueue',{keyPath:'key'});if(!d.objectStoreNames.contains('meta'))d.createObjectStore('meta',{keyPath:'key'});};r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});
      await new Promise((resolve,reject)=>{const tx=db.transaction(['cache'],'readwrite');const store=tx.objectStore('cache');store.put({key:'patients:',savedAt:new Date().toISOString(),data:[{id:'stage37-p1',patient_identifier:'MS-SYN-STAGE37',display_label:'Synthetic Stage37 Case',bed_number:'LR-S37',status:'active',labour_stage:'active_first',gravida:1,para:0,gestational_age_weeks:39,is_synthetic:true}]});tx.oncomplete=()=>resolve(null);tx.onerror=()=>reject(tx.error);});
      db.close();
    }
    """)

    page.reload(wait_until='domcontentloaded', timeout=30000)
    page.wait_for_timeout(2500)

    context.set_offline(True)
    page.goto(BASE + '/labour-care-guide?patientId=stage37-p1', wait_until='domcontentloaded', timeout=30000)
    page.wait_for_timeout(2500)

    page.locator('#labourcareguide-fetal-heart-rate-bpm').fill('137')
    page.locator('#labourcareguide-maternal-pulse-bpm').fill('91')
    page.locator('#labourcareguide-systolic-bp-mmhg').fill('118')
    page.locator('#labourcareguide-diastolic-bp-mmhg').fill('76')
    page.screenshot(path=str(ROOT / '01_before_local_save.png'), full_page=True)

    submit = page.get_by_role('button', name='Save on this device')
    submit.evaluate("(button) => { button.click(); button.click(); }")
    page.wait_for_timeout(2500)

    success_text = page.locator('[role="status"]').filter(has_text='pending synthetic observation').inner_text(timeout=5000) if page.locator('[role="status"]').filter(has_text='pending synthetic observation').count() else ''

    first_queues = read_observation_queues(page)

    # Duplicate interaction: submit the same form once more immediately.
    page.wait_for_timeout(1800)
    second_queues = read_observation_queues(page)

    page.screenshot(path=str(ROOT / '02_pending_local_observation.png'), full_page=True)

    # Close the tab/page and reopen through the same browser context.
    page.close()
    reopened = context.new_page()
    reopened.goto(BASE + '/labour-care-guide?patientId=stage37-p1', wait_until='domcontentloaded', timeout=30000)
    reopened.wait_for_timeout(2500)
    reopened_queue = read_observation_queues(reopened)
    reopened_status = reopened.locator('[data-testid="connection-status"]').inner_text(timeout=5000)
    reopened.screenshot(path=str(ROOT / '03_reopened_with_pending_queue.png'), full_page=True)

    # Delete only shell caches, then reload and verify queues remain in IndexedDB.
    cache_cleanup = reopened.evaluate("""
    async () => {
      const names=await caches.keys();
      await Promise.all(names.filter(n=>n.startsWith('maternasense-shell-')).map(n=>caches.delete(n)));
      return await caches.keys();
    }
    """)
    reopened.reload(wait_until='domcontentloaded', timeout=30000)
    reopened.wait_for_timeout(2500)
    after_cache_cleanup = read_observation_queues(reopened)

    context.set_offline(False)

    result = {
        "warm_http_status": warm.status if warm else None,
        "success_text": success_text,
        "first_queues": first_queues,
        "second_queues": second_queues,
        "reopened_status": reopened_status,
        "reopened_queue": reopened_queue,
        "cache_cleanup_remaining_names": cache_cleanup,
        "after_cache_cleanup": after_cache_cleanup,
    }

    (ROOT / 'stage37_browser_results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    browser.close()

print(json.dumps(result, indent=2))
