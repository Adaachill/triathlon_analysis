# Triathlon Analysis

**パラトライアスロンのレース結果を「コース差」から切り離し、選手の本当の強さを可視化する分析基盤。**
過去のレース結果から選手ごとの実力とコース固有の速さ／遅さを同時推定し、ランキング・レース予想・世界ランキング試算までを 1 つの Web アプリで提供する。

- 🌐 **Live デモ**（フロントエンド）: <https://adaachill.github.io/triathlon_analysis/>
- ⚙️ **API**（バックエンド）: <https://triathlon-analysis.onrender.com/>
- 📖 **API ドキュメント（Swagger UI）**: <https://triathlon-analysis.onrender.com/docs>

---

## 🎯 何を解決するのか

パラトライアスロンの世界大会は年に数回、カテゴリ（PTWC / PTS2〜5 / PTVI × Men/Women の 12 種）ごとに参加人数も限られる。
そのため以下の課題がある。

| 課題 | 具体例 |
|------|--------|
| **コース差の影響が大きい** | 平坦コースと山岳コースではタイムが大きく違うため、単純な自己ベスト比較では強さが分からない |
| **サンプル数が少ない** | PTVI・PTWC は 1 レースの出場者が数人しかいないカテゴリもある |
| **参照レースが繋がらない** | ある選手が World Championships には出ているが Continental Cup には出ていない、といった疎な対戦グラフになる |
| **世界ランキングの試算がしにくい** | 「この大会に出れば何ポイント取れる／順位はどうなる」がリアルタイムに把握できない |

本プロジェクトは、**選手強度（Athlete Strength）** と **レース難易度（Race Difficulty）** を数理最適化で同時に推定することで、これらの課題に対して 1 つの整合的な指標を提供する。

---

## 🧠 コアアルゴリズム — 統合 ALS（Alternating Least Squares）

### モデル定式化

各実測タイムを、選手強度とレース難易度の和として近似する。

```
実測タイム[選手 a, レース r, プログラム p, セグメント s]
    ≈ strength[a, p, s]   ← 選手強度（プログラム別に持つ）
    + difficulty[r, s]    ← レース難易度（全プログラム共通）
    + ε
```

- **セグメント**: Swim / T1 / Bike / T2 / Run および Total の 6 種を個別に推定
- **識別制約**: `mean(difficulty[r, s]) = 0` を強制し、強度と難易度の役割を一意に分離
- **収束**: 最大 30 回反復、典型 10 回程度で収束

### 4 つの工夫（旧来モデルからの改善点）

1. **全プログラム横断で難易度を推定**
   PTVI・PTWC の疎さを、他プログラム（PTS2〜5）のデータで補完する。
   PTWC は用具（ハンドサイクル・車いす）が違うため、Bike/Run/T1/T2 の貢献ウェイトを 0.3 に低減、Swim は 1.0。

2. **時間減衰ウェイト（半減期 1 年）**
   ```
   w = exp(-ln(2) × 経過日数 / 365)
   ```
   直近の対戦ペアほど難易度推定に強く効き、選手の成長・衰えにも追従する。

3. **IRLS による外れ値ダウンウェイト**
   残差の MAD（Median Absolute Deviation）から動的閾値を決め、外れ値ペアの重みを自動的に下げる。DNF 相当の異常値や機材トラブルの影響を吸収する。

4. **プログラム別に強度パラメータを分離**
   選手が別カテゴリを跨ぐことは少ないため、`strength` はプログラム別。難易度だけ全体で共有。

### 精度検証（LOOCV）

各レースを 1 件ずつテストセットに残す **Leave-One-Race-Out 交差検証** を実装し、フロントエンドから API 経由で `MAE / RMSE` を計測できる（`GET /admin/evaluate_difficulty`）。旧 ALS（プログラム別独立）・同一カテゴリ・クロスカテゴリ・新統合 ALS の 4 モデルを同一データで比較可能。

詳細な数式・実装解説は [`docs/predict_algorithm.md`](docs/predict_algorithm.md) / [`docs/dev_log.md`](docs/dev_log.md) を参照。

---

## ✨ 主要機能

| 機能 | 画面 | 内容 |
|------|------|------|
| 🏆 **強さランキング** | `/rankings` | ALS 強度でカテゴリ内順位。Swim / T1 / Bike / T2 / Run 単位でもソート可 |
| 🏁 **レース一覧・詳細** | `/races`, `/races/:id` | 全レースの結果 + そのレースの ALS 難易度（コース補正値）を表示 |
| 👤 **選手詳細** | `/athletes/:id` | セグメント別強度・レース履歴・強度の時系列変化を可視化 |
| 🔮 **予想リザルト** | `/predict` | スタートリスト（Excel アップロード）から次戦の予想タイムと順位を生成。BumpChart で選手の位置変化を可視化 |
| 📥 **World Triathlon からの自動インポート** | `/admin/wt-import` | Algolia + WT API 経由で過去 Paratriathlon 大会結果を自動取得しインポート。優勝ポイントもカテゴリから自動判定 |
| 🌍 **世界ランキング試算** | `/world-ranking` | 直近 2 年（半減期考慮）の対象大会からポイントを算出。将来大会について「前年成績を使う」「アップロード済み SL で予測」の 2 モードで見込みポイントも試算 |
| 📖 **精度チェック** | `/`（ホーム） | LOOCV による予測 MAE を Recharts で可視化。旧 ALS / 新統合 ALS / 同一カテゴリ / クロスカテゴリを比較 |

---

## 🛠 技術スタック

### バックエンド

| レイヤ | 採用技術 | 選定理由 |
|--------|---------|---------|
| Web フレームワーク | **FastAPI 0.115** | 型ヒント駆動の自動 Swagger 生成、非同期処理、開発速度 |
| ORM | **SQLModel 0.0.22** | SQLAlchemy + Pydantic の統合。同じモデルで DB と API スキーマを共有 |
| 数値計算 | 純 Python（`math` / list comprehension）+ **Pandas 2.2** | 依存を最小化。NumPy/SciPy を使わずに ALS を実装（Render 無料枠のメモリ制約対応） |
| Excel I/O | **openpyxl 3.1** | WT 公式書式（.xlsx）を直接パース |
| HTTP クライアント | **httpx 0.27** | WT API / Algolia への非同期取得 |
| DB ドライバ | **psycopg2-binary** + `sqlite3` | 本番 PostgreSQL、開発 SQLite で同一コード |

### フロントエンド

| レイヤ | 採用技術 |
|--------|---------|
| フレームワーク | **React 18** + **TypeScript 5.6** |
| ビルド | **Vite 5** |
| ルーティング | **react-router-dom 6** |
| 一般チャート | **Recharts 2.13** |
| 高度な可視化 | **D3.js 7**（BumpChart, GrowthRadar など独自実装） |
| スタイル | プレーン CSS + CSS 変数によるライト／ダークテーマ |

### データストア・ホスティング

| 用途 | 採用 |
|------|-----|
| 本番 DB | **Neon**（Serverless PostgreSQL, Singapore リージョン） |
| 開発 DB | **SQLite**（`app.db`。`DATABASE_URL` 未設定時に自動選択） |
| API ホスティング | **Render**（Free プラン, Singapore） |
| フロント配信 | **GitHub Pages**（`main` push で GitHub Actions が自動デプロイ） |
| データソース | World Triathlon 公式 Excel + **Algolia Search API**（`tri_prod_events` index） + WT API |

### アーキテクチャ図

```
┌───────────────────────┐         ┌────────────────────────┐
│  User (Browser)       │         │  World Triathlon       │
│  iOS / Android / PC   │         │  - Algolia (events)    │
└──────────┬────────────┘         │  - WT API (results)    │
           │ HTTPS                └───────────┬────────────┘
           ▼                                  │ httpx
┌───────────────────────┐                     │ (server-side fetch)
│  GitHub Pages         │                     │
│  React + Vite SPA     │                     │
│  (static, ~200KB gz)  │                     │
└──────────┬────────────┘                     │
           │ REST (CORS *)                    │
           ▼                                  ▼
┌────────────────────────────────────────────────────────────┐
│  Render Web Service (FastAPI, Singapore)                   │
│                                                            │
│   Routers:  admin / races / athletes / rankings /          │
│             predict / world_ranking / wt_import            │
│                                                            │
│   Services: als_optimizer   ← 統合ALS + IRLS + 時間減衰    │
│             import_excel    ← WT公式Excelパース           │
│             difficulty      ← 旧モデル（LOOCV比較用に保持）│
│             eval_difficulty ← LOOCV評価                    │
│                                                            │
│   Startup:  init_db() + ALSキャッシュ事前ウォームアップ    │
└──────────────────────┬─────────────────────────────────────┘
                       │ SQLModel / psycopg2
                       ▼
┌────────────────────────────────────────────────────────────┐
│  Neon PostgreSQL (Serverless, Singapore)                   │
│  Race / Result / Startlist / ALSAthleteStrength /          │
│  ALSRaceDifficulty                                         │
└────────────────────────────────────────────────────────────┘
```

### 実装上の工夫

- **ALS 結果を DB に永続化**: `ALSAthleteStrength` / `ALSRaceDifficulty` テーブルに保存。Render の Cold Start（Free プランは 15 分無操作でスリープ）から復帰する際、再計算せずに DB から即座に復元してキャッシュに載せる
- **フロントからのウォームアップ Ping**: `warmup.ts` で `/` を叩き、ユーザーがトップページを見ている 30〜60 秒の間にバックエンドをスリープから起こす
- **`ResizeObserver` ベースの D3 チャート**: iOS Safari の `clientWidth = 0` 問題を回避（`CLAUDE.md` 参照）。BumpChart などのインタラクションは `mousemove` と `touchstart` を両方実装しモバイル対応
- **世界ランキング試算のキャッシュ**: `(program_name, as_of_date, prediction_mode)` をキーに 10 分 TTL でメモ化し、負荷を抑える
- **event_id の正規化マイグレーション**: 過去バージョンの Excel インポートで `"188993.0"` のような float 文字列が入っていたレコードを、起動時に自動集約して正規化

---

## 🚀 ローカルで動かす

### 前提

- Python 3.11
- Node.js 20
- （任意）PostgreSQL — 未指定なら SQLite (`app.db`) が自動で使われる

### バックエンド

```bash
# 依存インストール
pip install -r requirements.txt

# サーバー起動（SQLite で立ち上がる）
uvicorn main:app --reload

# 初回はサンプルExcelを取り込む
#   raw_excel/ に .xlsx を置いてから：
curl -X POST http://localhost:8000/admin/import_raw_excel
# または http://localhost:8000/docs から実行

# World Triathlon から自動インポートする場合
curl "http://localhost:8000/admin/wt/para-events?years_back=3"
# 返ってきた wt_event_id で：
curl -X POST "http://localhost:8000/admin/wt/import-results/<wt_event_id>"
```

### フロントエンド

```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

`frontend/vite.config.ts` の proxy 設定により `/api/*` は自動でローカルバックエンドに向く。
本番 API を叩きたい場合は `frontend/.env.local` に `VITE_API_URL=https://triathlon-analysis.onrender.com` を書く。

---

## 📦 本番デプロイ手順

1. **Neon** でプロジェクト作成（Region: Singapore）→ 接続文字列取得
2. **Render** で New → Web Service → 本リポジトリを選択（`render.yaml` を自動検出）
   - 環境変数 `DATABASE_URL` に Neon の接続文字列を設定
3. **GitHub Pages**
   - Settings → Pages → Source を **GitHub Actions**
   - Secrets に `VITE_API_URL = https://xxxx.onrender.com` を追加
   - `main` へ push すると `.github/workflows/deploy-pages.yml` が自動デプロイ
4. **初期データ投入**: `<render-url>/docs` から `POST /admin/wt/import-results/*` などを叩いてデータを流し込む

---

## 📁 プロジェクト構成

```
triathlon_analysis/
├── app/
│   ├── main.py               ← FastAPI エントリ、CORS、起動時ALSウォームアップ
│   ├── database.py           ← DB接続、マイグレーション、event_id正規化
│   ├── models.py             ← Race / Result / Startlist / ALS* テーブル
│   ├── deps.py               ← FastAPI依存性注入
│   ├── routers/
│   │   ├── admin.py          ← Excel一括インポート、精度評価API
│   │   ├── races.py          ← レース一覧・詳細
│   │   ├── athletes.py       ← 選手詳細
│   │   ├── rankings.py       ← 強度ランキング
│   │   ├── predict.py        ← 予想タイム・順位、スタートリスト解析
│   │   ├── world_ranking.py  ← 世界ランキング試算
│   │   └── wt_import.py      ← World Triathlon 自動インポート
│   └── services/
│       ├── als_optimizer.py  ← ★ 統合ALS + IRLS + 時間減衰
│       ├── difficulty.py     ← 旧モデル（LOOCV比較用）
│       ├── eval_difficulty.py← LOOCV評価
│       └── import_excel.py   ← Excel → DB
├── frontend/
│   ├── src/
│   │   ├── App.tsx           ← ルーティング、テーマ切替、レスポンシブナビ
│   │   ├── api.ts            ← 型付きAPIクライアント
│   │   ├── warmup.ts         ← Render Cold Start対策
│   │   ├── pages/            ← Rankings / Races / RaceDetail / AthleteDetail /
│   │   │                       Predict / WorldRanking / WtImport / Guide / BumpChart
│   │   └── components/       ← GrowthRadar / WhatIfSimulator / Loading
│   └── vite.config.ts
├── raw_excel/                ← World Triathlon公式のレース結果Excel置き場
├── docs/
│   ├── predict_algorithm.md  ← 予想アルゴリズムの詳細
│   ├── dev_log.md            ← 難易度モデル改善の設計ログ
│   └── VERIFY_FLOW.md
├── scripts/
│   ├── validate_difficulty.py
│   ├── compare_halflife.py
│   └── verify_flow.py
├── dev_logs/CHANGELOG.md     ← 全PRの詳細変更ログ
├── render.yaml               ← Render用IaC
├── requirements.txt
└── main.py                   ← Render起動時のエントリ（app.mainを再export）
```

---

## 🔑 主要 API エンドポイント（抜粋）

Swagger UI: <https://triathlon-analysis.onrender.com/docs>

| メソッド | パス | 用途 |
|---------|------|------|
| `GET`  | `/stats` | サイト全体の統計（レース数・選手数・結果数） |
| `GET`  | `/programs` | 有効な Program Name 一覧 |
| `GET`  | `/rankings/top?program_name=PTS4 Men&sort_by=total` | 強度ランキング |
| `GET`  | `/races` / `/races/{race_id}` | レース一覧・詳細 |
| `GET`  | `/athletes/{athlete_id}?program_name=...` | 選手詳細 |
| `POST` | `/predict/upload-startlist` | スタートリスト Excel から予想を生成 |
| `GET`  | `/predict/2026-devonport` | 固定 SL に対する予想 |
| `GET`  | `/world-ranking?program_name=...&as_of_date=...&prediction_mode=...` | 世界ランキング試算 |
| `GET`  | `/admin/wt/para-events?years_back=3` | Algolia から Paratri 大会一覧 |
| `POST` | `/admin/wt/import-results/{wt_event_id}` | WT 結果を DB へ取り込み |
| `POST` | `/admin/wt/recompute-race-points` | 既存 Race の優勝ポイントを一括再計算 |
| `GET`  | `/admin/evaluate_difficulty?since_years=2&min_races=2` | LOOCV による精度評価 |

---

## 📝 開発ガイドライン

本リポジトリは Claude Code による自動開発を採用しており、以下のルールが [`CLAUDE.md`](CLAUDE.md) に定義されている（審査員向けに要点のみ）。

- **1 機能 1 ブランチ 1 PR**（`claude/<feature>-xxxx`）
- **PR にはラベル必須**（`feat` / `fix` / `docs` / `refactor` / `perf` / `test` / `chore`）
- **UI 変更時は PC Chrome / iOS Safari / Android Chrome での動作確認**
- **`ResizeObserver` / タッチイベント**を DOM サイズ取得・インタラクションに強制（iOS 対応）
- **API パラメータ整合性**: フロント／バックエンドの `Query(ge, le)` 範囲を一致させる
- **`dev_logs/CHANGELOG.md`** に全変更の意図・技術的決定・残課題を記録

---

## 📚 詳細ドキュメント

| ドキュメント | 内容 |
|------------|------|
| [`docs/predict_algorithm.md`](docs/predict_algorithm.md) | ALS アルゴリズムの数式・パラメータ・データフロー |
| [`docs/dev_log.md`](docs/dev_log.md) | 難易度推定モデルの改善履歴と LOOCV 評価枠組み |
| [`docs/VERIFY_FLOW.md`](docs/VERIFY_FLOW.md) | 予想結果の検証フロー |
| [`dev_logs/CHANGELOG.md`](dev_logs/CHANGELOG.md) | 全 PR の詳細変更ログ（背景・意図・残課題） |
| [`CLAUDE.md`](CLAUDE.md) | 開発ルール・PR運用・モバイル互換ガイドライン |

---

## ライセンス

内部プロジェクト（未指定）。

