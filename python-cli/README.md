# ModifyMusicTagUTF2 Python CLI

mp3 を再帰走査し、ID3v1 / ID3v2 を確認して以下を行います。

- Shift-JIS または UTF-8 由来のタグ値を UTF-16 へ正規化
- ASCII のみの値は変更しない
- ID3 タグがないファイルも `empty_tag_files` グループに含めて検出

## 使い方

```powershell
python -m modify_music_tag_utf2.cli <folder>
python -m modify_music_tag_utf2.cli <folder> --apply
python -m modify_music_tag_utf2.cli <folder> --json-output .\dry-run-report.json
python -m modify_music_tag_utf2.cli <folder> --json-output .\dry-run-report.json --detailed-report
```

- デフォルトは dry-run です（書き込みなし）。
- `--apply` 指定時はバックアップを自動作成します。
- `--apply --no-backup` でバックアップを無効化できます。
- `--json-output` 指定時は、`conversion_required_files` / `no_conversion_needed_files` / `empty_tag_files` を分けた JSON レポートを書き込みます。
- 既定では変換不要タグ（ASCII/既にUTF-16）の `changes` 詳細を省略します。
- `--detailed-report` を付けると、変換不要タグを含む詳細を従来どおり出力します。
