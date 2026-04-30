#!/usr/bin/perl
# FreePWING keyword dictionary parser.
# Reads .fp source file (EUC-JP) and writes EPWING intermediate data.
# Input format:
#   = HEADING_TEXT_WITH_POS_SUFFIX
#     BODY_LINE1
#     BODY_LINE2
#   ...
#   (empty line separates entries)
#
# Invoked by fpwutils.mk as:
#   perl -I<perllib> fpw_parser.pl -workdir work source.fp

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

my $heading    = undef;
my @body_lines = ();

sub flush_entry {
    return unless defined $heading && length($heading) > 0;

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
        $fpwtext->add_text($line) || die $fpwtext->error_message() . "\n";
        $fpwtext->add_newline()   || die $fpwtext->error_message() . "\n";
    }

    $fpwword2->add_entry($heading, $hpos, 'head', $tpos, 'text')
        || die $fpwword2->error_message() . "\n";

    $heading    = undef;
    @body_lines = ();
}

while (defined(my $line = <>)) {
    chomp $line;
    if ($line =~ /^= (.+)$/) {
        flush_entry();
        $heading    = $1;
        @body_lines = ();
    } elsif (defined $heading) {
        if ($line =~ /^\s/) {
            (my $text = $line) =~ s/^\s+//;
            push @body_lines, $text if length($text) > 0;
        }
    }
}
flush_entry();

$fpwword2->close()   || die $fpwword2->error_message()   . "\n";
$fpwheading->close() || die $fpwheading->error_message() . "\n";
$fpwtext->close()    || die $fpwtext->error_message()    . "\n";
