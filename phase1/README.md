# セール書架の価格確認日時と広告

## 日次選書

phase1/config.json の daily を両ページ共通の正本にする。HTMLの daily コメント間は配信時に再生成する。旧 cards と data/phase-a.json は空に保つ。補助JSは旧形式向けであり、新しい選書を生成しない。

asin・title・author・publisher・volume・topic・reason に書誌と選評、base・price・points に比較価格、購入価格、ポイントを整数で記録。未確認は null。source_url に広告タグなしの確認元、checked_at と source_updated_at は時差付き。verified と publish がともに true の確認済み作品だけを対象にする。取り下げは publish を false にする。end_date は JST の YYYY-MM-DD、end_time は確認済みの HH:MM または null。日付のみなら翌日から除外し、確定時刻は表示しない。期限や価格の確認待ちでは購入リンクを出さない。期限内でも価格変動があり得るため日次で再照合する。

python -B -m unittest discover -s phase1 と node phase1/test_compare.cjs で検査。配信用コピーで python phase1/render.py --apply を実行。生成物の再実行も可能。ブラウザは端末時計で有効期間を判定し、JS無効時は価格を表示しない。

## 巻別試算と共有

daily の各作品に compare を任意で追加。through は対象期間の最終日（JST、YYYY-MM-DD）、publisher は出版社名、edition は regular / part / bundle、plus は読み放題対象を確認した場合に true。ranges は同一条件ごとの開始巻・終了巻の組、excluded は除外を確認した範囲のみ。例として [[1,25],[26,26]] は26巻を別条件で計算する。欠番や最終巻を推測しない。source_url に根拠を記録。根拠のない場合や期限後には巻別情報を使わない。

金額は閲覧者が入力する。未試算を末尾にして実質単価で並べ替える。共有リンクはその日のページ内のASINを指すため、掲載終了後も同じ作品を表示する保証はない。回帰確認は node phase1/test_compare.cjs と python phase1/test_render.py -v。

kindle_name は広告および data-kindle-name 属性付きの専用span、metaに使う。offers は通常空。公式条件確認後のみ service（kindle または audible）、headline、terms（対象者・期限・更新条件）、source_url、url（タグ付きAmazon.co.jp）、start、end_exclusive、checked_at、verified（true）を設定。終了時刻または確認24時間後の早い方で非表示。JS無効時も非表示。

python phase1/test_render.py -v でテスト。python phase1/render.py --apply は配信用コピーだけで実行し、生成HTMLをコミットしない。00:20 JST予定の定時実行は登録情報の再評価。リポジトリ変数 PHASE1_SCHEDULE_DEPLOY が true の時だけ定時配信する。通常のmain pushで既存のWorkers配信を実行する。
