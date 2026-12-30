# タスク台帳

| ID | 状態 | 担当 | 依存 | 対象 |
| --- | --- | --- | --- | --- |
| [P01-DEV-000](tasks/P01-DEV-000.md) | 完了 | Coordinator、Architect、Researcher | 先行なし、構築後に P01-TEST-000 で検証 | 協働基盤 |
| P01-DEV-001 | ローカル検証済み | Coordinator | なし | [実験基盤](../README.md) |
| [P01-TEST-000](tasks/P01-TEST-000.md) | 完了 | Coordinator → researcher → reviewer → Coordinator | [P01-DEV-000](tasks/P01-DEV-000.md) の設定・手順 | 新規セッションでのログ受け渡し |
| [P01-PR-001](tasks/P01-PR-001.md) | レビュー中 | Coordinator、Reviewer | P01-DEV-000、P01-DEV-001 | 初期基盤を main に提出 |
