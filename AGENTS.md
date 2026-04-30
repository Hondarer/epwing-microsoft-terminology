# AGENTS.md

このリポジトリで作業する際に必要な技術的知見をまとめる。

## プロジェクト概要

Microsoft Terminology Collection（`JAPANESE.tbx`）を EPWING 形式の電子辞書に変換する。
成果物は EBWin4 等の EPWING リーダーで読み込める `dist/MS_TERMINOLOGY/` 以下のバイナリ群。

### サブブック構成

| ディレクトリ | 内容 | パーサ |
|---|---|---|
| `EN2JA/` | 英和辞書 (43,093 エントリ) | `fpw_parser.pl` |
| `JA2EN/` | 和英辞書 (42,018 エントリ) | `fpw_parser.pl` |
| `GLOSSARY/` | 統合辞書・双方向リンク付き (68,762 エントリ) | `fpw_parser_glossary.pl` |

---

## ビルドフロー

```
scripts/01_parse_tbx.py   → intermediate/terminology.json  (TBX → JSON)
scripts/02_gen_fp.py       → build/{en2ja,ja2en,glossary}.fp  (JSON → EUC-JP .fp)
scripts/03_build_epwing.sh → dist/MS_TERMINOLOGY/{EN2JA,JA2EN,GLOSSARY}/DATA/HONMON
scripts/04_compress_ebz.sh → HONMON → HONMON.ebz
```

`03_build_epwing.sh` の内部フロー（`fpwmake all` が実行するステップ）：

```
fpwhalfchar → fpwfullchar → fpwparser（パーサ Perl スクリプト）
→ fpwsort → fpwindex → fpwcontrol → fpwlink → honmon
```

- **fpwmake** は `fpwutils.mk` を `include` した `Makefile` を `make` する
- パーサは `${PERL} -I${PERLPATH} ${FPWPARSER} -workdir ${WORKDIR} ${FPWPARSERFLAGS}` の形で呼ばれる
- `--workdir` オプションは `FPWParser.pm` が `@ARGV` をモジュールロード時に処理し、グローバル `$work_directory` をセット（パーサスクリプト側でのオプション解析は不要かつ有害）

---

## FreePWING Perl API の要点

### 基本オブジェクト

```perl
use FreePWING::FPWUtils::FPWParser;  # --workdir を処理する

my $fpwword2     = FreePWING::FPWUtils::Word2->new();
my $fpwheading   = FreePWING::FPWUtils::Heading->new();
my $fpwtext      = FreePWING::FPWUtils::Text->new();
my $fpwcopyright = FreePWING::FPWUtils::Copyright->new();
```

### エントリの書き込みパターン

```perl
$fpwtext->new_entry()    || die $fpwtext->error_message()    . "\n";
$fpwheading->new_entry() || die $fpwheading->error_message() . "\n";

my $hpos = $fpwheading->entry_position();
my $tpos = $fpwtext->entry_position();

$fpwheading->add_text($heading) || die ...;

$fpwtext->add_keyword_start() || die ...;
$fpwtext->add_text($heading)  || die ...;
$fpwtext->add_keyword_end()   || die ...;
$fpwtext->add_newline()       || die ...;

# ... 本文行 ...

$fpwword2->add_entry($heading, $hpos, 'head', $tpos, 'text') || die ...;
```

### 参照（クリッカブルリンク）の書き込み

```perl
$fpwtext->add_reference_start()        # 固定 2 バイト出力（引数なし）
$fpwtext->add_text("→ $target")       # 表示テキスト
$fpwtext->add_reference_end($tag_name) # 固定 8 バイト出力 + textref にタグ名を記録
```

```perl
$fpwtext->add_entry_tag($tag_name)     # texttag にこのエントリの位置を登録
```

**fpwlink** が `texttag`（タグ→位置マップ）と `textref`（参照→タグ名マップ）を突き合わせて、honmon バイナリ内の参照位置を実際のバイトオフセットに書き換える。前向き参照も後ろ向き参照も fpwlink が一括解決するため、ライトパス順序に依存しない。

### タグ名の制約（重要）

`FreePWING::Tag` の `add_entry()` でタグ名を検証している：

```perl
if ($tag_name !~ /^[0-9A-Za-z_\:\-]*$/) {
    $self->{'error_message'} = "invalid tag name: $tag_name";
    return 0;
}
```

**日本語文字・スペース・記号はタグ名に使えない。**

#### 解決策：数値 ID タグ

見出しテキストをそのままタグ名にすることはできないため、見出しごとに整数 ID を割り当てて `e{id}`（例: `e0`, `e42`, `e12345`）を使う。

```perl
# Phase 0: 全エントリ読み込み時に ID 割り当て
my %heading_to_id;
$heading_to_id{$heading} = scalar keys %heading_to_id
    unless exists $heading_to_id{$heading};

# Phase 1: 書き込み時
my $self_tag = "e" . $heading_to_id{$heading};
$fpwtext->add_entry_tag($self_tag) unless exists $registered_tags{$self_tag};

my $tgt_tag = "e" . $heading_to_id{$target};
$fpwtext->add_reference_end($tgt_tag);
```

---

## EUC-JP エンコーディングの制約

FreePWING は JIS X 0208（2 バイト EUC-JP）のみを受け付ける。

### → 矢印のバイト列

U+2192 RIGHT ARROW の EUC-JP 表現：

```perl
my $arrow = "\xa2\xaa";  # EUC-JP での →
```

### 変換の 2 段階処理（`02_gen_fp.py`）

1. **明示置換**（`SUBSTITUTIONS` テーブル）: EM DASH、NO-BREAK SPACE 等 EUC-JP 非対応文字を事前置換
2. **安全網**（`_strip_jis0212()`）: EUC-JP エンコード時に `0x8f` で始まる（＝JIS X 0212）文字を NFKD 経由で ASCII 化

---

## .fp ソースファイルのフォーマット

```
= 見出し行
[品詞]
  本文行1
  本文行2
  @LINK:リンクターゲット見出し
  (定義文)

= 次の見出し
...
```

- `= ` で始まる行が見出し（エントリ区切り）
- `[` で始まる行または空白で始まる行が本文
- `@LINK:TARGET` は glossary.fp 専用の参照マーカー（`fpw_parser_glossary.pl` が処理）

---

## glossary.fp の生成ロジック（`02_gen_fp.py`）

EN エントリと JA エントリの見出しが同一になるケースがある（例: "TUI" が EN/JA 両方に存在）。
`gen_glossary_fp()` では `combined` 辞書で同一見出しをマージし、`@LINK` リストを統合する。

- 自己参照（heading == link）は除去
- 重複リンクは除去
- 最終的なソートは `heading.lower()` による大文字小文字無視のアルファベット順

---

## セットアップ（初回のみ）

```bash
bash scripts/setup_freepwing.sh   # FreePWING 1.5 を local/ にビルド
bash scripts/setup_eb.sh          # EB Library 4.4.3 を local/ にビルド
```

`setup_freepwing.sh` では `--with-perllibdir=$LOCAL/lib/perl5` が**必須**（省略すると `/usr/local/lib64/perl5` への書き込みを試みて失敗する）。

---

## 作業ディレクトリ構成

```
input/             入力: JAPANESE.tbx
intermediate/      中間: terminology.json
build/             FreePWING 作業ディレクトリ（.fp ファイル + サブブックごとのサブディレクトリ）
dist/MS_TERMINOLOGY/  成果物
local/             FreePWING / EB Library のローカルインストール先
```
