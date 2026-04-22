"""
Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import time

import httpx
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from database import engine
from models import Taxon


def crawl_missing_photos(shutdown_event=None):
    """
    Background crawler that safely polls Wikipedia and iNaturalist at ~1 Request Per Second
    to procure images for taxa that are currently missing a photo in our offline cache.
    """
    print("=========================================================")
    print("Starting background photo procurement sequence...")
    print("WARNING: Running at strict 1.0 RPS to avoid IP ban.")
    print("=========================================================")

    with Session(engine) as session:
        # Fetch 1000 unchecked taxa at a time to prevent RAM bloat
        # Use selectinload to prevent N+1 query overhead when accessing taxon.names
        statement = (
            select(Taxon)
            .where(Taxon.photo_checked.is_(False))
            .options(selectinload(Taxon.names))
            .limit(1000)
        )

        while True:
            if shutdown_event and shutdown_event.is_set():
                print("Shutdown signal received. Exiting crawler loop safely.")
                break

            unprocessed_taxa = session.exec(statement).all()
            if not unprocessed_taxa:
                print("Success! All taxa have been checked for photos!")
                break

            batch_count = 0
            for taxon in unprocessed_taxa:
                if shutdown_event and shutdown_event.is_set():
                    print(
                        "Shutdown signal received processing batch. Saving progress and exiting."
                    )
                    session.commit()
                    return

                scientific_name = None
                # Naive loop over relationships; normally we would do a joined load
                for name in taxon.names:
                    if "scientific name" in name.name_class:
                        scientific_name = name.name_txt
                        break

                if not scientific_name:
                    taxon.photo_checked = True
                    session.add(taxon)
                    batch_count += 1
                    if batch_count % 50 == 0:
                        session.commit()
                    continue

                # Fetch logic mirroring 'api.py'
                thumbnail_url = None
                try:
                    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{scientific_name}"
                    headers = {
                        "User-Agent": "TaxonomyAppCrawler/1.0 (Contact: local@example.com)"
                    }

                    with httpx.Client() as client:
                        resp = client.get(url, headers=headers, timeout=5.0)
                        if resp.status_code == 200:
                            wiki_json = resp.json()
                            if wiki_json.get("thumbnail") and wiki_json[
                                "thumbnail"
                            ].get("source"):
                                thumbnail_url = wiki_json["thumbnail"]["source"]

                        # Attempt iNaturalist to find high-fidelity observational pictures or replace missing wiki content
                        if (
                            not thumbnail_url
                            or "upload.wikimedia.org" not in thumbnail_url
                        ):
                            try:
                                inat_url = f"https://api.inaturalist.org/v1/taxa?q={scientific_name}&is_active=true"
                                inat_resp = client.get(inat_url, timeout=3.0)
                                if inat_resp.status_code == 200:
                                    inat_results = inat_resp.json().get("results", [])
                                    if inat_results and inat_results[0].get(
                                        "default_photo"
                                    ):
                                        thumbnail_url = inat_results[0][
                                            "default_photo"
                                        ].get("medium_url")
                            except Exception:
                                pass
                except httpx.RequestError:
                    pass
                except Exception as e:
                    print(f"Error processing {scientific_name}: {e}")

                # Update DB and log success
                taxon.photo_checked = True
                taxon.photo_url = thumbnail_url
                session.add(taxon)

                batch_count += 1
                if batch_count % 50 == 0:
                    session.commit()

                status = "FOUND" if thumbnail_url else "NOT FOUND"
                print(f"Processed: {scientific_name} (ID: {taxon.tax_id}) -> {status}")

                # Extremely important safety sleep interval
                time.sleep(1.0)

            if batch_count % 50 != 0:
                session.commit()


if __name__ == "__main__":
    try:
        crawl_missing_photos()
    except KeyboardInterrupt:
        print("\nCrawler paused safely. Run again to resume from database checkpoint.")
