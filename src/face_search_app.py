from __future__ import annotations

import argparse
import configparser
import hashlib
import json
import pickle
import shutil
import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import quote, urlparse

import face_recognition
import numpy as np
import requests
from PIL import Image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}
DEFAULT_SOURCES = ["google", "bing", "serpapi", "unsplash", "pixabay"]
DEFAULT_SOCIAL_SITES = ["linkedin.com", "instagram.com", "facebook.com", "twitter.com", "x.com"]
MAX_DOWNLOAD_BYTES = 10 * 1024 * 1024


def _compute_md5(path: Path) -> str:
    hasher = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _hash_text(text: str) -> str:
    return hashlib.md5(text.encode("utf-8", errors="ignore")).hexdigest()


def _load_image(path: Path, max_size: int) -> np.ndarray:
    with Image.open(path) as img:
        img = img.convert("RGB")
        if max(img.size) > max_size:
            scale = max_size / float(max(img.size))
            new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
            img = img.resize(new_size, Image.LANCZOS)
        return np.array(img)


def _parse_csv(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [part.strip().lower() for part in value.split(",") if part.strip()]


def _safe_ext_from_url(url: str) -> str:
    try:
        suffix = Path(urlparse(url).path).suffix.lower()
    except Exception:
        suffix = ""
    if suffix in IMAGE_EXTENSIONS:
        return suffix
    return ".jpg"


@dataclass
class Config:
    base_dir: Path
    data_dir: Path
    cache_dir: Path
    temp_dir: Path
    results_dir: Path
    db_path: Path
    api_keys: Dict[str, str]
    face_match_threshold: float = 0.6
    max_image_size: int = 1024
    model: str = "hog"
    request_timeout: int = 10
    max_web_images: int = 50
    user_agent: str = "Mozilla/5.0 (compatible; FaceSearch/1.0)"

    @classmethod
    def load(cls) -> "Config":
        base_dir = Path(__file__).parent
        data_dir = base_dir / "data"
        cache_dir = base_dir / "cache"
        temp_dir = base_dir / "temp"
        results_dir = base_dir / "results"
        db_path = data_dir / "face_search.db"

        for d in (data_dir, cache_dir, temp_dir, results_dir):
            d.mkdir(exist_ok=True)

        api_keys = _load_api_keys(base_dir)

        return cls(
            base_dir=base_dir,
            data_dir=data_dir,
            cache_dir=cache_dir,
            temp_dir=temp_dir,
            results_dir=results_dir,
            db_path=db_path,
            api_keys=api_keys,
        )


def _load_api_keys(base_dir: Path) -> Dict[str, str]:
    keys: Dict[str, str] = {}

    config_json = base_dir / "config.json"
    if config_json.exists():
        try:
            data = json.loads(config_json.read_text(encoding="utf-8"))
            keys.update(data.get("api_keys", {}))
        except Exception:
            pass

    api_ini = base_dir / "api_config.ini"
    if api_ini.exists():
        parser = configparser.ConfigParser()
        try:
            parser.read(api_ini, encoding="utf-8")
            apis = parser["APIs"] if "APIs" in parser else {}
            keys.setdefault("google_search", apis.get("google_search_key", ""))
            keys.setdefault("google_cse_id", apis.get("google_cse_id", ""))
            keys.setdefault("bing_search", apis.get("bing_api_key", ""))
            keys.setdefault("serpapi", apis.get("serpapi_key", ""))
            keys.setdefault("pixabay", apis.get("pixabay_key", ""))
            keys.setdefault("unsplash", apis.get("unsplash_access_key", ""))
        except Exception:
            pass

    return {k: v for k, v in keys.items() if v}


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS searches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference_image TEXT,
                    search_type TEXT,
                    search_path TEXT,
                    start_time TEXT,
                    end_time TEXT,
                    total_images INTEGER,
                    matches_found INTEGER
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS found_images (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    search_id INTEGER,
                    image_path TEXT,
                    similarity REAL,
                    face_count INTEGER,
                    FOREIGN KEY (search_id) REFERENCES searches (id)
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS face_cache (
                    image_hash TEXT PRIMARY KEY,
                    encodings BLOB,
                    face_count INTEGER,
                    updated_at TEXT
                )
                """
            )
            conn.commit()

    def start_search(self, reference_image: str, search_type: str, search_path: str) -> int:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO searches
                (reference_image, search_type, search_path, start_time, total_images, matches_found)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (reference_image, search_type, search_path, datetime.now().isoformat(), 0, 0),
            )
            conn.commit()
            return int(cur.lastrowid)

    def finish_search(self, search_id: int, total_images: int, matches_found: int) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE searches
                SET end_time = ?, total_images = ?, matches_found = ?
                WHERE id = ?
                """,
                (datetime.now().isoformat(), total_images, matches_found, search_id),
            )
            conn.commit()

    def save_match(self, search_id: int, image_path: str, similarity: float, face_count: int) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO found_images (search_id, image_path, similarity, face_count)
                VALUES (?, ?, ?, ?)
                """,
                (search_id, image_path, similarity, face_count),
            )
            conn.commit()

    def load_cache(self, image_hash: str) -> Optional[Tuple[List[np.ndarray], int]]:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT encodings, face_count FROM face_cache WHERE image_hash = ?",
                (image_hash,),
            )
            row = cur.fetchone()
            if not row:
                return None
            encodings = pickle.loads(row[0])
            return encodings, int(row[1])

    def save_cache(self, image_hash: str, encodings: List[np.ndarray], face_count: int) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT OR REPLACE INTO face_cache (image_hash, encodings, face_count, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (image_hash, pickle.dumps(encodings), face_count, datetime.now().isoformat()),
            )
            conn.commit()


class WebSearchClient:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": config.user_agent})

    def search_google_cse(self, query: str, max_images: int) -> List[str]:
        key = self.config.api_keys.get("google_search")
        cse_id = self.config.api_keys.get("google_cse_id")
        if not key or not cse_id:
            return []

        urls: List[str] = []
        start = 1
        while len(urls) < max_images:
            params = {
                "key": key,
                "cx": cse_id,
                "searchType": "image",
                "q": query,
                "start": start,
            }
            try:
                resp = self.session.get(
                    "https://www.googleapis.com/customsearch/v1",
                    params=params,
                    timeout=self.config.request_timeout,
                )
                if resp.status_code != 200:
                    break
                data = resp.json()
            except Exception:
                break

            items = data.get("items", [])
            if not items:
                break
            for item in items:
                link = item.get("link")
                if link:
                    urls.append(link)
                    if len(urls) >= max_images:
                        break
            start += len(items)
            if start > 91:
                break

        return urls

    def search_bing(self, query: str, max_images: int) -> List[str]:
        key = self.config.api_keys.get("bing_search")
        if not key:
            return []

        headers = {"Ocp-Apim-Subscription-Key": key}
        params = {"q": query, "count": min(max_images, 150), "safeSearch": "Moderate"}
        try:
            resp = self.session.get(
                "https://api.bing.microsoft.com/v7.0/images/search",
                headers=headers,
                params=params,
                timeout=self.config.request_timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
        except Exception:
            return []

        urls: List[str] = []
        for item in data.get("value", []):
            link = item.get("contentUrl")
            if link:
                urls.append(link)
                if len(urls) >= max_images:
                    break
        return urls

    def search_serpapi(self, query: str, max_images: int) -> List[str]:
        key = self.config.api_keys.get("serpapi")
        if not key:
            return []

        params = {
            "engine": "google_images",
            "q": query,
            "api_key": key,
            "num": min(max_images, 100),
        }
        try:
            resp = self.session.get(
                "https://serpapi.com/search.json",
                params=params,
                timeout=self.config.request_timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
        except Exception:
            return []

        urls: List[str] = []
        for item in data.get("images_results", []):
            link = item.get("original") or item.get("thumbnail")
            if link:
                urls.append(link)
                if len(urls) >= max_images:
                    break
        return urls

    def search_unsplash(self, query: str, max_images: int) -> List[str]:
        key = self.config.api_keys.get("unsplash")
        if not key:
            return []

        headers = {"Authorization": f"Client-ID {key}"}
        params = {"query": query, "per_page": min(max_images, 30)}
        try:
            resp = self.session.get(
                "https://api.unsplash.com/search/photos",
                headers=headers,
                params=params,
                timeout=self.config.request_timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
        except Exception:
            return []

        urls: List[str] = []
        for item in data.get("results", []):
            link = item.get("urls", {}).get("regular")
            if link:
                urls.append(link)
                if len(urls) >= max_images:
                    break
        return urls

    def search_pixabay(self, query: str, max_images: int) -> List[str]:
        key = self.config.api_keys.get("pixabay")
        if not key:
            return []

        params = {
            "key": key,
            "q": query,
            "image_type": "photo",
            "per_page": min(max_images, 200),
        }
        try:
            resp = self.session.get(
                "https://pixabay.com/api/",
                params=params,
                timeout=self.config.request_timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
        except Exception:
            return []

        urls: List[str] = []
        for item in data.get("hits", []):
            link = item.get("largeImageURL") or item.get("webformatURL")
            if link:
                urls.append(link)
                if len(urls) >= max_images:
                    break
        return urls


class FaceSearcher:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.db = Database(config.db_path)
        self.web = WebSearchClient(config)

    def _iter_images(self, root: Path) -> Iterable[Path]:
        for path in root.rglob("*"):
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                yield path

    def _get_encodings(self, path: Path) -> Tuple[List[np.ndarray], int]:
        image_hash = _compute_md5(path)
        cached = self.db.load_cache(image_hash)
        if cached is not None:
            return cached

        image = _load_image(path, self.config.max_image_size)
        locations = face_recognition.face_locations(image, model=self.config.model)
        encodings = face_recognition.face_encodings(image, locations)
        face_count = len(encodings)
        self.db.save_cache(image_hash, encodings, face_count)
        return encodings, face_count

    def _load_reference(self, ref_path: Path) -> np.ndarray:
        image = _load_image(ref_path, self.config.max_image_size)
        locations = face_recognition.face_locations(image, model=self.config.model)
        encodings = face_recognition.face_encodings(image, locations)
        if not encodings:
            raise ValueError("No face found in reference image")
        return encodings[0]

    def _download_image(self, url: str) -> Optional[Path]:
        cache_dir = self.config.cache_dir / "web_images"
        cache_dir.mkdir(exist_ok=True)
        ext = _safe_ext_from_url(url)
        dest = cache_dir / f"{_hash_text(url)}{ext}"
        if dest.exists():
            return dest

        try:
            resp = self.web.session.get(url, stream=True, timeout=self.config.request_timeout)
        except Exception:
            return None

        if resp.status_code != 200:
            return None

        content_type = resp.headers.get("Content-Type", "")
        if content_type and not content_type.startswith("image/"):
            return None

        content_length = resp.headers.get("Content-Length")
        if content_length:
            try:
                if int(content_length) > MAX_DOWNLOAD_BYTES:
                    return None
            except ValueError:
                pass

        temp_path = dest.with_suffix(dest.suffix + ".part")
        size = 0
        try:
            with temp_path.open("wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 64):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > MAX_DOWNLOAD_BYTES:
                        return None
                    f.write(chunk)
            temp_path.replace(dest)
            return dest
        except Exception:
            try:
                temp_path.unlink(missing_ok=True)
            except Exception:
                pass
            return None

    def _match_downloaded(self, ref_encoding: np.ndarray, image_path: Path) -> Optional[dict]:
        try:
            encodings, face_count = self._get_encodings(image_path)
        except Exception:
            return None

        if not encodings:
            return None

        distances = face_recognition.face_distance(encodings, ref_encoding)
        best_distance = float(np.min(distances))
        if best_distance > self.config.face_match_threshold:
            return None

        similarity = 1.0 - best_distance
        return {"path": str(image_path), "similarity": similarity, "face_count": face_count}

    def search_local(self, ref_path: Path, target_dir: Path) -> Tuple[int, List[dict]]:
        reference_encoding = self._load_reference(ref_path)
        search_id = self.db.start_search(str(ref_path), "local", str(target_dir))

        matches: List[dict] = []
        total_images = 0

        for image_path in self._iter_images(target_dir):
            total_images += 1
            match = self._match_downloaded(reference_encoding, image_path)
            if not match:
                continue
            matches.append(match)
            self.db.save_match(search_id, match["path"], match["similarity"], match["face_count"])

        self.db.finish_search(search_id, total_images, len(matches))
        return search_id, matches

    def _collect_web_urls(self, query: str, sources: List[str], max_images: int) -> List[dict]:
        results: List[dict] = []
        for source in sources:
            if source == "google":
                urls = self.web.search_google_cse(query, max_images)
            elif source == "bing":
                urls = self.web.search_bing(query, max_images)
            elif source == "serpapi":
                urls = self.web.search_serpapi(query, max_images)
            elif source == "unsplash":
                urls = self.web.search_unsplash(query, max_images)
            elif source == "pixabay":
                urls = self.web.search_pixabay(query, max_images)
            else:
                urls = []

            for url in urls:
                results.append({"source": source, "url": url})

        seen = set()
        deduped: List[dict] = []
        for item in results:
            if item["url"] in seen:
                continue
            seen.add(item["url"])
            deduped.append(item)
            if len(deduped) >= max_images:
                break

        return deduped

    def search_web(
        self,
        ref_path: Path,
        query: str,
        sources: List[str],
        max_images: int,
        search_type: str,
    ) -> Tuple[int, List[dict]]:
        reference_encoding = self._load_reference(ref_path)
        search_id = self.db.start_search(str(ref_path), search_type, query)

        matches: List[dict] = []
        items = self._collect_web_urls(query, sources, max_images)
        total_images = 0

        for item in items:
            total_images += 1
            image_path = self._download_image(item["url"])
            if not image_path:
                continue
            match = self._match_downloaded(reference_encoding, image_path)
            if not match:
                continue
            match["source"] = item["source"]
            match["source_url"] = item["url"]
            matches.append(match)
            self.db.save_match(search_id, match["path"], match["similarity"], match["face_count"])

        self.db.finish_search(search_id, total_images, len(matches))
        return search_id, matches


def _write_report(results_dir: Path, search_id: int, matches: List[dict], meta: dict) -> Path:
    results_dir.mkdir(exist_ok=True, parents=True)
    report_path = results_dir / f"report_{search_id}.json"
    payload = {
        "search_id": search_id,
        "created_at": datetime.now().isoformat(),
        "meta": meta,
        "matches": matches,
    }
    report_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return report_path


def _copy_matches(results_dir: Path, matches: List[dict]) -> None:
    match_dir = results_dir / "matches"
    match_dir.mkdir(exist_ok=True, parents=True)
    for match in matches:
        src = Path(match["path"])
        dst = match_dir / src.name
        if not dst.exists():
            try:
                shutil.copy2(src, dst)
            except Exception:
                pass


def _parse_args(argv: Optional[List[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Face search")
    parser.add_argument("--mode", choices=["local", "web", "social"], default="local")
    parser.add_argument("--ref", dest="ref_path", help="Path to reference image")
    parser.add_argument("--target", dest="target_dir", help="Directory to scan")
    parser.add_argument("--query", help="Search query for web or social search")
    parser.add_argument("--sources", help="Comma-separated sources")
    parser.add_argument("--social-sites", help="Comma-separated social sites")
    parser.add_argument("--threshold", type=float, help="Match threshold (0.0-1.0)")
    parser.add_argument("--max-size", type=int, help="Max image size (pixels)")
    parser.add_argument("--max-images", type=int, help="Max images to fetch")
    parser.add_argument("--model", choices=["hog", "cnn"], help="face_recognition model")
    return parser.parse_args(argv)


def _print_sources(config: Config) -> None:
    available = []
    if config.api_keys.get("google_search") and config.api_keys.get("google_cse_id"):
        available.append("google")
    if config.api_keys.get("bing_search"):
        available.append("bing")
    if config.api_keys.get("serpapi"):
        available.append("serpapi")
    if config.api_keys.get("unsplash"):
        available.append("unsplash")
    if config.api_keys.get("pixabay"):
        available.append("pixabay")

    if not available:
        print("No API keys configured. Web search will return no results.")
    else:
        print(f"Available sources: {', '.join(available)}")


def _interactive_run(config: Config) -> None:
    print("Face Search")
    print("1) Local images")
    print("2) Web image search (public sources)")
    print("3) Social search via public image search")
    choice = input("Select mode (1-3): ").strip()

    if choice not in {"1", "2", "3"}:
        print("Invalid choice")
        return

    ref_path = Path(input("Reference image path: ").strip())
    if not ref_path.exists():
        print("Reference image not found")
        return

    searcher = FaceSearcher(config)

    if choice == "1":
        target_dir = Path(input("Target directory: ").strip())
        if not target_dir.exists():
            print("Target directory not found")
            return
        search_id, matches = searcher.search_local(ref_path, target_dir)
        meta = {"mode": "local", "target": str(target_dir)}
    elif choice == "2":
        _print_sources(config)
        query = input("Search query: ").strip()
        if not query:
            print("Search query is required")
            return
        sources = _parse_csv(input("Sources (comma list, blank for defaults): ")) or DEFAULT_SOURCES
        max_images = config.max_web_images
        search_id, matches = searcher.search_web(ref_path, query, sources, max_images, "web")
        meta = {"mode": "web", "query": query, "sources": sources}
    else:
        _print_sources(config)
        name = input("Person name or query: ").strip()
        if not name:
            print("Search query is required")
            return
        sites = _parse_csv(input("Social sites (comma list, blank for defaults): ")) or DEFAULT_SOCIAL_SITES
        site_query = " OR ".join([f"site:{site}" for site in sites])
        query = f"{name} {site_query}".strip()
        sources = _parse_csv(input("Sources (comma list, blank for defaults): ")) or DEFAULT_SOURCES
        max_images = config.max_web_images
        search_id, matches = searcher.search_web(ref_path, query, sources, max_images, "social")
        meta = {"mode": "social", "query": query, "sources": sources, "sites": sites}

    results_dir = config.results_dir / f"search_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    report_path = _write_report(results_dir, search_id, matches, meta)
    _copy_matches(results_dir, matches)

    print(f"Search complete. Matches: {len(matches)}")
    print(f"Report: {report_path}")


def main(argv: Optional[List[str]] = None) -> None:
    config = Config.load()
    args = _parse_args(argv)

    if args.threshold is not None:
        config.face_match_threshold = args.threshold
    if args.max_size is not None:
        config.max_image_size = args.max_size
    if args.model is not None:
        config.model = args.model
    if args.max_images is not None:
        config.max_web_images = args.max_images

    if args.ref_path:
        ref_path = Path(args.ref_path)
        if not ref_path.exists():
            print("Reference image not found")
            sys.exit(1)

        searcher = FaceSearcher(config)
        if args.mode == "local":
            if not args.target_dir:
                print("--target is required for local mode")
                sys.exit(1)
            target_dir = Path(args.target_dir)
            if not target_dir.exists():
                print("Target directory not found")
                sys.exit(1)
            search_id, matches = searcher.search_local(ref_path, target_dir)
            meta = {"mode": "local", "target": str(target_dir)}
        elif args.mode == "web":
            if not args.query:
                print("--query is required for web mode")
                sys.exit(1)
            sources = _parse_csv(args.sources) or DEFAULT_SOURCES
            search_id, matches = searcher.search_web(
                ref_path,
                args.query,
                sources,
                config.max_web_images,
                "web",
            )
            meta = {"mode": "web", "query": args.query, "sources": sources}
        else:
            if not args.query:
                print("--query is required for social mode")
                sys.exit(1)
            sites = _parse_csv(args.social_sites) or DEFAULT_SOCIAL_SITES
            site_query = " OR ".join([f"site:{site}" for site in sites])
            query = f"{args.query} {site_query}".strip()
            sources = _parse_csv(args.sources) or DEFAULT_SOURCES
            search_id, matches = searcher.search_web(
                ref_path,
                query,
                sources,
                config.max_web_images,
                "social",
            )
            meta = {"mode": "social", "query": query, "sources": sources, "sites": sites}

        results_dir = config.results_dir / f"search_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        report_path = _write_report(results_dir, search_id, matches, meta)
        _copy_matches(results_dir, matches)

        print(f"Search complete. Matches: {len(matches)}")
        print(f"Report: {report_path}")
        return

    _interactive_run(config)


if __name__ == "__main__":
    main()
