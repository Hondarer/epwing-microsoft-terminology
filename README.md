# epwing-microsoft-terminology

Microsoft Terminology Collection (`JAPANESE.tbx`) を EPWING 形式の電子辞書に変換するスクリプト群です。  
EBWin4 などの EPWING リーダーで英和・和英の両方向検索ができます。

Microsoft Terminology Collection は、過去に [Microsoft ランゲージ ポータル](https://www.microsoft.com/ja-jp/language/) に掲載されていたもので、現在は [Microsoft language resources](https://learn.microsoft.com/ja-jp/globalization/reference/microsoft-language-resources) からダウンロードすることができます。

## 使用例 (EBwin)

![使用例](images/ebwin_use.png)

## 成果物

```
dist/MS_TERMINOLOGY/
├── CATALOGS                    カタログバイナリ
├── EN2JA/DATA/HONMON.ebz       英和辞書 (39,780 エントリ)
├── JA2EN/DATA/HONMON.ebz       和英辞書 (38,508 エントリ)
└── GLOSSARY/DATA/HONMON.ebz    統合辞書・双方向リンク付き (78,288 エントリ)
```

「ＭＳ用語集」は英和・和英を統合した辞書で、各エントリに相手言語へのクリッカブルリンクが付きます。`EN2JA` / `JA2EN` の見出しには品詞が `《...》` 形式で付き、統合辞書では `《英, ...》` / `《和, ...》` のように言語も付与されます。同一見出しになる複数項目は本文内で番号付き小項目として統合表示され、日本語エントリでも対応する英語の definition を表示します。

```
アクション《和, 名詞》
  13. In Microsoft Viva Goals, a group of tasks or work items that align to a team's objectives or key results.
  [同義語] プロジェクト, To Do, イニシアティブ, 成果物
  → project
  → To Do
  → initiative
  → action
  → deliverable
```

## 動作環境

| 項目 | バージョン |
|---|---|
| OS | Linux / WSL2 |
| Python | 3.6.8 以上 |
| Perl | 5.26.3 以上 |
| GCC / Make | 8.5.0 / 4.2.1 以上 |
| zlib-devel | インストール済みであること |

## ビルド手順

```bash
# 1. 外部ツールのセットアップ (初回のみ)
bash scripts/setup_freepwing.sh   # FreePWING 1.5
bash scripts/setup_eb.sh          # EB Library 4.4.3 (ebzip)

# 2. 入力ファイルの取得 (初回のみ)
bash scripts/00_download_tbx.sh   # JAPANESE.tbx をダウンロード (約 168MB)

# 3. ソースデータの変換
python3 scripts/01_parse_tbx.py   # JAPANESE.tbx → intermediate/terminology.json
python3 scripts/02_gen_fp.py      # terminology.json → build/*.fp (EUC-JP)

# 4. EPWING ビルド
bash scripts/03_build_epwing.sh   # FreePWING で HONMON を生成
bash scripts/04_compress_ebz.sh   # HONMON → HONMON.ebz (約 74% 削減)
```

## スクリプト詳細

| スクリプト | 役割 |
|---|---|
| `scripts/setup_freepwing.sh` | FreePWING 1.5 を Debian mirror から取得してローカルビルドします |
| `scripts/setup_eb.sh` | EB Library 4.4.3 を Debian mirror から取得してローカルビルドします |
| `scripts/00_download_tbx.sh` | Microsoft サーバーから `JAPANESE.tbx` をダウンロードして `input/` に配置します |
| `scripts/01_parse_tbx.py` | TBX を XML パースして `intermediate/terminology.json` に変換します |
| `scripts/02_gen_fp.py` | JSON から EUC-JP 形式の `.fp` ソースファイルを生成します |
| `scripts/fpw_parser.pl` | FreePWING 用 Perl パーサです (`fpwutils.mk` から呼ばれます) |
| `scripts/03_build_epwing.sh` | `fpwmake` で HONMON を生成し `dist/MS_TERMINOLOGY/` に配置します |
| `scripts/04_compress_ebz.sh` | `ebzip` で HONMON を `.ebz` 形式に圧縮します |

## ディレクトリ構成

```
epwing-ms-glossary/
├── input/
│   └── JAPANESE.tbx          入力: Microsoft Terminology Collection
├── scripts/                  変換・ビルドスクリプト
├── intermediate/
│   └── terminology.json      中間データ (01 の出力)
├── build/                    FreePWING ビルド作業ディレクトリ
├── dist/
│   └── MS_TERMINOLOGY/       EPWING 成果物
└── local/                    FreePWING / EB Library インストール先 (自動生成)
```

## 注意事項

### EUC-JP 文字コード変換

FreePWING は JIS X 0208 (2 バイト EUC-JP) のみを受け付けます。  
`02_gen_fp.py` では 2 段階の変換を行っています。

1. **明示置換** (`SUBSTITUTIONS` テーブル): EUC-JP に存在しない 18 種の文字を事前に置換します
2. **安全網** (`_strip_jis0212()`): JIS X 0212 相当の文字 (ラテン拡張) を NFKD 経由で ASCII 化します

### FreePWING ビルドの注意点

- `./configure` に `--with-perllibdir=$LOCAL/lib/perl5` が必須です  
  (省略すると `/usr/local/lib64/perl5` への書き込みを試みて失敗します)

## EBWin4 での使い方例

1. EBWin4 を起動して「辞書の追加」を選択します
2. `dist\MS_TERMINOLOGY` フォルダ (WSL の場合は `\\wsl.localhost\...\dist\MS_TERMINOLOGY`) を指定します
3. 英語検索: `Windows`、`folder` など
4. 日本語検索: `フォルダー`、`ウィンドウ` など
