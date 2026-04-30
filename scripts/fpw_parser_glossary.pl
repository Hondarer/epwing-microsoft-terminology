#!/usr/bin/perl
# Single-pass glossary parser with bidirectional reference links.
#
# Strategy:
#   Phase 0 (read): load all entries from the .fp source into memory,
#                   assign each unique heading a numeric ID (e.g. "e42").
#   Phase 1 (write): write entries via FreePWING API.
#     - add_entry_tag("e{id}") registers each entry as a link target in texttag.
#     - add_reference_end("e{id}") creates a reference in textref.
#   fpwlink resolves all tag references (including forward refs) after writing.
#
# Tag names use [0-9A-Za-z_:-] only (required by FreePWING::Tag),
# so numeric IDs prefixed with 'e' are used instead of raw heading text.
#
# Invoked by fpwmake via Makefile as:
#   perl -I<perllib> fpw_parser_glossary.pl -workdir work glossary.fp

use strict;

use FreePWING::FPWUtils::FPWParser;

# ===== Phase 0: 全エントリを読み込み、見出しに数値 ID を割り当てる =====

my @entries;         # [{heading => ..., body => [...]}, ...]
my %heading_to_id;  # heading (EUC-JP bytes) => integer id

{
    my $cur_heading = undef;
    my @cur_body    = ();

    while (defined(my $line = <>)) {
        chomp $line;
        if ($line =~ /^= (.+)$/) {
            if (defined $cur_heading) {
                push @entries, {heading => $cur_heading, body => [@cur_body]};
                unless (exists $heading_to_id{$cur_heading}) {
                    $heading_to_id{$cur_heading} = scalar keys %heading_to_id;
                }
            }
            $cur_heading = $1;
            @cur_body    = ();
        } elsif (defined $cur_heading) {
            if ($line =~ /^\s/ || $line =~ /^\[/) {
                (my $text = $line) =~ s/^\s+//;
                push @cur_body, $text if length($text) > 0;
            }
        }
    }
    if (defined $cur_heading) {
        push @entries, {heading => $cur_heading, body => [@cur_body]};
        unless (exists $heading_to_id{$cur_heading}) {
            $heading_to_id{$cur_heading} = scalar keys %heading_to_id;
        }
    }
}

warn scalar(@entries) . " entries loaded\n";

# ===== Phase 1: FreePWING API でエントリを書き込む =====

my $fpwword2     = FreePWING::FPWUtils::Word2->new();
my $fpwheading   = FreePWING::FPWUtils::Heading->new();
my $fpwtext      = FreePWING::FPWUtils::Text->new();
my $fpwcopyright = FreePWING::FPWUtils::Copyright->new();

$fpwword2->open()     || die $fpwword2->error_message()     . "\n";
$fpwheading->open()   || die $fpwheading->error_message()   . "\n";
$fpwtext->open()      || die $fpwtext->error_message()      . "\n";
$fpwcopyright->open() || die $fpwcopyright->error_message() . "\n";

# 著作権ページ
$fpwcopyright->new_entry() || die $fpwcopyright->error_message() . "\n";
for my $line (
    "Microsoft Terminology Collection",
    "",
    "Entry from the Microsoft Language Portal. (C) 2024 Microsoft Corporation. All rights reserved.",
    "https://www.microsoft.com/en-us/language/LicenseAgreement",
    "",
    "This dictionary is built from the Microsoft Terminology Collection,",
    "which is provided by Microsoft for use with localization and translation.",
    "",
    "Source: https://www.microsoft.com/en-us/language/Terminology",
    "",
    "---",
    "",
    "epwing-microsoft-terminology",
    "",
    "Copyright (c) 2026 Tetsuo Honda",
    "https://github.com/Hondarer/epwing-microsoft-terminology",
) {
    $fpwcopyright->add_text($line) || die $fpwcopyright->error_message() . "\n";
    $fpwcopyright->add_newline()   || die $fpwcopyright->error_message() . "\n";
}
$fpwcopyright->close() || die $fpwcopyright->error_message() . "\n";

# EUC-JP の → (U+2192) = 0xa2 0xaa
my $arrow = "\xa2\xaa";

my %registered_tags;  # 重複見出しの add_entry_tag 二重登録防止

foreach my $entry (@entries) {
    my $heading    = $entry->{heading};
    my @body_lines = @{$entry->{body}};

    $fpwtext->new_entry()    || die $fpwtext->error_message()    . "\n";
    $fpwheading->new_entry() || die $fpwheading->error_message() . "\n";

    my $hpos = $fpwheading->entry_position();
    my $tpos = $fpwtext->entry_position();

    $fpwheading->add_text($heading) || die $fpwheading->error_message() . "\n";

    $fpwtext->add_keyword_start() || die $fpwtext->error_message() . "\n";
    $fpwtext->add_text($heading)  || die $fpwtext->error_message() . "\n";
    $fpwtext->add_keyword_end()   || die $fpwtext->error_message() . "\n";
    $fpwtext->add_newline()       || die $fpwtext->error_message() . "\n";

    # この見出しをリンクターゲットとして登録（数値 ID タグを使用）
    my $self_tag = "e" . $heading_to_id{$heading};
    unless (exists $registered_tags{$self_tag}) {
        $fpwtext->add_entry_tag($self_tag)
            || warn "add_entry_tag failed: $self_tag\n";
        $registered_tags{$self_tag} = 1;
    }

    for my $line (@body_lines) {
        if ($line =~ /^\@LINK:(.+)$/) {
            my $target = $1;
            if (exists $heading_to_id{$target}) {
                # ターゲットの数値 ID タグで参照リンクを生成
                # fpwlink が texttag を参照してすべての前向き/後ろ向き参照を解決する
                my $tgt_tag = "e" . $heading_to_id{$target};
                $fpwtext->add_reference_start()      || die $fpwtext->error_message() . "\n";
                $fpwtext->add_text("$arrow $target") || die $fpwtext->error_message() . "\n";
                $fpwtext->add_reference_end($tgt_tag) || die $fpwtext->error_message() . "\n";
            } else {
                # ターゲットが存在しない場合はプレーンテキスト
                $fpwtext->add_text("$arrow $target") || die $fpwtext->error_message() . "\n";
            }
        } else {
            $fpwtext->add_text($line) || die $fpwtext->error_message() . "\n";
        }
        $fpwtext->add_newline() || die $fpwtext->error_message() . "\n";
    }

    $fpwword2->add_entry($heading, $hpos, 'head', $tpos, 'text')
        || die $fpwword2->error_message() . "\n";
}

$fpwword2->close()   || die $fpwword2->error_message()   . "\n";
$fpwheading->close() || die $fpwheading->error_message() . "\n";
$fpwtext->close()    || die $fpwtext->error_message()    . "\n";
