# 夜更けのミルバンド 自動配信

`episodes/` に置いた話を、公開日時が来たら RSS（`feed.xml`）に載せます。Spotify がその RSS を読んで配信します。

1話分のファイル例（`episodes/ep004.json`）：

```json
{
  "season": 1,
  "number": 4,
  "title": "第4話 題名",
  "description": "あらすじ",
  "publish_at": "2027-01-06T21:50:00+09:00",
  "audio_url": "MP3のURL",
  "cover_url": "カバー画像のURL"
}
```

- `audio_url` と `cover_url` は、保存が済むと自動で消えます。
- 公開後に `guid` を変えると、別の話として二重に出ます。変えないでください。
