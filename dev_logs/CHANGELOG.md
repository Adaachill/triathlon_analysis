# 開発履歴

## 2026-07-10: README をハッカソン審査員向けに全面リライト
**コミット:** `(本PR)`
**ブランチ:** claude/readme-hackathon-judges-dj1nop

### 変更内容
- `README.md` を全面的にリライト：
  - 冒頭にサービスのエレベーターピッチと Live デモ URL を配置
  - 「何を解決するのか」セクションでパラトライアスロン特有の課題（少数サンプル・コース差・疎な対戦グラフ・世界ランキング試算の難しさ）を整理
  - 「コアアルゴリズム — 統合 ALS」セクションで数式・4 つの工夫（全プログラム横断／時間減衰／IRLS／プログラム別強度）・LOOCV 精度検証枠組みを解説
  - 「主要機能」を Rankings / Races / Athletes / Predict / WT Import / World Ranking / 精度チェックの 7 機能で表化
  - 「技術スタック」をバックエンド／フロント／データストア／ホスティングに分けて選定理由付きで記載
  - ASCII アーキテクチャ図を追加（Browser → GitHub Pages → Render → Neon、Render ↔ Algolia/WT API）
  - 実装上の工夫（ALS 結果の DB 永続化 / ウォームアップ Ping / ResizeObserver / WR キャッシュ / event_id マイグレーション）を明示
  - 本番デプロイ手順を Neon / Render / GitHub Pages / データ投入の 4 ステップで簡潔化
  - プロジェクト構成ツリーを app/frontend/docs/scripts まで含めて再構築
  - 主要 API エンドポイント一覧を追加（Swagger へのリンク付き）
  - 開発ガイドライン要点（CLAUDE.md）と詳細ドキュメント一覧を追加

### 変更意図・背景
既存 README は「MVP のセットアップ手順書」レベルの記述にとどまり、ハッカソン審査員が短時間で以下を把握するのが困難だった：
- サービスが解こうとしている課題（Why）
- 技術的にどこが独自か（統合 ALS モデル、時間減衰、IRLS ダウンウェイト等）
- 現状のプロダクトが提供する機能セット
- アーキテクチャ全体像

審査シーンで「読めば意義と技術力が伝わる」ドキュメントに刷新する。

### 技術的決定事項
- コードベース・ドキュメントの言語に合わせて日本語主体で執筆。技術用語は英語併記
- 実装詳細（数式・パラメータ・データフロー）は `docs/predict_algorithm.md` / `docs/dev_log.md` にリンクし、README 側では「なぜ／何が独自か」を要約する構成にした
- アーキテクチャ図は Mermaid ではなく ASCII で描画：Mermaid は GitHub 上ではレンダリングされるが、審査員がローカル・PDF・スクリーンショットで読むケースを想定して依存を最小化
- 「主要 API エンドポイント」は Swagger UI へのリンクをトップに配置し、READMEはナビゲーション役に留めた（一覧の陳腐化リスクを抑える）
- CLAUDE.md の運用ルール全文はコピーせず要点のみに絞り、リンクで詳細に飛べるようにした

### 残課題・次のステップ
- スクリーンショット（ランキング画面／予想画面／WorldRanking 画面）の埋め込みは未対応。デザイン確定後に「主要機能」表の各行に画像リンクを追加
- 英語版 README（README.en.md）は今後の海外向けデモ用に検討
- LOOCV 数値結果（`docs/dev_log.md` の TBD 部分）を本番環境で埋めて README にサマリを転載

## 2026-06-23: 世界ランク試算でスタートリストアップロード後に予測結果を表示
**コミット:** `(本PR)`
**ブランチ:** claude/show-predict-results-Wj8m

### 変更内容
- `frontend/src/pages/WorldRanking.tsx`:
  - SL アップロード成功時に返ってきた `PredictResponse` を `predictionsByEventId` で保持
  - アップロード済みの大会行に「▶ 🔮 予測結果（〇カテゴリ）」トグルボタンを追加
  - 展開時に `<PredictionPreview>` でカテゴリ別タブ＋予測順位テーブルを表示。順位 / 選手名（詳細ページへリンク） / 国 / 強さ / 予想タイム / 履歴有無
  - アップロード直後は自動展開（すぐ結果確認できる）
- `frontend/src/pages/WorldRanking.css`:
  - 予測結果用スタイル（`.wr-event-row-wrap` / `.wr-show-prediction-btn` / `.wr-prediction-preview` / `.wr-prediction-tabs` / `.wr-prediction-tab` / `.wr-prediction-table` / `.wr-prediction-no-history` / `.wr-prediction-empty`）を追加

### 変更意図・背景
これまで WorldRanking 画面からスタートリストをアップロードすると、DB には登録されるが予測結果（PredictResponse）は破棄されていた。確認には `/predict` 画面で同じファイルを再アップロードする必要があり UX が悪かった。同じ画面で世界ランキング試算と予測順位の両方を確認できるようにする。

### 技術的決定事項
- 予測結果は state のみで保持（リロードで消える）。再計算用エンドポイントを設けるのは過剰なので避けた
- `<PredictionPreview>` は WorldRanking 内のローカルコンポーネント。`/predict` の BumpChart 等は持ち込まず、テーブル表示に絞った
- カテゴリ並び順は `PREDICT_PROGRAM_ORDER`（PTWC → PTS2-5 → PTVI、各 Men/Women）で固定し `/predict` と揃えた

### 残課題・次のステップ
- リロード保持が必要なら `/predict/by-race/{race_id}` を追加して再計算
- 詳細可視化（BumpChart 等）への導線

## 2026-06-23: 大会の優勝ポイントが全部500になっていた不具合の修正
**コミット:** `(本PR)`
**ブランチ:** claude/fix-race-win-points-Q4r7

### 変更内容
- `app/routers/predict.py`:
  - `/predict/upload-startlist` に `win_points` クエリパラメータを追加
  - Race 新規作成時、指定があればその値を使用（未指定なら従来通り500）
  - 既存 Race に対しても `win_points` が指定されれば上書き
- `app/routers/wt_import.py`:
  - `/admin/wt/import-startlist/{wt_event_id}` の `win_points` を `int | None` に変更し、明示指定時のみ既存 Race の `points` を上書き
  - 新規エンドポイント **POST `/admin/wt/recompute-race-points`** を追加。DB に登録済みの Race を Algolia の `event_categories` から `_detect_points` で再判定し、優勝ポイントを更新する。`only_default_500=true`（デフォルト）でデフォルト値 500 の Race だけを対象にする。`dry_run=true` で確認のみ
- `frontend/src/api.ts`:
  - 新規ヘルパ `detectWinPoints(event_categories)` を追加。バックエンド `_POINTS_MAP` と同じキーワード→ポイント表
  - `api.uploadStartlist` に `winPoints` 引数を追加
  - 新規 `api.recomputeRacePoints(dryRun, onlyDefault500)` を追加
- `frontend/src/pages/WorldRanking.tsx`:
  - SL アップロード時に `detectWinPoints(ev.event_categories)` で導出した値を `winPoints` として送信
  - 期間内大会リストに「優勝〇〇pt」表示を追加（カテゴリから導出できない場合は「優勝pt不明」）
- `frontend/src/pages/WorldRanking.css`:
  - `.wr-event-row-pts` を新規追加
- `frontend/src/pages/WtImport.tsx`:
  - 「🔧 メンテナンス：既存レースの優勝ポイントを再計算」セクションを追加。ドライラン／実行ボタンで `recomputeRacePoints` API を呼び出す
- `frontend/src/pages/WtImport.css`:
  - `.wti-maintenance` 系スタイルを追加

### 変更意図・背景
WorldRanking 画面からの手動 SL アップロード（PR #65 で復活）と、`/admin/wt/import-startlist` 経由の SL 自動取得（PR #63/#64）はいずれも、Race を新規作成する際に **優勝ポイントを 500 にハードコード** していた。その結果、上記経路で登録された Race の優勝ポイントは大会の格付け（World Championships=700pt, World Para Series=550pt 等）に関わらず全部 500 になり、世界ランキング試算のポイント計算が大幅にずれていた。

この PR では：
1. **新規アップロード時の修正**：フロントが Algolia の `event_categories` から自動判定したポイントをバックエンドに渡し、Race の `points` に反映する
2. **既存 Race の修正**：`/admin/wt/recompute-race-points` で一括再計算できるようにし、WtImport 画面の「メンテナンス」セクションから実行できるようにする

### 技術的決定事項
- フロントの `detectWinPoints` とバックエンドの `_detect_points` を別々に実装：両側に重複しているが、フロントは UI 表示・送信用、バックエンドはバックフィル用と利用文脈が異なる。同期は `_POINTS_MAP` のキーワード・値表をコメントで明示する運用とした。
- 既存 Race のバックフィルは `only_default_500=true` をデフォルトにし、ユーザーが手動で正しいポイントに修正済みの Race を誤って上書きしないようにした。
- `dry_run` オプションを設けることで、件数だけ確認してから実行できるようにした。

### 残課題・次のステップ
- `_detect_points` / `detectWinPoints` のキーワード表が将来 WT 側で変わった場合、両方を更新する必要がある（同期スクリプトを検討してもよい）

## 2026-06-23: 世界ランク試算のスタートリストを手動アップロード方式に戻す
**コミット:** `(本PR)`
**ブランチ:** claude/restore-manual-startlist-K9p2

### 変更内容
- `frontend/src/pages/WorldRanking.tsx`:
  - 「予測に含める」チェックボックスによる WT 自動取得 UI を撤去
  - 期間内大会リストに、大会名入力欄＋「📂 SLアップロード」ボタンを復活（PR #63 以前の挙動に戻す）
  - state を `selectedEventIds` / `importedEventIds` / `importingEventId` / `importErrors` から `uploadingEventId` / `uploadError` / `uploadedEventIds` / `raceNameInputs` に変更
  - スタートリスト予測モードのラジオラベルを「スタートリストで予測（World Triathlon から自動取得）」→「スタートリスト（アップロード済み）で予測」へ
  - 注記・空状態メッセージを手動アップロード向け文言に戻す
  - `getWorldRanking` に `selected_event_ids` を渡さなくなり、アップロード済みの全 startlist が予測対象になる（バックエンドの挙動と整合）
- `frontend/src/pages/WorldRanking.css`:
  - `.wr-event-predict-check` 系のチェックボックス用スタイルを削除
  - `.wr-race-name-input` / `.wr-sl-upload-btn` / `.wr-upload-success-badge` を復活

### 変更意図・背景
WT の内部 JSON API 経由でのスタートリスト自動取得（PR #63・#64）が実運用で安定して動作しておらず、ユーザーが予測機能を使えない状態になっていた。原因の特定・修正には時間がかかるため、まずは確実に動作する「手動 xlsx アップロード」方式に UI を戻し、ユーザーがすぐにスタートリスト予測を試せる状態を回復する。

バックエンドの `/admin/wt/import-startlist/{wt_event_id}` エンドポイント自体は残置（他経路から呼び出される可能性、および将来の再有効化のため）。

### 技術的決定事項
- バックエンドの `/world-ranking` は `selected_event_ids` 未指定時に「全 Startlist を予測対象に含める」既存挙動を維持しているため、フロント側からこのクエリパラメータを送らないだけで手動アップロード方式が成立する。バックエンドコード変更は不要。
- 自動取得用の `importWtStartlist` API クライアント関数も `api.ts` に残置（バックエンド側の修正後に再利用するため）。

### 残課題・次のステップ
- WT 内部 JSON API のスタートリスト自動取得が落ちている根本原因を別途調査し、安定して動作するようになったら自動取得 UI を再導入する。
- 自動取得が復活するまでは、`/admin/wt-import` の「📥 データ取得」ページでスタートリストを取得することはできない（あのページは現在も結果インポート用）。

## 2026-06-03: 世界ランク試算でスタートリストを自動取得＋予測対象大会のチェックボックス選択
**コミット:** `(本PR)`
**ブランチ:** claude/elegant-bohr-M6I0B

### 変更内容
- `app/routers/wt_import.py`:
  - 定数 `_WT_API_BASE = "https://events.triathlon.org/api"` を追加
  - 新規ヘルパ `_fetch_wt_startlist_entries(wt_event_id)` を実装。World Triathlon は xlsx ダウンロード URL を持たず、ページ側で SheetJS によりクライアント生成しているため、**JSON API 2 段（`/api/programs/{event_id}` でプログラム一覧 → 各プログラムごとに `/api/startlist/{event_id}/{prog_id}` を並列取得）** で全 Para プログラム分のエントリを集める方式に変更。`wait_pos` が非 null のものはウェイトリストとして除外、`athlete_full_name` は最後のトークンを姓として分割
  - 新規エンドポイント `POST /admin/wt/import-startlist/{wt_event_id}` を実装。上記ヘルパで取得したエントリを使い、対応する `Race` を upsert（無ければ Algolia の name/date を使って新規作成）、既存の `Startlist` レコードを全削除して再登録する。完了後に `invalidate_wr_cache()` を呼び出して世界ランクキャッシュを失効させる
- `app/routers/world_ranking.py`:
  - `/world-ranking` に `selected_event_ids`（カンマ区切り）クエリパラメータを追加
  - `_compute_rankings` に `selected_event_ids: set[str] | None` 引数を追加し、未来レースの選別ロジックで「指定された event_id のみを `future_race_ids` に含める」フィルタを適用（`None` の場合は従来通り全未来大会対象）
  - キャッシュキーに `selected_event_ids` を含めて、選択違いの結果が混ざらないようにする
- `frontend/src/api.ts`:
  - `getWorldRanking` に第4引数 `selectedEventIds?: string[]` を追加し、配列が渡されたら（空配列でも）`selected_event_ids` クエリとして送信
  - `importWtStartlist({ wt_event_id, race_name, race_date, win_points? })` を新規追加（`postQueryApi` 経由）
- `frontend/src/pages/WorldRanking.tsx`:
  - 手動アップロード関連の state/ref/関数を撤去（`uploadingEventId` / `uploadError` / `uploadSuccess` / `raceNameInputs` / `fileInputRef` / `uploadTargetEventId` / `handleUploadClick` / `handleFileChange`）
  - `selectedEventIds` / `importedEventIds` / `importingEventId` / `importErrors` の自動取得 state を新設
  - `handleTogglePredict(ev)`: チェックON時に未取得なら `api.importWtStartlist` を呼んで Startlist を取得 → `selectedEventIds` に追加。OFF時は外すだけ
  - 期間内大会リストの行を「テキスト入力＋アップロードボタン」から「チェックボックス（取得中・取得失敗の状態を表示）」に置き換え
  - `getWorldRanking` への呼び出しを `predictionMode === 'startlist'` のときだけ選択 event_id 配列を渡すように変更
  - スタートリストモードの説明文を「アップロード済み」→「World Triathlon から自動取得」に書き換え
- `frontend/src/pages/WorldRanking.css`:
  - 旧 `.wr-race-name-input` / `.wr-sl-upload-btn` / `.wr-upload-success-badge` を撤去し、新しい `.wr-event-predict-check`（チェック済みは緑系、未チェックは青系）スタイルを追加

### 変更意図・背景
- これまで世界ランク試算でスタートリスト予測を使うには、ユーザーが WT サイトから手動で xlsx をダウンロード → アプリ側へアップロードする 2 ステップが必要だった。結果インポート（`download-event-results`）は自動化されているのに、スタートリストだけ手作業なのは UX 上の歪みだったため、events.triathlon.org の内部 JSON API（プログラム一覧＋スタートリスト）を直接叩いて自動化した
- 「期間内のどの大会を予測に含めるか」を選択する手段が無く、startlist モードでは登録済み全ての未来大会が常に予測対象になっていた。チェックボックスでユーザーが「この大会だけ予測したい」を選べるようにし、シミュレーションの自由度を上げる
- 削除した `wr-race-name-input` の元々の意図: Race 行が DB に存在しない未来 event を upload-startlist 経由で初登録するとき、`Race.name` を自由に書ける逃げ道として用意されていた。自動取得では Algolia 由来の正式名称（`ev.name`）が常に使えるので、ユーザー入力で上書きする必然性が無くなり、不要 UI として削除

### 技術的決定事項
- 当初は結果ダウンロードと同じ命名で `download-event-start-list/{id}` という xlsx エンドポイントを推測実装したが、実機テストで pandas が「Excel file format cannot be determined」を返し失敗。調査の結果、WT のスタートリストページは **クライアント JS（SheetJS）でその場で xlsx を生成しており、xlsx ダウンロード URL 自体が存在しない**ことが判明。`events.triathlon.org/api/programs/{event_id}` と `events.triathlon.org/api/startlist/{event_id}/{prog_id}` の 2 段 JSON API に切り替えた
- プログラム単位の API を全 Para プログラム分 `asyncio.gather` で並列発火し、12 カテゴリ程度なら 1 リクエストとほぼ同等のレイテンシで終わる構成にした
- ウェイトリスト（`wait_pos != null`）は実際の出走確度が低いので予測には含めない方針
- 既存の `/predict/upload-startlist`（手動アップロード）はフォールバック手段としてバックエンドに残置。CLAUDE.md の「手動アップロードはフォールバックに格下げ」方針と整合
- バックエンドのフィルタは `selected_event_ids is None ? 全未来大会 : 指定セットのみ` の三項分岐にし、後方互換を保ちながら新しい挙動を opt-in できる形にした。フロントは startlist モード時のみ配列（空配列含む）を送る
- キャッシュキーに `selected_event_ids` 文字列を含めることで「選択違いの結果が混ざる」事故を防ぐ

### 残課題・次のステップ
- WT の内部 JSON API はドキュメント化されていないため、フィールド名変更（`prog_id` / `athlete_full_name` 等）で壊れるリスクあり。将来的には公式の developers.triathlon.org API（要 API キー）へ寄せる検討
- 取得中の進捗を複数大会まとめてかけられる UI（一括「全選択→自動取得」ボタン）の検討
- スタートリスト取得が失敗した event は checkbox が ON にならないが、再試行ボタンを行内に出すと UX が良くなる
- `athlete_full_name` の分割は「最後のトークン = 姓」という Western 名前前提で、ハイフン姓（"Van Riel"）や多語姓（"De La Cruz"）は崩れる可能性あり。表示上は許容範囲だが、必要なら姓判定ロジック強化

## 2026-05-15: モダンスマホUI（ボトムタブ・ダークモード・glassmorphism）
**コミット:** `(本PR)`
**ブランチ:** claude/modern-mobile-ui-Vx7q

### 変更内容
- `frontend/src/index.css`:
  - ダークモード用 CSS 変数を `prefers-color-scheme: dark` メディアクエリと `:root[data-theme="dark"]` の両方で定義
  - `--bg-glass` (半透明背景), `--accent-gradient`, `--shadow-md`, `--radius-sm/lg`, `--tab-bar-height`, `--safe-bottom` (iOS セーフエリア) を追加
  - 角丸を `--radius: 12px → 14px` に拡大
- `frontend/src/App.css`:
  - ヘッダーに `position: sticky`, `backdrop-filter: saturate(180%) blur(14px)` を適用（iOS 風 glassmorphism）
  - ロゴをグラデーション（`background-clip: text`）で表現
  - ボトムタブバー（`.bottom-tabs`）を新規追加。固定 fixed・safe-area 対応・モバイル時のみ表示
  - アクティブタブにグラデーション基調のインジケータバーを表示
  - ハンバーガー幅を 36→44px に拡大（タッチターゲット最適化）
  - モバイル時に main の padding-bottom をボトムタブ高さ分確保
- `frontend/src/App.tsx`:
  - テーマ管理ステート（`light` / `dark` / `system`）と localStorage 保存
  - ヘッダー右側にテーマトグルボタン（☀️ / 🌙 / 🌓）追加
  - ボトムタブバー JSX 追加（ホーム / ランキング / レース / 予想 の4つ）
  - ハンバーガーメニューは「その他」（手動アップロード・WT大会インポート・世界ランク試算）への導線として残置
- `frontend/index.html`:
  - 保存テーマを React 起動前に `<html>` 属性に反映するインライン script（ちらつき防止）
  - `<meta name="theme-color">` をライト/ダーク両対応で追加（iOS Safari のステータスバー色制御）
  - viewport に `viewport-fit=cover` を追加（iOS セーフエリア有効化）

### 変更意図・背景
従来のスマホUIは「ハンバーガー1本に全項目押し込み」型で、現代的なネイティブアプリ体験から離れていた。離脱率の高い初見スマホユーザーに「使いやすい・モダンなツール」と感じてもらうため：

1. **ボトムタブバー**: スマホで最も多用される4機能（ホーム/ランキング/レース/予想）を画面下部固定の親指届きやすい位置に配置
2. **ダークモード**: 夜間・暗所での閲覧体験向上 + 「設定がきめ細かい」シグナル
3. **Glassmorphism ヘッダー**: iOS 風の半透明＋blur で奥行きとモダンさを演出
4. **タッチターゲット最適化**: 44px 最小ヒット領域で WCAG/HIG 準拠

### 技術的決定事項
- **テーマ切替の3状態 (light / dark / system)**: 「システムに従う」を含めることで「私の設定を尊重してほしい」ユーザーニーズを満たす
- **ちらつき防止インライン script**: `<head>` 内で localStorage を読んで `<html data-theme>` を設定。React 描画前に色が確定するため、ライトモード固定で起動 → ダーク切替で一瞬白フラッシュ、を回避
- **CSS-only ボトムタブ**: アクティブインジケータも `.bottom-tab.active::before` で疑似要素のみ。JS不要・軽量
- **safe-area-inset-bottom**: iPhone のホームインジケータ領域にタブが隠れないよう `env(safe-area-inset-bottom)` を padding に加算
- **モバイル分岐ブレークポイント**: 700px → 768px に変更。タブレット縦持ち（iPad mini など）も含めてモバイルナビを表示
- **ハンバーガー併存**: ボトムタブで主要4機能、ハンバーガーで「その他」（データ取得・世界ランク試算）に分離。完全に削除しない理由は将来ナビ項目が増えた時の拡張性
- **`backdrop-filter` の Safari 互換**: `-webkit-backdrop-filter` も併記して iOS 14 以降に対応
- **3000px超のテキストフィット**: ロゴのグラデは `background-clip: text` を使用。`-webkit-` プレフィックスも併記

### 残課題・次のステップ
- ダークモードの細部（Recharts チャートの軸線色など）は CSS 変数経由で自動切替されない箇所が残る可能性。実機確認で調整必要
- ボトムタブの選択中アニメーションを Spring 系にしたい場合は framer-motion 導入を検討
- iOS の「下からスワイプアップでホームに戻る」ジェスチャー領域とボトムタブが干渉する可能性。実機確認推奨
## 2026-05-15: ナビゲーション整理（手動アップロードをフォールバック化）
**コミット:** `(本PR)`
**ブランチ:** claude/nav-cleanup-Mn4r

### 変更内容
- `frontend/src/App.tsx`: メインナビから `/admin` (`📤 レース結果アップロード`) を削除。`/admin/wt-import` を `📥 データ取得` にリネームして主要メニューに昇格。`/admin` ルートそのものは残してURL直アクセス・フォールバックリンクから到達可能
- `frontend/src/pages/WtImport.tsx`: ページタイトルを `📥 データ取得（World Triathlon 過去大会）` に変更。ページ最下部に「非公式レースは手動アップロード」へのフォールバックリンクを追加
- `frontend/src/pages/WtImport.css`: `.wti-fallback` スタイル追加
- `frontend/src/pages/Admin.tsx`: 手動アップロードページに「WT公式大会は📥データ取得から自動取込推奨」の青色お知らせを追加
- `frontend/src/pages/pages.css`: `.admin-redirect-note` スタイル追加

### 変更意図・背景
World Triathlon の Algolia API 連携で公式大会は自動インポートできるようになり、手動アップロードはほぼ不要になっていた。しかし「📤 レース結果アップロード」がナビの一等地に居座っていたため、初見ユーザーが「データ取り込みは Excel 必須」と誤解する導線になっていた。

メニュー整理により：
1. 新規ユーザーはまず 📥 データ取得 から World Triathlon 大会を一括取り込み
2. 非公式レース等の例外的なケースは WtImport ページ末尾のフォールバックリンクから /admin へ
3. /admin ページ自体にも「WT公式大会は自動取込推奨」の誘導を追加し、誤って到達した場合も適切なページへ案内

### 技術的決定事項
- **`/admin` ルートは削除しない**: 既存リンク・ブックマーク・直接URL入力を壊さないため。ナビから外すだけ
- **WtImport ページ末尾にフォールバックリンク**: 「データ取得」を試してから「やっぱり手動が必要」と気づくユーザー導線を確保
- **Admin ページの青色ノート**: 既存の黄色「⚠️ ファイル取得方法」とは別の色で「誘導」と「警告」を視覚的に分離

### 残課題・次のステップ
- なし（小規模で目的が明確な変更）

## 2026-05-15: AthleteDetail Tooltip の `curso` タイポ修正（ビルドエラー解消）
**コミット:** `(本PR)`
**ブランチ:** claude/fix-tooltip-props-9xe3I

### 変更内容
- `frontend/src/pages/AthleteDetail.tsx`: 累積タイム BarChart の `<Tooltip>` プロパティ `curso` → `cursor` にリネーム

### 変更意図・背景
PR #57 / #58 マージ後の main ブランチで、`tsc` が以下のエラーで失敗していた。

```
src/pages/AthleteDetail.tsx(132,17): error TS2769: No overload matches this call.
  Property 'curso' does not exist on type '... TooltipProps<number, string>'.
  Did you mean 'cursor'?
```

`recharts` の `<Tooltip>` には `cursor` プロパティしか存在せず、`curso` は未定義のため型エラーで本番ビルドが落ちる。

### 技術的決定事項
- 単純な typo 修正。挙動上の影響なし（`cursor` は元から意図していた hover 時の背景色 fill 指定）
- `npm run build` および `npx tsc --noEmit` でビルド・型チェックがグリーンになることを確認

### 残課題・次のステップ
- なし

## 2026-05-15: 選手分析「What-if シミュレータ」追加
**コミット:** `(本PR)`
**ブランチ:** claude/whatif-simulator-pQ3w

### 変更内容
- `frontend/src/components/WhatIfSimulator.tsx`: 個人ページに統合する What-if シミュレータコンポーネントを新規追加
  - 5本のスライダー（Swim / T1 / Bike / T2 / Run）でセグメントごとに -120s〜+60s の Δ 補正を入力可能
  - 合計タイム（標準化）と予想順位がリアルタイムで再計算
  - セグメント別の元順位 → シミュレート順位もインライン表示
  - リセットボタン付き
- `frontend/src/components/WhatIfSimulator.css`: スライダー・サマリ・カード専用スタイル
- `frontend/src/pages/AthleteDetail.tsx`: 個人ページに What-if セクションを追加。カテゴリランキングを並列フェッチ

### 変更意図・背景
従来は「自分の強みは Bike」というのは分かっても、「Bike を 30秒縮めたら何位まで上がるか？」という戦略的な問いに答えられなかった。

What-if シミュレータは「どこを縮めれば順位がどう動くか」を体感的に理解させ、トレーニング配分の意思決定支援を提供する。

### 技術的決定事項
- **計算方法**: athlete の `strength` に Δ_total = Σ(Δ_seg) を加算した値を新 strength とし、カテゴリランキングの他選手 strength と比較して新順位を算出
  - ALS の strength はセグメント合計と厳密には一致しないが、シミュレーション目的では十分な近似
- **セグメント別新順位**: 各セグメントについて `strength_seg + Δ_seg` をカテゴリ内の同セグメント strength と比較して算出。「Bike が 8位 → 3位に上がる」のような具体的な変化を提示
- **スライダー範囲**: Swim/Run は -120〜+60s、Bike は -180〜+90s、T1/T2 は -15〜+15s で現実的なレンジに制限
- **リアルタイム再計算**: `useMemo` で依存変化のみ再計算。スライダー操作のレスポンス維持
- **データ不足時の対応**: 全セグメント strength が揃っていない場合は「利用不可」表示。カテゴリランキングが未取得時は「順位再計算は取得後」と表示

### 残課題・次のステップ
- ALS strength と セグメント合計のズレを補正する「再正規化モード」は未実装。需要があれば次PRで
- 実走タイム（コース難易度込み）を表示するモードは未対応。現在は標準化タイム前提
## 2026-05-15: 選手分析「伸び代カード＋レーダーチャート」追加
**コミット:** `(本PR)`
**ブランチ:** claude/growth-radar-y8Kt

### 変更内容
- `frontend/src/components/GrowthRadar.tsx`: 2つのコンポーネントを新規追加
  - `GrowthCards`: セグメント（Swim/T1/Bike/T2/Run）ごとに「カテゴリ内順位」「TOP3とのギャップ」「TOP10とのギャップ」をカード表示。最大の強み・伸び代を自動判定してバッジ表示
  - `SegmentRadar`: 5軸レーダーチャート（recharts `RadarChart`）でカテゴリ内パーセンタイルを可視化。TOP10ライン（=上位約20%）を重ねて表示
- `frontend/src/components/GrowthRadar.css`: カード・メーター・レーダー専用スタイル
- `frontend/src/pages/AthleteDetail.tsx`: 個人ページに上記2セクションを追加。カテゴリランキングを並列フェッチ（`api.getRankings(program, 200)`）して同カテゴリ比較に利用

### 変更意図・背景
従来のAthleteDetailは「過去レースのタイム推移」「期間別平均」など過去を振り返る情報が中心で、「次どこを鍛えるべきか」「自分の強みは何か」を読み取りにくかった。

選手・コーチが**伸び代の優先順位**を一目で判断できるようにし、トレーニング計画や戦略立案の根拠データとして活用できるようにした。

### 技術的決定事項
- **パーセンタイル方式**: 各セグメントで「カテゴリ内の何%の選手より速いか」を 0〜100 のスコアで表示。レース距離・カテゴリで桁が違うタイム値より直感的に比較可能
- **TOP3 / TOP10 平均との差**: 絶対的なギャップを秒数で提示することで「TOP3まであと42秒」のように具体的な目標化が可能
- **最大の伸び代の自動判定**: `gapToTop3` が最大のセグメントを「伸び代」、`percentile` が最大のセグメントを「強み」としてバッジ強調。コーチ視点で即座に着目すべき箇所を提示
- **並列フェッチ**: 個人データと同時にランキングを取得することでブロッキングを回避（ランキング取得失敗時もメイン情報は表示）
- **backend 変更なし**: 既存の `/rankings/top?limit=200` で十分。カテゴリ内 athletes は 200 を超えないため `le=500` の上限内で安全
- **メーター視覚化**: 帯にTOP3（金色）とTOP10（暗色）のマーカーを置き、自分の位置との関係を一目で把握可能に

### 残課題・次のステップ
- レーダーの軸ラベルが長いとモバイルで重なる可能性あり。将来 SegLabel を icon のみにする等の検討余地
- TOP3／TOP10 が3人/10人未満のカテゴリでは比較精度が落ちる。将来「データ件数が少ない時の警告表示」を検討
- 次PRで「What-if シミュレータ」を実装予定
## 2026-05-15: ローディング体験の改善＆ホーム画面の情報量向上
**コミット:** `(本PR)`
**ブランチ:** claude/improve-loading-and-home-GBaHW

### 変更内容
- `app/main.py`: `/stats` エンドポイント追加（race_count / athlete_count / result_count / program_count / last_race_date を返す）
- `frontend/src/components/Loading.tsx`: 3D回転トライアスロンスピナー（🏊🚴🏃が3D空間で120°ずつ配置されたカルーセル）、経過時間連動の進捗メッセージ（6/14/24/38秒で文言が切替）、`LoadingState` 共通コンポーネント、`TableSkeleton` / `CardListSkeleton` を追加
- `frontend/src/components/Loading.css`: スピナーCSS（perspective + preserve-3d + rotateY アニメ）、スケルトンシマー、ローディングレイアウト
- `frontend/src/warmup.ts`: アプリ起動時にバックエンドへ warm-up ping を投げるモジュール。module-scope の Promise で多重実行を防止、5分以内なら再 warm-up しない
- `frontend/src/App.tsx`: 起動 useEffect に `warmupBackend()` を追加
- `frontend/src/api.ts`: `getStats()` と `StatsResponse` 型を追加
- `frontend/src/pages/Rankings.tsx` / `Races.tsx` / `AthleteDetail.tsx` / `RaceDetail.tsx`: `<div className="loading">読み込み中...</div>` を `<LoadingState />` + `<TableSkeleton />` に置換
- `frontend/src/pages/Guide.tsx`: ホーム画面を大幅刷新。`StatsHero`（カウントアップ統計）、`RecentAndUpcoming`（直近4レース + 近日4大会）、`PersonaSection`（選手・コーチ・ファンの3視点別）、`FaqSection`（6項目FAQ）を追加。旧「クイックスタート」と「サーバー起動通知」は削除
- `frontend/src/pages/Guide.css`: 新セクション用スタイル追加（ヒーロー拡張、ミニリスト、ペルソナカード）

### 変更意図・背景
Render Free プランでスリープからの復帰に30〜60秒かかるため、ランキング・レース一覧などバックエンド依存ページが初回アクセスで「読み込み中...」のまま固まり、ユーザー離脱の主要因となっていた。

加えて、ホーム画面は静的テキスト中心で「いま生きているサービス」感が薄く、滞留時間が短かった。

### 技術的決定事項
- **warm-up は App.tsx ルートで一度だけ実行**: ユーザーがメニュー操作している裏側でサーバー復帰が進むため、Rankings をクリックする頃にはレスポンスが返り始める。fetch を空打ちするだけなのでサーバー負荷は最小
- **3D スピナーは CSS のみで実装**: lottie や gif を入れるとバンドル増。`transform-style: preserve-3d` + `rotateY` で 5kB 以内
- **進捗メッセージは段階的**: 「データを読み込み中… → サーバーを起動しています… → ALS最適化を計算中… → まだ準備中…」と切り替えて、ユーザーが「フリーズしている」と勘違いするのを防ぐ
- **スケルトン → 実コンテンツ**: テーブル枠とシマーで「もうすぐ表示される」期待感を作る。骨格は本物の表とほぼ同じ高さで CLS（レイアウトシフト）を抑制
- **prefers-reduced-motion 対応**: 回転を止めてフェードに切替
- **`/stats` は SQL `func.count(func.distinct(...))` で軽量集計**: フルテーブルスキャンになるが Result 件数 < 数万なので OK。将来件数が増えたらキャッシュを検討
- **CountUp は requestAnimationFrame + ease-out cubic**: setInterval よりスムーズで CPU 効率も良い

### 残課題・次のステップ
- 次PRで「伸び代カード＋レーダーチャート」を実装予定
- その次のPRで「What-if シミュレータ」を実装予定
- 手動アップロード（/admin）のメニュー整理はユーザー選択外のため次PR以降に持ち越し
- バンドルが 670kB（recharts 込み）。code-split の余地あり

## 2026-05-15: ランキングのセグメント別ソート＆順位表示
**コミット:** `(本PR)`
**ブランチ:** claude/segment-ranking-leaderboard-zZMtg

### 変更内容
- `app/routers/rankings.py`: `sort_by` クエリパラメータ追加（`total|swim|t1|bike|t2|run`）、全選手を対象に各セグメントの順位を計算して`rank`/`rank_swim`/`rank_t1`/`rank_bike`/`rank_t2`/`rank_run` フィールドをレスポンスに含める
- `frontend/src/api.ts`: `RankingEntry` に `rank*` フィールドを追加、`getRankings` に `sortBy` 引数を追加、`RankingSortBy` 型をエクスポート
- `frontend/src/pages/Rankings.tsx`: 列ヘッダークリックでセグメントソート切り替え、各セグメント値の横に `#N` 形式で順位バッジ表示、アクティブ列をハイライト
- `frontend/src/pages/pages.css`: ソート関連スタイル（`.sortable-th`, `.sort-active-cell`, `.seg-rank` 等）追加

### 変更意図・背景
ランキング表で「このアスリートはSwimが何位か」をひと目で確認したいというニーズに対応。また、特定セグメントの上位選手を発見できるよう、セグメントでの全体ソートも可能にした。

### 技術的決定事項
- セグメント順位は API 側で全選手を対象に計算し返す（フロント側でソートすると limit 内だけの順位になる問題を回避）
- ソート変更時に `sort_by` を変えて再フェッチする方式（バックエンドが返す上位 N 件がそのセグメントの本当の上位になる）
- 型安全のため `Record<string, unknown>` キャストを避け、`switch` で各プロパティに直接アクセス

### 残課題・次のステップ
- ソート降順（遅い順）のトグルは未実装（通常は昇順のみで十分）

## 2026-05-15: レース結果UIの全面改善
**コミット:** `(本PR)`
**ブランチ:** claude/improve-race-results-ui-bJ5DW

### 変更内容
- `app/routers/races.py`: セグメント毎（Swim/T1/Bike/T2/Run）の標準化タイムを各 result に追加（`standard_{seg}_sec`）
- `frontend/src/api.ts`: `RaceResult` 型に `standard_swim_sec` 等の5フィールドを追加
- `frontend/src/pages/RaceDetail.tsx`: 累積セグメントグラフをページ最下部へ移動、グラフの水平スクロール対応、ViewMode から `gap` を削除し `showGap` トグルに変更、標準化タイムのセグメント毎表示に対応
- `frontend/src/pages/pages.css`: チャートスクロールコンテナのスタイル追加、ギャップトグルのスタイル追加
- `frontend/tsconfig.json`: 未使用の `baseUrl`/`paths` を削除し、TypeScript 5.x でのビルドを修正

### 変更意図・背景
- グラフが表の上にあると縦スクロールが多く使いにくかった → 表を最上部、グラフを最下部へ
- 選手数が多い時にバーが細くなりラベルが被る問題 → 水平スクロール対応でバー幅を確保
- 「予想とのギャップ」を常時表示していたが、デフォルト非表示（トグル）にしてシンプル化
- 標準化タイムが合計のみで、どのセグメントで差が出たか分からなかった → セグメント毎に表示

### 技術的決定事項
- グラフは `ResponsiveContainer` を廃止し、選手数 × 72px の明示的幅に変更。スクロール外枠を `overflow-x: auto` で設定
- `gap` モードを独立 ViewMode から `showGap` チェックボックスに統合。デフォルト false でシンプルなactualモードを維持
- per-segment 標準化タイム = `actual_seg_sec - als_race_diffs[seg_sec]`。バックエンドで計算しフロントに渡す

### 残課題・次のステップ
- グラフのタッチスワイプによるチェックポイント切り替えは削除（横スクロールと干渉するため）。ナビボタンで操作

## 2026-05-15: CLAUDE.md にモバイル互換性ルールを追加
**コミット:** `(本PR)`
**ブランチ:** claude/add-mobile-compat-rules-mW7q

### 変更内容
- `CLAUDE.md`: 「モバイル互換性ルール」セクションを「マージ前チェックルール」の直後に追加

### 変更意図・背景
PR #51（バンプチャート iOS 表示不具合）の教訓を開発ルールとして文書化。iOS / Android で同種の問題を繰り返さないために、DOM サイズ取得・インタラクション実装・SVG 落とし穴・PR チェックリストを明文化した。

### 技術的決定事項
- iOS はすべてのブラウザが WebKit（WKWebView）を使うため「Safari 1台で iOS 全ブラウザをカバー」と明記
- Android は Chrome(Blink)・Firefox(Gecko) と複数エンジンが混在する点を表で整理
- `ResizeObserver` を DOM サイズ取得の標準パターンとして採用し、コード例付きで禁止パターンと推奨パターンを示した

### 残課題・次のステップ
- 実際に BrowserStack 等でのモバイル確認フローを CI に組み込む場合は別途対応
## 2026-05-15: React error #310（Rules of Hooks 違反）の修正
**コミット:** `(本PR)`
**ブランチ:** claude/fix-react-hook-violation-pN2s

### 変更内容
- `frontend/src/pages/RaceDetail.tsx`: `gapMap` の `useMemo` を早期 return（lines 301–304）より後から前に移動。依存配列を `results` から `data` に変更し、null チェックを追加

### 変更意図・背景
本番環境（GitHub Pages）で "Minified React error #310" が発生し、レース結果ページが表示されない問題を修正。

`gapMap` の `useMemo`（旧 line 351）が早期 return（lines 301–304）より後に宣言されていたため、初回レンダー（loading=true → 早期 return → useMemo をスキップ）とデータ取得後のレンダー（useMemo まで到達）でフックの呼び出し数が異なり、React が #310 エラーを発生させていた。

### 技術的決定事項
- `useMemo` を useEffect 3本の直後、早期 return の前に移動する最小変更を採用
- 旧コードは `results`（早期 return 後の destructuring 変数）を依存配列に使っていたため、`data` 全体を依存配列に変更し、`data.results` への null チェックを内側に追加
- 出力の型（`Record<string, number | null>`）と計算ロジックは同一

### 残課題・次のステップ
- TS5101（`baseUrl` deprecation warning）による `npm run build` 失敗は main に既存の問題として残っている。別 PR で対処する

## 2026-05-15: バンプチャート iOS 表示不具合の修正
**コミット:** `(本PR)`
**ブランチ:** claude/fix-bump-chart-iphone-ALRhn

### 変更内容
- `frontend/src/pages/BumpChart.tsx`: `useEffect` 内の描画処理を `draw(width)` 関数に切り出し、`ResizeObserver` で管理。タッチイベント（`touchstart` / `touchend`）をドットに追加

### 変更意図・背景
iPhone (iOS Safari / iOS Chrome) でバンプチャートが表示されない・表示が遅い問題の修正。

iOS では `useEffect` 実行タイミングでコンテナの `clientWidth` が `0` を返すことがある（WebKit のレイアウト計算タイミングの問題）。従来のコードは `if (containerWidth <= 0) return` で即リターンした後、再描画するトリガーがなかったため、チャートが空白のままになっていた。iOS Chrome も内部で WebKit を使用するため同じ症状が起きていた。

### 技術的決定事項
- **ResizeObserver** を採用：`container.clientWidth` の直接読み取りから変更。`ResizeObserver` はコンテナサイズの変化（初回確定・画面回転）を検知してコールバックを発火するため、iOS のレイアウト遅延に対して堅牢
- タッチイベント追加：ドット上の `mousemove` / `mouseout` はタッチデバイスでは発火しない。`touchstart` でツールチップを表示し、`touchend` で非表示にする処理を追加（`preventDefault()` でスクロール競合も回避）

### 残課題・次のステップ
- ライン自体（`<path>`）へのタッチ操作（スワイプで詳細モーダルを開く等）は対応していない

## 2026-05-14: ランキング・レース結果ページのパフォーマンス最適化
**コミット:** `(本PR)`
**ブランチ:** claude/optimize-ranking-results-pages-ZDPRL

### 変更内容
- `app/models.py`: `ALSAthleteStrength`・`ALSRaceDifficulty` テーブルを追加
- `app/services/als_optimizer.py`: ALS結果のDB保存（`save_als_to_db`）・読み込み（`load_als_from_db`）・バックグラウンド再計算（`recompute_and_save_als`）関数を追加。`get_optimized_program` をDB優先フォールバックに変更。`invalidate_cache` でワールドランキングキャッシュも連動クリア
- `app/main.py`: 起動時にDBからALS結果を読み込み（DBが空の場合のみ計算してDB保存）
- `app/routers/admin.py`: Excel インポート後にバックグラウンドでALS再計算をトリガー。`import_raw_excel` にも `invalidate_cache` と再計算を追加
- `app/routers/athletes.py`: `segment_ranks`（全選手中のセグメント別順位）をレスポンスに追加
- `app/routers/world_ranking.py`: `_WR_CACHE` による TTL 10分のインメモリキャッシュを追加。`Cache-Control: public, max-age=300` ヘッダーを追加
- `app/routers/rankings.py`: `Cache-Control: public, max-age=300` ヘッダーを追加
- `app/routers/races.py`: `Cache-Control: public, max-age=60` ヘッダーを追加
- `frontend/src/api.ts`: `SegmentRankEntry` 型と `AthleteDetail.segment_ranks` フィールドを追加
- `frontend/src/pages/AthleteDetail.tsx`: `getRankings(limit=500)` 呼び出しを削除。バックエンドの `segment_ranks` を利用。`selProgram` 初期値を URL パラメータまたは `'PTS4 Men'` に変更して並列フェッチを実現
- `frontend/src/pages/Rankings.tsx`: `program` 初期値を `'PTS4 Men'` に変更して `getPrograms` と `getRankings` の並列フェッチを実現
- `frontend/src/pages/WorldRanking.tsx`: `program` 初期値を `'PTS4 Men'` に変更して並列フェッチを実現
- `frontend/src/pages/RaceDetail.tsx`: `selProgram` 初期値をフォールバック付きに変更、`programs.length` をdeps から除去して重複フェッチを解消

### 変更意図・背景
ランキングページ・レース結果ページの表示が遅い問題を5つのアプローチで改善:
- **案A**: ALS計算結果をDBに永続化することでサーバー再起動後も高速応答（1〜10秒 → 数ms）
- **案B**: ワールドランキングの毎回計算をキャッシュで排除
- **案C**: フロントのウォーターフォール（`getPrograms` 待ち）を並列化
- **案D**: アスリートページの `getRankings(limit=500)` 追加呼び出しをバックエンド計算に統合
- **案E**: HTTPキャッシュヘッダーでブラウザ・CDNキャッシュを活用

### 技術的決定事項
- ALS計算中は古いDB値を返し続ける設計（ユーザーへの影響最小化）
- 更新トリガーはデータインポート時のみ（アルゴリズムパラメータ変更時は手動 `recompute_and_save_als` が必要）
- `invalidate_cache()` はDBデータを保持しインメモリのみクリア（再起動後もDB値から復元可能）
- ワールドランキングキャッシュは `(program_name, as_of_date, prediction_mode)` をキーとしたTTL方式
- フロントの program 初期値を `'PTS4 Men'` にすることで、`getPrograms` の結果を待たずにデータフェッチを開始

### 残課題・次のステップ
- `outlier_weights`（外れ値ウェイト）はDBに保存されていないためレース詳細ページで常に1.0となる（表示のみの影響）
- 複数ワーカー環境ではインメモリキャッシュが共有されないため、Redis等の外部キャッシュへの移行が望ましい
- WtImport.tsx・App.tsx 等に既存の TypeScript 型エラーが存在（本PRとは無関係）

## ルール（2026-05-11 策定）

### 過去の記録
git commit logから概要のみ記載。詳細はコミットハッシュで追跡可能。

### 今後のルール
**コミットのたびに以下のフォーマットで追記する（新しい順）。**

---

## 2026-05-14: ペアワイズ残差による予測精度改善
**コミット:** `168adf9`
**ブランチ:** claude/improve-race-prediction-4hoIz

### 変更内容
- `app/services/als_optimizer.py`: IRLSの外れ値検出をペアワイズ残差ベースに変更
- `app/services/eval_difficulty.py`: ペアワイズMAE/RMSE・Spearmanランク相関の評価指標を追加

### 変更意図・背景
従来の評価指標 `error = actual - (strength + difficulty)` はコース難易度の推定精度に左右される。
レース予測の本質的な目的は「誰が速いか」という選手間の相対評価であり、
`actual_i - actual_j = strength_i - strength_j`（difficulty がキャンセル）という性質を活かした
difficulty不依存な指標に切り替えることで、真のホールドアウト評価が可能になる。

### 技術的決定事項
**アルゴリズム（IRLS改善）:**
- 個別残差 `|actual - strength - difficulty|` から同一レース内のペアワイズ残差
  `mean(|res_i - res_j| for j ≠ i in same race)` に変更
- difficulty 推定誤差が混入しないため、難易度推定が難しいレース（参加者少数等）での
  誤った外れ値検出を抑制できる
- 同一レース内に他選手がいない場合は個別残差にフォールバック

**評価（eval_difficulty.py）:**
- `pairwise_summary`: 全ペア（i,j）について `|(actual_i-actual_j) - (strength_i-strength_j)|` のMAE/RMSE
- `pairwise_by_segment`: セグメント別ペアワイズ誤差（swim/t1/bike/t2/run）
- `rank_correlation`: プログラム×レースごとのSpearman ρ の平均
- これらはdifficultyへのアクセスを一切不要とするため、真のホールドアウト評価になる

### 残課題・次のステップ
- `evaluate_halflife_comparison` にもペアワイズ指標を追加すると最適半減期の選択がより正確になる可能性
- ペアワイズIRLSの計算コストはO(n²/race)のため、参加者が多いレースでの影響を計測・調整する余地あり

---

## 2026-05-14: BumpChartのランタイムクラッシュ修正
**コミット:** `ef8aad0`
**ブランチ:** claude/fix-bumpchart-page-crash-aB9x

### 変更内容
- `frontend/src/pages/BumpChart.tsx`: 防御的エラーハンドリングを追加

### 変更意図・背景
PR #47 マージ後、レースページ・予想リザルトページが "load failed" 表示になり表示不能に。
いずれもBumpChartをインポートするページのみ影響を受けており、BumpChartのランタイムエラーが
Reactコンポーネントツリーのアンマウントを引き起こしていた可能性が高い。

### 技術的決定事項
- `containerWidth <= 0` のガード追加: SVGコンテナの描画前（非表示状態など）でのD3処理をスキップ
- `pathEl.node() as SVGPathElement | null` の null チェック追加
- `getTotalLength()` を try-catch でラップ: Safari（特にiOS）でパスが未描画状態のSVGに
  appendされた直後に `getTotalLength()` を呼び出すとDOMExceptionを投げることがある既知の問題に対処
- `totalLen === 0` の場合は dash アニメーションをスキップ（パスが有効でも長さ0なら不要）

### 残課題・次のステップ
- ResizeObserver でウィンドウリサイズ時の再描画対応
- エラーバウンダリ追加（より堅牢なエラー分離）

---

## 2026-05-13: 予想リザルト画面にD3.jsバンプチャートを実装
**コミット:** `TBD`
**ブランチ:** claude/improve-results-visualization-7fC6Y

### 変更内容
- `frontend/src/pages/BumpChart.tsx`: 新規作成。D3.jsによる順位変動バンプチャート
- `frontend/src/pages/Predict.tsx`: 展開トグル行（コース難易度補正）削除、BumpChart追加
- `frontend/src/pages/pages.css`: バンプチャート用スタイル追加
- `frontend/package.json`: d3 / @types/d3 追加

### 変更意図・背景
予想リザルト画面で各セグメント通過時点の順位変動を視覚的に把握できるようにした。
従来の展開トグル（コース補正列）はコース難易度を使っていないため削除し、バンプチャートに置き換えた。

### 技術的決定事項
- X軸: 各チェックポイントの中央値累積タイムで位置を決定し、セグメント長の比率を保持
- Y軸: 順位（1位が上）
- アニメーション: stroke-dasharray / stroke-dashoffset + d3.transition で左→右に描画
- ホバー: dot上のmousemoveイベントで前後選手とのギャップを表示
- クリック（ラインまたは凡例）: モーダルで区間タイム・累積タイム・順位を一覧表示
- 色: 20色のパレットから自動割り当て、凡例自動生成

### 残課題・次のステップ
- ウィンドウリサイズ時の自動再描画（ResizeObserver）
- 選手が多い場合（20人超）の色の視認性改善

---

## 2026-05-13: 精度チェック・半減期比較の大幅高速化
**コミット:** `TBD`
**ブランチ:** claude/speedup-eval-accuracy-xK3m

### 変更内容
- `app/services/als_optimizer.py`: `compute_optimized_unified` に引数追加
  - `since_date`, `min_athlete_races`, `tol`（早期停止）, `halflife_days`（可変化）
- `app/services/eval_difficulty.py`: 全面書き直し
  - **致命的バグ修正**: `unified_full` をループ外で1回計算（旧コードはループ内でR回）
  - `evaluate_difficulty_models` に `since_years` / `min_athlete_races` 引数追加
  - `evaluate_halflife_comparison` に `sample_ratio`（サブサンプリング）追加
  - `_compute_unified_with_halflife` を削除（`compute_optimized_unified(halflife_days=...)` に統合）
- `app/routers/admin.py`: クエリパラメータ追加（since_years, min_athlete_races, sample_ratio）
- `frontend/src/api.ts`, `Guide.tsx`, `Guide.css`: 評価UIにフィルタセレクタ追加

### 変更意図・背景
精度チェック・半減期比較がタイムアウトする問題を調査した結果、前回PR（#31）で混入した
致命的バグを発見。`unified_full = compute_optimized_unified(session)` がLOOCVループ内で
R回呼び出されており（毎回同じ結果）、R倍（100〜200倍）遅くなっていた。

バグ修正に加え、ユーザー提案の「直近2年フィルタ」「疎な選手の除外」も実装。

### 技術的決定事項
- バグ修正が最大効果: ループ外化だけでR倍高速化
- `tol`早期停止: 通常10〜15反復で収束するため `tol=0.5` 秒で打ち切り（max_iter=30維持）
- `sample_ratio`: halflife比較でレースをサブサンプリング（0.3〜0.5推奨）
- デフォルトは後方互換維持（since_date=None, min_athlete_races=1）
- UIデフォルトは推奨値（since_years=2, min_races=2）

### 推奨する実行パラメータ（本番での実測用）
```
GET /admin/evaluate_difficulty?since_years=2&min_athlete_races=2
GET /admin/compare_halflife?since_years=2&min_athlete_races=2&sample_ratio=0.3
```

### 残課題・次のステップ
- 本番環境で上記パラメータ付きで実測し、処理時間と MAE を確認
- 半減期比較の結果を元に `_HALFLIFE_DAYS` の最適値を決定して別PRで反映

---

## 2026-05-12: メダル表示・セグメント順位が反映されない問題の修正
**コミット:** `45fdc92`
**ブランチ:** claude/fix-medal-display-rankings-W2usm

### 変更内容
- `app/routers/rankings.py`: `/rankings/top` エンドポイントの `limit` 上限を `le=200` → `le=500` に変更
- `frontend/src/pages/WorldRanking.tsx`: `eventsBySport` のグルーピングキーを `sport_categories` 全結合から「Paratriathlon含む場合は"Paratriathlon"に統一」に変更

### 変更意図・背景
PR#39 でメダルアイコン・セグメント順位・1位差分の表示を実装したが、UIに反映されていなかった。原因は2つ：
1. フロントエンドが `getRankings(selProgram, 500)` を呼ぶが、バックエンドの上限が `le=200` のため FastAPI が 422 Validation Error を返しており、`allRankings` が null のまま。メダルセクションは `{allRankings && ...}` で条件レンダリングされているため完全に非表示になっていた。
2. Algolia の大会データは `sport_categories: ['Paratriathlon', 'Duathlon']` のように複数カテゴリを持つケースがあり、`join(', ')` でグルーピングキーを作ると "Paratriathlon, Duathlon" という optgroup ラベルが生まれ、Duathlon 大会が混入しているように見えていた。

### 技術的決定事項
- バックエンドの上限は 200 → 500 に増やした（パラトライアスロンは1カテゴリあたり最大でも数百名程度のため十分）
- sport_categories のグルーピングは「Paratriathlon を含む → "Paratriathlon" 固定」とした（`getUpcomingEvents` で既にフィルタ済みのため他カテゴリが入ることはない）

### 残課題・次のステップ
- API の limit 上限と frontend 側の要求値の整合性をルール化（→ CLAUDE.md に追記）
- 外部 API データのラベルをそのまま UI に使わないルールを明記（→ CLAUDE.md に追記）

## 2026-05-12: スタートリスト登録時の大会名設定機能
**コミット:** `d76f00f`
**ブランチ:** claude/startlist-race-name-input-vR8x

### 変更内容
- `app/routers/predict.py`: `POST /predict/upload-startlist` に `race_name` クエリパラメータを追加
  - 新規Raceレコード作成時に `name=race_name` を設定
  - 既存Raceに名前が未設定の場合は `race_name` で上書き
- `frontend/src/api.ts`: `uploadStartlist()` に `raceName?: string` 引数を追加し、`race_name` クエリパラメータとして送信
- `frontend/src/pages/WorldRanking.tsx`: 期間内大会リストの各イベント行に大会名入力フィールドを追加
  - Algoliaの `ev.name` を初期値として表示（ユーザーが編集可能）
  - アップロード時に入力された名前をAPIに渡す
- `frontend/src/pages/WorldRanking.css`: `.wr-race-name-input` スタイル追加

### 変更意図・背景
PR#37でスタートリストアップロード時にRaceレコードが自動作成されるようになったが、大会名（`race.name`）が設定されないため、DBには `event_id` のみが保存されていた。世界ランキング予測画面の「予測対象大会」一覧では `race.name` が表示されるため、「Race {id}」のような識別できない表示になっていた。

### 技術的決定事項
- Algoliaの `ev.name` を初期値として入力フィールドに表示し、ユーザーが短縮・編集できるようにした（例: "2026 World Triathlon Para Series Yokohama" → "2026 Para Series Yokohama"）
- 既存Raceに名前がすでにある場合は上書きしない（Excel importで設定済みの名前を守る）
- `raceNameInputs` stateをevent idをキーにした `Record<number, string>` で管理

### 残課題・次のステップ
- 登録済み大会の名称を後から編集するUIが必要な場合は `/races/{id}` PATCHエンドポイントを使用
## 2026-05-12: 未来のレースをレース一覧から非表示
**コミット:** `5a2a340`
**ブランチ:** claude/hide-future-races-from-list-mK3p

### 変更内容
- `app/routers/races.py`: `GET /races` エンドポイントにデフォルト非表示フィルタを追加
  - `include_future: bool = Query(default=False)` パラメータを追加
  - デフォルトでは `date <= today` または `date IS NULL` のレースのみ返す
  - `include_future=true` を渡すと全レースを取得可能（管理用途）

### 変更意図・背景
PR#37でスタートリストアップロード時に未来の大会の仮Raceレコードが自動作成されるようになったが、このRaceレコードがレース一覧ページ（`/races`）に表示されてしまい、まだ結果がないレースが一覧に混在する問題が発生した。未来のレースは世界ランキング予測目的でのみ使用し、それ以外の場所では非表示にする。

### 技術的決定事項
- フィルタはバックエンドAPIで実装（フロントエンドで都度フィルタするよりAPIレベルで制御する方がシンプル）
- `date IS NULL` のレースは非表示にしない（日付なしの古い歴史的レースを誤って隠さないため）
- `GET /races/{race_id}` 個別取得は変更なし（URLを知っていれば未来レースの詳細も閲覧可能）
- 世界ランキング計算はDB直接クエリのため今回の変更の影響なし

### 残課題・次のステップ
- 管理者画面に未来レース一覧（`include_future=true`）を表示するUI追加
- 未来レースの結果Excelアップロード後に自動で通常レースに昇格する処理

---

## 2026-05-12: 選手ページのグラフ大会名省略と表示件数制限
**コミット:** `12dcbf6`
**ブランチ:** claude/athlete-chart-name-limit-hY2w

### 変更内容
- `frontend/src/pages/AthleteDetail.tsx`:
  - `shortenRaceName()`関数追加（"World Triathlon"・"Paratriathlon"・"Para"を除去して短縮）
  - `AthleteCumulativeChart`の`sorted`に件数制限ロジックを追加（直近10件 OR 過去2年分の多い方）
  - `chartData`の大会名を`shortenRaceName()`で短縮表示に変更

### 変更意図・背景
グラフX軸の大会名がすべて"World Triathlon"と表示されて識別できない問題を修正。"World Triathlon"はすべての大会に共通するため省略し、地名・カテゴリ名を優先表示する。また表示件数を制限しないとグラフが見づらくなるため、直近10件または過去2年分（多い方）に絞る。

### 技術的決定事項
- 大会名省略: "World Triathlon"を正規表現で除去、"Para"（接頭辞）も除去（このアプリはPara専用のため冗長）
- 件数制限: `Math.max(10, 2年以内件数)`で計算し、`sorted.slice(-limit)`で最新側を取得
- 上限24文字で切り詰め（超過時は末尾に「…」を付与）

### 残課題・次のステップ
なし
## 2026-05-12: 選手ページのセグメント強さ順位にメダルアイコンと1位差分を追加
**コミット:** `27f8631`
**ブランチ:** claude/athlete-seg-rank-medals-9fXq

### 変更内容
- `frontend/src/pages/AthleteDetail.tsx`:
  - `segRank()`に`diffFromFirst`（1位との秒差）を返すよう拡張
  - `medalIcon()`関数追加（1位→🥇、2位→🥈、3位→🥉）
  - `fmtTimeDiff()`関数追加（秒数をMM:SS形式で表示）
  - 順位表示チップにメダルアイコンと1位とのタイム差を追加
- `frontend/src/pages/pages.css`: メダル用スタイル追加（金色ハイライト、差分テキスト）

### 変更意図・背景
選手ページに表示されるカテゴリ内のセグメント順位（総合・Swim・T1・Bike・T2・Run）において、1〜3位にはメダルアイコンを表示し、1位選手とのタイム差も表示することでパフォーマンスの相対比較を直感的にしたい。

### 技術的決定事項
- 既存の`segRank()`に`diffFromFirst`を追加する拡張で実装（破壊的変更なし）
- メダルアイコンはCSS装飾（金色ボーダー+背景）とemoji絵文字の組み合わせ
- 1位との差分は`+MM:SS`形式（1位本人は差分なし表示）

### 残課題・次のステップ
なし
## 2026-05-12: WtImportページの自動Algoliaクロール停止
**コミット:** `58e18d6`
**ブランチ:** claude/wt-import-no-auto-fetch-k3mP

### 変更内容
- `frontend/src/pages/WtImport.tsx`: ページ表示時のAlgolia自動フェッチを廃止
  - `useEffect(() => { fetchEvents() }, [])` を削除
  - マウント時はDBの`importedIds`のみ取得（自サーバーへの軽量クエリ）
  - `hasFetched`フラグを追加し、未取得時と0件時のメッセージを分離

### 変更意図・背景
WT過去大会インポートページを開くたびにAlgoliaへのリクエストが自動発行されており、不要な外部サービス負荷が発生していた。「データを取得」ボタンを明示的に押したときのみAlgoliaへクエリを投げる設計に変更。DBへのインポート済みID取得は自サーバーへの軽量クエリのため、引き続きマウント時に実行する。

### 技術的決定事項
- Algoliaは外部サービスであり、リクエスト制限・コスト・レスポンス時間の観点からオンデマンドのみに絞る
- DB（`api.getImportedEventIds()`）は自サーバーへの軽量クエリなので、ページ表示時に取得して問題ない
- `hasFetched`フラグで「未取得」と「取得済み0件」を区別し、適切なメッセージを表示

### 残課題・次のステップ
なし
## 2026-05-12: スタートリストアップロード不具合修正（未インポート大会対応）
**コミット:** `d527ed2`
**ブランチ:** claude/fix-startlist-upload-issue-DUb7G

### 変更内容
- `app/routers/predict.py`: スタートリストアップロード時、DBにRaceレコードが存在しない場合に自動作成するロジックを追加。`event_date`パラメータを新規追加。
- `frontend/src/api.ts`: `uploadStartlist()`に`eventDate`パラメータを追加し、クエリパラメータとして送信するよう変更
- `frontend/src/pages/WorldRanking.tsx`: SLアップロード時にAlgoliaイベントの`start_date`を`event_date`としてAPIに渡すよう修正

### 変更意図・背景
ワールドランキング予測で未来大会のスタートリストをアップロードしても、「スタートリストが登録された大会がありません」バナーが表示されて予測が機能しなかった。原因は、Algoliaから取得した未来大会はDBのRaceテーブルに存在しないため、スタートリストデータが保存されないままになっていたこと。

### 技術的決定事項
- アップロード時にRaceレコードが存在しない場合、event_idとevent_dateから仮のRaceを自動作成する
- ポイント（points）はデフォルト500を設定（ランキング計算に寄与させるため）
- フロントエンドからevent_dateを渡すことで、作成されるRaceレコードに正確な開催日を設定可能にした

### 残課題・次のステップ
- 自動作成されたRaceのpointsはデフォルト500（実際の大会カテゴリに基づき手動調整が必要な場合あり）
- アップロード成功後に自動的にランキング再計算するとUXが向上する

---

## 2026-05-12: Paratriathlon大会フィルタ修正・World Championships含める
**コミット:** `77e9cf1`
**ブランチ:** claude/fix-paratriathlon-filter-2BThk

### 変更内容
- `frontend/src/api.ts`: getUpcomingEvents()のAlgolia facetFilterとフロントエンドフィルタ条件を修正

### 変更意図・背景
PR#34の修正により、`sport_categories.includes('Paratriathlon')`のみでフィルタリングしていたため、World Championshipsのような親大会（specification_categories: Triathlon）が除外されていた。しかし、World Championshipsの子要素にはParatriathlon イベントが含まれるため、ユーザーは両方を見たい場合がある。

### 技術的決定事項
フィルタ条件を以下の OR 条件に変更：
1. `specification_categories`に "Paratriathlon" を含む大会
2. `specification_categories`に "Triathlon" を含む **かつ** `sport_categories`に "Paratriathlon" を含む大会

これにより、Para専用大会だけでなく、Triathlon親大会でも子要素にParaを含む場合は表示される。

### 残課題・次のステップ
なし

---

## 2026-05-12: Devonport参照削除・予測モード整理・SLアップロードUI追加
**コミット:** `e20429a`
**ブランチ:** claude/cleanup-devonport-ui-fixes-Zk7m

### 変更内容
- `app/routers/predict.py`: DEVONPORT_2025_EVENT_IDと関連コード全削除、devonport_diffなし
- `app/routers/world_ranking.py`: startlist_onlyモード・startlist_event_idsパラメータ削除
- `frontend/src/api.ts`: PredictAthleteとPredictResponseからdevonport系フィールド削除、PredictionMode整理、getUpcomingEventsにParatriathlon専用フィルタ追加
- `frontend/src/pages/Predict.tsx`: Devonportコースタブ廃止、平均コース予測のみに
- `frontend/src/pages/Rankings.tsx`: 2026 Devonport差分表示機能を削除
- `frontend/src/pages/WorldRanking.tsx`: startlist_onlyラジオボタン削除、期間内大会ごとにSLアップロードボタンを追加
- `frontend/src/pages/WorldRanking.css`: アップロードボタン・成功バッジスタイル追加

### 変更意図・背景
- Devonport 2025/2026参照は特定大会に依存したハードコードで汎用性がなく、不要になったため削除
- startlist_onlyは自動スタートリスト取得機能がなく機能として中途半端だったため削除
- Paratriathlon以外の大会（World Triathlon大会のうち複数競技を含む大会）が選択肢に出ていた問題を修正

### 技術的決定事項
- 予測モードをnone/previous_year/startlistの3択に絞り、シンプル化
- SLアップロードは期間内大会リストに直接ボタンを設けてevent_id付きでアップロード
- Paratriathlon判定は`sport_categories.includes('Paratriathlon')`でフロント側フィルタリング

### 残課題・次のステップ
- スタートリスト登録後は予測ランキング再取得が必要（ページ再操作）
- アップロード成功後に自動的に再計算するともっとスムーズ

---

## 2026-05-12: 世界ランキング期間内大会表示・スタートリスト色分け
**コミット:** `a3bf0c1`
**ブランチ:** claude/future-races-start-list-Y5vxr

### 変更内容
- `frontend/src/App.tsx`: WT大会インポートナビゲーションリンクの重複削除（3個→1個）
- `frontend/src/pages/WorldRanking.tsx`: 未来日付選択時に期間内大会の一覧表示機能を追加
  - `eventsInRange` useMemoで期間内イベントをフィルタリング
  - 期間内大会リストセクションをUIに追加（折りたたみなし、常時表示）
- `frontend/src/pages/WorldRanking.css`: 期間内大会リスト用スタイルを追加
  - SL公開済み大会: 緑背景（`.wr-event-startlist`）
  - SL未公開大会: グレー背景（`.wr-event-no-startlist`）

### 変更意図・背景
ユーザーが未来の大会を選択した際に、その日までに開催される大会を一覧で確認できるようにした。
大会ごとにスタートリストの公開状況を色分けして表示し、どの大会のスタートリストが
利用可能かを一目で判別できるようにした。

### 技術的決定事項
- **期間フィルタリング位置**: フロント側で実施（Algolia APIから既に取得済みの`upcomingEvents`から抽出）
- **色分け基準**: Algolia APIの`ev.startlist_available`フラグを使用
- **表示タイミング**: `dateMode='from_race'` かつ `selectedEvent` 存在時のみ表示

### 残課題・次のステップ
- **要件3への対応が必要**: スタートリストが公開済みの大会の参加者を直接取得して予測する機能
  - 現在は「前年同一大会の参加者」で予測しており、スタートリスト有無は色分け表示のみ
  - World Triathlon APIからスタートリストを取得するか、Excelアップロード→DB保存の仕組みが必要
  - 実装方法をユーザーと相談が必要

---

## 2026-05-12: ALS精度評価のデータリーク修正・半減期比較API追加
**コミット:** `f0e42db`
**ブランチ:** claude/improve-als-accuracy-iY9qX

### 変更内容
- `app/services/eval_difficulty.py`: ALS評価ロジックを修正（difficulty=0→フルデータALS推定値）
- `app/services/eval_difficulty.py`: `evaluate_halflife_comparison()` 関数追加（365/270/180日比較）
- `app/routers/admin.py`: `GET /admin/compare_halflife` エンドポイント追加
- `frontend/src/pages/Guide.tsx`: 評価UIにモデルの前提条件の違いを説明するノート追加
- `frontend/src/pages/Guide.css`: ノート用スタイル追加
- `scripts/compare_halflife.py`: ローカル実験用スクリプト追加

### 変更意図・背景
精度チェックでsame_cat/cross_catがALSより圧倒的に誤差が少ない状況を分析した結果、
評価上の根本的な非対称（データリーク）を発見した。

- **旧ALSの評価**: テストレースを除外してdifficultyが推定できないため `difficulty=0` を使用
- **same_cat/cross_cat**: テストレース当日の実走タイムを使ってdifficultyを計算（情報リーク）

→ 不公平な比較であったため修正。ALSはフルデータのコース難易度を使い「過去の同会場実績から
  事前推定するシナリオ」として再評価するように変更。

また、時間減衰の半減期パラメータ（現在365日）が精度に与える影響を測定するため、
API経由で365/270/180日の比較ができるエンドポイントを追加した。

### 技術的決定事項
- **評価の分割設計**: 選手強さ=hold-out、コース難易度=フルデータ（事前推定シナリオ）
  これは実用に即した比較：コース難易度は過去の同会場レースから事前に推定できる
- **半減期比較はAPIとして実装**: DB接続が必要なためスクリプトでは実行できず、
  `/admin/compare_halflife` エンドポイントとして本番DB上で実行できるように設計

### 残課題・次のステップ
- `/admin/compare_halflife` を本番サーバーで実行して半減期の結果を確認し、
  最良の半減期を `als_optimizer.py` の `_HALFLIFE_DAYS` に反映する
- same_cat/cross_catのリークを前提に「速報補正」用途として明示的に位置づけ直す

```
## YYYY-MM-DD: タイトル
**コミット:** `hash`
**ブランチ:** branch-name

### 変更内容
- 変更したファイルと概要

### 変更意図・背景
なぜその変更をしたか。どんな課題を解決したか。

### 技術的決定事項
設計上の選択肢とその理由（複数案があった場合は比較も書く）。

### 残課題・次のステップ
この変更で積み残したこと、次に着手すべきこと。
```

---

## 2026-05-12: 世界ランキング試算ブラッシュアップ（予測モード・大会フィルタ）
**コミット:** `（コミット後に記載）`
**ブランチ:** claude/world-ranking-future-dates-WIZhK

### 変更内容
- `frontend/src/api.ts`: `getUpcomingEvents()` でCANCELLED/POSTPONED大会をフィルタアウト
- `frontend/src/api.ts`: AlgoliaクエリのfacetFiltersを修正し、World Championships配下のParatriathlonイベント（子要素）もカバー
- `frontend/src/api.ts`: `WorldRankingResponse.include_predictions` を `prediction_mode` に変更
- `frontend/src/api.ts`: `api.getWorldRanking()` のシグネチャを `predictionMode` / `startlistEventIds` に更新
- `app/routers/world_ranking.py`: `include_predictions: bool` → `prediction_mode: str`（none/all/startlist_only）に変更
- `app/routers/world_ranking.py`: 未来レース予測ロジックを実装（強さランク上位30名を予測参加者とし、強さ順を予測順位として使用）
- `app/routers/world_ranking.py`: `startlist_event_ids` パラメータを追加（startlist_only モード用）
- `frontend/src/pages/WorldRanking.tsx`: 「準備中」チェックボックスを3段階ラジオボタン（予測なし/スタートリストあり大会のみ/全大会）に置き換え
- `frontend/src/pages/WorldRanking.css`: 予測モード選択のスタイル更新

### 変更意図・背景
- CANCELLED/POSTEPONEDな大会が大会選択ドロップダウンに表示されていたため、誤選択を防ぐ
- World Triathlon Championship Finals等の親イベントの中にある「Para Championships」子イベントが従来のfacetFiltersでキャッチできていなかった（sport_categories が Paratriathlon になる場合がある）
- 「未来レース予測」機能が「準備中」のままで実際に動作しなかったため、強さランクベースの予測を実装
- スタートリストが公開済みの大会のみに絞り込むオプションを追加

### 技術的決定事項
- 予測ロジック: `get_optimized_program()` で取得した強さ（strength値が小さいほど速い）の上位30名を仮想出場者とし、強さ順を予測順位として `_calc_position_points()` でポイントを計算
- 実績がある選手の実績結果は上書きしない（将来実績が予測より優先される）
- `startlist_only` モード: フロントエンドがAlgoliaから取得したスタートリスト公開済みイベントのIDをバックエンドに渡し、`Race.event_id` と照合。DBにないAlgolia IDは無視される
- Algoliaクエリ: `specification_categories:Paratriathlon OR sport_categories:Paratriathlon` の1段階フィルタに変更（World Champs子要素が `sport_categories:Paratriathlon` を持つ可能性に対応）

### 残課題・次のステップ
- 実際のスタートリスト（選手名）をWT APIから取得して予測に使う機能（現状は強さランク全員が出場という仮定）
- DBにない未来レース（まだインポートされていないWT大会）への対応
- 予測の精度評価

---

## 過去の履歴（git log より）

### 2026-05-11: GitHubへの公開・デプロイ設計確定
**コミット:** `7dd0b3f`

- masterブランチをmainにリネームし、GitHub（Adaachill/triathlon_analysis）へ公開
- デプロイ構成をRender（FastAPI）+ Neon（PostgreSQL）+ GitHub Pages（フロントエンド）に決定
- feature/als-optimizerをmainにマージ
- .gitignoreにraw_excelのロックファイル除外を追加

---

### 2026-03-10: ALSオプティマイザー導入・フロントエンド強化
**コミット:** `cdec5dd` → `14098a6`

- ALS（交互最小二乗法）による選手強度・レース難易度の計算エンジンを導入（`als_optimizer.py`）
- 予測エンドポイント（`predict.py`）を新規追加
- フロントエンドにALS難易度・セグメント比較・外れ値ハイライト表示を追加
- 予測ページ（`Predict.tsx`）を新規追加

---

### 2026-02-25: 選手・レースページの情報強化
**コミット:** `591f638` → `e5df459` → `698cec3` → `a25dd42`

- 選手ページに順位逆転情報・セグメントタイムを追加
- 逆転確率の計算ロジックを実装
- レースページにセグメントタイム表示を追加
- カテゴリ内だけでなくPTWCを除く全カテゴリ横断の難易度も計算・表示

---

### 2026-02-23: プロジェクト初期構築
**コミット:** `2cbe7d3`

- FastAPI（バックエンド）+ React/Vite（フロントエンド）のMVP構築
- SQLiteによるDB設計（Race, Result, Athleteモデル）
- Excelインポート機能（`import_excel.py`）
- GitHub Pages自動デプロイ用のGitHub Actions設定（`.github/workflows/deploy-pages.yml`）

---

## 2026-05-11: Render + Neon デプロイ対応・GitHub Pages SPA修正
**コミット:** `1dec7fd`
**ブランチ:** main

### 変更内容
- `app/database.py`: `DATABASE_URL` 環境変数でSQLite/PostgreSQL切り替え対応
- `requirements.txt`: `psycopg2-binary==2.9.10` を追加
- `render.yaml`: Renderデプロイ設定ファイルを新規作成
- `frontend/vite.config.ts`: `VITE_BASE_URL` 環境変数でGitHub Pagesのベースパス制御
- `.github/workflows/deploy-pages.yml`: ビルド時に `VITE_BASE_URL=/triathlon_analysis/` を注入
- `frontend/public/404.html`: GitHub Pages SPA直接URLアクセスの404回避
- `frontend/index.html`: 404.htmlからのリダイレクトパス復元スクリプト追加

### 変更意図・背景
ローカル専用だったアプリをWeb公開するための対応。DBをSQLiteからNeon（PostgreSQL）に
移行し、バックエンドをRenderで公開する。フロントエンドはGitHub Pagesで継続。

### 技術的決定事項

**Render + Neon + GitHub Pages を選んだ理由（vs Firebase）:**

| 検討項目 | Firebase Cloud Functions | Render + Neon |
|---|---|---|
| 既存コードの変更量 | 大（FastAPI→Cloud Functions形式に書き直し） | 最小（DB接続文字列のみ） |
| SQLiteからの移行 | FirestoreかCloud SQL（有料）が必要 | NeonでPostgreSQL、無料で使える |
| ALS計算の実行 | 関数タイムアウト・コールドスタートが懸念 | 常駐プロセスのため問題なし |
| Pythonサポート | Gen2で不安定 | ネイティブ対応 |
| コスト | 無料枠はあるがスケール時に複雑 | 無料プランが明快 |

→ 既存のFastAPI資産をそのまま活かせるRender + Neonが最小リスク・最速で選定。

**GitHub Pages SPA routing問題:**
`BrowserRouter` を使っているため、`/races/123` への直接アクセスでGitHub Pagesが404を
返す。`public/404.html` でパスをクエリ文字列にエンコードして `index.html` に転送し、
`index.html` 側のスクリプトで復元する標準的な回避策（spa-github-pages手法）を採用。
`HashRouter` への変更も検討したが、URLの見た目が変わるため採用しなかった。

### 残課題・次のステップ
1. Neonでデータベースを作成し接続文字列を取得
2. Renderにリポジトリをデプロイし `DATABASE_URL` を設定
3. GitHubリポジトリのSecretsに `VITE_API_URL`（RenderのURL）を登録
4. GitHubリポジトリのPagesを有効化（Settings → Pages → GitHub Actions）
5. Renderにデプロイ後、既存データをExcelから再インポート

---

## 2026-05-11: READMEにデプロイ手順を追記
**コミット:** `c723f5c`
**ブランチ:** main

### 変更内容
- `README.md`: Neon + Render + GitHub Pages の手順を詳細に追記

### 変更意図・背景
デプロイ手順をコード内に残しておくことで、環境を再構築する際に迷わないようにする。

### 残課題・次のステップ
- Renderデプロイ完了後にデータ（Excel）を再投入する
- GitHub PagesのURLを確認して動作確認する

---

## 2026-05-11: Webからのレース結果アップロード機能・公開URL追加
**コミット:** `351cbda`
**ブランチ:** main

### 変更内容
- `app/models.py`: `Race`モデルに`points`フィールド（優勝ポイント）を追加
- `app/database.py`: 起動時に`points`カラムをALTER TABLEで自動マイグレーション
- `app/routers/admin.py`: アップロードエンドポイントに大会名・日付・ポイント・補足のFormフィールドを追加。ポイントの範囲バリデーション（150〜750）も実装
- `app/services/import_excel.py`: メタデータをRaceレコードに保存する処理を追加
- `frontend/src/api.ts`: `uploadRaceResult`関数を追加（FormDataで全フィールドを送信）
- `frontend/src/pages/Admin.tsx`: アップロードフォームページを新規作成
- `frontend/src/App.tsx`: `/admin`ルートとナビリンク「アップロード」を追加
- `frontend/src/pages/pages.css`: フォームUI用のスタイルを追加
- `README.md`: 公開URLを追記

### 変更意図・背景
ローカルのSwagger UIでしかデータ投入できなかったのを、フロントエンドのUIから
直接アップロードできるようにした。大会情報（名前・日付・ポイント・補足）を
Excelと一緒に登録することで、レース一覧での表示情報を充実させる。

### 技術的決定事項
- DBマイグレーションはAlembicを使わず`ALTER TABLE ... ADD COLUMN`を起動時に実行する
  シンプルな方式を採用。個人開発規模では十分で、複雑な依存関係を避けられる。
- `uploadApi`を`file: File`から`form: FormData`を受け取る汎用形式に変更し、
  ファイル以外のフィールドも送れるようにした。

### 残課題・次のステップ
- 既存のRenderにデプロイされているデータには`points`がNULLのまま。
  アップロードページから再アップロードすることで補完可能。

---

## 2026-05-11: レース編集フォームに優勝ポイントを追加
**コミット:** `58bb249`
**ブランチ:** main

### 変更内容
- `app/routers/races.py`: `RaceUpdate`に`points`を追加。一覧・詳細・PATCHレスポンスにも`points`を含める。150〜750のバリデーションあり
- `frontend/src/api.ts`: `Race`と`RaceUpdateBody`に`points`フィールドを追加
- `frontend/src/pages/RaceDetail.tsx`: 編集フォームに「優勝ポイント（150〜750）」入力欄を追加。保存・表示にも対応

### 変更意図・背景
アップロード済みのレースでも後からポイントを設定・修正できるようにした。
アップロード時に設定し忘れた場合や、ポイントの変更が必要な場合に対応。

---

## 2026-05-11: 予想リザルトをアップロード型に変更・ナビ名修正
**コミット:** `e69237d`
**ブランチ:** main

### 変更内容
- `app/routers/predict.py`: ローカルファイル依存を廃止。スタートリストはメモリ上で処理するのみ。`GET /predict/2026-devonport` と `GET /predict/uploaded-startlist` を削除し、`POST /predict/upload-startlist` のみに一本化
- `frontend/src/pages/Predict.tsx`: 固定データソースを廃止し、アップロード型UIに全面リライト。アップロード前は案内画面、アップロード後は結果画面に切り替わる
- `frontend/src/api.ts`: 削除したエンドポイント（getPredictDevonport、getPredictUploaded）を削除
- `frontend/src/App.tsx`: ナビリンクを「アップロード」→「レース結果アップロード」に変更

### 変更意図・背景
Render（無料プラン）ではファイルシステムがエフェメラルなため、ローカルの
スタートリストファイルに依存する `GET /predict/2026-devonport` が常にエラーに
なっていた（"Failed to Fetch"）。ファイル保存をやめてメモリ処理に変更することで
Render上でも動作するようにした。

### 技術的決定事項
スタートリストをDBやクラウドストレージに保存する方法も検討したが、個人用途では
セッション内のみで予想結果を確認できれば十分と判断し、最もシンプルなメモリ処理を採用。
ページをリロードすると結果は消えるが、再アップロードで即座に復元できる。

### 残課題・次のステップ
- 将来的に「大会ごとにスタートリストを保存・切り替えたい」場合はDB保存に変更する

---

## 2026-05-11: マージ済みPRへの追加コミット禁止ルールを追加
**PR:** #21
**ブランチ:** claude/update-claude-rules-RuN8

### 変更内容
- `CLAUDE.md`: 「マージ済みPRへの追加コミット禁止」セクションをブランチ・PR運用ルールに追加

### 変更意図・背景
マージ後の修正・追加は必ず新しいブランチ・新しいPRで行うことを明文化し、マージ済みブランチへの追加コミットを禁止することで、git historyの整合性と変更追跡を維持。

---

## 2026-05-11: TS型エラー3件を修正（GitHub Actions ビルド失敗対応）
**PR:** #19
**ブランチ:** claude/fix-ts-errors-qWpK

### 変更内容
- `frontend/src/api.ts`: ISO3_TO_ISO2 オブジェクトの重複キー（POR）を削除
- `frontend/src/pages/RaceDetail.tsx`: `LabelList` の `content` コールバック型エラーを修正
- `frontend/src/pages/AthleteDetail.tsx`: 同様の型エラーを修正

### 変更意図・背景
GitHub Actions でのビルドが失敗していた。esbuild（開発）では実行可能だったが、tsc（CI）で検出される型エラーを修正。

---

## 2026-05-11: 世界ランク試算の大会選択をParatriathlon Triathlonのみに絞り込む
**PR:** #18
**ブランチ:** claude/wt-para-filter-VgK3

### 変更内容
- `frontend/src/api.ts`: `getUpcomingEvents()` に facetFilters を追加し、Aquathlon・Duathlon等を除外

### 変更意図・背景
ドロップダウンに Paratriathlon Triathlon 以外の種目（Aquathlon等）が混入していた問題を修正。

---

## 2026-05-11: UI全体の改善 - アイコン・国旗・グラフ強化
**PR:** #17
**ブランチ:** claude/improve-ui-with-icons-jNUuB

### 変更内容
- ナビゲーションバーとサイトロゴに絵文字アイコンを追加（📖🏆🏁🔮📤🌍）
- 全テーブルに国旗絵文字を表示（ISO alpha-3コード対応、約80ヵ国）
- Admin・Predictページに世界連盟からの「全カテゴリ一括Excel」取得方法の注意書きを追加
- レース結果ページ: Gap列追加・累積セグメントチャートに順位番号・累積タイム表示・逆転を ↑↓ と色で可視化
- 選手個人ページ: メイン行を実タイム表示に変更・セグメント累積バーチャート追加・ラインチャートにタイムラベル追加

### 変更意図・背景
UIの視認性・操作性を大幅改善。特にモバイルでのレース展開可視化、選手個人ページのセグメント別成績表示を強化。

---

## 2026-05-11: 世界ランク試算: 基準日に未来の日付・大会連動・予測結果トグルを追加
**PR:** #16
**ブランチ:** claude/world-ranking-future-dates-WIZhK

### 変更内容
- 基準日の上限制限を撤廃（未来の日付を自由に指定可能）
- 「大会から選択」モードを追加（大会日の30日前を自動計算）
- 「未開催レースの予測結果を含める」トグルを追加（準備中）
- `WorldRankingRace` に `is_future` フィールドを追加

### 変更意図・背景
予想ランキング計算の検証用。未来の日付を基準に計算できることで、大会前の順位予測が可能に。

---

## 2026-05-11: ローカル開発環境の再現手順を整備（バックエンド起動・DBセットアップ）
**PR:** #15
**ブランチ:** claude/add-backend-setup-docs-sozmD

### 変更内容
- `.gitignore`: `raw_excel/*.xlsx` / `*.xls` の除外を撤廃（Excel ファイルを git 管理対象に）
- `CLAUDE.md` のPRテンプレートにバックエンド起動手順と `import_raw_excel` データ投入手順を追記

### 変更意図・背景
クローン直後にバックエンド起動とDB再現ができるように環境構築手順を整備。

---

## 2026-05-11: 評価APIのNaN値JSONシリアライズエラーを修正
**PR:** #14
**ブランチ:** claude/fix-eval-nan-json-v9m2

### 変更内容
- `eval_difficulty.py`: `_mae`、`_rmse` の戻り値型を `float | None` に変更、データなしのとき `None` を返す

### 変更意図・背景
`/admin/evaluate_difficulty` で 500 Internal Server Error が発生していた。データなしのとき `float("nan")` が JSON で シリアライズできない問題を修正。

---

## 2026-05-11: Render起動クラッシュの修正（rankings.py ImportError）
**PR:** #13
**ブランチ:** claude/fix-rankings-import-error-x3k9

### 変更内容
- `rankings.py` line 6: `compute_optimized_program` → `compute_optimized_unified` に変更
- `/rankings/diff`: 新しい戻り値構造に対応

### 変更意図・背景
PR #10 でリネームされた関数の import が更新されておらず、Render デプロイ時に ImportError でサーバーが起動できない状態だった。

---

## 2026-05-11: レース結果に累積セグメントチャートを追加（スワイプ・アニメーション対応）
**PR:** #12
**ブランチ:** claude/cumulative-segment-chart-k7p2

### 変更内容
- レース結果ページの棒グラフをセグメント累積（積み上げ）チャートに刷新
- チェックポイント5段階（Swim → T1 → Bike → T2 → Run）でレース展開を可視化
- スワイプ・矢印ボタン・ドットタップでステップ切り替え、フェードスライドアニメーション追加
- セグメントアイコン（🏊⚡🚴🔄🏃🏁）をヘッダー・テーブル・凡例に追加

### 変更意図・背景
レース展開をより直感的に可視化し、選手のパフォーマンス変化をステップごとに確認できるように改善。

---

## 2026-05-11: Guideページに予測精度チェックセクションを追加
**PR:** #11
**ブランチ:** claude/eval-visualization-ui-qx4m

### 変更内容
- `api.ts`: `EvalResult` / `EvalModelStat` 型と `getEvaluation()` メソッドを追加
- Guide ページに「予測精度チェック」カード追加
- モデル別・セグメント別・カテゴリ別MAE を可視化（棒グラフ・比較グラフ・テーブル）

### 変更意図・背景
ALS難易度推定モデルの精度を確認し、改善効果を数値化できるようにした。

---

## 2026-05-11: Unified ALS with time decay and cross-program difficulty pooling
**PR:** #10
**ブランチ:** claude/unified-als-eval-kp9r

### 変更内容
- 統合ALS（新モデル）: プログラム別独立ALSから全プログラム横断ALSに変更
  - 難易度パラメータを全PTプログラムで共有（サンプル数不足カテゴリの精度向上）
  - 時間減衰ウェイト（半減期1年）追加（直近データを優先）
  - PTWC のバイク・ラン・T1/T2 は貢献ウェイト 0.3、スイムは 1.0
- レース結果ページ: 同一・クロスカテゴリ難易度表示を削除、ALS難易度のみ残す
- 評価エンドポイント: `GET /admin/evaluate_difficulty` で4モデル比較を実行可能

### 変更意図・背景
PTWC・PTVIなどサンプル数不足のカテゴリで精度を向上させるため、全カテゴリ横断で難易度を計算。時間減衰で直近データの重要性を反映。

### 技術的決定事項
PTWC のバイク・ラン・T1/T2 を 0.3 に設定した理由: ハンドサイクル・車いしの特性が健常者と異なるため、スイムの情報をより活用する。

---

## 2026-05-11: Add mobile hamburger side drawer navigation
**PR:** #9
**ブランチ:** claude/mobile-hamburger-nav-bq7p

### 変更内容
- 画面幅 ≤700px で上部ナビを非表示、右上にハンバーガーボタン（≡）を表示
- タップで右からドロワーメニューをスライドイン
- ドロワーはリンククリック・外側タップ・オーバーレイタップで閉じる

### 変更意図・背景
スマートフォンでの操作性を大幅改善。限定的な画面幅を有効活用。

---

## 2026-05-11: Filter out non-PT programs from import and API
**PR:** #8
**ブランチ:** claude/filter-pt-programs-only-ax3k

### 変更内容
- インポート時に `Program Name` が `"PT"` で始まらない行をスキップ
- `/programs` APIレスポンスから非PTプログラムを除外

### 変更意図・背景
World Triathlon のパラトリアスロン（PT）カテゴリのみを対象とするため、その他の種目（Aquathlon等）をフィルタリング。

---

## 2026-05-11: Redesign UI: guide as root, athlete period stats, segment ranks, difficulty toggle
**PR:** #7
**ブランチ:** claude/redesign-guide-race-athlete-ui-x7m2

### 変更内容
- ルート変更: `/` を使い方（Guide）ページに、ランキングを `/rankings` へ
- 使い方ページにサーバー起動待ちの通知追加
- レース結果ページ: 難易度ブロックをページ下部の折りたたみトグルに移動
- 選手詳細ページ: 期間別成績テーブル（過去365日 / 366〜730日前）をセグメントごとに追加
- 選手詳細ページ: 各セグメントの強さランキングチップを追加

### 変更意図・背景
初心者向けのガイドを目立たせ、使い方を最初に提示。選手詳細の過去成績追跡を強化。

---

## 2026-05-11: fix: event_id/race_id不整合の解消とアップロードバグ修正
**PR:** #6
**ブランチ:** claude/fix-event-id-race-id-consistency-np4w

### 変更内容
- サーバー起動時に自動マイグレーション実行（`init_db()`）
  - float形式の `Race.event_id` を整数文字列に正規化
  - 重複 Race を集約、孤立 Race を削除
  - `Race.event_id` に UNIQUE インデックスを追加
- 4つのアップロードバグ修正:
  1. pandasが数値Event IDをfloatで読む問題
  2. SQLite id再利用で別レースのResultsを誤削除
  3. 同event_idの別カテゴリ上書き削除
  4. エラーメッセージの握りつぶし

### 変更意図・背景
既存DBの不整合を修正し、以降のアップロードバグを防止。ユーザーに詳細なエラーメッセージを提供できるように改善。

---

## 2026-05-11: feat: 世界ランキングのperiod1/period2をcurrent/previousにリネーム
**PR:** #5
**ブランチ:** claude/world-ranking-page-bk92

### 変更内容
- APIレスポンスのフィールド名: period1_start/end → current_start/end、period2_start/end → previous_start/end
- フロントエンドのラベル: 「直近1年」→「Current」、「その前の1年」→「Previous」

### 変更意図・背景
ラベルをより明確で理解しやすくするため、期間を「current / previous」と命名。

---

## 2026-05-11: fix: アップロード時に同一Event IDの別カテゴリ結果を上書きするバグを修正
**PR:** #4
**ブランチ:** claude/fix-upload-overwrite-zq3k

### 変更内容
- pandasが数値Event IDをfloatで読む問題を `normalize_event_id()` で解決
- SQLiteの id 再利用で別レースの Results が誤削除される問題を修正（削除を `program_name` 単位に）
- 同一Event IDの別カテゴリを順番にアップロードしても先のデータが残るように修正
- `admin.py` で exception をcatchして詳細メッセージを返す

### 変更意図・背景
アップロード機能の複数バグを修正し、データの完全性を確保。

---

## 2026-05-11: feat: 世界ランキング試算ページを追加（開発中）
**PR:** #3
**ブランチ:** claude/world-ranking-page-bk92

### 変更内容
- バックエンド: `GET /world-ranking` API を新規追加
  - `as_of_date` と `program_name` から Period1・Period2 のランキング計算
  - Period1: 過去365日の上位3大会（全ポイント）
  - Period2: 366〜730日前の上位3大会（ポイント × 1/3）
  - 順位ポイント = 優勝ポイント × 0.925^(順位-1)
- フロントエンド: `/world-ranking` ページ新規追加
  - カテゴリ選択 + カレンダー日付選択でリアルタイム再計算
  - 行クリックで貢献レース内訳を展開（上位3大会ハイライト）
- ナビに「世界ランク試算」を控えめに表示、開発中バナー追加

### 変更意図・背景
選手の世界ランキングシミュレーション機能。基準日を変更して過去・未来の想定順位を計算可能に。

### 技術的決定事項
ランキング計算は DB クエリ（ORDER BY） ではなく Python で実装。柔軟な期間分割・加重計算を実現。

---

## 2026-05-11: ライトテーマ＋使い方ガイドページの追加
**PR:** #2
**ブランチ:** claude/light-theme-guide-pqrs

### 変更内容
- カラーテーマ変更: ダーク系 → 白ベース＋青（World Triathlonイメージ）
- 使い方ガイドページ追加 (`/guide`): クイックスタート・用語解説・機能一覧カード
- ナビ更新: 「使い方」リンク先頭追加、「レース結果アップロード」→「アップロード」短縮
- diff/チップ色調整: 白背景で視認できる緑・赤に変更
- `CLAUDE.md` に機能ごとブランチ・別PR ルール記載

### 変更意図・背景
初回アクセスユーザーへのオンボーディング改善。ダーク系からライト系に変更して親しみやすさ向上。

---

## 2026-05-11: レース一覧・結果ページUIリデザイン＋ライトテーマ＋使い方ガイド
**PR:** #1
**ブランチ:** claude/redesign-race-list-ui-umja8

### 変更内容
- レース一覧ページ: カテゴリ選択プルダウン削除、日付の新しい順ソート、テーブル形式に変更
- 結果ページ: 実タイム合計を太字強調、「表示」プルダウンで3モード切替（実タイム / 標準化タイム / ギャップ）
- カラーテーマ: ダーク系 → 白ベース＋青に変更
- 使い方ガイドページ (`/guide`) を新規追加
- ナビ: 「使い方」リンク追加

### 変更意図・背景
初期UIデザインの大幅リファクタリング。操作フロー改善とビジュアル刷新を同時実施。

---

## 2026-05-11: PRラベル必須化・開発ルール整備
**ブランチ:** claude/add-dev-rules-Xp3q

### 変更内容
- `CLAUDE.md`: PRラベル（feat/fix/docs/refactor/perf/test/chore）の必須化ルールを追加
- `CLAUDE.md`: リファクタリング安全ルール（リネーム前の全参照検索義務）を追加
- `CLAUDE.md`: マージ前チェックルール（`npm run build` + `tsc --noEmit`）を追加
- `CLAUDE.md`: テスト実行ルール（インポート機能などの変更時）を追加
- `CLAUDE.md`: ドキュメント更新ルール（変更種別と更新対象ファイルの対応表）を追加
- `CLAUDE.md`: セキュリティルール（バリデーション、ファイルシステム非依存、環境変数、エラーレスポンス）を明文化

### 変更意図・背景
CHANGELOG.mdの過去のPR分析から再発防止ルールとして必須化：
- PR #13（ImportError）→ リファクタリング安全ルール
- PR #19（TS型エラーのCIビルド失敗）→ マージ前チェックルール
- PR #6（インポート4バグ）→ テスト実行ルール
ドキュメント・セキュリティはガイドラインから強制力のあるルールに格上げ。

### 残課題・次のステップ
- pytest（バックエンド）・vitest（フロントエンド）の実際の導入
- GitHub Actions に `npm run build` + `tsc --noEmit` の自動実行ステップを追加

---

## 今後の記録はここより上に追記
