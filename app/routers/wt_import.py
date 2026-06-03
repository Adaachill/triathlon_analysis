"""World Triathlonから過去のParatriathlonレース結果を自動インポート"""
import asyncio
import os
import tempfile
import time
from datetime import date as date_
from io import BytesIO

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
_WT_STARTLIST_BASE = "https://events.triathlon.org/api/export/download-event-start-list"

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


@router.post("/import-startlist/{wt_event_id}")
async def import_wt_startlist(
    wt_event_id: int,
    race_name: str = Query(..., description="大会名（Algolia の name）"),
    race_date: str = Query(..., description="開催日 YYYY-MM-DD"),
    win_points: int = Query(500, description="優勝ポイント（Race 新規作成時の初期値）"),
    session: Session = Depends(get_db),
):
    """World Triathlon からスタートリスト Excel を自動取得し、Startlist テーブルに保存する。

    既存の `/predict/upload-startlist` の手動アップロードを置き換える自動取得版。
    既に Startlist が登録済みの event でも、最新版で上書きする。
    """
    from app.routers.predict import _parse_startlist
    from app.routers.world_ranking import invalidate_wr_cache

    download_url = f"{_WT_STARTLIST_BASE}/{wt_event_id}"
    await asyncio.sleep(0.3)

    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        resp = await client.get(download_url)
        if not resp.is_success:
            raise HTTPException(
                502,
                f"スタートリスト取得失敗 (HTTP {resp.status_code}): {download_url}",
            )
        excel_bytes = resp.content

    try:
        startlist = _parse_startlist(BytesIO(excel_bytes))
    except Exception as e:
        raise HTTPException(422, f"スタートリスト解析エラー: {e}")

    if not startlist:
        raise HTTPException(
            422,
            "競技カテゴリの選手が見つかりません（スタートリストが未公開の可能性があります）",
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
            points=win_points,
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
