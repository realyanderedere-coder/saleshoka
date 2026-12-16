# セール書架の価格確認日時と広告

日次編集時は2ページのカードを更新してから、ルートで python phase1/render.py --hashes を実行する。phase1/config.json の cards を当日のASINごとに更新し、hashes には照合した両ページのカードのハッシュを登録する。本文変更時は再照合する。未登録なら警告して日時を省略する。セール終了の判定・価格取得・選書は従来通り編集者が行う。

source に確認元、fetched_at に実際の取得日時をUTCオフセット付きISO形式で指定。参照元の更新日時しか確認できないときは source_updated_at のみを使う。期間限定ポイントを確認したら points を limited、通常ポイントなら standard とする。確認できなければ省略する。

kindle_name は広告および data-kindle-name 属性付きの専用span、metaに使う。offers は通常空。公式条件確認後のみ service（kindle または audible）、headline、terms（対象者・期限・更新条件）、source_url、url（タグ付きAmazon.co.jp）、start、end_exclusive、checked_at、verified（true）を設定。終了時刻または確認24時間後の早い方で非表示。JS無効時も非表示。

python phase1/test_render.py -v でテスト。python phase1/render.py --apply は配信用コピーだけで実行し、生成HTMLをコミットしない。00:20 JST予定の定時実行は登録情報の再評価。リポジトリ変数 PHASE1_SCHEDULE_DEPLOY が true の時だけ定時配信する。通常のmain pushで既存のWorkers配信を実行する。
