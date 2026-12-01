"""Save every product link of each retailer site (read from its product sitemap) to
dataset/retail_catalog/<site>.txt.gz, so a product outside the 150-item list can be looked up without any request;
the chat then opens only the matched product pages (engine/src/momo_agent/retail/catalog.py).

Why a saved list: the sitemaps are large (ĐMX: about 391 files), and reading them in a chat would take minutes and
break the per-site budgets. Reading them once a day and keeping the links is enough: a link only says a page exists,
the price is always read on the page itself at chat time.

File format: first line a JSON header {"site", "read_at", "links", "how"}, then one product link per line.
A site whose sitemap could not be read keeps its previous file (nothing is overwritten with an empty list).

Every request goes through PoliteFetcher (robots.txt first, 2+ s between requests per site, its Crawl-delay if
larger, stop on 403/429/challenge), the same way as build_retail_map.py. Sites run in parallel (different hosts).
TGDĐ is skipped by default, as in build_retail_map.py: same company and price list as ĐMX.

Run from engine/:  ENABLE_RETAIL_PAGES=1 uv run python ../dataset/build_retail_catalog.py [site ...]
Written 01/12/2026 after Khuy's request: search trusted retailers too, not only Shopee and Lazada.
"""
import gzip
import json
import os
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_retail_map as brm  # noqa: E402  (product_urls, log; raises the per-site daily cap for this one-off run)
from momo_agent.retail.config import load_config  # noqa: E402
from momo_agent.retail.fetch import ChatBudget, PoliteFetcher  # noqa: E402

OUT_DIR = Path(os.environ.get("CATALOG_DIR") or Path(__file__).resolve().parent / "retail_catalog")


def run_site(site_id: str) -> None:
    cfg = load_config()
    site = cfg.site(site_id)
    fetcher = PoliteFetcher(cfg, budget=ChatBudget(per_site=10_000, wait_per_site=1e9))  # spacing still applies
    t0 = time.time()
    urls, why = brm.product_urls(site, fetcher)
    brm.log(site_id, f"{len(urls)} product links, {why}, {time.time() - t0:.0f}s, {len(fetcher.records)} requests")
    if not urls:
        brm.log(site_id, "kept the previous file: no product links read")
        return
    OUT_DIR.mkdir(exist_ok=True)
    tmp = OUT_DIR / f"{site_id}.txt.gz.tmp"
    header = {"site": site_id, "read_at": datetime.now().isoformat(timespec="seconds"), "links": len(urls), "how": why}
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        f.write(json.dumps(header, ensure_ascii=False) + "\n")
        f.writelines(u + "\n" for u in urls)
    tmp.replace(OUT_DIR / f"{site_id}.txt.gz")


def main() -> None:
    cfg = load_config()
    wanted = sys.argv[1:] or [s for s in cfg.enabled_ids() if s not in brm.SKIP_DEFAULT]
    brm.log("sites:", wanted)
    threads = [threading.Thread(target=run_site, args=(sid,), name=sid) for sid in wanted]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


if __name__ == "__main__":
    main()
