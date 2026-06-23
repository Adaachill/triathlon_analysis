"""World Triathlonから過去のParatriathlonレース結果を自動インポート"""
import asyncio
import os
import tempfile
import time
from datetime import date as date_

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.deps import get_db
from app.models import Race, Startlist
from app.services.import_excel import import_excel_file

router = APIRouter(prefix="/admin/wt", tags=["wt-import"])

_ALGOLIA_APP_ID = "GAVNABD4CQ"
_ALGOLIA_API_KEY = "a3a9ddd1c59b3f5474c08dec7839c8fb"
_ALGOLIA_INDEX = "tri_prod_events"
_WT_EXPORT_BASE = "https://events.triathlon.org/api/export/download-event-results"
_WT_API_BASE = "https://events.triathlon.org/api"

# event_categories キーワード → 優勝ポイント（長い順に評価して誤マッチを防ぐ）
_POINTS_MAP = [
    ("world championships", 700),
    ("continental championships", 500),
    ("world para series", 550),
    ("world para cup", 450),
    ("continental para cup", 350),
]


def _detect_points(event_categories: list[str]) -> int | None:
    cats_lower = " | ".join(event_categories).lower()
    for keyword, pts in _POINTS_MAP:
        if keyword in cats_lower:
            return pts
    return None


@router.get("/imported-event-ids")
async def get_imported_event_ids(session: Session = Depends(get_db)):
    """DBに登録済みの event_id 一覧を返す（フロントエンドがAlgoliaデータと突き合わせるため）"""
    ids = [r.event_id for r in session.exec(select(Race)).all() if r.event_id is not None]
    return {"event_ids": ids}


@router.get("/para-events")
async def list_wt_para_events(
    years_back: int = Query(3, ge=1, le=10),
    session: Session = Depends(get_db),
):
    """
    過去の Paratriathlon Triathlon イベントを Algolia から取得し、
    DBのインポート状況（event_id の有無）を付与して返す。
    """
    now_ts = int(time.time())
    past_ts = now_ts - years_back * 365 * 86400

    algolia_url = (
        f"https://{_ALGOLIA_APP_ID.lower()}-dsn.algolia.net/1/indexes/*/queries"
        f"?x-algolia-api-key={_ALGOLIA_API_KEY}&x-algolia-application-id={_ALGOLIA_APP_ID}"
    )
    body = {
        "requests": [{
            "indexName": _ALGOLIA_INDEX,
            "query": "",
            "page": 0,
            "hitsPerPage": 200,
            "numericFilters": [
                f"start_date_timestamp >= {past_ts}",
                f"start_date_timestamp <= {now_ts}",
            ],
            "facetFilters": [
                ["sport_categories:Triathlon"],
                ["specification_categories:Paratriathlon"],
            ],
        }]
    }

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(algolia_url, json=body)
        if not resp.is_success:
            raise HTTPException(502, f"Algolia error: {resp.status_code}")
        data = resp.json()

    hits = data.get("results", [{}])[0].get("hits", [])

    # DB に登録済みの event_id を取得
    imported_ids: set[str] = {
        r.event_id
        for r in session.exec(select(Race)).all()
        if r.event_id is not None
    }

    events = []
    for hit in hits:
        # results_available が falsy なものはスキップ（facet設定不要のサーバー側フィルタリング）
        if not hit.get("results_available"):
            continue
        win_points = _detect_points(hit.get("event_categories", []))
        events.append({
            "id": hit["id"],
            "name": hit["name"],
            "start_date": hit["start_date"],
            "city": hit.get("city"),
            "country_name": hit.get("country_name"),
            "event_categories": hit.get("event_categories", []),
            "win_points": win_points,
            "imported": str(hit["id"]) in imported_ids,
        })

    events.sort(key=lambda x: x["start_date"], reverse=True)
    return {"events": events}


@router.post("/import/{wt_event_id}")
async def import_wt_event(
    wt_event_id: int,
    win_points: int = Query(..., description="優勝ポイント"),
    race_name: str = Query(..., description="大会名"),
    race_date: str = Query(..., description="開催日 YYYY-MM-DD"),
    note: str = Query("", description="補足メモ"),
    force: bool = Query(False, description="既存レースを上書きする"),
    session: Session = Depends(get_db),
):
    """
    World Triathlon の大会 Excel を自動ダウンロードして DB にインポートする。
    既存レースがある場合は force=True のときのみ上書き、それ以外はスキップ。
    """
    download_url = f"{_WT_EXPORT_BASE}/{wt_event_id}"

    await asyncio.sleep(0.5)

    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        resp = await client.get(download_url)
        if not resp.is_success:
            raise HTTPException(
                502,
                f"Excel取得失敗 (HTTP {resp.status_code}): {download_url}",
            )
        excel_bytes = resp.content

    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        tmp.write(excel_bytes)
        tmp_path = tmp.name

    try:
        result = import_excel_file(
            tmp_path,
            session,
            race_name=race_name,
            race_date_str=race_date,
            points=win_points,
            note=note,
            force=force,
        )
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        os.unlink(tmp_path)

    if not result.get("skipped"):
        from app.services.als_optimizer import invalidate_cache
        invalidate_cache()
    msg = "Skipped (already imported)" if result.get("skipped") else "Import successful"
    return {"message": msg, **result}


def _split_full_name(full: str) -> tuple[str, str]:
    """'Jorge Luis Fonseca' → ('Jorge Luis', 'Fonseca')。最後のトークンを姓として扱う。"""
    parts = (full or "").strip().split()
    if len(parts) >= 2:
        return " ".join(parts[:-1]), parts[-1]
    if len(parts) == 1:
        return parts[0], ""
    return "", ""


async def _fetch_wt_startlist_entries(wt_event_id: int) -> list[dict]:
    """WT の JSON API から該当イベントの全 Para プログラム分のスタートリストを取得する。

    1. GET /api/programs/{event_id} → プログラム一覧（prog_id, prog_name）を取得
    2. prog_name が COMPETITION_PROGRAMS（PTWC/PTS2-5/PTVI Men/Women）に該当するものだけ採用
    3. 各プログラムについて GET /api/startlist/{event_id}/{prog_id} を並列取得
    4. wait_pos != null（ウェイトリスト）は除外し、athlete dict のリストにして返す
    """
    from app.routers.predict import COMPETITION_PROGRAMS

    programs_url = f"{_WT_API_BASE}/programs/{wt_event_id}"
    headers = {"User-Agent": "triathlon_analysis/1.0 (+https://github.com/Adaachill/triathlon_analysis)"}

    async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=headers) as client:
        resp = await client.get(programs_url)
        if not resp.is_success:
            raise HTTPException(
                502,
                f"プログラム一覧取得失敗 (HTTP {resp.status_code}): {programs_url}",
            )
        try:
            programs = resp.json()
        except Exception as e:
            raise HTTPException(502, f"プログラム一覧 JSON パース失敗: {e}")
        if isinstance(programs, dict):
            programs = programs.get("programs") or programs.get("data") or []
        if not isinstance(programs, list):
            programs = []

        targets = [
            p for p in programs
            if (p.get("prog_name") or "").strip() in COMPETITION_PROGRAMS
            and p.get("prog_id") is not None
        ]
        if not targets:
            return []

        async def fetch_one(prog: dict) -> tuple[dict, list]:
            url = f"{_WT_API_BASE}/startlist/{wt_event_id}/{prog['prog_id']}"
            r = await client.get(url)
            if not r.is_success:
                return prog, []
            try:
                body = r.json()
            except Exception:
                return prog, []
            if isinstance(body, dict):
                body = body.get("entries") or body.get("data") or []
            return prog, body if isinstance(body, list) else []

        results = await asyncio.gather(*(fetch_one(p) for p in targets))

    athletes: list[dict] = []
    for prog, entries in results:
        pname = (prog.get("prog_name") or "").strip()
        for e in entries:
            if not isinstance(e, dict):
                continue
            # ウェイトリスト (wait_pos が数値) は予測対象から除外
            if e.get("wait_pos") is not None:
                continue
            aid = e.get("athlete_id")
            if aid is None:
                continue
            first, last = _split_full_name(str(e.get("athlete_full_name") or ""))
            start_num_raw = e.get("start_num")
            try:
                start_num = int(start_num_raw) if start_num_raw is not None else None
            except (TypeError, ValueError):
                start_num = None
            athletes.append({
                "athlete_id": str(aid),
                "first_name": first,
                "last_name": last,
                "country": str(e.get("athlete_noc") or "").strip(),
                "program_name": pname,
                "start_number": start_num,
            })
    return athletes


@router.post("/import-startlist/{wt_event_id}")
async def import_wt_startlist(
    wt_event_id: int,
    race_name: str = Query(..., description="大会名（Algolia の name）"),
    race_date: str = Query(..., description="開催日 YYYY-MM-DD"),
    win_points: int | None = Query(
        None,
        description="優勝ポイント。新規作成時は必須相当（未指定なら500）、既存Raceがあれば指定時に上書きする",
    ),
    session: Session = Depends(get_db),
):
    """World Triathlon の JSON API からスタートリストを自動取得し、Startlist テーブルに保存する。

    events.triathlon.org/api/programs と /api/startlist の 2 段リクエストで全カテゴリ分を集める。
    既に Startlist が登録済みの event でも、最新版で上書きする。
    """
    from app.routers.world_ranking import invalidate_wr_cache

    startlist = await _fetch_wt_startlist_entries(wt_event_id)

    if not startlist:
        raise HTTPException(
            422,
            "競技カテゴリの選手が見つかりません（スタートリストが未公開、または対象 Para プログラムが存在しない可能性があります）",
        )

    event_id = str(wt_event_id)
    race = session.exec(select(Race).where(Race.event_id == event_id)).first()
    if race is None:
        try:
            parsed_date = date_.fromisoformat(race_date)
        except ValueError:
            parsed_date = None
        race = Race(
            event_id=event_id,
            date=parsed_date,
            points=win_points if win_points is not None else 500,
            name=race_name,
        )
        session.add(race)
        session.flush()
    else:
        if not race.name and race_name:
            race.name = race_name
        if race.date is None:
            try:
                race.date = date_.fromisoformat(race_date)
            except ValueError:
                pass
        if win_points is not None and race.points != win_points:
            race.points = win_points

    for old in session.exec(
        select(Startlist).where(Startlist.event_id == event_id)
    ).all():
        session.delete(old)

    for a in startlist:
        session.add(
            Startlist(
                race_id=race.id,
                event_id=event_id,
                athlete_id=a["athlete_id"],
                first_name=a["first_name"],
                last_name=a["last_name"],
                country=a["country"],
                program_name=a["program_name"],
                start_number=a.get("start_number"),
            )
        )
    session.commit()
    invalidate_wr_cache()

    return {
        "message": "Startlist imported",
        "event_id": event_id,
        "race_id": race.id,
        "entries": len(startlist),
    }


@router.post("/recompute-race-points")
async def recompute_race_points(
    dry_run: bool = Query(False, description="Trueなら計算結果だけ返してDBは更新しない"),
    only_default_500: bool = Query(
        True,
        description="Trueなら既存の points が 500（デフォルト値）の Race だけ対象にする",
    ),
    session: Session = Depends(get_db),
):
    """
    DB に登録済みの Race について、Algolia から event_categories を取得し
    `_detect_points` で導出した優勝ポイントに更新する。

    手動アップロード時に `points=500` で作成された Race を後追いで正しいポイントに揃える
    バックフィル用エンドポイント。`only_default_500=True`（デフォルト）の場合、
    現在の points が 500 の Race だけが対象になるため、すでに手動で正しいポイントを
    入力済みの Race は影響を受けない。
    """
    from app.routers.world_ranking import invalidate_wr_cache

    races = session.exec(select(Race)).all()
    target_races = [
        r for r in races
        if r.event_id is not None
        and (not only_default_500 or r.points == 500)
    ]
    if not target_races:
        return {"message": "対象 Race がありません", "updated": [], "skipped": []}

    event_ids = [r.event_id for r in target_races]

    algolia_url = (
        f"https://{_ALGOLIA_APP_ID.lower()}-dsn.algolia.net/1/indexes/*/queries"
        f"?x-algolia-api-key={_ALGOLIA_API_KEY}&x-algolia-application-id={_ALGOLIA_APP_ID}"
    )
    body = {
        "requests": [{
            "indexName": _ALGOLIA_INDEX,
            "query": "",
            "page": 0,
            "hitsPerPage": 1,
            "facetFilters": [[f"id:{eid}"]],
        } for eid in event_ids]
    }
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(algolia_url, json=body)
        if not resp.is_success:
            raise HTTPException(502, f"Algolia error: {resp.status_code}")
        data = resp.json()

    results = data.get("results", [])
    cats_by_event_id: dict[str, list[str]] = {}
    for eid, q_result in zip(event_ids, results):
        hits = q_result.get("hits", [])
        if hits:
            cats_by_event_id[eid] = hits[0].get("event_categories", []) or []

    updated: list[dict] = []
    skipped: list[dict] = []
    for race in target_races:
        cats = cats_by_event_id.get(race.event_id)
        if cats is None:
            skipped.append({
                "race_id": race.id,
                "event_id": race.event_id,
                "name": race.name,
                "reason": "Algolia に見つからない",
            })
            continue
        new_points = _detect_points(cats)
        if new_points is None:
            skipped.append({
                "race_id": race.id,
                "event_id": race.event_id,
                "name": race.name,
                "event_categories": cats,
                "reason": "カテゴリからポイントを判定できない",
            })
            continue
        if new_points == race.points:
            continue
        updated.append({
            "race_id": race.id,
            "event_id": race.event_id,
            "name": race.name,
            "event_categories": cats,
            "old_points": race.points,
            "new_points": new_points,
        })
        if not dry_run:
            race.points = new_points

    if not dry_run and updated:
        session.commit()
        invalidate_wr_cache()
        from app.services.als_optimizer import invalidate_cache
        invalidate_cache()

    return {
        "message": f"{'(dry-run) ' if dry_run else ''}{len(updated)} 件更新、{len(skipped)} 件スキップ",
        "updated": updated,
        "skipped": skipped,
    }
