#!/usr/bin/perl
# Single-pass glossary parser with bidirectional reference links.
#
# Input format:
#   = DISPLAY_HEADING
#   @ID:ENTRY_TAG
#     BODY_LINE
#     @LINK:TARGET_TAG<TAB>LABEL
#
# ENTRY_TAG/TARGET_TAG use [0-9A-Za-z_:-] only so they can be passed
# directly to add_entry_tag()/add_reference_end().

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

my $heading     = undef;
my $tag         = undef;
my @body_lines  = ();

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

    $fpwtext->add_entry_tag($tag) || die $fpwtext->error_message() . "\n";

    for my $line (@body_lines) {
        $fpwtext->add_indent_level(2) || die $fpwtext->error_message() . "\n";

        if ($line =~ /^\@LINK:([^\t]+)\t(.+)$/) {
            my $target_tag = $1;
            my $label      = $2;
            $fpwtext->add_reference_start()        || die $fpwtext->error_message() . "\n";
            $fpwtext->add_text("$arrow $label")    || die $fpwtext->error_message() . "\n";
            $fpwtext->add_reference_end($target_tag) || die $fpwtext->error_message() . "\n";
        } else {
            $fpwtext->add_text($line) || die $fpwtext->error_message() . "\n";
        }
        $fpwtext->add_newline() || die $fpwtext->error_message() . "\n";
    }

    $fpwword2->add_entry($heading, $hpos, 'head', $tpos, 'text')
        || die $fpwword2->error_message() . "\n";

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
