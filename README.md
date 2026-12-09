# ゲーセン口コミ Discord 通知

## セットアップ
1. SerpApi でキー取得 / Discord でチャンネルの Webhook URL を作成
2. `SERPAPI_KEY=xxx python notifier.py --find "店名 地域"` で `data_id` を調べ、`stores.json` に追記
3. GitHub に push し、Settings > Secrets に `SERPAPI_KEY` と `DISCORD_WEBHOOK_URL` を登録
4. Actions タブから `review-notify` を手動実行(初回は既読登録のみで通知なし)

## 仕様
- 3時間おきに新着順でレビュー取得 → 未通知のものだけ Discord に Embed 通知
- 既読IDは `state.json` に保存しコミット
- 費用目安: 1店舗×1回=1クレジット。10店舗×8回/日×30日=2,400/月(無料枠は月250なので有料プランか間隔調整が必要)
