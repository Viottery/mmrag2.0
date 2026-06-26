#!/usr/bin/env perl
use strict;
use warnings;
use utf8;
use open qw(:std :encoding(UTF-8));

my $root = '/tmp/final_ppt_reorg';

sub slurp {
    my ($path) = @_;
    local $/ = undef;
    open my $fh, '<:encoding(UTF-8)', $path or die "open $path: $!";
    my $s = <$fh>;
    close $fh;
    return $s;
}

sub write_file {
    my ($path, $s) = @_;
    open my $fh, '>:encoding(UTF-8)', $path or die "write $path: $!";
    print {$fh} $s;
    close $fh;
}

sub esc {
    my ($s) = @_;
    $s =~ s/&/&amp;/g;
    $s =~ s/</&lt;/g;
    $s =~ s/>/&gt;/g;
    return $s;
}

sub para {
    my ($text, $kind) = @_;
    $kind //= 'normal';
    my $rpr = '<a:rPr lang="zh-CN" altLang="en-US" dirty="0"/>';
    $rpr = '<a:rPr lang="zh-CN" altLang="en-US" b="1" dirty="0"/>' if $kind eq 'section';
    my $text_xml = esc($text);
    return qq{<a:p><a:r>$rpr<a:t>$text_xml</a:t></a:r><a:endParaRPr lang="zh-CN" altLang="en-US" dirty="0"/></a:p>};
}

sub txbody {
    my (@rows) = @_;
    my $s = '<p:txBody><a:bodyPr><a:normAutofit lnSpcReduction="10000"/></a:bodyPr><a:lstStyle/>';
    for my $row (@rows) {
        $s .= para($row->[0], $row->[1]);
    }
    $s .= '</p:txBody>';
    return $s;
}

sub replace_shape {
    my ($xml, $name, $body) = @_;
    my @parts = split /(?=<p:sp\b)/, $xml;
    my $done = 0;
    for my $p (@parts) {
        next unless $p =~ /<p:cNvPr[^>]*name="[^"]*\Q$name\E[^"]*"/s;
        next unless $p =~ /<p:txBody>.*?<\/p:txBody>/s;
        $p =~ s{<p:txBody>.*?</p:txBody>}{$body}s;
        $done = 1;
        last;
    }
    die "shape not found: $name\n" unless $done;
    return join('', @parts);
}

sub update_slide {
    my ($num, $title, $rows) = @_;
    my $path = "$root/ppt/slides/slide$num.xml";
    my $xml = slurp($path);
    $xml = replace_shape($xml, '内容占位符', txbody(@$rows));
    $xml = replace_shape($xml, '标题', txbody([$title, 'section']));
    write_file($path, $xml);
}

sub replace_text_tokens {
    my ($path, $tokens) = @_;
    my $xml = slurp($path);
    my @old = ($xml =~ m{<a:t>(.*?)</a:t>}gs);
    die "token mismatch $path old=" . scalar(@old) . " new=" . scalar(@$tokens) . "\n"
        unless scalar(@old) == scalar(@$tokens);
    my $i = 0;
    $xml =~ s{<a:t>(.*?)</a:t>}{"<a:t>" . esc($tokens->[$i++]) . "</a:t>"}gse;
    write_file($path, $xml);
}

update_slide(7, '路由实验结果', [
    ['筛选方法有效提高了数据集边界的可区分性', 'section'],
    ['从原始候选集到最终筛选集，Macro-F1 由 0.747 提升至 0.872', 'normal'],
    ['准确率由 0.748 提升至 0.892，说明样本标签更加稳定', 'normal'],
    ['闭集路由实验中，传统分类方法表现较好', 'section'],
    ['TF-IDF+SVM 的 Macro-F1 达到 0.872，明显高于多个 LLM 路由器', 'normal'],
    ['Kimi-K2.5、DeepSeek-V3.1、GLM-4-FlashX 的 Macro-F1 分别为 0.400、0.332、0.143', 'normal'],
]);

update_slide(8, '开放路由实验', [
    ['传统闭集分类方法难以适应开放候选场景', 'section'],
    ['TF-IDF+SVM 投影方案整体准确率仅 0.032，未见数据源准确率仅 0.007', 'normal'],
    ['我们进一步微调了数据源路由器', 'section'],
    ['以双编码器为基础，加入类别描述、示例问题、路由提示和困难负样本', 'normal'],
    ['未见数据源准确率由基础双编码器的 0.089 提升至 0.484', 'normal'],
    ['这说明本文数据可用于评估和改进开放场景下的数据源选择能力', 'section'],
]);

# Create a new slide10 from slide8 layout, then insert it before the thank-you slide.
my $slide8 = slurp("$root/ppt/slides/slide8.xml");
write_file("$root/ppt/slides/slide10.xml", $slide8);
write_file("$root/ppt/slides/_rels/slide10.xml.rels",
    qq{<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout2.xml"/></Relationships>});

update_slide(10, '端到端 RAG 评测', [
    ['检索质量会直接影响最终回答效果', 'section'],
    ['E5 向量检索的文档命中率达到 0.934，端到端组合表现最好', 'normal'],
    ['E5 向量检索与 Kimi-K2.5 组合的 Token-F1 为 0.372', 'normal'],
    ['传统 EM 和 F1 指标存在局限', 'section'],
    ['语义正确但表述不同的答案，可能被字符串匹配指标低估', 'normal'],
    ['因此引入 LLM-as-Judge 作为补充评价', 'section'],
    ['给定标注文档时，Kimi-K2.5 的裁判均分为 0.770，通过率达到 0.850', 'normal'],
]);

# Update slide numbers: new slide10 is presented as page 9; original thank-you slide becomes page 10.
my $slide10 = slurp("$root/ppt/slides/slide10.xml");
$slide10 =~ s{(<a:fld[^>]*type="slidenum"[^>]*>.*?<a:t>).*?(</a:t>)}{$1 . '9' . $2}gse;
write_file("$root/ppt/slides/slide10.xml", $slide10);

replace_text_tokens("$root/ppt/slides/slide9.xml", [
    '谢谢！',
    '面向异构文档环境的',
    'RAG',
    '路由评测研究',
    '匡亚明学院 徐川',
    '欢迎老师批评指正',
    '2026/5/26',
    '10',
]);

# Add slide10 to content types if absent.
my $ct = slurp("$root/[Content_Types].xml");
if ($ct !~ m{/ppt/slides/slide10\.xml}) {
    $ct =~ s{</Types>}{<Override PartName="/ppt/slides/slide10.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/></Types>}s;
    write_file("$root/[Content_Types].xml", $ct);
}

# Add a presentation relationship for slide10.
my $rels = slurp("$root/ppt/_rels/presentation.xml.rels");
if ($rels !~ m{Target="slides/slide10\.xml"}) {
    $rels =~ s{</Relationships>}{<Relationship Id="rId17" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide10.xml"/></Relationships>}s;
    write_file("$root/ppt/_rels/presentation.xml.rels", $rels);
}

# Insert slide10 before the thank-you slide in presentation order.
my $pres = slurp("$root/ppt/presentation.xml");
if ($pres !~ m{r:id="rId17"}) {
    $pres =~ s{(<p:sldId id="273" r:id="rId11"/>)}{<p:sldId id="276" r:id="rId17"/>$1}s;
    write_file("$root/ppt/presentation.xml", $pres);
}

# Keep document metadata slide count consistent when present.
my $app = slurp("$root/docProps/app.xml");
$app =~ s{<Slides>\d+</Slides>}{<Slides>10</Slides>}s;
write_file("$root/docProps/app.xml", $app);

print "Reorganized routing/open-routing/RAG slides.\n";
