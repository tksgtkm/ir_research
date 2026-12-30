# ir_research

P01 は全文検索とベクトル検索を同じ条件で比較するためのローカル実験基盤です。
現段階では固定応答による動作確認までを提供します。検索方式、評価指標、
実データの取得は後続タスクで追加します。

作業の再開・分担・レビューには [協働基盤の利用方法](collaboration/README.md) と
[タスク台帳](collaboration/TASKS.md) を参照してください。

## 起動と確認

Git、uv、Docker Engine と Docker Compose（`up --wait` 対応）を用意し、
リポジトリのルートで実行します。初回は Python、依存パッケージ、イメージを取得します。

```sh
uv python install 3.15.3
uv sync --locked
uv run --locked pytest -q

docker compose config --quiet
docker compose up -d --wait --wait-timeout 150
uv run --locked ir-check
uv run --locked pytest -q -m integration
```

`.python-version` は 3.15.3、パッケージの対象は Python 3.15 系です。
通常の pytest は Docker なしで実行できます。`-m integration` を付けると
起動中のサービスを使うテストだけを実行します。

| 接続先 | 既定値 | `ir-check` の確認内容 |
| --- | --- | --- |
| OpenSearch | `http://127.0.0.1:9200` | バージョンとクラスタ状態（green または yellow） |
| PostgreSQL | `127.0.0.1:5432`、DB `ir_research`、ユーザー `ir`、パスワード `ir_local` | SQL 接続とサーバーバージョン |
| pgvector | 同じ DB の `vector` 拡張 | 拡張バージョンと `vector` 型へのキャスト |

`ir-check` は両方の接続を試し、失敗があれば終了コード 1 を返します。
pgvector は PostgreSQL と同じプロセス内で動くため、コンテナは計 2 個です。
Compose のプロジェクト名は `ir-research-p01` で、イメージはダイジェストで固定しています。
OpenSearch は単一ノードでセキュリティプラグインを無効にし、両サービスとも
公開ポートをループバックに限定しています。信頼できるローカル環境専用です。

### 設定変更とトラブル対応

- ポートが使用中なら、起動前に同じシェルで
  `export OPENSEARCH_PORT=19200 POSTGRES_PORT=15432` を実行します。
  `POSTGRES_PASSWORD` も初回起動前に変更できます。Compose と Python が同じ値を
  参照できるようにシェルで export してください。Python は `.env` を自動読込しません。
- 起動に失敗したときは `docker compose ps -a` と
  `docker compose logs --tail 100 opensearch postgres` で原因を確認します。
  OpenSearch が `vm.max_map_count` の不足を報告した場合は、Docker が動く Linux
  ホストで `sysctl vm.max_map_count` を確認し、ログが要求する値以上に設定します。
- DB 初期化用の `docker/postgres/01-vector.sql` が実行されるのは空のデータ領域での
  初回起動時です。既存 DB で拡張が不足している場合は次を実行し、再度接続を確認します。

```sh
docker compose exec -T postgres psql -U ir -d ir_research -v ON_ERROR_STOP=1 < docker/postgres/01-vector.sql
uv run --locked ir-check
```

停止は `docker compose down` で行います。名前付きボリュームにデータが残ります。
既存 DB のパスワードは環境変数を変えるだけでは更新されません。

## 実験記録の動作確認

次の例は Docker なしで動きます。固定した 1 文書、1 クエリ、1 件の正解判定と
既知の応答を使って保存と再実行を確認します。

```sh
first=$(uv run --locked ir-smoke experiments/smoke.toml)
cat "$first/events.jsonl"
cat "$first/metrics.json"
second=$(uv run --locked ir-smoke "$first/config.toml")
diff "$first/rankings.json" "$second/rankings.json"
diff "$first/metrics.json" "$second/metrics.json"
```

両方の `diff` が無出力で終了すれば一致しています。`fixture_match` の値 1.0 は
固定応答と正解判定の受け渡しが成功したことを示します。検索品質は測定していません。

設定の `name` は実験名、`top_k` はクエリごとの取得上限、`seed` は検索側に
渡す乱数シードです。`experiments/` の TOML は Git で管理します。実行ごとに
`runs/<UTC日時>-<識別子>/` を新規作成します。

| ファイル | 内容 |
| --- | --- |
| `config.toml` | 実行時の設定のコピー |
| `metadata.json` | Git コミット、未コミット変更の有無、Python、検索・評価クラス、入力データと uv.lock と compose.yaml の SHA-256 |
| `events.jsonl` | UTC 時刻、処理段階、件数、失敗時の例外型 |
| `rankings.json` | クエリ ID ごとの順位順の文書 ID とスコア。評価前に保存 |
| `metrics.json` | 評価器が返した指標名と数値 |

実験を共有するときは、変更をコミットした状態で実行し、実行ディレクトリと
入力データの版・入手方法を一緒に保管します。`git_dirty` が true の場合、
コミット ID だけではコードを復元できません。ハッシュは入力の順序を含む照合用で、
データ本体は保存しません。`runs/` とローカルデータ用の `data/` は Git の対象外です。

## 実装を追加する場所

- `src/ir_research/models.py` の `Dataset` は `Document(doc_id, text)`、
  `Query(query_id, text)`、`Qrel(query_id, doc_id, relevance)` をまとめます。
  ID は文字列、適合度は整数です。重複 ID、未知の参照、重複判定を拒否します。
- `search/` に方式ごとのモジュールを追加し、`Retriever` の `index` と `search`
  を実装します。結果は `Hit(doc_id, score)` の上位順で、同点の順序も検索側で確定します。
  検索側には正解判定を渡しません。
- `evaluation/` の `Evaluator.evaluate` はランキングと正解判定だけを受け取ります。
  検索サービスに依存しないため、同じランキングを複数の評価器に渡せます。
- `experiment.run_experiment(config_path, dataset, retriever, evaluator)` に
  各実装を渡すと、共通の検証と記録処理が動きます。実装の継承や中央登録は不要です。
  最小例は `src/ir_research/smoke.py` にあります。
