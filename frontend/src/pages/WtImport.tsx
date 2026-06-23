import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api, getPastParaEvents } from '../api'
import type { AlgoliaEvent } from '../api'
import './pages.css'
import './WtImport.css'

const POINTS_OPTIONS = [700, 550, 500, 450, 350]

// event_categories キーワード → 優勝ポイント（長い順に評価して誤マッチを防ぐ）
const POINTS_MAP: [string, number][] = [
  ['world championships', 700],
  ['world para series', 550],
  ['continental championships', 500],
  ['world para cup', 450],
  ['continental para cup', 350],
]

function detectPoints(eventCategories: string[]): number | null {
  const lower = eventCategories.join(' | ').toLowerCase()
  for (const [kw, pts] of POINTS_MAP) {
    if (lower.includes(kw)) return pts
  }
  return null
}

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export default function WtImport() {
  const [yearsBack, setYearsBack] = useState(3)
  const [events, setEvents] = useState<AlgoliaEvent[]>([])
  const [loading, setLoading] = useState(false)
  const [fetchError, setFetchError] = useState<string | null>(null)
  const [bulkRunning, setBulkRunning] = useState(false)
  const [hasFetched, setHasFetched] = useState(false)
  const [importedIds, setImportedIds] = useState<Set<string>>(new Set())

  // インポート中イベントの状態 id -> 'loading' | 'done:{n}' | 'skipped' | 'error:{msg}'
  const [importState, setImportState] = useState<Record<number, string>>({})

  // 編集可能な優勝ポイント id -> number
  const [editedPoints, setEditedPoints] = useState<Record<number, number>>({})

  // 既存 Race の優勝ポイント再計算
  const [recomputing, setRecomputing] = useState(false)
  const [recomputeResult, setRecomputeResult] = useState<
    { updated: number; skipped: number; dryRun: boolean } | null
  >(null)
  const [recomputeError, setRecomputeError] = useState<string | null>(null)

  async function handleRecomputePoints(dryRun: boolean) {
    if (recomputing) return
    setRecomputing(true)
    setRecomputeError(null)
    setRecomputeResult(null)
    try {
      const res = await api.recomputeRacePoints(dryRun, true)
      setRecomputeResult({
        updated: res.updated.length,
        skipped: res.skipped.length,
        dryRun,
      })
    } catch (err) {
      setRecomputeError(err instanceof Error ? err.message : '再計算に失敗しました')
    } finally {
      setRecomputing(false)
    }
  }

  function getPoints(ev: AlgoliaEvent): number {
    return editedPoints[ev.id] ?? detectPoints(ev.event_categories) ?? 0
  }

  function isImported(ev: AlgoliaEvent): boolean {
    return importedIds.has(String(ev.id))
  }

  async function fetchEvents() {
    setLoading(true)
    setFetchError(null)
    setEvents([])
    setImportState({})
    try {
      const [evList, idsResp] = await Promise.all([
        getPastParaEvents(yearsBack),
        api.getImportedEventIds(),
      ])
      setEvents(evList)
      setImportedIds(new Set(idsResp.event_ids))
      const pts: Record<number, number> = {}
      for (const ev of evList) {
        const p = detectPoints(ev.event_categories)
        if (p != null) pts[ev.id] = p
      }
      setEditedPoints(pts)
    } catch (e) {
      setFetchError(e instanceof Error ? e.message : '取得失敗')
    } finally {
      setLoading(false)
      setHasFetched(true)
    }
  }

  // ページ表示時はDBのインポート済みIDだけ取得（Algolia呼び出しなし）
  useEffect(() => {
    api.getImportedEventIds().then((r) => setImportedIds(new Set(r.event_ids)))
  }, [])

  async function doImport(ev: AlgoliaEvent, force = false) {
    const pts = getPoints(ev)
    if (!pts) return
    setImportState((s) => ({ ...s, [ev.id]: 'loading' }))
    try {
      const res = await api.importWtEvent({
        id: ev.id,
        win_points: pts,
        race_name: ev.name,
        race_date: ev.start_date,
        note: ev.event_categories.join(', '),
        force,
      })
      if (res.skipped) {
        setImportState((s) => ({ ...s, [ev.id]: 'skipped' }))
      } else {
        setImportState((s) => ({ ...s, [ev.id]: `done:${res.added_results}` }))
        setImportedIds((prev) => new Set([...prev, String(ev.id)]))
      }
    } catch (e) {
      const msg = e instanceof Error ? e.message : '失敗'
      setImportState((s) => ({ ...s, [ev.id]: `error:${msg}` }))
    }
  }

  async function handleBulkImport() {
    const targets = events.filter(
      (ev) => detectPoints(ev.event_categories) != null && !isImported(ev) && importState[ev.id] == null
    )
    if (targets.length === 0) return
    setBulkRunning(true)
    for (const ev of targets) {
      await doImport(ev)
      await sleep(500)
    }
    setBulkRunning(false)
  }

  const withPoints = events.filter((e) => detectPoints(e.event_categories) != null)
  const noPoints = events.filter((e) => detectPoints(e.event_categories) == null)
  const pendingCount = withPoints.filter(
    (e) => !isImported(e) && importState[e.id] == null
  ).length

  return (
    <div className="page">
      <div className="page-header">
        <h2>📥 データ取得（World Triathlon 過去大会）</h2>
      </div>
      <p className="desc">
        World Triathlon の Paratriathlon 大会を取得し、
        結果 Excel を自動ダウンロードして DB にインポートします。
        既存レースはスキップします（再インポートは各行の「再取込」ボタンで実行）。
      </p>

      <div className="wti-toolbar">
        <div className="wti-toolbar-left">
          <label className="form-label" style={{ marginBottom: 0 }}>過去</label>
          <select
            value={yearsBack}
            onChange={(e) => setYearsBack(Number(e.target.value))}
            className="wti-years-select"
          >
            {[1, 2, 3, 5].map((y) => (
              <option key={y} value={y}>{y}年分</option>
            ))}
          </select>
        </div>
        <button className="submit-btn" onClick={fetchEvents} disabled={loading || bulkRunning}>
          {loading ? '取得中...' : 'データを取得'}
        </button>
        {!loading && pendingCount > 0 && (
          <button
            className="submit-btn wti-bulk-btn"
            onClick={handleBulkImport}
            disabled={bulkRunning}
          >
            {bulkRunning ? '一括取込中...' : `未取込 ${pendingCount}件を一括インポート`}
          </button>
        )}
      </div>

      {fetchError && <div className="upload-error">{fetchError}</div>}

      {!loading && events.length > 0 && (
        <>
          <div className="wti-summary">
            {withPoints.length}件（ポイント対象）／{noPoints.length}件（ポイントなし）取得
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>大会名</th>
                  <th>開催日</th>
                  <th>開催地</th>
                  <th>カテゴリ</th>
                  <th>優勝pt</th>
                  <th>状態</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {events.map((ev) => {
                  const state = importState[ev.id]
                  const hasPoints = detectPoints(ev.event_categories) != null
                  const pts = getPoints(ev)
                  const isLoading = state === 'loading'
                  const isSkipped = state === 'skipped' || (isImported(ev) && state == null)
                  const isDone = state?.startsWith('done')
                  const isError = state?.startsWith('error')
                  const addedCount = state?.startsWith('done:') ? state.slice(5) : null
                  return (
                    <tr key={ev.id} className={!hasPoints ? 'wti-row-nopoints' : ''}>
                      <td>
                        <span className="wti-event-name">{ev.name}</span>
                      </td>
                      <td className="mono">{ev.start_date}</td>
                      <td>
                        {[ev.city, ev.country_name].filter(Boolean).join(', ')}
                      </td>
                      <td>
                        <div className="wti-cats">
                          {ev.event_categories.map((c) => (
                            <span key={c} className="wti-cat-badge">{c}</span>
                          ))}
                        </div>
                      </td>
                      <td>
                        {hasPoints ? (
                          <select
                            value={pts}
                            onChange={(e) =>
                              setEditedPoints((prev) => ({ ...prev, [ev.id]: Number(e.target.value) }))
                            }
                            className="wti-pts-select"
                          >
                            {POINTS_OPTIONS.map((p) => (
                              <option key={p} value={p}>{p}</option>
                            ))}
                          </select>
                        ) : (
                          <span className="wti-nopoints">—</span>
                        )}
                      </td>
                      <td>
                        {isDone ? (
                          <span className="wti-status wti-status-done">✓ {addedCount}件追加</span>
                        ) : isSkipped ? (
                          <span className="wti-status wti-status-skipped">済（スキップ）</span>
                        ) : isError ? (
                          <span className="wti-status wti-status-error" title={state?.slice(6)}>✗ エラー</span>
                        ) : isLoading ? (
                          <span className="wti-status wti-status-loading">取込中...</span>
                        ) : (
                          <span className="wti-status wti-status-pending">未インポート</span>
                        )}
                      </td>
                      <td className="wti-actions">
                        {hasPoints && !isLoading && !isDone && !isSkipped && (
                          <button
                            className="wti-import-btn"
                            onClick={() => doImport(ev)}
                            disabled={bulkRunning}
                          >
                            インポート
                          </button>
                        )}
                        {hasPoints && (isDone || isSkipped) && (
                          <button
                            className="wti-import-btn wti-reimport-btn"
                            onClick={() => doImport(ev, true)}
                            disabled={isLoading || bulkRunning}
                            title="既存データを削除して再インポート"
                          >
                            再取込
                          </button>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {noPoints.length > 0 && (
            <p className="wti-nopoints-note">
              ※ ポイントなしの {noPoints.length} 件（ポイント対象外カテゴリ）はグレー表示です。
            </p>
          )}
        </>
      )}

      {!loading && !hasFetched && (
        <p className="wti-empty">「データを取得」ボタンを押すと、World Triathlon の過去大会一覧を取得します。</p>
      )}
      {!loading && hasFetched && events.length === 0 && !fetchError && (
        <p className="wti-empty">大会が見つかりませんでした。</p>
      )}

      <div className="wti-maintenance">
        <h3 className="wti-maintenance-title">🔧 メンテナンス：既存レースの優勝ポイントを再計算</h3>
        <p className="wti-maintenance-desc">
          手動アップロード（スタートリスト経由など）でデフォルト値 <strong>500pt</strong> のまま登録された Race を、
          Algolia の <code>event_categories</code> から正しい優勝ポイントに修正します（500pt 以外の Race は対象外）。
        </p>
        <div className="wti-maintenance-actions">
          <button
            type="button"
            className="submit-btn"
            onClick={() => handleRecomputePoints(true)}
            disabled={recomputing}
          >
            {recomputing ? '実行中...' : 'ドライラン（更新せず件数確認）'}
          </button>
          <button
            type="button"
            className="submit-btn wti-bulk-btn"
            onClick={() => handleRecomputePoints(false)}
            disabled={recomputing}
          >
            {recomputing ? '実行中...' : '実行（DB更新）'}
          </button>
        </div>
        {recomputeError && <div className="upload-error">{recomputeError}</div>}
        {recomputeResult && (
          <div className="upload-success">
            {recomputeResult.dryRun ? '（ドライラン）' : ''}
            {recomputeResult.updated} 件更新、{recomputeResult.skipped} 件スキップ
          </div>
        )}
      </div>

      <div className="wti-fallback">
        World Triathlon に掲載されていない非公式レースの結果がある場合は、
        <Link to="/admin"> 手動アップロード</Link>から Excel を直接アップロードできます。
      </div>
    </div>
  )
}
