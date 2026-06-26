#!/usr/bin/env perl
use strict;
use warnings;
use utf8;
use open qw(:std :encoding(UTF-8));

my $root = '/tmp/final_ppt_notes';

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

sub note_body {
    my (@paras) = @_;
    my $s = '<p:txBody><a:bodyPr/><a:lstStyle/>';
    for my $p (@paras) {
        $s .= '<a:p><a:r><a:rPr lang="zh-CN" altLang="en-US" dirty="0"/><a:t>'
            . esc($p)
            . '</a:t></a:r><a:endParaRPr lang="zh-CN" altLang="en-US" dirty="0"/></a:p>';
    }
    $s .= '</p:txBody>';
    return $s;
}

sub replace_notes_text {
    my ($notes_num, $slide_no, @paras) = @_;
    my $path = "$root/ppt/notesSlides/notesSlide$notes_num.xml";
    my $xml = slurp($path);
    my $body = note_body(@paras);

    my @parts = split /(?=<p:sp\b)/, $xml;
    my $done = 0;
    for my $part (@parts) {
        next unless $part =~ /<p:cNvPr[^>]*name="[^"]*备注占位符[^"]*"/s;
        $part =~ s{<p:txBody>.*?</p:txBody>}{$body}s;
        $done = 1;
        last;
    }
    die "notes placeholder not found in notesSlide$notes_num\n" unless $done;
    $xml = join('', @parts);
    $xml =~ s{(<a:fld[^>]*type="slidenum"[^>]*>.*?<a:t>).*?(</a:t>)}{$1 . $slide_no . $2}gse;
    write_file($path, $xml);
}

sub ensure_notes_slide {
    my ($notes_num, $slide_num, $slide_no) = @_;
    my $notes_path = "$root/ppt/notesSlides/notesSlide$notes_num.xml";
    if (!-e $notes_path) {
        my $tmpl = slurp("$root/ppt/notesSlides/notesSlide8.xml");
        write_file($notes_path, $tmpl);
    }
    write_file("$root/ppt/notesSlides/_rels/notesSlide$notes_num.xml.rels",
        qq{<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="../slides/slide$slide_num.xml"/><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesMaster" Target="../notesMasters/notesMaster1.xml"/></Relationships>});

    my $slide_rels = "$root/ppt/slides/_rels/slide$slide_num.xml.rels";
    my $rels = slurp($slide_rels);
    if ($rels !~ /notesSlide/) {
        $rels =~ s{</Relationships>}{<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide$notes_num.xml"/></Relationships>}s;
        write_file($slide_rels, $rels);
    }

    my $ct_path = "$root/[Content_Types].xml";
    my $ct = slurp($ct_path);
    if ($ct !~ m{/ppt/notesSlides/notesSlide$notes_num\.xml}) {
        $ct =~ s{</Types>}{<Override PartName="/ppt/notesSlides/notesSlide$notes_num.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/></Types>}s;
        write_file($ct_path, $ct);
    }
}

my @notes = (
    [1, 1,
        '各位老师好，我的论文题目是《一种多模态异构数据 RAG 评测基准的设计与实现》。本文关注的是实际 RAG 系统在多数据源、多数据形式环境下的评测问题。',
        '接下来我会从研究背景、相关工作不足、方法设计、路由实验、开放路由实验以及端到端 RAG 评测几个方面进行汇报。'
    ],
    [2, 2,
        '首先介绍研究背景。RAG 系统在真实应用中往往不会只面对一个固定语料库，而是需要同时接入多个知识来源。问题可能依赖普通文本，也可能依赖表格、图表、文档图像，或者法律、金融、生物医学等专业资料。',
        '因此，系统在检索和生成之前，需要先判断应当在哪个数据源中查找信息。这个判断如果出错，后续检索和生成都会受到影响。只看最终答案是否正确，往往很难说明系统具体错在了哪里。本文关注的就是异构场景下的数据集路由评测问题。'
    ],
    [3, 3,
        '现有工作可以大致分为三类。第一类是经典 RAG 研究，主要关注检索器和生成器本身的效果。第二类是 RAG 评测研究，关注答案质量、忠实性和相关性。第三类是路由相关研究，开始讨论多数据源或多模型选择问题。',
        '这些工作提供了重要基础，但仍有不足。很多实验默认目标语料已经给定，较少单独评价路由环节；单一端到端总分也难以区分错误来自路由、检索还是生成。同时，面向异构数据的统一评测集和实验协议仍然不足。因此，本文希望构建一个更系统的异构 RAG 路由评测基准。'
    ],
    [4, 4,
        '基于这个问题，本文的目标是构建一个可解释、可复现的异构 RAG 路由评测框架。这里的重点不是提出新的生成模型，而是提供一个能够分析系统行为的评测基础。',
        '主要贡献有三点。第一，明确不同数据源的内容范围和数据形式，使路由标签更容易解释。第二，设计两阶段查询筛选，减少路由线索不足和上下文依赖问题。第三，建立模块化与端到端评测，从路由、检索、生成几个环节分析错误来源。'
    ],
    [5, 5,
        '方法上，首先是数据组织。评测环境覆盖开放域、科学、法律、金融等领域，同时保留文本、表格、图表和文档图像等不同数据形式。这样可以模拟真实 RAG 系统可能面对的复杂输入环境。',
        '然后是查询筛选。第一阶段筛除数据源指向不清的问题，第二阶段筛除离开原始材料后表述不完整的问题。最后在评测设计上，本文分别评价路由、检索和生成，并进一步分析这些环节对整体问答效果的影响。'
    ],
    [6, 6,
        '在数据规模上，第二阶段一共处理了 448,974 条候选查询，形成 12,010 个查询簇。筛选后得到 9,435 条上下文独立的代表查询。论文实验从中抽样构造了 1,611 条均衡评测查询，覆盖 17 个数据来源。',
        '此外，本文还进行了开放路由器训练。基础模型采用双编码器结构，在此基础上加入类别描述、示例问题、路由提示和困难负样本，目标是在候选数据源发生变化、出现新数据源时，提高模型的识别能力。'
    ],
    [7, 7,
        '这一页是路由实验结果。第一组实验比较三个筛选阶段的路由结果，目的是验证本文的筛选方法是否确实让数据集边界更加清晰。结果显示，从原始候选集到最终筛选集，Macro-F1 从 0.747 提升到 0.872，准确率从 0.748 提升到 0.892，说明样本标签更加稳定。',
        '第二组是闭集路由实验。在固定标签空间中，传统分类方法表现较好，其中 TF-IDF+SVM 的 Macro-F1 达到 0.872，明显高于多个 LLM 路由器。Kimi-K2.5、DeepSeek-V3.1 和 GLM-4-FlashX 的 Macro-F1 分别为 0.400、0.332 和 0.143。这说明细粒度数据源选择并不能简单依赖通用大模型的语义判断。'
    ],
    [8, 8,
        '接下来是开放路由实验。闭集分类方法在固定标签空间中表现不错，但一旦测试时出现训练阶段未见的数据源，它就很难直接适应。例如 TF-IDF+SVM 投影方案在开放候选设置下整体准确率只有 0.032，未见数据源准确率只有 0.007，几乎无法完成任务。',
        '因此我们进一步微调了数据源路由器。模型以双编码器为基础，加入类别描述、示例问题、路由提示和困难负样本。结果显示，未见数据源准确率从基础双编码器的 0.089 提升到 0.484。这个实验说明，本文构建的数据不仅能用于评价闭集路由，也能支持开放场景下数据源选择能力的研究。'
    ],
    [10, 9,
        '这一页是端到端 RAG 评测。实验表明，检索质量会直接影响最终回答效果。E5 向量检索的文档命中率达到 0.934，与 Kimi-K2.5 组合时端到端 Token-F1 为 0.372，是实验中的最好组合之一。',
        '同时，传统 EM 和 F1 指标也有局限。很多开放式问答中，答案语义可能是正确的，但表述和标注答案不完全一致，这时字符串匹配指标会低估模型表现。因此本文引入 LLM-as-Judge 作为补充评价。给定标注文档时，Kimi-K2.5 的裁判均分达到 0.770，通过率达到 0.850，这比单纯 EM/F1 更能反映语义层面的回答质量。'
    ],
    [9, 10,
        '最后总结一下。本文围绕异构文档环境下的 RAG 路由评测问题，构建了包含多领域、多数据形式的评测环境，提出了两阶段查询筛选方法，并通过闭集路由、开放路由和端到端 RAG 实验分析了系统的关键瓶颈。',
        '总体来看，本文的价值在于把数据源路由从隐含步骤变成显式评测对象，为后续分析和改进异构 RAG 系统提供了更清晰的实验基础。我的汇报结束，感谢各位老师。'
    ],
);

ensure_notes_slide(9, 9, 10);
ensure_notes_slide(10, 10, 9);

for my $entry (@notes) {
    my ($notes_num, $slide_no, @paras) = @$entry;
    replace_notes_text($notes_num, $slide_no, @paras);
}

my $app_path = "$root/docProps/app.xml";
my $app = slurp($app_path);
$app =~ s{<Notes>\d+</Notes>}{<Notes>10</Notes>}s;
write_file($app_path, $app);

print "Updated speaker notes for all slides.\n";
