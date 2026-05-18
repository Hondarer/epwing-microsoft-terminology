#!/usr/bin/perl
# Glossary scan pass using the same .fp format as fpw_parser_glossary.pl.
# Writes entries with dummy references (tpos=0), records each entry's text
# position, and prints a tab-separated position map to STDOUT.
# Output format: "tag\ttpos\n"
#
# Invoked by 03_build_epwing.sh as:
#   perl -I<perllib> fpw_scanner_glossary.pl -workdir work.scan glossary.fp > positions.dat

use strict;

use FreePWING::FPWUtils::FPWParser;

my $fpwword2     = FreePWING::FPWUtils::Word2->new();
my $fpwheading   = FreePWING::FPWUtils::Heading->new();
my $fpwtext      = FreePWING::FPWUtils::Text->new();
my $fpwcopyright = FreePWING::FPWUtils::Copyright->new();

$fpwword2->open()     || die $fpwword2->error_message()     . "\n";
$fpwheading->open()   || die $fpwheading->error_message()   . "\n";
$fpwtext->open()      || die $fpwtext->error_message()      . "\n";
$fpwcopyright->open() || die $fpwcopyright->error_message() . "\n";

# 著作権ページ（ライトパスと同一内容・同一順序で書く）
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
    "Source: https://learn.microsoft.com/en-us/globalization/reference/microsoft-terminology",
    "Terminology Search: https://msit.powerbi.com/view?r=eyJrIjoiODJmYjU4Y2YtM2M0ZC00YzYxLWE1YTktNzFjYmYxNTAxNjQ0IiwidCI6IjcyZjk4OGJmLTg2ZjEtNDFhZi05MWFiLTJkN2NkMDExZGI0NyIsImMiOjV9",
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

my %pos_map;    # tag => tpos (integer)
my $heading    = undef;
my $tag        = undef;
my @body_lines = ();

# EUC-JP の → (U+2192) = 0xa2 0xaa
my $arrow = "\xa2\xaa";
my $syn_prefix = "\x5b\xc6\xb1\xb5\xc1\xb8\xec\x5d\x20";

sub add_synonym_line {
    my ($payload) = @_;
    my @parts = split(/\t/, $payload);

    if (@parts % 2 != 0) {
        die "invalid \@SYN payload: $payload\n";
    }

    $fpwtext->add_text($syn_prefix) || die $fpwtext->error_message() . "\n";

    while (@parts) {
        my $label = $parts[1];
        shift @parts;
        shift @parts;

        $fpwtext->add_reference_start()           || die $fpwtext->error_message() . "\n";
        $fpwtext->add_text($label)                || die $fpwtext->error_message() . "\n";
        $fpwtext->add_reference_end(0)            || die $fpwtext->error_message() . "\n";

        if (@parts) {
            $fpwtext->add_text(", ") || die $fpwtext->error_message() . "\n";
        }
    }
}

sub flush_entry {
    return unless defined $heading && length($heading) > 0;
    defined $tag && length($tag) > 0
        || die "missing \@ID for heading: $heading\n";

    $fpwtext->new_entry()    || die $fpwtext->error_message()    . "\n";
    $fpwheading->new_entry() || die $fpwheading->error_message() . "\n";

    my $hpos = $fpwheading->entry_position();
    my $tpos = $fpwtext->entry_position();

    $fpwheading->add_text($heading) || die $fpwheading->error_message() . "\n";

    $fpwtext->add_keyword_start() || die $fpwtext->error_message() . "\n";
    $fpwtext->add_text($heading)  || die $fpwtext->error_message() . "\n";
    $fpwtext->add_keyword_end()   || die $fpwtext->error_message() . "\n";
    $fpwtext->add_newline()       || die $fpwtext->error_message() . "\n";

    for my $line (@body_lines) {
        $fpwtext->add_indent_level(2) || die $fpwtext->error_message() . "\n";

        if ($line =~ /^\@SYN:\t(.*)$/) {
            add_synonym_line($1);
        } elsif ($line =~ /^\@LINK:([^\t]+)\t(.+)$/) {
            my $label = $2;
            # ダミー位置 0 で参照を書く（バイナリサイズはライトパスと同一）
            $fpwtext->add_reference_start()           || die $fpwtext->error_message() . "\n";
            $fpwtext->add_text("$arrow $label")       || die $fpwtext->error_message() . "\n";
            $fpwtext->add_reference_end(0)            || die $fpwtext->error_message() . "\n";
        } else {
            $fpwtext->add_text($line) || die $fpwtext->error_message() . "\n";
        }
        $fpwtext->add_newline() || die $fpwtext->error_message() . "\n";
    }

    $fpwword2->add_entry($heading, $hpos, 'head', $tpos, 'text')
        || die $fpwword2->error_message() . "\n";

    $pos_map{$tag} = $tpos;

    $heading    = undef;
    $tag        = undef;
    @body_lines = ();
}

while (defined(my $line = <>)) {
    chomp $line;
    if ($line =~ /^= (.+)$/) {
        flush_entry();
        $heading    = $1;
        $tag        = undef;
        @body_lines = ();
    } elsif (defined $heading) {
        if ($line =~ /^\@ID:(.+)$/) {
            $tag = $1;
        } elsif ($line =~ /^\s/) {
            (my $text = $line) =~ s/^\s+//;
            push @body_lines, $text if length($text) > 0;
        }
    }
}
flush_entry();

$fpwword2->close()   || die $fpwword2->error_message()   . "\n";
$fpwheading->close() || die $fpwheading->error_message() . "\n";
$fpwtext->close()    || die $fpwtext->error_message()    . "\n";

# タグとテキスト位置をタブ区切りで出力
for my $entry_tag (keys %pos_map) {
    print "$entry_tag\t$pos_map{$entry_tag}\n";
}
