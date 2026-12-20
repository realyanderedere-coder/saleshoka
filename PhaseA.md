# セール書架 Phase A
基準 main 97a721244bfdab781db9af001536eb7a96d9d2d5。Node.js 22以上推奨。追加依存なし。
リポジトリ直下で git apply --check Saleshoka_PhaseA.patch → git apply Saleshoka_PhaseA.patch → npm run phase:a → npm run test:phase → git diff で確認。公開は別途承認。復元は適用直後なら git apply -R --check の後、同じパッチを git apply -R で戻す。

## 日次作業
両HTMLの作品カードを更新した後、data/phase-a.json を当日分に入れ替えて npm run phase:a を実行。古い追加表示は再生成時に除去する。静的HTMLのため再生成・再配信までは残る。対象なしなら {}。両ページに同じ第1巻が各1件必要。title は h3 の内容と完全一致。次は架空の入力例であり掲載不可。

```json
{
  "B000000001": {
    "title": "架空作品 第1巻",
    "offer": {
      "checked": "2026-12-20",
      "end": "2026-12-31",
      "source": "https://example.org/sale",
      "set": {"asin": "B000000002", "allVolumes": true},
      "rates": [90,90,null,50,50],
      "points": {"terms": "https://example.org/terms", "expires": "2027-01-31"}
    }
  }
}
```

- offer、set、rates、points は独立して省略可能。checked はJST当日、end は最終掲載可能日。日中終了なら終了前に撤去。根拠URLの内容は編集者が確認する。
- set は同一Kindle版の全巻セット商品を確認した場合だけ使用。シリーズ一覧や一部巻セットは不可。
- rates は第1巻から順に同一基準の値引率を整数で記録。ポイント還元は混ぜない。未確認・対象外は null。例では「1〜2巻 90%OFF ｜ 4〜5巻 50%OFF」。
- points はキャンペーン固有の失効日が明記された場合のみ。規約が付与翌月末を明記し、実際の付与日も確定している場合に限り expires の代わりに "rule":"followingMonthEnd","granted":"2026-12-20" を指定。購入日やフェア終了日から推測しない。
