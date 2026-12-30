# P01 の協働設計

人間の研究責任者が研究範囲と判断を確定する。Coordinator は依頼から独立した工程を取り出し、
各担当へ仕様と書き込み範囲を渡す。[手順](../../collaboration/PROTOCOL.md) と
[判断理由](../decisions/ADR-0001-collaboration.md) を参照。

| 工程 | 主な入力 | 担当 / 出力 |
| --- | --- | --- |
| 調査 | 問い、文献 | Researcher / [研究計画・仮説](../research/README.md) |
| 設計 | 要求、調査結果 | Architect / 技術設計と [ADR](../decisions/) |
| 実装 | 承認済み設計 | Developer / 差分とテスト結果 |
| 実験 | [事前仕様](../experiments/spec.md)、入力版、実装 | Experimenter / 生データと[報告書](../experiments/report.md) |
| 独立検証 | 仕様、検証対象 | Tester / 再現手順とテスト結果 |
| レビュー | 先行成果、関連ログ | Reviewer / 独立した指摘ログ |

各工程はタスクの必要に応じて選ぶ。読み取り対象と書き込み対象が重なる場合は先行作業を完了させる。
担当ごとのログからタスク仕様へ、統合報告から各ログと成果物へ相対リンクを張る。
台帳は依存関係と状態、STATUS は再開地点、タスク仕様は検証証跡を含む合意内容を管理する。

## 設定の適用範囲

[プロジェクト設定](../../.codex/config.toml) の `[agents]` で有効化し、主スレッドを除く
同時サブエージェントを 3 に制限する。役割ごとのファイルは
[.codex/agents/](../../.codex/agents/) に置き、モデルと推論設定は指定しない。
[公式ガイド](https://learn.chatgpt.com/docs/agent-configuration/subagents) と
[設定スキーマ](https://developers.openai.com/codex/config-schema.json) を 2026-12-30 に参照。
CLI 0.180.0 の `codex features list` では旧 `multi_agent` は非推奨、
`multi_agent_v2` はこの環境で false。V1 の `max_depth = 1` は V2 で無視される。
規約による再委任禁止は権限境界ではない。Coordinator は子の実行記録も確認する。
