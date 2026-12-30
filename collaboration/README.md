# P01 の協働を始める

1. [AGENTS.md](../AGENTS.md) → [協働手順](PROTOCOL.md) → [現在地](STATUS.md) →
   [台帳](TASKS.md) → 担当仕様・関連ログの順に読む。
2. Coordinator は [タスク雛形](templates/task.md) を `tasks/<タスクID>.md` として複製し、
   依存関係と変更対象を確定する。担当ごとに [作業ログ](templates/log.md) を作る。
   ログ名の例は `logs/researcher/P01-RES-001_20261230T120000+0900_run01.md`。
3. [研究計画](../docs/research/README.md)、[技術設計](../docs/architecture/)、[実験記録](../docs/experiments/README.md)
   から成果物の保存先を選ぶ。重要な判断は [ADR 雛形](templates/adr.md) で記録する。
4. Coordinator は検証結果とログを統合し、[引き継ぎ](templates/handoff.md) と状態を更新する。
   作業を別環境に移す前に、未コミットのログと設定も含めて共有できているか確認する。

## 設定を確認する

プロジェクト設定が読み込まれる信頼済みのリポジトリで、ルートから実行する。
既存の信頼設定や承認ポリシーは維持する。設定を編集した後は新しいセッションで確認する。

```sh
codex --version
codex features list | grep multi_agent
codex app-server --strict-config --print-startup-config >/dev/null
uv run --locked python collaboration/check.py
```

最後の検査で TOML、CLI が提示する 6 役割、ローカルの文書リンクを確認する。
設定が読み込まれない場合は、起動ディレクトリ、信頼状態、CLI のバージョンを点検する。
[設計上の制約](../docs/architecture/collaboration.md) も確認する。

## 新規セッションで引き継ぎを再検証する

未使用のタスク ID を割り当て、他の Coordinator が台帳を編集していない状態で
リポジトリ直下から `codex` を起動する。次の依頼文を使える。

> 協働手順に従い、新規の確認タスクを発行してください。カスタム役割 researcher を
> 起動して README の実験記録方式を調べ、専用ログに保存させてください。完了後に
> reviewer を起動し、そのログと README を照合して別のログに記録させてください。
> Coordinator は両ファイルを読み、証跡と未検証点を仕様に統合して台帳と状況を更新してください。

役割指定の成否、ログの実在、後続ログからの参照、統合報告と台帳の一致を確認する。
通常のエージェントで役名を名乗るだけではカスタム役割の検証にならない。
[初回の構築記録](tasks/P01-DEV-000.md) を参照。
