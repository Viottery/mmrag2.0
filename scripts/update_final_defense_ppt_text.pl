#!/usr/bin/env perl
use strict;
use warnings;
use utf8;
use open qw(:std :encoding(UTF-8));

sub xml_escape {
    my ($s) = @_;
    $s =~ s/&/&amp;/g;
    $s =~ s/</&lt;/g;
    $s =~ s/>/&gt;/g;
    return $s;
}

sub paragraph_xml {
    my ($text, $kind) = @_;
    $kind //= 'normal';
    my $esc = xml_escape($text);
    my $ppr = '';
    my $rpr = '<a:rPr lang="zh-CN" altLang="en-US" dirty="0"/>';
    if ($kind eq 'section') {
        $rpr = '<a:rPr lang="zh-CN" altLang="en-US" b="1" dirty="0"/>';
    } elsif ($kind eq 'sub') {
        $ppr = '<a:pPr lvl="1"/>';
    } elsif ($kind eq 'small') {
        $rpr = '<a:rPr lang="zh-CN" altLang="en-US" sz="1200" dirty="0"/>';
    }
    return qq{<a:p>$ppr<a:r>$rpr<a:t>$esc</a:t></a:r><a:endParaRPr lang="zh-CN" altLang="en-US" dirty="0"/></a:p>};
}

sub txbody_xml {
    my (@rows) = @_;
    my $body = '<p:txBody><a:bodyPr><a:normAutofit lnSpcReduction="10000"/></a:bodyPr><a:lstStyle/>';
    for my $row (@rows) {
        my ($text, $kind) = @$row;
        $body .= paragraph_xml($text, $kind);
    }
    $body .= '</p:txBody>';
    return $body;
}

sub replace_shape_txbody {
    my ($xml, $name_regex, $new_txbody) = @_;
    my @parts = split /(?=<p:sp\b)/, $xml;
    my $changed = 0;
    for my $part (@parts) {
        next unless $part =~ /<p:cNvPr[^>]*name="[^"]*$name_regex[^"]*"/s;
        next unless $part =~ /<p:txBody>.*?<\/p:txBody>/s;
        $part =~ s{<p:txBody>.*?</p:txBody>}{$new_txbody}s;
        $changed = 1;
        last;
    }
    if (!$changed) {
        my @names = ($xml =~ /<p:cNvPr[^>]*name="([^"]*)"/gs);
        die "shape not found: $name_regex; names=[" . join(', ', @names) . "]\n";
    }
    return join('', @parts);
}

sub update_slide {
    my ($file, $title, $rows) = @_;
    local $/ = undef;
    open my $fh, '<:encoding(UTF-8)', $file or die "open $file failed: $!";
    my $xml = <$fh>;
    close $fh;

    $xml = replace_shape_txbody($xml, '内容占位符', txbody_xml(@$rows));
    $xml = replace_shape_txbody($xml, '标题', txbody_xml([$title, 'section']));

    open my $out, '>:encoding(UTF-8)', $file or die "write $file failed: $!";
    print {$out} $xml;
    close $out;
}

sub replace_all_tokens {
    my ($file, $new_tokens) = @_;
    local $/ = undef;
    open my $fh, '<:encoding(UTF-8)', $file or die "open $file failed: $!";
    my $xml = <$fh>;
    close $fh;

    my @old = ($xml =~ m{<a:t>(.*?)</a:t>}gs);
    die "token count mismatch in $file\n" if scalar(@old) != scalar(@$new_tokens);
    my $idx = 0;
    $xml =~ s{<a:t>(.*?)</a:t>}{"<a:t>" . xml_escape($new_tokens->[$idx++]) . "</a:t>"}gse;

    open my $out, '>:encoding(UTF-8)', $file or die "write $file failed: $!";
    print {$out} $xml;
    close $out;
}

my $base = '/tmp/final_ppt_edit/ppt/slides';

replace_all_tokens("$base/slide1.xml", [
    '一种多模态异构数据', 'RAG', '评测基准的设计与实现',
    '本科毕业论文答辩', '匡亚明学院 徐川', '指导老师：程龚',
    '2026/1/20', '1',
]);

update_slide("$base/slide2.xml", '研究背景与问题', [
    ['实际 RAG 系统往往需要接入多个知识来源', 'section'],
    ['问题可能依赖文本、表格、图表、文档图像或专业领域资料', 'normal'],
    ['系统首先需要判断应当在哪个数据源中查找信息', 'section'],
    ['如果数据源判断错误，后续检索和生成都会受到影响', 'normal'],
    ['只看最终答案，难以说明系统具体错在哪里', 'section'],
    ['本文关注异构场景下的数据集路由评测问题', 'normal'],
]);

update_slide("$base/slide3.xml", '同类工作与不足', [
    ['经典 RAG 研究主要关注检索和生成效果', 'section'],
    ['很多实验默认目标语料已经给定，较少单独评价路由环节', 'normal'],
    ['RAG 评测研究关注答案质量、忠实性和相关性', 'section'],
    ['单一总分难以区分错误来自路由、检索还是生成', 'normal'],
    ['已有路由研究开始讨论多数据源选择问题', 'section'],
    ['但面向异构数据的评测集和统一协议仍然不足', 'normal'],
    ['因此需要更系统的异构 RAG 路由评测基准', 'section'],
]);

update_slide("$base/slide4.xml", '研究目标与贡献', [
    ['目标', 'section'],
    ['构建可解释、可复现的异构 RAG 路由评测框架', 'normal'],
    ['贡献一', 'section'],
    ['明确不同数据源的内容范围和数据形式，提升标签可解释性', 'normal'],
    ['贡献二', 'section'],
    ['设计两阶段查询筛选，减少路由线索不足和上下文依赖问题', 'normal'],
    ['贡献三', 'section'],
    ['建立模块化与端到端评测，分析不同环节的错误来源', 'normal'],
]);

update_slide("$base/slide5.xml", '方法设计与评测框架', [
    ['数据组织', 'section'],
    ['评测环境覆盖开放域、科学与生医、法律、金融等领域', 'normal'],
    ['同时保留文本、表格、图表和文档图像等数据形式', 'normal'],
    ['查询筛选', 'section'],
    ['第一阶段筛除数据源指向不清的问题', 'normal'],
    ['第二阶段筛除离开原始材料后表述不完整的问题', 'normal'],
    ['评测设计', 'section'],
    ['分别评价路由、检索和生成，再分析整体问答效果', 'normal'],
]);

update_slide("$base/slide6.xml", '数据规模与开放路由', [
    ['数据构建结果', 'section'],
    ['第二阶段处理 448,974 条候选查询，形成 12,010 个查询簇', 'normal'],
    ['筛选后得到 9,435 条上下文独立的代表查询', 'normal'],
    ['论文实验从中抽样 1,611 条查询，覆盖 17 个数据来源', 'normal'],
    ['开放路由器训练', 'section'],
    ['以双编码器模型作为基础路由器', 'normal'],
    ['进一步加入类别描述、示例问题、路由提示和困难负样本', 'normal'],
    ['目标是在出现新数据源时提升模型的识别能力', 'normal'],
]);

update_slide("$base/slide7.xml", '核心实验结果', [
    ['两阶段筛选提高了路由标签的稳定性', 'section'],
    ['Macro-F1 从原始候选集的 0.747 提升至筛选后的 0.872', 'normal'],
    ['测试准确率从 0.748 提升至 0.892', 'normal'],
    ['混合场景显示出异构路由的难度', 'section'],
    ['跨领域设置下 Macro-F1 下降至 0.817', 'normal'],
    ['跨模态设置下 Macro-F1 下降至 0.846', 'normal'],
    ['结果说明：该任务不能简化为普通的数据集内分类', 'section'],
]);

update_slide("$base/slide8.xml", '开放路由与端到端分析', [
    ['开放路由：微调后的数据源路由器', 'section'],
    ['新数据源准确率由基础双编码器的 0.089 提升至 0.484', 'normal'],
    ['说明：加入类别描述和示例问题有助于识别新数据源', 'normal'],
    ['端到端 RAG', 'section'],
    ['最佳组合为 E5 向量检索与 Kimi-K2.5，Token-F1 为 0.372', 'normal'],
    ['给定标注文档后 Token-F1 = 0.431，说明证据获取仍是瓶颈', 'normal'],
    ['错误分析显示，模态混淆是主要的路由错误来源', 'normal'],
]);

replace_all_tokens("$base/slide9.xml", [
    '谢谢！',
    '面向异构文档环境的',
    'RAG',
    '路由评测研究',
    '匡亚明学院 徐川',
    '欢迎老师批评指正',
    '2026/1/20',
    '9',
]);

print "Updated final defense PPT with cleaned placeholders.\n";
