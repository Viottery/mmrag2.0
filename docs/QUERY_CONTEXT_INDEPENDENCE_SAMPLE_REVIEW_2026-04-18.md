# Query Context-Independence 抽样审查（2026-04-18）

## 1. 说明

这份文档基于当前正式第二阶段输出：

- 结果根目录：`/home/cxu/mmrag2/outputs/query_context_independent_filtering_formal_complete_current`
- 输入 manifest：`/home/cxu/mmrag2/outputs/query_routing_filtering_complete_current/indices/manifest.json`

抽样口径如下：

- 每个数据集从最终通过集 `selected_queries.jsonl` 中做均匀抽样，最多 `100` 条
- 每个数据集从未通过 judgment 中额外均匀抽样，最多 `12` 条
- 如果最终通过样本不足 `100` 条，则保留现有样本，并在节内注明空缺数量
- 边界说明使用当前对应 `query_routing_spec.yaml` 中的 `boundary.description`

## 2. 可视化

![Sample Review Summary](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENCE_SAMPLE_REVIEW_SUMMARY_2026-04-18.svg)

## 3. 总览

| 数据集 | 边界说明 | 最终通过 | 未通过 judgments | 本次通过抽样 | 本次失败抽样 | selected/cluster | top fail types |
|---|---|---:|---:|---:|---:|---:|---|
| barexam_qa | 用于 query routing 的美国 bar exam doctrinal legal reasoning 子集，要求 query 同时暴露法律语义与 bar-sty... | 140 | 417 | 100 | 12 | 0.292 | document_specific:93, specific_individuals_and_events:37, specific_event:30, specific_entity_reference:24, specific_scenario:20 |
| bioasq | 用于 query routing 的生物医学文献问答子集，要求 query 同时暴露生医实体/疾病语义与生医问答任务形态 | 931 | 28 | 100 | 12 | 0.981 | specific_entity:5, document_specific_reference:3, implicit_subject:2, specific_document_content:2, experiment_condition:2 |
| dochop_qa | 用于 query routing 的 science comparative-synthesis 剩余子集，要求 query 暴露科学语境下的比较、综合或机制解释需求，而... | 908 | 68 | 100 | 12 | 0.946 | document_reference:28, specific_topic:7, document_specific_content:5, specific_study_reference:4, specific_entity:3 |
| housing_qa | 用于 query routing 的美国住宅 landlord-tenant / eviction 法律子集，要求 query 同时暴露住房驱逐语义与法律程序/规则形态 | 112 | 0 | 100 | 0 | 1.000 | 无 |
| natural_questions | 用于 query routing 的开放域文本问答可分子集，要求 query 表现出开放域文本寻址倾向，且不体现更强的表格或垂域特征 | 971 | 350 | 100 | 12 | 0.971 | character_reference:43, deictic_reference:34, external_knowledge:25, event_reference:24, series_reference:20 |
| omnieval | 用于 query routing 的中文金融问答可分子集，要求 query 明确落在金融语境内；若 query 不体现更强的图/表证据需求，则可视为 omni 候选 | 396 | 455 | 100 | 12 | 0.529 | implicit_subject:153, specific_entity:75, document_reference:20, document_specific_reference:11, deictic_reference:11 |
| open_australian_legal_qa | 用于 query routing 的澳大利亚 case law + legislation 法律问答子集，要求 query 同时暴露澳大利亚法域语义与 case/legi... | 636 | 179 | 100 | 12 | 0.800 | case_reference:160, document_reference:9, legal_case_reference:2, document_local_reference:1, document_specific_reference:1 |
| scidqa | 用于 query routing 的 scientific paper rebuttal / clarification 可分子集，要求 query 明显表现出论文实验、... | 159 | 78 | 100 | 12 | 0.704 | table_reference:15, figure_reference:12, document_reference:7, document_specific_reference:5, implicit_subject:5 |
| scifact | 用于 query routing 的 scientific claim verification 可分子集，要求 query 明显表现出科学主张陈述，而不是问答式提问 | 114 | 9 | 100 | 9 | 0.942 | specific_medical_condition:1, scientific_relation:1, specific_process_and_entity:1, experiment_reference:1, specific_condition:1 |
| scirgen_geo | 用于 query routing 的 geoscience dataset-centric QA 子集，要求 query 同时暴露地球科学/观测数据语义与 dataset... | 996 | 24 | 100 | 12 | 0.996 | implicit_subject:5, document_specific:4, geographical_reference:4, document_local_reference:2, specific_location:1 |
| wikitablequestions | 用于 query routing 的开放域表格问答可分子集，要求 query 明显表现出结构化表格操作倾向；开放域槽位词只用于辅助收紧 | 793 | 332 | 100 | 12 | 0.807 | event_reference:58, implicit_subject:55, deictic_reference:40, specific_entity:22, document_specific:10 |
| chartqa | 用于 query routing 的 chart reasoning 子集；当前 spec 直接消费 export 阶段生成的 visual-proxy records，... | 844 | 1025 | 100 | 12 | 0.844 | deictic_reference:297, chart_reference:71, graph_reference:63, implicit_subject:55, chart_element_reference:43 |
| docvqa | 用于 query routing 的 document-centric OCR / form field extraction 子集；允许短 query，只要 query... | 767 | 1631 | 100 | 12 | 0.767 | implicit_subject:259, document_reference:180, document_specific:89, deictic_reference:83, specific_entity:75 |
| finragbench_v | 用于 query routing 的 finance report page/table/chart QA 子集；第二版补充了中英财报引用、排序比较、图表时序和更自然的数... | 117 | 605 | 100 | 12 | 0.201 | document_reference:153, document_specific:118, document_specific_reference:87, document_specific_data:42, specific_entity:19 |
| mrag_bench | 用于 query routing 的 general visual retrieval / recognition 子集，要求 query 本身已表现出图像识别、定位或命名意图 | 11 | 57 | 11 | 12 | 0.204 | anaphoric_reference:16, deictic_reference:13, image_reference:11, specific_entity:6, implicit_subject:4 |
| scigraphqa | 用于 query routing 的 scientific figure QA 子集；第二版补充了 takeaways / implications / signific... | 615 | 4319 | 100 | 12 | 0.615 | graph_reference:2279, figure_reference:1262, implicit_subject:212, deictic_reference:98, table_or_graph_reference:55 |
| spiqa | 用于 query routing 的 scientific paper figure/table QA 子集；第二版补充了更广的 scientific explanati... | 925 | 912 | 100 | 12 | 0.925 | dataset_reference:228, figure_reference:147, implicit_subject:89, metric_reference:68, image_reference:58 |

## 4. 分数据集抽样

## barexam_qa

- 源数据集名：`barexam_qa_qa_query_routing_v1`
- 边界说明：用于 query routing 的美国 bar exam doctrinal legal reasoning 子集，要求 query 同时暴露法律语义与 bar-style exam reasoning 形态
- 最终通过：`140`
- 未通过 judgments：`417`
- 聚类数：`480`
- `selected/cluster = 0.292`
- 失败类型 Top-5：`document_specific:93, specific_individuals_and_events:37, specific_event:30, specific_entity_reference:24, specific_scenario:20`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=data`  
   Query: Elda, the aged mother of Alice and Barry, both adults, wished to employ a live-in companion so that she might continue to live in her own home. Elda, however, had only enough income to pay one-half of the companion's $2,000 monthly salary. Learning of their mother's plight, Alice and Barry agreed with each other in a signed writing that on the last day of January and each succeeding month during their mother's lifetime, each would give Elda $500. Elda then hired the companion. Alice and Barry made the agreed payments in January, February, and March. In April, however, Barry refused to make any payment and notified Alice and Elda that he would make no further payments. For this question only, assume that there is a valid contract between Alice and Barry and that Elda has declined to sue Barry. Will Alice succeed in an action against Barry in which she asks the court to order Barry to continue to make his payments to Elda under the terms of the Alice-Barry contract? A. Yes, because Alice's remedy at law is inadequate. B. Yes, because Alice's burden of supporting her mother will be increased if Barry does not contribute his share. C. No, because a court will not grant specific performance of a promise to pay money. D. No, because Barry's breach of contract has caused no economic harm to Alice.  
   Note: The query is a legal question that references a hypothetical contract and the actions of Alice and Barry. It does not depend on specific details of the document, table, or figures mentioned in the prompt. The question is context-independ...
2. `type=none` `split=data`  
   Query: A threatening telephone call that purports to be from Defendant to Witness is most likely to be admitted against Defendant if A. the caller identified himself as Defendant. B. Witness had previously given damaging testimony against Defendant in another lawsuit. C. Witness had given his unlisted number only to Defendant and a few other persons. D. Witness believes that Defendant is capable of making such threats.  
   Note: The query is about the conditions under which a threatening telephone call from a defendant to a witness can be admitted against the defendant. The question is structured as a multiple-choice question and does not depend on any specific ...
3. `type=none` `split=data`  
   Query: Pike sued Day City Community Church for damages he suffered when Pike crashed his motorcycle in an attempt to avoid a cow that had escaped from its corral. The cow and corral belonged to a farm that had recently been left by will to the church. At trial, Pike seeks to ask Defendant's witness, Winters, whether she is a member of that church. The question is A. improper, because evidence of a witness's religious beliefs is not admissible to impeach credibility. B. improper, because it violates First Amendment and privacy rights. C. proper, for the purpose of ascertaining partiality or bias. D. proper, for the purpose of showing capacity to appreciate the nature and obligation of an oath.  
   Note: The query is context-independent as it does not rely on any specific document, table, or figure references. It is a legal question about the admissibility of evidence in a trial, which is a general legal concept and not dependent on the ...
4. `type=none` `split=data`  
   Query: Odum owned Brightacre (a tract of land) in fee simple. He conveyed it "to Pike, his heirs and assigns; but if Farley shall be living thirty years from the date of this deed, then to Farley, his heirs and assigns." The limitation "to Farley, his heirs and assigns" is A. valid, because Farley's interest is a reversion B. valid, because the interest will vest, if at all, within a life in being C. valid, because Farley's interest is vested subject to divestment D. invalid  
   Note: The query is context-independent as it presents a legal scenario with clear entities and conditions. The question does not depend on any specific document, table, or figure references. It is a standalone question that can be understood w...
5. `type=none` `split=data`  
   Query: Davis has a small trampoline in his backyard which, as he knows, is commonly used by neighbor children as well as his own. The trampoline is in good condition, is not defective in any way, and normally is surrounded by mats to prevent injury if a user should fall off. Prior to leaving with his family for the day, Davis leaned the trampoline up against the side of the house and placed the mats in the garage. While the Davis family was away, Philip, aged 11, a new boy in the neighborhood, wandered into Davis's yard and saw the trampoline. Philip had not previously been aware of its presence, but, having frequently used a trampoline before, he decided to set it up, and started to jump. He lost his balance on one jump and took a hard fall on the bare ground, suffering a serious injury that would have been prevented by the mats. An action has been brought against Davis on Philip's behalf to recover damages for the injuries Philip sustained from his fall. In this jurisdiction, the traditional common-law rules pertaining to contributory negligence have been replaced by a pure comparative negligence rule. In his action against Davis, will Philip prevail? A. No, if children likely to be attracted by the trampoline would normally realize the risk of using it without mats. B. No, if Philip failed to exercise reasonable care commensurate with his age, intelligence, and experience. C. No, because Philip entered Davis's yard and used the trampoline without Davis's permission. D. No, because Philip did not know about the trampoline before entering Davis's yard and thus was not "lured" onto the premises.  
   Note: The query is asking about the legal outcome of a case based on a scenario described. The question is context-independent as it does not rely on specific details from the document, such as the names of the parties involved, the exact natu...
6. `type=none` `split=data`  
   Query: By the terms of a written contract signed by both parties on January 15, M.B. Ram, Inc., agreed to sell a specific ICB personal computer to Marilyn Materboard for $3,000, and Materboard agreed to pick up and pay for the computer at Ram's store on February 1. Materboard unjustifiably repudiated on February 1. Without notifying Materboard, Ram subsequently sold at private sale the same specific computer to Byte, who paid the same price ($3,000) in cash. The ICB is a popular product. Ram can buy from the manufacturer more units than it can sell at retail. If Ram sues Materboard for breach of contract, Ram will probably recover A. nothing, because it received a price on resale equal to the contract price that Materboard had agreed to pay. B. nothing, because Ram failed to give Materboard proper notice of Ram's intention to resell. C. Ram's anticipated profit on the sale to Materboard plus incidental damages, if any, because Ram lost that sale. D. $3,000 (the contract price), because Materboard intentionally breached the contract by repudiation.  
   Note: The query is a legal scenario that requires understanding of contract law and the specific details provided in the scenario. It does not depend on any document-local references such as document numbers, tables, or specific entities like ...
7. `type=none` `split=data`  
   Query: A city passed an ordinance prohibiting all of its police officers and firefighters from "moonlighting" (working a second job). The ordinance was passed to ensure that all police officers and firefighters were readily available in case an emergency should arise and for overtime work when the situation warranted it. Other city employees, including members of the city council and the city manager, had no such restrictions placed on secondary employment. A police officer who wanted to moonlight as a dancer at a nightclub within city limits brought suit in federal court, alleging that the ordinance violated her constitutional rights. How should the court rule on the constitutionality of the ordinance? A. The ordinance is unconstitutional, because it restricts the officer's First Amendment rights to freedom of expression. B. The ordinance is unconstitutional, because the singling out of police officers and firefighters violates equal protection. C. The ordinance is constitutional, because the city has a significant interest that it seeks to regulate. D. The ordinance is constitutional, because there is a rational basis for the ordinance.  
   Note: The query is asking for a legal ruling on the constitutionality of a city ordinance. The query is context-independent as it does not rely on specific details from the document, but rather on the general principles of constitutional law. ...
8. `type=none` `split=data`  
   Query: Park brought an action against Dan for injuries received in an automobile accident, alleging negligence in that Dan was speeding and inattentive. Park calls White to testify that Dan had a reputation in the community of being a reckless driver and was known as "dare-devil Dan." White's testimony is A. admissible as habit evidence B. admissible because it tends to prove that Dan was negligent at the time of this collision C. inadmissible because Dan has not offered testimony of his own good character D. inadmissible to show negligence  
   Note: The query is about the admissibility of White's testimony in a legal context. The query mentions specific individuals (Park, Dan, White) and legal concepts (negligence, reputation, habit evidence), but it does not depend on any specific ...
9. `type=none` `split=data`  
   Query: Darlene was arrested on a murder charge. She was given Miranda warnings and refused to talk further with the police. At trial, she testified in her own defense. She recounted in some detail her whereabouts on the day of the ci ime and explained why she could not have committed the crime. On cross-examination and over defense objection, the prosecution emphasized the fact that she did not tell the police this story following her arrest. The prosecution thereby suggested that her testimony was false. Defendant was convicted. On appeal, she claims error in the prosecutor's cross-examination. Her conviction will most probably be A. affirmed, because defendant's silence at time of arrest is tantamount to a prior inconsistent statement, giving rise to an inference that the story was fabricated B. affirmed, because defendant's silence was not used as direct evidence but only for impeachment, a purpose consistent with legitimate cross-examination C. reversed, because post-arrest silence constituted defendant's exercise of her Miranda rights and use of that silence against her at trial violated due process D. reversed, because to require the defense to acquaint the prosecution with defendant's testimony prior to trial would constitute unconstitutional pre-trial discovery  
   Note: The query presents a legal scenario with multiple elements, including the defendant's actions, the trial process, and the appeal. The question asks for the most probable outcome of the appeal, which is a direct inquiry based on the infor...
10. `type=none` `split=data`  
   Query: There is high and persistent unemployment in the industrialized state of Green. Its legislature therefore enacted a statute requiring every business with annual sales in Green of over $1 million to purchase each year goods and/or services in Green equal in value to at least half of its sales in Green. Which of the following parties most clearly has standing to contest the constitutionality of this statute of Green in federal court? A. A business in another state that supplies from that other state 95 percent of the goods and services bought by a corporation that has annual sales in Green of $20 million B. A corporation selling $300,000 worth of goods in Green but presently purchasing only $10,000 in goods and services in Green C. The governor of an adjacent state on behalf of the state and its residents D. The owner of high-grade, secured bonds issued by a corporation with sales in Green of $10 million that currently purchases only $1 million in goods and services in Green  
   Note: 问题涉及宪法诉讼的当事人资格，虽然问题中提到了Green州的具体情况，但问题本身并不依赖于特定文档或上下文，而是关于法律原则和程序的问题，因此可以独立成立。
11. `type=none` `split=data`  
   Query: The State of Yuma provides by statute, ''No person may be awarded any state construction contract without agreeing to employ only citizens of the state and of the United States in performance of the contract.' In evaluating the constitutionality of this state statute under the supremacy clause, which of the following would be most directly relevant? A. The general unemployment rate in the nation B. The treaties and immigration laws of the United States C. The need of the state for this particular statute D. The number of aliens currently residing in Yuma  
   Note: The query is asking about the relevance of certain factors in evaluating the constitutionality of a state statute. The factors mentioned (general unemployment rate, treaties and immigration laws, state need, and number of aliens) are gen...
12. `type=none` `split=data`  
   Query: Public schools in the state of Green are financed, in large part, by revenue derived from real estate taxes imposed by each school district on the taxable real property located in that district. Public schools also receive other revenue from private gifts, federal grants, student fees, and local sales taxes. For many years, Green has distributed additional funds, which come from the state treasury, to local school districts in order to equalize the funds available on a per-student basis for each public school district. These additional funds are distributed on the basis of a state statutory formula that considers only the number of students in each public school district and the real estate tax revenue raised by that district. The formula does not consider other revenue received by a school district from different sources. The school boards of two school districts, together with parents and schoolchildren in those districts, bring suit in federal court to enjoin the state from allocating the additional funds from the state treasury to individual districts pursuant to this formula. They allege that the failure of the state, in allocating this additional money, to take into account a school district's sources of revenue other than revenue derived from taxes levied on real estate located there violates the equal protection clause of the Fourteenth Amendment. The complaint does not allege that the allocation of the additional state funds based on the current statutory formula has resulted in a failure to provide minimally adequate education to any child. Which of the following best describes the appropriate standard by which the court should review the constitutionality of the state statutory funding formula? A. Because classifications based on wealth are inherently suspect, the state must demonstrate that the statutory formula is necessary to vindicate a compelling state interest. B. Because the statutory funding formula burdens the fundamental right to education, the state must demonstrate that the formula is necessary to vindicate a compelling state interest. C. Because no fundamental right or suspect classification is implicated in this case, the plaintiffs must demonstrate that the funding allocation formula bears no rational relationship to any legitimate state interest. D. Because the funding formula inevitably leads to disparities among the school districts in their levels of total funding, the plaintiffs must only demonstrate that the funding formula is not substantially related to the furtherance of an important state interest.  
   Note: The query is asking for a legal standard to review the constitutionality of a state statutory funding formula. The question is specific and does not rely on any local references within the provided text. It is a standalone question that ...
13. `type=none` `split=data`  
   Query: Twenty percent of the residents of Green City are members of minority racial groups. These residents are evenly distributed among the many different residential areas of the city. The five city council members of Green City are elected from five single-member electoral districts that are nearly equally populated. No candidate has ever been elected to the city council who was a member of a minority racial group. A group of citizens who are members of minority racial groups file suit in federal district court seeking a declaratory judgment that the single-member districts in Green City are unconstitutional. They claim that the single-member districting system in that city diminishes the ability of voters who are members of minority racial groups to affect the outcome of city elections. They seek an order from the court forcing the city to adopt an at-large election system in which the five candidates with the greatest vote totals would be elected to the city council. No state or federal statutes are applicable to the resolution of this suit. Which of the following constitutional provisions provides the most obvious basis for plaintiffs' claim in this suit? A. The Thirteenth Amendment. B. The due process clause of the Fourteenth Amendment. C. The privileges and immunities clause of the Fourteenth Amendment. D. The Fifteenth Amendment.  
   Note: 问题询问的是哪个宪法条款为原告的诉讼主张提供了最明显的依据，这是一个独立的问题，不依赖于文档中的具体内容或上下文。
14. `type=none` `split=data`  
   Query: The bus in which Pat was riding was struck from the rear by a taxi. He sued Cab Company for a claimed neck injury. Cab Company claimed the impact was too slight to have caused the claimed injury and introduced testimony that all passengers had refused medical attention at the time of the accident. Pat called a doctor from City Hospital to testify that three persons (otherwise proved to have been on the bus) were admitted to the hospital for treatment of severe neck pain within a week after the accident. The trial judge should rule the doctor's testimony A. admissible, because a doctor is properly qualified as an expert in medical matters B. admissible if other testimony establishes causal connection between the other passengers' pain and the accident C. inadmissible, because the testimony to neck pain is hearsay, not within any exception D. inadmissible, because the testimony is not the best evidence of the other passengers' pain and the passengers are not shown to be unavailable  
   Note: The query is about the admissibility of a doctor's testimony in a legal trial. The query is context-independent as it does not rely on specific document references, local references, or deictic references. It presents a clear legal scena...
15. `type=none` `split=data`  
   Query: "Look-alike drugs" is the term used to describe nonprescription drugs that look like narcotic drugs and are sold on the streets as narcotic drugs. After extensive hearings, Congress concluded that the sale of look-alike drugs was widespread in this country and was creating severe health and law enforcement problems. To combat these problems, Congress enacted a comprehensive statute that regulates the manufacture, distribution, and sale of all nonprescription drugs in the United States. Which of the following sources of constitutional authority can most easily be used to justify the authority of Congress to enact this statute? A. The spending power. B. The commerce clause. C. The general welfare clause. D. The enforcement powers of the Fourteenth Amendment.  
   Note: The query is context-independent as it does not rely on specific document references. It asks about the constitutional authority for Congress to enact a statute, which is a general legal question that does not depend on the content of an...
16. `type=none` `split=data`  
   Query: Miller is tried for armed robbery of the First Bank of City. Miller testified on direct examination that he had never been in the First Bank of City. His counsel asks, "What, if anything, did you tell the police when you were arrested?" If his answer would be, "I told them I had never been in the bank," this answer would be A. admissible to prove Miller had never been in the bank B. admissible as a prior consistent statement C. inadmissible as hearsay not within any exception D. inadmissible, because it was a self-serving statement by a person with a substantial motive to fabricate  
   Note: The query is context-independent as it does not rely on any specific document, table, or figure. It is a legal question that can be understood without any additional context.
17. `type=none` `split=data`  
   Query: Oscar purchased a large bottle of No-Flake dandruff shampoo, manufactured by Shampoo Company. The box containing the bottle stated in part: "CAUTION--Use only 1 capful at most once a day. Greater use may cause severe damage to the scalp." Oscar read the writing on the box, removed the bottle, and threw the box away. Oscar's roommate, Paul, asked to use the No-Flake, and Oscar said, "Be careful not to use too much." Paul thereafter used No-Flake twice a day, applying two or three capfuls each time, notwithstanding the label statement that read: "Use no more than one capful per day. See box instructions." The more he used No-Flake, the more inflamed his scalp became, the more it itched, and the more he used. After three weeks of such use, Paul finally consulted a doctor who diagnosed his problem as a serious and irreversible case of dermatitis caused by excessive exposure to the active ingredients in No-Flake. These ingredients are uniquely effective at controlling dandruff, but there is no way to remove a remote risk to a small percentage of persons who may contract dermatitis as the result of applying for prolonged periods of time amounts of No-Flake substantially in excess of the directions. This jurisdiction adheres to the traditional common-law rules pertaining to contributory negligence and assumption of risk. Based upon the foregoing facts, if Paul sues Shampoo Company to recover damages for his dermatitis, his most promising theory of liability will be that the No-Flake shampoo A. had an unreasonably dangerous manufacturing defect. B. had an unreasonably dangerous design defect. C. was inherently dangerous. D. was inadequately labeled to warn of its dangers.  
   Note: The query is context-independent as it does not rely on any specific document, table, or figure references. It presents a legal scenario with clear elements and asks for the most promising theory of liability, which can be answered witho...
18. `type=none` `split=data`  
   Query: Paul and Daniel entered a contract in writing on November 1, the essential part of which read as follows: "Paul to supply Daniel with 200 personalized Christmas cards on or before December 15, 1970, bearing photograph of Daniel and his family, and Daniel to pay $100 thirty days thereafter. Photograph to be taken by Paul at Daniel's house. Cards guaranteed to be fully satisfactory and on time." Because Daniel suddenly became ill, Paul was unable to take the necessary photograph of Daniel and his family until the first week of December. The final week's delay was caused by Paul's not being notified promptly by Daniel of his recovery. Before taking the photograph of Daniel and his family, Paul advised Daniel that he was likely to be delayed a day or two beyond December 15 in making delivery because of the time required to process the photograph and cards. Daniel told Paul to take the photograph anyway. The cards were finally delivered by Paul to Daniel on December 17, Paul having diligently worked on them in the interim. Although the cards pleased the rest of the family, Daniel refused to accept them because, as he said squinting at one of the cards at arm's length without bothering to put on his reading glasses, "The photograph makes me look too old. Besides, the cards weren't delivered on time." Which of the following statements is most accurate? A. Payment by Daniel of the $100 was a condition precedent to Paul's duty of performance. B. The performances of Paul and Daniel under the contract were concurrently conditional. C. Payment by Daniel of the $100 was a condition subsequent to Paul's duty of performance. D. Performance by Paul under the contract was a condition precedent to Daniel's duty of payment of the $100.  
   Note: The query is asking for the most accurate statement based on the provided context. The question is independent of any specific document or local references, as it requires an understanding of contract law and the details of the scenario ...
19. `type=none` `split=data`  
   Query: Drew is charged with the murder of Pitt. The prosecutor introduced testimony of a police officer that Pitt told a priest. administering the last rites, 'I was stabbed by Drew. Since I am dying, tell him I forgive him." Thereafter, Drew's attorney offers the testimony of Wall that the day before. when Pitt believed he would live. he stated that he hid been stabbed by Jack. an old enemy. The testimony of Wall is A. admissible under an exception to the hearsay rule B. admissible to impeach the dead declarant C. inadmissible because it goes to the ultimate issue in the case D. inadmissible because irrelevant to any substantive issue in the case  
   Note: The query is a legal case scenario with specific individuals and events mentioned. The question asks about the admissibility of testimony under legal rules, which is a clear legal question. The query does not depend on any specific docum...
20. `type=none` `split=data`  
   Query: The Federal Computer Abuse Act establishes the Federal Computer Abuse Commission, authorizes the Commission to issue licenses for the possession of computers on terms that are consistent with the purposes of the act, and makes the unlicensed possession of a computer a crime. The provisions of the Federal Computer Abuse Act are inseverable. User applied to the Federal Computer Abuse Commission for a license to possess a computer. The Commission held, and User participated in, a trial-type proceeding on User's license application. In that proceeding it was demonstrated that User repeatedly and intentionally used computers to introduce secret destructive computer programs (computer viruses) into electronic data banks without the consent of their owners. As a result, the Commission denied User's application for a license. The license denial was based on a Commission rule authorized by the Computer Abuse Act that prohibited the issuance of computer licenses to persons who had engaged in such conduct. Nevertheless, User retained and continued to use his computer. He was subsequently convicted of the crime of unlicensed possession of a computer. On appeal, he challenges the constitutionality of the licensing provision of the Federal Computer Abuse Act. In this case, the reviewing court would probably hold that act to be A. constitutional, because the Constitution generally authorizes Congress to enact all laws that are necessary and proper to advance the general welfare, and Congress could reasonably believe that possession of computers by people like User constitutes a threat to the general welfare. B. constitutional, because Congress may use the authority vested in it by the commerce clause to regulate the possession of computers and the provisions of this act do not violate any prohibitory provision of the Constitution. C. unconstitutional, because Congress may not impose a criminal penalty on action that is improper only because it is inconsistent with an agency rule. D. unconstitutional, because the mere possession of a computer is a wholly local matter that is beyond the regulatory authority of Congress.  
   Note: The query is context-independent as it presents a clear legal scenario and asks for the probable constitutional interpretation of a licensing provision. The question does not rely on any specific document, table, or figure references, an...
21. `type=none` `split=data`  
   Query: Defendant was upset because he was going to have to close his liquor store due to competition from a discount store in a new shopping mall nearby. In desperation, he decided to set fire to his store to collect the insurance. While looking through the basement for flammable material, he lit a match to read the label on a can. The match burned his finger and, in a reflex action, he dropped the match. It fell into a barrel and ignited some paper. Defendant made no effort to put out the fire but instead left the building. The fire spread and the store was destroyed by fire. Defendant was eventually arrested and indicted for arson. Defendant is A. guilty, if he could have put out the fire before it spread and did not do so because he wanted the building destroyed. B. guilty, if he was negligent in starting the fire. C. not guilty, because even if he wanted to burn the building there was no concurrence between his mens rea and the act of starting the fire. D. not guilty, because his starting the fire was the result of a reflex action and not a voluntary act.  
   Note: The query presents a scenario with multiple options for guilt or innocence based on the defendant's actions. The question is context-independent as it does not rely on specific details from a document or local references. It is a multipl...
22. `type=none` `split=data`  
   Query: An act of Congress provides that "no federal court shall order the implementation of a public school desegregation plan that would require the transportation of any student to a school ocher than the school closest or next closest to his place of residence." Which of the following is the strongest argument for the constitutionality of the act? A. The Fourteenth Amendment authorizes Congress to define governmental conduct which violates the equal protection clause. B. Under Article III, Congress may restrict the jurisdiction of the federal courts. C. Transportation of students is subject to regulation by Congress because commerce is involved. D. Congress provides partial support for public education and is therefore entitled to establish conditions upon the expenditure of federal grants.  
   Note: The query is asking for the strongest argument for the constitutionality of a specific act of Congress. The question is independent of any specific document or context, as it focuses on the constitutionality of the act itself and the arg...
23. `type=none` `split=data`  
   Query: Which of the following is most likely to be found to be a strict liability offense? A. A city ordinance providing for a fine of not more than $200 for shoplifting B. A federal statute making it a felony to possess heroin C. A state statute making it a felony to fail to register a firearm D. A state statute making the sale of adulterated milk a misdemeanor  
   Note: The query asks about the classification of different legal offenses, which is a general legal topic. The question does not depend on any specific document, table, or figure, and can be understood independently of any context.
24. `type=none` `split=data`  
   Query: Park sued Officer Dinet for false arrest. Dinet's defense was that, based on a description he heard over the police radio, he reasonably believed Park was an armed robber. Police radio dispatcher Brigg, reading from a note, had broadcast the description of an armed robber on which Dinet claims to have relied. The defendant offers the following items of evidence: I. Dinet's testimony relating the description he heard. II. Brigg's testimony relating the description he read over the radio. III. The note containing the description Brigg testifies he read over the radio. Which of the following are admissible on the issue of what description Dinet heard? A. I and II only. B. I and III only. C. II and III only. D. I, II, and III.  
   Note: The query is about the admissibility of evidence in a legal context, which is a specific legal issue. The query does not depend on any document-local references and can be understood independently of the original document. It asks for a ...
25. `type=none` `split=data`  
   Query: In a federal court diversity action by Plant against Decord on an insurance claim, a question arose whether the court should apply a presumption that, where both husband and wife were killed in a common accident, the husband died last. Whether this presumption should be applied is to be determined according to A. traditional common law. B. federal statutory law. C. the law of the state whose substantive law is applied. D. the federal common law.  
   Note: The query is about determining the applicable law in a specific legal context. The question is clear and does not depend on any local references within a document. It is a general legal question that can be answered without reference to ...
26. `type=none` `split=data`  
   Query: A statute provides: A person commits the crime of rape if he has sexual intercourse with a female, not his wife, without her consent. Dunbar is charged with the rape of Sally. At trial, Sally testifies to facts sufficient for a jury to find that Dunbar had sexual intercourse with her, that she did not consent, and that the two were not married. Dunbar testifies in his own defense that he believed that Sally had consented to sexual intercourse and that she was his common-law wife. At the conclusion of the case, the court instructed the jury that in order to find Dunbar guilty of rape, it must find beyond a reasonable doubt that he had sexual intercourse with Sally without her consent. The court also instructed the jury that it should find the defendant not guilty if it found either that Sally was Dunbar's wife or that Dunbar reasonably believed that Sally had consented to the sexual intercourse, but that the burden of persuasion as to these issues was on the defendant. The jury found Dunbar guilty, and Dunbar appealed, contending that the court's instructions on the issues of whether Sally was his wife and whether he reasonably believed she had consented violated his constitutional rights. Dunbar's constitutional rights were A. violated by the instructions as to both issues. B. violated by the instruction as to whether Sally was his wife, but not violated by the instruction on belief as to consent. C. violated by the instruction on belief as to consent, but not violated by the instruction as to whether Sally was his wife. D. not violated by either part of the instructions.  
   Note: The query is a legal case summary followed by a multiple-choice question about constitutional rights. The question is independent of any specific document or context, as it presents a clear scenario and asks for a legal interpretation. T...
27. `type=none` `split=data`  
   Query: Cars driven by Pugh and Davidson collided, and Davidson was charged with driving while intoxicated in connection with the accident. She pleaded guilty and was merely fined, although under the statute the court could have sentenced her to two years in prison. Thereafter, Pugh, alleging that Davidson's intoxication had caused the collision, sued Davidson for damages. At trial, Pugh offers the properly authenticated record of Davidson's conviction. The record should be A. admitted as proof of Davidson's character B. admitted as proof of Davidson's intoxication C. excluded, because the conviction was not the result of a trial D. excluded, because it is hearsay not within any exception  
   Note: The query is about the admissibility of a record of Davidson's conviction in a trial context. The query is specific and does not depend on any document-local references. It is a legal question that can be answered independently of the or...
28. `type=none` `split=data`  
   Query: A jurisdiction has the following decisional law on questions of principal and accomplice liability: CASE A: Defendant, a hardware store owner, sold several customers an item known as a "SuperTrucker," which detects police radar and enables speeders to avoid detection. When one of the devices broke down and the speeder was arrested, he confessed that he often sped, secure in the knowledge that his "SuperTrucker" would warn him of police radar in the vicinity. Held: Defendant guilty as an accomplice to speeding. CASE B: Defendant told Arnold that Defendant had stored some stereo equipment in a self-storage locker. He gave Arnold a key and asked Arnold to pick up the equipment and deliver it to Defendant's house. Arnold complied, and removed the equipment from the locker, using the key. In fact, the equipment belonged to Defendant's neighbor, whose locker key Defendant had found in the driveway. Held: Defendant guilty as an accomplice to burglary. CASE C: Tooley, a city council member, accepted a bribe from Defendant in exchange for his vote on Defendant's application for a zoning variance. A statute prohibits the taking of bribes by public officials. Held: Defendant not guilty as an accomplice to Tooley's violation of the bribery statute. CASE D: Defendant, an innkeeper, sometimes let his rooms to prostitutes, whom he knew to be using the rooms to ply their trade. He charged the prostitutes the same price as other guests at his inn. Held: Defendant not guilty as an accomplice to prostitution.' Larson, a plastic surgeon, agreed to remove the fingerprints from the hands of "Fingers" Malloy, whom Larson knew to be a safecracker. Larson charged his usual hourly rate for the operation. Afterward, Malloy burglarized a bank safe and was convicted of burglary. Charged with burglary, Larson should be A. convicted on the authority of Case A. B. convicted on the authority of Case B. C. acquitted on the authority of Case C. D. acquitted on the authority of Case D.  
   Note: The query presents a legal scenario with multiple cases and asks for the appropriate legal ruling based on the given information. The question is context-independent as it does not rely on any specific document, table, or figure. It is a...
29. `type=none` `split=data`  
   Query: In which of the following situations is Defendant most likely to be guilty of common-law murder? A. Angered because his neighbor is having a noisy party, Defendant fires a rifle into the neighbor's house. The bullet strikes and kills a guest at the party. B. During an argument, Harry slaps Defendant. Angered, Defendant responds by shooting and killing Harry. C. Defendant drives his car through a red light and strikes and kills a pedestrian who is crossing the street. D. Using his fist, Defendant punches Walter in the face. As a result of the blow, Walter falls and hits his head on a concrete curb, suffers a concussion, and dies.  
   Note: The query presents multiple scenarios and asks about the likelihood of common-law murder. Each scenario is described in detail and does not rely on specific document-local references. The question is context-independent as it can be unde...
30. `type=none` `split=data`  
   Query: Kane, a member of the legislature of State, is prosecuted in federal court for a violation of the Federal Securities Act arising out of the activities of a state-owned corporation. Kane's defense includes a claim that the alleged wrongful acts were committed in the course of legislative business and are immune from scrutiny. Which of the following is the strongest constitutional argument supporting Kane? A. Because of doctrines of federalism, federal law generally cannot be applied to state legislators acting in the course of their official duties. B. State legislators enjoy the protection of the speech and debate clause of the United States Constitution. C. A federal court must follow state law respecting the scope of legislative immunity. D. To apply the Federal Securities Act to state legislators would violate the due process clause.  
   Note: The query presents a legal scenario and asks for the strongest constitutional argument supporting Kane. The question is specific and requires knowledge of constitutional law, but it does not depend on any document-local references. It is...
31. `type=none` `split=data`  
   Query: Green is cited for contempt of the House of Representatives after she refused to answer certain questions posed by a House Committee concerning her acts while serving as a United States Ambassador. A federal statute authorizes the Attorney General to prosecute contempts of Congress. Pursuant to this law, the House directs the Attorney General to begin criminal proceedings against Green. A federal grand jury indicts Green, but the Attorney General refuses to sign the indictment. Which of the following best describes the constitutionality of the Attorney General's action? A. Illegal, because the Attorney General must prosecute if the House of Representatives directs B. Illegal, because the Attorney General must prosecute those who violate federal law C. Legal, because ambassadors are immune from prosecution for acts committed in the course of their duties D. Legal, because the decision to prosecute is an exclusively executive act  
   Note: The query is context-independent as it refers to a specific legal scenario and asks about the constitutionality of the Attorney General's action. The question does not depend on any specific document, table, or figure, and it can be unde...
32. `type=none` `split=data`  
   Query: Defendant is on trial for robbing a bank in State A. She testified that she was in State B at the time of the robbery. Defendant calls her friend, Witness, to testify that two days before the robbery Defendant told him that she was going to spend the next three days in State B. Witness's testimony is A. admissible, because the statement falls within the present sense impression exception to the hearsay rule. B. admissible, because a statement of plans falls within the hearsay exception for then-existing state of mind. C. inadmissible, because it is offered to establish an alibi by Defendant's own statement. D. inadmissible, because it is hearsay not within any exception.  
   Note: The query is a legal case scenario with specific details about a trial, defendant, and witness. The question asks about the admissibility of Witness's testimony based on legal exceptions. The query is context-independent as it does not r...
33. `type=none` `split=data`  
   Query: Statutes in the jurisdiction define criminal assault as "an attempt to commit a criminal battery" and criminal battery as "causing an offensive touching." As Edward was walking down the street, a gust of wind blew his hat off. Edward reached out, trying to grab his hat, and narrowly missed striking Margaret in the face with his hand. Margaret, fearful of being struck by Edward, pushed Edward away. If charged with criminal assault, Edward should be found A. guilty, because he caused Margaret to be in apprehension of an offensive touching B. guilty, because he should have realized he might strike someone by reaching out C. not guilty, because he did not intend to hit Margaret D. not guilty, because he did not hit Margaret  
   Note: The query presents a scenario and asks about the legal implications based on the given definitions of criminal assault and battery. The question is independent of any specific document or context, as it relies on the definitions provided...
34. `type=none` `split=data`  
   Query: Assume for the purposes of these questions that you are counsel to the state legislative committee that is responsible for real estate laws in your state. The committee wants you to draft legislation to make all restrictions on land use imposed by deeds (now or hereafter recorded) unenforceable in the future so that public land-use planning through zoning will have exclusive control in matters of land use. Which of the following is LEAST likely to be a consideration in the drafting of such legislation? A. Compensation for property rights taken by public authority B. Impairment of contract C. Sovereign immunity D. Police power  
   Note: The query is asking about the least likely consideration in drafting legislation for unenforceable land use restrictions. The question is context-independent as it does not refer to any specific document, table, or figure. It is a genera...
35. `type=none` `split=data`  
   Query: Aris was the owner in fee simple of adjoining lots known as Lot 1 and Lot 2. He built a house in which he took up residence on Lot 1. Thereafter, he built a house on Lot 2, which he sold, house and lot, to Baker. Consistent with the contract of sale and purchase, the deed conveying Lot 2 from Aris to Baker contained the following clause: In the event Baker, his heirs or assigns, decide to sell the property hereby conveyed and obtain a purchaser ready, willing, and able to purchase Lot 2 and the improvements thereon on terms and conditions acceptable to Baker, said Lot 2 and improvements shall be offered to Aris, his heirs or assigns, on the same terms and conditions. Aris, his heirs or assigns, as the case may be, shall have ten days from said offer to accept said offer and thereby to exercise said option. Three years after delivery and recording of the deed and payment of the purchase price, Baker became ill and moved to a climate more compatible with his health. Baker's daughter orally offered to purchase the premises from Baker at its then fair market value. Baker declined his daughter's offer but instead deeded Lot 2 to his daughter as a gift. Immediately thereafter, Baker's daughter sold Lot 2 to Charles at the then fair market value of Lot 2. The sale was completed by the delivery of deed and payment of the purchase price. At no time did Baker or his daughter offer to sell Lot 2 to Aris. Aris learned of the conveyance to Baker's daughter and the sale by Baker's daughter to Charles one week after the conveyance of Lot 2 from Baker's daughter to Charles. Aris promptly brought an appropriate action against Charles to enforce rights created in him by the deed of Aris to Baker. Aris tendered the amount paid by Charles into the court for whatever disposition the court deemed proper. The common-law Rule Against Perpetuities is unmodified by statute. Which of the following will determine whether Aris will prevail? I. The parol evidence rule. II. The Statute of Frauds. III. The type of recording statute of the jurisdiction in question. IV. The Rule Against Perpetuities. A. I only. B. IV only. C. I and IV only. D. II and III only.  
   Note: The query is asking about the legal principles that will determine whether Aris will prevail in his action against Charles. The question is specific and does not rely on any context-bound references such as document numbers, tables, or s...
36. `type=none` `split=data`  
   Query: The National Ecological Balance Act prohibits the destruction or removal of any wild animals located on lands owned by the United States without express permission from the Federal Bureau of Land Management. Violators are subject to fines of up to $1,000 per offense. After substantial property damage was inflicted on residents of the state of Arkota by hungry coyotes, the state legislature passed the Coyote Bounty Bill, which offers $25 for each coyote killed or captured within the state. The Kota National Forest, owned by the federal government, is located entirely within the state of Arkota. Many coyotes live in the Kota National Forest. Without seeking permission from the Bureau of Land Management, Hunter shot several coyotes in the Kota National Forest and collected the bounty from the state of Arkota. As a result, he was subsequently tried in federal district court, convicted, and fined $1,000 for violating the National Ecological Balance Act. Hunter appealed his conviction to the United States Court of Appeals. On appeal, the Court of Appeals should hold the National Ecological Balance Act, as applied to Hunter, to be A. constitutional, because the property clause of Article IV, Section 3, of the Constitution authorizes such federal statutory controls and sanctions. B. constitutional, because Article I, Section 8, of the Constitution authorizes Congress to enact all laws necessary and proper to advance the general welfare. C. unconstitutional, because Congress may not use its delegated powers to override the Tenth Amendment right of the state of Arkota to legislate in areas of traditional state governmental functions, such as the protection of the property of its residents. D. unconstitutional, because Congress violates the full faith and credit clause of Article IV when it punishes conduct that has been authorized by state action.  
   Note: The query presents a legal scenario and asks for the constitutional interpretation of a law. The question is clear and does not rely on specific document-local references. It is a context-independent question as it can be understood and ...
37. `type=none` `split=data`  
   Query: Read the summaries of the decisions in the four cases (A- D) below. Then decide which is most applicable as a precedent to each of the cases in the questions that follow, and indicate each choice by marking the corresponding space on the answer sheet. Policeman undertook to arrest Fan for throwing a pop bottle, and hitting a baseball umpire. Fan was innocent and indignantly objected to being arrested. Since Policeman had no warrant, the arrest was illegal. Fan, forcibly resisting Policeman, finally succeeded in seizing Policeman's revolver and shot him dead. A. Defendant hit a fellow worker on the head with an iron crowbar, crushing his skull. Although Defendant testified he did not intend to kill, his conviction of murder was affirmed. B. Defendant and Doaks held up a bank and tried to escape in their car. Shots from pursuing police disabled the car, and Defendant was captured. Doaks fled on foot, commandeered a passing car, and at gun point forced the driver to drive off. A chase extending over 20 miles followed. In an exchange of shots, a policeman was killed and Doaks escaped. Defendant's conviction of murder was affirmed. C. Smythe owed Defendant $500. Impatient at Smythe's failure to pay, Defendant went to Smythe's home. He demanded payment, brandished a revolver. and threatened to shoot Smythe if he did not pay up. All this occurred in the presence of Smythe's aged aunt, who, as a result of the excitement, died of heart failure on the spot. Defendant's conviction of manslaughter was affirmed. D. Defendant saw his wife and Ares go into the woods under circumstances that made him suspect adultery. While following them after they came out of the woods, Defendant was told by Brent that Brent had seen them commit adultery the day before. Defendant got a rifle and shot Ares dead. Defendant's conviction of murder was reversed as the evidence showed guilt only of manslaughter.  
   Note: The query is asking for a decision to be made based on the summaries provided, which are context-independent. The question itself does not rely on any document-local references and can be understood without the original document.
38. `type=none` `split=data`  
   Query: A statute authorizes a specified federal administrative agency to issue rules governing the distribution of federal grant funds for scientific research. The statute provides that, in issuing those rules, the agency must follow procedures and substantive standards contained in the statute. In a severable provision, the statute also provides that otherwise valid rules issued by the agency under authority delegated to it by this statute may be set aside by a majority vote of a designated standing joint committee of Congress. The provision of this statute relating to the power of the designated standing joint committee of Congress is A. constitutional because it is a necessary and proper means of ensuring that the rules issued by this agency are actually consistent with the will of Congress B. constitutional because discretionary money grants authorized by statute are privileges, not rights, and, therefore, Congress has greater freedom to intervene in their administration than it has to intervene in the administration of regulatory laws C. unconstitutional because it denies equal protection of the laws to members of , Congress who are not appointed to the joint legislative committee authorized to set aside rules of this agency D. unconstitutional because it authorizes a congressional change of legal rights and obligations by means other than those specified in the Constitution for the enactment of laws  
   Note: The query presents a legal scenario with multiple options for constitutional interpretation. The question is clear and does not rely on specific document references, making it context-independent. The query requires understanding of lega...
39. `type=none` `split=data`  
   Query: Penkov suffered a severe loss when his manufacturing plant, located in a shallow ravine, was flooded during a sustained rainfall. The flooding occurred because City had failed to maintain its storm drain, which was located on City land above Penkov's premises, and because Railroad had failed to maintain its storm drain, which was located on Railroad land below Penkov's premises. The flooding would not have occurred if either one of the two storm drains had been maintained properly. Penkov sued Railroad to recover compensation for his loss. The evidence in the case established that the failures of the two drains were caused by the respective negligence of City and Railroad. There is no special rule insulating City from liability. In his action against Railroad, Penkov should recover A. nothing, because he should have joined City, without whose negligence he would have suffered no loss. B. nothing, unless he introduces evidence that enables the court reasonably to apportion responsibility between City and Railroad. C. one-half his loss, in the absence of evidence that enables the court to allocate responsibility fairly between City and Railroad. D. all of his loss, because but for Railroad's negligence none of the flooding would have occurred.  
   Note: The query is context-independent as it does not rely on any specific document references or local context. It asks about the potential recovery of Penkov in his lawsuit against Railroad, which is a clear question based on the provided in...
40. `type=none` `split=data`  
   Query: Seller and Buyer execute an agreement for the sale of real property on September 1, 1971. The jurisdiction in which the property is located recognizes the principle of equitable conversion and has no statute pertinent to this problem. Assume for this question only that Buyer dies before closing, there being no breach of the agreement by either party. Which of the following is appropriate in most jurisdictions? A. Buyer's heir may specifically enforce the agreement. B. Seller has the right to return the down payment and cancel the contract. C. Death terminates the agreement. D. Any title acquired would be unmarketable by reason of Buyer's death.  
   Note: The query is context-independent as it presents a legal scenario with specific conditions and asks for the most appropriate action in most jurisdictions. The question does not depend on any specific document, table, or figure, nor does i...
41. `type=none` `split=data`  
   Query: An issue in Parker's action against Daves for causing Parker's back injury was whether Parker's condition had resulted principally from a similar occurrence five years before, with which Daves had no connection. Parker called Watts, his treating physician, who offered to testify that when she saw Parker after the latest occurrence, Parker told her that before the accident he had been working full time, without pain or limitation of motion, in a job that involved lifting heavy boxes. Watts's testimony should be A. admitted, because it is a statement of Parker's then existing physical condition. B. admitted, because it is a statement made for purposes of medical diagnosis or treatment. C. excluded, because it is hearsay, not within any exception. D. excluded, because Parker is available as a witness.  
   Note: The query is about the admissibility of a physician's testimony in a legal context. The query is specific and does not depend on any document-local references. It is a question about legal principles and medical testimony, which are inde...
42. `type=none` `split=data`  
   Query: Plaintiff sued Defendant for injuries suffered in a car accident allegedly caused by brakes that had been negligently repaired by Defendant. At a settlement conference, Plaintiff exhibited the brake shoe that caused the accident and pointed out the alleged defect to an expert, whom Defendant had brought to the conference. No settlement was reached. At trial, the brake shoe having disappeared, Plaintiff seeks to testify concerning the condition of the shoe. Plaintiff's testimony is A. admissible, because Defendant's expert had been able to examine the shoe carefully. B. admissible, because Plaintiff had personal knowledge of the shoe's condition. C. inadmissible, because the brake shoe was produced and examined as a part of settlement negotiations. D. inadmissible, unless Plaintiff establishes that the disappearance was not his fault.  
   Note: The query is a legal case scenario with specific details about a car accident and a trial. The question asks about the admissibility of Plaintiff's testimony, which is a legal matter. The query does not depend on any specific document, t...
43. `type=none` `split=data`  
   Query: In which of the following situations would Defendant's mistake most likely constitute a defense to the crime charged? A. A local ordinance forbids the sale of alcoholic beverages to persons under 18 years of age. Relying on false identification, Defendant sells champagne to a 16-year-old high school student. Defendant is charged with illegal sale of alcoholic beverages. B. Mistaking Defendant for a narcotics suspect, an undercover police officer attempts to arrest him. Defendant, unaware that the person who has grabbed him is an officer, hits him and knocks him unconscious. Defendant is charged with assault. C. Defendant, aged 23, has sexual intercourse with a 15-year-old prostitute who tells Defendant that she is 18. Defendant is charged with the felony of statutory rape under a statute that makes sexual relations with a child under 16 a felony. D. Relying on erroneous advice from his attorney that, if his wife has abandoned him for more than a year, he is free to marry, Defendant remarries and is subsequently charged with bigamy.  
   Note: 问题询问的是在哪些情况下被告人的错误最有可能构成对所指控犯罪的辩护，问题本身独立成立，不依赖于原始文档中的具体情境或细节。
44. `type=none` `split=data`  
   Query: The Federal Family Film Enhancement Act assesses an excise tax of 10% on the price of admission to public movie theaters when they show films that contain actual or simulated scenes of human sexual intercourse. Which of the following is the strongest argument against the constitutionality of this federal act? A. The act imposes a prior restraint on the freedom of speech protected by the First Amendment. B. The act is not rationally related to any legitimate national interest. C. The act violates the equal protection concepts embodied in the due process clause of the Fifth Amendment because it imposes a tax on the price of admission to view certain films and not on the price of admission to view comparable live performances. D. The act imposes a tax solely on the basis of the content of speech without adequate justification and, therefore, it is prohibited by the freedom of speech clause of the First Amendment.  
   Note: The query is asking for an argument against the constitutionality of a specific federal act. The question is independent of any specific document, as it is a general legal question. The options provided are potential arguments, and the q...
45. `type=none` `split=data`  
   Query: A jurisdiction has the following decisional law on questions of principal and accomplice liability: CASE A: Defendant, a hardware store owner, sold several customers an item known as a "SuperTrucker," which detects police radar and enables speeders to avoid detection. When one of the devices broke down and the speeder was arrested, he confessed that he often sped, secure in the knowledge that his "SuperTrucker" would warn him of police radar in the vicinity. Held: Defendant guilty as an accomplice to speeding. CASE B: Defendant told Arnold that Defendant had stored some stereo equipment in a self-storage locker. He gave Arnold a key and asked Arnold to pick up the equipment and deliver it to Defendant's house. Arnold complied, and removed the equipment from the locker, using the key. In fact, the equipment belonged to Defendant's neighbor, whose locker key Defendant had found in the driveway. Held: Defendant guilty as an accomplice to burglary. CASE C: Tooley, a city council member, accepted a bribe from Defendant in exchange for his vote on Defendant's application for a zoning variance. A statute prohibits the taking of bribes by public officials. Held: Defendant not guilty as an accomplice to Tooley's violation of the bribery statute. CASE D: Defendant, an innkeeper, sometimes let his rooms to prostitutes, whom he knew to be using the rooms to ply their trade. He charged the prostitutes the same price as other guests at his inn. Held: Defendant not guilty as an accomplice to prostitution. In this jurisdiction, conviction for statutory rape requires proof of the defendant's knowledge that the victim is underage. Howard, who knew that Sarah was underage, encouraged George, who was unaware of Sarah's age, to have sex with Sarah. Howard has been charged as an accomplice to statutory rape. He should be A. convicted on the authority of Case A. B. convicted on the authority of Case B. C. acquitted on the authority of Case C. D. acquitted on the authority of Case D.  
   Note: The query presents a legal scenario with multiple cases and asks for the appropriate conviction based on the jurisdiction's decisional law. The question is context-independent as it does not rely on any specific document, table, or figur...
46. `type=none` `split=data`  
   Query: Which of the following is LEAST likely to be the underlying felony in a prosecution for felony murder? A. Arson. B. Manslaughter. C. Attempted rape. D. Burglary.  
   Note: The query is about identifying the least likely underlying felony in a prosecution for felony murder. The question is independent of any specific document or context, as it is a legal question that can be answered without reference to an...
47. `type=none` `split=data`  
   Query: Questions 35-36 are based on the four case summaries below. For each question, select the case that would be most applicable as a precedent. Jones, angry at a neighbor with whom he had quar. reled, for revenge surreptitiously removed a piece of stone statuary from the neighbor's garden and concealed it in his garage. He intended to return it a day or two later, after giving the neighbor a chance to feel bad over its being stolen. Suspecting who was guilty, the neighbor had Jones arrested and charged with larceny. A. Commonwealth v. Mason. Two sisters see a wealthy neighbor's pedigreed dog on the street. They take the dog home, intending to conceal it until the owner offers a reward. Held, guilty of larceny. B. Saferite v. State. Two young men saw a motor car on the street with the keys in the ignition lock. They drove the car to a neighboring town with the intention, they said, of visiting the wife of one of them. The car was wrecked on their way back. Conviction for larceny reversed. C. People v. Noblett. Defendant, a tenant of a city apartment, advertised it for sublease. Will agreed to sublease for three months, and on March 12 paid Defendant $550, the total agreed rental. Will was to receive possession on March 20, but possession was never given him. Held, not guilty of common law larceny. D. King v. Pear. From a stablekeeper, Defendant hired a horse to go to Sutton and back, saying he would be back at 8 p.m. He did not return. Invest. gation showed that Defendant had given a false address, and that he had sold the horse the same day. Conviction of larceny affirmed.  
   Note: The query is asking for a precedent case based on a given scenario. The question itself is context-independent as it does not rely on any specific document, table, or figure. It is asking for a legal precedent, which is a general concept...
48. `type=none` `split=data`  
   Query: A statute of the state of Texona prohibits any retailer of books, magazines, pictures, or posters from "publicly displaying or selling to any person any material that may be harmful to minors because of the violent or sexually explicit nature of its pictorial content." Violation of this statute is a misdemeanor. Corner Store displays publicly and sells magazines containing violent and sexually explicit pictures. The owner of this store is prosecuted under the above statute for these actions. In defending against this prosecution in a Texona trial court, the argument that would be the best defense for Corner Store is that the statute violates the A. First Amendment as it is incorporated into the Fourteenth Amendment, because the statute is excessively vague and overbroad. B. First Amendment as it is incorporated into the Fourteenth Amendment, because a state may not prohibit the sale of violent or sexually explicit material in the absence of proof that the material is utterly without any redeeming value in the marketplace of ideas. C. equal protection of the laws clause, because the statute irrationally treats violent and sexually explicit material that is pictorial differently from such material that is composed wholly of printed words. D. equal protection of the laws clause, because the statute irrationally distinguishes between violent and sexually explicit pictorial material that may harm minors and such material that may harm only adults.  
   Note: The query is asking for the best defense argument for Corner Store in a legal context. The question is specific and requires knowledge of legal principles, but it does not depend on any local references within a specific document. It is ...
49. `type=none` `split=data`  
   Query: Which of the following items of evidence is LEAST likely to be admitted without a supporting witness? A. In a libel action, a copy of a newspaper purporting to be published by Defendant Newspaper Publishing Company. B. In a case involving contaminated food, a can label purporting to identify the canner as Defendant Company. C. In a defamation case, a document purporting to be a memorandum from the Defendant Company president to "All Personnel," printed on Defendant's letterhead. D. In a case involving injury to a pedestrian, a pamphlet on stopping distances issued by the State Highway Department.  
   Note: The query is asking about the admissibility of different types of evidence in legal cases. The question is independent of any specific document or context, as it is a general legal inquiry.
50. `type=none` `split=data`  
   Query: Re-direct examination of a witness must be permitted in which of the following circumstances? A. To reply to any matter raised in crossexamination B. only to reply to significant new matter raised in cross-examination C. Only to reiterate the essential elements of the case D. Only to supply significant information inadvertently omitted on direct examination  
   Note: The query is about the circumstances under which a witness can be re-examined. The options provided are clear and do not depend on any specific document or context. The question is context-independent as it can be understood and answered...
51. `type=none` `split=data`  
   Query: Peterson sued Dylan for libel. After Peterson testified that Dylan wrote to Peterson's employer that Peterson was a thief, Dylan offers evidence that Peterson once stole money from a former employer. The evidence of Peterson's prior theft is A. admissible, as substantive evidence to prove that Peterson is a thief. B. admissible, but only to impeach Peterson's credibility. C. inadmissible, because character may not be shown by specific instances of conduct. D. inadmissible, because such evidence is more unfairly prejudicial than probative.  
   Note: The query is about the admissibility of evidence in a legal context. The question is clear and does not depend on any specific document, table, or figure. It is a general legal question that can be answered without reference to any parti...
52. `type=none` `split=data`  
   Query: Plaza Hotel sued Plaza House Hotel for infringement of its trade name. To establish a likelihood of name confusion, Plaintiff Plaza Hotel offers a series of memoranda which it had asked its employees to prepare at the end of each day listing instances during the day in which telephone callers, cab drivers, customers, and others had confused the two names. The memoranda should be A. excluded, because they are more unfairly prejudicial and confusing than probative. B. excluded, because they are hearsay not within any exception. C. admitted, because they are records of regularly conducted business activity. D. admitted, because they are past recollection recorded.  
   Note: The query is about the admissibility of memoranda in a legal case, which is a specific legal context. The query does not depend on any document-local references but requires legal knowledge to understand the context. Therefore, the query...
53. `type=none` `split=data`  
   Query: Under the rule allowing exclusion of relevant evidence because its probative value is substantially outweighed by other considerations, which of the following is NOT to be considered? A. The jury may be confused about the appropriate application of the evidence to the issues of the case. B. The evidence is likely to arouse unfair prejudice on the part of the jury. C. The opponent is surprised by the evidence and not fairly prepared to meet it. D. The trial will be extended and made cumbersome by hearing evidence of relatively trivial consequence.  
   Note: The query is about legal rules and considerations for excluding evidence in a trial. The question is specific and does not rely on any document-local references. It is a general legal question that can be understood without reference to ...
54. `type=none` `split=data`  
   Query: A federal statute enacted pursuant to the powers of Congress to enforce the Fourteenth Amendment and to regulate commerce among the states prohibits any state from requiring any of its employees to retire from state employment solely because of their age. The statute expressly authorizes employees required by a state to retire from state employment solely because of their age to sue the state government in federal district court for any damages resulting from that state action. On the basis of this federal statute, Retiree sues State X in federal district court. State X moves to dismiss the suit on the ground that Congress lacks authority to authorize such suits against a state. Which of the following is the strongest argument that Retiree can offer in opposition to the state's motion to dismiss this suit? A. When Congress exercises power vested in it by the Fourteenth Amendment and/ or the commerce clause, Congress may enact appropriate remedial legislation expressly subjecting the states to private suits for damages in federal court. B. When Congress exercises power vested in it by any provision of the Constitution, Congress has unlimited authority to authorize private actions for damages against a state. C. While the Eleventh Amendment restrains the federal judiciary, that amendment does not limit the power of Congress to modify the sovereign immunity of the states. D. While the Eleventh Amendment applies to suits in federal court by citizens of one state against another state, it does not apply to such suits by citizens against their own states.  
   Note: The query is asking for the strongest argument that Retiree can offer in opposition to the state's motion to dismiss the suit. The query is specific and does not depend on any local references within a document. It is a question about le...
55. `type=none` `split=data`  
   Query: BCD, a manufacturer of computers, pays its salespeople a salary of $1,000 per month and a commission of 5% on billings actually rendered for machines that they sell. BCD salespeople are employed at will under written agreements which provide that in order to receive a commission the salesperson must be in the employment of the company when the bill is sent to the customer. In 1976, John, a salesperson for BCD, worked for eight months to get an order from Bobb Corporation for a large $750,000 computer. He consulted extensively with Bobb's top executives and worked with its operating personnel to dt.velop detailed specifications for the new equipment. He also promised Bobb, with BCD's knowledge and approval, to assist Bobb for six months after installation in making the equipment work. On January 1, 1977, Bobb signed an order, and on March 1 the computer was installed. On March 15, BCD fired John on the stated ground that he had failed to meet his 1975 and 1976 sales quotas. John thought that BCD was correct in this statement. Another salesperson, Franklin, was thereupon assigned to service the Bobb account. On March 31, BCD billed Bobb for the computer. Which of the following additional facts, if shown by the evidence, would support a claim by John against BCD ? 1. BCD terminated John because Franklin is the son of the company's president, who wanted his son to have the commission instead of John. II. BCD and John were mistaken; John had in fact exceeded his sales quotas for 1975 and 1976. III. John had worked for BCD as a salesperson for 20 years. A. I only B. II only C. I and II only D. I, II, and III  
   Note: The query is asking for additional facts that would support a claim by John against BCD. The question is specific and does not rely on any document-local references. It is a context-independent question as it can be understood without th...
56. `type=none` `split=data`  
   Query: A federal law provides that all motor vehicle tires discarded in this country must be disposed of in facilities licensed by the federal Environmental Protection Agency. Pursuant to this federal law and all proper federal procedural requirements, that agency has adopted very strict standards for the licensing of such facilities. As a result, the cost of disposing of tires in licensed facilities is substantial. The state of East Dakota has a very large fleet of motor vehicles, including trucks used to support state-owned commercial activities and police cars. East Dakota disposes of used tires from both kinds of state motor vehicles in a state-owned and -operated facility. This state facility is unlicensed, but its operation in actual practice meets most of the standards imposed by the federal Environmental Protection Agency on facilities it licenses to dispose of tires. Consistent with United States Supreme Court precedent, may the state of East Dakota continue to dispose of its used tires in this manner? A. No, because a state must comply with valid federal laws that regulate matters affecting interstate commerce. B. No, because some of the tires come from vehicles that are used by the state solely in its commercial activities. C. Yes, because some of the tires come from vehicles that are used by the state in the performance of core state governmental functions such as law enforcement. D. Yes, because the legitimate needs of the federal government are satisfied by the fact that the unlicensed state disposal scheme meets, in actual practice, most of the federal standards for the licensing of such facilities.  
   Note: The query is asking about the legality of East Dakota's tire disposal practices under federal law. The question is clear and does not rely on specific references to the document, tables, or figures. It is a general legal question that ca...
57. `type=none` `split=data`  
   Query: Jones wanted to kill Adams because he believed Adams was having an affair with Jones's wife. Early one morning, armed with a pistol, he crouched behind some bushes on a park hillside overlooking a path upon which Adams frequently jogged. On this morning, however, Jones saw Adams jogging on another path about a half mile away. Nonetheless, Jones fired five shots at Adams. None of the five shots came anywhere close to Adams as he was well out of the range of the pistol Jones was using. Jones is A. guilty of attempted murder, if he was not aware of the limited range of his pistol. B. guilty of attempted murder, if a reasonable person would not have been aware of the limited range of his pistol. C. not guilty of attempted murder, or any lesser included offense, because, under the circumstances, it was impossible for him to have killed Adams. D. not guilty of attempted murder, but guilty of assault.  
   Note: The query presents a legal scenario with clear elements and options. It does not explicitly reference any document, table, or specific context-bound references. The question is independent of any specific document and can be understood o...
58. `type=none` `split=data`  
   Query: After waiting until all the customers had left, Max entered a small grocery store just before closing time. He went up to the lone clerk in the store and said, "Hand over all the money in the cash register or you will get hurt." The clerk fainted and struck his head on the edge of the counter. As Max went behind the counter to open the cash register, two customers entered the store. Max ran out before he was able to open the register drawer. On this evidence Max could be convicted of A. robbery. B. assault and robbery. C. attempted robbery. D. assault and attempted robbery.  
   Note: The query presents a scenario and asks about potential legal convictions based on the given evidence. The question is independent of any specific document or context and can be understood without additional information. It is a multiple-...
59. `type=none` `split=data`  
   Query: David is being tried in federal court for criminal conspiracy with John to violate federal narcotics law. At trial, the prosecutor calls David's new wife, Wanda, and asks her to testify about a meeting between David and John that she observed before she married David. Which of the following is the most accurate statement of the applicable rule concerning whether Wanda may testify? A. The choice is Wanda's. B. The choice is David's. C. Wanda is permitted to testify only if both Wanda and David agree. D. Wanda is compelled to testify even if both Wanda and David object.  
   Note: The query is asking about a legal rule concerning the testimony of Wanda, David's wife, in a federal court trial. The question is specific and does not depend on any document-local references. It is a general legal question that can be a...
60. `type=none` `split=data`  
   Query: In litigation on a federal claim, Plaintiff had the burden of proving that Defendant received a notice. Plaintiff relied on the presumption of receipt by offering evidence that the notice was addressed to Defendant, properly stamped, and mailed. Defendant, on the other hand, testified that she never received the notice. Which of the following is correct? A. The jury must find that the notice was received. B. The jury may find that the notice was received. C. The burden shifts to Defendant to persuade the jury of nonreceipt. D. The jury must find that the notice was not received, because the presumption has been rebutted and there is uncontradicted evidence of nonreceipt.  
   Note: The query presents a legal scenario with multiple parties and actions, but it does not rely on specific references to a document, table, or figure. The question is structured as a multiple-choice question, which implies that the answer i...
61. `type=none` `split=data`  
   Query: Doppler is charged with aggravated assault on Vezy, a game warden. Doppler testified that, when he was confronted by Vezy, who was armed and out of uniform, Doppler believed Vezy was a robber and shot in self-defense. The state calls Willy to testify that a year earlier, he had seen Doppler shoot a man without provocation and thereafter falsely claim self-defense. Willy's testimony is A. admissible, as evidence of Doppler's untruthfulness. B. admissible, as evidence that Doppler did not act in self-defense on this occasion. C. inadmissible, because it is improper character evidence. D. inadmissible, because it is irrelevant to the defense Doppler raised.  
   Note: The query is about the admissibility of Willy's testimony in a legal context. The query is independent of any specific document or context and focuses on the legal principles of evidence and character evidence. It is a question about the...
62. `type=none` `split=data`  
   Query: Senator makes a speech on the floor of the United States Senate in which she asserts that William, a federal civil servant with minor responsibilities, was twice convicted of fraud by the courts of State X. In making this assertion, Senator relied wholly on research done by Frank, her chief legislative assistant. In fact, it was a different man named William and not William the civil servant, who was convicted of these crimes in the state court proceedings. This mistake was the result of carelessness on Frank's part. No legislation affecting the appointment or discipline of civil servants or the program of the federal agency for which William works was under consideration at the time Senator made her speech about William on the floor of the Senate. William sues Senator and Frank for defamation. Both defendants move to dismiss the complaint. As a matter of constitutional law, the court hearing this motion should A. grant it as to Frank, because he is protected by the freedom of speech guarantee against defamation actions by government officials based on his mere carelessness; but deny it as to Senator, because, as an officer of the United States, she is a constituent part of the government and, therefore, has no freedom of speech rights in that capacity. B. grant it as to both defendants, because Senator is immune to suit for any speech she makes in the Senate under the speech or debate clause of Article I, Section 6, and Frank may assert Senator's immunity for his assistance to her in preparing the speech. C. deny it as to both defendants, because any immunity of Senator under the speech or debate clause does not attach to a speech that is not germane to pending legislative business, and Frank is entitled to no greater immunity than the legislator he was assisting. D. deny it as to Frank, because he is not a legislator protected by the speech or debate clause; but grant it as to Senator, because she is immune from suit for her speech by virtue of that clause.  
   Note: The query presents a legal scenario and asks about the constitutional law implications of the case. The question is clear and specific, and it does not rely on any document-local references. It is a context-independent query as it can be...
63. `type=none` `split=data`  
   Query: A state statute makes fraud for personal financial gain a crime. Jones was convicted of violating this statute on three separate occasions. Following his most recent conviction, he professed to have undergone a religious conversion and proclaimed himself to be the divine minister of "St. Rockport," an alleged messiah who would shortly be making his appearance on earth. Jones solicited cash donations from the public to support his efforts to spread the word of St. Rockport and his coming appearance on earth. Following complaints by several contributors who claimed he defrauded them, Jones was again charged with fraud under this state statute. The charge was that Jones "should have known that his representations about St. Rockport were false and, therefore, that he made them solely to collect cash donations for his personal gain." A witness for the prosecution in Jones's trial stated that Jones had admitted that, at times, he had doubts about the existence of St. Rockport. Jones was the only religious minister prosecuted for fraud under this state statute. The strongest constitutional defense that Jones could assert would be that this prosecution A. deprived him of the equal protection of the laws because other religious ministers have not been charged under this statute B. denied him procedural due process because it placed upon Jones the burden of rebutting evidence, submitted by the state, of his bad faith in raising this money C. denied him rights conferred by the obligation of contracts clause by preventing him from taking money from persons who wished to contract with him to spread the word of St. Rockport D. denied him the free exercise of religion in violation of the First and Fourteenth Amendments because it required the state to determine the truth or falsity of the content of his religious beliefs  
   Note: The query is context-independent as it discusses a legal scenario and constitutional defenses without relying on specific document references. The question is clear and can be understood without the original document.
64. `type=none` `split=data`  
   Query: A federal statute appropriated $7 million for a nationwide essay contest on "How the United States Can Best Stop Drug Abuse." The statute indicates that its purpose is to generate new, practical ideas for eliminating drug abuse in the United States. Contest rules set forth in the statute provide that winning essays are to be selected on the basis of the "originality, aptness, and feasibility of their ideas." The statute expressly authorizes a first prize of $1 million, 50 second prizes of $100,000 each, and 100 third prizes of $10,000 each. It also states that judges for the contest are to be appointed by the President of the United States with the advice and consent of the Senate, and that all residents of the United States who are not employees of the federal government are eligible to enter and win the contest. A provision of the statute authorizes any taxpayer of the United States to challenge its constitutionality. In a suit by a federal taxpayer to challenge the constitutionality of the statute, the court should A. refuse to decide its merits, because the suit involves policy questions that are inherently political and, therefore, nonjusticiable. B. hold the statute unconstitutional, because it does not provide sufficient guidelines for awarding the prize money appropriated by Congress and, therefore, unconstitutionally delegates legislative power to the contest judges. C. hold the statute unconstitutional, because its relationship to legitimate purposes of the spending power of Congress is too tenuous and conjectural to satisfy the necessary and proper clause of Article I. D. hold the statute constitutional, because it is reasonably related to the general welfare, it states concrete objectives, and it provides adequate criteria for conducting the essay contest and awarding the prize money.  
   Note: The query presents a legal scenario and asks for the court's decision based on the given statute. The question is context-independent as it does not rely on specific document references or local context. It is a straightforward legal que...
65. `type=none` `split=data`  
   Query: A federal statute with inseverable provisions established a new five-member National Prosperity Board with broad regulatory powers over the operation of the securities, banking, and commodities industries, including the power to issue rules with the force of law. The statute provides for three of the board members to be appointed by the President with the advice and consent of the Senate. They serve seven-year terms and are removable only for good cause. The other two members of the board were designated in the statute to be the respective general counsel of the Senate and House of Representatives Committees on Government Operations. The statute stipulated that they were to serve on the board for as long as they continued in those positions. Following all required administrative procedures, the board issued an elaborate set of rules regulating the operations of all banks, securities dealers, and commodities brokers. The Green Light Securities Company, which was subject to the board's rules, sought a declaratory judgment that the rules were invalid because the statute establishing the board was unconstitutional. In this case, the court should rule that the statute establishing the National Prosperity Board is A. unconstitutional, because all members of federal boards having broad powers that are quasi-legislative in nature, such as rulemaking, must be appointed by Congress. B. unconstitutional, because all members of federal boards exercising executive powers must be appointed by the President or in a manner otherwise consistent with the appointments clause of Article II. C. constitutional, because the necessary and proper clause authorizes Congress to determine the means by which members are appointed to boards created by Congress under its power to regulate commerce among the states. D. constitutional, because there is a substantial nexus between the power of Congress to legislate for the general welfare and the means specified by Congress in this statute for the appointment of board members.  
   Note: The query is asking for a legal interpretation of a statute and the constitutionality of the National Prosperity Board. The query is context-independent as it does not rely on specific references to the document, table, or any other loca...
66. `type=none` `split=data`  
   Query: In litigation over the estate of Baggs, who died intestate, Payton, who is eighteen years old, claimed to be Baggs's niece and entitled, therefore, to a share of his large estate. In support of her claim, Payton offered in evidence a Bible, properly identified as having belonged to Baggs's family, in the front of which was a list of family births, marriages, and deaths. The list recorded Payton's birth to Baggs's oldest sister. To prove that Payton is Baggs's niece, the Bible listing is A. admissible as an ancient document B. admissible as a family record C. inadmissible because it is hearsay not within any exception D. inadmissible because there was no showing of firsthand knowledge by the one who wrote it  
   Note: The query is about the admissibility of evidence in a legal context. The question is specific and requires knowledge of legal principles and the context provided in the query. It does not depend on any document-local references and can b...
67. `type=none` `split=data`  
   Query: Deetz was prosecuted for homicide. He testified that he shot in self-defense. In rebuttal, Officer Watts testified that he came to the scene in response to a telephone call from Deetz. Watts offers to testify that he asked, "What is the problem here, sir?" and Deetz replied, "I was cleaning my gun and it went off accidentally." The offered testimony is A. admissible, as an excited utterance. B. admissible, to impeach Deetz and as evidence that he did not act in selfdefense. C. inadmissible, because of Deetz's privilege against self-incrimination. D. inadmissible, because it tends to exculpate without corroboration.  
   Note: The query is about the admissibility of Officer Watts' testimony in a legal context. The query is independent of any specific document or context, as it deals with legal principles and the admissibility of evidence. The question is clear...
68. `type=none` `split=data`  
   Query: Innes worked as a secretary in an office in a building occupied partly by her employer and partly by Glass, a retail store. The two areas were separated by walls and were in no way connected, except that the air conditioning unit served both areas and there was a common return-air duct. Glass began remodeling, and its employees did the work, which included affixing a plastic surfacing material to counters. To fasten the plastic to the counters, the employees purchased glue, with the brand name Stick, that was manufactured by Steel, packaged in a sealed container by Steel, and retailed by Paint Company. In the course of the remodeling job, one of Glass's employees turned on the air conditioning and caused fumes from the glue to travel from Glass through the air conditioning unit and into Innes' office. The employees did not know that there was common ductwork for the air conditioners. Innes was permanently blinded by the fumes from the glue. The label on the container of glue read, "DANGER. Do not smoke near this product. Extremely flammable. Contains Butanone, Toluol and Hexane. Use with adequate ventilation. Keep out of the reach of children." The three chemicals listed on the label are very toxic and harmful to human eyes. Steel had received no reports of eye injuries during the ten years that the Product had been manufactured and sold. If Innes asserts a claim against Paint Company, the most likely result is that she will A. recover if she can recover against Steel B. recover, because Innes was an invitee of a tenant in the building C. not recover unless Paint Company was negligent D. not recover, because the glue came in a sealed package  
   Note: The query is context-independent as it does not rely on any specific document-local references. It asks about the most likely legal outcome of a claim made by Innes against Paint Company, which is a general legal question and not depende...
69. `type=none` `split=data`  
   Query: Dryden is tried on a charge of driving while intoxicated. When Dryden was booked at the police station, a videotape was made that showed him unsteady, abusive, and speaking in a slurred manner. If the prosecutor lays a foundation properly identifying the tape, should the court admit it in evidence and permit it to be shown to the jury? A. Yes, because it is an admission. B. Yes, because its value is not substantially outweighed by unfair prejudice. C. No, because the privilege against selfincrimination is applicable. D. No, because specific instances of conduct cannot be proved by extrinsic evidence.  
   Note: The query is a legal question that references a hypothetical scenario involving Dryden being tried for driving while intoxicated. The question itself is context-independent as it does not rely on specific details of the case or the docum...
70. `type=none` `split=data`  
   Query: Pursuant to a state statute, Clovis applied for tuition assistance to attend the Institute of Liberal Arts. He was qualified for such assistance in every way except that he was a resident alien who did not intend to become a United States citizen. The state's restriction of such grants to United States citizens or resident aliens seeking such citizenship is probably A. valid, because aliens are not per se "a discrete and insular minority" specially protected by the Fourteenth Amendment B. valid, because the line drawn by the state for extending aid was reasonably related to a legitimate state interest C. invalid, because the justifications for this restriction are insufficient to overcome the burden imposed on a state when it uses such an alienage classification D. invalid, because the privileges and immunities clause of Article IV does not permit such an arbitrary classification  
   Note: The query is a legal interpretation question based on a hypothetical scenario. It references a state statute and specific legal clauses, which are not context-bound. The question is independent of any specific document and can be underst...
71. `type=none` `split=data`  
   Query: In a federal civil trial, Plaintiff wishes to establish that, in a state court, Defendant had been convicted of fraud, a fact that Defendant denies. Which mode of proof of the conviction is LEAST likely to be permitted? A. A certified copy of the judgment of conviction, offered as a self- authenticating document. B. Testimony of Plaintiff, who was present at the time of the sentence. C. Testimony by a witness to whom Defendant made an oral admission that he had been convicted. D. Judicial notice of the conviction, based on the court's telephone call to the clerk of the state court, whom the judge knows personally.  
   Note: The query is about the admissibility of different modes of proof in a federal civil trial. The question is specific and does not rely on any document-local references. It is a legal question that can be answered without the original docu...
72. `type=none` `split=data`  
   Query: Dan entered the police station and announced that he wanted to confess to a murder. The police advised Dan of the Miranda warnings, and Dan signed a written waiver. Dan described the murder in detail and pinpointed the location where a murder victim had been found a few weeks before. Later, a courtappointed psychiatrist determined that Dan was suffering from a serious mental illness that interfered with his ability to make rational choices and to understand his rights and that the psychosis had induced his confession. Dan's confession is A. admissible, because there was no coercive police conduct in obtaining Dan's statement. B. admissible, because Dan was not in custody. C. inadmissible, because Dan's confession was a product of his mental illness and was therefore involuntary. D. inadmissible, because under these circumstances, there was no valid waiver of Miranda warnings.  
   Note: The query is a legal question that references a hypothetical scenario involving Dan's confession. The question is context-independent as it does not rely on specific details from a document or local references. It is a general legal inqu...
73. `type=none` `split=data`  
   Query: Peters sued Davis for $100,000 for injuries received in a traffic accident. Davis charges Peters with contributory negligence and alleges that Peters failed to have his lights on at a time when it was dark enough to require them. Davis offers to have Bystander testify that he was talking to Witness when he heard the crash and heard Witness, now deceased, exclaim, "That car doesn't have any lights on." Bystander's testimony is A. admissible as a statement of present sense impression B. admissible, because Witness is not available to testify C. inadmissible as hearsay, not within any exception D. inadmissible, because of the Dead Man's Statute  
   Note: The query is about the admissibility of Bystander's testimony in a legal context. The question is specific and does not rely on any document-local references. It is a question about legal principles and the rules of evidence, which are i...
74. `type=none` `split=data`  
   Query: Assume for the purposes of these questions that you are counsel to the state legislative committee that is responsible for real estate laws in your state. The committee wants you to draft a statute governing the recording of deeds that fixes priorities of title, as reflected on the public record, as definitely as possible. Which of the following, divorced from other policy considerations, would best accomplish this particular result? A. Eliminate the requirement of witnesses to deeds. B. Make time of recording the controlling factor. C. Make irrebuttable the declarations in the deeds that valuable consideration was paid. D. Make the protection of bona fide purchasers the controlling factor.  
   Note: The query is asking for the best way to accomplish a specific legal result, which is the fixing of priorities of title in deeds. The question is independent of any specific document or context and can be understood without reference to a...
75. `type=none` `split=data`  
   Query: Prine sued Dover for an assault that occurred March 5 in California. To support his defense that he was in Utah on that date, Dover identifies and seeks to introduce a letter he wrote to his sister a week before the assault in which he stated that he would see her in Utah on March 5. The letter is A. admissible, within the state of mind exception to the hearsay rule. B. admissible, as a prior consistent statement to support Dover's credibility as a witness. C. inadmissible, because it lacks sufficient probative value. D. inadmissible, because it is a statement of belief to prove the fact believed.  
   Note: The query is about the admissibility of a letter as evidence in a legal case. The query is context-independent as it does not rely on specific document references or local context. It presents a clear scenario and asks for the legal clas...
76. `type=none` `split=data`  
   Query: In which of the following cases is a conviction of the named defendant for robbery LEAST likely to be upheld? A. Johnson forced his way into a woman's home, bound her, and compelled her to tell him that her jewelry was in an adjoining room. Johnson went to the room, took the jewelry, and fled. B. A confederate of Brown pushed a man in order to cause him to lose his balance and drop his briefcase. Brown picked up the briefcase and ran off with it. C. Having induced a woman to enter his hotel room, Ritter forced her to telephone her maid to tell the maid to bring certain jewelry to the hotel. Ritter locked the woman in the bathroom while he accepted the jewelry from the maid when she arrived. D. Hayes unbuttoned the vest of a man too drunk to notice and removed his wallet. A minute later, the victim missed his wallet and accused Hayes of taking it. Hayes pretended to be insulted, slapped the victim, and went off with the wallet.  
   Note: The query presents multiple scenarios of robbery and asks which conviction is least likely to be upheld. The question is context-independent as it does not rely on any specific document, table, or figure. It is a general legal question t...
77. `type=none` `split=data`  
   Query: Damson was short of money. He decided to go into Winston's house to take Winston's silverware and then to sell it. That night, while Winston was away, Damson entered by picking the lock on the front door. He picked up a chest of silverware from the dining room and went out the front door of the house to his car. As he was putting the chest of silverware into the trunk, he had second thoughts and decided that he did not wish to become a thief. He reentered the house and replaced the chest of silverware where he had found it. As he came out of the house the second time, he was arrested by the police, who had been called by a neighbor. Damson is A. guilty of burglary and larceny. B. guilty of burglary and attempted larceny. C. guilty of burglary but not guilty of any larceny offense. D. not guilty of burglary or any larceny offense.  
   Note: The query presents a scenario and asks for a legal determination based on the given facts. The question is context-independent as it does not rely on any specific document, table, or figure references. It is a straightforward legal quest...
78. `type=none` `split=data`  
   Query: In a prosecution of Drew for forgery, the defense objects to the testimony of West, a government expert, on the ground of inadequate qualifications. The government seeks to introduce a letter from the expert's former criminology professor, stating that West is generally acknowledged in his field as well qualified. On the issue of the expert's qualifications, the letter may be considered by A. the jury, without regard to the hearsay rule. B. the judge, without regard to the hearsay rule. C. neither the judge nor the jury, because it is hearsay not within any exception. D. both the judge and the jury, because the letter is not offered for a hearsay purpose.  
   Note: The query is about the admissibility of a letter in a legal proceeding, which is a matter of legal procedure. The query does not depend on any specific document, table, or figure, and it makes sense independently of the context provided....
79. `type=none` `split=data`  
   Query: To encourage the growth of its population, the state of Axbridge established a program that awarded $1,000 to the parents of each child born within the state, provided that at the time of the child's birth the mother and father of the newborn were citizens of the United States. The Lills are aliens who are permanent residents of the United States and have resided in Axbridge for three years. When their first child was born two months ago, they applied for and were denied the $1,000 award by Axbridge officials on the sole ground that they are not citizens of the United States. The Lills filed suit in federal court contending that their exclusion from the award program was unconstitutional. Assume no federal statute addresses this question. In this case, the court should hold that the exclusion of aliens from the Axbridge award program is A. constitutional, because the Tenth Amendment reserves to the states plenary authority over the spending of state funds. B. constitutional, because Axbridge has a legitimate interest in encouraging the growth of its population, and a rational legislature could believe that families in which both parents are United States citizens are more likely to stay in Axbridge and contribute to its future prosperity than those in which one or both of the parents are aliens. C. unconstitutional, because strict scrutiny governs judicial review of such state classifications based on alienage, and Axbridge cannot demonstrate that this classification is necessary to advance a compelling state interest. D. unconstitutional, because state classifications based on alienage are impermissible unless explicitly authorized by an act of Congress.  
   Note: The query presents a detailed scenario and legal argument, but it does not rely on specific document-local references. The question is context-independent as it can be understood and evaluated without reference to any particular document...
80. `type=none` `split=data`  
   Query: In a tort action, Fisher testified against Dawes. Dawes then called Jones, who testified that Fisher had a bad reputation for veracity. Dawes then also called Weld to testify that Fisher once perpetrated a hoax on the police. Weld's testimony is A. admissible, because a hoax involves untruthfullness B. admissible, provided that the hoax resulted in conviction of Fisher C. inadmissible, because it is merely cumulative impeachment D. inadmissible, because it is extrinsic evidence of a specific instance of misconduct  
   Note: The query is about the admissibility of Weld's testimony in a legal context. The query is independent of any specific document or context, as it deals with legal principles and the admissibility of evidence in tort actions. The question ...
81. `type=none` `split=data`  
   Query: David entered the county museum at a time when it was open to the public, intending to steal a Picasso etching. Once inside, he took what he thought was the etching from an unlocked display case and concealed it under his coat. However, the etching was a photocopy of an original that had been loaned to another museum. A sign over the display case containing the photocopy said that similar photocopies were available free at the entrance. David did not see the sign. Burglary in the jurisdiction is defined as "entering a building unlawfully with the intent to commit a crime." David is guilty of A. burglary and larceny. B. burglary and attempted larceny. C. larceny. D. attempted larceny.  
   Note: The query is based on a narrative and legal context, which is not dependent on the original document. The question asks about the legal classification of David's actions, which can be answered without the specific details of the document...
82. `type=none` `split=data`  
   Query: Rohan executed and delivered a promissory note and a mortgage securing the note to Acme Mortgage Company, which was named as payee in the note and as mortgagee in the mortgage. The note included a statement that the indebtedness evidenced by the note was "subject to the terms of a contract between the maker and the payee of the note executed on the same day" and that the note was "secured by a mortgage of even date." The mortgage was promptly and properly recorded. Subsequently, Acme sold the Rohan note and mortgage to XYZ Bank and delivered to XYZ Bank a written assignment of the Rohan note and mortgage. The assignment was promptly and properly recorded. Acme retained possession of both the note and the mortgage in order to act as collecting agent. Later, being short of funds, Acme sold the note and mortgage to Peterson at a substantial discount. Acme executed a written assignment of the note and mortgage to Peterson and delivered to him the note, the mortgage, and the assignment. Peterson paid value for the assignment without actual knowledge of the prior assignment to XYZ Bank and promptly and properly recorded his assignment. The principal of the note was not then due, and there had been no default in payment of either interest or principal. If the issue of ownership of the Rohan note and mortgage is subsequently raised in an appropriate action by XYZ Bank to foreclose, the court should hold that A. Peterson owns both the note and the mortgage. B. XYZ Bank owns both the note and the mortgage. C. Peterson owns the note and XYZ Bank owns the mortgage. D. XYZ Bank owns the note and Peterson owns the mortgage.  
   Note: The query is asking about the ownership of the Rohan note and mortgage in the context of a legal scenario. The question is specific and does not rely on any local references within a document. It is a standalone question that can be answ...
83. `type=none` `split=data`  
   Query: Donaldson broke into Professor Ruiz' office in order to look at examination questions. The questions were locked in a drawer, and Donaldson could not find them. Donaldson believed that looking at examination questions was a crime, but in this belief he was mistaken. Charged with burglary, Donaldson should be A. acquitted, because he did not complete the crime and he has not been charged with attempt B. acquitted, because what he intended to do when he broke in was not a crime C. convicted, because he had the necessary mental state and committed the act of breaking and entering D. convicted, because factual impossibility is not a defense  
   Note: The query presents a legal scenario with specific details about Donaldson's actions and beliefs. The question asks for a legal judgment based on the given scenario. The query is context-independent as it does not rely on any specific doc...
84. `type=none` `split=data`  
   Query: Plaintiff sued Defendant Auto Manufacturing for his wife's death, claiming that a defective steering mechanism on the family car caused it to veer off the road and hit a tree when his wife was driving. Defendant claims that the steering mechanism was damaged in the collision and offers testimony that the deceased wife was intoxicated at the time of the accident. Testimony concerning the wife's intoxication is A. admissible to provide an alternate explanation of the accident's cause. B. admissible as proper evidence of the wife's character. C. inadmissible, because it is improper to prove character evidence by specific conduct. D. inadmissible, because it is substantially more prejudicial than probative.  
   Note: The query is about the admissibility of testimony concerning the wife's intoxication in a legal context. The question is clear and does not depend on any specific document, table, or figure. It is a general legal question that can be und...
85. `type=none` `split=data`  
   Query: In which of the following situations is Defendant most likely to be guilty of larceny? A. Defendant took Sue's television set, with the intention of returning it the next day. However, he dropped it and damaged it beyond repair. B. Defendant went into Tom's house and took $100 in the belief that Tom had damaged Defendant's car to that amount. C. Mistakenly believing that larceny does not include the taking of a dog, Defendant took his neighbor's dog and sold it. D. Unreasonably mistaking George's car for his own, Defendant got into George's car in a parking lot and drove it home.  
   Note: The query presents multiple scenarios and asks about the likelihood of larceny. Each scenario is self-contained and does not refer to any external document or specific context. The question is about legal definitions and does not require...
86. `type=none` `split=data`  
   Query: Chase, as seller, and Scott, as buyer, enter into a written contract for the sale and purchase of land which is complete in all respects except that no reference is made to the quality of title to be conveyed. Which of the following will result? A. The contract will be unenforceable. B. Chase will be required to convey a marketable title. C. Chase will be required to convey only what he owned on the date of the contract. D. Chase will be required to convey only what he owned on the date of the contract plus whatever additional title rights he may acquire prior to the closing date.  
   Note: The query is context-independent as it presents a clear scenario and asks for a specific legal consequence. It does not rely on any document-local references and can be understood without additional context.
87. `type=none` `split=data`  
   Query: Linda was fifteen years old, but she appeared and acted older. When asked, she always said she was twenty-two, and she carried false identification saying she was that old. She frequented taverns and drank heavily. One evening in a bar she became acquainted with Duke. He believed her when she told him her claimed age. They had several drinks and became inebriated. Later, they drove in Duke's car to a secluded spot. After they had necked for a while, Duke propositioned Linda and she consented. Before Duke achieved penetration, Linda changed her mind, saying, "Stop! Don't touch me! I don't want to do it." When Duke did not desist, Linda started to cry and said, "I am only fifteen." Duke immediately jumped from the car and ran away. Duke was indicted for attempted rape, assault with intent to rape, contributing to the delinquency of a minor, and attempted statutory rape. The age of consent in the jurisdiction is sixteen. The attempted rape charge can only be sustained if A. the jury acquits Duke on all other charges B. the State can show that Duke thought Linda was over the age of consent C. the jury finds that Linda was resisting force used by Duke to accomplish an act of intercourse D. evidence of Duke's flight is not admitted by the trial judge  
   Note: The query is context-independent as it does not rely on any specific document, table, or figure references. It presents a legal scenario that can be understood without any additional context.
88. `type=none` `split=data`  
   Query: Powers sued Debbs for battery. At trial, Powers' witness Wilson testified that Debbs had made an unprovoked attack on Powers. On cross-examination, Debbs asks Wilson about a false claim that Wilson had once filed on an insurance policy. The question is A. proper, because the conduct involved untruthfulness B. proper provided that the conduct resulted in conviction of Wilson C. improper, because the impeachment involved a specific instance of misconduct D. improper, because the claim form would be the best evidence  
   Note: The query refers to specific individuals (Powers, Debbs, Wilson) and events (battery, unprovoked attack, insurance policy claim) that are mentioned within the provided context. The question is asking about the propriety of a legal action...
89. `type=none` `split=data`  
   Query: Defendant was charged with possession of cocaine with intent to distribute. He had been stopped while driving a car and several pounds of cocaine were found in the trunk. In his opening statement, defendant's counsel asserted that his client had no key to the trunk and no knowledge of its contents. The prosecutor offers the state motor vehicle registration, shown to have been found in the glove compartment of the car, listing Defendant as the owner. The registration should be A. admitted, as a statement against interest. B. admitted, as evidence of Defendant's close connection with the car and, therefore, knowledge of its contents. C. excluded, unless authenticated by testimony of or certification by a state official charged with custody of vehicle registration records. D. excluded, as hearsay not within any exception.  
   Note: The query is about the admissibility of a piece of evidence in a legal context. The query is clear and does not depend on any specific document, table, or figure. It is a question about legal principles and procedures, which are context-...
90. `type=none` `split=data`  
   Query: The State of Missoula has enacted a new election code designed to increase voter responsibility in the exercise of the franchise and to enlarge citizen participation in the electoral process. None of its provisions conflicts with federal statutes. Which of the following is the strongest reason for finding unconstitutional a requirement in the Missoula election code that each voter must be literate in English? A. The requirement violates Article I Section 2 of the Constitution, which provides that representatives to Congress be chosen "by the People of the several States." B. The requirement violates Article 1, Section 4 of the Constitution, which gives Congress the power to "make or alter" state regulations providing for the "Times" and ''Manner" of holding elections for senators and representatives. C. The requirement violates the due process clause of the Fourteenth Amendment. D. The requirement violates the equal protection of the laws clause of the Fourteenth Amendment.  
   Note: The query is asking for a constitutional reason to find a requirement in the Missoula election code unconstitutional. The question is specific and requires knowledge of constitutional law, not the content of a specific document. The quer...
91. `type=none` `split=data`  
   Query: In which of the following situations is Defendant most likely to be guilty of common-law murder? A. During an argument in a bar, Norris punches Defendant. Defendant, mistakenly believing that Norris is about to stab him, shoots and kills Norris. B. While committing a robbery of a liquor store, Defendant accidentally drops his revolver, which goes off. The bullet strikes and kills Johnson, a customer in the store. C. While hunting deer, Defendant notices something moving in the bushes. Believing it to be a deer, Defendant fires into the bushes. The bullet strikes and kills Griggs, another hunter. D. In celebration of the Fourth of July, Defendant discharges a pistol within the city limits in violation of a city ordinance. The bullet ricochets off the street and strikes and kills Abbott.  
   Note: 问题询问的是在不同情境下被告最有可能犯有普通法谋杀罪的情况，这些问题都是独立于具体文档的，因为它们涉及的是法律概念和情境，而不是特定文档中的内容。
92. `type=none` `split=data`  
   Query: Lee contracted with Mover, an interstate carrier, to ship household goods from the state of Green to his new home in the state of Pink. A federal statute provides that all liability of an interstate mover to a shipper for loss of or damage to the shipper's goods in transit is governed exclusively by the contract between them. The statute also requires the mover to offer a shipper at least two contracts with different levels of liability. In full compliance with that federal statute, Mover offered Lee a choice between two shipping agreements that provided different levels of liability on the part of Mover. The more expensive contract provided that Mover was fully liable in case of loss or damage. The less expensive contract limited Mover's liability in case of loss or damage to less than full value. Lee voluntarily signed the less expensive contract with Mover, fixing Mover's liability at less than the full value of the shipment. Mover's truck was involved in an accident in the state of Pink. The accident was entirely a product of the negligence of Mover's driver. Lee's household goods were totally destroyed. In accordance with the contract, Mover reimbursed Lee for less than the full value of the goods. Lee then brought suit against Mover under the tort law of the state of Pink claiming that he was entitled to be reimbursed for the full value of the goods. Mover filed a motion to dismiss. In this suit, the court should A. dismiss the case, because the federal statute governing liability of interstate carriers is the supreme law of the land and preempts state tort law. B. dismiss the case, because the contractual relationship between Lee and Mover is governed by the obligation of contracts clause of the Constitution. C. deny the motion to dismiss, because the full faith and credit clause of the Constitution requires that state tort law be given effect. D. deny the motion to dismiss, because it is unconstitutional for a federal statute to authorize Mover to contract out of any degree of liability for its own negligence.  
   Note: The query is a legal case scenario that is presented as a single, coherent narrative. It does not rely on any specific document, table, or figure references. The question asks for the court's decision based on the given information, whic...
93. `type=none` `split=data`  
   Query: Drew was tried for the July 21 murder of Victor. In his case in chief, Drew called as his first witness Wilma to testify to Drew's reputation in his community as "a peaceable man." The testimony is A. admissible as tending to prove Drew is believable B. admissible as tending to prove Drew is innocent C. inadmissible, because Drew has not testified D. inadmissible, because reputation is not a proper way to prove character  
   Note: The query is context-independent as it does not rely on specific document references. It is a legal question about the admissibility of testimony regarding character evidence, which is a general legal concept and not dependent on any par...
94. `type=none` `split=data`  
   Query: On trial for murdering her husband, Defendant testified she acted in self-defense. Defendant calls Expert, a psychologist, to testify that under hypnosis Defendant had described the killing, and that in Expert's opinion Defendant had been in fear for her life at the time of the killing. Is Expert's testimony admissible? A. Yes, because Expert was able to ascertain that Defendant was speaking truthfully. B. Yes, because it reports a prior consistent statement by a witness (Defendant) subject to examination concerning it. C. No, because reliance on information tainted by hypnosis is unconstitutional. D. No, because it expresses an opinion concerning Defendant's mental state at the time of the killing.  
   Note: The query is about the admissibility of expert testimony in a legal context. The question is specific and depends on the legal rules and principles surrounding expert testimony and hypnosis. It does not rely on any document-local referen...
95. `type=none` `split=data`  
   Query: In which of the following situations is Defendant most likely to be not guilty of the charge made? A. Police arrested Thief and recovered goods he had stolen. At the direction of the Police Thief took the goods to Defendant. Defendant believing the goods to be stolen, Purchased them. Defendant is charged with attempting to receive stolen property. B. Defendant misrepresented his identity to secure a loan from a bank. The banker was not deceived and refused to grant the loan. Defendant is charged with attempting to obtain property by false pretenses. C. Believing that state law made it a crime to purchase codeine without a prescription, Defendant purchased, without a prescription, cough syrup containing codeine. Unknown to Defendant, the statute had been repealed and codeine could be legally purchased without a prescription. Defendant is charged with attempting to purchase codeine without a prescription. D. Defendant, intending to kill Selma, shot at Selma. Unknown to Defendant, Selma had died of a heart attack minutes before Defendant shot at her. Defendant is charged with attempted murder.  
   Note: The query presents multiple scenarios with specific details about each situation involving a defendant. The question asks about the likelihood of the defendant being not guilty of the charge made in each scenario. The question is context...
96. `type=none` `split=data`  
   Query: Read the summaries of the decisions in the four cases (A- D) below. Then decide which is most applicable as a precedent to each of the cases in the questions that follow, and indicate each choice by marking the corresponding space on the answer sheet. Policeman, having a warrant for Defendant's arrest for a felonious assault, went to his home to arrest him. Defendant, however, resisted and during the ensuing struggle stabbed Policeman fatally with a butcher knife. A. Defendant hit a fellow worker on the head with an iron crowbar, crushing his skull. Although Defendant testified he did not intend to kill, his conviction of murder was affirmed. B. Defendant and Doaks held up a bank and tried to escape in their car. Shots from pursuing police disabled the car, and Defendant was captured. Doaks fled on foot, commandeered a passing car, and at gun point forced the driver to drive off. A chase extending over 20 miles followed. In an exchange of shots, a policeman was killed and Doaks escaped. Defendant's conviction of murder was affirmed. C. Smythe owed Defendant $500. Impatient at Smythe's failure to pay, Defendant went to Smythe's home. He demanded payment, brandished a revolver. and threatened to shoot Smythe if he did not pay up. All this occurred in the presence of Smythe's aged aunt, who, as a result of the excitement, died of heart failure on the spot. Defendant's conviction of manslaughter was affirmed. D. Defendant saw his wife and Ares go into the woods under circumstances that made him suspect adultery. While following them after they came out of the woods, Defendant was told by Brent that Brent had seen them commit adultery the day before. Defendant got a rifle and shot Ares dead. Defendant's conviction of murder was reversed as the evidence showed guilt only of manslaughter.  
   Note: The query is asking for a decision summary to be matched with a precedent case. The query is context-independent as it does not rely on any specific document, table, or figure. It is a general question about legal precedents, which can b...
97. `type=none` `split=data`  
   Query: In a collision case, Plaintiff offers in evidence a photograph showing the scene of the accident while the cars were still in place. A proper foundation must include, as a minimum, testimony by which of the following? A. The photographer B. A person who was present at the time the photograph was taken C. A person who observed the cars while they were still in place D. A person in whose custody the photograph has been since it was developed  
   Note: The query is about the legal requirements for a proper foundation in a collision case, which is a general legal principle. The question does not depend on any specific document, table, or figure, and it makes sense independently of the c...
98. `type=none` `split=data`  
   Query: In which of the following situations is Defendant most likely to be guilty of the crime charged? A. Without the permission of Owner, Defendant takes Owner's car with the intention of driving it three miles to a grocery store and back. Defendant is charged with larceny. B. Defendant gets permission to borrow Owner's car for the evening by falsely promising to return it, although he does not intend to do so. Two days later, he changes his mind and returns the car. Defendant is charged with larceny by trick. C. Defendant gets permission to borrow Owner's car for the evening by misrepresenting his identity and falsely claiming he has a valid driver's license. He returns the car the next day. Defendant is charged with obtaining property by false pretenses. D. With permission, Defendant, promising to return it by 9:00 p.m., borrows Owner's car. Later in the evening, Defendant decides to keep the car until the next morning and does so. Defendant is charged with embezzlement.  
   Note: The query presents multiple scenarios with specific details about the actions of the Defendant and the charges. Each scenario is self-contained and does not refer to any external document or context-bound references. The question asks fo...
99. `type=none` `split=data`  
   Query: The High National Grasslands is owned by the United States and is located in the center of a large western state. Acting pursuant to a federal statute authorizing such action, the United States Bureau of Land Management leased the grazing rights in the High National Grasslands to ranchers located nearby. Grazingland Company owns a vast amount of rangeland adjacent to the High National Grasslands and leases its land for livestock grazing purposes to the same ranchers, but at prices higher than those charged by the Bureau. Grazingland Company sued the Bureau in an appropriate federal district court to restrain the Bureau from competing with that company by leasing the High National Grasslands. Which of the following constitutional provisions may most easily and directly be used to justify the federal statute authorizing this leasing program of the Bureau of Land Management? A. The general welfare clause of Article I, Section 8 B. The federal property clause of Article IV, Section 3 C. The commerce clause of Article I, Section 8 D. The supremacy clause of Article VI  
   Note: The query is asking for a constitutional provision that may justify the federal statute. The question is specific and does not depend on any local references within a document. It is a context-independent question as it can be answered w...
100. `type=none` `split=data`  
   Query: A jurisdiction has the following decisional law on questions of principal and accomplice liability: CASE A: Defendant, a hardware store owner, sold several customers an item known as a "SuperTrucker," which detects police radar and enables speeders to avoid detection. When one of the devices broke down and the speeder was arrested, he confessed that he often sped, secure in the knowledge that his "SuperTrucker" would warn him of police radar in the vicinity. Held: Defendant guilty as an accomplice to speeding. CASE B: Defendant told Arnold that Defendant had stored some stereo equipment in a self-storage locker. He gave Arnold a key and asked Arnold to pick up the equipment and deliver it to Defendant's house. Arnold complied, and removed the equipment from the locker, using the key. In fact, the equipment belonged to Defendant's neighbor, whose locker key Defendant had found in the driveway. Held: Defendant guilty as an accomplice to burglary. CASE C: Tooley, a city council member, accepted a bribe from Defendant in exchange for his vote on Defendant's application for a zoning variance. A statute prohibits the taking of bribes by public officials. Held: Defendant not guilty as an accomplice to Tooley's violation of the bribery statute. CASE D: Defendant, an innkeeper, sometimes let his rooms to prostitutes, whom he knew to be using the rooms to ply their trade. He charged the prostitutes the same price as other guests at his inn. Held: Defendant not guilty as an accomplice to prostitution. Lipsky, a college student, purchased narcotics from Speed, whom he believed to be a "street person" but who was in fact an undercover police agent. Lipsky has been charged as an accomplice to the sale of narcotics. He should be A. convicted on the authority of Case A. B. convicted on the authority of Case B. C. acquitted on the authority of Case C. D. acquitted on the authority of Case D.  
   Note: The query presents a scenario with multiple cases and asks which case Lipsky should be acquitted on the authority of. The question is context-independent as it does not rely on any specific document, table, or figure references. It is a ...

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=specific_scenario` `split=n/a`  
   Query: Alice entered into a contract with Paul by the terms of which Paul was to paint Alice's office for $1,000 and was required to do all of the work over the following weekend so as to avoid disruption of Alice's business. For this question only, assume the following facts. If Paul had started to paint on the following Saturday morning, he could have finished before Sunday evening. However, he stayed home that Saturday morning to watch the final game of the World Series on TV, and did not start to paint until Saturday afternoon. By late Saturday afternoon, Paul realized that he had underestimated the time it would take to finish the job if he continued to work alone. Paul phoned Alice at her home and accurately informed her that it was impossible to finish the work over the weekend unless he hired a helper. He also stated that to do so would require an additional charge of $200 for the work. Alice told Paul that she apparently had no choice but to pay "whatever it takes" to get the work done as scheduled. Paul hired Ted to help finish the painting and paid Ted $200. Alice has offered to pay Paul $1,000. Paul is demanding $1,200. How much is Paul likely to recover? A. $1,000 only, because Alice received no consideration for her promise to pay the additional sum. B. $1,000 only, because Alice's promise to pay "whatever it takes" is too uncertain to be enforceable. C. $1,200, in order to prevent Alice's unjust enrichment. D. $1,200, because the impossibility of Paul's completing the work alone discharged the original contract and a new contract was formed.  
   Note: The query is based on a specific scenario provided in the text. It requires understanding the details of the contract, the actions of Paul, and the subsequent events. The question is not context-independent as it depends on the informati...
2. `type=document_specific` `split=n/a`  
   Query: On March I, Green and Brown orally agreed that Brown would erect a boathouse on Green's lot and dig a channel from the boathouse, across Clark's lot, to a lake. Clark had already orally agreed with Green to permit the digging of the channel across Clark's lot. Brown agreed to begin work on the boathouse on March 15, and to complete all the work before June 1. The total price of $10,000 was to be paid by Green in three installments: $2,500 on March 15; $2,500 when the boathouse was completed; $5,000 when Brown finished the digging of the channel. Assume that Green tendered the $2,500 on March 15, and that Brown refused to accept it or to perform. In an action by Green against Brown for breach of contract, which of the following can Brown successfully use as a defense? I. The Clark-Green agreement permitting the digging of the channel across Clark's lot was not in writing. II. The Green-Brown agreement was not in writing. A. I only B. II only C. Both I and II D. Neither I nor II  
   Note: The query is a legal question that references specific agreements and parties mentioned in the provided text. The question is context-dependent as it relies on the details of the agreements between Green, Brown, and Clark. Without the or...
3. `type=document_specific` `split=n/a`  
   Query: Gyro, an expert in lifting and emplacing equipment atop tall buildings, contracted in a signed writing to lift and emplace certain air-conditioning equipment atop Tower's building. An exculpatory clause in the contract provided that Gyro would not be liable for any physical damage to Tower's building occurring during installation of the air-conditioning equipment. There was also a clause providing for per diem damages if Gyro did not complete performance by a specified date and a clause providing that "time is of the essence." Another clause provided that any subsequent agreement for extra work under the contract must be in writing and signed by both parties. With ample time remaining under the contract for commencement and completion of his performance, Gyro notified Tower that he was selling his business to Copter, who was equally expert in lifting and emplacing equipment atop tall buildings, and that Copter had agreed to "take over the Gyro-Tower contract." If Tower refuses to accept Copter's services, which of the following clauses in the GyroTower contract will best support Tower's contention that Gyro's duties under the contract were not delegable without Tower's consent? A. The exculpatory clause. B. The liquidated-damage clause. C. The "time is of the essence" clause. D. The extra-work clause.  
   Note: The query is dependent on the specific content of the Gyro-Tower contract and the clauses mentioned within it. Without the context of the contract, the question cannot be answered, indicating a clear dependency on the original document.
4. `type=case_study` `split=n/a`  
   Query: Alex and Betty, who were cousins, acquired title in fee simple to Blackacre, as equal tenants in common, by inheritance from Angela, their aunt. During the last 15 years of her lifetime, Angela allowed Alex to occupy an apartment in the house on Blackacre, to rent the other apartment in the house to various tenants, and to retain the rent. Alex made no payments to Angela; and since Angela's death 7 years ago, he has made no payments to Betty. For those 22 years, Alex has paid the real estate taxes on Blackacre, kept the building on Blackacre insured, and maintained the building. At all times, Betty has lived in a distant city and has never had anything to do with Angela, Alex, or Blackacre. Recently, Betty needed money for the operation of her business and demanded that Alex join her in selling Blackacre. Alex refused. The period of time to acquire title by adverse possession in the jurisdiction is 10 years. There is no other applicable statute. Betty brought an appropriate action against Alex for partition. Alex asserted all available defenses and counterclaims. In that action, the court should A. deny partition and find that title has vested in Alex by adverse possession. B. deny partition, confirm the tenancy in common, but require an accounting to determine if either Betty or Alex is indebted to the other on account of the rental payment, taxes, insurance premiums, and maintenance costs. C. grant partition and require, as an adjustment, an accounting to determine if either Betty or Alex is indebted to the other on account of the rental payments, taxes, insurance premiums, and maintenance costs. D. grant partition to Betty and Alex as equal owners, but without an accounting.  
   Note: The query is a legal case study and requires specific details from the provided text to understand the context and the legal principles involved. The question is not context-independent as it depends on the details of the case and the le...
5. `type=specific_information` `split=n/a`  
   Query: Ohner and Planner signed a detailed writing in which Planner, a landscape architect, agreed to landscape and replant Ohner's residential property in accordance with a design prepared by Planner and incorporated in the writing. Ohner agreed to pay $10,000 for the work upon its completion. Ohner's spouse was not a party to the agreement, and had no ownership interest in the premises. For this question only, assume the following facts. Shortly before the agreement was signed, Ohner and Planner orally agreed that the writing would not become binding on either party unless Ohner's spouse should approve the landscaping design. If Ohner's spouse disapproves the design and Ohner refuses to allow Planner to proceed with the work, is evidence of the oral agreement admissible in Planner's action against Ohner for breach of contract? A. Yes, because the oral agreement required approval by a third party. B. Yes, because the evidence shows that the writing was intended to take effect only if the approval occurred. C. No, because the parol evidence rule bars evidence of a prior oral agreement even if the latter is consistent with the terms of a partial integration. D. No, because the prior oral agreement contradicted the writing by making the parties' duties conditional.  
   Note: The query is a legal question that references specific individuals, an agreement, and a legal context. It depends on the details provided in the query and cannot be understood without them. The question is not context-independent as it r...
6. `type=document_specific` `split=n/a`  
   Query: Defendant was prosecuted for bankruptcy fraud. Defendant's wife, now deceased, had testified adversely to Defendant during earlier bankruptcy proceedings that involved similar issues. Although the wife had been crossexamined, no serious effort was made to challenge her credibility despite the availability of significant impeachment information. At the fraud trial, the prosecutor offers into evidence the testimony given by Defendant's wife at the bankruptcy proceeding. This evidence should be A. admitted, under the hearsay exception for former testimony. B. admitted, because it is a statement by a person identified with a party. C. excluded, because it is hearsay not within any exception. D. excluded, because Defendant has the right to prevent use of his spouse's testimony against him in a criminal case.  
   Note: The query is a legal case scenario and requires specific context from the provided text to understand the details of the case. The question itself is not context-independent as it relies on the information given in the text to make sense...
7. `type=statute_reference` `split=n/a`  
   Query: A statute of the state of East Dakota requires each insurance company that offers burglary insurance policies in the state to charge a uniform rate for such insurance to all of its customers residing within the same county in that state. So long as it complies with this requirement, a company is free to charge whatever rate the market will bear for its burglary insurance policies. An insurance company located in the state of East Dakota files suit in federal district court against appropriate East Dakota state officials to challenge this statute on constitutional grounds. The insurance company wishes to charge customers residing within the same county in East Dakota rates for burglary insurance policies that will vary because they would be based on the specific nature of the customer's business, on its precise location, and on its past claims record. In this suit, the court should A. hold the statute unconstitutional, because the statute deprives the insurance company of its liberty or property without due process of law. B. hold the statute unconstitutional, because the statute imposes an undue burden on interstate commerce. C. hold the statute constitutional, because the statute is a reasonable exercise of the state's police power. D. abstain from ruling on the merits of this case until the state courts have had an opportunity to pass on the constitutionality of this state statute.  
   Note: The query is context-dependent as it refers to a specific statute, state, and legal case. The question assumes the existence of the statute and the legal context provided in the passage. Without this context, the question does not make s...
8. `type=document_specific` `split=n/a`  
   Query: Thirty years ago Able, the then-record owner of Greenacre, a lot contiguous to Blueacre, in fee simple, executed and delivered to Baker an instrument in writing which was denominated "Deed of Conveyance." In pertinent part it read, "Able does grant to Baker and her heirs and assigns a right-of-way for egress and ingress to Blueacre." If the quoted provision was sufficient to create an interest in land, the instrument met all other requirements for a valid grant. Baker held record title in fee simple to Blueacre, which adjoined Greenacre. Twelve years ago Charlie succeeded to Able's title in fee simple in Greenacre and seven years ago Dorcas succeeded to Baker's title in fee simple in Blueacre by a deed which made no mention of a right-of-way or driveway. At the time Dorcas took title, there existed a driveway across Greenacre which showed evidence that it had been used regularly to travel between Main Road, a public road, and Blueacre. Blueacre did have frontage on Side Road, another public road, but this means of access was seldom used because it was not as convenient to the dwelling situated on Blueacre as was Main Road. The driveway originally was established by Baker. Dorcas has regularly used the driveway since acquiring title. The period of time required to acquire rights by prescription in the jurisdiction is ten years. Six months ago Charlie notified Dorcas that Charlie planned to develop a portion of Greenacre as a residential subdivision and that Dorcas should cease any use of the driveway. After some negotiations, Charlie offered to permit Dorcas to construct another driveway to connect with the streets of the proposed subdivision. Dorcas declined this offer on the ground that travel from Blueacre to Main Road would be more circuitous. Dorcas brought an appropriate action against Charlie to obtain a definitive adjudication of the respective rights of Dorcas and Charlie. In such lawsuit Charlie relied upon the defense that the location of the easement created by the grant from Able to Baker was governed by reasonableness and that Charlie's proposed solution was reasonable. Charlie's defense should A. fail, because the location had been established by the acts of Baker and Able. B. fail, because the location of the easement had been fixed by prescription. C. prevail, because the reasonableness of Charlie's proposal was established by Dorcas's refusal to suggest any alternative location. D. prevail, because the servient owner is entitled to select the location of a right- of-way if the grant fails to identify its location.  
   Note: The query is a legal case study and requires specific details from the provided text to understand the context and the legal principles involved. The question itself does not make sense without the original document, as it relies on the ...
9. `type=specific_individuals_and_entities` `split=n/a`  
   Query: Johnson and Tenfliel owned Brownacre as joint tenants with the right of survivorship. Johnson executed a mortgage on Brownacre to Lowden in order to secure a loan. Subsequently, but before the indebtedness was paid to Lowden, Johnson died intestate with Stokes as her only heir at law. The jurisdiction in which Brownacre is located recognizes the title theory of mortgages. In an appropriate action, the court should determine that title to Brownacre is vested. A. in Tenniel, with the entire interest subject to the mortgage B. In Tenniel, free and clear of the mortgage C. half in Tenniel, free of the mortgage, and half in Stokes subject to the mortgage D. half in Tenniel and half in Stokes, with both subject to the mortgage  
   Note: The query is context-dependent as it refers to specific individuals (Johnson, Tenfliel, Lowden, Stokes), legal entities (Brownacre), and a mortgage transaction. The question assumes knowledge of the situation described in the provided te...
10. `type=case_specific` `split=n/a`  
   Query: Davidson and Smythe were charged with burglary of a warehouse. They were tried separately. At Davidson's trial, Smythe testified that he saw Davidson commit the burglary. While Smythe is still subject to recall as a witness, Davidson calls Smythe's cellmate, Walton, to testify that Smythe said, "I broke into the warehouse alone because Davidson was too drunk to help." This evidence of Smythe's statement is A. admissible as a declaration against penal interest. B. admissible as a prior inconsistent statement. C. inadmissible, because it is hearsay not within any exception. D. inadmissible, because the statement is not clearly corroborated.  
   Note: The query is a legal question that references specific individuals and events mentioned in the provided text. The question is context-dependent as it relies on the details of the case described. Without the context of the case, the quest...
11. `type=case_specific` `split=n/a`  
   Query: In an action to recover for personal injuries arising out of an automobile accident, Plaintiff calls Bystander to testify. Claiming the privilege against self-incrimination, Bystander refuses to answer a question as to whether she was at the scene of the accident. Plaintiff moves that Bystander be ordered to answer the question. The judge should allow Bystander to remain silent only if A. the judge is convinced that she will incriminate herself B. there is clear and convincing evidence that she will incriminate herself C. there is a preponderance of evidence that she will incriminate herself D. the judge believes that there is some reasonable possibility that she will incriminate herself  
   Note: The query is a legal case scenario and requires understanding of legal principles and the context of the case. It depends on the specific details of the case and the legal concepts involved, making it context-dependent.
12. `type=document_specific` `split=n/a`  
   Query: Olin owned Blueacre, a valuable tract of land located in York County. Olin executed a document in the form of a warranty deed of Blueacre, which was regular in all respects except that the only language designating the grantees in each of the granting and habendum clauses was: "The leaders of all the Protestant Churches in York County." The instrument was acknowledged as required by statute and promptly and properly recorded. Olin told his lawyer, but no one else, that he had made the conveyance as he did because he abhorred sectarianism in the Protestant movement and because he thought that the leaders would devote the asset to lessening sectarianism. Olin died suddenly and unexpectedly a week later, leaving a will that bequeathed and devised his entire estate to Plum. After probate of the will became final and the administration on Olin's estate was closed, Plum instituted an appropriate action to quiet title to Blueacre and properly served as defendant each Protestant church situated in the county. The only evidence introduced consisted of the chain of title under which Olin held, the probated will, the recorded deed, the fact that no person knew about the deed except Olin and his lawyer, and the conversation Olin had with his lawyer described above. In such action, judgment should be for A. Plum, because there is inadequate identification of grantees in the deed. B. Plum, because the state of the evidence would not support a finding of delivery of the deed. C. the defendants, because a deed is prima facie valid until rebutted. D. the defendants, because recording established delivery prima facie until rebutted.  
   Note: The query is context-dependent as it references specific details from the provided text, such as 'Blueacre', 'York County', 'Protestant Churches', and 'Plum'. The question relies on the information given in the text to make sense and can...

</details>

## bioasq

- 源数据集名：`bioasq_qa_query_routing_v1`
- 边界说明：用于 query routing 的生物医学文献问答子集，要求 query 同时暴露生医实体/疾病语义与生医问答任务形态
- 最终通过：`931`
- 未通过 judgments：`28`
- 聚类数：`949`
- `selected/cluster = 0.981`
- 失败类型 Top-5：`specific_entity:5, document_specific_reference:3, implicit_subject:2, specific_document_content:2, experiment_condition:2`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: Which syndrome is associated to SAMHD1 gene mutations?  
   Note: 问题明确询问与SAMHD1基因突变相关的综合症，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
2. `type=none` `split=train`  
   Query: What is the function of the protein encoded by the gene PABPC4?  
   Note: 问题明确指出了基因PABPC4，询问其编码蛋白的功能，不依赖于特定文档或上下文信息，因此可以独立成立。
3. `type=none` `split=train`  
   Query: Which histone modifications are associated with Polycomb group (PcG) proteins?  
   Note: 问题明确询问与Polycomb group (PcG)蛋白相关的组蛋白修饰，不依赖于特定文档或上下文，因此可以独立成立。
4. `type=none` `split=train`  
   Query: Oxantel is used for periodontitis treatment. How does it work?  
   Note: 问题询问了Oxantel在牙周炎治疗中的工作原理，该问题不依赖于特定文档或上下文，是一个独立成立的问题。
5. `type=none` `split=train`  
   Query: Borden classification is used for which disease?  
   Note: 问题明确询问Borden分类的应用疾病，不涉及任何特定文档或上下文，因此问题本身独立成立。
6. `type=none` `split=train`  
   Query: What is the mode of inheritance of nemaline myopathy?  
   Note: 问题明确询问了某种疾病的遗传模式，不涉及任何特定文档或上下文，因此可以独立成立。
7. `type=none` `split=train`  
   Query: What are the treatments of choice for GIST (gastrointestinal stromal tumor)?  
   Note: 问题明确询问GIST（胃肠道间质瘤）的治疗方法，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
8. `type=none` `split=train`  
   Query: At which kind of individuals is pharmacological treatment of subclinical hypothyroidism effective in reducing cardiovascular events?  
   Note: 问题询问的是药物治疗亚临床甲状腺功能减退在哪些个体中有效，这是一个关于医学治疗有效性的问题，不依赖于特定文档或上下文。
9. `type=none` `split=train`  
   Query: What is the outcome of TAF10 interacting with the GATA1 transcription factor?  
   Note: 问题明确指出了TAF10和GATA1转录因子之间的相互作用，这是一个具体的科学问题，不依赖于任何特定的文档或上下文。
10. `type=none` `split=train`  
   Query: Pridopidine has been tested for treatment of which disorder?  
   Note: 问题明确询问了pridopidine的测试用途，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
11. `type=none` `split=train`  
   Query: Which algorithm has been developed for prediction of protein subcellular localization using deep learning?  
   Note: 问题明确询问使用深度学习预测蛋白质亚细胞定位的算法，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
12. `type=none` `split=train`  
   Query: Which amino acid residue appears mutated in most of the cases reported with cadasil syndrome?  
   Note: 问题询问的是与cadasil综合征相关的突变氨基酸残基，这是一个具体的科学问题，不依赖于特定的文档或上下文。
13. `type=none` `split=train`  
   Query: Which molecule is targeted by a monoclonal antibody Mepolizumab?  
   Note: 问题明确询问了特定分子与单克隆抗体Mepolizumab的关系，不依赖于任何特定文档或上下文信息，因此可以独立成立。
14. `type=none` `split=train`  
   Query: Which multiple kinase inhibitors are used in cancer therapy?  
   Note: 问题询问的是癌症治疗中使用的多种激酶抑制剂，这是一个明确的科学主题，不依赖于任何特定的文档或上下文。
15. `type=none` `split=train`  
   Query: Which factors are considered in the ABCD2 score?  
   Note: 问题询问的是ABCD2评分的考虑因素，这是一个具体且明确的问题，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
16. `type=none` `split=train`  
   Query: Which drug is benserazide usually co-administered with?  
   Note: 问题询问的是benserazide通常与哪种药物合用，这个问题不依赖于任何特定的文档或上下文，因此可以独立成立。
17. `type=none` `split=train`  
   Query: What are the mobile applications fields of use for patients ?  
   Note: 问题询问的是移动应用程序在患者中的使用领域，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
18. `type=none` `split=train`  
   Query: Entresto is composed of which two drugs?  
   Note: 问题明确询问Entresto的成分，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
19. `type=none` `split=train`  
   Query: What is the target of the drug remdesivir?  
   Note: 问题询问的是药物remdesivir的目标，这是一个具体的科学问题，不依赖于任何特定的文档或上下文。
20. `type=none` `split=train`  
   Query: How are induced pluripotent stem cells used in the study and treatment of cardiovascular diseases?  
   Note: 问题明确询问了诱导多能干细胞在心血管疾病研究和治疗中的应用，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
21. `type=none` `split=train`  
   Query: Which scales are recommended by the American Heart Association for depression screening in cardiovascular patients?  
   Note: 问题明确指出了推荐方（美国心脏协会）和推荐内容（抑郁筛查量表），不依赖于特定文档或上下文，因此可以独立成立。
22. `type=none` `split=train`  
   Query: What is the target of the drug Olaparib?  
   Note: 问题明确询问药物Olaparib的目标，不涉及任何特定文档或上下文，因此可以独立成立。
23. `type=none` `split=train`  
   Query: What are the computational methods for the prediction of beta-barrel transmembrane proteins?  
   Note: 问题明确询问预测β-桶状跨膜蛋白的计算方法，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
24. `type=none` `split=train`  
   Query: What is the function of the HSJ1 proteins?  
   Note: 问题明确询问HSJ1蛋白的功能，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
25. `type=none` `split=train`  
   Query: Givosiran is used for treatment of which disease?  
   Note: 问题明确询问Givosiran的用途，即治疗哪种疾病，不依赖于任何特定的文档或上下文信息，因此可以独立成立。
26. `type=none` `split=train`  
   Query: What is the role of STAG1/STAG2 proteins in differentiation?  
   Note: 问题明确询问了STAG1/STAG2蛋白在分化过程中的作用，不涉及任何特定文档或上下文，因此可以独立成立。
27. `type=none` `split=train`  
   Query: Selexipag is used for which disease?  
   Note: 问题直接询问Selexipag的用途，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
28. `type=none` `split=train`  
   Query: Which is the major RNA editing enzyme in Drosophila melanogaster?  
   Note: 问题明确询问了果蝇黑腹果蝇中的主要RNA编辑酶，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
29. `type=none` `split=train`  
   Query: List symptoms of Meigs' Syndrome.  
   Note: 问题明确询问Meigs' Syndrome的症状，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
30. `type=none` `split=train`  
   Query: What is the gene ABCG1 encoding?  
   Note: 问题明确指出了要查询的基因名称，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
31. `type=none` `split=train`  
   Query: Which are the mains risk factors of metabolic syndrome?  
   Note: 问题询问的是代谢综合征的主要风险因素，这是一个医学和健康相关的问题，其内容是客观存在的，不依赖于特定的文档或上下文。
32. `type=none` `split=train`  
   Query: As of 2019, what type of cancer is commonly associated with ionizing radiation  
   Note: 问题明确指出了时间（2019年）和条件（与电离辐射相关），讨论的癌症类型是客观存在的，不依赖于特定文档或上下文。
33. `type=none` `split=train`  
   Query: List causative genes for autosomal recessive forms of monogenic Parkinson's disease  
   Note: 问题明确要求列出特定疾病的致病基因，不涉及任何特定文档或上下文信息，因此可以独立成立。
34. `type=none` `split=train`  
   Query: What are the phenotypic features of the autosomal dominant, development disease, Noonans syndrome  
   Note: The query specifies a genetic condition (Noonans syndrome) and asks for its phenotypic features. The question is clear and does not require any specific document or context to make sense. It is an objective question that can be answered ...
35. `type=none` `split=train`  
   Query: How many and which are the different isoforms for the ryanodine receptor?  
   Note: 问题询问特定蛋白质（ryanodine receptor）的异构体数量和种类，不依赖于特定文档或上下文，因此可以独立成立。
36. `type=none` `split=train`  
   Query: Which proteins remove H2A.Z in the yeast Saccharomyces cerevisiae?  
   Note: 问题明确指出了研究对象（酵母Saccharomyces cerevisiae）和需要识别的蛋白质（去除H2A.Z的蛋白质），不依赖于特定文档或上下文信息，因此可以独立成立。
37. `type=none` `split=train`  
   Query: Is the enzyme ERAP2 associated with the disease birdshot chorioretinopathy?  
   Note: 问题明确指出了酶ERAP2和疾病鸟shot chorioretinopathy，这两个实体在问题中已经足够明确，不依赖于任何特定的文档或上下文。
38. `type=none` `split=train`  
   Query: Are CpG islands located close to housekeeping genes?  
   Note: 问题中的实体CpG islands和housekeeping genes在生物学领域有明确的定义，不依赖于特定文档或上下文。问题本身独立成立，不依赖原始文档。
39. `type=none` `split=train`  
   Query: Which diseases are associated with Alu element insertion?  
   Note: 问题明确询问与Alu元素插入相关的疾病，不涉及特定文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
40. `type=none` `split=train`  
   Query: Which bone protein is used in archaelogy for dating and species identification?  
   Note: 问题明确询问了在考古学中用于定年和物种识别的骨骼蛋白，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
41. `type=none` `split=train`  
   Query: Are optogenetics tools used in the study and treatment of epilepsy?  
   Note: 问题明确询问了optogenetics tools在癫痫研究和治疗中的应用情况，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
42. `type=none` `split=train`  
   Query: Does Axitinib prolong survival of Pancreatic Cancer patients?  
   Note: 问题明确询问了Axitinib对胰腺癌患者生存期的影响，不涉及任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
43. `type=none` `split=train`  
   Query: Which disease the skin condition Necrobiosis lipoidica diabeticorum is associated to?  
   Note: 问题明确询问Necrobiosis lipoidica diabeticorum与哪种疾病相关联，不依赖于特定文档或上下文信息，因此可以独立成立。
44. `type=none` `split=train`  
   Query: What are the main clinical components of the brain death exam?  
   Note: 问题明确询问脑死亡检查的主要临床组成部分，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
45. `type=none` `split=train`  
   Query: What are TAMs in cancer therapy?  
   Note: 问题询问TAMs在癌症治疗中的含义，TAMs是一个专业术语，其含义不依赖于特定文档或上下文，因此问题本身独立成立。
46. `type=none` `split=train`  
   Query: How are immediate early genes (IEG) defined?  
   Note: 问题明确询问了‘immediate early genes (IEG)’的定义，这是一个科学术语，其定义不依赖于特定文档或上下文，因此问题本身独立成立。
47. `type=none` `split=train`  
   Query: List monoclonal antibodies included in the REGEN-COV.  
   Note: 问题明确要求列出REGEN-COV中包含的单克隆抗体，不依赖于特定文档或上下文信息，因此可以独立成立。
48. `type=none` `split=train`  
   Query: Which human disease is experimental autoimmune encephalomyelitis (EAE) model for?  
   Note: 问题明确询问了实验性自身免疫性脑脊髓炎（EAE）模型对应的人类疾病，不依赖于特定文档或上下文信息，因此可以独立成立。
49. `type=none` `split=train`  
   Query: Which enzyme is inhibited by Orteronel?  
   Note: 问题询问Orteronel抑制的酶，这是一个具体的科学问题，不依赖于任何特定的文档或上下文。
50. `type=none` `split=train`  
   Query: Does radiotherapy for prostate cancer increase bladder cancer risk?  
   Note: 问题明确提出了两种治疗方式（放疗和前列腺癌）以及一个潜在的风险（膀胱癌风险），不依赖于特定文档或上下文信息，因此可以独立成立。
51. `type=none` `split=train`  
   Query: What is the function of the Spt6 gene in yeast?  
   Note: 问题明确指出了基因名称和生物体，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
52. `type=none` `split=train`  
   Query: What are the main clinical characteristics of Pendred syndrome?  
   Note: 问题明确询问Pendred综合征的主要临床特征，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
53. `type=none` `split=train`  
   Query: Please list 3 diseases associated with the PIEZO2 gene.  
   Note: 问题明确要求列出与PIEZO2基因相关的三种疾病，不依赖于特定文档或上下文信息，因此可以独立成立。
54. `type=none` `split=train`  
   Query: Which enzyme is deficient in Krabbe disease?  
   Note: 问题明确询问Krabbe疾病中缺乏的酶，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
55. `type=none` `split=train`  
   Query: What is the name of the stem loop present in the 3' end of genes encoding for selenoproteins?  
   Note: 问题明确指出了要寻找的特定结构（stem loop）和其位置（3' end of genes encoding for selenoproteins），不依赖于任何特定文档或上下文。
56. `type=none` `split=train`  
   Query: What is the first line treatment for sarcoidosis?  
   Note: 问题询问的是一种疾病的初始治疗方法，这是一个医学问题，其内容独立于任何特定文档，因此即使没有原始文档，问题本身仍然有意义。
57. `type=none` `split=train`  
   Query: What is the mode of action of the drug Prolia?  
   Note: The query is specific and asks for the mode of action of a drug, which is an objective piece of information. It does not depend on any local references within a document.
58. `type=none` `split=train`  
   Query: Which diseases are involved in the severe cutaneous reactions (SCAR) spectrum?  
   Note: 问题明确询问与严重皮肤反应（SCAR）谱相关的疾病，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
59. `type=none` `split=train`  
   Query: Which autophagy pathway is trigered by the KFERQ motif of cytosolic proteins?  
   Note: 问题询问的是关于KFERQ motif触发的自噬途径，这是一个具体的生物学问题，不依赖于任何特定的文档或上下文。
60. `type=none` `split=train`  
   Query: What is small-activating RNA?  
   Note: 问题明确询问了small-activating RNA的定义或相关信息，不涉及任何特定文档或上下文，因此可以独立成立。
61. `type=none` `split=train`  
   Query: Which drug is the first oral ghrelin receptor inverse agonist to be profiled in healthy subjects?  
   Note: 问题明确指出了药物类型和测试对象，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
62. `type=none` `split=train`  
   Query: What is the prognostic role of thyroid hormone in patients with heart failure?  
   Note: 问题明确询问甲状腺激素在心力衰竭患者中的预后作用，不涉及特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
63. `type=none` `split=train`  
   Query: The protein NONO forms heterodimers. With which proteins?  
   Note: 问题明确询问了蛋白质NONO形成异源二聚体的蛋白质种类，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
64. `type=none` `split=train`  
   Query: Do U6-associated proteins Lsm4 and Lsm6 interact with SMN?  
   Note: 问题明确指出了蛋白质Lsm4和Lsm6以及SMN，这些问题和实体在科学文献中是明确的，不依赖于特定文档。
65. `type=none` `split=train`  
   Query: Are Spinal Intradural Primary Malignant Peripheral Nerve Sheath Tumors(MPNST) rare in neurofibromatosis patients?  
   Note: 问题中的实体（Spinal Intradural Primary Malignant Peripheral Nerve Sheath Tumors 和 neurofibromatosis）和关系（是否罕见）都明确，不依赖当前文档、表格或文档编号；即使不给原始材料，这仍然是一个客观成立的问题。
66. `type=none` `split=train`  
   Query: Which gene is required for the efficient function of clopidogrel?  
   Note: 问题询问的是特定药物 clopidogrel 的必要基因，这是一个具体的科学问题，不依赖于任何特定的文档或上下文。
67. `type=none` `split=train`  
   Query: What is known about the PYHIN proteins?  
   Note: 问题明确询问关于PYHIN蛋白的知识，没有依赖特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
68. `type=none` `split=train`  
   Query: List scaffold proteins of the ERK signaling pathway.  
   Note: 问题要求列出ERK信号通路中的支架蛋白，该问题不依赖于特定文档或上下文，因为ERK信号通路及其支架蛋白是生物学中的已知概念。
69. `type=none` `split=train`  
   Query: Which phase III clinical trials for rheumatoid arthritis involve baricitinib? (November 2017)  
   Note: 问题明确指出了疾病（rheumatoid arthritis）和药物（baricitinib），以及临床试验的阶段（phase III）。虽然时间（November 2017）提供了上下文，但问题本身不依赖于特定文档或表格，因此可以独立成立。
70. `type=none` `split=train`  
   Query: What disease is associated with a Malar rash?  
   Note: 问题明确询问与疟疹相关的疾病，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
71. `type=none` `split=train`  
   Query: What is known about autosomal dominant Alzheimer’s disease?  
   Note: 问题明确询问关于自发性阿尔茨海默病的已知信息，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
72. `type=none` `split=train`  
   Query: Which factors are inhibited by Abelacimab?  
   Note: 问题询问的是特定药物Abelacimab抑制的因素，这个问题不依赖于任何特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
73. `type=none` `split=train`  
   Query: Which drugs were tested in the candor trial?  
   Note: 问题明确询问了在candor试验中测试的药物，没有使用任何文档或上下文相关的指代，因此即使没有原始文档，问题本身仍然成立。
74. `type=none` `split=train`  
   Query: Which miRNA is targeted by SRY/Sox9?  
   Note: 问题明确指出了要寻找的miRNA和其对应的基因SRY/Sox9，不依赖于特定文档或上下文信息，因此可以独立成立。
75. `type=none` `split=train`  
   Query: Please list 3 drugs that have EGFR as their primary target.  
   Note: 问题明确要求列出以EGFR为主要靶点的三种药物，不涉及特定文档或上下文，因此问题独立成立。
76. `type=none` `split=train`  
   Query: Does TUC.338 inhibit colorectal cancer?  
   Note: 问题明确询问TUC.338对结直肠癌的影响，不涉及任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
77. `type=none` `split=train`  
   Query: Glecaprevir and Pibrentasvir are used for tratment of which disease?  
   Note: 问题明确指出了药物名称，并询问其治疗疾病，不依赖于特定文档或上下文信息，因此可以独立成立。
78. `type=none` `split=train`  
   Query: What is the link between HOT regions and RNA polymerase recruitment?  
   Note: 问题涉及科学概念和关系，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
79. `type=none` `split=train`  
   Query: Which drugs are included in the VIFUP regimen for breast cancer?  
   Note: 问题明确询问VIFUP方案中包含的药物，不依赖于特定文档中的内容，因此即使没有原始文档，问题本身仍然成立。
80. `type=none` `split=train`  
   Query: Which are the most frequent syndromes associated with inherited bone marrow failure?  
   Note: 问题明确询问与遗传性骨髓衰竭症最频繁相关的综合征，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
81. `type=none` `split=train`  
   Query: Are DNA methylation maps applicable to the diagnosis of non-small-cell lung carcinomas?  
   Note: 问题涉及DNA甲基化图谱在非小细胞肺癌诊断中的应用，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
82. `type=none` `split=train`  
   Query: In which diseases have electronic patient diaries been applied ?  
   Note: 问题明确询问电子病患日记的应用疾病，不涉及具体文档或局部指代，因此即使没有原始文档，问题本身仍然成立。
83. `type=none` `split=train`  
   Query: Which drugs are included in the CABENUVA pill?  
   Note: 问题明确询问CABENUVA药片中包含的药物，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
84. `type=none` `split=train`  
   Query: Which disease is associated with X-linked recessive TLR7 deficiency?  
   Note: 问题明确询问与X连锁隐性TLR7缺陷相关的疾病，不依赖于特定文档或上下文信息，因此可以独立成立。
85. `type=none` `split=train`  
   Query: Which method for subsampling of NGS reads requires only gene counts?  
   Note: 问题明确询问特定方法，不涉及任何文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
86. `type=none` `split=train`  
   Query: Cushing's disease is associated with a tumor in what part of the body?  
   Note: 问题明确询问Cushing's disease与身体哪个部位的肿瘤相关联，不依赖于特定文档或上下文信息，因此可以独立成立。
87. `type=none` `split=train`  
   Query: What is the physiological role of LKB1 involved in Peutz-Jeghers syndrome?  
   Note: 问题明确指出了LKB1和Peutz-Jeghers综合征，这两个实体在医学领域有明确的定义和联系，不依赖于特定文档。
88. `type=none` `split=train`  
   Query: Is Netrin-1 a secreted protein?  
   Note: 问题直接询问Netrin-1是否为分泌蛋白，这是一个生物学上的客观问题，不依赖于任何特定文档或上下文。
89. `type=none` `split=train`  
   Query: List signs of patients with biallelic variants in KARS1  
   Note: 问题明确指出了需要列出的对象（KARS1基因中双等位变异的患者的症状），不依赖于特定文档或上下文，因此可以独立成立。
90. `type=none` `split=train`  
   Query: Which disease is associated with DNAJB1-PRKACA fusion gene?  
   Note: 问题明确指出了DNAJB1-PRKACA融合基因，询问与之相关的疾病，不依赖于特定文档或上下文信息，因此问题本身独立成立。
91. `type=none` `split=train`  
   Query: How does TNF affect thyroid hormone receptors?  
   Note: 问题明确询问TNF对甲状腺激素受体的作用，不涉及任何特定文档或上下文，因此可以独立成立。
92. `type=none` `split=train`  
   Query: What is the chromosomal location of the LDL receptor gene associated with autosomal dominant Familial Hypercholesterolemia?  
   Note: 问题明确指出了要查询的基因和疾病类型，不依赖于特定文档或上下文信息，因此可以独立成立。
93. `type=none` `split=train`  
   Query: Are deletions of chromosomal regulatory boundaries associated with congenital disease?  
   Note: 问题涉及染色体调控边界与先天性疾病的关联，讨论对象明确，不依赖特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
94. `type=none` `split=train`  
   Query: Which histone mutation is associated with gliomas?  
   Note: 问题明确询问与胶质瘤相关的组蛋白突变，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
95. `type=none` `split=train`  
   Query: What does the human IVIG treatment for Alzheimer's disease contain?  
   Note: 问题询问的是人类针对阿尔茨海默病的IVIG治疗包含的内容，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
96. `type=none` `split=train`  
   Query: What is the function of the Nup153 protein?  
   Note: 问题明确询问Nup153蛋白的功能，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
97. `type=none` `split=train`  
   Query: Are the major royal jelly proteins similar to the yellow proteins?  
   Note: 问题中的比较对象（major royal jelly proteins 和 yellow proteins）明确，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
98. `type=none` `split=train`  
   Query: Which signaling pathway is activating the dishevelled proteins?  
   Note: 问题询问的是特定蛋白质的激活信号通路，该问题不依赖于任何特定的文档或上下文，因此可以独立成立。
99. `type=none` `split=train`  
   Query: Which receptor is blocked by Finerenone?  
   Note: 问题明确询问Finerenone所阻断的受体，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
100. `type=none` `split=train`  
   Query: What is known about aberrant proteolytic activity in disease?  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=specific_interaction` `split=n/a`  
   Query: Which protein has been found to interact with phospholamban (PLN) and is also an anti-apoptotic protein?  
   Note: 问题依赖于特定蛋白质磷脂酸肌醇（PLN）和抗细胞凋亡蛋白的相互作用，这是一个特定的科学问题，需要依赖原始文档中的信息才能回答，因此问题本身不独立成立。
2. `type=specific_entity` `split=n/a`  
   Query: Which is the catalytic activity of the protein encoded by the gene KMT2C?  
   Note: 问题依赖于特定基因KMT2C的催化活性信息，该信息需要从原始文档中获取，因此问题本身在脱离文档的情况下无法成立。
3. `type=cellular_context` `split=n/a`  
   Query: Where in the cell does the proteins S100A4 and p53 interact ?  
   Note: 问题中的蛋白质名称明确，但缺乏上下文信息，无法确定细胞类型或具体细胞部位，因此问题本身不独立成立。
4. `type=specific_document_content` `split=n/a`  
   Query: For which type of cancer can uc.189 be used as a potential prognostic biomarker?  
   Note: 问题中提到的 'uc.189' 和 'potential prognostic biomarker' 是明确的科学术语，但问题依赖于 'which type of cancer' 的具体信息，这需要依赖原始文档才能确定。因此，问题本身在脱离文档后不成立。
5. `type=document_specific_reference` `split=n/a`  
   Query: Treatment of which disease was studied in the Gore REDUCE Clinical Study?  
   Note: 问题明确指出了Gore REDUCE Clinical Study，但没有提供具体疾病名称，因此需要依赖原始文档来确定具体研究的是哪种疾病。
6. `type=date_reference` `split=n/a`  
   Query: What is the price of KYMRIAH treatment in 2019?  
   Note: 问题中的“KYMRIAH treatment”是一个具体的实体，但“2019”的年份信息可能需要依赖原始文档来确认具体价格，因此问题可能部分依赖上下文。
7. `type=gene_reference` `split=n/a`  
   Query: What receptor is associated with the protein encoded by the Spätzle gene?  
   Note: 问题明确指出了Spätzle基因编码的蛋白质，但没有提供足够的信息来确定与之相关的受体。这需要依赖原始文档中的具体信息来回答，因此问题本身不独立成立。
8. `type=database_reference` `split=n/a`  
   Query: A common problem in proteomics is the contamination of samples with exogenous proteins (often from other species). These proteins can be found in specific databases. List some contaminants.  
   Note: 问题中提到了‘specific databases’和‘contaminants’，但没有具体指明是哪个数据库或具体是哪些污染物，因此需要依赖原始文档才能确定具体信息。
9. `type=specific_effect` `split=n/a`  
   Query: What are the molecular and cellular effects of LB-100 on ovarian carcinoma cells following cisplatin treatment?  
   Note: 问题明确指出了LB-100和卵巢癌细胞在顺铂治疗后的分子和细胞效应，但没有提供足够的信息来独立判断这些效应，因此需要依赖原始文档中的具体内容。
10. `type=specific_information` `split=n/a`  
   Query: What is the color of the protein Ranasmurfin?  
   Note: 问题中的蛋白质名称明确，但颜色信息可能需要依赖特定文档或研究才能确定。如果问题要求提供特定文档中的信息，则问题不独立成立。
11. `type=experiment_condition` `split=n/a`  
   Query: Which endothelial cell migration pathways were modulated at the gene expression level by rHDL-apoE3?  
   Note: 问题依赖于特定的实验条件（rHDL-apoE3）和基因表达水平，这些条件在问题中已经明确给出，但如果没有原始文档，无法确定具体哪些内皮细胞迁移通路被调节，因此问题本身不独立成立。
12. `type=document_specific_reference` `split=n/a`  
   Query: A combination of which two drugs was tested in the IMbrave150 trial?  
   Note: 问题中提到了特定的临床试验名称（IMbrave150）和需要确定的药物组合，这表明问题依赖于特定文档中的信息，无法在没有原始文档的情况下独立成立。

</details>

## dochop_qa

- 源数据集名：`dochop_qa_qa_query_routing_v1`
- 边界说明：用于 query routing 的 science comparative-synthesis 剩余子集，要求 query 暴露科学语境下的比较、综合或机制解释需求，而不依赖把跨文档本身当作主边界
- 最终通过：`908`
- 未通过 judgments：`68`
- 聚类数：`960`
- `selected/cluster = 0.946`
- 失败类型 Top-5：`document_reference:28, specific_topic:7, document_specific_content:5, specific_study_reference:4, specific_entity:3`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: "How do the approaches for identifying genetic linkage in genome-wide studies compare to those for detecting disease loci in case-control association studies, specifically focusing on their effectiveness and limitations in mapping complex disease genes?"}  
   Note: 问题明确比较了两种研究方法，即基因组广域研究中的遗传连锁识别方法和病例对照关联研究中的疾病位点检测方法，并关注它们在映射复杂疾病基因方面的有效性和局限性。问题中没有使用任何依赖特定文档的指代，因此可以独立成立。
2. `type=none` `split=train`  
   Query: "How do the patterns of tumor recurrence in non-small cell lung cancer compare to the diagnostic challenges in distinguishing between reactive and malignant nodes using CT and MRI imaging, and what are the key similarities and differences in their respective roles in lung cancer management?"}  
   Note: 问题涉及多个独立主题，包括肿瘤复发模式、诊断挑战以及CT和MRI成像在肺癌管理中的作用。这些问题本身不依赖于特定文档或上下文，因此可以独立成立。
3. `type=none` `split=train`  
   Query: How do imaging individual microRNAs in single mammalian cells in situ and identifying conserved microRNAs in citrus differ in addressing gene regulation, and which approach is more effective in understanding cellular processes?  
   Note: 问题涉及比较两种不同的实验方法及其在基因调控中的应用，以及哪种方法更有效。这些问题不依赖于特定文档或上下文，因此可以独立成立。
4. `type=none` `split=train`  
   Query: How do the health disparities among Arab-Americans and the epigenetic regulation of DNA methyltransferase (DNMT) in lung cancer differ in addressing their respective issues, and which approach is more effective?  
   Note: 问题涉及两个不同的主题：阿拉伯裔美国人的健康差异和DNA甲基转移酶（DNMT）在肺癌中的表观遗传调控。这两个主题明确，不依赖于特定文档或上下文。问题询问这两个主题在解决其各自问题方面的差异以及哪种方法更有效，这些问题本身独立成立，不依赖原始文档。
5. `type=none` `split=train`  
   Query: "How does the use of serological and virological tests contribute to the management of hepatitis C virus (HCV infection in diagnosing infection, guiding treatment decisions and assessing the virological response to antiviral therapy, and what is its impact on patients with detectable HCV RNA and the need for systematic determination of the HCV genotype?"}  
   Note: 问题涉及多个方面，包括诊断、治疗决策、病毒学反应评估以及患者影响，这些问题都是基于HCV感染的一般知识，不依赖于特定文档或上下文。
6. `type=none` `split=train`  
   Query: "How does the linkage analysis approach that incorporates age of onset information compare to an association analysis approach that exploits linkage disequilibrium in identifying disease susceptibility genes for alcohol dependence, and what are the key similarities and differences in their findings?"}  
   Note: 问题涉及两种不同的分析方法及其在识别酒精依赖疾病易感基因方面的比较，以及它们的关键相似点和差异点。这些问题都是基于分析方法的定义和比较，不依赖于特定的文档或上下文信息。
7. `type=none` `split=train`  
   Query: "How does multiallelic set association contribute to identifying genetic variation responsible for complex diseases, and what is its impact on genetic analysis and gene discovery?"}}  
   Note: 问题涉及科学概念和过程，讨论对象明确，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
8. `type=none` `split=train`  
   Query: "What are the main challenges in assessing the combined efficacy of tiotropium and budesonide in treating chronic obstructive pulmonary disease what solutions exist to address these challenges, and how do these solutions help resolve the issues?"  
   Note: 问题涉及科学主题和假设，不依赖特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
9. `type=none` `split=train`  
   Query: How do variations in the IPO13 gene and mutations in the PHYB and HDA6 genes differ in addressing airway responsiveness and chromatin compaction in asthma and Arabidopsis thaliana, respectively, and which approach is more effective in their respective fields?  
   Note: 问题涉及具体的基因和科学主题，不依赖于特定文档或表格，问题本身独立成立，可以脱离原始文档进行判断。
10. `type=none` `split=train`  
   Query: How do prompt repair of giant hiatal hernias and elective surgical removal of colonic diverticula differ in addressing complications of diverticular disease, and which approach is more effective?  
   Note: 问题涉及两种手术方法及其在处理憩室病并发症方面的差异，以及哪种方法更有效。这些问题不依赖于特定文档的上下文，因为它们是关于手术方法的一般比较。
11. `type=none` `split=train`  
   Query: How do the structural implications of alternative splicing in disease-associated genes and non-disease-associated genes differ, and which approach is more effective in understanding the role of alternative splicing in protein stability?  
   Note: 问题明确比较了疾病相关基因和非疾病相关基因中可变剪接的结构影响，并询问了哪种方法在理解可变剪接在蛋白质稳定性中的作用方面更有效。问题本身不依赖于特定文档或上下文，因此可以独立成立。
12. `type=none` `split=train`  
   Query: "What are the challenges in lead exposure's impact on cardiovascular disease regarding measurement errors, what solutions exist to address these challenges, and how do these solutions help resolve the issues?"}  
   Note: 问题涉及多个方面，包括测量误差的挑战、解决方案及其效果，这些问题和方面在脱离原始文档的情况下仍然具有意义，因此问题独立成立。
13. `type=none` `split=train`  
   Query: "How do the brain metastases in breast cancer compare to primary cutaneous melanoma of the breast in terms of their clinical presentation, treatment, and prognosis, and what are the key similarities and differences?"}  
   Note: 问题涉及两种不同类型的癌症的比较，讨论的是它们的临床表现、治疗和预后，以及关键相似点和差异点。这些问题都是基于癌症类型和医学知识，不依赖于特定的文档或上下文。
14. `type=none` `split=train`  
   Query: "What are the main challenges in computing multiple sequence alignments for protein structures, and how does the combination of alternative alignment methods using the M-Coffee web server address these issues? Additionally, what are the limitations of this approach?"}  
   Note: 问题涉及的主题和讨论内容明确，不依赖于特定文档或表格中的局部指代，即使没有原始材料，问题本身仍然成立。
15. `type=none` `split=train`  
   Query: "How do the transcriptional responses of Mycobacterium fortuitum to hydrogen peroxide treatment compare to those of Dictyostelium during phagocytosis of bacteria, focusing on key similarities and differences in gene regulation?"}  
   Note: 问题明确比较了两种不同生物体在不同条件下的转录反应，并关注基因调控的关键相似性和差异性。问题本身不依赖于特定文档或上下文，因此可以独立成立。
16. `type=none` `split=train`  
   Query: "How does the process of right-censoring in the Framingham Heart Study contribute to the identification of genes affecting the trend and variability of systolic blood pressure, and what is its impact on the linkage analysis results?"}  
   Note: 问题涉及特定的研究方法和其影响，虽然需要专业知识来理解，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
17. `type=none` `split=train`  
   Query: "How do genome-wide linkage analysis using longitudinal phenotypes and association analysis using single-nucleotide polymorphisms differ in addressing complex disease traits, and which approach is more effective?"}}  
   Note: 问题涉及比较两种不同的基因分析方法及其在处理复杂疾病特征方面的有效性，这些问题不依赖于特定文档的上下文，因此可以独立成立。
18. `type=none` `split=train`  
   Query: "How do the pathologies associated with tracheal diverticulum compare to those of adenomatoid tumor of the epididymis, and what are the key similarities and differences in their clinical manifestations and management?"}  
   Note: 问题涉及两种病理的比较，以及它们在临床表现和管理方面的相似性和差异，这些问题不依赖于特定文档或上下文，因此可以独立成立。
19. `type=none` `split=train`  
   Query: "How do the inflammatory responses in patients with chronic obstructive pulmonary disease compare to those in healthy individuals during maximal inspiratory loading, and what are the key similarities and differences?"}  
   Note: 问题涉及比较对象（慢性阻塞性肺疾病患者和健康个体）以及特定条件（最大吸气负荷），这些问题在脱离原始文档的情况下仍然成立，因此不依赖上下文。
20. `type=none` `split=train`  
   Query: "How do the gene mention finding systems in BioCreAtIvE Task 1A and the normalized gene list generation systems in BioCreAtIvE Task 1B differ in addressing the challenges of extracting gene information from scientific literature, and which approach is more effective in terms of precision and recall?"}  
   Note: 问题明确比较了两个不同的系统及其在处理特定挑战时的差异，以及它们在精确度和召回率方面的有效性。问题不依赖于特定文档或上下文，因此可以独立成立。
21. `type=none` `split=train`  
   Query: How does urinary phytoestrogen excretion contribute to prostate cancer risk, and what is its impact on ESR1 and ESRβ expression?  
   Note: 问题涉及科学主题和生物学概念，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
22. `type=none` `split=train`  
   Query: "How do the mechanisms of resistance to antioestrogenic therapy in breast cancer compare to the patient's information needs and preferences during routine follow-up after treatment for breast cancer, and what are the key similarities and differences?"}  
   Note: 问题涉及两个不同的主题：抗雌激素疗法抵抗机制和患者治疗后的信息需求和偏好。这两个主题虽然相关，但问题本身不依赖于特定文档的上下文，因此可以独立成立。
23. `type=none` `split=train`  
   Query: "How do the metabolic effects of fibrates compare to the role of HDL-C in reverse cholesterol transport, and what are the key similarities and differences in their impact on cardiovascular disease?"}  
   Note: 问题涉及比较两个不同的概念（fibrates和HDL-C）在胆固醇运输中的作用，并询问它们对心血管疾病影响的相似之处和不同之处。问题本身不依赖于特定文档或上下文，因此可以独立成立。
24. `type=none` `split=train`  
   Query: "How do genetic mapping of putative Chrna7 and Luzp2 neuronal transcriptional enhancers in the context of Prader-Willi and Angelman syndromes, and genetic analysis of the GLUT10 glucose transporter in Caucasian Americans with type 2 diabetes, differ in addressing genetic abnormalities associated with neurological disorders versus metabolic conditions, and which approach is more effective?"}  
   Note: 问题涉及多个科学主题和比较，虽然复杂，但问题本身不依赖于特定文档或表格，可以独立成立。
25. `type=none` `split=train`  
   Query: "How do decision trees and alternating decision trees differ in addressing genetic data analysis for disease trait prediction, and which approach is more effective in identifying disease-related loci?"}}  
   Note: 问题明确比较了两种决策树在遗传数据分析中的应用，并询问哪种方法在识别疾病相关位点方面更有效。问题不依赖于特定文档或上下文，因此可以独立成立。
26. `type=none` `split=train`  
   Query: "What are the main challenges in the increased risk of breast cancer associated with pregnancy and post-partum involution what solutions exist to address these challenges, and how do these solutions help resolve the issues?"  
   Note: 问题涉及的主题和子问题明确，不依赖于特定文档或表格中的内容，因此即使没有原始文档，问题本身仍然成立。
27. `type=none` `split=train`  
   Query: How do gene expression patterns contribute to disease development, and what is their impact on biological interpretation?  
   Note: 问题涉及基因表达模式与疾病发展之间的关系，以及它们对生物学的解释影响，这些问题不依赖于特定文档或上下文，因此可以独立成立。
28. `type=none` `split=train`  
   Query: How does arterial hypertension contribute to increased common carotid artery intima-media thickness, and what is its impact on atherosclerosis risk?  
   Note: 问题涉及动脉高血压对颈动脉内-中膜厚度增加的贡献及其对动脉粥样硬化风险的影响，这些问题不依赖于特定文档或上下文，因此可以独立成立。
29. `type=none` `split=train`  
   Query: How do GWAS genes contribute to cell adhesion, and what is their impact on tumor development?  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
30. `type=none` `split=train`  
   Query: "How do computational pipelines for pseudogene identification and eukaryotic gene finding differ in addressing gene prediction challenges in the ENCODE regions, and which approach is more effective?"}  
   Note: 问题涉及比较对象（computational pipelines）和科学主题（gene prediction challenges in the ENCODE regions），不依赖特定文档的局部指代；问题本身独立成立，不依赖原始文档。
31. `type=none` `split=train`  
   Query: How does prostasin contribute to tumor progression in ovarian cancer, and what is its impact on tumor marker expression?  
   Note: 问题明确询问了prostasin在卵巢癌进展中的作用及其对肿瘤标志物表达的影响，这些问题不依赖于特定文档或上下文，因此可以独立成立。
32. `type=none` `split=train`  
   Query: "How do the outcomes of the modified CALGB 19802 regimen in adult acute lymphoblastic leukemia compare to the development of central pontine myelinolysis in a patient undergoing hematopoietic stem cell transplantation for acute lymphoblastic leukemia, focusing on the key similarities and differences in treatment response and outcomes?"}  
   Note: 问题涉及两个具体的医疗治疗和并发症，但问题本身不依赖于特定的文档或上下文信息，可以独立成立。
33. `type=none` `split=train`  
   Query: "How do the cis-planaramine platinum(II) complexes AH3 and AH7 and the O6-alkylguanine containing oligodeoxyribonucleotides differ in addressing DNA damage and tumor resistance, and which approach is more effective in inactivating DNA repair proteins and enhancing chemotherapeutic efficacy?"}  
   Note: 问题涉及特定的化学物质和生物分子，以及它们在处理DNA损伤和肿瘤抵抗中的作用，这些问题不依赖于特定的文档或上下文，因此可以独立成立。
34. `type=none` `split=train`  
   Query: "How do the rpoS gene and AtNHX1 transporter differ in addressing acid resistance and salt stress responses in bacterial strains, and which approach is more effective in enhancing bacterial survival under stress conditions?"}  
   Note: 问题明确比较了两个基因和运输蛋白在应对酸性和盐胁迫反应中的差异，并询问哪种方法在增强细菌在压力条件下的存活能力方面更有效。问题本身不依赖于特定文档或上下文，因此可以独立成立。
35. `type=none` `split=train`  
   Query: "How does the regulation of of telomerase activity through Receptor C k-dependent signaling compare to the role of coupling signaling with receptor trafficking in the TGF-β pathway, and which mechanism might be more effective in controlling cellular processes?"}  
   Note: 问题涉及具体的生物学概念和机制，虽然需要专业知识来理解，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
36. `type=none` `split=train`  
   Query: How do protein cavities in protein-DNA and protein-RNA interfaces compare to cavities in protein-protein interfaces, and which approach is more critical for understanding surface complementarity and protein-DNA/RNA interactions?  
   Note: 问题涉及蛋白质界面中洞穴的比较，以及理解表面互补性和蛋白质-DNA/RNA相互作用的临界方法，这些问题不依赖于特定文档或上下文，因此可以独立成立。
37. `type=none` `split=train`  
   Query: How does age contribute to the development of bladder tumors, and what is its impact on patient outcomes?  
   Note: 问题涉及年龄与膀胱肿瘤发展之间的关系以及其对患者预后的影响，这些问题不依赖于特定文档或上下文，因此可以独立成立。
38. `type=none` `split=train`  
   Query: "What are the challenges in biomarker selection for disease diagnosis using proteomics and microarray data, what solutions exist to address these challenges, and how do these solutions help resolve the issues?"}  
   Note: 问题涉及生物标志物选择、疾病诊断、蛋白质组学和微阵列数据等主题，这些问题和主题在脱离原始文档的情况下仍然具有意义，因此问题本身独立成立。
39. `type=none` `split=train`  
   Query: "How does the regulation of the human LAT gene by the Elf-1 transcription factor compare to the differential regulation of neurotrophin expression in human bronchial smooth muscle cells, and which mechanism is more effective in modulating gene expression?"}  
   Note: 问题涉及具体的基因和转录因子，以及神经生长因子的表达调节，这些问题在脱离原始文档的情况下仍然具有明确的意义，因此不依赖于特定文档的上下文。
40. `type=none` `split=train`  
   Query: "What are the main challenges in managing chronic obstructive pulmonary disease (COPD) through pulmonary rehabilitation what solutions exist to address these challenges, and how do these solutions help resolve the issues?"  
   Note: 问题涉及的主题和讨论内容明确，不依赖于特定文档或表格中的局部指代，即使没有原始材料，问题本身仍然成立。
41. `type=none` `split=train`  
   Query: How do rhinitis treatment with antihistamines and gastroesophageal reflux disease management using proton pump inhibitors differ in addressing asthma exacerbations, and which approach is more effective?  
   Note: 问题涉及多个疾病治疗方法的比较，虽然需要专业知识，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
42. `type=none` `split=train`  
   Query: "What are the challenges in predicting membrane protein topology, specifically distinguishing α-helical and β-barrel proteins from non-m-mbrane proteins, what solutions exist to address these challenges, and how do these solutions help resolve the issues?"}  
   Note: 问题涉及科学领域和具体研究问题，不依赖于特定文档或表格，问题本身独立成立。
43. `type=none` `split=train`  
   Query: "How do the genetic mutations in the PSEN1 and APP genes contribute to early-onset Alzheimer's disease compared to the effects of chromatin remodeling genes Arid4a and Arid4b on leukemia development, and what are the key similarities and differences in their mechanisms of action?"}  
   Note: 问题涉及多个生物学概念和基因，虽然问题较为复杂，但主语和讨论对象完整明确，不依赖当前文档、表格或文档编号；即使不给原始材料，这仍然是一个客观成立的问题。
44. `type=none` `split=train`  
   Query: "How does the oversampling of SNPs from regions outside genes in the Affymetrix GeneChip Human Mapping 100K set contribute to the impact on the distribution of SNPs in coding regions and what is the significance of utilizing a novel multilocus linkage disequilibrium coefficient based on information content in summarizing the information available for association mapping in a specific subset of markers?"}  
   Note: 问题涉及具体的科学主题和实验方法，虽然需要专业知识来理解，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
45. `type=none` `split=train`  
   Query: "How do the bolstered error-based gene selection method in SAGE data analysis and the block bootstrap re-sampling scheme for identifying internal controls in Q-RT-PCR differ in addressing gene expression profiling and validation, and which approach is more effective?"}  
   Note: 问题涉及两种方法在基因表达分析和验证中的应用差异，以及哪种方法更有效。这些方法在科学文献中是明确的，不依赖于特定文档或上下文。
46. `type=none` `split=train`  
   Query: "What are the main challenges in the function of cytoplasmic dynein and dynactin in motor neuron cells, and how does the G59S mutation in the p11 Glued subunit affect this function? Additionally, what are the limitations of the approach of using overexpression of the chaperone Hsp70 to inhibit aggregate formation and prevent cell death?"}  
   Note: 问题涉及科学主题和特定基因突变，不依赖特定文档或表格，问题本身独立成立。
47. `type=none` `split=train`  
   Query: "How does concurrent cisplatin and docetaxel therapy contribute to tumor regression, and what is its impact on survival rates in patients with locally advanced non-small-cell lung cancer?"}}  
   Note: 问题涉及特定的治疗方法及其对癌症患者生存率的影响，这些问题不依赖于特定的文档或上下文，因此可以独立成立。
48. `type=none` `split=train`  
   Query: "How does the awareness and understanding of familial breast cancer risk among women in the UK compare to the prevalence and impact of obesity as a risk factor for breast cancer in postmenopausal women in Iran, and what are the key similarities and differences?"}  
   Note: 问题涉及两个不同国家（UK和Iran）的乳腺癌风险因素，讨论对象明确，不依赖特定文档或表格。问题本身独立成立，不依赖原始文档中的局部指代。
49. `type=none` `split=train`  
   Query: "How do the survival outcomes of basal-like tumors determined by CK14 expression compare to those classified based on the gene expression signature, and what are the key similarities and differences?"}  
   Note: 问题涉及比较两种肿瘤生存结果以及相似和不同之处，讨论对象明确，不依赖特定文档或表格。问题本身独立成立，不依赖原始文档中的局部指代。
50. `type=none` `split=train`  
   Query: How does sputum purulence contribute to the viscoelastic properties of sputum in cystic fibrosis, and what is its impact on sputum dynamics?"} ```  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或表格中的局部指代，因此即使没有原始文档，问题本身仍然成立。
51. `type=none` `split=train`  
   Query: "How do the machine learning algorithms used for gene prediction in metagenomic fragments compare to those used for chemical toxicity classification, and what are the key similarities and differences?"}}  
   Note: 问题涉及两个不同的应用场景：基因预测和化学毒性分类，以及它们在机器学习算法上的比较。问题本身不依赖于特定文档或上下文，因此可以独立成立。
52. `type=none` `split=train`  
   Query: How do disinfecting seed solutions and prophylactic treatments differ in addressing outbreaks of Salmonella enterica serotype Enteritidis phage type 4b and meningococcal disease, respectively, and which approach is more effective?  
   Note: 问题明确比较了两种方法在应对特定疾病时的差异，并询问哪种方法更有效。问题中的实体和关系都明确，不依赖于特定文档或上下文信息，因此可以独立成立。
53. `type=none` `split=train`  
   Query: "How does PPAR γ modulator contribute to insulin sensitization and glucose/insulin loweringing, and what is its impact on T2DM treatment?"}  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或表格中的局部指代，因此即使没有原始材料，问题本身仍然成立。
54. `type=none` `split=train`  
   Query: How does UBE2C protein contribute to ER stress, and what is its impact on metastasis-free survival and overall survival in node-positive breast cancer?  
   Note: 问题涉及特定的蛋白质和癌症类型，虽然需要专业知识来回答，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
55. `type=none` `split=train`  
   Query: How does homeopathic treatment compare to emergency primary healthcare services in addressing chronic sinusitis, and which approach is more effective for managing potential life-threatening situations?  
   Note: 问题涉及两种医疗方法的比较，以及它们在处理潜在生命威胁情况时的有效性，这些问题不依赖于特定文档或上下文，因此可以独立成立。
56. `type=none` `split=train`  
   Query: How do supportive housing interventions and the neglect of parasitic disease research differ in addressing the health outcomes of individuals with HIV/AIDS, and which approach shows more promise in improving survival rates?  
   Note: 问题涉及两个不同的干预措施及其对特定健康结果的影响，以及它们在提高生存率方面的潜力。这些问题不依赖于特定文档或上下文，因此可以独立成立。
57. `type=none` `split=train`  
   Query: "How does the occurrence of troponin elevation in patients with various tachycardias compare to patient satisfaction in Bulgarian hospitals treatinging acute coronary syndrome, and what are the key similarities and differences in their respective contexts?"}  
   Note: The query compares two distinct phenomena: troponin elevation in tachycardias and patient satisfaction in Bulgarian hospitals treating acute coronary syndrome. It also asks for similarities and differences in their contexts. The query is...
58. `type=none` `split=train`  
   Query: "How do the genetic variations in the ghrelin receptor gene associated with obesity and glucose metabolism in individuals with impaired glucose tolerance compare to the risk factors for developing abnormal glucose tolerance or diabetes in hemipancreatectomized donors, and what are the key similarities and differences?"}  
   Note: 问题涉及多个科学概念和术语，如ghrelin受体基因、肥胖、葡萄糖代谢等，这些问题在脱离原始文档的情况下仍然具有明确的意义，因此不依赖于特定文档的上下文。
59. `type=none` `split=train`  
   Query: How do financial and psychological risk attitudes associated with CHRNA4 gene polymorphisms and genetic variations in GNRH1 GNRHR genes differ in their implications for understanding risk behaviors, and which approach provides more insights into the genetic basis of risk attitudes?  
   Note: 问题涉及具体的基因和遗传变异，讨论的是这些因素对风险行为理解的影响，以及不同方法对遗传基础的洞察。这些问题不依赖于特定文档或上下文，因此可以独立成立。
60. `type=none` `split=train`  
   Query: How does network topology, specifically in terms of clustering coefficient and average shortest path length, contribute to the observed dynamics in simulated neuronal networks, and what is its impact on the complexity of intraburst spike trains?  
   Note: 问题明确提出了网络拓扑、聚类系数、平均最短路径长度等概念，并询问其对模拟神经元网络动态和爆发式尖峰列车复杂性的影响。这些问题不依赖于特定文档或上下文，因此可以独立成立。
61. `type=none` `split=train`  
   Query: "How does capecitabine and mitomycin C contribute to tumor cell death, and what is its impact on reducing liver metastases in patients with advanced colorectal cancer?"}  
   Note: 问题涉及特定的药物和癌症类型，虽然需要专业知识来回答，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
62. `type=none` `split=train`  
   Query: "How do the genetic mutations affecting HBeAg expression and HBeAg/anti-HBe status in hepatitis B carriers compare to mutations in the APC, CTNNB1, and K-ras genes in sporadic colorectal cancer patients, and what are the key similarities and differences?"}  
   Note: 问题涉及多个基因和疾病状态，讨论对象明确，不依赖特定文档或表格。问题本身独立成立，不依赖原始文档中的局部指代。
63. `type=none` `split=train`  
   Query: "How does the detection of Chlamydia infection in peripheral blood cells compare to the simultaneous detection of Fusarium culmorum and F. graminearum in plant material using duplex PCR with melting curve analysis, in terms of methodology and efficiency for identifying and quantifying the pathogens?"}  
   Note: 问题明确比较了两种检测方法，即血液细胞中沙眼衣原体感染和植物材料中 Fusarium culmorum 及 F. graminearum 的同时检测，讨论了方法学和效率。问题中涉及的实体和方法是明确的，不依赖于特定文档或上下文。
64. `type=none` `split=train`  
   Query: How does EZH2 overexpression contribute to the downregulation of rap1GAP through histone modification, and what is its impact on cancer progression?  
   Note: 问题涉及科学主题和特定分子机制，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
65. `type=none` `split=train`  
   Query: How does the evolution of the CagA oncogene through recombination contribute to its perturbation of host signaling pathways, and what is its impact on gastric cancer?  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
66. `type=none` `split=train`  
   Query: How does peak C-reactive protein contribute to platelet function, and what is its impact on cardiovascular events after an acute myocardial infarction?  
   Note: 问题涉及科学主题和生物医学领域，讨论的对象和关系明确，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
67. `type=none` `split=train`  
   Query: "How do the monoclonal antibody with specificity for holotranscobalamin and the monoclonal antibody SM5-1 recognizing a fibronectin variant differ in addressing vitamin B11 levels in patients, and which approach is more effective for monitoring and treatment?"}  
   Note: 问题涉及两种抗体及其在处理维生素 B11 水平方面的差异，以及哪种方法更有效。这些问题都是基于抗体和维生素 B11 的科学知识，不依赖于特定文档或上下文。
68. `type=none` `split=train`  
   Query: How do the identification and characterization of pseudogenes in rice compare to the characterization of the Zoarces viviparus liver transcriptome using massively parallel pyrosequencing, and which approach is more effective in advancing our understanding of gene evolution and expression?  
   Note: 问题涉及比较两个不同的研究方法及其在基因进化与表达理解方面的有效性，这些问题不依赖于特定文档或上下文，因此可以独立成立。
69. `type=none` `split=train`  
   Query: How does the lower limit of normal criterion contribute to minimizing misclassification of chronic obstructive pulmonary disease severity, and what is its impact on the prevalence estimation in elderly populations?  
   Note: 问题涉及医学领域中的概念和影响，不依赖于特定文档或表格中的内容。问题本身独立成立，不依赖原始文档。
70. `type=none` `split=train`  
   Query: How does the Pyramidal dimension contribute to the overall severity of disease in PSP, and what is its impact on survival?  
   Note: 问题明确询问了Pyramidal维度在PSP疾病严重程度和生存率上的影响，这些问题不依赖于特定文档或上下文，因此可以独立成立。
71. `type=none` `split=train`  
   Query: How does breastfeeding influence the development of breast cancer subtypes, particularly in relation to tumor heterogeneity and modifiable lifestyle factors like obesity, breastfeeding, and alcohol consumption?  
   Note: 问题涉及科学主题和关系，讨论对象明确，不依赖特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
72. `type=none` `split=train`  
   Query: "How do RNAi Codex and FlyRNAi differ in addressing the need for gene-silencing constructs in Drosophila, and which approach is more comprehensive in terms of data availability and accessibility?"}  
   Note: 问题明确比较了RNAi Codex和FlyRNAi在解决果蝇基因沉默构建需求方面的差异，并询问哪种方法在数据可用性和可访问性方面更全面。问题中提到的实体和比较点都是明确的，不依赖于特定文档或上下文。
73. `type=none` `split=train`  
   Query: How does the entorhinal cortex thickness contribute to the identification of mild cognitive impairment, and what is its impact on distinguishing Alzheimer's disease?  
   Note: 问题涉及大脑区域（entorhinal cortex）的功能及其在疾病诊断中的应用，这些问题不依赖于特定文档或上下文，因此可以独立成立。
74. `type=none` `split=train`  
   Query: "How does RSV infection contribute to the development of reactive airway disease, and what is its impact on asthma risk?"}}  
   Note: 问题涉及RSV感染与反应性气道疾病和哮喘风险的关系，这些问题具有普遍性，不依赖于特定文档或上下文。
75. `type=none` `split=train`  
   Query: "How does the genetic weighted k-means algorithm contribute to improving the clustering of large-scale gene expression data, and what is its impact on enhancing the accuracy of identifying genes with similar expression patterns?"}  
   Note: 问题涉及算法及其在处理大规模基因表达数据时的贡献，以及其对识别具有相似表达模式基因的准确性的影响。这些问题不依赖于特定文档或上下文，因此可以独立成立。
76. `type=none` `split=train`  
   Query: How does ATR-p53 contribute to the regulation of homologous recombination, and what is its impact on the suppression of DNA double-strand break repair in lung cancer cells?  
   Note: 问题涉及科学主题和特定分子机制，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
77. `type=none` `split=train`  
   Query: How does YY-1 contribute to the regulation of PREPL and C2ORf34 gene expression, and what is its impact on the bidirectional gene pair's expression?  
   Note: 问题涉及特定的基因和蛋白质，以及它们之间的相互作用，这些问题在脱离原始文档的情况下仍然具有科学意义，因此不依赖于特定文档的上下文。
78. `type=none` `split=train`  
   Query: How does the expression of Hsp70, MICA/B, and ULBP-1,2,3 by the patient's anastomotic relapse contribute to the enhanced cytolytic activity of the NK cells, and what is its impact on the destruction of the tumor cells?  
   Note: 问题涉及特定的分子和细胞过程，但没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
79. `type=none` `split=train`  
   Query: "How does 1,5-anhydroglucitol influence postprandial blood glucose levels, and what is its impact on nerve function recovery in type 2 diabetic patients after pancreas/kidney transplantation?"}  
   Note: 问题涉及特定的化学物质和医学主题，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
80. `type=none` `split=train`  
   Query: How does protein localization contribute to cellular component ontology enrichment, and what is its impact on gene set analysis?  
   Note: 问题涉及蛋白质定位、细胞组分本体和基因集分析等概念，这些问题在脱离原始文档的情况下仍然具有意义，不依赖于文档中的具体内容。
81. `type=none` `split=train`  
   Query: "How do TGF-β1-induced proliferation of airway smooth muscle cells and the regulation of matrix metalloproteinase-12 expression by IL-1β differ in their mechanisms of action, and which approach is more effective in managing airway diseases?"}  
   Note: 问题涉及具体的生物学过程和调节机制，虽然需要专业知识，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
82. `type=none` `split=train`  
   Query: "How does EGFR expression contribute to gefitinib sensitivity in non-small-cell lung cancer, and what is its impact on survival?"}}  
   Note: 问题涉及EGFR表达、gefitinib敏感性和非小细胞肺癌生存率等概念，这些问题在脱离原始文档的情况下仍然具有意义，因此不依赖于特定文档的上下文。
83. `type=none` `split=train`  
   Query: "How do the Semantic Web technologies used in the development of LinkHub compare to those utilized in facilitating translational research, particularly in the context of neurology and disease research, and what are the key similarities and differences in their application and effectiveness?"}  
   Note: 问题涉及比较不同技术在不同领域的应用和效果，虽然需要特定知识背景，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
84. `type=none` `split=train`  
   Query: How do oncolytic reovirus therapy and cetuximab differ in addressing non-small cell lung cancer, and which approach is more effective?  
   Note: 问题明确比较了两种治疗方法和它们在治疗非小细胞肺癌方面的效果，不依赖于特定文档中的内容，因此即使没有原始文档，问题本身仍然成立。
85. `type=none` `split=train`  
   Query: The significant advance in the development of molecular-targeting drugs has made an evaluation of Her-2, EGFR, and cyclin D1 an important clinical issue in breast cancer patients. This study compared the Her-2, EGFR, and cyclin D1 status of primary tumors as well as their matching lymph node metastases using immunohistochemistry (IHC) and chromogenic in situ hybridization (CISH) in 73 breast cancer patients. Her-2, EGFR, and cyclin D1 protein showed a concordance between the primary lesion and the metastatic regional lymph nodes in 82%, 90%, and 63%, respectively. CISH also revealed 92%, 93%, and 85% concordance in the gene amplification status of Her-2, EGFR, and cyclin D1, respectively. There was no statistically significant difference in the overall survival rate between the groups with concordant or discordant Her-2, EGFR, and cyclin D1 status. Univariate analysis showed that only estrogen receptor (ER) positivity (p = 00{document2}{problem}? What are the main challenges in reducing maternal mortality, what strategies can be implemented to address them? Is there any table additionally describing it? Which table is it and what is the main point of the table? What are the main challenges in reducing maternal mortality, what strategies can be implemented to address them? Is there any table additionally describing it? Which table is it and what is the main point of the table?  
   Note: The query is context-independent as it does not refer to any specific document, table, or figure. It asks about the main challenges in reducing maternal mortality and the strategies to address them, which are general topics that can be d...
86. `type=none` `split=train`  
   Query: "How do tagging single nucleotide polymorphisms in the BRIP1 gene and single nucleotide polymorphisms in the 3' end of rhesus macaque genes differ in addressing cancer susceptibility and ancestry determination, and which approach is more effective?"}  
   Note: 问题明确比较了两种基因中单核苷酸多态性的标记方法，并询问了其在处理癌症易感性和祖先确定方面的差异以及哪种方法更有效。问题中的比较对象和科学主题都明确，不依赖原始文档中的局部指代；这是一个独立成立的问题。
87. `type=none` `split=train`  
   Query: "How does the expression of transforming growth factor-beta1 (TGF-β1) in preterm infants with maternal chorioamnionitis compare to its expression in rheumatic mitral valves, and what are the key similarities and differences in their impact on lung development and valvular fibrosis?"}  
   Note: 问题涉及比较不同条件下TGF-β1的表达，并询问其对肺发育和瓣膜纤维化的影响，这些问题不依赖于特定文档或上下文，因此可以独立成立。
88. `type=none` `split=train`  
   Query: How do a nested case-control analysis in assessing severe knee pain progression and community engagement in knee pain research differ in addressing the management of knee pain, and which approach is more effective?  
   Note: 问题涉及两个不同的分析方法和膝痛管理的关系，以及哪种方法更有效。这些问题不依赖于特定文档的上下文，因此即使没有原始文档，问题本身仍然成立。
89. `type=none` `split=train`  
   Query: "How do the multifaceted program of education and reminders for osteoporosis management and the multidisciplinary group intervention for musculoskeletal injuries differ in addressing patient care improvement, and which approach is more effective in enhancing patient outcomes?"}  
   Note: 问题涉及两个不同的主题：骨质疏松症管理和骨骼肌肉损伤的多学科小组干预，以及它们在改善患者护理和提高患者结果方面的效果。这些问题不依赖于特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
90. `type=none` `split=train`  
   Query: How do visual hallucinations associated with varenicline and menstrual chest pain (menstruation angina) differ in terms of their underlying mechanisms and treatment approaches, and which condition is more responsive to hormonal therapy?" } ```  
   Note: 问题涉及两个不同的医疗条件及其机制和治疗方法，这些问题不依赖于特定文档的上下文，因此即使没有原始文档，问题本身仍然成立。
91. `type=none` `split=train`  
   Query: "What are the main challenges in understanding the mechanisms driving poleward flux of kinetochore microtubules in mammalian cultured cells, and how does the role of microtubule severing enzymes contribute to this process? Additionally, what are the limitations of relying solely on microtubule severing enzymes for chromosome movement in mitosis?"}  
   Note: 问题涉及科学主题和实验方法，不依赖于特定文档或表格，问题本身独立成立。
92. `type=none` `split=train`  
   Query: "How do the mechanisms of atherothrombosis in chronic obstructive pulmonary disease compare to those of pulmonary hypertension associated with COPD, and what are the key similarities and differences in their underlying pathophysiological processes?"}  
   Note: 问题涉及两种疾病及其病理生理过程的比较，讨论对象明确，不依赖于特定文档或上下文中的局部指代。
93. `type=none` `split=train`  
   Query: How does CXCL12 contribute to LFA-1 activation on mononuclear cells and ICAM-1 on tubular epithelial cells, and what is its impact on renal epithelial-mmesenchymal transition?  
   Note: 问题涉及具体的生物学术语和细胞过程，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
94. `type=none` `split=train`  
   Query: "What are the main challenges in accurately predicting protein domains, and how does integrating various protein features through a probabilistic framework address these issues? Additionally, what are the limitations of this approach?"}  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或表格，即使没有原始材料，问题本身仍然成立。
95. `type=none` `split=train`  
   Query: "How do treatment of mild gestational diabetes through diet, blood glucose monitoring, and insulin if necessary, and intermediate care at a community hospital instead of prolonged general hospital care for elderly patients, differ in addressing their respective conditions, and which approach is more effective?"}  
   Note: 问题涉及两种不同的治疗方法及其效果比较，虽然需要专业知识，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
96. `type=none` `split=train`  
   Query: "How do the genetic polymorphisms affecting the risk of colorectal cancer, as seen in the DNMT3B gene, compare to the genetic variations related to the risk of developing diabetic nephropathy, as observed in the carnosinase genes (CNDP1 and CNDP2), and what are the key similarities and differences in their impact on disease susceptibility?"}  
   Note: 问题涉及多个基因和疾病，讨论对象明确，不依赖特定文档或表格。问题本身独立成立，不依赖原始文档中的局部指代。
97. `type=none` `split=train`  
   Query: How does ER stress contribute to miRNA expression, and what is its impact on gene regulation?  
   Note: 问题涉及科学概念和生物学过程，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
98. `type=none` `split=train`  
   Query: "How do the clinical outcomes and management strategies for patients with severe acute renal failure compare to those receiving albumin therapy, particularly focusing on mortality rates and renal recovery?"}  
   Note: 问题明确比较了两种治疗方式（临床结果和管理策略）及其对死亡率的影响，尽管涉及特定疾病和治疗方法，但问题本身不依赖于特定文档或上下文，可以独立成立。
99. `type=none` `split=train`  
   Query: "How does the molecular mechanism of DNA damage recognition by MutS homologs compare to the distribution of DNA curvature in intergenic regions of prokaryotes, and which approach is more significant in understanding cell death response and gene regulation?"}  
   Note: 问题涉及两个不同的科学主题：DNA损伤识别和DNA曲率分布，以及它们在理解细胞死亡反应和基因调控中的重要性。问题本身不依赖于特定文档或上下文，因此可以独立成立。
100. `type=none` `split=train`  
   Query: "How do computed tomography (CT) simulation and therapeutic communities treatment approaches differ in addressing the treatment of addiction in women, and which approach is more effective?"}  
   Note: 问题涉及两个具体的治疗方法以及它们在治疗女性成瘾方面的比较，这些问题不依赖于特定的文档或上下文，因此可以独立成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=document_reference` `split=n/a`  
   Query: How do the isobutanol response network mapping in Escherichia coli from Document 1 and the gene network reconstruction from microarray data in Document 2 differ in their methodologies and effectiveness in understanding biochemical pathways, and which approach is more advantageous for elucidating complex biological phenomena?  
   Note: 问题中明确提到了两个文档（Document 1 和 Document 2）以及它们的研究内容，因此问题本身依赖于原始文档，无法独立成立。
2. `type=document_specific_content` `split=n/a`  
   Query: How does the recurrence of symptoms after redo antireflux surgery contribute to the failure of the procedure, and what is its impact on patient outcomes?  
   Note: 问题涉及特定的医疗手术和患者结果，虽然主题明确，但需要依赖原始文档中的具体信息来回答，因此问题本身不独立成立。
3. `type=document_reference` `split=n/a`  
   Query: "How do the regulation mechanisms of the ATP-sensitive K + channel in the basolateral membrane of renal proximal tubule cells, as described in Document 1 and the properties of this channel, as detailed in Document 2, differ in their approaches to maintaining transport activity and cell membrane potential, and which mechanism is more effective in achieving these goals?"}  
   Note: 问题中明确提到了两个文档（Document 1 和 Document 2），并且问题依赖于这两个文档中的具体内容来回答，因此问题本身不独立成立。
4. `type=topic_and_content` `split=n/a`  
   Query: "What are the main challenges in understanding the role of the pulmonary epithelium in the development of chronic obstructive pulmonary disease what solutions exist to address these challenges, and how do these solutions help resolve the issues?"  
   Note: 问题涉及科学主题和挑战，但包含多个问句，需要依赖原始文档中的具体内容来回答，因此问题本身不独立成立。
5. `type=document_reference` `split=n/a`  
   Query: "How do the stochastic differential equation model presented in Document 1 and the TRED database described in Document differ in addressing gene regulatory networks, and which approach is more effective for understanding transcriptional regulation?"}  
   Note: 问题中明确提到了“Document 1”和“Document”，这两个指代依赖具体的文档，因此问题本身无法独立成立。
6. `type=document_specific_entity` `split=n/a`  
   Query: "How do patient satisfaction with different models of cancer genetic services in south-east Scotland compare to psychosocial outcomes for new clinic attendees in five UK centres, and what are the key similarities and differences?"}  
   Note: 问题涉及多个实体和比较，但这些问题中的实体如“不同模型”、“south-east Scotland”、“five UK centres”等，都需要依赖原始文档才能明确指代，因此问题本身不独立成立。
7. `type=document_reference` `split=n/a`  
   Query: The main problem is the comparison between single and dual femoral fixation methods for Bio-TransFix ACL reconstruction. The main solution is to compare the clinical and radiological outcomes between single and dual femoral fixation methods for Bio-TransFix ACL reconstruction. The main table is Table 1, which show the differences in the A, L, Q angles of KT-100 test, the number of wires broken, the number of cysts formed, and the number of revision surgeries between the two groups, and the differences in the X-ray scores of the femoral tunnel position, tibial tunnel position, and graft tension. What are the main challenges in document e, what strategies can be implemented to address them? Is there any table additionally describing it? Which table is it and what is the main point of the table? Document a Document b  
   Note: The query explicitly depends on the specific document 'document e' and the tables mentioned within it (Table 1, Document a, Document b). Without this context, the query cannot be understood or answered, making it context-dependent.
8. `type=biological_term` `split=n/a`  
   Query: "How do the real-time PCR assays targetinging the icd gene and the is is  
   Note: 问题中提到的 'icd gene' 和 'is is' 是具体的生物学术语，但问题本身没有提供足够的上下文来明确 'is is' 的完整指代，因此可能依赖于原始文档中的具体内容。
9. `type=document_specific_content` `split=n/a`  
   Query: "How do the IL-12 production and migratory capacity of Toll-like receptor (TLR)-matureded dendritic cells compare to those of cytokine-matured dendritic cells, and what are the key similarities and differences?"}  
   Note: 问题涉及具体的生物学实验和细胞类型，虽然主题明确，但需要依赖原始文档中的具体信息来回答，因此问题本身不独立成立。
10. `type=document_reference` `split=n/a`  
   Query: "How do the methods used for gene mention recognition in Document 1 compare to those used for gene normalization in Document 2, and what are the key similarities and differences?"}  
   Note: 问题中明确提到了两个文档（Document 1 和 Document 2），并且比较了两种方法（gene mention recognition 和 gene normalization），但问题本身依赖于这两个文档的内容，无法在没有文档的情况下独立成立。
11. `type=document_reference` `split=n/a`  
   Query: "How do the treatment approaches for non-specific neck pain in Document 1 compare to the self-management strategies for Irritable Bowel Syndrome (IBS) in Document 2, and what are the key similarities and differences?"}  
   Note: 问题中明确提到了两个文档（Document 1 和 Document 2）以及具体的治疗方法和疾病，但问题本身依赖于这两个文档的内容，无法在没有文档的情况下独立成立。
12. `type=document_reference` `split=n/a`  
   Query: How do the treatment of Moyamoya disease with peripheral pulmonary artery stenoses and coronary artery fistulae, as described in Document 1, and the surgical reimplantation of an anomalous coronary artery arising from the pulmonary artery, as detailed in Document , differ in addressing vascular anomalies, and which approach is more effective?  
   Note: 问题中明确提到了多个文档编号（Document 1 和 Document），这些编号是问题解答的关键，没有这些文档编号，问题本身无法成立。

</details>

## housing_qa

- 源数据集名：`housing_qa_questions_aux_query_routing_v1`
- 边界说明：用于 query routing 的美国住宅 landlord-tenant / eviction 法律子集，要求 query 同时暴露住房驱逐语义与法律程序/规则形态
- 最终通过：`112`
- 未通过 judgments：`0`
- 聚类数：`112`
- `selected/cluster = 1.000`
- 失败类型 Top-5：`无`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`0`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=data`  
   Query: Are the circumstances that postpone the execution of a writ of eviction specified?  
   Note: 问题询问的是关于执行驱逐令延迟条件的规定，这是一个明确的问题，不依赖于任何特定的文档或上下文。
2. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is certified mail a permitted secondary method of service for an eviction action?  
   Note: The query is context-independent as it defines secondary methods of service and asks about the applicability of certified mail in a specific legal context. It does not rely on any document-local references.
3. `type=none` `split=data`  
   Query: Is it specified in which court eviction cases are first heard?  
   Note: 问题询问的是一般性的法律程序，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
4. `type=none` `split=data`  
   Query: Does the law require the tenant to respond to an eviction action before a hearing?  
   Note: 问题明确询问法律要求，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
5. `type=none` `split=data`  
   Query: Is the term 'Writ for removal' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: The query is clear and the subject matter is defined. It does not rely on any specific document or local references. The question can be understood independently of any context.
6. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that the property is uninhabitable?  
   Note: The query is about a legal defense in an eviction action and does not rely on any specific document, table, or figure. It is a general legal question that can be understood independently of any particular context.
7. `type=none` `split=data`  
   Query: Is the county sheriff’s office an entity empowered by law to execute a writ of eviction?  
   Note: 问题明确询问县治安官办公室是否是法律授权执行驱逐令的实体，不依赖于任何特定文档或上下文信息，因此问题本身独立成立。
8. `type=none` `split=data`  
   Query: Is the term 'Order of restitution' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Order of restitution'的定义，不依赖于任何特定的文档或上下文。即使没有原始文档，这个问题仍然具有独立的意义。
9. `type=none` `split=data`  
   Query: Is the bailiff an individual empowered by law to execute a writ of eviction?  
   Note: 问题明确询问了法定的执行驱逐令的官员是谁，这个问题不依赖于任何特定的文档或上下文，因此可以独立成立。
10. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that they lawfully deducted repair costs from the rent? This is when the law allows them to make repairs and deduct the cost of the repairs from the rent, or when the law allows a tenant to pay for utility services the landlord failed to pay, then deduct the cost from rent.  
   Note: The query is about a legal defense in an eviction action, which is a general legal topic. It does not depend on any specific document, table, or figure. The question is clear and makes sense without any additional context.
11. `type=none` `split=data`  
   Query: Does state/territory eviction law explicitly regulate corporate landlords?  
   Note: 问题询问的是关于州/地区驱逐法对商业房东的明确规定，不涉及任何特定文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
12. `type=none` `split=data`  
   Query: Must a landlord halt the eviction process after filing but prior to the judgment if the landlord accepts payment of rent?  
   Note: The query is specific and does not depend on any local references within a document. It is a legal question that can be understood independently of any particular context.
13. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is personal service to suitable person other than defendant a permitted secondary method of service for an eviction action?  
   Note: The query is context-independent as it defines secondary methods of service and asks about the suitability of personal service to a person other than the defendant in an eviction action. It does not rely on any specific document, table, ...
14. `type=none` `split=data`  
   Query: Is it required that the evictions summons served to tenants describe list the reason for eviction?  
   Note: 问题询问的是法律规定的义务，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
15. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is posting and mail a permitted secondary method of service for an eviction action?  
   Note: The query is context-independent as it defines secondary methods of service and asks about the permitted methods for an eviction action. It does not rely on any specific document, table, or local references.
16. `type=none` `split=data`  
   Query: Does the law require non-corporate landlords to be represented by an attorney in eviction cases?  
   Note: 问题明确询问法律要求，对象为非公司房东在驱逐案件中的律师代理情况，不依赖特定文档或上下文，因此问题独立成立。
17. `type=none` `split=data`  
   Query: Primary methods of service are defined as those methods that must be attempted before a secondary method is permitted. Is personal service a primary method of service for eviction actions?  
   Note: The query is context-independent as it defines 'primary methods of service' and asks about personal service in eviction actions. It does not rely on any specific document, table, or local references.
18. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is personal service to a suitable person other than defendant and mail a permitted secondary method of service for an eviction action?  
   Note: The query is context-independent as it defines secondary methods of service and asks about the permissibility of personal service to a suitable person other than the defendant in an eviction action. It does not rely on any specific docum...
19. `type=none` `split=data`  
   Query: Are eviction cases first heard in municipal court?  
   Note: 问题询问的是关于驱逐案件首先在哪个法院审理的普遍性问题，不依赖于任何特定的文档或上下文，因此即使没有原始文档，这个问题仍然有意义。
20. `type=none` `split=data`  
   Query: Is it specified for what reasons a landlord must halt the eviction process after filing but prior to the judgment?  
   Note: 问题询问的是房东在提交申请后但在判决前必须停止驱逐程序的原因，这个问题不依赖于任何特定的文档或上下文，因此可以独立成立。
21. `type=none` `split=data`  
   Query: Is the marshal an individual empowered by law to execute a writ of eviction?  
   Note: 问题明确询问法律赋予执行驱逐令的官员身份，不涉及任何特定文档或上下文，因此问题独立成立。
22. `type=none` `split=data`  
   Query: Is the term 'Order of possession' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Order of possession'的定义，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
23. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that eviction is unlawful because it was motivated by a legally recognized form of discrimination?  
   Note: The query is about a legal scenario and mentions specific legal concepts such as 'eviction action', 'tenant', 'defense', and 'legally recognized form of discrimination'. These concepts are clear and do not depend on any specific document...
24. `type=none` `split=data`  
   Query: Can a tenant request that the issuance of a writ be stayed due to illness?  
   Note: The query is about a legal procedure and its conditions, which are general and not specific to any particular document. The question makes sense independently of any specific context.
25. `type=none` `split=data`  
   Query: Is the term 'Writ of recovery of premises and order to vacate' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题中的术语和关系明确，不依赖于特定文档或上下文，可以独立理解。
26. `type=none` `split=data`  
   Query: Is all documentation related to the eviction action made inaccessible?  
   Note: 问题询问的是关于驱逐行动的相关文档是否被禁止访问，不涉及任何特定文档、表格或编号，因此不依赖于具体文档的上下文。
27. `type=none` `split=data`  
   Query: When a landlord wants to sell a property occupied by a tenant, does the law require they offer tenants assistance with relocation costs?  
   Note: The query is about a legal requirement for landlords offering relocation assistance to tenants when selling occupied property. The question is clear and does not depend on any specific document, table, or figure. It is a general legal in...
28. `type=none` `split=data`  
   Query: For eviction proceedings, does a tenant have to request a stay of execution for an appeal?  
   Note: The query is about a legal procedure and the rights of a tenant, which are general and not specific to any particular document. The question is clear and makes sense without reference to any specific document or context.
29. `type=none` `split=data`  
   Query: Are court records for eviction cases automatically made inaccessible for cases after certain time period?  
   Note: 问题询问的是关于法院记录的自动不可访问性政策，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
30. `type=none` `split=data`  
   Query: Is it specified whether the law allows a landlord to include a lease provision whereby a tenant waives their right to notice?  
   Note: 问题明确询问法律是否允许房东在租赁协议中包含一项条款，要求租户放弃通知权。问题不依赖于特定文档或上下文，因此可以独立成立。
31. `type=none` `split=data`  
   Query: In an eviction action, can a tenant raise "any legal defense" available to them? This is true when the relevant law refers broadly to all defenses that might be raised.  
   Note: 问题明确询问在驱逐诉讼中，租户是否可以提出所有可用的法律辩护，不依赖于特定文档或上下文，因此问题本身独立成立。
32. `type=none` `split=data`  
   Query: Does the law require the landlord to give the tenant notice to vacate the property prior to terminating a tenancy?  
   Note: 问题明确询问法律要求房东在终止租约前是否需要通知承租人，不依赖于特定文档或上下文，因此问题本身独立成立。
33. `type=none` `split=data`  
   Query: Can a landlord evict a tenant for material breach? The law should explicitly mention "material breach", or allow for eviction if there is a substantial violation of the lease, material noncompliance with the lease, or when the breach is one that materially affects health, safety or welfare  
   Note: 问题涉及法律概念和条款，不依赖于特定文档或上下文，即使没有原始材料，问题本身仍然成立。
34. `type=none` `split=data`  
   Query: In an eviction action, can a tenant raise "any equitable defense" available to them? This is true when the relevant law refers broadly to all equitable defenses that might be raised.  
   Note: 问题明确询问在驱逐行动中，租户是否可以提出所有可用的衡平抗辩，不依赖于特定文档或上下文，因此问题本身独立成立。
35. `type=none` `split=data`  
   Query: Can a tenant request that the issuance of a writ be stayed to request more time to relocate?  
   Note: The query is about legal procedures and tenant rights, which are general concepts. It does not depend on any specific document, table, or figure. The question is context-independent as it can be understood without reference to any partic...
36. `type=none` `split=data`  
   Query: Is the term 'Warrant of eviction' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Warrant of eviction'的定义，不依赖于任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
37. `type=none` `split=data`  
   Query: Is the term 'Writ of ejectment' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Writ of ejectment'的定义，不依赖于任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
38. `type=none` `split=data`  
   Query: Are the primary methods of service permitted for an eviction action specified?  
   Note: The query is asking about the specification of primary methods of service for eviction actions, which is a legal topic. The question is clear and does not depend on any specific document, table, or local references.
39. `type=none` `split=data`  
   Query: When a landlord wants to sell a property occupied by a tenant, does the law require they provide local government with notice?  
   Note: The query is about a legal requirement that is universally applicable and does not depend on specific documents or local contexts. The question is clear and stands independently of any particular document or location.
40. `type=none` `split=data`  
   Query: Is it required that the evictions summons served to tenants describe what the tenant must do? This includes: a direction that the defendant file a pleading in response to the complaint; a direction that the defendant respond either orally or in writing; instructions on what a tenant had to do to respond to the summons; a requirement that the defendant appear in court; or a requirement that the defendant file an appearance.  
   Note: The query is specific and mentions the required content of eviction summonses for tenants. It does not depend on any document-local references and can be understood independently of any specific document.
41. `type=none` `split=data`  
   Query: Does the law prohibit rental agreements from including a provision allowing a landlord to evict a tenant because they contacted law enforcement services, health services, or safety services?  
   Note: 问题明确询问法律对租赁协议中特定条款的禁止情况，不涉及任何特定文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
42. `type=none` `split=data`  
   Query: Is the term 'Writ of possession' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Writ of possession'的定义，不依赖于任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
43. `type=none` `split=data`  
   Query: Are eviction cases first heard in county court?  
   Note: 问题询问的是关于驱逐案件在县法院首次审理的一般情况，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
44. `type=none` `split=data`  
   Query: Can a landlord evict a tenant for committing domestic violence? This includes when the a tenant can be evicted if they are a domestic violence offender, or if they endanger another tenant and are subject to a protective order or criminal complaint for domestic abuse.  
   Note: 问题明确询问了房东在特定情况下是否有权驱逐房客，不依赖于任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
45. `type=none` `split=data`  
   Query: Are eviction cases first heard in state court?  
   Note: 问题询问的是关于驱逐案件首先在哪个法院审理的普遍性问题，不依赖于任何特定的文档或上下文，因此即使没有原始文档，这个问题仍然有意义。
46. `type=none` `split=data`  
   Query: Can a writ of eviction only be executed during the daytime?  
   Note: 问题明确询问关于驱逐令执行时间的规定，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
47. `type=none` `split=data`  
   Query: Is there a state/territory law regulating residential evictions?  
   Note: 问题询问是否存在关于住宅驱逐的法律，不依赖于特定文档或上下文，因此问题本身独立成立。
48. `type=none` `split=data`  
   Query: Is it required that the evictions summons served to tenants mention information on legal services the tenant could leverage (e.g., legal aid or legal services that a tenant could contact to request assistance)?  
   Note: 问题询问关于驱逐令中是否必须提及法律服务的相关信息，这是一个具体且明确的问题，不依赖于任何特定的文档或上下文。
49. `type=none` `split=data`  
   Query: Is the term 'Execution' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Execution'的定义，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
50. `type=none` `split=data`  
   Query: Is it specified on what basis it is unlawful to evict a tenant under state/territory law?  
   Note: 问题询问的是关于州/领地法律中驱逐租户不合法的依据，这个问题不依赖于任何特定的文档或上下文，因此可以独立成立。
51. `type=none` `split=data`  
   Query: Can a tenant request that the issuance of a writ be stayed because they are a service member?  
   Note: The query is about a legal situation involving tenants and service members, which is a general legal concept. It does not depend on any specific document, table, or figure, and the question makes sense on its own.
52. `type=none` `split=data`  
   Query: Is it required that the evictions summons served to tenants mention the tenant's right to a jury trial?  
   Note: 问题明确询问关于驱逐令中是否需要提及租户的陪审团审判权，不依赖于特定文档或上下文，因此问题本身独立成立。
53. `type=none` `split=data`  
   Query: Does the law require that landlords have a just cause to terminate a tenancy at the end of a lease term?  
   Note: 问题明确询问法律对房东在租赁期限结束时终止租约的要求，不涉及任何特定文档或上下文，因此问题独立成立。
54. `type=none` `split=data`  
   Query: Is the term 'Warrant for removal' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Warrant for removal'的定义，不依赖于任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
55. `type=none` `split=data`  
   Query: Does the law directly regulate the amount a landlord can charge as a fee for late rent?  
   Note: 问题明确询问法律是否直接规定房东收取滞纳金金额的权利，不涉及任何特定文档或上下文，因此问题独立成立。
56. `type=none` `split=data`  
   Query: When a landlord wants to sell a property occupied by a tenant, does the law limit their ability to evict a tenant without just cause?  
   Note: 问题明确询问法律对房东在出售有租客的房产时解约的限制，不涉及特定文档或上下文，因此问题独立成立。
57. `type=none` `split=data`  
   Query: Primary methods of service are defined as those methods that must be attempted before a secondary method is permitted. Is certified mail a primary method of service for eviction actions?  
   Note: The query is context-independent as it defines 'primary methods of service' and asks about the certification mail in the context of eviction actions. It does not rely on any specific document, table, or local references.
58. `type=none` `split=data`  
   Query: For tenants evicted because the property went into foreclosure, does the law require the court records pertaining to the eviction to be sealed?  
   Note: 问题涉及法律和程序，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
59. `type=none` `split=data`  
   Query: Does the law require a tenant to pay a bond in order to appeal an eviction judgment?  
   Note: The query is about a legal requirement and involves specific legal terms (tenant, bond, eviction judgment). It does not depend on any specific document, table, or figure, and the question makes sense independently of any context.
60. `type=none` `split=data`  
   Query: In an eviction action, can a tenant use their status as a victim of domestic violence as a rebuttal/defense?  
   Note: 问题涉及法律概念和程序，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
61. `type=none` `split=data`  
   Query: Does a tenant's ongoing military service require the postponement of the execution of a writ of eviction?  
   Note: The query is specific and does not rely on any document-local references. It is a general legal question that can be understood independently of any specific document.
62. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that the landlord refused a voucher?  
   Note: The query is specific and does not rely on any document-local references. It is a general legal question that can be understood independently of any specific document.
63. `type=none` `split=data`  
   Query: Does the law require landlords to provide a reason for eviction when giving tenants notice to vacate the property?  
   Note: 问题明确询问法律要求，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
64. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that eviction is unlawful because they excercised a legally protected to right to call for emergency assistance?  
   Note: The query is about a legal scenario involving eviction actions and tenant rights. The question is clear and does not rely on specific document references. It can be understood independently of any particular document or context.
65. `type=none` `split=data`  
   Query: Does the law specify rebuttals available to tenants subject to eviction proceedings?  
   Note: 问题询问法律对被驱逐的租户可用的抗辩权的规定，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
66. `type=none` `split=data`  
   Query: Are eviction cases first heard in district court?  
   Note: 问题询问的是关于驱逐案件在地区法院首次审理的一般情况，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
67. `type=none` `split=data`  
   Query: When a landlord wants to sell a property occupied by a tenant, does the law require they do any of the following: allow a tenant to remain in the rental property until the end of the lease; allow a tenant to remain in the rental property after ownership transferred to the new owner; provide that a tenant had an option to enter a lease of five years’ duration; or state that the new owner was liable for all obligations under the rental agreement  
   Note: 问题明确询问了房东在出售由租客居住的房产时，法律是否要求房东执行某些行为。问题中的各个选项都是独立于具体文档的普遍法律问题，因此不依赖于特定上下文。
68. `type=none` `split=data`  
   Query: Is it specified for what reason a tenant can request that the issuance of a writ be stayed?  
   Note: The query is about the reasons for a tenant to request a stay of the issuance of a writ. The subject and the context of the question are clear and do not depend on any specific document, table, or figure. It is an objective question that...
69. `type=none` `split=data`  
   Query: Must a landlord halt the eviction process after filing but prior to the judgment if the tenant is unable to pay rent due to military service?  
   Note: 问题明确询问了在特定条件下房东是否需要停止驱逐程序，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
70. `type=none` `split=data`  
   Query: Are the secondary methods of service permitted for an eviction action specified?  
   Note: 问题询问关于驱逐行动中允许的次要方法是否被指定，不依赖于特定文档或上下文中的具体信息，因此即使没有原始文档，问题本身仍然成立。
71. `type=none` `split=data`  
   Query: Is the term 'Writ of habere facias possessionem' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: The query is about a legal term and its definition. The question is clear and does not depend on any specific document, table, or figure. It is a context-independent question.
72. `type=none` `split=data`  
   Query: Is it required that the evictions summons served to tenants describe what rights the landlord has to dispose of the tenant’s property?  
   Note: 问题询问的是法律规定的权利描述要求，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
73. `type=none` `split=data`  
   Query: Are eviction cases first heard in magistrates court?  
   Note: 问题询问的是关于驱逐案件在初级法院首次审理的一般情况，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
74. `type=none` `split=data`  
   Query: When a tenant appeals, is the execution of eviction stayed for the duration of the pending appeal?  
   Note: The query is about a legal process and its rules, which are general and not specific to any particular document. The question is clear and makes sense without reference to any specific document or context.
75. `type=none` `split=data`  
   Query: Does the law allow a landlord to include a lease provision whereby a tenant waives their right to notice?  
   Note: 问题明确询问法律允许房东在租赁协议中包含的条款，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
76. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that the landlord refused to complete repairs?  
   Note: The query is about a legal scenario involving eviction actions and tenant defenses. It is clear and does not rely on any specific document, table, or figure. The question is context-independent as it can be understood without any additio...
77. `type=none` `split=data`  
   Query: Can a tenant request that the issuance of a writ be stayed for good cause (e.g., in the interest of justice, or because of substantial/extreme hardship)?  
   Note: 问题明确询问了租户是否有权因正当理由（例如，为了正义或因为重大/极端困难）请求暂缓发布令状，不依赖于特定文档或上下文，因此问题本身独立成立。
78. `type=none` `split=data`  
   Query: Primary methods of service are defined as those methods that must be attempted before a secondary method is permitted. Is delivery by commercial carrier a primary method of service for eviction actions?  
   Note: The query is context-independent as it defines 'primary methods of service' and asks about the specific method of delivery by commercial carrier in the context of eviction actions. It does not rely on any document-local references.
79. `type=none` `split=data`  
   Query: Primary methods of service are defined as those methods that must be attempted before a secondary method is permitted. Is publication a primary method of service for eviction actions?  
   Note: The query is about defining primary methods of service and asking if publication is a primary method for eviction actions. The question is clear and does not depend on any specific document, table, or figure.
80. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is delivery by commercial carrier a permitted secondary method of service for an eviction action?  
   Note: The query is context-independent as it defines secondary methods of service and asks about the applicability of delivery by commercial carrier in an eviction action. It does not rely on any specific document, table, or local references.
81. `type=none` `split=data`  
   Query: Is the term 'Summary order for removal' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题中的术语和关系明确，不依赖于特定文档或上下文中的具体信息，因此即使没有原始文档，问题本身仍然成立。
82. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that the landlord breached the lease?  
   Note: The query is about a legal defense in an eviction action and does not rely on any specific document, table, or figure. It is a general legal question that can be understood independently of any particular context.
83. `type=none` `split=data`  
   Query: Can a tenant request that the issuance of a writ be stayed so that they have more time to pay rent?  
   Note: 问题涉及法律程序和权利请求，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
84. `type=none` `split=data`  
   Query: Is the term 'Warrant of ejectment' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Warrant of ejectment'的定义和用途，不依赖于任何特定的文档或上下文。这是一个独立成立的问题，不需要依赖原始文档中的局部指代。
85. `type=none` `split=data`  
   Query: Primary methods of service are defined as those methods that must be attempted before a secondary method is permitted. Under eviction law, are certified mail and regular a primary method of service for eviction actions?  
   Note: The query is about the legal definition of primary methods of service under eviction law, which is a specific legal concept. The query does not depend on any specific document, table, or figure, and can be understood independently of any...
86. `type=none` `split=data`  
   Query: Is the term 'Writ of execution' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题中的关键术语 'Writ of execution' 和 'order from the court' 都有明确的定义，不依赖于特定文档或上下文。问题本身询问术语的使用，是一个独立成立的问题。
87. `type=none` `split=data`  
   Query: Are court records for eviction cases which result in judgement for the tenant automatically made inaccessible?  
   Note: 问题询问的是关于驱逐案件判决后法院记录的自动不可访问性，不涉及任何特定文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
88. `type=none` `split=data`  
   Query: Primary methods of service are defined as those methods that must be attempted before a secondary method is permitted. Is posting a primary method of service for eviction actions?  
   Note: The query is context-independent as it defines 'primary methods of service' and asks about its application to eviction actions. It does not rely on any specific document, table, or local references.
89. `type=none` `split=data`  
   Query: Primary methods of service are defined as those methods that must be attempted before a secondary method is permitted. Is personal service to a suitable person other than the defendant and mail a primary method of service for eviction actions?  
   Note: The query is context-independent as it defines terms and asks a specific question about the methods of service in eviction actions. It does not rely on any document-local references.
90. `type=none` `split=data`  
   Query: In an eviction action, can a tenant use landlord noncompliance with a statutory duty as a rebuttal/defense?  
   Note: The query is about a legal scenario and mentions specific legal terms (eviction action, landlord noncompliance, statutory duty, rebuttal/defense). These terms are clear and do not depend on any specific document or context. The question ...
91. `type=none` `split=data`  
   Query: Is the term 'Execution for possession' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Execution for possession'的定义，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
92. `type=none` `split=data`  
   Query: Is it specified what term is used to refer to the order from the court to the authorities to remove a tenant?  
   Note: The query is asking for a specific term used in legal contexts, which is a general question and does not depend on any specific document or local references. The question is context-independent as it can be understood without any additio...
93. `type=none` `split=data`  
   Query: In an eviction action, can a tenant rebut/raise the defense that the landlord accepted partial payment of rent?  
   Note: The query is specific and does not rely on any document-local references. It is a general legal question that can be understood independently of any specific document.
94. `type=none` `split=data`  
   Query: Is the term 'Restitution of premises' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: The query is about a legal term and its definition. The question is clear and does not rely on any specific document, table, or figure. It is a context-independent question.
95. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is publication a permitted secondary method of service for an eviction action?  
   Note: The query is about the legal definition of secondary methods of service in the context of eviction actions. It does not depend on any specific document, table, or figure. The question is context-independent as it can be understood withou...
96. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is posting a permitted secondary method of service for an eviction action?  
   Note: The query is context-independent as it defines secondary methods of service and asks about the permitted method for an eviction action. It does not rely on any specific document, table, or local references.
97. `type=none` `split=data`  
   Query: Is it specified whether the law requires a tenant to pay a bond in order to appeal an eviction judgment?  
   Note: 问题明确询问法律是否要求租户支付保证金以申诉驱逐判决，不涉及任何特定文档或上下文，因此问题独立成立。
98. `type=none` `split=data`  
   Query: Secondary methods of service are defined as those methods that may be used if the primary method is unsuccessful. Is publication and mail used a permitted secondary method of service for an eviction action?  
   Note: The query is context-independent as it defines secondary methods of service and asks about the permitted use of publication and mail in eviction actions. It does not rely on any specific document, table, or local references.
99. `type=none` `split=data`  
   Query: Are court records for eviction cases by default publicly available?  
   Note: 问题询问的是关于法院记录公开性的普遍情况，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
100. `type=none` `split=data`  
   Query: Is the term 'Eviction order' used to refer to the order from the court to the authorities to remove a tenant?  
   Note: 问题明确询问了术语'Eviction order'的定义，不依赖于任何特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 0 条）</summary>

_无样本_

</details>

## natural_questions

- 源数据集名：`natural_questions_qa_query_routing_v1`
- 边界说明：用于 query routing 的开放域文本问答可分子集，要求 query 表现出开放域文本寻址倾向，且不体现更强的表格或垂域特征
- 最终通过：`971`
- 未通过 judgments：`350`
- 聚类数：`1000`
- `selected/cluster = 0.971`
- 失败类型 Top-5：`character_reference:43, deictic_reference:34, external_knowledge:25, event_reference:24, series_reference:20`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: when does the new season start on television  
   Note: The query is about a specific event (the start of a new season on television) and can be understood independently of any particular document. It does not rely on document-local references.
2. `type=none` `split=train`  
   Query: when did the movie forever my girl come out  
   Note: 问题询问电影《永远的女神》的上映时间，该信息是电影的基本信息，不依赖于特定文档或上下文，因此问题本身独立成立。
3. `type=none` `split=train`  
   Query: who is the first person in recorded history  
   Note: 问题询问的是历史记录中的第一人，这是一个明确的历史问题，不依赖于任何特定的文档或上下文。
4. `type=none` `split=train`  
   Query: what is the main part of a city  
   Note: 问题询问的是城市的主体部分，这是一个普遍概念，不依赖于特定文档或上下文。
5. `type=none` `split=train`  
   Query: who was elected to the office of the president for 2nd term  
   Note: 问题询问的是关于总统连任的具体信息，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
6. `type=none` `split=train`  
   Query: actress who plays hillary on the young and the restless  
   Note: The query references a specific character and actress from a television show. It is context-independent as it does not require any specific document, table, or figure for understanding the question. The answer can be determined without a...
7. `type=none` `split=train`  
   Query: when did our first form of government began to govern the united states  
   Note: 问题询问的是美国政府首次开始治理的时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
8. `type=none` `split=train`  
   Query: how many games in a regular nba season  
   Note: 问题询问的是NBA常规赛的总比赛数，这是一个客观存在的事实，不依赖于任何特定的文档或上下文。
9. `type=none` `split=train`  
   Query: where did the spanish first settle in north america  
   Note: 问题询问西班牙人在北美的首次定居地点，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
10. `type=none` `split=train`  
   Query: when was the first day of the dead celebrated  
   Note: 问题询问的是一个具体的历史事件，其时间点不依赖于任何特定的文档或上下文，因此即使没有原始材料，这个问题仍然成立。
11. `type=none` `split=train`  
   Query: how many episodes in the american season 5  
   Note: 问题中的“the american season 5”提供了足够的信息来回答问题，不依赖于任何特定的文档或上下文。
12. `type=none` `split=train`  
   Query: who is the first person who went to the moon  
   Note: 问题询问的是一个具体的历史事件，即第一个登上月球的人是谁，这个问题不依赖于任何特定的文档或上下文，因此可以独立成立。
13. `type=none` `split=train`  
   Query: when was the term great britain first used  
   Note: 问题询问一个历史事件的首次使用时间，实体和关系明确，不依赖于任何特定文档或上下文，因此可以独立成立。
14. `type=none` `split=train`  
   Query: when does the usa hockey team play in the olympic  
   Note: 问题询问的是美国冰球队在奥运会上比赛的时间，这是一个具体的时间点，不依赖于任何特定的文档或上下文。问题本身独立成立，不依赖原始文档。
15. `type=none` `split=train`  
   Query: when did the first dollar bill come out  
   Note: 问题询问的是一个具体的历史事件，其时间点明确，不依赖于任何特定的文档或上下文。
16. `type=none` `split=train`  
   Query: when does the season 3 of six start  
   Note: The query is about the start date of a specific season of a TV show, which is a clear and independent piece of information. It does not depend on any specific document, table, or figure.
17. `type=none` `split=train`  
   Query: when does the new marvels movie come out  
   Note: The query is about a specific event (the release date of a Marvels movie) which is a general information and does not depend on any specific document or context. The question makes sense independently of any particular document.
18. `type=none` `split=train`  
   Query: where did the first battle of the civil war take place  
   Note: 问题询问的是具体的历史事件，即内战第一场战役的发生地点，这是一个具体且明确的历史事实，不依赖于任何特定的文档或上下文。
19. `type=none` `split=train`  
   Query: when did the first winter olympic games take place  
   Note: 问题询问的是一个具体的历史事件，即第一届冬季奥运会的举办时间，这是一个客观存在的事实，不依赖于任何特定的文档或上下文。
20. `type=none` `split=train`  
   Query: who sings the opening song to justice league  
   Note: 问题询问的是《正义联盟》主题曲的演唱者，这是一个具体的问题，不依赖于任何特定的文档或上下文。即使没有原始文档，这个问题仍然有意义。
21. `type=none` `split=train`  
   Query: what does the setting of a film consist of quizlet  
   Note: The query is asking about the components of a film setting, which is a general concept. It does not depend on any specific document, table, or figure. The question is context-independent as it can be understood without reference to any p...
22. `type=none` `split=train`  
   Query: when was the first residential school opened in canada  
   Note: 问题询问加拿大第一所住宅学校的开设时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
23. `type=none` `split=train`  
   Query: when did the first movie of harry potter come out  
   Note: 问题询问的是《哈利·波特》系列电影的第一部电影的上映时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
24. `type=none` `split=train`  
   Query: when does regular season for the nba start  
   Note: The query is specific and refers to a known event with a fixed start date, which is not dependent on any particular document or context. It is a general question that can be answered without reference to any specific document.
25. `type=none` `split=train`  
   Query: who was the first artist signed to bad boy records  
   Note: 问题询问的是特定历史事件，即第一个签约Bad Boy Records的艺术家是谁，这个问题不依赖于任何特定的文档或上下文，因此可以独立成立。
26. `type=none` `split=train`  
   Query: when does the new episode of doctor who come out  
   Note: The query is specific about a future event related to a television show, but it does not depend on any local references within a document. The question makes sense independently of any specific document or context.
27. `type=none` `split=train`  
   Query: who is the home team in super bowl  
   Note: 问题询问的是超级碗的家用球队，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
28. `type=none` `split=train`  
   Query: who sings the song in beauty and the beast  
   Note: 问题询问的是一首歌曲的演唱者，该信息在问题中已经明确，不依赖于任何特定的文档或上下文。
29. `type=none` `split=train`  
   Query: when did filming start for stranger things season 2  
   Note: 问题询问特定电视剧季的拍摄开始时间，该时间点是一个客观事实，不依赖于任何特定文档或上下文。
30. `type=none` `split=train`  
   Query: where was the first place gold was discovered  
   Note: 问题询问的是历史事件，具有普遍性，不依赖于特定文档或上下文。
31. `type=none` `split=train`  
   Query: who is credited with the first idea of a nuclear atom  
   Note: 问题询问的是关于核原子概念的首次提出者的信息，这是一个历史性问题，其答案不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
32. `type=none` `split=train`  
   Query: when did the fast and furious movie come out  
   Note: 问题询问的是《速度与激情》电影的首映时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
33. `type=none` `split=train`  
   Query: how many episodes are there in the handmaid's tale season 2  
   Note: 问题询问电视剧《使女的故事》第二季的集数，集数是电视剧的一个客观属性，不依赖于具体文档或上下文，因此问题本身独立成立。
34. `type=none` `split=train`  
   Query: who is the vice president of india who had worked under 3 presidents  
   Note: 问题询问的是印度副总统的姓名，以及该副总统曾服务于三位总统的信息。这些信息是客观存在的，不依赖于特定文档或上下文，因此问题本身独立成立。
35. `type=none` `split=train`  
   Query: where is the ancient city of troy located  
   Note: 问题询问特洛伊古城的位置，特洛伊古城是一个具体的地理实体，其位置是客观存在的，不依赖于任何特定文档或上下文。
36. `type=none` `split=train`  
   Query: where did they film return of the jedi  
   Note: The query refers to a specific movie and its filming location, which are well-known facts. The question is context-independent as it does not require any specific document or additional context to make sense.
37. `type=none` `split=train`  
   Query: who sings the theme song to sons of anarchy  
   Note: The query is about identifying the artist of a specific theme song, which is a clear and standalone question. It does not depend on any specific document, table, or local references within a document.
38. `type=none` `split=train`  
   Query: when did the first lion king come out  
   Note: 问题询问的是《狮子王》这部电影的首次上映时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
39. `type=none` `split=train`  
   Query: who is on dancing with the stars this season  
   Note: 问题询问的是当前赛季《与星共舞》的参赛者，不依赖于任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
40. `type=none` `split=train`  
   Query: when did the last episode of game of thrones air  
   Note: 问题询问的是《权力的游戏》最后一集的播出时间，这是一个具体的时间点，不依赖于任何特定的文档或上下文。问题本身独立成立，不依赖原始文档。
41. `type=none` `split=train`  
   Query: when does luke cage season two come out  
   Note: The query is about the release date of a specific season of a TV show. The question is clear and does not require any context from a specific document, table, or figure. It is a general question that can be answered without reference to ...
42. `type=none` `split=train`  
   Query: when does season 5 agents of shield start  
   Note: The query is about a specific event (the start of season 5 of Agents of Shield) and is independent of any particular document. The question makes sense without any context or document-specific references.
43. `type=none` `split=train`  
   Query: when does season 8 of shameless come back  
   Note: The query is specific about a particular season of a TV show and its return date. It does not depend on any document-local references and can be understood independently of any specific context.
44. `type=none` `split=train`  
   Query: when did taylor swifts first song come out  
   Note: 问题询问的是Taylor Swift的第一首歌曲的发行时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
45. `type=none` `split=train`  
   Query: who sings the song you're so vain  
   Note: 问题明确询问歌曲《You're So Vain》的演唱者，不依赖于任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
46. `type=none` `split=train`  
   Query: when does the lego ninjago movie videogame come out  
   Note: The query is specific about a particular product and its release date. It does not depend on any document-local references and can be understood independently of any specific context.
47. `type=none` `split=train`  
   Query: when does season 5 of the blacklist come on  
   Note: The query is specific about a particular season of a TV show, but it does not depend on any document-local references. The question makes sense on its own without any context.
48. `type=none` `split=train`  
   Query: when did capital punishment start in the us  
   Note: 问题询问的是一个具体的历史事件，其时间点不依赖于任何特定的文档或上下文，因此即使没有原始材料，这个问题仍然成立。
49. `type=none` `split=train`  
   Query: when did the 2017 it movie take place  
   Note: 问题询问的是一部电影的上映时间，该信息通常可以在电影介绍或资料中找到，不依赖于特定的文档或上下文。
50. `type=none` `split=train`  
   Query: where is the current season of property brothers filmed  
   Note: The query refers to a specific TV show and its filming location, which is a known fact and does not depend on any specific document or context. The question is context-independent as it can be answered without any additional information.
51. `type=none` `split=train`  
   Query: when did delhi became the capital of india  
   Note: 问题询问的是一个具体的历史事件，其答案不依赖于任何特定的文档或上下文，因此即使没有原始材料，这个问题仍然有意义。
52. `type=none` `split=train`  
   Query: when was 13 reasons why season 2 released  
   Note: 问题询问的是电视剧《13 Reasons Why》第二季的发布时间，这是一个具体的时间点，不依赖于任何特定的文档或上下文。问题本身独立成立，不依赖原始文档。
53. `type=none` `split=train`  
   Query: when was the first driver's license issued in the united states  
   Note: 问题询问的是一个具体的历史事件，该事件具有明确的时间和地点，不依赖于任何特定的文档或上下文。
54. `type=none` `split=train`  
   Query: when did ireland became a first world country  
   Note: 问题询问爱尔兰成为第一世界国家的时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
55. `type=none` `split=train`  
   Query: when does star trek discovery season 2 start  
   Note: The query is about a specific event (the start of a TV season) and can be answered without reference to any particular document. It is a general question that does not depend on any local references within a document.
56. `type=none` `split=train`  
   Query: when did the first lord of the rings movie come out  
   Note: 问题询问的是《指环王》系列电影的第一部电影的上映时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
57. `type=none` `split=train`  
   Query: when was the first documented case of aids in the united states  
   Note: 问题明确询问了关于AIDS在美国首次记录的时间，不涉及任何特定文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
58. `type=none` `split=train`  
   Query: when did chicago bulls win their first nba championship  
   Note: 问题询问的是芝加哥公牛队首次赢得NBA总冠军的时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
59. `type=none` `split=train`  
   Query: who was president in america during world war 2  
   Note: 问题询问的是特定历史时期内的美国总统，这是一个明确的历史事件，不依赖于任何特定的文档或上下文。
60. `type=none` `split=train`  
   Query: when did beauty and the beast first come out  
   Note: 问题询问的是一部电影的首次上映时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
61. `type=none` `split=train`  
   Query: who was the first person to use penicillin  
   Note: 问题询问的是历史事件中的具体人物，不依赖于任何特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
62. `type=none` `split=train`  
   Query: who sings the song that girl is poison  
   Note: The query is about identifying the singer of a specific song. The question is clear and does not require any context from a document or specific references to a document, table, or figure. It is an objective question that can be answered...
63. `type=none` `split=train`  
   Query: who was president when the erie canal was completed  
   Note: 问题询问的是特定历史事件（伊利运河完工）时的总统，这是一个具体的历史问题，不依赖于任何特定的文档或上下文。
64. `type=none` `split=train`  
   Query: where was black mirror season 4 episode 3 filmed  
   Note: 问题询问的是《黑镜》第四季第三集的拍摄地点，这是一个具体的问题，不依赖于任何特定的文档或上下文。即使没有原始文档，这个问题仍然有意义。
65. `type=none` `split=train`  
   Query: when does season 5 of bates motel come out  
   Note: The query is specific about a particular season of a TV show and its release date. It does not depend on any document-local references and can be understood independently of any specific context.
66. `type=none` `split=train`  
   Query: when was who's on first broadcast on radio  
   Note: The query is about a specific event (the broadcast of 'Who's on First' on radio) and asks for a historical fact. The question is clear and does not require any context from a specific document, table, or figure. It is a standalone questi...
67. `type=none` `split=train`  
   Query: how many scottish actors have played doctor who  
   Note: 问题明确询问苏格兰演员在《神秘博士》中扮演角色的数量，不依赖于特定文档或上下文信息，因此可以独立成立。
68. `type=none` `split=train`  
   Query: who sings the song put your back into it  
   Note: 问题询问的是一首歌曲的演唱者，该信息不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
69. `type=none` `split=train`  
   Query: who was the first person to be adopted in the bible  
   Note: 问题询问的是《圣经》中第一个被收养的人，这是一个具体的历史人物问题，不依赖于任何特定的文档或上下文。
70. `type=none` `split=train`  
   Query: how many episodes in season 3 better call saul  
   Note: The query is specific about the number of episodes in a particular season of a TV show, which does not depend on any local references within a document. It is a standalone question that can be answered without any context.
71. `type=none` `split=train`  
   Query: when was the first pair of high heels invented  
   Note: 问题询问的是一个具体的历史事件，即高跟鞋的发明时间，这是一个客观存在的事实，不依赖于任何特定的文档或上下文。
72. `type=none` `split=train`  
   Query: when does season 6 of impractical jokers start  
   Note: The query is about a specific event (the start of season 6 of a TV show) and does not depend on any document-local references. However, the answer requires external knowledge or a specific source to determine the date, making it context-...
73. `type=none` `split=train`  
   Query: when does season nine of modern family start  
   Note: The query is about a specific event (the start of season nine of Modern Family) and does not require any context from a document. It is a factual question that can be answered independently of any specific document.
74. `type=none` `split=train`  
   Query: when was in god we trust first put on our money  
   Note: 问题询问的是关于“in God We Trust”首次出现在货币上的时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
75. `type=none` `split=train`  
   Query: when does season 6 come out of young and hungry  
   Note: The query is specific about a particular season and series, but it does not depend on any document-local references. The question is context-independent as it can be understood without any additional information from a specific document.
76. `type=none` `split=train`  
   Query: what is the newest jurassic park movie called  
   Note: 问题询问最新一部《侏罗纪公园》电影的名称，不涉及任何特定文档或上下文，因此问题本身独立成立。
77. `type=none` `split=train`  
   Query: when does the pokemon movie i choose you come out  
   Note: The query is specific about a movie title and its release date. It does not depend on any document-local references and can be understood independently of any specific document.
78. `type=none` `split=train`  
   Query: how many episodes season 2 american crime story  
   Note: The query is specific about the number of episodes in season 2 of the TV show 'American Crime Story', which is a clear and independent request. It does not rely on any document-local references.
79. `type=none` `split=train`  
   Query: where is the head of the euphrates river  
   Note: 问题询问的是幼发拉底河的源头位置，这是一个地理知识问题，不依赖于任何特定文档或上下文。
80. `type=none` `split=train`  
   Query: who sings the song ooh baby i love your way  
   Note: 问题询问的是一首歌曲的演唱者，不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
81. `type=none` `split=train`  
   Query: when did hannah montana the movie come out  
   Note: 问题询问的是电影《汉娜·蒙塔娜》的上映时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
82. `type=none` `split=train`  
   Query: who was the only president that didn't live in the white house  
   Note: 问题明确指出了要寻找的特定总统特征（不住白宫），不依赖于任何特定文档或上下文信息，因此可以独立成立。
83. `type=none` `split=train`  
   Query: when was the first sherlock holmes book published  
   Note: 问题询问的是《福尔摩斯探案集》第一本书的出版时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
84. `type=none` `split=train`  
   Query: when did the japanese river otter become extinct  
   Note: 问题询问的是一个具体的历史事件，即日本水獭灭绝的时间，这是一个客观存在的事实，不依赖于任何特定的文档或上下文。
85. `type=none` `split=train`  
   Query: when did humans first occupy the international space station  
   Note: 问题询问人类首次进驻国际空间站的时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
86. `type=none` `split=train`  
   Query: where was the first ocean wave energy pilot power plant installed in india  
   Note: 问题询问的是具体的历史事件，即第一个海洋波浪能试点电站安装的地点，不依赖于任何特定的文档或上下文信息。
87. `type=none` `split=train`  
   Query: who sings the theme song to good times  
   Note: 问题询问的是一首歌曲的演唱者，该信息不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
88. `type=none` `split=train`  
   Query: who sings the song i will wait for you  
   Note: 问题询问的是一首歌曲的演唱者，不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
89. `type=none` `split=train`  
   Query: who is the flash season 4 main villain  
   Note: The query refers to a specific season and character, which are well-defined and do not depend on any specific document or context. The question is context-independent as it can be understood without any additional information.
90. `type=none` `split=train`  
   Query: who is the actor that plays mayhem on the allstate commercials  
   Note: The query references a specific character 'Mayhem' from Allstate commercials, which is a well-known entity. The query does not depend on any specific document, table, or figure, and it makes sense independently of the original context.
91. `type=none` `split=train`  
   Query: when did season 7 of parks and rec come out  
   Note: 问题询问特定电视季度的播出时间，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
92. `type=none` `split=train`  
   Query: when was the first book of the bible written  
   Note: 问题询问《圣经》第一本书的写作时间，这是一个独立于具体文档的问题，不依赖于任何特定的上下文或局部指代。
93. `type=none` `split=train`  
   Query: where was the movie a walk to remember filmed  
   Note: 问题询问电影《A Walk to Remember》的拍摄地点，该信息不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
94. `type=none` `split=train`  
   Query: who is bruce in the elo song don't bring me down  
   Note: The query references a specific character 'Bruce' from a song 'Don't Bring Me Down' by ELO. The query is context-independent as it does not require any specific document, answer, or title to make sense. It is a straightforward question a...
95. `type=none` `split=train`  
   Query: when does season nine of the walking dead begin  
   Note: 问题询问特定电视季的开始时间，这是一个具体的时间点，不依赖于任何特定的文档或上下文。
96. `type=none` `split=train`  
   Query: when does the new episode of flash come out  
   Note: The query is specific about a future event related to a television show, but it does not depend on any local references within a document. The question makes sense independently of any specific context.
97. `type=none` `split=train`  
   Query: when was the first life insurance company established in the united states  
   Note: 问题询问的是一个具体的历史事件，该事件具有明确的时间和地点，不依赖于任何特定的文档或上下文。
98. `type=none` `split=train`  
   Query: when did the care bears movie come out  
   Note: 问题询问的是一个具体事件的时间，该事件是广为人知的，不依赖于任何特定文档或上下文。
99. `type=none` `split=train`  
   Query: who sings the big show's theme song  
   Note: 问题询问的是特定歌曲的演唱者，该信息不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
100. `type=none` `split=train`  
   Query: where did they film the first twilight movie  
   Note: The query refers to a specific movie ('the first twilight movie') and asks about a filming location, which is a factual detail that can be answered without the original document. The query does not depend on any context-bound references.

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=deictic_reference` `split=n/a`  
   Query: where did they film the movie forever my girl  
   Note: The query refers to a specific movie, 'Forever My Girl', but it lacks context to determine the filming location. The term 'they' is a deictic reference that requires additional context to be meaningful. Without the original document, the...
2. `type=specific_character_reference` `split=n/a`  
   Query: actress who plays victoria on young and restless  
   Note: 问题依赖于特定的电视剧和角色名称，没有提供足够的信息来确定是哪一部电视剧或哪个版本，因此问题本身不独立成立。
3. `type=deictic_reference` `split=n/a`  
   Query: where did they film remains of the day  
   Note: The query refers to a specific movie, 'Remains of the Day', but it uses the pronoun 'they' which is a deictic reference and requires context to be resolved. Without additional context, the query is unclear and does not make sense on its ...
4. `type=incomplete_question` `split=n/a`  
   Query: pretty little liars last season who is a  
   Note: 问题中的“pretty little liars last season”提供了足够的信息，但“who is a”部分缺少具体指代，无法独立理解问题，因此问题本身不成立。
5. `type=character_reference` `split=n/a`  
   Query: who plays wonder woman's mom in new movie  
   Note: 问题中的‘wonder woman’s mom’是一个特定角色，但问题没有指明是哪一部电影，因此需要依赖原始文档或上下文来确定具体是哪部电影。
6. `type=specific_season_and_character` `split=n/a`  
   Query: when does stefan turn his humanity off in season 6  
   Note: 问题依赖于特定电视剧季和角色，没有提供足够的信息来确定具体情境，因此问题本身不独立成立。
7. `type=subject_specificity` `split=n/a`  
   Query: who is the actor that play black panther  
   Note: 问题中的“black panther”是一个明确的角色名称，但“actor”指的是扮演该角色的演员，这需要依赖特定的电影或文化背景知识才能确定。因此，问题本身在缺乏具体上下文的情况下无法独立成立。
8. `type=character_reference` `split=n/a`  
   Query: how old is the actor who plays noah newman  
   Note: 问题依赖于特定的演员和角色名称，没有提供足够的信息来确定是哪部电影或电视剧中的角色，因此需要依赖原始文档来回答。
9. `type=specific_event_reference` `split=n/a`  
   Query: who is eliminated in telugu bigg boss season 2  
   Note: The query is specific to a particular season and show, which makes it context-dependent. The answer cannot be determined without reference to the original document or the specific context of the show 'Bigg Boss Season 2'.
10. `type=external_information` `split=n/a`  
   Query: when does season 7 of impractical jokers start  
   Note: The query is about a specific event (the start of season 7 of a TV show) and does not depend on any document-local references. However, the answer requires external knowledge or a specific source to determine the date, making it context-...
11. `type=external_knowledge` `split=n/a`  
   Query: who is the actor that played ethel in brickleberry  
   Note: The query references a specific character 'Ethel' from a show 'Brickleberry', which is a known entity. However, the query fails to provide enough context to determine the actor without relying on external knowledge or additional informat...
12. `type=specific_character_reference` `split=n/a`  
   Query: who plays the character dog in game of thrones  
   Note: 问题依赖于特定的电视剧《权力的游戏》和其中的角色名称，无法在没有原始文档的情况下独立成立。

</details>

## omnieval

- 源数据集名：`omnieval_qa_query_routing_v1`
- 边界说明：用于 query routing 的中文金融问答可分子集，要求 query 明确落在金融语境内；若 query 不体现更强的图/表证据需求，则可视为 omni 候选
- 最终通过：`396`
- 未通过 judgments：`455`
- 聚类数：`749`
- `selected/cluster = 0.529`
- 失败类型 Top-5：`implicit_subject:153, specific_entity:75, document_reference:20, document_specific_reference:11, deictic_reference:11`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 政府为支持人工智能和金融科技的发展采取了哪些措施？  
   Note: 问题询问政府为支持人工智能和金融科技发展所采取的措施，这些问题不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
2. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 近期外汇局采取的哪些措施可能对抑制非理性跨境资本流动有积极作用？  
   Note: 问题涉及外汇局采取的措施及其对非理性跨境资本流动的影响，不依赖于特定文档中的局部指代，因此即使没有原始文档，问题本身仍然成立。
3. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 新的资产管理意见相比之前的金融监管状态有哪些显著变化？  
   Note: 问题涉及比较新的资产管理意见和之前的金融监管状态，没有具体的文档或编号依赖，因此可以独立成立。
4. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 数字货币的发展对人民币国际化有什么潜在影响？  
   Note: 问题涉及数字货币和人民币国际化两个明确主题，不依赖于特定文档中的局部指代，因此即使没有原始文档，问题本身仍然成立。
5. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇市场发展对我国经常账户顺差有什么影响？  
   Note: 问题涉及外汇市场发展和我国经常账户顺差之间的关系，不依赖于特定文档或局部指代，因此即使没有原始文档，问题本身仍然成立。
6. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇局在反洗钱方面采取了哪些措施？  
   Note: 问题中的“外汇局”是一个明确的实体，而“反洗钱方面采取了哪些措施”是一个具体的问题，不依赖于特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
7. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 人民币汇率形成机制改革朝市场化方向迈进，这对人民币国际化有什么潜在影响？  
   Note: 问题涉及人民币汇率形成机制改革和人民币国际化两个主题，不依赖于特定文档中的局部指代，因此即使没有原始文档，问题本身仍然成立。
8. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 近年来我国外汇市场面临的外部环境有哪些变化？  
   Note: 问题询问的是我国外汇市场面临的外部环境变化，这些问题通常具有普遍性，不依赖于特定的文档或上下文。因此，即使没有原始文档，这个问题仍然有意义。
9. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 银行理财产品净值化转型可能会对银行的理财规模和资金流向产生哪些影响？  
   Note: 问题涉及银行理财产品净值化转型对银行理财规模和资金流向的影响，这些问题是普遍存在的，不依赖于特定的文档或上下文。
10. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 新的个人购汇政策相比旧政策有哪些主要变化？这些变化对银行和居民个人有什么积极影响？  
   Note: 问题涉及新旧个人购汇政策的比较及其对银行和居民个人的影响，这些问题不依赖于特定文档的上下文，可以独立成立。
11. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇局为了支持中小微企业管理汇率风险，采取了哪些具体措施？  
   Note: 问题询问的是外汇局为支持中小微企业管理汇率风险采取的具体措施，这些问题通常与政策或措施相关，不依赖于特定的文档或上下文。因此，即使没有原始文档，这个问题本身也是有意义的。
12. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 外汇管理有哪些新的改革措施？  
   Note: 问题询问外汇管理的新改革措施，不涉及具体文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
13. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请问粤港澳大湾区内地与港澳地区在金融业务方面有哪些合作机制和开放措施？  
   Note: 问题涉及具体的地理区域和领域，虽然需要特定知识背景，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
14. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 国家外汇管理局近期有哪些措施来促进外汇市场服务实体经济，并且对金融机构和企业有哪些具体要求？  
   Note: 问题中提到了国家外汇管理局、措施、外汇市场服务实体经济、金融机构和企业等概念，但没有具体的文档、表格或编号等局部指代，因此问题本身独立成立，不依赖原始文档。
15. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 今年人民银行采取了哪些措施来稳定经济增长？  
   Note: 问题中的“今年”和“人民银行”提供了足够的信息，不依赖于特定文档中的上下文。虽然“稳定经济增长”的措施可能需要具体的经济背景知识，但问题本身不依赖于特定文档的局部指代，因此可以独立成立。
16. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 2008年金融危机期间，投资银行采取了哪些措施来应对危机，这些措施的效果如何？  
   Note: 问题涉及特定历史事件和投资银行的措施，虽然具体措施和效果可能需要依赖原始文档，但问题本身不依赖于文档中的局部指代，可以独立成立。
17. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 人民银行海南省分行采取了哪些措施来整治拒收人民币现金？  
   Note: 问题中的“人民银行海南省分行”和“整治拒收人民币现金”是明确的概念，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
18. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 2018年和2019年外汇管理工作重点有哪些不同？  
   Note: 问题询问的是2018年和2019年外汇管理工作的重点差异，不依赖于特定文档中的内容，因此即使没有原始文档，问题本身仍然成立。
19. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 国家外汇局计划采取哪些措施来深化外汇市场的发展？  
   Note: 问题询问国家外汇局计划采取的措施，不涉及具体文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
20. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请介绍中国数字货币DC/EP的研发背景、目的、技术路线以及它对金融市场可能产生的影响。  
   Note: 问题明确要求介绍中国数字货币DC/EP的研发背景、目的、技术路线以及它对金融市场可能产生的影响，这些问题都是独立于具体文档的，不依赖于文档中的局部指代。
21. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 哪些事件是2018年中国外汇市场的关键影响因素？  
   Note: 问题询问2018年中国外汇市场的关键影响因素，这些问题不依赖于特定的文档或上下文，因为它们是关于特定年份的市场事件，这是一个客观成立的问题。
22. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 新冠疫情期间，中国的进出口情况与货币政策和财政政策的调整有何不同？  
   Note: 问题涉及新冠疫情期间中国的进出口情况、货币政策和财政政策的调整，这些问题虽然与特定时期相关，但并不依赖于特定的文档或上下文，因此可以独立成立。
23. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 请问1997年和2003年中国人民银行货币政策委员会的组成人员有哪些变化？  
   Note: 问题询问的是特定年份中国人民银行货币政策委员会的组成人员变化，不涉及具体文档内容，因此问题本身独立成立，不依赖原始文档。
24. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 美联储货币政策调整对中国国际收支和外汇市场有何影响，中国外汇局是如何应对的？  
   Note: 问题涉及美联储货币政策调整对中国的影响，以及中国外汇局的应对措施，这些问题不依赖于特定文档或上下文，因此可以独立成立。
25. `type=specific_entity` `split=gen_datas_split_test_en_filename`  
   Query: 中国建设银行理财产品到期后的处理方式与提前终止的条件有何不同？  
   Note: 问题涉及两个具体的行为：理财产品到期后的处理方式和提前终止的条件，这两个行为在一般意义上是明确的，不依赖于特定文档。然而，由于问题中提到了‘中国建设银行理财产品’，这暗示了问题的具体性可能依赖于特定银行的产品政策，尽管这不是一个直接指向文档的引用。
26. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 广发银行采取了哪些措施来解决中小企业融资难的问题，并且这些措施的效果如何？  
   Note: 问题涉及特定银行和问题领域，但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
27. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 2013年中国金融仲裁机构的发展情况如何，它们在金融改革和创新面临的法律挑战中扮演了什么角色？  
   Note: 问题涉及特定年份和主题，但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
28. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇局在进一步推动改革开放方面有哪些政策取向和具体措施？  
   Note: 问题中的“外汇局”和“改革开放”是明确的概念，不依赖于特定的文档或上下文。虽然具体政策取向和措施可能需要特定文档的详细信息，但问题本身在脱离文档的情况下仍然有意义。
29. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 人民币加入SDR前后，对中国跨境资金流动有哪些影响？  
   Note: 问题涉及人民币加入SDR这一具体事件及其影响，不依赖于特定文档或局部指代，因此即使没有原始材料，问题本身仍然成立。
30. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 疫情防控期间，中国人民银行深圳市中心支行和国家外汇管理局深圳市分局在金融支援方面分别采取了哪些措施？  
   Note: 问题中提到了具体的机构名称和时间背景，但没有明确指出依赖特定的文档或表格内容。因此，即使没有原始文档，问题本身仍然可以理解。
31. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇局采取了哪些措施来打击非法跨境金融活动？  
   Note: 问题询问外汇局采取的措施，不涉及具体文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
32. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中国央行资产负债表保持不变的原因与金融市场中存在的非法公开发行证券行为有哪些不同？  
   Note: 问题涉及两个不同的主题：中国央行资产负债表保持不变的原因和金融市场中存在的非法公开发行证券行为。这两个主题虽然相关，但问题本身不依赖于特定的文档或上下文，因此可以独立成立。
33. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 最近有哪些措施被采取来丰富外汇市场产品和提高企业汇率避险能力？  
   Note: 问题中的“最近”和“这些措施”没有具体指代，但问题本身不依赖于特定文档的局部指代，可以独立成立。
34. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 使用网上银行时，我的资金和信息安全有哪些保障措施？  
   Note: 问题询问网上银行资金和信息安全保障措施，不涉及特定文档、表格或编号，问题本身独立成立，不依赖上下文信息。
35. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇局推行的贸易外汇收支便利化政策对中国经常账户顺差有何影响？  
   Note: 问题涉及外汇局的政策和对中国经常账户顺差的影响，不依赖于特定文档中的局部指代，因此即使没有原始文档，问题本身仍然成立。
36. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 考虑到武汉兴图新科电子股份有限公司在军方市场的主导地位和技术创新能力，以及其面临的融资渠道单一和用户结构不均衡的挑战，公司未来可能会采取哪些措施来促进业务的稳定增长？  
   Note: 问题中提到了具体的公司名称和行业背景，但问题本身询问的是公司未来可能采取的措施，这些问题并不依赖于具体的文档内容，因此可以独立成立。
37. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 那么，针对小微企业信用贷款，银行有哪些优化风险评估的措施？  
   Note: 问题中的“那么”和“针对小微企业信用贷款”提供了足够的信息，不依赖特定文档或上下文。虽然“银行”是一个泛指，但问题本身仍然成立，不依赖于特定文档的局部指代。
38. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请问近年来中国对外金融资产和负债的变化情况如何？  
   Note: 问题询问的是中国对外金融资产和负债的变化情况，这是一个宏观的经济问题，不依赖于具体的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
39. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 经纬纺机在纺机业务和金融业务方面的表现有何不同？  
   Note: 问题中的“经纬纺机”和“纺机业务、金融业务”是具体指代，但问题本身没有依赖具体的文档或表格中的局部指代，因此可以独立成立。
40. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请问外汇管理局近年来在经常项目外汇管理方面有哪些主要的改革措施？  
   Note: 问题中的“外汇管理局”和“经常项目外汇管理”是明确的概念，不依赖于特定文档或上下文。问题本身可以独立成立，不依赖于原始文档中的具体内容。
41. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 人民币汇率上升对于计划出国留学的学生和计划出国旅游的游客有什么不同的经济影响？  
   Note: 问题涉及两个不同的群体（学生和游客）以及一个共同的经济因素（人民币汇率上升），但问题本身并未明确指出这些群体和因素是否来自特定文档。因此，问题在脱离文档的情况下仍然可以成立，但需要额外的知识或假设来回答。
42. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中国工商银行在资产托管业务的内部风险控制方面有哪些特点，与其他银行相比有何不同？  
   Note: 问题中提到了“中国工商银行”和“其他银行”，但没有具体的文档或上下文信息，因此问题本身独立成立，不依赖原始文档。
43. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇管理中如何加强反洗钱的监管措施？  
   Note: 问题涉及外汇管理和反洗钱监管措施，这些概念是普遍存在的，不依赖于特定文档或上下文。
44. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 金融系统将采取哪些措施来应对经济形势的变化？  
   Note: 问题询问金融系统应对经济形势变化的措施，不涉及具体文档、表格或编号，因此问题本身独立成立，不依赖上下文信息。
45. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 美联储货币政策调整可能会对中国的外汇市场产生什么影响？  
   Note: 问题涉及美联储货币政策调整和中国的外汇市场，讨论对象明确，不依赖特定文档、表格或编号。即使没有原始文档，问题本身仍然成立。
46. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请介绍一下中国近期外汇管理政策的便利化措施，以及人民币加入SDR后对跨境资金流动和外债规模的影响。  
   Note: 问题涉及中国近期外汇管理政策的便利化措施以及人民币加入SDR的影响，这些问题具有普遍性，不依赖于特定文档或上下文。
47. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 请问上海大智慧股份有限公司在金融信息服务行业的竞争地位和研发投入方面有何对比？  
   Note: 问题中提到了具体的公司名称和行业，但未提及文档、表格或编号等局部指代，因此问题本身独立成立，不依赖原始文档。
48. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 改革实施以来，在打击虚假贸易融资方面取得了哪些成效？  
   Note: 问题中的“改革实施以来”和“打击虚假贸易融资”提供了足够的信息，不依赖于特定的文档或上下文。即使没有原始文档，这个问题仍然有意义。
49. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 如果美联储启动缩减购债计划或开始加息，这将如何影响中国外汇市场的稳定性？  
   Note: 问题涉及美联储的政策变化及其对中国外汇市场稳定性的影响，不依赖于特定文档或上下文中的局部指代。即使没有原始文档，这个问题仍然具有独立的意义。
50. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外资通过债券市场流入中国对外汇市场稳定性有何影响？  
   Note: 问题涉及外资通过债券市场流入中国对外汇市场稳定性的影响，不依赖于特定文档或局部指代，因此问题本身独立成立。
51. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 金融系统在深化改革开放方面有哪些具体措施？  
   Note: 问题询问金融系统深化改革开放的具体措施，不涉及特定文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
52. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 金融风险防控方面有哪些措施被采取来提升金融监管科技水平？  
   Note: 问题涉及金融风险防控和金融监管科技水平的提升，讨论对象明确，不依赖特定文档或局部指代，因此即使没有原始文档，问题本身仍然成立。
53. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 今年上半年外汇衍生品交易规模有什么变化？  
   Note: 问题中的“今年上半年”和“外汇衍生品交易规模”是明确的时间范围和主题，不依赖于具体的文档内容。因此，即使没有原始文档，这个问题仍然是有意义的。
54. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 中国当前的金融政策有哪些特点，以及金融领域目前面临哪些主要挑战？  
   Note: 问题涉及中国当前的金融政策和挑战，这些问题不依赖于特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
55. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 《关于支援新型离岸国际贸易发展有关问题的通知》中提到了哪些防范跨境资金流动风险的措施？  
   Note: 问题中的《关于支援新型离岸国际贸易发展有关问题的通知》是一个具体的文件名称，不依赖于文档、表格或编号。问题询问的是该文件中提到的措施，不依赖于文档的具体内容，因此问题本身独立成立。
56. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中国企业和银行业在对外投资方面有哪些不同的策略和成果？  
   Note: 问题涉及中国企业和银行业在对外投资方面的策略和成果，这些概念是普遍存在的，不依赖于特定文档。问题本身独立成立，不依赖原始文档中的局部指代。
57. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 如果未来跨境资本波动继续加大，外汇局会采取哪些措施？  
   Note: 问题中的“外汇局”是一个特定机构，但问题不依赖于特定文档或表格，而是询问该机构在特定情况下的措施。因此，即使没有原始文档，问题本身仍然成立。
58. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中国商业银行境外分支机构的发展与中国企业海外投资并购活动相比，有哪些不同的特点和发展速度？  
   Note: 问题涉及两个不同的主题：中国商业银行境外分支机构的发展和中国企业海外投资并购活动。虽然这两个主题都是国际经济活动的一部分，但问题本身并没有依赖特定的文档、表格或编号，因此可以独立成立。
59. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 请问国有商业银行中长期外债余额管理的核定及管理原则与余额管理的考核与监管有何不同？  
   Note: 问题涉及国有商业银行中长期外债余额管理的核定及管理原则与考核与监管的不同之处，这些问题都是金融管理领域的概念，不依赖于特定文档或上下文。
60. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 在2015年至2017年初，外汇市场遇到了哪些挑战，政府采取了哪些措施来应对？  
   Note: 问题中包含时间范围和特定领域（外汇市场），但未明确指出具体文档或表格，因此问题本身可以独立成立，不依赖特定上下文。
61. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请对比美联储货币政策调整和中国外汇局采取的措施，它们分别对中国国际收支和外汇市场有什么影响？  
   Note: 问题涉及美联储货币政策调整和中国外汇局采取的措施，以及它们对中国国际收支和外汇市场的影响。虽然问题中提到了‘它们’，但根据上下文可以推断出所指对象，因此不依赖当前文档。问题本身独立成立。
62. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 为了建设忠诚干净担当的干部队伍，国家外汇管理局采取了哪些监督管理措施？  
   Note: 问题中的“为了建设忠诚干净担当的干部队伍”和“国家外汇管理局”提供了明确的问题背景和主体，不依赖于具体的文档内容。虽然“哪些监督管理措施”可能需要具体文档来回答，但问题本身在脱离文档的情况下仍然成立。
63. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请问外汇局在反洗钱领域采取了哪些措施，并取得了哪些成效？  
   Note: 问题中的“外汇局”和“反洗钱领域”是明确的概念，不依赖于特定文档或上下文。问题询问的是措施和成效，这些信息可以通过一般知识或公开资料获得，因此问题本身独立成立。
64. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇局计划加强对企业尤其是中小企业的汇率风险管理宣传培训和辅导，这可能如何影响外资投资境内债券市场？  
   Note: 问题涉及外汇局对企业汇率风险管理的计划，以及这一计划可能对外资投资境内债券市场的影响。问题本身不依赖于特定文档或上下文中的具体信息，因此可以独立成立。
65. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 在当前的投融资体制改革中，政府的新角色和职能有哪些变化？  
   Note: 问题涉及投融资体制改革和政府角色变化，但未明确具体文档或表格，因此问题本身独立成立，不依赖原始文档。
66. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中小微企业与大型企业在汇率避险成本方面有哪些不同？  
   Note: 问题涉及中小微企业和大型企业在汇率避险成本方面的比较，不依赖于特定文档或上下文中的具体公司或金额，因此即使没有原始文档，问题本身仍然成立。
67. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请对比银行存款投资策略和其他金融工具投资策略的特点和限制。  
   Note: 问题明确要求对比银行存款投资策略和其他金融工具投资策略的特点和限制，不涉及具体文档或局部指代，因此问题本身独立成立。
68. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 那么在企业投资管理方面，政府采取了哪些改革措施？  
   Note: 问题中的“那么”和“在企业投资管理方面”提供了足够的信息，不依赖于特定的文档或上下文。虽然“政府采取了哪些改革措施”可能需要特定领域的知识，但问题本身独立成立，不依赖原始文档。
69. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请综合介绍当前中国金融监管面临的主要挑战和金融监管改革的重点措施。  
   Note: 问题涉及当前中国金融监管的挑战和改革措施，这些问题和措施是普遍存在的，不依赖于特定的文档或上下文。
70. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 如果西安银行在2019年遇到了利率上升100基点的情况，那么它的利息净收入会有什么变化？  
   Note: 问题中明确提到了西安银行和利率上升的情况，但未提及具体的文档或表格，因此问题本身独立成立，不依赖原始文档。
71. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 2020年上半年，中国外汇市场的稳定性和人民币资产的投资价值相比，哪个表现得更为突出？  
   Note: 问题中提到了具体的时间段（2020年上半年）和比较对象（中国外汇市场的稳定性和人民币资产的投资价值），但没有明确指出是哪个文档或材料中的内容，因此可以认为问题本身独立成立，不依赖原始文档。
72. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 海南自由贸易港的金融科技创新和跨境移动支付便利化措施，将如何影响人民币在国际支付系统中的地位？  
   Note: 问题涉及海南自由贸易港的金融科技创新和跨境移动支付便利化措施对人民币国际支付地位的影响，这些问题具有普遍性，不依赖于特定文档或上下文。
73. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 晋商消费金融在过去的业务中存在哪些问题，这些问题是否可能影响其对个人征信报告的准确性和公司的整体信誉？  
   Note: 问题中的“晋商消费金融”是一个具体的公司名称，但问题本身并不依赖于具体的文档内容，而是询问公司业务中存在的问题及其可能的影响，因此问题本身是独立成立的。
74. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请简述国家外汇管理局最近关于改革和规范资本项目结汇管理政策的主要内容和影响。  
   Note: 问题中的“国家外汇管理局”“改革和规范资本项目结汇管理政策”等关键信息明确，不依赖当前文档、表格或文档编号；即使不给原始材料，这仍然是一个客观成立的问题。
75. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 厦门国际银行珠海分行和华侨永亨银行（中国）有限公司北京分行在违规办理内保外贷案中分别受到了哪些处罚措施？  
   Note: 问题中提到了具体的银行名称和违规行为，但没有提及具体的文档或编号，因此问题本身独立成立，不依赖原始文档。
76. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 美国政府在次级抵押贷款市场政策的变化对2008年金融市场资产净值下降有何影响？  
   Note: 问题涉及美国政府在次级抵押贷款市场的政策变化及其对2008年金融市场资产净值下降的影响，这些问题都是可以独立于具体文档讨论的，因此不依赖于特定文档的上下文。
77. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请介绍美国政府在金融监管方面的行为，特别是在反洗钱措施方面，以及这些行为如何影响了金融市场的稳定性？  
   Note: 问题涉及美国政府在金融监管方面的行为，特别是反洗钱措施，以及这些行为对金融市场稳定性的影响。这些问题具有普遍性，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
78. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中国建设银行理财产品在保障本金及收益安全方面与收取的固定费用之间有什么对比性特点？  
   Note: 问题涉及中国建设银行的理财产品，讨论了保障本金及收益安全与收取的固定费用之间的关系，但没有具体依赖文档中的局部指代，因此问题本身独立成立。
79. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 最近房地产市场风险有哪些表现？  
   Note: 问题中的“最近”和“房地产市场风险”提供了足够的信息，不依赖于特定的文档或上下文。虽然“表现”可能需要具体数据来详细说明，但问题本身在逻辑上是成立的，不依赖于文档中的局部指代。
80. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中国在反洗钱方面都采取了哪些具体措施，特别是在外汇管理和跨境资金转移方面？  
   Note: 问题涉及中国反洗钱措施，虽然提到了外汇管理和跨境资金转移，但没有具体依赖文档中的局部指代，因此问题本身独立成立。
81. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请综合介绍中国的外汇管理政策和跨境资本流动管理策略，包括对外直接投资和外商来华投资的情况。  
   Note: 问题涉及中国的外汇管理政策和跨境资本流动管理策略，这些主题是宏观政策领域，不依赖于特定文档或局部指代，因此问题本身独立成立。
82. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 今年以来，人民银行和外汇局为了稳住经济基本盘采取了哪些措施？  
   Note: 问题中的“今年以来”“人民银行和外汇局”“稳住经济基本盘”都是宏观概念，不依赖于特定文档或局部内容，因此即使没有原始文档，问题本身仍然成立。
83. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 海南自由贸易港实施的外汇管理新举措对中国外汇市场供求平衡有什么潜在影响？  
   Note: 问题涉及海南自由贸易港的外汇管理新举措及其对中国外汇市场供求平衡的潜在影响，这些问题都是宏观层面的，不依赖于具体的文档或局部指代。
84. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 外汇局为了服务实体经济并管理汇率风险，采取了哪些措施，并且这些措施是如何通过打击非法跨境金融活动来维护外汇市场稳定的？  
   Note: 问题涉及外汇局采取的措施及其与打击非法跨境金融活动的关系，这些问题虽然需要具体知识或数据来回答，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
85. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 在2019年美联储加息放缓和中国金融业对外开放的背景下，中国外汇市场的表现如何，未来有哪些可能的发展趋势？  
   Note: 问题中提到了具体的年份和事件（2019年美联储加息放缓和中国金融业对外开放），但问题本身并不依赖于特定的文档或表格，因此可以独立成立。
86. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 2017年上半年中国外汇市场供求趋向平衡的情况与同期个人外汇业务政策变化有何关联？  
   Note: 问题涉及两个具体的时间段和政策变化，但并未明确指出依赖的文档或表格，因此可以认为问题本身独立成立，不依赖原始文档。
87. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 华为在5G技术和AR技术方面的最新进展有哪些，它们对金融科技领域有什么潜在影响？  
   Note: 问题涉及华为在5G技术和AR技术方面的最新进展，以及这些进展对金融科技领域的潜在影响。虽然问题提到了华为和特定技术，但没有明确依赖文档中的具体内容，因此可以独立成立。
88. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 广发银行是如何解决中小企业融资难、融资贵问题的，以及它在市场竞争中有哪些创新策略？  
   Note: 问题涉及广发银行这一特定实体，以及该实体在解决中小企业融资难、融资贵问题和市场竞争中的策略。这些问题虽然需要特定知识，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
89. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 美国的健康保险市场是如何通过ACA（患者保护与平价医疗法案）进行改革的，这些改革包括哪些主要内容和影响？  
   Note: 问题询问了美国健康保险市场通过ACA的改革情况，包括主要内容和影响。问题中的关键词如‘美国健康保险市场’、‘ACA’、‘改革’、‘主要内容’和‘影响’都是明确且不依赖于特定文档的，因此即使没有原始文档，问题本身仍然成立。
90. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 中国政府在深化投融资体制改革中是如何通过政策措施促进企业投资自主权和融资渠道畅通的？  
   Note: 问题涉及中国政府在投融资体制改革中的政策措施，虽然需要具体政策内容作为背景，但问题本身不依赖于特定文档或表格中的局部指代，因此可以独立成立。
91. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请问在境外直接投资管理和境内外汇账户管理方面，外汇管理局的最新政策调整有哪些不同？  
   Note: 问题涉及外汇管理局的最新政策调整，虽然需要具体知识来回答，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
92. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 请介绍中国外汇管理部门在防范跨境资金流动风险方面采取了哪些措施，并说明这些措施的具体内容和效果。  
   Note: 问题询问中国外汇管理部门在防范跨境资金流动风险方面采取的措施及其效果，这些问题不依赖于特定文档或上下文，因此可以独立成立。
93. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: RCEP对中国外贸出口有哪些积极影响？  
   Note: 问题询问RCEP对中国外贸出口的积极影响，RCEP是一个具体的国际协定，其对中国外贸出口的影响是一个客观存在的事实，不依赖于特定文档或上下文。
94. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 人民币国际化和跨境使用范围的扩大对中国企业进行外贸易和境外投资有哪些积极影响？  
   Note: 问题涉及人民币国际化和跨境使用范围的扩大对中国企业的影响，虽然涉及具体的经济现象，但问题本身不依赖于特定的文档、表格或编号，因此可以独立成立。
95. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请介绍一下美国健康保险市场的发展历程，以及ACA（歐巴馬健保）对其产生了哪些影响？  
   Note: 问题涉及美国健康保险市场的发展历程和ACA的影响，这些问题具有普遍性，不依赖于特定文档或上下文。
96. `type=none` `split=gen_datas_split_train_en_filename`  
   Query: 美联储货币政策调整对中国外汇市场有何影响，结合外资购债放缓的情况，未来中国外汇市场的趋势如何？  
   Note: 问题涉及美联储货币政策调整、中国外汇市场以及外资购债放缓的情况，这些问题虽然与特定文档相关，但问题本身不依赖于特定文档的局部指代，可以独立成立。
97. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 美联储加息对金融市场有什么影响？  
   Note: 问题涉及美联储加息和金融市场之间的关系，不依赖于特定文档或上下文中的具体信息。即使没有原始文档，这个问题仍然具有实际意义。
98. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 人民币加入SDR后对中国跨境资金流动有哪些影响？  
   Note: 问题关注的是人民币加入SDR后的影响，这是一个具体的事件及其影响的问题，不依赖于特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
99. `type=implicit_subject` `split=gen_datas_split_test_en_filename`  
   Query: 那么后期外汇局将采取哪些措施？  
   Note: 问题中的“后期”和“外汇局”可能需要依赖特定文档的上下文来明确时间范围和主体，但问题本身并不直接依赖文档编号或局部指代，因此可以认为问题在某种程度上是独立的。
100. `type=none` `split=gen_datas_split_test_en_filename`  
   Query: 请问什么是ACA，它是如何影响美国的健康保险市场的？  
   Note: 问题询问ACA的定义及其对美国健康保险市场的影响，这些问题不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=implicit_subject` `split=n/a`  
   Query: 受疫情影响的企业可以如何利用人民银行的政策来通过跨境融资缓解资金压力？  
   Note: 问题中的“受疫情影响的企业”和“人民银行的政策”是明确的概念，但“如何利用”暗示了需要具体到政策细节，这可能依赖于特定文档中的信息。此外，“跨境融资”和“资金压力”可能需要具体到文档中的内容才能完全理解。因此，问题在脱离原始文档后可能无法完全成立。
2. `type=implicit_subject` `split=n/a`  
   Query: 深圳欣锐科技股份有限公司在2020年新设的子公司对当年的货币资金有何影响？  
   Note: 问题中明确提到了“深圳欣锐科技股份有限公司”和“2020年新设的子公司”，这两个指代依赖于当前文档，没有提供足够的信息来判断问题是否独立成立。因此，问题本身不独立成立，依赖于上下文中的具体公司信息。
3. `type=implicit_subject` `split=n/a`  
   Query: 请对比人民币汇率改革和境外取现额度限制政策，这两者对跨境资本流动有何不同影响？  
   Note: 问题涉及两个具体政策及其对跨境资本流动的影响，但问题中未明确指出这两个政策的具体内容，因此需要依赖原始文档来理解这两个政策的细节。
4. `type=implicit_subject` `split=n/a`  
   Query: 政府采取了哪些措施来支持房地产市场？  
   Note: 问题中的“政府”和“房地产市场”是明确的概念，但“采取了哪些措施”需要依赖具体文档中的信息才能回答，因此问题本身在脱离文档后不成立。
5. `type=implicit_subject` `split=n/a`  
   Query: 请问华夏理财产品在风险管理方面采取了哪些措施，并且可能的收益情况是怎样的？  
   Note: 问题中的“华夏理财产品”和“风险管理方面”是明确的概念，但“可能的收益情况”可能依赖于特定的文档内容，因此问题部分依赖于上下文。
6. `type=implicit_subject` `split=n/a`  
   Query: 中国企业“走出去”战略中，政府采取了哪些措施来保障企业和员工的海外利益，并且银行业是如何适应这一战略的？  
   Note: 问题中包含对“中国企业‘走出去’战略”的提问，但具体到‘政府采取了哪些措施’和‘银行业是如何适应这一战略的’部分，依赖于特定的背景和上下文信息，如具体的国家、时间等，因此问题本身不完全独立于原始文档。
7. `type=specific_entity` `split=n/a`  
   Query: 如果我持有的上投摩根富时发达市场REITs指数型证券投资基金（QDII）的人民币份额在估值日的基金资产净值发生变化，这将如何影响我的基金份额净值？  
   Note: 问题依赖于特定的基金名称和类型，以及估值日的基金资产净值变化，这些问题都是基于特定文档的上下文。没有这些上下文信息，问题本身不成立。
8. `type=specific_context` `split=n/a`  
   Query: 在当前就业市场压力下，国有大行的校园招聘策略是怎样的，特别是对金融科技人才的需求有哪些特点？  
   Note: 问题中的“当前就业市场压力下”和“国有大行”的校园招聘策略以及金融科技人才的需求特点都依赖于特定的就业市场环境和公司政策，这些问题需要具体上下文才能准确回答。
9. `type=document_reference` `split=n/a`  
   Query: 请对比广东长青集团股份有限公司2021年度报告中可转换公司债券与其他金融工具的信用风险和流动性风险。  
   Note: 问题中明确提到了广东长青集团股份有限公司2021年度报告中的可转换公司债券和其他金融工具，以及需要对比的信用风险和流动性风险。然而，问题依赖于特定公司的年度报告，没有提供足够的信息来判断其是否独立成立。因此，问题本身不独立成立，需要依赖上下文中的具体文档。
10. `type=specific_entity` `split=n/a`  
   Query: 中国建筑股份有限公司在2020年发行的不同债券的利率有何不同，这些债券面临的外汇风险如何？  
   Note: 问题中包含“中国建筑股份有限公司”和“2020年发行的不同债券”等具体信息，这些信息依赖于原始文档，因此问题本身不独立成立。
11. `type=numerical_assumption` `split=n/a`  
   Query: 如果一家企业在人民币对美元汇率为6.5时有100万美元的敞口，预计汇率会上升到7，那么该企业在未采取任何汇率风险管理措施的情况下，其潜在的汇率风险敞口将增加多少人民币？  
   Note: 问题中包含对特定汇率和金额的假设，以及未采取汇率风险管理措施的情况，这些假设和情况可能依赖于特定文档中的数据。因此，问题本身依赖于特定的上下文信息。
12. `type=deictic_reference` `split=n/a`  
   Query: 那么在这个试验区内，有哪些鼓励跨境投融资创新的措施呢？  
   Note: 问题中的“这个试验区”指代不明，需要依赖前文或原始材料才能确定具体指代，因此脱离文档后问题本身不成立。

</details>

## open_australian_legal_qa

- 源数据集名：`open_australian_legal_qa_qa_query_routing_v1`
- 边界说明：用于 query routing 的澳大利亚 case law + legislation 法律问答子集，要求 query 同时暴露澳大利亚法域语义与 case/legislation 问答形态
- 最终通过：`636`
- 未通过 judgments：`179`
- 聚类数：`795`
- `selected/cluster = 0.800`
- 失败类型 Top-5：`case_reference:160, document_reference:9, legal_case_reference:2, document_local_reference:1, document_specific_reference:1`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: What was the court order in the case of LED Builders Pty Ltd v Eagle Homes Pty Ltd [1996] FCA 633?  
   Note: 问题明确指出了案件名称和法院，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
2. `type=none` `split=train`  
   Query: What were the three matters of dispute in the case of Hennessy v Patrick Stevedores Operations & Anor (No 2) [2014] NSWSC 1850 in New South Wales?  
   Note: 问题明确指出了案件名称和法院，但未提及具体案件内容或文档，因此问题本身独立成立，不依赖原始文档。
3. `type=none` `split=train`  
   Query: In the case of R v AD [2008] NSWCCA 289, what was the Crown's complaint about special circumstances and how did the respondent address it?  
   Note: The query specifies a case reference and asks about the Crown's complaint and the respondent's address, which are specific to the case. It does not depend on any local references within a document, table, or figure. The question is clear...
4. `type=none` `split=train`  
   Query: In the case of Ainsworth v. Burden [2006] NSWCA 199, who was the recipient of the letter containing serious allegations against the appellant and what was the recipient's capacity?  
   Note: 问题明确指出了案件名称和需要查询的具体信息，不依赖于任何特定文档的局部引用，因此即使没有原始文档，问题本身仍然成立。
5. `type=none` `split=train`  
   Query: In the case of SAINT v JOHN FAIRFAX PUBLICATIONS PTY LTD [2003] NSWSC 580, what is the issue that the court is concerned with?  
   Note: The query specifies a case citation and asks about the issue the court is concerned with. The case citation itself is a universally identifiable reference and does not depend on any specific document. The question is about a legal issue,...
6. `type=none` `split=train`  
   Query: In the case of W O v DIRECTOR OF PUBLIC PROSECUTIONS (NSW) [2009] NSWCCA 275, what was the defence put forward by the accused?  
   Note: 问题中提到了具体的案例名称和被告，但没有提及任何依赖文档的局部指代，因此问题本身独立成立。
7. `type=none` `split=train`  
   Query: In the case of Nommack (No 100) Pty Limited v FAI Insurances Limited (in Liquidation) [2003] NSWSC 359, what was the Master's conclusion regarding the plaintiff's claim?  
   Note: 问题明确指出了案件名称和原告的索赔，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
8. `type=none` `split=train`  
   Query: In the case of GR v Secretary, Department of Communities and Justice; Secretary, Department of Communities and Justice v BW (a pseudonym) [2021] NSWCA 157, what was the stance of the independent legal representative for AB regarding the appointment of a guardian ad litem under s 98(2A) of the Care Act?  
   Note: The query references a specific legal case and mentions a legal act, but it does not depend on document-local references such as document numbers, tables, or specific entities within the document. The question is context-independent as i...
9. `type=none` `split=train`  
   Query: In the case of Dowsett v King (No 2) [2020] NSWSC 6, what was the nature of Mrs Dowsett's claim and how did it relate to the court's jurisdiction?  
   Note: The query references a specific legal case, which is a known entity. The question asks about the nature of a claim and its relation to the court's jurisdiction, which are aspects that can be understood without the original document. The ...
10. `type=none` `split=train`  
   Query: In the case of Tyndall v AGP [2001] NSWSC 224, what was the defendant's contention regarding the use of insider information?  
   Note: 问题明确指出了案件名称和具体问题，不依赖于任何特定文档或上下文信息，因此可以独立成立。
11. `type=none` `split=train`  
   Query: In the case of Mullens v Sydney West Area Health Service [2011] NSWSC 346, what was the court's decision regarding the defendant's claim that the action was not maintainable due to the expiration of the limitation period?  
   Note: The query references a specific legal case and asks about the court's decision on a specific claim. The query is context-independent as it does not rely on any local references within a document, table, or figure. It is a direct question...
12. `type=none` `split=train`  
   Query: In the case of Bhullar v Minister for Immigration and Citizenship [2010] FCA 1337, what was the reason for Mr Bhullar's incorrect application and how did the court view his position?  
   Note: The query specifies a case name and asks for reasons and the court's view, which are context-independent details. The question does not rely on any document-local references.
13. `type=none` `split=train`  
   Query: What is the responsibility of a person using material from the judgment or decision of the Industrial Relations Commission of New South Wales in the case of Decision Number Not in Use [2008] NSWIRComm 1067?  
   Note: 问题明确指出了特定的判决编号和机构，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
14. `type=none` `split=train`  
   Query: What was the decision in the case of C & C Investment Trading Pty Ltd v Strathfield Municipal Council [2015] NSWLEC 1243 in the Land and Environment Court of New South Wales?  
   Note: 问题明确指出了案件名称和法院，不依赖于任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
15. `type=none` `split=train`  
   Query: In the case of ASIC v Hutchings [2001] NSWSC 522, what was the court's stance on the winding up of the third and fourth defendants?  
   Note: 问题中提到了具体的案例名称和法院，但没有提及文档、表格或文档编号，因此问题本身独立成立，不依赖原始文档。
16. `type=none` `split=train`  
   Query: In the case of D'Anglers' Paradise Pty Ltd v MMI General Insurance Australia Ltd [1997] FCA 1230, what was the respondent's request and on what basis was it made?  
   Note: 问题明确指出了案件名称和需要查询的具体内容（即被告的请求及其依据），不依赖于任何特定文档或上下文信息，因此可以独立成立。
17. `type=none` `split=train`  
   Query: In the case of STATE OF NEW SOUTH WALES v. BAHMAD [2004] NSWCA 287, was Mr. Bahmad's claim considered a "work injury" as defined in the Workers Compensation Legislation Further Amendment Act 2001?  
   Note: The query references a specific legal case and legislation, which are context-independent. The question is clear and does not rely on any local references within a document. It is a question about the interpretation of a legal case and l...
18. `type=none` `split=train`  
   Query: Who represented the State of Victoria and the State of New South Wales in the case of Members of the Yorta Yorta Aboriginal Community & Ors v The State of Victoria & Ors [1995] FCA 1173?  
   Note: 问题中提到了具体的案件名称和年份，但没有明确指出问题所依赖的文档或上下文信息。因此，问题本身独立成立，不依赖原始文档。
19. `type=none` `split=train`  
   Query: In the case of Re Leczynski, Bogdan Ex Parte Hont, Helen Elene [1997] FCA 347, what was the court's decision regarding Mr. Leczynski's application for a stay?  
   Note: The query references a specific case and asks about the court's decision, which is context-independent. The case name and the nature of the application provide enough information for the question to make sense without the original document.
20. `type=none` `split=train`  
   Query: In the case of Schulz v Medical Board of Queensland [2001] FCA 1771, did the Board have an obligation to consider whether or not to impose a condition in every case under Section 33(2)?  
   Note: The query references a specific legal case and section of a law, which are context-independent. The question is clear and does not rely on any local references within a document.
21. `type=none` `split=train`  
   Query: In the case of Desane Properties Pty Limited v State of New South Wales [No2] [2018] NSWSC 738, what was the outcome of Desane's claim for misleading or deceptive conduct?  
   Note: 问题明确指出了案件名称和具体要求，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
22. `type=none` `split=train`  
   Query: In the case of R v Keli LANE [No 17] [2010] NSWSC 1544, did the defence raise the issue of infanticide?  
   Note: 问题明确指出了案件名称和具体文件编号，不依赖于文档内容本身，因此即使没有原始文档，问题仍然成立。
23. `type=none` `split=train`  
   Query: What does section 13 of the Administration and Probate Act 1903 include according to its natural meaning as interpreted in the case of Webb (Master-in-Equity of Victoria) v McCracken [1906] HCA 45?  
   Note: The query is specific about the section of a legal act and a case interpretation. It does not rely on any document-local references and can be understood independently of any specific document. The question is context-independent as it s...
24. `type=none` `split=train`  
   Query: In the case of Dogrow Pty Ltd v Teakdale Pty Ltd [2013] NSWSC 726, what were the two bases on which Teakdale disputed Dogrow's right to transfer the Gaming Machine Entitlements (GMEs)?  
   Note: 问题明确指出了案件名称和具体争议点，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
25. `type=none` `split=train`  
   Query: In the case of Legal Services Commissioner v Livers [2019] NSWCATOD 180, what was the respondent's argument regarding the alteration of the date on an audiogram from 2012 to 2014?  
   Note: 问题中提到了具体的案例名称和日期变更的细节，但没有提到任何依赖文档的局部指代，因此问题本身独立成立。
26. `type=none` `split=train`  
   Query: What was the outcome of the appeal in the case of Satmell Investments Pty Ltd v Fairfield City Council [2018] NSWLEC 1388 in New South Wales?  
   Note: 问题中提到了具体的案件名称和编号，但没有提及任何依赖于文档的局部指代，因此问题本身独立成立。
27. `type=none` `split=train`  
   Query: What is the extent of government control over religious organisations in China as described in the case of Zhang v Minister for Immigration & Multicultural Affairs [2000] FCA 1682?  
   Note: 问题明确指出了案件名称和上下文，不依赖于文档中的局部指代，因此即使没有原始文档，问题本身仍然成立。
28. `type=none` `split=train`  
   Query: In the case of Tun Min Zan v Minister for Immigration & Multicultural Affairs [2001] FCA 473, what was the applicant's second ground for review and how did the court respond to it?  
   Note: The query specifies a case name and asks for details about the applicant's second ground for review and the court's response. These details are specific to the case and not dependent on any context outside the case itself. The query is c...
29. `type=none` `split=train`  
   Query: In the case of Health Care Complaints Commission v Chen (No.2) [2018] NSWCATOD 130, what were the Tribunal's concerns about the respondent's conduct and understanding of his actions?  
   Note: 问题中提到了具体的案件名称和编号，但没有依赖文档中的局部指代，如文档编号、表格或特定公司等。因此，即使没有原始文档，问题本身仍然成立。
30. `type=none` `split=train`  
   Query: What action was taken by Conor Annesley, a delegate of the Chief Executive Officer, under Section 269SD(2) of the Customs Act 1901 in the Tariff Concession Revocation Order 103/2006?  
   Note: The query specifies a person, a legal section, and a document, but it does not rely on document-local references such as specific tables or sections. The question is context-independent as it can be understood without the original document.
31. `type=none` `split=train`  
   Query: Under the Wills Act 1970 (WA), what measures can the Court take to protect the privacy of persons to whom applications relate in proceedings under section 40?  
   Note: 问题明确指出了法律条款和具体要求，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
32. `type=none` `split=train`  
   Query: In the case of Taurino v Minister for Immigration and Multicultural and Indigenous Affairs [2004] FCA 1241, what conditions were imposed on the applicant upon his release from Wolston Correctional Centre?  
   Note: 问题明确指出了案件名称和申请人释放的地点，但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
33. `type=none` `split=train`  
   Query: What were the court orders in the case of Smithkline Beecham Biologicals (S.A.) v Novartis Vaccines and Diagnostics Inc [2007] FCA 1837 regarding the patent application and the proceedings?  
   Note: 问题明确指出了案件名称和涉及的具体内容（专利申请和诉讼程序），不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
34. `type=none` `split=train`  
   Query: What changes were made to the terminology regarding judges and magistrates in the Federal Circuit Court of Australia (Consequential Amendments) Act 2013 (Cth)?  
   Note: 问题明确指出了具体的法案名称和时间，不涉及文档、表格或编号等局部指代，因此即使没有原始文档，问题本身仍然成立。
35. `type=none` `split=train`  
   Query: What was the decision in the case of Charan v Commonwealth Bank of Australia [2015] NSWSC 411 in the New South Wales jurisdiction?  
   Note: 问题明确指出了案件名称和法院，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
36. `type=none` `split=train`  
   Query: What are the principles governing applications for stays of proceedings based on the doctrine forum non conveniens in the Commonwealth jurisdiction, as outlined in the case of Voth v Manildra Flour Mills Pty Ltd?  
   Note: 问题明确指出了需要了解的原则和案例，不依赖于特定文档或表格中的局部指代，因此即使没有原始材料，问题本身仍然成立。
37. `type=none` `split=train`  
   Query: In the case of New South Wales Aboriginal Land Council v Minister Administering the Crown Lands Act [2011] NSWLEC 147, why was Davis AC precluded from assisting the Court in respect of the appeal?  
   Note: The query references a specific legal case and a named individual, which are context-independent. The question seeks an explanation for a legal decision, which can be answered without the original document.
38. `type=none` `split=train`  
   Query: When does the Terrorism (Extraordinary Powers) Act 2005 (WA) expire and what happens to any warrants, authorisations or appointments made under the Act?  
   Note: 问题询问的是关于《2005年恐怖主义（非常权力）法案》（WA）的到期时间和相关授权的命运，这些问题不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
39. `type=none` `split=train`  
   Query: In the case of Lee and anor v Song and anor [2004] NSWIRComm 335, what was the joint venture agreement between the second applicant and the second respondent?  
   Note: 问题中包含具体的案件名称和编号，但问题本身不依赖于文档内容，可以独立成立。
40. `type=none` `split=train`  
   Query: Who were the respondents in the case of Banks v State of Western Australia [2009] FCA 703?  
   Note: The query refers to a specific legal case, which is a well-defined entity. The question is context-independent as it does not require any additional information from the original document to make sense. It asks for the respondents in a k...
41. `type=none` `split=train`  
   Query: What were the grounds for review in the case of Chowdhury v Minister for Immigration and Multicultural Affairs [2001] FCA 278?  
   Note: 问题明确指出了案件名称和法院，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
42. `type=none` `split=train`  
   Query: What was the applicant's contention in the case of McGuirk v University of New South Wales [2011]NSWADT 182 regarding the handling of protected disclosures?  
   Note: 问题明确指出了案件名称和申请人，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
43. `type=none` `split=train`  
   Query: What is the test for joinder as stated in the case of Ross v Lane Cove Council [2014] NSWCA 50 in New South Wales?  
   Note: 问题明确指出了案件名称和地点，不依赖于任何特定文档或上下文，因此可以独立成立。
44. `type=none` `split=train`  
   Query: What was the issue raised by the applicants in the case of Lam v R (Cth); Lay v R (Cth); To v R (Cth) [2021] NSWCCA 242 in New South Wales?  
   Note: The query explicitly mentions a specific case name and jurisdiction, which are not dependent on any local references within a document. The question is context-independent as it can be understood without any additional information from a...
45. `type=none` `split=train`  
   Query: In the case of Dubow v Fitness First Australia Pty Ltd; Fitness First Australia Pty Ltd v Dubow [2012] NSWSC 128, what was the response to the proposed amendments to the Deed?  
   Note: The query references a specific legal case and a proposed amendment to a Deed. It does not contain any context-bound references such as document numbers, table names, or specific company or item references. The query is independent of an...
46. `type=none` `split=train`  
   Query: What was the decision in the case of Groves v Lake Macquarie City Council [2018] NSWLEC 1211 in the Land and Environment Court of New South Wales?  
   Note: 问题明确指出了案件名称和法院，不依赖于任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
47. `type=none` `split=train`  
   Query: In the case of Goldmate Group Pty Ltd v Ethnic Communications Pty Ltd [2022] NSWSC 69, what was the court's opinion regarding the authority of Ms Ludwell to engage the plaintiff?  
   Note: The query references a specific legal case and asks for the court's opinion on a particular matter. The question is context-independent as it does not require the original document to make sense. It is a direct question about the court's...
48. `type=none` `split=train`  
   Query: In the case of Al Toubi v Minister for Immigration & Multicultural Affairs [2001] FCA 1381, what were the reasons given for the applicant not being at risk of deportation from Syria?  
   Note: 问题中提到了具体的案例名称和申请人未被遣返的原因，这些信息不依赖于原始文档，因此问题本身独立成立。
49. `type=none` `split=train`  
   Query: What changes were made to the beneficial interest provisions in the Tax and Superannuation Laws Amendment (Employee Share Schemes) Act 2015 (Cth)?  
   Note: 问题明确指出了具体的法案名称和时间，不依赖于任何特定的文档或上下文信息，因此即使没有原始材料，问题本身仍然成立。
50. `type=none` `split=train`  
   Query: In the case of Wilson & Ors v State of New South Wales [2001] NSWSC 869, what were some of the issues with the Statement of Claim that could potentially cause prejudice, embarrassment, or delay in the proceedings?  
   Note: The query references a specific legal case and its Statement of Claim. It does not depend on any local references within a document, table, or figure. The question is context-independent as it can be understood without the original docum...
51. `type=none` `split=train`  
   Query: In the case of Joss v Crowe Horwarth (Aust) Pty Ltd [2017] NSWSC 568, what was the issue with the plaintiff's pleading regarding the "competent taxation advice" options?  
   Note: The query references a specific legal case and asks about a specific issue within that case. The question is context-independent as it does not require the original document to make sense. It is a direct question about the content of the...
52. `type=none` `split=train`  
   Query: In the case of Davison v Legal Profession Admission Board [2019] NSWSC 959, what were the allegations against Mr. Davison regarding his financial conduct and how were they resolved?  
   Note: 问题明确指出了案件名称和涉及的人物，询问的内容是案件中的具体指控及其解决方式，不依赖于特定文档的上下文信息。
53. `type=none` `split=train`  
   Query: When does the Corrections Amendment Act 2023 (Tas) commence?  
   Note: 问题明确指出了具体的法案名称和时间，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
54. `type=none` `split=train`  
   Query: In the case of Backoffice Investments v Campbell [2007] NSWSC 161, what was the court's stance on the continuation of an application for an order for share purchase after the company has been ordered to be wound up?  
   Note: The query is specific and refers to a legal case, which is a well-defined entity. The question asks about the court's stance on a particular legal issue, which does not depend on the original document. It is a context-independent question.
55. `type=none` `split=train`  
   Query: What actions did the special administrator take upon his appointment in the case of Onus v Registrar of Aboriginal and Torres Strait Islander Corporations [2017] FCA 798?  
   Note: 问题明确指出了案件名称和特殊管理员的任命，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
56. `type=none` `split=train`  
   Query: In the case of Mekhail v Hana; Mekail v Hana; In the Estate of Nadia Mekhail [2017] NSWSC 575, what was the court's decision regarding the use of court reporting or court recording?  
   Note: The query references a specific legal case and asks about the court's decision on a particular matter. The case name and the issue in question are clear and do not depend on any local references within a document. The query is context-in...
57. `type=none` `split=train`  
   Query: What was the primary judge's conclusion regarding the AAT's findings on the applicant's protection under Art 33(1) of the Convention in the case of Minister for Immigration & Multicultural Affairs v Betkhoshabeh [1999] FCA 980?  
   Note: 问题明确指出了案件名称、涉及的法律条款和判决结果，不依赖于任何特定文档或上下文信息，因此可以独立成立。
58. `type=none` `split=train`  
   Query: In the case of Brown, D.A. & Ors v Forest Hill Shopping Centre Pty Ltd & Ors [1995] FCA 614, what was the implied term of the lease that the First Respondent was supposed to adhere to?  
   Note: 问题明确指出了案件名称和需要判断的内容，不依赖于任何特定文档或上下文信息，因此可以独立成立。
59. `type=none` `split=train`  
   Query: In the case of Abel v Minister for Immigration & Multicultural Affairs [2001] FCA 1010, why was the applicant visited by the security forces?  
   Note: The query references a specific legal case, which is a known entity. The question is about the reasons for the applicant's visit by security forces, which is a context-independent detail of the case. The query does not depend on any loca...
60. `type=none` `split=train`  
   Query: In the case of The Commissioner of Taxation v. Cripps & Jones Holdings Pty Ltd [1987] FCA 666, can the court set aside assessments under section 99A if the Commissioner's opinion was vitiated by error?  
   Note: The query references a specific legal case and section of the law, which are context-independent. The question is about the legal implications and does not depend on any specific document, table, or figure.
61. `type=none` `split=train`  
   Query: What were the orders made by the court in the case of The State of New South Wales v White [2009] NSWSC 535?  
   Note: 问题明确指出了案件名称和法院，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
62. `type=none` `split=train`  
   Query: What were the Prosecutor's and Defendant's arguments in the case of Environment Protection Authority v Sell and Parker Pty Ltd [2007] NSWLEC 64 regarding the cause of the explosion?  
   Note: 问题中提到了具体的案件名称和双方当事人，但没有提及任何文档、表格或文档编号，因此问题本身独立成立，不依赖原始文档。
63. `type=none` `split=train`  
   Query: What were the grounds of review raised by the appellant in the case of SZGZC v Minister for Immigration and Citizenship [2008] FCA 669?  
   Note: 问题明确指出了案件名称和上诉人，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
64. `type=none` `split=train`  
   Query: What are the current assets of the plaintiff in the case of HUMPHRIES v PUBLIC TRUSTEE [2001] NSWSC 564?  
   Note: 问题中明确提到了案件名称和原告，但未提及任何文档或表格编号，因此问题本身独立成立，不依赖原始文档。
65. `type=none` `split=train`  
   Query: In the case of G&S Engineering Services Pty Ltd v MACH Energy Australia Pty Ltd [2019] NSWSC 407, what was the court's interpretation of clause 64.3(b) in relation to the "no injunction" provision in subclause 45.4(d)?  
   Note: The query specifies a case name, clause numbers, and a legal context. The question is specific and does not rely on any document-local references. It is a question about a legal interpretation that can be understood independently of the ...
66. `type=none` `split=train`  
   Query: What was the nature of the decision issued by Deputy President Asbury on 4 October 2013 in the case of Teys Australia Beenleigh Pty Ltd v Australasian Meat Industry Employees Union [2015] FCAFC 11?  
   Note: 问题中提到了具体的日期、人物、案件名称和文件编号，这些信息足够明确，不依赖于任何特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
67. `type=none` `split=train`  
   Query: In the case of Fox, Andrew James v St Barbara Mines Ltd [1998] FCA 306, what was the final step Mr. Fox took in the dispute resolution procedure?  
   Note: 问题中提到了具体的案例名称和人物，但未提及任何文档、表格或文档编号，因此问题本身独立成立，不依赖原始文档。
68. `type=none` `split=train`  
   Query: In the case of IC Pipes Pty Limited v DGS Trading Pty Limited [2022] NSWSC 951, what was the court's decision regarding Mr Blanch's request for disclosure of certain material?  
   Note: The query references a specific legal case and a party involved, Mr. Blanch. It does not depend on any document-local references such as document numbers, tables, or figures. The question is clear and makes sense without the original doc...
69. `type=case_reference` `split=train`  
   Query: What is the role of the court in relation to the views of experts or common trade knowledge in Australian law, as stated in the case of Firmagroup Australia Pty Ltd v. Byrne & Davidson Doors (VIC) Pty Ltd & Ors [1986] FCA 242?  
   Note: 问题明确指出了案件名称和澳大利亚法律中的法院角色，尽管依赖于特定案例，但问题本身独立成立，不依赖原始文档。
70. `type=none` `split=train`  
   Query: What was the decision in the case of Owners - Strata Plan No 51487 v Broadsand Pty Ltd [2002] NSWSC 770 in New South Wales?  
   Note: 问题明确指出了案件名称和地点，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
71. `type=none` `split=train`  
   Query: What were the orders made by RS HULME J in the case of BISSETT v DEPUTY STATE CORONER [2011] NSWSC 1182 in New South Wales?  
   Note: 问题中明确提到了案件名称和法官，但未提及任何文档或上下文信息，因此问题本身独立成立，不依赖原始文档。
72. `type=none` `split=train`  
   Query: What were the orders made by Gaudron J on 6 February 2003 in the case of Applicant S12/2003 v Refugee Review Tribunal [2003] FCA 1603?  
   Note: 问题中明确指出了日期、法官、案件编号和法院，这些信息足够独立于上下文，因此问题本身不依赖特定文档。
73. `type=external_knowledge` `split=train`  
   Query: In the case of SZHVX v Minister for Immigration & Citizenship [2007] FCA 1272, how did the Federal Magistrates Court respond to the applicant's claim that the Tribunal failed to properly apply the "real chance" test?  
   Note: The query references a specific case and legal context, which are not dependent on the original document. The question is clear and can be understood independently of any specific document. However, it does rely on external legal knowled...
74. `type=none` `split=train`  
   Query: What was the subject of appeal in the case of SMITH v RAY [1995] NSWCA 436 in the Supreme Court of New South Wales?  
   Note: 问题明确指出了案件名称和法院，不依赖于文档中的具体内容或局部指代，因此即使没有原始文档，问题本身仍然成立。
75. `type=none` `split=train`  
   Query: In the case of Perpetual Limited v Marwa Dilati and Khalid Ali Khalid [2011] NSWSC 1259, what was the court's view on Mr Khalid's right to remain in possession of the property?  
   Note: The query specifies a case name and asks about the court's view on a specific issue. The case name is a unique identifier and does not depend on the original document. The question is context-independent as it does not require any additi...
76. `type=none` `split=train`  
   Query: What were the representations relied upon in the case of Grundy, Arthur Henry & Anor v Lewis, John Bertram & Ors [1995] FCA 957 that were alleged to contravene sections 40 and 38 of the Trade Practices Act?  
   Note: The query is specific about a legal case and the sections of the Trade Practices Act it mentions. The references to the case name and sections are clear and do not depend on any local references within a document. The question is context...
77. `type=none` `split=train`  
   Query: What are the jurisdictional requirements under the Act for an owner of land to apply to the Court for an order to remedy, restrain or prevent damage to property on the land, or to prevent injury to any person, as a consequence of a tree situated on adjoining land, as per the decision in Bogan v Serrao [2023] NSWLEC 1517?  
   Note: 问题明确提到了具体的法律条款和案例，虽然需要依赖该案例的具体内容来回答，但问题本身独立成立，不依赖原始文档。
78. `type=none` `split=train`  
   Query: In the case of Brown v R [2020] NSWCCA 132, what was the offender's plea and how did it affect his sentence?  
   Note: The query references a specific legal case, which is a known entity. The question asks about the offender's plea and its impact on the sentence, which are details that can be understood independently of the original document. The query d...
79. `type=none` `split=train`  
   Query: What were the allegations made by the applicants in the case of Cunningham, A.D. & Ors v. National Australia Bank Ltd & Ors [1988] FCA 130?  
   Note: 问题明确指出了案件名称和当事人，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
80. `type=none` `split=train`  
   Query: What actions can the Supreme Court take after considering an application under section 78 of the Crimes (Appeal and Review) Act 2001 (NSW)?  
   Note: 问题明确指出了法律条款和机构，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
81. `type=none` `split=train`  
   Query: In the case of Morgan v Northern Territory of Australia [2013] FCA 1078, who are considered as the native title holders of the Badpa (Daly Waters) estate group?  
   Note: 问题明确指出了案件名称和需要查询的具体信息，不依赖于任何特定文档或上下文，因此可以独立成立。
82. `type=none` `split=train`  
   Query: In the case of Tomasetti v Brailey [2012] NSWSC 120, what was the proposed apportionment of the plaintiffs' obligations to pay the defendants' costs?  
   Note: 问题中提到了具体的案件名称和年份，但没有提及文档、表格或文档编号，因此不依赖当前文档。问题本身独立成立，不依赖原始文档。
83. `type=none` `split=train`  
   Query: In the case of Tran v Minister for Immigration & Multicultural & Indigenous Affairs [2004] FCA 509, what was the Tribunal's conclusion regarding the risk that the applicant posed to the community?  
   Note: 问题明确指出了案件名称和具体问题，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
84. `type=none` `split=train`  
   Query: In the case of Horsman v Commissioner of Main Roads [1999] FCA 736, what was the court's decision regarding the payment of costs?  
   Note: 问题明确指出了案件名称和具体问题，不依赖于任何特定文档或上下文，因此可以独立成立。
85. `type=none` `split=train`  
   Query: What were the findings of the Federal Magistrate in the case of SZNNK v Minister for Immigration and Citizenship [2009] FCA 1386 regarding the appellant's claims of jurisdictional error, breach of procedural fairness, and breach of natural justice?  
   Note: 问题明确指出了案件名称、联邦法官、上诉人的主张以及具体案件编号，这些问题都是独立于原始文档的，因此即使没有原始文档，问题本身仍然成立。
86. `type=none` `split=train`  
   Query: What were the claims made by the landlord, Robert Klewer, in the case of Klewer v Roberts [2018] NSWCATAP 225 in New South Wales?  
   Note: 问题明确指出了案件名称和当事人，不依赖于文档中的具体内容，因此即使没有原始文档，问题本身仍然成立。
87. `type=none` `split=train`  
   Query: What was the court's view on Professor Ingold's approach to the issue of compaction in the zone in the case of Baulderstone Hornibrook Engineering Pty Limited v Gordian Runoff Limited (formerly GIO Insurance Limited) & Ors [2006] NSWSC 583?  
   Note: 问题中提到了具体的案件名称和编号，但问题本身不依赖于案件的具体内容，而是询问法院对特定问题的看法，因此可以独立成立。
88. `type=none` `split=train`  
   Query: What is the plaintiff's claim in the case of Renshaw v New South Wales Lotteries [2020] NSWSC 360?  
   Note: 问题明确指出了案件名称和原告的索赔，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
89. `type=none` `split=train`  
   Query: What were the charges and penalties in the case of Anargiros v R [2016] NSWCCA 134 in New South Wales?  
   Note: 问题明确指出了案件名称和地点，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
90. `type=none` `split=train`  
   Query: What were the allegations made by the applicant against the third respondent and Sheedy in the case of Laing v Construction, Forestry, Mining and Energy Union [2005] FCA 765?  
   Note: 问题明确指出了案件名称和涉及当事人，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
91. `type=none` `split=train`  
   Query: In the case of NADH v Minister for Immigration and Multicultural and Indigenous Affairs [2004] FCA 830, what was the Tribunal's finding regarding the applicants' fear of persecution if they were to relocate to Dhaka, Bangladesh?  
   Note: 问题明确指出了案件名称、法庭、年份和具体问题，不依赖于任何特定文档或上下文信息，因此可以独立成立。
92. `type=none` `split=train`  
   Query: What was the final decision of the court in the case of Colbron v Freeman (No 2) [2014] NSWSC 1528 in New South Wales?  
   Note: 问题明确指出了案件名称和法院，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
93. `type=none` `split=train`  
   Query: In the case of WAIN v Minister for Immigration & Multicultural & Indigenous Affairs [2003] FCA 1281, what was the Tribunal's conclusion regarding the appellant's claim that he and his father had been summoned to join Mr Naqib in Panjsher in 1998?  
   Note: 问题明确指出了案件名称、上诉人和上诉内容，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
94. `type=none` `split=train`  
   Query: In the case of SZHKL v Minister for Immigration and Citizenship [2007] FCA 618, what was the reason for the Tribunal's decision and what was the outcome of the application for an extension of time?  
   Note: The query references a specific legal case, which is a known entity. The question asks for the reasons for the Tribunal's decision and the outcome of the application for an extension of time, which are details that can be understood inde...
95. `type=none` `split=train`  
   Query: In the case of Turner v R [2017] NSWCCA 304, what was the court's interpretation of the definition of child pornography?  
   Note: The query references a specific legal case and asks for the court's interpretation of a legal term. The query is context-independent as it does not rely on any document-local references and can be understood without the original document.
96. `type=none` `split=train`  
   Query: What was the decision in the case of Bailey v Gould [2011] NSWLEC 1062 in the Land and Environment Court of New South Wales?  
   Note: 问题明确指出了案件名称和法院，不依赖于任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
97. `type=none` `split=train`  
   Query: Who were the parties involved in the case of Chapman v United Super Pty Ltd [2013] NSWSC 592?  
   Note: 问题明确指出了案件名称和法院，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
98. `type=none` `split=train`  
   Query: What was the decision of the court in the case of Bushell v Northern Beaches Council [2022] NSWLEC 1397 in New South Wales?  
   Note: The query explicitly refers to a specific legal case, which is a concrete and identifiable entity. The question is context-independent as it does not require any additional information from the original document to make sense.
99. `type=none` `split=train`  
   Query: In the case of Perfection Dairies Pty Ltd v Finn [2006] NSWIRComm 137, what were the grounds of appeal by the appellant?  
   Note: The query specifies a case name and asks for the grounds of appeal by the appellant. The case name is a specific and identifiable legal case, and the query is asking for information related to that case. The query does not depend on any ...
100. `type=none` `split=train`  
   Query: What were the key issues in the case of Andrew Thomas V Parramatta City Council [2006] NSWLEC 387 in the Land and Environment Court of New South Wales?  
   Note: 问题中明确提到了案件名称和法院，但未提及任何文档编号或特定上下文信息，因此问题本身独立成立，不依赖原始文档。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=case_reference` `split=n/a`  
   Query: What was the reason for the order made in the case of Perpetual Trustee Company Limited v Stojcevski (No 3) [2015] NSWSC 110 in New South Wales?  
   Note: 问题依赖于特定案例的名称和地点，无法在没有原始文档的情况下独立理解。
2. `type=case_reference` `split=n/a`  
   Query: What were the instructions given to the first respondent and the applicants in the case of The Bell Group Ltd & Ors v Facom Australia Ltd & Ors [1987] FCA 74?  
   Note: The Bell Group Ltd & Ors v Facom Australia Ltd & Ors [1987] FCA 74 is a specific legal case reference. The query is asking for instructions given in that case, which is a context-bound reference. Without the original document, the query ...
3. `type=case_reference` `split=n/a`  
   Query: What was the outcome of the appeal in the case of Blue Water Constructions Pty Ltd v Hastings Council [2003] NSWLEC 347 in New South Wales?  
   Note: 问题中提到了具体的案件名称和地点，但问题本身依赖于案件的具体信息，这些信息只有在原始文档中才能找到。
4. `type=case_reference` `split=n/a`  
   Query: In the case of Central Land Council & Anor v. Chairman of the Liquor Commission of the Northern Territory [1985] FCA 233, what happened to the motor vehicle that was the property of Djana?  
   Note: 问题依赖于特定的案例名称和文档编号，无法在没有原始文档的情况下独立理解。
5. `type=document_reference` `split=n/a`  
   Query: In the case of Australasian Barrister Chambers Pty Ltd (in liquidation) [2017] NSWSC 245, what did Mr Sampson originally seek in his Interlocutory Process?  
   Note: 问题中包含文档编号 [2017] NSWSC 245，这表明问题依赖于特定的法律文档，因此脱离文档后问题本身不成立。
6. `type=case_reference` `split=n/a`  
   Query: In the case of Salar Blanco LLC [2022] NSWSC 1764, what was the concern raised about the proposed scheme for the Delaware merger under Australian law?  
   Note: 问题中提到了具体的案件编号和澳大利亚法律，这表明问题依赖于特定的法律文件和上下文。
7. `type=case_reference` `split=n/a`  
   Query: In the case of Kabic v Workers Compensation Nominal Insurer (No 3) [2017] NSWSC 1281, what were the opposing positions of the plaintiff and the defendants regarding the circumstances of the plaintiff's fall?  
   Note: The query specifies a case name and asks for the opposing positions of the plaintiff and defendants regarding specific circumstances. The case name is a clear and independent reference, but the question relies on the details of the case,...
8. `type=case_reference` `split=n/a`  
   Query: In the case of Searle B A v Keayes P & Ors [1994] FCA 1063, what was the defence and cross-claim of Brisalebe?  
   Note: 问题中提到了具体的案例编号和被告方，但没有提供足够的信息来独立理解问题。必须依赖原始文档来获取完整的案例背景和细节，因此问题本身不独立成立。
9. `type=case_reference` `split=n/a`  
   Query: In the case of Kostov v Gibson [2018] NSWSC 428, what was Ms Kostov's argument for seeking an adjournment and how did the court respond to it?  
   Note: The query is specific to a legal case and mentions a name (Ms Kostov) and a legal action (seeking an adjournment). It also asks for the court's response, which are all context-bound references to the case document. Without the original d...
10. `type=case_reference` `split=n/a`  
   Query: What medical procedures were carried out on the plaintiff in the case of Hanzic v. Cabramatta Community Centre Inc & Ors [1999] NSWSC 1205 to alleviate her pain?  
   Note: 问题中明确提到了案件名称和原告，但问题本身依赖于该案件的具体信息，包括原告的疼痛缓解措施，这些信息无法在没有原始文档的情况下独立确定。
11. `type=case_reference` `split=n/a`  
   Query: In the case of Legal Employment Consulting & Training Pty Ltd v Patterson & Anor [2010] NSWSC 130, what was the court's view on the argument that the defendants would be unjustly enriched if a costs order was made in their favour?  
   Note: The query references a specific legal case and asks about the court's view on a particular argument. The query is context-dependent as it requires knowledge of the case to understand the question.
12. `type=case_reference` `split=n/a`  
   Query: What was the reason given by the editorial committee of the Journal for not publishing the plaintiff's submission in the case of Gorman v Australasian Medical Publishing Company Pty Ltd [2002] NSWSC 701?  
   Note: 问题明确指出了期刊名称、编辑委员会、案件名称和编号，但问题本身依赖于具体案件文档中的信息，无法独立成立。

</details>

## scidqa

- 源数据集名：`scidqa_qa_query_routing_v1`
- 边界说明：用于 query routing 的 scientific paper rebuttal / clarification 可分子集，要求 query 明显表现出论文实验、结果或澄清交流语境
- 最终通过：`159`
- 未通过 judgments：`78`
- 聚类数：`226`
- `selected/cluster = 0.704`
- 失败类型 Top-5：`table_reference:15, figure_reference:12, document_reference:7, document_specific_reference:5, implicit_subject:5`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=test`  
   Query: The subinstructions/subtrajectories are concatenated together for data augmentation. Was there experiments comparing it against using data augmentation with the speaker-follower model? A: The reason why we concatenate sub-instructions/sub-trajectories together is to verify the conclusions in this paper but not for data augmentation:  
   Note: The query is asking about experiments comparing the concatenation of subinstructions/sub-trajectories with data augmentation using the speaker-follower model. The question is specific but does not rely on document-local references. It is...
2. `type=none` `split=test`  
   Query: The paper only shows results in low-dimensional domains (small graphs). Since score-based generative modelling also works in high-dimensional domains (such as images), it would be interesting to see if the method can be used for reward learning from scene images, for example.  
   Note: The query discusses the application of a method in different domains and mentions the possibility of using it for reward learning from scene images. It does not explicitly depend on any specific document, table, or figure, but it does im...
3. `type=none` `split=test`  
   Query: What is the major difficulty that prevents the proposed method from being applied to large images, e.g., 256x256 images? If one uses a small resolution setting to extract synthesized images (e.g., 64x64) and uses techniques like GAN to up-sample it larger (e.g., 128x128), does it bring good performance on large datasets (e.g., ImageNet)?  
   Note: The query discusses specific technical difficulties and methods related to image processing and does not rely on any document-local references. The question is self-contained and can be understood without reference to any specific docume...
4. `type=none` `split=test`  
   Query: Are the obtained explanations actually sparse as the importance scores are continuous? For example, a method can lead to a uniform importance score distribution over the nodes, i.e., all nodes are almost equally important. What are the results using entropy based metric for sparsity as proposed in [R1] which show that indeed the importance score distribution is not very uniform. [R1] Funke, Thorben, Megha Khosla, and Avishek Anand. "Zorro: Valid, sparse, and stable explanations in graph neural networks." arXiv preprint arXiv:2105.08621 (2021).  
   Note: The query discusses the uniformity of importance score distribution and refers to a specific research paper [R1]. The query is context-independent as it does not rely on any specific document, table, or figure. It is a general question a...
5. `type=none` `split=test`  
   Query: Discuss papers that model open-world setting as a continuously increasing KB?  
   Note: The query is specific and refers to a particular topic in the field of computer science. It does not depend on any document-local references such as document numbers, tables, or specific entities. The question is clear and can be underst...
6. `type=none` `split=test`  
   Query: How does CARD compare with methods in paper "What Uncertainties Do We Need in Bayesian Deep Learning for Computer Vision?" NIPS 2017, ( Equation 2 for regression uncertainty estimation)?  
   Note: 问题中提到了具体的论文标题和方程式，虽然这些信息在原始文档中，但问题本身不依赖于文档的上下文，因为它询问的是两种方法的比较，这是一个独立成立的问题。
7. `type=none` `split=test`  
   Query: During the first stages of training when the pseudo-labels are quite noisy, is it possible for the model to get stuck?  
   Note: 问题涉及模型训练阶段和伪标签的噪声问题，这些问题是通用的，不依赖于特定文档或上下文。
8. `type=none` `split=test`  
   Query: Isn't there any other state of the art methods to compare with?  
   Note: 问题询问是否存在其他与当前提及的“最先进方法”进行比较的方法，不依赖于特定文档或上下文中的具体方法，因此问题本身独立成立。
9. `type=none` `split=test`  
   Query: What is the novelty in the proposed VRL3 in comparison to related works such as MVP[1], PVR[2], R3M[3] which explore training encoders from out of domain data? References: [1] Xiao et al. Masked Visual Pre-training for Motor Control. arXiv 2022. [2] Parisi et al. The Unsurprising Effectiveness of Pre-Trained Vision Models for Control. ICML 2022. [3] Nair et al. R3M: A Universal Visual Representation for Robot Manipulation. arXiv 2022.  
   Note: 问题明确指出了VRL3与MVP[1], PVR[2], R3M[3]等作品的比较，虽然包含参考文献，但这些参考文献的提及并不影响问题的独立成立，因为问题本身可以独立理解。
10. `type=none` `split=test`  
   Query: Could you please compare the runtime for sampling between DPM-Solver and other methods.  
   Note: 问题明确要求比较DPM-Solver与其他方法的采样运行时间，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
11. `type=none` `split=test`  
   Query: Is PC a training algorithm?  
   Note: 问题直接询问PC是否是一种训练算法，不涉及任何特定文档或上下文，因此可以独立成立。
12. `type=none` `split=test`  
   Query: Can this method deal with larger-scale or more realistic scenarios? Like 3D Airfoil or more realistic fluids experiments (the particles in the fluids videos looks very toy demo).  
   Note: 问题询问该方法是否能够处理更大规模或更真实的场景，如3D翼型或更真实的流体实验。问题本身不依赖于特定文档或上下文，因此可以独立成立。
13. `type=none` `split=test`  
   Query: Performance with fine-tuning CLIP models  
   Note: 问题询问的是关于CLIP模型微调的性能，这是一个具体的技术问题，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
14. `type=none` `split=test`  
   Query: How to determine the best sparsity to trade-off performance in ID and OOD?  
   Note: 问题涉及机器学习中的概念和权衡，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
15. `type=none` `split=test`  
   Query: Compare and discuss similar work such as: Karazija L, Laina I, Rupprecht C. ClevrTex: A Texture-Rich Benchmark for Unsupervised Multi-Object Segmentation, NeurIPS Datasets&Benchmarks 2021. Proposes a benchmark and an analysis of a similar set of methods. The motivation for introducing a new dataset is based on the same intuition: current real-world datasets are too difficult. Additionally it comes to some of the same conclusions (e.g., texture vs. lighting vs. plain colors). Weis MA, Chitta K, Sharma Y, Brendel W, Bethge M, Geiger A, Ecker AS. Benchmarking Unsupervised Object Representations for Video Sequences. J. Mach. Learn. Res.. 2021 Analysis of similar concepts for video segmentation methods with a focus on occlusions. Many of the investigated methods are video extensions of the approaches in this paper.  
   Note: The query references specific papers and their content, which are not context-dependent. The question is about comparing and discussing similar work, which can be understood without the original document. The query does not rely on docum...
16. `type=none` `split=test`  
   Query: What's the advantage of PointNeXt compared with the voxel-based method? Especially for the large-scale outdoor scenes.  
   Note: 问题明确比较了PointNeXt和基于体素的方法，并特别提到了大规模室外场景，但没有依赖特定的文档或上下文信息。
17. `type=none` `split=test`  
   Query: In figure 5, how can DCG be compared with the method since they should use different Qtot (linear vs non linear)?  
   Note: 问题中明确提到了图5和DCG，以及它们应该使用不同的Qtot，但未提及具体的文档或上下文，因此问题本身独立成立，不依赖原始文档。
18. `type=none` `split=test`  
   Query: What does the membrane potential distribution looks like in the proposed experiment? Does it approximately follow the Gaussian distribution with a free-to-change mean value?  
   Note: The query is asking about the characteristics of the membrane potential distribution in an experiment, which is a specific scientific observation. The query mentions 'proposed experiment' and 'Gaussian distribution with a free-to-change ...
19. `type=none` `split=test`  
   Query: What is the computational complexity of PCGrad?  
   Note: 问题明确询问PCGrad算法的计算复杂度，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
20. `type=none` `split=test`  
   Query: How does Wei's algorithm compare to the proposed algorithm?  
   Note: 问题明确比较了两个算法，不依赖于特定文档或上下文中的具体算法实现，因此即使没有原始文档，问题本身仍然成立。
21. `type=none` `split=test`  
   Query: Why does the baseline method have a higher variance than the GroupGAN method?  
   Note: The query compares two methods (baseline and GroupGAN) and their variance, which are specific terms in the field of machine learning. The question is context-independent as it does not rely on any specific document, table, or figure refe...
22. `type=none` `split=test`  
   Query: Describe the limitations of the method as possible, such as the need for additional semantic annotations, inference speed, complex training process, etc.  
   Note: The query is general and does not rely on specific document-local references. It asks for limitations of a method, which can be discussed in a general context without reference to a specific document.
23. `type=none` `split=test`  
   Query: For the RL experiments, you set $r=1$. Can you justify this, given it might hurt the performance of other models?  
   Note: The query is context-independent as it does not refer to any specific document, table, or figure. It asks for a justification for a specific setting in RL experiments, which is a general question that can be answered without reference to...
24. `type=none` `split=test`  
   Query: What is the energy consumption and performance loss of the Adder Transformer model?  
   Note: 问题明确询问了Adder Transformer模型的能耗和性能损失，这两个概念在模型描述中是客观存在的，不依赖于特定文档或上下文。
25. `type=none` `split=test`  
   Query: Why do IMP methods seem to have a higher variance than mask training?  
   Note: 问题涉及两种方法（IMP methods 和 mask training）的比较，以及它们在方差上的差异，这些问题都是独立于具体文档的，因此不依赖于上下文。
26. `type=none` `split=test`  
   Query: Why does the GroupGAN method perform better than the baseline method on two channels?  
   Note: 问题询问了GroupGAN方法和基线方法在两个通道上的性能比较，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
27. `type=none` `split=test`  
   Query: How is the proposed method different from the original Mixup?  
   Note: 问题比较了两种方法，即‘proposed method’和‘original Mixup’，这两个对象在问题中已经明确，不依赖于特定文档或上下文。
28. `type=none` `split=test`  
   Query: For training, do you need the data to be arranged in certain task-specific order for it to generalize to the tasks in few-shot manner during evaluation?  
   Note: 问题询问的是关于数据排列顺序对模型泛化能力的影响，这是一个普遍性的问题，不依赖于特定的文档或上下文。
29. `type=none` `split=test`  
   Query: How would the proposed model perform without pre-training any of the components? Would it already outperform the baselines discussed in the paper?  
   Note: 问题询问的是模型在没有预训练组件的情况下表现如何，以及是否会优于论文中讨论的基线。这些问题不依赖于特定文档的上下文，而是关于模型性能的一般性问题。
30. `type=none` `split=test`  
   Query: How well do Newton's method-based second-order optimizers do here? Are there other promising results using other second-order optimizers?  
   Note: 问题涉及牛顿法相关的二阶优化器，以及询问其他二阶优化器的表现，这些问题不依赖于特定文档，可以独立成立。
31. `type=none` `split=test`  
   Query: I believe part of the motivation to introduce the integer training pipeline is to reduce the memory complexity and speed up the training. Is that correct?  
   Note: The query is about the motivation behind introducing the integer training pipeline, which is a specific topic. It does not depend on any document-local references and can be understood independently of any specific document. The query is...
32. `type=none` `split=test`  
   Query: Explain the difference of the proposed method with the robust aggregation oracle proposed in [1]. It seems like it might have better defense performance against the data/model poisoning attacks. Reference: [1] Pillutla, Krishna, Sham M. Kakade, and Zaid Harchaoui. "Robust aggregation for federated learning." arXiv preprint arXiv:1912.13445 (2019).  
   Note: 问题中提到了特定的方法（proposed method）和另一个方法（robust aggregation oracle proposed in [1]），并且讨论了它们在防御数据/模型中毒攻击方面的性能差异。尽管问题中包含了参考文献，但问题本身不依赖于该文献的具体内容，因此可以独立成立。
33. `type=none` `split=test`  
   Query: The authors adopt Pearson correlation as the "relation" metric in DIST, will the performance also be significant when having other relation metrics?  
   Note: The query is asking about the performance of Pearson correlation as a 'relation' metric in the DIST algorithm and whether it would be significant with other relation metrics. The question is independent of any specific document or contex...
34. `type=none` `split=test`  
   Query: When compared with existing NAS-based language model compression method (e.g., AutoTinyBERT), AutoDistill enjoys much less computation cost in training and searching. However, when compared with traditional task-agnostic knowledge distillation method (e.g., MiniLMv2), the advantage of training speed is gone. Then what is the purpose of AutoDistill?  
   Note: 虽然问题提到了具体的模型和比较方法，但核心问题是询问AutoDistill的目的，这是一个独立于具体文档的问题，不依赖于局部指代。
35. `type=none` `split=test`  
   Query: What are the results with RGB images? Does the method work only for grayscale images?  
   Note: 问题询问RGB图像的结果以及方法是否仅适用于灰度图像，这些问题不依赖于特定文档或上下文，可以独立成立。
36. `type=none` `split=test`  
   Query: Are the training details and reproducibility of the models the same as prior work?  
   Note: 问题询问的是模型训练细节和可复现性是否与先前工作相同，不依赖于特定文档中的局部指代，因此问题本身独立成立。
37. `type=none` `split=test`  
   Query: Is the proposed method more a generalization of gradient TD than TD?  
   Note: The query compares two methods, gradient TD and TD, without referencing any specific document or local context. The question is context-independent as it can be understood without any additional information about a document or specific d...
38. `type=none` `split=test`  
   Query: How does the pre-trained visual or language model affects (or limits) the performance of Flamingo?  
   Note: 问题询问了预训练视觉或语言模型对Flamingo性能的影响或限制，问题本身独立成立，不依赖于特定文档或上下文。
39. `type=none` `split=test`  
   Query: LIAM is actually a single-agent RL method, how did you conduct the experiments in MARL scenarios?  
   Note: 问题询问了在多智能体强化学习场景中如何进行实验，虽然提到了LIAM方法，但并未依赖特定的文档、表格或编号，因此问题本身独立成立。
40. `type=none` `split=test`  
   Query: Could you comment on how the smoothness parameter $\epsilon$ scales (or should naturally scale) with the number of arms? Specifically, consider the example of a (dense) unit-weight random graph, where each edge appears with probability $p = 0.1$. What is $\epsilon$ in that case? To rephrase, how $\epsilon$ increases by adding a new arm to the graph? How this affects the provided guarantees compared to the case where no similarity structure is assumed?  
   Note: The query discusses a specific parameter, its scaling with the number of arms, and its effect on guarantees in a particular graph context. The query is self-contained and does not rely on any document-local references.
41. `type=none` `split=test`  
   Query: Is the architecture and interpretation imposed on the neurons independent of the posterior chosen inside the training algorithm?  
   Note: 问题涉及的是神经网络架构和解释与训练算法中选择的后续之间的关系，不依赖于特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
42. `type=none` `split=test`  
   Query: Human users can adapt their behavior to the prosthesis device. To account for this, one need to either model the adaptation process, or obtain a model that is robust to this. How would the proposed method handle that?  
   Note: The query is context-independent as it discusses a general concept of behavior adaptation to prosthesis devices and asks about the handling of the proposed method. It does not rely on specific document-local references.
43. `type=none` `split=test`  
   Query: Does the proposed method improve sample efficiency during training on another task? Can the methods be used for more data efficient learning (for example in a classification task)?  
   Note: 问题询问方法在另一任务中的样本效率改进情况以及是否可用于更高效的学习，这些问题不依赖于特定文档或上下文，因此可以独立成立。
44. `type=none` `split=test`  
   Query: Why NHK is helpful for the setting of graph distillation compared with other methods that describe the latent structure of the graphs?  
   Note: 问题涉及NHK在图蒸馏设置中的优势，与描述图潜在结构的其他方法进行比较。问题本身不依赖于特定文档或上下文，因此可以独立成立。
45. `type=none` `split=test`  
   Query: Why does the off-policy sequence model not train well?  
   Note: 问题询问的是关于off-policy sequence model的训练问题，这个问题不依赖于特定的文档或上下文，因此可以独立成立。
46. `type=none` `split=test`  
   Query: For fine-tuning a backbone network as a goal, why not compare with the methods of meta-learning, adaptor, bias tuning, or domain adaptation?  
   Note: 问题中的比较对象和方法明确，不依赖于特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
47. `type=none` `split=test`  
   Query: Why does the model collapse occur?  
   Note: 问题询问模型崩溃的原因，没有具体的文档、表格或编号依赖，是一个独立的问题。
48. `type=none` `split=test`  
   Query: “Performance profiles represent how frequently a method is within the distance Tau of optimality” – Any thumb rule considered for the choice of Tau?. Can we think of any relation with standard metrics like simple regret or cumulative regret that are used to measure the optimisation performance?  
   Note: The query discusses concepts such as 'Performance profiles', 'method', 'distance Tau', 'optimality', 'simple regret', and 'cumulative regret', which are general concepts in optimization. The query does not rely on any specific document, ...
49. `type=none` `split=test`  
   Query: Could you discuss the novelty of the proposed approach, given that the convergence of the algorithm has already been proved in the literature ?  
   Note: 问题询问关于提出方法的新颖性，并提到算法收敛性已在文献中证明，不依赖于特定文档中的局部指代，因此问题本身独立成立。
50. `type=none` `split=test`  
   Query: How does the proposed search method compare to TacticZero?  
   Note: 问题明确比较了两种搜索方法，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
51. `type=none` `split=test`  
   Query: What are the baseline model settings?  
   Note: 问题询问的是基线模型的设置，这是一个明确的主题，不依赖于任何特定的文档或上下文。即使没有具体的文档，这个问题仍然有意义。
52. `type=none` `split=test`  
   Query: How does the proposed method compare to other state-of-the-art algorithms for k-medoids?  
   Note: 问题明确比较了‘proposed method’与其他‘state-of-the-art algorithms for k-medoids’，没有依赖特定的文档、表格或编号，因此是一个独立成立的问题。
53. `type=none` `split=test`  
   Query: About the relationship between knowledge distillation and adversarial attack. "Since distillation can be used as adversarial defense [R1], what is the relation between the results of the student model and the adversarial attacks?" Reference: [R1] Papernot, Nicolas, et al. "Distillation as a defense to adversarial perturbations against deep neural networks." 2016 IEEE symposium on security and privacy (SP). IEEE, 2016.  
   Note: 问题涉及知识蒸馏和对抗攻击的关系，以及学生模型结果与对抗攻击之间的关系。虽然问题中提到了参考文献 [R1]，但问题本身并不依赖于该文献的具体内容，而是关注于两个概念之间的关系，这是一个独立成立的问题。
54. `type=none` `split=test`  
   Query: Equation 8 smoothes out the effect between particles of different distances. How sensitive is the final performance of the model to the specific smoothing formulation? Is it possible to learn a reweighting function instead of hardcoding?  
   Note: The query discusses specific concepts such as 'Equation 8', 'smoothing formulation', and 'rewighting function', which are not dependent on any specific document or local references. The query is asking about the sensitivity of a model's ...
55. `type=none` `split=test`  
   Query: In the experiments, a nearest-neighbor type of graph is used, where each agent is connected to a few neighboring agents in its physical vicinity. However, such a geometric and symmetric graph construction method might be suboptimal in practice. How should the network graph be constructed and is an automatic way to do so?  
   Note: The query discusses the construction of a network graph and the possibility of an automatic method, which are general topics. The query does not explicitly depend on any specific document, table, or figure. However, it does refer to 'a n...
56. `type=none` `split=test`  
   Query: Does the method always require a dataset of goals collected prior to training, in order to train the goal representations?  
   Note: 问题询问的是训练目标表示的方法是否总是需要收集训练前的目标数据集，这是一个独立于具体文档的问题，不依赖于文档中的任何局部指代。
57. `type=none` `split=test`  
   Query: What is the run-time complexity of this approach compared to competing methods?  
   Note: 问题明确比较了特定方法的运行时复杂性与竞争方法，不依赖于特定文档或上下文中的局部指代，因此可以独立成立。
58. `type=none` `split=test`  
   Query: The proposed instance-based learning looks like the neighboring entities of a relation can be aggregated to help infer the missing facts. Can you please discuss the differences between the proposed and GNN-based methods,e.g., R-GCN? It looks like a neighborhood aggregation to enhance the translation models.  
   Note: The query discusses specific methods (instance-based learning and GNN-based methods like R-GCN) and their differences, which are context-independent. The query does not rely on any document-local references and can be understood without ...
59. `type=none` `split=test`  
   Query: What is the proposed threat model for adversarial examples?  
   Note: 问题明确询问了针对对抗性样本的威胁模型，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
60. `type=none` `split=test`  
   Query: In the learning algorithm, why does distribution matching have to occur separately from weight optimization?  
   Note: The query is about the relationship between two specific concepts in the learning algorithm, distribution matching and weight optimization. The question is clear and does not rely on any specific document, table, or figure. It is a gener...
61. `type=none` `split=test`  
   Query: How does the structure of the feature-based model affect the results?  
   Note: 问题询问的是特征模型结构对结果的影响，这是一个通用的科学问题，不依赖于特定的文档或上下文。
62. `type=none` `split=test`  
   Query: How does a model with "in-training latent sampling transform" (AdvLatGAN-qua) performs well without "post-training latent sampling transform"?  
   Note: 问题明确指出了两种模型和它们的比较，不依赖于特定文档或上下文中的局部指代，因此可以独立成立。
63. `type=none` `split=test`  
   Query: The paper mentioned that "we uniformly use 4 message passing layers with 32 hidden dimensions each for all models" and "For NGNN, we uniformly use height-3 rooted subgraphs with mean pooling". Isn't this an unfair evaluation between NGNN and GNN models? Would expanding the pool of hyperparameter search increase performance of GNN and decrease the performance of NGNN?  
   Note: The query discusses the evaluation of NGNN and GNN models and the impact of hyperparameter search. The question is context-independent as it does not rely on specific document references or local context. It is a general inquiry about th...
64. `type=none` `split=test`  
   Query: Why did the authors benchmark the performance of TAGI-based approach on different environments (i.e., cart pole, lunar lander, and Atari) with on- and off-policy reinforcement learning algorithms?  
   Note: 问题询问作者为什么在特定环境中使用特定算法进行基准测试，虽然涉及特定环境和算法，但问题本身不依赖于特定文档或上下文，可以独立成立。
65. `type=none` `split=test`  
   Query: How well does the results on stability and contractivity apply to other network architecture? Could a similar theoretical analysis be applied to other recurrent models e.g. neural cellula automata?  
   Note: 问题询问结果在稳定性与合同性方面的适用性以及理论分析在其他网络架构和循环模型中的应用可能性，这些问题不依赖于特定文档或上下文，因此可以独立成立。
66. `type=none` `split=test`  
   Query: Did you experiment with a discounting factor in Algorithm 1 that attenuates return backwards in time? If f_w is usually positive, this seems like it would give much higher rewards to actions at the beginning of a sequence rather than at the end.  
   Note: The query refers to a specific algorithm and its parameters, which are context-independent. The query assumes the existence of Algorithm 1 and the concept of a discounting factor, which are not dependent on any specific document. The que...
67. `type=none` `split=test`  
   Query: What is the novelty of the NTK-LC approach and how does it compare with state-of-the-art methods?  
   Note: 问题明确询问了NTK-LC方法的新颖性及其与现有方法的比较，这些问题不依赖于特定文档或上下文，因此可以独立成立。
68. `type=none` `split=test`  
   Query: it is not clear on the details of the proposed model and difficult to evaluate the performance improvement. Can you explain?  
   Note: The query is asking for an explanation regarding the lack of clarity in the details of a proposed model and the difficulty in evaluating its performance improvement. The question is context-independent as it does not rely on specific doc...
69. `type=none` `split=test`  
   Query: Don’t we still need to backpropagate through the entire network to learn the fairness trigger? If yes, there could be a memory savings as we don’t tune as many parameters, but it’s not clear to me that the method would train substantially faster than a fine-tuning baseline.  
   Note: The query discusses concepts such as backpropagation, fairness trigger, memory savings, and fine-tuning, which are all well-defined terms in the field of machine learning. The query does not rely on any specific document, table, or figur...
70. `type=none` `split=test`  
   Query: Why does the graph-sampling matrix A need to satisfy RIP?  
   Note: 问题明确指出了图采样矩阵A和RIP的关系，不依赖于特定文档中的图或矩阵，因此即使没有原始文档，问题本身仍然成立。
71. `type=none` `split=test`  
   Query: Can MCM be applicable for non-contrastive vision-language pre-training models?  
   Note: 问题询问MCM在非对比视觉语言预训练模型中的适用性，问题本身不依赖于特定文档或上下文，是一个独立成立的问题。
72. `type=none` `split=test`  
   Query: Why does fixed-weight reward sharing not work well?  
   Note: 问题询问固定权重奖励共享机制为何效果不佳，问题本身独立成立，不依赖于特定文档或上下文，因此可以独立理解。
73. `type=none` `split=test`  
   Query: Do you think it is important to compare the proposed method with Neural persistence (Rieck et al.)?  
   Note: 问题中的‘proposed method’和‘Neural persistence (Rieck et al.)’是明确指代的，不依赖于特定文档或上下文。即使没有原始文档，这个问题仍然成立，因为它询问的是方法比较的重要性，这是一个客观的问题。
74. `type=none` `split=test`  
   Query: Are there any existing work on using integer arithmetic for training deep models?  
   Note: 问题明确询问关于使用整数算术训练深度模型的研究工作，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
75. `type=none` `split=test`  
   Query: Why can maintaining an ahead model save training time?  
   Note: 问题询问的是维持一个提前模型可以节省训练时间的原因，这个问题不依赖于任何特定的文档或上下文，因此即使没有原始文档，这个问题仍然有意义。
76. `type=none` `split=test`  
   Query: Instead of using a separate sparse ranker, why is the proposed model not trained with a combination of dense and sparse features for input as done in baseline methods such X-Transformer, Overlap-XMC?  
   Note: The query is specific about the proposed model's training method and compares it with baseline methods. It does not rely on any document-local references and can be understood independently of any specific document.
77. `type=none` `split=test`  
   Query: Could standard offline model-based algorithms be used with the improved rollouts? Can MOPO get performance gain by filtering forward imaginations with double check?  
   Note: The query is about the applicability of standard offline model-based algorithms with improved rollouts and the potential performance gain of MOPO by filtering forward imaginations with double check. These are specific technical questions...
78. `type=none` `split=test`  
   Query: Why is the proposed method considered dynamic?  
   Note: 问题询问的是对某种方法性质的判断，不涉及具体文档内容，因此即使没有原始文档，问题本身仍然成立。
79. `type=none` `split=test`  
   Query: How would fitting a low rank approximation of the TM (or its inverse) compare to the proposed method?  
   Note: 问题明确比较了两种方法：低秩逼近的TM及其逆和所提出的方法，不依赖于特定文档或上下文中的局部指代。
80. `type=none` `split=test`  
   Query: The current method requires quite a lot of training data which is expensive to generate; do the authors see the current method being used in a sequential experimental design (aka active learning) setup?  
   Note: The query is about the authors' perspective on using the current method in a sequential experimental design. It does not depend on any specific document, table, or figure references. The question is clear and makes sense independently of...
81. `type=none` `split=test`  
   Query: Considering the fact that other methods like TdBN are able to train an SNN, why the addition of 1 to the surrogate gradient would cause such instability to the training procedure?  
   Note: 问题涉及特定技术（SNN和surrogate gradient）和其影响，但未提及具体文档或表格，因此可以独立于上下文理解。
82. `type=none` `split=test`  
   Query: In [R1], it is stated that attaching intermedia classifiers can affect the performance of the final predictors. Do similar phenomenons happen in the proposed method, Zero Time Waste (ZTW)? Reference: [R1] Huang G, Chen D, Li T, et al. Multi-scale dense networks for resource efficient image classification. ICLR, 2018.  
   Note: 问题中提到了特定的文献 [R1] 和方法 Zero Time Waste (ZTW)，但问题本身并不依赖于这些具体的文献或方法，而是询问是否存在类似的现象。因此，问题本身是独立成立的。
83. `type=none` `split=test`  
   Query: Why does the IBL rule provides better interpretability than existing methods? Why can the IBL rule using instance-based equivalence relations work better than the methods adopting semantic relevance?  
   Note: The query is about comparing the interpretability of the IBL rule with existing methods and the effectiveness of using instance-based equivalence relations. The query is context-independent as it does not rely on specific document refere...
84. `type=none` `split=test`  
   Query: Unclear how self-training (which typically leverages class predictions) relates to a self-supervised model (the focus of this paper). Can you make this more clear?  
   Note: The query is about the relationship between self-training and self-supervised models, which are specific concepts in machine learning. The query does not depend on any specific document, table, or figure references. It is a conceptual qu...
85. `type=none` `split=test`  
   Query: Why have the authors compared their method with many GAN-based methods?  
   Note: 问题询问作者为何将他们的方法与许多基于GAN的方法进行比较，不依赖于特定文档中的内容，因此即使没有原始文档，问题本身仍然成立。
86. `type=none` `split=test`  
   Query: Given some optimal student architecture derived by NAS, how would the traditional task-agnostic knowledge distillation method (e.g., MiniLMv2) perform?  
   Note: 问题涉及NAS（神经架构搜索）和知识蒸馏方法，但没有依赖特定的文档、表格或编号，因此可以独立成立。
87. `type=none` `split=test`  
   Query: Could you verify whether there's any overlap in training data between the pretrained CLIP model and the dowstream task's data.  
   Note: 问题询问的是预训练CLIP模型与下游任务数据之间的训练数据重叠情况，不依赖于特定文档或上下文，因此问题本身独立成立。
88. `type=none` `split=test`  
   Query: “What if the model is trained in a simple multi-task learning setting? In other words, setting environment prediction as an auxiliary task? Would this have equivalent performance to the proposed method? Why it is necessary to design environment prediction in a VAE learning way?”  
   Note: The query is asking about the potential performance of a model trained in a multi-task learning setting with environment prediction as an auxiliary task. It also inquires about the necessity of designing environment prediction in a VAE l...
89. `type=none` `split=test`  
   Query: Provide quantitative metrics, such as Boundary-IoU [1], and compare with recent high-quality mask prediction models, such as PointRend [2] and BMask R-CNN [3]. References: [1] Cheng, Bowen, Ross Girshick, Piotr Dollár, Alexander C. Berg, and Alexander Kirillov. "Boundary IoU: Improving object-centric image segmentation evaluation." In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition, pp. 15334-15342. 2021. [2] Kirillov, Alexander, Yuxin Wu, Kaiming He, and Ross B. Girshick. "Pointrend: Image segmentation as rendering. 2020 IEEE." In CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 9796-9805. 2019. [3] Wang, Yuqing, Zhaoliang Xu, Xinlong Wang, Chunhua Shen, Baoshan Cheng, Hao Shen, and Huaxia Xia. "End-to-end video instance segmentation with transformers." In Proceedings of the IEEE/CVF conference on computer vision and pattern recognition, pp. 8741-8750. 2021.  
   Note: 问题明确要求提供定量指标（Boundary-IoU）并比较特定模型（PointRend 和 BMask R-CNN），引用了相关文献。问题不依赖于特定文档或上下文，因此可以独立成立。
90. `type=none` `split=test`  
   Query: Can you compare the runtime of the different baselines and the proposed method?  
   Note: 问题明确要求比较不同基线和提出的方法的运行时间，不依赖于特定文档中的内容，因此即使没有原始文档，问题本身仍然成立。
91. `type=none` `split=test`  
   Query: Summarize and thoroughly discuss with empirical comparison of the proposed method with previous methods for likelihood-free inference. References: George Papamakarios, David Sterratt, and Iain Murray. Sequential neural likelihood: Fast likelihood-free inference with autoregressive flows. In The 22nd International Conference on Artificial Intelligence and Statistics, pages 837–848. PMLR, 2019 Yanzhi Chen, Dinghuai Zhang, Michael Gutmann, Aaron Courville, and Zhanxing Zhu. Neural approximate sufficient statistics for implicit models. arXiv preprint arXiv:2010.10079, 2020. Jan-Matthis Lueckmann, Giacomo Bassetto, Theofanis Karaletsos, and Jakob H Macke. Likelihood-free inference with emulator networks. In Symposium on Advances in Approximate Bayesian Inference, pages 32–53. PMLR, 2019. George Papamakarios and Iain Murray. Fast E-free inference of simulation models with bayesian conditional density estimation. Advances in neural information processing systems, 29, 2016. David Greenberg, Marcel Nonnenmacher, and Jakob Macke. Automatic posterior transformation for likelihood-free inference. In International Conference on Machine Learning, pages 2404–2414. PMLR, 2019.  
   Note: The query is context-independent as it refers to a specific method and compares it with previous methods. The references provided are clear and do not depend on any specific document or local context. The question is still meaningful wit...
92. `type=none` `split=test`  
   Query: 1: How are the training goals and new goals for evaluation in the MazeWorld environment being selected?  
   Note: 问题询问的是MazeWorld环境中的训练目标和评估新目标的选择方式，不依赖于特定文档或上下文中的具体内容，因此即使没有原始文档，问题本身仍然成立。
93. `type=none` `split=test`  
   Query: At the high level, how does the proposed VAE-based MIL method compare to the methods that are based mainly on attention, such as [r1] and its follow-up works? As VAE-based MIL algorithms is very different from the current trend of attention-based MIL algorithms, what are the considerations when choosing one over another? Reference: [r1] Melih Kandemir and Fred A. Hamprecht. Instance label prediction by dirichlet process multiple instance learning. In Proceedings of the 30th Conference on Uncertainty in Artificial Intelligence, pages 380–389, 2014  
   Note: The query compares VAE-based MIL methods with attention-based MIL methods and asks about the considerations when choosing one over another. The query references a specific work [r1] but does not depend on it for its meaning. It is a conc...
94. `type=none` `split=test`  
   Query: Summarize the results from the study on the effectiveness of diffusion model over latent as a solution to the prior hole problem in VAEs.  
   Note: 问题明确要求总结关于扩散模型在解决VAEs中的先验空洞问题的研究结果，不依赖于特定的文档、表格或编号，因此问题本身独立成立。
95. `type=none` `split=test`  
   Query: State the major training difference of the proposed method with respect to other previous works?  
   Note: 问题询问的是与“其他先前工作”相比的“提议方法”的主要训练差异，没有使用任何特定的文档、表格或编号，因此不依赖于具体上下文。
96. `type=none` `split=test`  
   Query: Which experiments are conducted to verify the generalization of the proposed methods?  
   Note: 问题询问的是验证所提方法泛化能力的实验，该问题不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
97. `type=none` `split=test`  
   Query: Discuss the results of the proposed method in comparison with the geometric median (GM) based robust aggregation proposed in [1]. Reference: [1] Pillutla, K., Kakade, S. M., & Harchaoui, Z. (2022). Robust aggregation for federated learning. IEEE Transactions on Signal Processing, 70, 1142-1154.  
   Note: 问题中提到了‘proposed method’和‘geometric median (GM) based robust aggregation’以及参考文献[1]，这些内容在问题中已经明确给出，不依赖于原始文档。虽然需要查阅参考文献[1]来获取详细信息，但问题本身是独立成立的。
98. `type=none` `split=test`  
   Query: What is the difference in training time between the two methods?  
   Note: 问题明确比较两种方法的训练时间差异，不依赖于特定文档或上下文中的具体方法名称，因此即使没有原始文档，问题本身仍然成立。
99. `type=none` `split=test`  
   Query: Complexity analysis. Can you evaluate the computation and space complexities of the proposed method and compare with previous works?  
   Note: 问题询问的是对方法复杂性的评估，包括计算和空间复杂度，并与先前工作进行比较。该问题不依赖于特定文档或上下文，因为它是一个通用的技术评估问题。
100. `type=none` `split=test`  
   Query: l101: the proposed setup assumes the existence of both outcome- and treatment-inducing proxies - isn't that a bit restrictive? esp. compared to latent variables methods like the Deconfounder or ref 14/17 ?  
   Note: The query is asking about the restrictiveness of a proposed setup in comparison to other methods, such as Deconfounder or ref 14/17. The question is specific and does not rely on any document-local references. It is a standalone question...

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=table_reference` `split=n/a`  
   Query: The comparisons in Table 2 showed the advantages of the proposed method. However, it is not clear to me whether the comparison is apples-to-apples. For example, is the semantic label information used in other baselines (such as PCN)? It would be nice to explicitly mention which methods used such additional input, and which methods did not. That way, we would know where the improvement comes from (from the semantic label, or from the model architecture).  
   Note: 问题中包含对特定表格（Table 2）的引用，并且依赖于表格中的比较内容。没有提供具体的文档或表格内容，无法判断问题是否独立成立。
2. `type=table_reference` `split=n/a`  
   Query: What is the runtime memory and decoding speed during training/inference for the models and baselines in Tables 1, 2, 4 and 5?  
   Note: 问题明确要求提供表格1, 2, 4和5中的模型和基线的训练/推理时的运行内存和解码速度，这些信息依赖于具体的表格内容，无法脱离文档独立成立。
3. `type=figure_reference` `split=n/a`  
   Query: Why are the NL-CG method starting at higher position than the other methods in figure 2?  
   Note: 问题中明确提到了“NL-CG method”和“figure 2”，这两个都是局部指代，需要依赖原始文档中的具体内容才能理解，因此问题本身不独立成立。
4. `type=figure_reference` `split=n/a`  
   Query: Why does a model making confident mistakes have the same invariance as a model making unconfident mistakes (Figure 1 (c) and (d))?  
   Note: 问题中提到了特定的图表（Figure 1 (c) and (d)），这表明问题依赖于原始文档中的具体内容，因此问题本身在脱离文档后不成立。
5. `type=implicit_subject` `split=n/a`  
   Query: The method is not entirely free from additional resources contrary to what the authors claim, since it requires an additional model (momentum encoder- local + global) to be trained and stored, as well as the queue for the training. Is that correct?  
   Note: The query refers to 'the authors' claim' and 'an additional model', which are context-bound references. Without the original document, it is unclear what specific method or authors are being referred to, making the query context-dependent.
6. `type=figure_reference` `split=n/a`  
   Query: Weakness 6 and Question 1: Both figures 1 are non-informative and confuse the reader. In Figure 1a) what do colors represent? What are the current models and the final model?  
   Note: 问题中包含对特定文档中图表的引用（如 Figure 1a），这表明问题依赖于原始文档中的具体内容。此外，问题中的 'colors represent' 和 'current models and the final model' 也需要依赖文档中的具体信息才能回答。因此，该问题不独立成立。
7. `type=document_specific_reference` `split=n/a`  
   Query: In Section 6, the authors argue that training BiAF on an ERM objective means that the pretrained features may be suboptimal for the DRO objective. But doesn't this also suggest that BiAF will suffer from test evaluation in terms of attachment score (i.e. Hamming loss), while this is being optimized directly in the DRO method?  
   Note: The query references specific sections and methods within a document ('Section 6', 'BiAF', 'ERM objective', 'DRO objective', 'attachment score', 'Hamming loss'), making it dependent on the original document for context. The question assu...
8. `type=document_reference` `split=n/a`  
   Query: It is mentioned in the paper that the attacker is assumed to have access to the model's parameters in the main body, could you further discuss this as a realistic or unrealistic assumption?  
   Note: 问题中提到“the paper”和“model's parameters”，这些指代需要依赖原始文档才能明确。因此，问题本身在脱离文档后不成立，依赖于上下文中的具体内容。
9. `type=figure_reference` `split=n/a`  
   Query: Is it a fair conclusion that “learnable activation blocks and FLC generalize better to unseen attacks compared to AT”? How do Figures 4, 5, and 6 like on unseen attacks?  
   Note: The query depends on specific figures (4, 5, and 6) and concepts (learnable activation blocks, FLC, and unseen attacks) that are mentioned within the original document. Without the context of the document, the query cannot be fully under...
10. `type=document_specific_content` `split=n/a`  
   Query: Sorry if I missed, but I did not see any ablation study justifying why you need such a large model. It should be made clear that the interpolation by NIERT is expensive compared to classical methods, say, via flops/wall-clock-time comparison. At least, it should be acknowledged that expensive computation is a known limitation of the model.  
   Note: 该查询依赖于对特定研究方法和模型性能的讨论，这些讨论需要参考原始文档中的具体内容。因此，问题本身在脱离文档后无法独立成立。
11. `type=document_specific_content` `split=n/a`  
   Query: “From the videos, DPI-Nets does not seem to have a good enough performance in the selected environments. I can see why their model performs not as good since they did not use as much of a structure in the model. But from the videos of DPI-Nets, it seems that they perform reasonably well in scenes like dam break or shake a box of fluids. Would you please provide more details on why they are not as good in the scenes in this paper?”  
   Note: 问题中包含对特定视频和模型的描述，这些描述依赖于原始文档中的内容，因此问题本身在脱离文档后不成立。
12. `type=document_local_reference` `split=n/a`  
   Query: Marginal Gain. The paper mainly compares with WaNet, and from Table 2, the performance is almost the same. For example, for GTSRB and TinyImageNet, the number is exactly the same. For the MNIST and CIFAR-10, WB is only 0.01 better than WaNet. As MNIST and CIFAR-10 are small datasets, where baselines are already very high, the author should consider using more complex dataset such as ImageNet. On the other hand, on the larger Tiny ImageNet dataset, the gain is 0. Why the method performs worse on All-to-all attack than all-to-one attack?  
   Note: The query contains multiple context-bound references such as 'the paper', 'WaNet', 'Table 2', 'GTSRB', 'TinyImageNet', 'MNIST', 'CIFAR-10', 'WB', 'All-to-all attack', and 'all-to-one attack', which are all dependent on the original docum...

</details>

## scifact

- 源数据集名：`scifact_claims_query_routing_v1`
- 边界说明：用于 query routing 的 scientific claim verification 可分子集，要求 query 明显表现出科学主张陈述，而不是问答式提问
- 最终通过：`114`
- 未通过 judgments：`9`
- 聚类数：`121`
- `selected/cluster = 0.942`
- 失败类型 Top-5：`specific_medical_condition:1, scientific_relation:1, specific_process_and_entity:1, experiment_reference:1, specific_condition:1`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`9`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=test`  
   Query: Major vault protein (MVP) functions to decrease tumor aggression.  
   Note: 问题中的'Major vault protein (MVP)'是一个明确的科学术语，不依赖于特定文档或上下文。虽然问题涉及到肿瘤的侵袭性，但这是一个普遍的科学问题，不依赖于特定文档的局部信息。
2. `type=none` `split=test`  
   Query: 10-20% of people with severe mental disorder receive no treatment in low and middle income countries.  
   Note: 问题涉及特定人群和地区，不依赖特定文档或上下文，因此可以独立成立。
3. `type=none` `split=train`  
   Query: Pioglitazone use is not associated with an increased risk of prostate cancer.  
   Note: 问题中的信息是普遍的，不依赖于特定文档或上下文，因此即使没有原始文档，问题仍然有意义。
4. `type=none` `split=test`  
   Query: A breast cancer patient's capacity to metabolize tamoxifen has no effect on treatment outcome.  
   Note: The query is about the relationship between a breast cancer patient's ability to metabolize tamoxifen and the treatment outcome. The query is clear and does not depend on any specific document, table, or figure. It is a general statement...
5. `type=none` `split=train`  
   Query: Reduced responsiveness to interleukin-2 in regulatory T cells is associated with autoimmune diseases such as Type 1 Diabetes.  
   Note: 问题涉及生物学和医学领域，讨论的是特定细胞类型与自身免疫疾病的关系，不依赖于特定文档或表格中的内容。
6. `type=none` `split=train`  
   Query: ALDH1 expression is associated with poorer prognosis for breast cancer primary tumors.  
   Note: 问题明确指出了ALDH1表达与乳腺癌预后之间的关系，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
7. `type=none` `split=test`  
   Query: Delayed sleep phase disorder is associated with a dominant coding variation the core circadian clock gene CRY1.  
   Note: 问题明确指出了睡眠延迟相位障碍与核心昼夜时钟基因CRY1之间的关联，不依赖于特定文档或上下文中的局部指代。
8. `type=none` `split=train`  
   Query: Ethanol stress increases the expression of IBP in bacteria.  
   Note: 问题中的内容涉及生物学领域的一般知识，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
9. `type=none` `split=train`  
   Query: Cellular clocks are associated with mitosis timing in NIH 3T3 cells.  
   Note: 问题中提到了特定的细胞类型（NIH 3T3细胞）和生物学过程（有丝分裂时间），但没有具体的上下文依赖，如文档编号、表格或特定公司等。因此，问题本身独立成立。
10. `type=none` `split=test`  
   Query: Genetic deficiency of mast cells leads to increased weight gain in a mouse model of diet-induced obesity.  
   Note: 问题涉及特定的遗传缺陷和疾病模型，不依赖于特定文档或上下文，因此可以独立成立。
11. `type=none` `split=train`  
   Query: Chenodeoxycholic acid treatment decreases brown adipose tissue activity.  
   Note: 问题中的实体 Chenodeoxycholic acid 和其作用是明确的，不依赖于特定文档或上下文，因此即使没有原始材料，这个问题仍然成立。
12. `type=none` `split=test`  
   Query: 25% of patients with melanoma and an objective response to PD-1 blockade will experience a progression in their melanoma.  
   Note: 问题涉及特定医学现象和统计数据，但未提及任何特定文档、表格或编号，因此可以独立成立。
13. `type=none` `split=train`  
   Query: Neutrophils produce IL-1β in response to large particles.  
   Note: 问题中的主语和讨论对象明确，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
14. `type=none` `split=train`  
   Query: In young and middle-aged adults, current or remote uses of ADHD medications increase the risk of serious cardiovascular events.  
   Note: 问题明确指出了研究主题和结果，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
15. `type=none` `split=train`  
   Query: Elevated cell-free mitochondrial DNA levels are associated with mortality.  
   Note: 问题中的主语和讨论对象明确，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
16. `type=none` `split=train`  
   Query: The risk of breast cancer among parous women decreases with placental weight of pregnancies.  
   Note: 问题涉及的是医学研究中的普遍现象，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
17. `type=none` `split=test`  
   Query: A deficiency of vitamin B6 increases blood levels of homocysteine.  
   Note: 问题涉及的是维生素与血液中同型半胱氨酸水平的关系，这是一个普遍的科学事实，不依赖于任何特定的文档或上下文。
18. `type=none` `split=validation`  
   Query: Birth-weight is positively associated with breast cancer.  
   Note: The query makes a general statement about the association between birth-weight and breast cancer, which does not depend on any specific document or context. It is a standalone statement that can be understood independently of any given d...
19. `type=none` `split=test`  
   Query: Electrophysiological changes in motor neurons have been observed in patients with amyotrophic lateral sclerosis.  
   Note: 问题明确指出了观察到的电生理变化与疾病之间的关系，不依赖于特定文档中的局部指代，因此问题本身独立成立。
20. `type=none` `split=train`  
   Query: A deficiency of vitamin B12 decreases blood levels of homocysteine.  
   Note: 问题中的信息是普遍的科学事实，不依赖于任何特定的文档或上下文。
21. `type=none` `split=train`  
   Query: Side effects associated with antidepressants increases risk of stroke.  
   Note: The query is about a general topic and does not refer to any specific document, table, or figure. It is a standalone statement that can be understood without any context.
22. `type=none` `split=validation`  
   Query: AMP-activated protein kinase (AMPK) activation increases inflammation-related fibrosis in the lungs.  
   Note: 问题涉及特定的生物学概念和现象，但没有依赖特定的文档、表格或编号，因此可以独立成立。
23. `type=none` `split=train`  
   Query: Systemic immunosuppressive (IS) therapy does not enhance the chance of cancer mortality in patients with inflammatory eye disease (IED)  
   Note: 问题涉及特定的医学治疗和疾病，但没有依赖特定的文档、表格或编号，因此可以独立成立。
24. `type=none` `split=train`  
   Query: Bariatric surgery increases rates of postmenopausal breast cancer.  
   Note: 问题涉及特定的医学现象和其关联，不依赖于特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
25. `type=none` `split=train`  
   Query: Mutations in RIM1 decrease levels of IME1 RNA.  
   Note: 问题涉及特定的科学术语和假设，但没有依赖特定的文档、表格或编号，因此可以独立成立。
26. `type=none` `split=train`  
   Query: Angiotensin converting enzyme inhibitors are associated with decreased risk for functional renal insufficiency.  
   Note: 问题明确指出了Angiotensin converting enzyme inhibitors与functional renal insufficiency之间的关系，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
27. `type=none` `split=validation`  
   Query: Angiotensin converting enzyme inhibitors are associated with increased risk for functional renal insufficiency.  
   Note: 问题明确指出了Angiotensin converting enzyme inhibitors与functional renal insufficiency之间的关联，不依赖于特定文档或上下文信息，因此可以独立成立。
28. `type=none` `split=train`  
   Query: Rising temperatures caused by global warming increases risk of dengue fever transmission.  
   Note: 问题涉及全球变暖和登革热传播风险，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
29. `type=none` `split=train`  
   Query: Exercise increases cancer mortality rates among Chinese citizens.  
   Note: 问题中的“Exercise”和“Chinese citizens”是明确的主语和宾语，不依赖于特定的文档或上下文。虽然这个问题可能需要一些背景知识来回答，但问题本身是独立成立的。
30. `type=none` `split=train`  
   Query: Diabetic patients with acute coronary syndrome experience decreased short-term and long-term risk for bleeding events.  
   Note: 问题涉及特定疾病和症状的长期和短期风险，不依赖于特定文档或上下文中的局部指代。这是一个独立成立的问题。
31. `type=none` `split=train`  
   Query: Stroke patients with prior use of direct oral anticoagulants have a higher risk of in-hospital mortality than stroke patients with prior use of warfarin.  
   Note: 问题中提到了特定的患者群体和药物，但没有依赖具体的文档、表格或编号，因此问题本身独立成立。
32. `type=none` `split=train`  
   Query: Occipital activation levels are associated with auditory spatial performance in parietal regions of the brain.  
   Note: The query mentions specific brain regions and a relationship between brain activation and auditory spatial performance, which are general concepts. The query does not depend on any specific document or local references.
33. `type=none` `split=test`  
   Query: Genomic instability in leukemia cells results from an increase in reactive oxygen species from oncogene activation.  
   Note: 问题涉及生物学和医学领域，讨论的是基因不稳定性与白血病细胞中活性氧增加之间的关系，不依赖于特定文档或上下文。
34. `type=none` `split=train`  
   Query: Guanine nucleotide exchange factors (GEFs) mediate RhoA activation in response to tensional forces on fibronectin-binding integrins.  
   Note: 该查询涉及特定的生物学概念和过程，不依赖于任何特定的文档或上下文。问题本身独立成立，不依赖原始文档。
35. `type=none` `split=train`  
   Query: Ethanol stress increases the expression of SRL in bacteria.  
   Note: 问题中的内容涉及生物学领域，但问题本身并未提及任何特定的文档、表格或编号，因此可以独立成立。
36. `type=none` `split=test`  
   Query: A country's Vaccine Alliance (GAVI) eligibility is associated with accelerated adoption of the Hub vaccine.  
   Note: The query mentions a specific entity (Vaccine Alliance GAVI) and its association with the adoption of a vaccine. The query does not depend on any document-local references and can be understood independently of any specific document.
37. `type=none` `split=train`  
   Query: Depletion of T-helper 17 (Th17) cells during simian immunodeficiency virus (SIV) infection increases dissemination of Salmonella Typhimurium from the gut.  
   Note: 问题涉及特定的病毒感染和细菌，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
38. `type=none` `split=test`  
   Query: Oral ibandronate increases relative risk of new vertebral fractures and clinical vertebral fractures in women.  
   Note: 该查询提到了特定的药物和风险，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
39. `type=none` `split=train`  
   Query: B3-Galectin decreases cell resistance to tyrosine kinase inhibitors (TKIs) by engaging the alternate KRAS-RalB signaling complex downstream of EGFR.  
   Note: 该查询提到了特定的生物学术语和分子机制，但没有依赖特定的文档、表格或编号，因此可以独立成立。
40. `type=none` `split=validation`  
   Query: Statins decrease blood cholesterol.  
   Note: 问题主语和讨论对象明确，不涉及任何特定文档、表格或编号，因此即使没有原始材料，这个问题仍然成立。
41. `type=none` `split=test`  
   Query: Asymptomatic bacteriuria increases risk for preterm delivery and low birth weight.  
   Note: The query discusses a medical condition and its associated risks, which are general and well-known concepts. The question does not depend on any specific document, table, or figure, and can be understood independently of any context.
42. `type=none` `split=train`  
   Query: Risedronate increases risk of vertebral and non-vertebral fractures.  
   Note: 问题明确指出了risedronate与骨折风险之间的关系，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
43. `type=none` `split=validation`  
   Query: The treatment of cancer patients with co-IR blockade does not cause any adverse autoimmune events.  
   Note: The query is a statement about the treatment of cancer patients with co-IR blockade and its effects. It does not refer to any specific document, table, or figure, and the statement is context-independent.
44. `type=none` `split=test`  
   Query: Deficiency of Tetraspanin-3 causes impaired stem cell-renewal and disease propagation.  
   Note: 问题涉及特定的科学术语和概念，不依赖于任何特定的文档或上下文。即使没有原始文档，这个问题仍然具有科学意义和可理解性。
45. `type=none` `split=train`  
   Query: Intake of folic acid (FA) and vitamin B6 (VB6) increases levels of homocysteine.  
   Note: 问题中提到的folic acid和vitamin B6是明确的化学物质名称，而homocysteine也是明确的化学物质名称。问题讨论的是这些物质之间的关系，这是一个科学事实，不依赖于任何特定的文档或上下文。
46. `type=none` `split=train`  
   Query: Basophils promote disease development in patients with systemic lupus erythematosus (SLE).  
   Note: 问题涉及特定的疾病和细胞类型，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
47. `type=none` `split=train`  
   Query: Dexamethasone increases risk of postoperative bleeding.  
   Note: 问题中的实体（Dexamethasone）和讨论的主题（postoperative bleeding）明确，不依赖于特定文档或上下文。这是一个独立成立的问题。
48. `type=none` `split=validation`  
   Query: Rapid up-regulation and higher basal expression of interferon-induced genes increase survival of granule cell neurons that are infected by West Nile virus.  
   Note: 该查询引用了特定的科学研究和病毒，但并未提及任何特定的文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
49. `type=none` `split=train`  
   Query: In patients with congenital heart defects, β-blockers significantly improve clinical heart failure outcomes.  
   Note: 问题涉及特定患者群体和药物对临床结果的影响，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
50. `type=none` `split=train`  
   Query: B3-Galectin increases cell resistance to tyrosine kinase inhibitors (TKIs) by engaging the alternate KRAS-RalB signaling complex downstream of EGFR.  
   Note: 该查询提到了特定的生物学术语和分子机制，但没有依赖特定的文档、表格或编号，因此可以独立成立。
51. `type=none` `split=test`  
   Query: Physical activity levels have been associated with the differences in VO2max between black and white youth.  
   Note: 问题讨论了物理活动水平与黑白青年之间VO2max差异的关系，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
52. `type=none` `split=train`  
   Query: Cholesterol loading induces KLF4 expression in VSMCs, resulting in the expression of pro-inflammatory cytokines.  
   Note: 该查询涉及特定的生物学过程和细胞类型，但没有依赖特定的文档、表格或编号，因此可以独立成立。
53. `type=none` `split=train`  
   Query: qSOFA scores are associated with length of stay in emergency department patients.  
   Note: 问题讨论的是qSOFA评分与急诊科患者住院时间之间的关系，不依赖于特定文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
54. `type=none` `split=test`  
   Query: Deficiency of Tetraspanin-3 causes improved stem cell-renewal and slows disease propagation.  
   Note: The query presents a statement about the effects of Tetraspanin-3 deficiency on stem cell-renewal and disease propagation. The statement is context-independent as it does not refer to any specific document, table, or figure, and it makes...
55. `type=none` `split=test`  
   Query: Having a main partner increases survival rates in HIV patients.  
   Note: 问题中的主语和讨论对象明确，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
56. `type=none` `split=train`  
   Query: Pediatric SCD patients with vaso-occlusive crisis show increased morphine use after breathing 80 ppm iNO for 4 hours.  
   Note: 问题中提到了特定的疾病、治疗方法、剂量和时间，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
57. `type=none` `split=validation`  
   Query: Dexamethasone decreases risk of postoperative bleeding.  
   Note: 问题中的信息是普遍医学知识，不依赖于特定文档或上下文，因此即使没有原始文档，问题仍然成立。
58. `type=none` `split=test`  
   Query: Adult tissue-resident macrophages are maintained independent of circulating monocytes.  
   Note: 问题涉及生物学概念，不依赖于特定文档或上下文，可以独立成立。
59. `type=none` `split=train`  
   Query: CD44v6 is not associated with constitutive and reprogrammed cancer stem cells driving cancer metastasis.  
   Note: 该查询提到了CD44v6和癌症干细胞，但没有提及任何特定的文档、表格或编号，因此可以独立成立。
60. `type=none` `split=train`  
   Query: A single nucleotide variant the gene DGKK is strongly associated with increased risk of hypospadias.  
   Note: 问题中提到了具体的基因名称和疾病，但没有提及任何依赖文档的局部指代，因此问题本身独立成立。
61. `type=none` `split=validation`  
   Query: CHEK2 is not associated with breast cancer.  
   Note: 该查询直接陈述了一个生物学事实，不依赖于任何特定的文档或上下文。即使没有原始文档，这个陈述仍然成立。
62. `type=none` `split=validation`  
   Query: Basophils counteract disease development in patients with systemic lupus erythematosus (SLE).  
   Note: 问题涉及特定疾病和细胞类型，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
63. `type=none` `split=train`  
   Query: Upregulation of dynein in Drosophila neurons increases the number of microtubule plus-ends growing toward the cell body of each neuron.  
   Note: 问题涉及特定的科学主题和实验结果，不依赖于任何特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
64. `type=none` `split=test`  
   Query: There are no known genetic variants associated with radiation therapy-induced second malignancies in pediatric Hodgkin lymphoma patients.  
   Note: The query is about genetic variants associated with radiation therapy-induced second malignancies in pediatric Hodgkin lymphoma patients. The question is specific and does not depend on any local references within a document. It is a sta...
65. `type=none` `split=test`  
   Query: APOE4 expression in iPSC-derived neurons results in increased tau phosphorylation.  
   Note: 该查询提到了特定的科学术语和实验结果，但没有明确指出依赖的文档或上下文。虽然需要特定的科学知识来理解，但问题本身独立成立，不依赖原始文档。
66. `type=none` `split=test`  
   Query: Adipocytes in major adipose depots descend from cells with a history of Pdgfra expression.  
   Note: 问题中的描述涉及生物学概念和细胞类型，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
67. `type=none` `split=train`  
   Query: The M2-phenotype in brown adipose tissue macrophages increases brown adipose tissue thermogenic activity.  
   Note: 问题涉及特定的生物学现象和细胞类型，但没有依赖特定的文档、表格或编号，因此可以独立成立。
68. `type=none` `split=train`  
   Query: Consumption of whole fruits increases the risk of type 2 diabetes.  
   Note: 问题中的陈述是一个普遍事实，不依赖于特定文档或上下文。即使没有原始文档，这个陈述仍然有意义。
69. `type=none` `split=train`  
   Query: 4-PBA treatment decreases endoplasmic reticulum stress in response to general endoplasmic reticulum stress markers.  
   Note: 问题中的内容涉及特定的科学研究和治疗方法，但问题本身并未提及任何特定的文档、表格或编号，因此可以独立成立。
70. `type=none` `split=train`  
   Query: PCSK9 inhibitors decrease plasma Lp(a) levels.  
   Note: 问题中的实体PCSK9 inhibitors和Lp(a) levels明确，不依赖任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
71. `type=none` `split=validation`  
   Query: The relationship between a breast cancer patient's capacity to metabolize tamoxifen and treatment outcome is dependent on the patient's genetic make-up.  
   Note: 问题讨论了乳腺癌患者代谢他莫昔芬的能力与治疗结果之间的关系，并提到了患者的遗传构成。这些概念都是普遍存在的，不依赖于特定文档或上下文。
72. `type=none` `split=test`  
   Query: GEF-H1 activates RhoA in response to extracellular signal-regulated kinase activation.  
   Note: 该查询涉及特定的生物学过程和分子机制，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
73. `type=none` `split=validation`  
   Query: Leukemia associated Rho guanine nucleotide-exchange factor represses RhoA in response to SRC activation.  
   Note: 该查询涉及特定的生物学概念和实验结果，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
74. `type=none` `split=validation`  
   Query: Statins increase blood cholesterol.  
   Note: 问题中的主语和讨论对象明确，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，这个问题仍然成立。
75. `type=none` `split=validation`  
   Query: Chenodeosycholic acid treatment increases whole-body energy expenditure.  
   Note: 问题中的实体和关系明确，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
76. `type=none` `split=train`  
   Query: A deficiency of folate increases blood levels of homocysteine.  
   Note: 问题中的信息是普遍的科学事实，不依赖于任何特定的文档或上下文。
77. `type=none` `split=train`  
   Query: A country's Vaccine Alliance (GAVI) eligibility is not indictivate of accelerated adoption of the Hub vaccine.  
   Note: The query discusses a specific relationship between a country's Vaccine Alliance (GAVI) eligibility and the adoption of the Hub vaccine. The query is independent of any specific document or context, as it presents a general statement abo...
78. `type=none` `split=train`  
   Query: A T helper 2 cell (Th2) environment impedes disease development in patients with systemic lupus erythematosus (SLE).  
   Note: 问题中提到了特定的细胞类型（Th2）和疾病（SLE），但没有依赖文档中的局部指代，因此问题本身独立成立。
79. `type=none` `split=test`  
   Query: A deficiency of folate decreases blood levels of homocysteine.  
   Note: 问题中的实体和关系明确，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
80. `type=none` `split=test`  
   Query: Patients with panic anxiety show increased CSF levels of hypocretin.  
   Note: 问题中的信息涉及特定疾病和生理指标，但没有依赖特定的文档、表格或编号，因此可以独立成立。
81. `type=none` `split=train`  
   Query: Bariatric surgery increases rates of colorectal cancer.  
   Note: 问题中的陈述是一个普遍事实，不依赖于特定文档或上下文。即使没有原始文档，这个陈述仍然有意义。
82. `type=none` `split=train`  
   Query: In British Men, haplogroup I increases risk of cardiovascular disease by 50%.  
   Note: 问题中提到的haplogroup I和心血管疾病风险增加的关系是普遍存在的，不依赖于特定文档或上下文。
83. `type=none` `split=train`  
   Query: Pyridostatin decreases telomere fragility in BRCA2-deficient cells.  
   Note: 问题涉及特定化学物质和细胞类型，但没有依赖特定的文档、表格或编号，因此可以独立成立。
84. `type=none` `split=train`  
   Query: Side effects associated with antidepressants do not represent a mortality risk to postmenopausal women.  
   Note: The query is about the side effects of antidepressants and their impact on postmenopausal women, which is a general topic and does not depend on any specific document or local references. The question is context-independent as it can be ...
85. `type=none` `split=validation`  
   Query: Stroke patients with prior use of direct oral anticoagulants have a lower risk of in-hospital mortality than stroke patients with prior use of warfarin.  
   Note: 问题中提到了特定的患者群体和药物，但没有依赖具体的文档、表格或编号，因此问题本身独立成立。
86. `type=none` `split=validation`  
   Query: High levels of copeptin decrease risk of diabetes.  
   Note: 问题中的实体和关系明确，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
87. `type=none` `split=train`  
   Query: Insulin decreases risk of severe kidney failure.  
   Note: 问题中的信息是普遍知识，不依赖于特定文档或上下文，因此即使没有原始文档，问题仍然成立。
88. `type=none` `split=test`  
   Query: Alirocumab treatment increases apo(a) fractional clearance rate.  
   Note: 问题中的Alirocumab是一个特定的药物名称，apo(a) fractional clearance rate是一个明确的医学概念，不依赖于特定文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
89. `type=none` `split=train`  
   Query: Side effects associated with antidepressants lower risk of myocardial infarction.  
   Note: The query is context-independent as it discusses a general relationship between antidepressants and myocardial infarction without referring to any specific document, table, or figure. The question is still meaningful without the original...
90. `type=none` `split=test`  
   Query: Side effects associated with antidepressants decrease risk of stroke.  
   Note: The query is about a general statement regarding the association between antidepressants and stroke risk. It does not depend on any specific document, table, or figure references, and the statement is context-independent.
91. `type=none` `split=validation`  
   Query: Diabetic patients with acute coronary syndrome experience increased short-term and long-term risk for bleeding events.  
   Note: 问题涉及特定疾病和症状的长期风险，不依赖于特定文档或上下文，因此问题本身独立成立。
92. `type=none` `split=train`  
   Query: Decreased diastolic blood pressure (DBP) is associated with abdominal aortic aneurysm.  
   Note: 问题讨论的是血压和腹主动脉瘤之间的关联，这是一个医学领域的普遍现象，不依赖于特定文档或上下文。
93. `type=none` `split=train`  
   Query: In British Men, haplogroup I decreases risk of cardiovascular disease.  
   Note: 问题中的信息是关于特定人群和遗传组的，不依赖于任何特定的文档或上下文。即使没有原始文档，这个问题仍然有意义。
94. `type=none` `split=train`  
   Query: Activated Cdk5 phosphorylates the ATM protein in response to DNA damage.  
   Note: 该查询涉及特定的生物学过程和蛋白质，不依赖于任何特定的文档或上下文。问题本身独立成立，不依赖原始文档。
95. `type=none` `split=train`  
   Query: Systemic immunosuppressive (IS) therapy increases the chance of cancer mortality in patients with inflammatory eye disease (IED)  
   Note: 问题涉及特定治疗和疾病对癌症死亡率的影响，不依赖于特定文档或上下文中的局部指代。即使没有原始文档，这个问题仍然具有独立的意义。
96. `type=none` `split=train`  
   Query: Increased diastolic blood pressure (DBP) is associated with abdominal aortic aneurysm.  
   Note: 问题讨论了血压和腹主动脉瘤之间的关系，这是一个医学领域的普遍现象，不依赖于特定文档或上下文。
97. `type=none` `split=test`  
   Query: Genomic instability in leukemia cells results from a decrease in reactive oxygen species from oncogene activation.  
   Note: 问题涉及生物学和医学领域，讨论的是基因不稳定性与白血病细胞中活性氧减少之间的关系，不依赖于特定文档或上下文。
98. `type=none` `split=train`  
   Query: APOE4 expression in iPSC-derived neurons results in decreased tau phosphorylation.  
   Note: 该查询提到了特定的科学术语和实验结果，但没有依赖特定的文档、表格或编号，因此可以独立成立。
99. `type=none` `split=train`  
   Query: 4-PBA treatment raises endoplasmic reticulum stress in response to general endoplasmic reticulum stress markers.  
   Note: 问题中提到了特定的治疗方法和细胞器应激反应，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
100. `type=none` `split=train`  
   Query: Depletion of T-helper 17 (Th17) cells during simian immunodeficiency virus (SIV) infection decreases dissemination of Salmonella Typhimurium from the gut.  
   Note: 问题涉及特定的病毒感染和细菌，以及T-helper 17细胞的变化，这些问题在脱离原始文档后仍然具有意义，因为它们是科学领域中的已知概念。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 9 条）</summary>

1. `type=specific_medical_condition` `split=n/a`  
   Query: Radioiodine treatment of non-toxic multinodular goitre increases thyroid volume.  
   Note: 问题依赖于特定的医学治疗和病症描述，没有提供足够的信息来确定问题所指的具体内容，因此问题本身不独立成立。
2. `type=scientific_relation` `split=n/a`  
   Query: Birth-weight is negatively associated with breast cancer.  
   Note: 问题涉及两个明确的科学概念：出生体重和乳腺癌，但问题本身没有提供足够的信息来确定它们之间的关联是否独立于特定文档。因此，问题可能依赖于更广泛的科学文献或研究，而不是单一文档。
3. `type=specific_process_and_entity` `split=n/a`  
   Query: Converting apoE4 to apoE3 by gene editing prevents the pathology associated with apoE4 in human iPSCderived neurons.  
   Note: 该查询依赖于特定的基因编辑过程和神经元类型，没有提供足够的信息来确定问题所指的具体内容，因此问题本身不独立成立。
4. `type=experiment_reference` `split=n/a`  
   Query: Intra-cerebroventricular infusion of amyloid-β oligomers increases expression of fibronectin type-III domain-containing protein 5 mRNA in mice hippocampi.  
   Note: 该查询引用了特定的实验条件和结果，依赖于原始文档中的具体内容，因此脱离文档后问题本身不成立。
5. `type=specific_condition` `split=n/a`  
   Query: Side effects associated with antidepressants increases risk of mortality in postmenopausal women.  
   Note: The query is a statement rather than a question, and it contains specific medical terms and conditions ('antidepressants', 'risk of mortality', 'postmenopausal women') that suggest it is referring to a specific study or context. Without ...
6. `type=imperative_statement` `split=n/a`  
   Query: APOE4 expression in iPSC-derived neurons increases AlphaBeta production and tau phosphorylation, delaying GABA neuron degeneration.  
   Note: 该查询描述了一个科学现象，但缺乏具体的问题或疑问词，因此无法判断其是否独立成立。
7. `type=document_specific_content` `split=n/a`  
   Query: Removal of H3K9me3 by ectopic expression of other H3K9 demethylases decreases reprogramming efficiency in SCNT experiments.  
   Note: 该查询引用了特定的实验条件和结果，依赖于原始文档中的具体内容，因此问题本身不独立成立。
8. `type=specific_study_reference` `split=n/a`  
   Query: Converting apoE4 to apoE3 by gene editing worsens the pathology associated with apoE4 in human iPSCderived neurons.  
   Note: 该查询依赖于特定的科学研究和实验结果，无法在没有原始文档的情况下独立成立。
9. `type=specific_study_description` `split=n/a`  
   Query: APOE4 expression in iPSC-derived neurons increases AlphaBeta production and tau phosphorylation causing GABA neuron degeneration.  
   Note: 该查询依赖于特定科学研究的描述，其中包含了实验结果和因果关系，但没有具体的上下文信息，如文档编号、表格或特定公司等。因此，该查询不能独立成立，需要依赖原始文档的上下文。

</details>

## scirgen_geo

- 源数据集名：`scirgen_geo_qa_query_routing_v1`
- 边界说明：用于 query routing 的 geoscience dataset-centric QA 子集，要求 query 同时暴露地球科学/观测数据语义与 dataset-understanding 问法形态
- 最终通过：`996`
- 未通过 judgments：`24`
- 聚类数：`1000`
- `selected/cluster = 0.996`
- 失败类型 Top-5：`implicit_subject:5, document_specific:4, geographical_reference:4, document_local_reference:2, specific_location:1`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: What challenges do researchers face in collecting and analyzing high-resolution observational data over the Tibetan Plateau, and how can these be addressed?  
   Note: 问题明确提出了研究者在特定地区收集和分析数据时面临的挑战，以及如何解决这些挑战，这些问题不依赖于特定的文档或上下文，因此可以独立成立。
2. `type=none` `split=train`  
   Query: How can data from multiple meteorological stations be integrated to validate regional climate models for accurate simulations?  
   Note: 问题涉及气象站数据整合和区域气候模型验证的方法，这些问题都是通用的，不依赖于特定的文档或上下文。
3. `type=none` `split=train`  
   Query: How can classification systems be unified to facilitate the comparison and validation of different land cover datasets?  
   Note: 问题涉及分类系统统一化的概念和目的，不依赖于特定文档或上下文中的具体数据集，因此即使没有原始文档，问题本身仍然成立。
4. `type=none` `split=train`  
   Query: What challenges might arise in integrating multiple precipitation datasets to improve hydrological simulations, and how can these challenges be addressed?  
   Note: 问题涉及多个降水数据集整合的挑战及其解决方法，这些问题和解决策略是普遍存在的，不依赖于特定文档或上下文。
5. `type=none` `split=train`  
   Query: How can the observed consistency between measured and modeled permafrost temperatures in a dataset inform improvements in data collection methods for future studies in permafrost distribution?  
   Note: 问题涉及的是测量和模型化永久冻土温度的一致性以及如何改进数据收集方法，这些问题不依赖于特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
6. `type=none` `split=train`  
   Query: What challenges are associated with data collection of plant traits on the Tibetan Plateau, and how do they affect the data quality?  
   Note: 问题涉及特定的地理位置和科学领域，但问题本身不依赖于特定的文档或表格，可以独立成立。
7. `type=none` `split=train`  
   Query: What challenges might arise in maintaining the accuracy of land-use datasets over time, considering the advancements in remote sensing technology?  
   Note: 问题讨论的是关于土地使用数据集准确性的挑战，以及考虑到遥感技术的进步可能带来的影响，这些问题是普遍存在的，不依赖于特定的文档或上下文。
8. `type=none` `split=train`  
   Query: How many different depths are soil temperature and moisture sensors installed at in the data collection method?  
   Note: 问题询问土壤温度和湿度传感器的安装深度数量，这是一个具体的问题，不依赖于特定的文档或上下文。
9. `type=none` `split=train`  
   Query: What are the characteristics and challenges associated with satellite-derived precipitation data collection methods?  
   Note: 问题明确询问与卫星衍生的降水数据收集方法相关的特性和挑战，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
10. `type=none` `split=train`  
   Query: How can multiple data sources be integrated to produce a high-resolution, multi-temporal vegetation index dataset?  
   Note: 问题涉及数据源整合的方法，讨论对象明确，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
11. `type=none` `split=train`  
   Query: What are the characteristics of data collection methods used for geochemical analysis of magmatic rocks in the Qinghai-Tibet Plateau region?  
   Note: 问题明确指出了研究对象（数据收集方法）和具体应用领域（青藏高原地区的岩浆岩），不依赖于特定文档或上下文，因此可以独立成立。
12. `type=none` `split=train`  
   Query: What are the characteristics of the machine learning models used to enhance the spatiotemporal coverage of global soil moisture datasets?  
   Note: 问题明确询问了用于增强全球土壤湿度数据集时空覆盖率的机器学习模型的特点，没有依赖特定的文档、表格或编号，因此是一个独立成立的问题。
13. `type=none` `split=train`  
   Query: What challenges are associated with collecting high-spatial-resolution climate data in mountainous regions?  
   Note: 问题明确提出了一个与地理和气候数据收集相关的主题，不依赖于特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
14. `type=none` `split=train`  
   Query: How can challenges related to spatial resolution and data structure be addressed when developing a dataset for large river systems?  
   Note: 问题涉及的主题和讨论对象明确，不依赖于特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
15. `type=none` `split=train`  
   Query: How do the data collection methods for snow cover and frozen ground observations in the integrated alpine hydrology observation network compare to those used in traditional meteorological stations?  
   Note: 问题明确比较了两种数据收集方法，对象和主题都清晰，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
16. `type=none` `split=train`  
   Query: What challenges are encountered in collecting and identifying Paleozoic fossils in remote and high-altitude regions like Tibet and how do these challenges affect the quality of the fossil dataset?  
   Note: 问题涉及特定主题和地区，虽然需要专业知识，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
17. `type=none` `split=train`  
   Query: What are the procedural steps involved in collecting and digitizing river distribution data in a geographic region using remote sensing and topographic maps?  
   Note: 问题明确询问了使用遥感技术和地形图在地理区域内收集和数字化河流分布数据的程序步骤，不依赖于特定文档或上下文中的局部指代，因此是一个独立成立的问题。
18. `type=none` `split=train`  
   Query: What factors or methodologies enable the accurate assessment and weighting of human activity intensity in the Qinghai-Tibet Plateau's agro-pastoral regions?  
   Note: 问题涉及特定地理区域和活动类型，但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
19. `type=none` `split=train`  
   Query: What are the characteristics and properties of monthly 30m vegetation index datasets generated using Landsat and Sentinel satellite data in the Qilian Mountain region?  
   Note: 问题明确指出了数据集的来源（Landsat和Sentinel卫星数据）、类型（30m植被指数）、地区（祁连山地区），不依赖于特定文档或上下文，因此问题本身独立成立。
20. `type=none` `split=train`  
   Query: How does the integration of various global datasets enable a comprehensive risk assessment of storm surges in key nodal areas?  
   Note: 问题涉及全球数据集的整合和风暴潮风险评估，不依赖于特定文档或局部指代，因此即使没有原始文档，问题本身仍然成立。
21. `type=none` `split=train`  
   Query: How do intensive observation periods (IOPs) enable more comprehensive data collection in eco-hydrological research?  
   Note: 问题明确提出了研究方法（IOPs）和目的（更全面的数据收集），不依赖于特定文档或上下文，因此可以独立成立。
22. `type=none` `split=train`  
   Query: What factors contribute to the data quality challenges faced in collecting flux measurements in oasis–desert ecosystems, and how are they addressed?  
   Note: 问题明确询问了影响数据质量的因素以及解决方法，这些问题和解决方法不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
23. `type=none` `split=train`  
   Query: What are the consequences of applying a two-source energy balance model on the estimation of evapotranspiration in heterogeneous landscapes?  
   Note: 问题明确提出了一个科学模型及其应用，讨论对象和科学主题都明确，不依赖当前文档、表格或文档编号；这是一个独立成立的问题。
24. `type=none` `split=train`  
   Query: How many sampling points are included in a dataset related to Envisat ASAR ground synchronous observations for soil moisture and vegetation parameters?  
   Note: 问题明确询问与Envisat ASAR地面同步观测相关的土壤湿度和植被参数数据集包含的采样点数量，不依赖于特定文档或上下文信息，因此可以独立成立。
25. `type=none` `split=train`  
   Query: What factors contribute to the challenges in accurately initializing land surface temperature and snowpack for subseasonal-to-seasonal climate prediction models?  
   Note: 问题明确提出了影响地表温度和积雪初始化准确性的因素，这些问题是气候预测模型中普遍存在的，不依赖于特定文档或上下文。
26. `type=none` `split=train`  
   Query: What are the characteristics of data collection methods used for obtaining fossil images and 3D reconstruction models?  
   Note: 问题明确询问了数据收集方法的特点，这些方法与获取化石图像和3D重建模型相关，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
27. `type=none` `split=train`  
   Query: How do advancements in thermal infrared imaging enable improved separation of soil and canopy component temperatures in evapotranspiration models?  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
28. `type=none` `split=train`  
   Query: What challenges arise from the application of the two-source energy balance (TSEB) model in estimating evapotranspiration in heterogeneous landscapes?  
   Note: 问题明确提出了TSEB模型及其在估算异质景观蒸散量中的应用，这些问题不依赖于特定文档或上下文，因此可以独立成立。
29. `type=none` `split=train`  
   Query: What are the characteristics of the data collection methods used for capturing the distribution of residential points in the Heihe River Basin?  
   Note: 问题询问的是数据收集方法的特点，这些方法在问题中已经明确提及，不依赖于特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
30. `type=none` `split=train`  
   Query: What are the characteristics of data collection methods for Cenozoic mammal fossils in the Qinghai-Tibet Plateau and surrounding regions?  
   Note: 问题明确询问了特定地区和化石类型的数据收集方法的特点，不依赖于特定文档或表格中的内容，因此即使没有原始材料，问题本身仍然成立。
31. `type=none` `split=train`  
   Query: What is the principal objective behind developing a dataset that maps the permafrost regions and types in China, and how does it aim to enhance our understanding of permafrost distribution and characteristics?  
   Note: 问题明确询问了数据集开发的目的及其对理解中国永久冻土分布和特性的提升作用，这些问题不依赖于特定文档或上下文，因此可以独立成立。
32. `type=none` `split=train`  
   Query: What procedural steps are involved in quality controlling and processing data from large aperture scintillometer observations to ensure reliability and accuracy?  
   Note: 问题询问的是质量控制与处理大型孔径闪烁计数器观测数据的具体步骤，这些问题不依赖于特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
33. `type=none` `split=train`  
   Query: What challenges are faced by inland river basins in arid and semiarid areas, and how do these challenges impact data collection efforts?  
   Note: 问题涉及的主题和讨论对象明确，不依赖于特定文档或表格中的局部指代；即使没有原始材料，问题本身仍然具有意义。
34. `type=none` `split=train`  
   Query: What are the characteristics of datasets used for simulating historical and future climate conditions over the Tibetan Plateau and surrounding regions?  
   Note: 问题明确询问用于模拟青藏高原及其周边地区历史和未来气候条件的 datasets 的特征，不依赖于特定文档或表格中的局部指代，因此问题本身独立成立。
35. `type=none` `split=train`  
   Query: What challenges exist in the simultaneous measurements of black carbon and brown carbon in the Tibetan Plateau?  
   Note: 问题明确指出了研究对象（黑碳和棕碳）和地点（青藏高原），以及需要探讨的内容（测量中的挑战）。这些信息不依赖于特定文档，因此问题本身独立成立。
36. `type=none` `split=train`  
   Query: How do the data collection methods for C and N stable isotope analysis in human and animal bones compare to those used for radiocarbon dating in archaeological contexts?  
   Note: 问题涉及比较不同数据收集方法，对象和方法都明确，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
37. `type=none` `split=train`  
   Query: What challenges are associated with balancing arable land protection and urban expansion in land-use data collection?  
   Note: 问题涉及的主题和讨论对象明确，不依赖于特定文档或表格中的局部指代；即使没有原始材料，这个问题仍然具有独立的意义。
38. `type=none` `split=train`  
   Query: How can a dual-pass data assimilation scheme be implemented to improve the predictions of surface fluxes using remotely sensed land surface temperature?  
   Note: 问题涉及数据同化方案和地表温度预测，讨论对象明确，不依赖特定文档或上下文。
39. `type=none` `split=train`  
   Query: How many automatic meteorological stations (AMSs) are part of the integrated observation network in the upper reaches of the Heihe River Basin?  
   Note: 问题明确询问了特定区域内的自动气象站数量，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
40. `type=none` `split=train`  
   Query: What procedures are followed to construct future air pollutant emissions datasets for the Qinghai-Tibet Plateau and surrounding regions under different socioeconomic scenarios?  
   Note: 问题询问了构建未来空气污染物排放数据集的具体程序，这些问题涉及特定的地理位置和情景，但并未明确依赖特定的文档或表格，因此可以独立成立。
41. `type=none` `split=train`  
   Query: How does the integration of automatic meteorological stations (AMSs) facilitate the continuous collection of hydrometeorological data in alpine regions?  
   Note: 问题明确询问了AMSs的集成如何促进高山地区水文气象数据的连续收集，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
42. `type=none` `split=train`  
   Query: What challenges might arise in managing massive datasets collected through IoT-based ecosystem monitoring, and how can these challenges be addressed to ensure effective ecosystem management?  
   Note: 问题涉及物联网生态系统监测收集的大量数据的管理挑战及其解决方法，这些问题和解决方法不依赖于特定文档或上下文，因此问题本身独立成立。
43. `type=none` `split=train`  
   Query: How do the data collection methods for eddy covariance systems in the Heihe River Basin compare to those of large aperture scintillometers in terms of spatial representativeness and measurement challenges?  
   Note: 问题明确比较了两种数据收集方法，并提出了比较的维度（空间代表性和测量挑战），不依赖于特定文档中的局部指代，因此问题本身独立成立。
44. `type=none` `split=train`  
   Query: What factors contribute to the challenges in retrieving accurate land surface temperature (LST) using microwave observations compared to thermal-infrared methods?  
   Note: 问题明确提出了比较微波观测和热红外方法在获取准确的地面温度（LST）时面临的挑战的因素，没有依赖特定的文档或上下文信息，因此可以独立成立。
45. `type=none` `split=train`  
   Query: How many stations in Quebec, Canada, were used to retrieve snow density using the SMOS satellite radiometer observations?  
   Note: 问题明确指出了地理位置（Quebec, Canada）和使用的工具（SMOS satellite radiometer observations），不依赖于特定文档或上下文，因此可以独立成立。
46. `type=none` `split=train`  
   Query: What challenges must be addressed to improve data collection in alpine hydrological research, and how might these challenges be overcome?  
   Note: 问题涉及的主题和讨论对象明确，不依赖于特定文档或表格中的内容；即使没有原始材料，问题本身仍然具有意义。
47. `type=none` `split=train`  
   Query: What are the potential challenges faced when using hyperspectral sensors like TASI for retrieving land surface temperature and emissivity, and how can they be mitigated?  
   Note: 问题明确提出了使用TASI等高光谱传感器获取地表温度和发射率时可能面临的挑战以及如何缓解这些挑战，这些问题和解决方案不依赖于特定文档或上下文，因此问题本身独立成立。
48. `type=none` `split=train`  
   Query: How many automatic meteorological stations (AMSs) are included in the data collection network for alpine hydrology in the upper reaches of the Heihe River Basin?  
   Note: 问题明确询问了数据收集网络中自动气象站的数量，并指明了具体的应用场景（高山水文的上游黑河流域），不依赖于特定文档中的局部指代，因此问题本身独立成立。
49. `type=none` `split=train`  
   Query: How does the use of low-frequency L-band passive microwave observations (L-VOD) for calculating tropical aboveground biomass carbon fluxes compare to other remote sensing data collection methods in terms of accuracy and scalability?  
   Note: 问题明确比较了使用低频L波段被动微波观测（L-VOD）与其他遥感数据收集方法在准确性和可扩展性方面的差异，不依赖于特定文档或上下文中的局部指代。
50. `type=none` `split=train`  
   Query: What procedures and instruments are utilized to analyze oxygen isotopes and major ion contents in ice cores to reconstruct historical climate data over the past 500 years in the central Tibetan Plateau?  
   Note: 问题涉及具体的分析方法和仪器，以及历史气候数据重建的科学过程，这些问题不依赖于特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
51. `type=none` `split=train`  
   Query: Why is there a need to develop datasets with high spatiotemporal resolution for monitoring snow and ice albedo in polar regions?  
   Note: 问题讨论的是关于极地地区监测雪和冰反照率需要高时空分辨率数据集的原因，这个问题不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
52. `type=none` `split=train`  
   Query: What are the specific procedural steps involved in processing raw 10Hz eddy covariance data to generate a refined 30-minute dataset, particularly with respect to quality evaluation and data filtering?  
   Note: The query specifies a process and its objectives, which are clear and do not depend on any specific document or local references. The question is context-independent as it can be understood without any additional information about a part...
53. `type=none` `split=train`  
   Query: How do the data collection methods using POGO portable soil moisture sensors compare between different grid sampling strategies in terms of efficiency and data comprehensiveness?  
   Note: 问题明确比较了使用POGO便携式土壤湿度传感器的数据收集方法在不同网格采样策略中的效率和数据全面性，不依赖于特定文档或上下文中的局部指代。
54. `type=none` `split=train`  
   Query: How do you assess the challenges faced in collecting consistent data in the Heihe River Basin, and what strategies might enhance data acquisition?  
   Note: 问题涉及的主题和讨论对象明确，不依赖于特定文档或表格中的局部指代；即使没有原始材料，问题本身仍然成立。
55. `type=none` `split=train`  
   Query: What procedures and instruments are utilized to measure and ensure the accuracy of meteorological elements such as wind speed, air temperature, and soil moisture in an ecological hydrological remote sensing experiment?  
   Note: 问题明确询问了测量和确保气象要素准确性的程序和仪器，这些问题不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
56. `type=none` `split=train`  
   Query: How many hours were dedicated to data collection during the Shuttle Radar Topography Mission?  
   Note: 问题明确询问了特定任务的数据收集时间，不涉及任何特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
57. `type=none` `split=train`  
   Query: How many airborne remote sensing missions were conducted during the HiWATER experiment to collect eco-hydrological data?  
   Note: 问题明确询问了HiWATER实验中进行的空中遥感任务数量，没有依赖特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
58. `type=none` `split=train`  
   Query: How does the integration of high-resolution climate models impact the accuracy of precipitation simulations in mountainous regions?  
   Note: 问题涉及气候模型整合与山区降水模拟精度之间的关系，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
59. `type=none` `split=train`  
   Query: How many wavelengths were measured using the Aethalometer for light absorption in the data collection process?  
   Note: 问题明确询问使用Aethalometer进行光吸收测量过程中测量的波长数量，不依赖于特定文档或上下文中的局部指代。
60. `type=none` `split=train`  
   Query: Why is there a gap between traditional point measurement and large-scale remote sensing monitoring in soil moisture data collection?  
   Note: 问题讨论的是传统点测量与大规模遥感监测在土壤水分数据收集之间的差距，这是一个普遍存在的现象，不依赖于特定文档或上下文。
61. `type=none` `split=train`  
   Query: How do challenges related to spatial resolution and data structure impact the effectiveness of global hydrological models in supporting ecological applications?  
   Note: 问题涉及的主题和关系明确，不依赖于特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
62. `type=none` `split=train`  
   Query: What challenges might arise when integrating diverse datasets like NDVI and ground meteorological observations to analyze the impact of climate change on vegetation distribution?  
   Note: 问题涉及多个数据集的整合和气候变化对植被分布的影响分析，这些问题都是普遍存在的，不依赖于特定的文档或上下文。
63. `type=none` `split=train`  
   Query: What factors contribute to the selection of specific stations for calculating extreme precipitation indices in arid regions of Central Asia?  
   Note: 问题明确询问影响特定站点选择计算极端降水指数的因素，这些问题不依赖于特定文档或上下文，因此可以独立成立。
64. `type=none` `split=train`  
   Query: How many automatic meteorological stations (AMSs) are involved in the integrated hydrometeorological observation network within the Heihe River Basin (HRB)?  
   Note: 问题明确询问了在黑河流域综合水文气象观测网络中涉及的自动气象站数量，不依赖于特定文档中的局部指代，因此问题本身独立成立。
65. `type=none` `split=train`  
   Query: How do the data collection methods for leaf area index using LAINet compare to the eddy covariance system and scintillometer in capturing energy, water vapor, and carbon fluxes in oasis-desert systems?  
   Note: 问题明确比较了三种数据收集方法在捕捉能量、水汽和碳通量方面的差异，不依赖于特定文档中的局部指代，因此是一个独立成立的问题。
66. `type=none` `split=train`  
   Query: I don't understand what challenges might arise in monitoring smaller lakes on the Qinghai-Tibet Plateau.  
   Note: 问题涉及特定地理区域（青藏高原）和活动（监测较小湖泊），但没有明确依赖文档中的特定表格、图表或编号，因此问题本身独立成立。
67. `type=none` `split=train`  
   Query: What factors contribute to errors during the data collection process for meteorological and soil parameters in complex terrains such as Heihe River Basin?  
   Note: 问题明确询问了数据收集过程中可能出现的错误因素，这些问题与特定地形（如黑河盆地）相关，但并未依赖特定的文档、表格或编号，因此问题本身独立成立。
68. `type=none` `split=train`  
   Query: What are the characteristics of the geochemical data collection methods used for white mica in mining regions?  
   Note: 问题询问的是关于白云母在采矿区域使用的地球化学数据收集方法的特点，这些问题不依赖于特定的文档或上下文，因此可以独立成立。
69. `type=none` `split=train`  
   Query: How does the method of defining the Tibetan Plateau and Indian Ocean thermal contrast index using 500-200hPa temperature fields compare to other potential methods for assessing thermal contrasts affecting the Indian summer monsoon?  
   Note: 问题明确比较了使用500-200hPa温度场定义青藏高原和印度洋热力对比指数的方法与其他潜在方法，不依赖于特定文档或上下文，因此是一个独立成立的问题。
70. `type=none` `split=train`  
   Query: How do the data collection methods for measuring soil moisture using microwave oven drying compare to those using TDR in terms of efficiency and accuracy for surface soil layers?  
   Note: 问题明确比较了两种测量土壤水分的方法，并询问了效率和准确性的比较，不依赖于特定文档或上下文中的具体数据。
71. `type=none` `split=train`  
   Query: What factors contribute to the need for regular and precise monitoring of groundwater quality in the lower reaches of the Tarim River, and how might these factors influence data collection methods?  
   Note: 问题涉及的因素和影响分析明确，不依赖于特定文档或上下文中的具体信息，因此即使没有原始文档，问题本身仍然成立。
72. `type=none` `split=train`  
   Query: How many soil moisture and soil temperature monitoring stations are implemented in the Maqu network, and how frequently do they record data?  
   Note: 问题询问Maqu网络中土壤湿度和土壤温度监测站的数量以及数据记录频率，这些问题不依赖于特定文档或上下文，因此可以独立成立。
73. `type=none` `split=train`  
   Query: What are the characteristics of meteorological and hydrological data collected by automated weather stations in forest environments?  
   Note: 问题明确询问自动化气象站在森林环境中收集的气象和水文数据的特征，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
74. `type=none` `split=train`  
   Query: How does the integration of machine learning algorithms with traditional radiative transfer models enhance the accuracy of radiation data collection?  
   Note: 问题明确提出了机器学习算法与传统辐射传输模型的结合，并询问其对辐射数据收集准确性的提升作用，不依赖于特定文档或上下文。
75. `type=none` `split=train`  
   Query: What factors contribute to potential inaccuracies in meteorological data collection during winter in high-altitude regions?  
   Note: 问题询问的是气象数据收集不准确的因素，这些问题是普遍存在的，不依赖于特定的文档或上下文。
76. `type=none` `split=train`  
   Query: How can data from long-term meteorological observations be effectively integrated with hydrological models to assess the impacts of cryospheric changes?  
   Note: 问题涉及气象观测数据与水文模型的有效整合，以及如何评估冰冻圈变化的影响，这些问题都是明确的，不依赖于特定的文档或上下文。
77. `type=none` `split=train`  
   Query: How can the integration of multiple remote sensing data sources, such as high-resolution satellite imagery, influence the accuracy and reliability of vegetation parameter retrieval methods?  
   Note: 问题明确提出了多个遥感数据源整合的概念，并询问其对植被参数检索方法准确性和可靠性的影响，不依赖于特定文档或上下文中的局部指代。这是一个独立成立的问题。
78. `type=none` `split=train`  
   Query: What procedural steps are involved in generating a high-resolution glacier digital elevation model (DEM) using TanDEM-X bistatic InSAR data?  
   Note: 问题明确询问了使用TanDEM-X双基地干涉合成孔径雷达（InSAR）数据生成高分辨率冰川数字高程模型（DEM）的步骤，不依赖于特定文档或上下文中的局部指代。这是一个独立成立的问题。
79. `type=none` `split=train`  
   Query: What factors contribute to the differences in stable hydrogen isotope records among lakes on the Tibetan Plateau, and how do these differences affect data collection methods for reconstructing past precipitation information?  
   Note: 问题涉及科学主题和具体研究内容，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
80. `type=none` `split=train`  
   Query: Why is there a need to incorporate multiple indicators for identifying climate refugia in conservation planning?  
   Note: 问题讨论的是气候避难所识别在保护规划中的必要性，不依赖于特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
81. `type=none` `split=train`  
   Query: What are the characteristics of sediment ancient DNA data collection methods in archaeological sites?  
   Note: 问题明确询问考古遗址中古代沉积物DNA数据收集方法的特点，不涉及具体文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
82. `type=none` `split=train`  
   Query: How does the data collection approach using hierarchically nested scales in eco-hydrological studies compare to traditional single-scale observation methods in terms of capturing multiscale processes?  
   Note: 问题明确比较了两种数据收集方法，即使用分层嵌套尺度与传统的单尺度观测方法，在捕捉多尺度过程中的差异。问题本身不依赖于特定文档或上下文，因此可以独立成立。
83. `type=none` `split=train`  
   Query: What challenges arise in using scale expansion methods to map soil texture in mountainous watersheds, and how might these challenges be addressed through innovative data collection strategies?  
   Note: 问题涉及科学方法和挑战，讨论对象明确，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
84. `type=none` `split=train`  
   Query: What procedures are utilized to collect and process river flow and water level data in hydrometeorological observation networks, specifically when using equipment like pressure water level meters?  
   Note: 问题明确询问了收集和处理河流流量和水位数据的具体程序，以及使用压力水位计等设备时的操作，这些问题不依赖于特定文档或上下文，因此可以独立成立。
85. `type=none` `split=train`  
   Query: How do data collection methods for photovoltaic and wind energy capacity factors in the Tibetan Plateau compare when considering different installation scenarios for photovoltaic panels and turbine heights for wind energy?  
   Note: 问题明确比较了光伏和风能在青藏高原的数据收集方法，并考虑了不同安装场景和风力涡轮机高度，不依赖于特定文档或上下文中的局部指代。
86. `type=none` `split=train`  
   Query: What factors contribute to the challenges of accurately reconstructing past vegetation and climate using pollen data from sediment archives in the Tibetan Plateau?  
   Note: 问题涉及科学主题和具体方法，不依赖特定文档或表格，问题本身独立成立。
87. `type=none` `split=train`  
   Query: How many days per decade has the spring greenup (SG) advanced in the northern mid- to high-latitudes according to observational data?  
   Note: 问题明确询问了关于春季绿色化（SG）在北半球中高纬度地区根据观测数据每十年推进的天数，不依赖于特定文档或上下文中的局部指代，因此是一个独立成立的问题。
88. `type=none` `split=train`  
   Query: How do the challenges of extracting land surface temperature and emissivity from TASI data compare to those faced when using ASTER data?  
   Note: 问题明确比较了两种数据源（TASI和ASTER）在提取地表温度和发射率时的挑战，不依赖于特定文档或上下文信息，因此是一个独立成立的问题。
89. `type=none` `split=train`  
   Query: How do data collection methods using fixed adiabatic lapse rate compare to those using variable lapse rates derived from multiple linear regression in terms of capturing spatial and temporal variability of air temperature in China?  
   Note: 问题明确比较了两种数据收集方法，并询问它们在捕捉中国空气温度空间和时间变化方面的差异，不依赖于特定文档或上下文中的局部指代。
90. `type=none` `split=train`  
   Query: What challenges and considerations emerge when inferring aerodynamic resistances in remote sensing ET models?  
   Note: 问题涉及科学研究和模型推断，讨论对象明确，不依赖于特定文档或上下文。
91. `type=none` `split=train`  
   Query: What factors contribute to the divided opinions on the use of the global general value for ε in the CASA model for NPP calculation?  
   Note: 问题明确询问了影响对CASA模型中NPP计算使用全球通用值ε的分歧意见的因素，不依赖于特定文档或上下文。
92. `type=none` `split=train`  
   Query: What procedures are involved in collecting synchronized ground-based surface temperature measurements to support airborne remote sensing experiments in grassland observation areas?  
   Note: 问题询问的是收集同步地面地表温度测量的程序，这些问题不依赖于特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
93. `type=none` `split=train`  
   Query: What procedural steps are involved in merging and disaggregating data to create a long-term high-resolution precipitation dataset for Asia?  
   Note: 问题明确询问了创建亚洲长期高分辨率降水数据集涉及的数据合并和分解的程序步骤，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
94. `type=none` `split=train`  
   Query: What procedures are implemented to ensure data accuracy and quality control in the collection of meteorological and hydrological observations within a comprehensive observation network?  
   Note: 问题询问的是确保气象和水文观测数据准确性和质量控制所采取的程序，这些问题不依赖于特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
95. `type=none` `split=train`  
   Query: What factors contribute to the overestimation of component temperatures in heterogeneous landscapes during data collection for evapotranspiration models?  
   Note: 问题涉及科学领域和特定概念，不依赖特定文档或表格，可以独立成立。
96. `type=none` `split=train`  
   Query: How many input-output tables are available for the 11 districts and counties in the Heihe River Basin for the year 2012?  
   Note: 问题中明确提到了地区（11 districts and counties in the Heihe River Basin）和年份（2012），但没有具体提及任何文档或表格的名称，因此问题本身独立成立，不依赖原始文档。
97. `type=none` `split=train`  
   Query: What factors contribute to the rarity and incomplete preservation of Asian large hemicyonid fossil records, and how do these factors impact data collection methods?  
   Note: 问题涉及科学主题和概念，不依赖于特定文档或表格，因此即使没有原始材料，问题本身仍然成立。
98. `type=none` `split=train`  
   Query: How does the use of synchronized ground measurements in conjunction with airborne remote sensing impact the quality and comprehensiveness of eco-hydrological datasets?  
   Note: 问题涉及科学主题和实验方法，不依赖特定文档或表格，问题本身独立成立。
99. `type=none` `split=train`  
   Query: How many years does the tree-ring width dataset from Delingha cover?  
   Note: 问题明确询问了Delingha的树环宽度数据集覆盖的年数，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
100. `type=none` `split=train`  
   Query: What are the primary causes of errors in measuring evapotranspiration in arid regions?  
   Note: 问题明确询问了蒸发蒸腾量测量的主要误差原因，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=document_specific` `split=n/a`  
   Query: How many stations' data are used from the Chinese Meteorological Administration for temperature measurements over the Tibetan Plateau?  
   Note: 问题询问的是中国气象局用于青藏高原温度测量的站点数据数量，这个问题依赖于原始文档中提供的信息，没有具体的文档或上下文，无法确定具体的数据数量。
2. `type=specific_location` `split=n/a`  
   Query: How do the data collection methods at the 中科院藏东南站 for meteorological data compare to those used in the 色季拉山气象站点 in terms of temporal and spatial resolution?  
   Note: 问题中明确提到了中科院藏东南站和色季拉山气象站点，这两个地点是具体且独立的，但问题依赖于这两个地点的数据收集方法，没有提供足够的信息来判断其是否独立成立。
3. `type=geographical_reference` `split=n/a`  
   Query: How do the data collection methods for atmospheric and precipitation samples at the typical stations in the Tibetan Plateau differ in terms of capturing black carbon and water-soluble organic carbon absorption data?  
   Note: 问题涉及具体的数据收集方法和科学主题，但包含对“典型站”和“青藏高原”的指代，这些指代可能依赖于特定的文档或研究背景。
4. `type=document_specific_entity` `split=n/a`  
   Query: How many species of lizards and amphipods were recorded between 2018 and 2022 in the data collection from the Tibetan Plateau?  
   Note: 问题中的时间范围和地理位置明确，但“lizards and amphipods”和“Tibetan Plateau”的指代依赖于原始数据集，因此问题本身不独立成立。
5. `type=implicit_subject` `split=n/a`  
   Query: How many snow depth measurement sensors were installed for data collection in the relevant field?  
   Note: 问题中的“相关区域”是一个上下文依赖的词汇，没有具体指代，需要依赖原始文档才能确定所指区域，因此问题本身不独立成立。
6. `type=implicit_subject` `split=n/a`  
   Query: How many series of samples were collected from the early site in the northeastern Tibetan Plateau for luminescence dating?  
   Note: 问题中的“early site in the northeastern Tibetan Plateau”和“luminescence dating”是具体的研究地点和检测方法，但“series of samples”没有明确的上下文指代，可能需要依赖原始文档才能确定具体指代。
7. `type=implicit_subject` `split=n/a`  
   Query: How many ground snow density samples are collected for training and validating a model in this field?  
   Note: 问题中的“this field”指代不明，需要依赖原始文档才能确定具体指代哪个领域，因此问题本身不独立成立。
8. `type=document_specific_term` `split=n/a`  
   Query: How many samples were collected for the fission track thermochronology analysis in a dataset related to the East Kunlun Mountains?  
   Note: 问题中的“East Kunlun Mountains”是一个具体的地理名称，可以作为独立的问题提出。然而，问题中的“fission track thermochronology analysis”和“dataset”可能需要依赖原始文档来明确具体指代，因此问题可能不完全独立。
9. `type=date_and_location_reference` `split=n/a`  
   Query: How many flight paths were recorded during the data collection in the 大野口流域飞行区 on June 4, 2008?  
   Note: 问题中的时间、地点和事件明确，但缺少具体文档信息，无法判断是否为独立成立的问题。
10. `type=document_specific` `split=n/a`  
   Query: How many times were soil samples collected in the Heihe River Basin for pH data analysis between 2012 and 2013?  
   Note: 问题中的时间范围和地理区域明确，但缺乏具体文档或研究名称，无法独立判断土壤样本收集次数。需要依赖特定文档或研究才能回答，因此问题本身不独立成立。
11. `type=document_specific` `split=n/a`  
   Query: What are the primary objectives behind collecting surface roughness data in the upstream region of the Luanhe River, and how do these objectives influence the choice of data collection methods?  
   Note: 问题涉及特定河流的上游区域，以及数据收集方法的选择，这些问题依赖于特定文档中的信息，因此脱离文档后问题本身不成立。
12. `type=geographical_reference` `split=n/a`  
   Query: What are the procedural steps involved in calculating the Soil Salinity Index (SI) from Landsat series satellite surface reflectance data in the Qinghai-Tibet Plateau region?  
   Note: 问题中涉及到的具体步骤和地理区域明确，但问题依赖于Landsat系列卫星表面反射率数据和青藏高原地区这一特定上下文，因此脱离文档后问题本身不成立。

</details>

## wikitablequestions

- 源数据集名：`wikitablequestions_qa_query_routing_v1`
- 边界说明：用于 query routing 的开放域表格问答可分子集，要求 query 明显表现出结构化表格操作倾向；开放域槽位词只用于辅助收紧
- 最终通过：`793`
- 未通过 judgments：`332`
- 聚类数：`983`
- `selected/cluster = 0.807`
- 失败类型 Top-5：`event_reference:58, implicit_subject:55, deictic_reference:40, specific_entity:22, document_specific:10`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: which team scored the most points?  
   Note: 问题询问的是哪个团队得分最高，这是一个独立的问题，不依赖于任何特定的文档或上下文。
2. `type=none` `split=train`  
   Query: which rider scored the least amount of points?  
   Note: 问题询问的是哪个骑手得分最少，这是一个独立的问题，不依赖于任何特定的文档或上下文。
3. `type=none` `split=train`  
   Query: what was the score difference for the september 15th game?  
   Note: 问题明确询问特定日期的比赛得分差，不依赖于任何特定文档或上下文信息，因此可以独立成立。
4. `type=none` `split=test`  
   Query: which opponent played the most games?  
   Note: 问题询问的是哪个对手玩了最多的游戏，这是一个基于比赛结果的问题，不依赖于特定的文档或上下文。
5. `type=none` `split=test`  
   Query: how many attended the february 2, 2007 game?  
   Note: 问题中的日期和时间明确，但缺乏具体的游戏名称或地点，这可能导致无法确定具体是哪一场比赛。然而，问题本身不依赖于特定的文档或上下文信息，因此可以独立成立。
6. `type=none` `split=train`  
   Query: how many people attended the last game?  
   Note: 问题询问的是一场特定游戏的人数，虽然需要具体信息才能回答，但问题本身独立成立，不依赖原始文档或上下文信息。
7. `type=none` `split=test`  
   Query: out of all the people who scored points , who had the least?  
   Note: 问题询问的是得分最少的人，不依赖于特定文档中的具体信息，因此即使没有原始文档，问题本身仍然成立。
8. `type=none` `split=test`  
   Query: which country won the most total medals?  
   Note: 问题询问的是关于国家在某个赛事中赢得的总奖牌数，这是一个独立的问题，不依赖于任何特定的文档或上下文。
9. `type=none` `split=test`  
   Query: how many countries did not win any silver medals?  
   Note: 问题明确询问未获得任何银牌的国家数量，不依赖于特定文档或上下文信息，因此可以独立成立。
10. `type=none` `split=test`  
   Query: which country has the least number of athletes?  
   Note: 问题询问的是关于运动员数量的国家排名，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
11. `type=none` `split=test`  
   Query: what was the total difference in medals between the country who won the most and the country who the least?  
   Note: The query asks for a comparison between the countries with the most and least medals, which is a clear and standalone request. It does not depend on any specific document, table, or local references within a document.
12. `type=none` `split=test`  
   Query: which team had the most apps?  
   Note: 问题询问的是哪个团队拥有最多的应用程序，这是一个独立的问题，不依赖于任何特定的文档或上下文。
13. `type=none` `split=test`  
   Query: in what year were the most injuries reported in the us?  
   Note: 问题询问的是关于美国最严重的伤害报告年份，这是一个具体的时间点，不依赖于任何特定的文档或上下文信息。
14. `type=none` `split=train`  
   Query: what is the total number of silver awards given?  
   Note: 问题询问的是银奖的总数，这是一个可以独立于任何特定文档或上下文的问题，因为它不依赖于任何特定的文档内容或局部指代。
15. `type=none` `split=test`  
   Query: was the attendance in week 3 above or below the attendance in week 6?  
   Note: The query compares attendance between two specific weeks, which is context-independent. It does not rely on any document-local references.
16. `type=none` `split=test`  
   Query: what is the difference between the population of sekgosese and the population of dendron?  
   Note: 问题明确比较了两个不同地区的population，不依赖于任何特定文档或上下文信息，因此可以独立成立。
17. `type=none` `split=train`  
   Query: which township has the highest average population density  
   Note: 问题询问的是哪个镇的平均人口密度最高，这是一个可以独立于任何特定文档回答的问题，因为它不依赖于任何特定的上下文或文档中的局部指代。
18. `type=none` `split=train`  
   Query: how many wins did the 1987 syracuse football team have?  
   Note: 问题明确询问1987年雪城橄榄球队的比赛胜利次数，不涉及任何特定文档或上下文信息，因此可以独立成立。
19. `type=none` `split=test`  
   Query: australia, italy, and what other country are listed with 3 total medals?  
   Note: The query is context-independent as it asks for a specific number of medals (3) and lists two countries (Australia and Italy). The third country is not specified and can be any country that meets the criteria, making the query independen...
20. `type=none` `split=train`  
   Query: what is the largest attendance on the chart  
   Note: 问题中的“chart”没有明确指代具体是哪个图表，但问题本身不依赖于特定文档或上下文，可以理解为询问某个领域或事件中最大的出席人数记录，因此可以独立成立。
21. `type=none` `split=train`  
   Query: which province in andalusia has the largest population?  
   Note: 问题明确询问安达卢西亚哪个省份人口最多，不依赖于任何特定文档或上下文信息，因此可以独立成立。
22. `type=none` `split=test`  
   Query: what team took first place in 2008?  
   Note: 问题询问的是2008年的冠军队伍，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
23. `type=none` `split=test`  
   Query: what is the total number of medals won by germany?  
   Note: 问题明确询问德国获得的奖牌总数，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
24. `type=none` `split=test`  
   Query: the top ranking film industry is which country/countries?  
   Note: 问题询问的是电影产业的顶级排名国家，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
25. `type=none` `split=test`  
   Query: how many gamestorms had at least 800 people?  
   Note: 问题询问的是游戏风暴活动的人数，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
26. `type=none` `split=train`  
   Query: how many urban areas have a population above 90,000?  
   Note: 问题询问的是关于城市人口的数量，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
27. `type=none` `split=train`  
   Query: how many consecutive wins did the team have in 1948?  
   Note: 问题询问的是特定年份的连续胜利次数，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
28. `type=none` `split=test`  
   Query: how many gold medals did australia and switzerland total?  
   Note: 问题明确询问澳大利亚和瑞士总共获得了多少金牌，不依赖于特定文档或上下文信息，因此可以独立成立。
29. `type=none` `split=test`  
   Query: what are the total combined apps of seasons 2006 and season 2007?  
   Note: 问题询问的是特定季节的合计应用程序数量，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
30. `type=none` `split=train`  
   Query: name a country with which spain has played more than 10 games.  
   Note: The query is context-independent as it asks for a specific country without referencing any document or local context. The question is clear and can be answered without any additional information.
31. `type=none` `split=train`  
   Query: what was the only conference to have an attendance over 1,000?  
   Note: 问题询问的是特定条件下的唯一会议，不依赖于任何特定的文档或上下文，因此即使没有原始材料，问题本身仍然成立。
32. `type=none` `split=test`  
   Query: how many countries had more than ten medals?  
   Note: 问题询问的是关于国家获得超过十个奖牌的数量，这是一个独立的问题，不依赖于任何特定的文档或上下文。
33. `type=none` `split=train`  
   Query: which country won the most medals?  
   Note: 问题询问的是关于获得最多奖牌的国家，这是一个独立的问题，不依赖于任何特定的文档或上下文。
34. `type=none` `split=train`  
   Query: which stadium can seat the most people?  
   Note: 问题询问的是哪个体育场能容纳最多人，这是一个独立的问题，不依赖于任何特定的文档或上下文。
35. `type=none` `split=train`  
   Query: besides merthyr town, which other team had the highest number of capacity?  
   Note: 问题询问除了Merthyr Town之外哪个队伍拥有最高的容量，没有明确依赖文档中的具体内容，但需要特定知识或数据来回答，因此问题本身独立成立，不依赖原始文档。
36. `type=none` `split=train`  
   Query: how many times did the team come in 9th place?  
   Note: 问题询问的是团队获得第9名次数，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
37. `type=none` `split=train`  
   Query: which party came in after the liberal and country league with the highest number of votes?  
   Note: 问题询问的是特定历史事件中的政党及其得票情况，不依赖于任何特定的文档或上下文信息。问题本身独立成立，不依赖原始文档。
38. `type=none` `split=train`  
   Query: how many municipalities have above 15% korean-american percentage of overall population?  
   Note: 问题询问的是关于特定人口比例的统计信息，不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
39. `type=none` `split=train`  
   Query: what city has the most barangays?  
   Note: 问题询问的是关于不同城市中barangays数量的比较，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
40. `type=none` `split=validation`  
   Query: how many weeks did season 15 of comedy central presents span?  
   Note: 问题询问特定季度的持续时间，不涉及任何特定文档或上下文，因此可以独立成立。
41. `type=none` `split=train`  
   Query: what is the total number of losses for the wisconsin badgers women's ice hockey team?  
   Note: 问题明确询问威斯康星大学女子冰球队的损失总数，不涉及任何特定文档或上下文，因此可以独立成立。
42. `type=none` `split=train`  
   Query: how many episodes of sailor moon did not have an english air date?  
   Note: 问题询问的是《美少女战士》中未在英语地区播出日期的集数，不依赖于特定文档或上下文信息，因此可以独立成立。
43. `type=none` `split=train`  
   Query: did willemsen or stelle finish with the most points in the 2001-2013 driving season?  
   Note: 问题明确指出了比较的两位选手和时间段，不依赖于任何特定文档或上下文信息，因此可以独立成立。
44. `type=none` `split=train`  
   Query: name two people whose height is at least 174 cm  
   Note: 问题要求列举特定身高条件下的两个人名，不依赖于任何特定文档或上下文信息，因此问题本身独立成立。
45. `type=none` `split=train`  
   Query: what year had the least net profit?  
   Note: 问题询问的是关于净利的年份，不涉及任何特定文档或上下文中的具体数据，因此即使没有原始文档，问题本身仍然成立。
46. `type=none` `split=train`  
   Query: which country has the largest number of total medals?  
   Note: 问题询问的是关于国家在某个赛事中获得的总奖牌数量，这是一个独立的问题，不依赖于任何特定的文档或上下文。
47. `type=none` `split=train`  
   Query: which is the last city for population in the year 2001?  
   Note: 问题询问的是特定年份的特定城市人口排名，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
48. `type=none` `split=train`  
   Query: what year were the most titles produced?  
   Note: 问题询问的是关于标题生产的年份，不涉及具体文档或上下文中的特定对象，因此可以独立成立。
49. `type=none` `split=train`  
   Query: which team had the highest number of losses?  
   Note: 问题询问的是具有最高损失数的团队，这是一个独立的问题，不依赖于任何特定的文档或上下文。
50. `type=none` `split=test`  
   Query: does sandy bay or blue hill have a larger population?  
   Note: 问题明确比较两个地点的人口大小，不依赖于特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
51. `type=none` `split=train`  
   Query: nigeria has the most gold medals, but who has the most medals overall?  
   Note: 问题不依赖于特定文档或上下文，而是询问一个普遍的事实，即哪个国家在所有比赛中获得的总奖牌数最多。
52. `type=none` `split=test`  
   Query: what is the average of gamestorm 10-15 attendance?  
   Note: The query references a specific event (gamestorm) and a range of time (10-15), which are context-independent. The query does not depend on any document-local references and can be understood without additional context.
53. `type=none` `split=train`  
   Query: other than the 1950s how many greek league finishes were there?  
   Note: 问题询问的是除了1950年代之外希腊联赛的完成次数，不依赖于特定文档或上下文信息，因此可以独立成立。
54. `type=none` `split=train`  
   Query: which country has the highest per capita (usd) for 2017?  
   Note: 问题明确询问2017年人均（美元）最高的国家，不依赖于特定文档或上下文信息，因此可以独立成立。
55. `type=none` `split=train`  
   Query: in 1931, which two ethnic groups were represented by at least 100,000 people within the population of the serbian banat?  
   Note: 问题明确指出了时间（1931年）、地点（塞尔维亚巴纳特）以及需要查询的群体数量（至少10万人），不依赖于特定文档或上下文信息。
56. `type=none` `split=validation`  
   Query: as of 2013, what is the total number of floor exercise gold medals won by american women at the world championships?  
   Note: 问题明确询问了特定年份、项目、国家和赛事的奖牌总数，不依赖于任何特定文档或上下文信息，因此可以独立成立。
57. `type=none` `split=train`  
   Query: what was the total number of medals received by the nations ranked #11?  
   Note: 问题明确询问特定排名国家的奖牌总数，不涉及任何特定文档或上下文信息，因此可以独立成立。
58. `type=none` `split=test`  
   Query: which had the largest average match attendance?  
   Note: 问题询问的是平均比赛观众人数最多的实体，没有具体的上下文依赖，不涉及文档、表格或编号等局部指代，因此问题独立成立。
59. `type=none` `split=test`  
   Query: how many robots are from before the year 1 ad?  
   Note: 问题询问的是在公元1年之前制造的机器人数量，这是一个独立于任何特定文档的问题，不依赖于任何上下文或局部指代。
60. `type=none` `split=train`  
   Query: how many people total are there in aberdeen and alameda combined?  
   Note: 问题明确询问两个特定地区的人口总和，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
61. `type=none` `split=test`  
   Query: how many years ago was the new york americans founded?  
   Note: 问题询问的是纽约美国人成立的时间，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。问题本身独立成立，不依赖原始文档。
62. `type=none` `split=train`  
   Query: what is the combined population of makeleketla and theunissen?  
   Note: 问题明确询问两个地点的合并人口，不涉及文档中的局部指代，因此即使没有原始文档，问题本身仍然成立。
63. `type=none` `split=validation`  
   Query: which total is higher, the europa league total or the league total?  
   Note: The query compares two specific totals, Europa League total and league total, which are general terms and do not depend on any specific document or context. The question makes sense independently of any given document.
64. `type=none` `split=train`  
   Query: how many wins did texas tech have in the regular season of 1993?  
   Note: 问题明确询问1993年德克萨斯理工大学在常规赛中的胜利次数，不依赖于特定文档或上下文信息，因此可以独立成立。
65. `type=none` `split=train`  
   Query: comparing 1971 and 1972, which year has the most won matches by osborne?  
   Note: The query specifies two distinct years and a person's name, Osborne, to compare the number of won matches. The question is context-independent as it does not rely on any specific document, table, or figure for its meaning.
66. `type=none` `split=validation`  
   Query: what year had the highest total number?  
   Note: 问题询问的是最高总数的年份，这是一个独立的问题，不依赖于任何特定的文档或上下文。
67. `type=none` `split=train`  
   Query: which has a larger aymara population, tortora or pocona municipalities?  
   Note: 问题明确比较了两个地区（Tortora and Pocona municipalities）的Aymara人口，不依赖于特定文档或上下文信息，因此可以独立成立。
68. `type=none` `split=test`  
   Query: tell me the total number of medals won by the soviet union and the us.  
   Note: The query specifies two distinct entities, the Soviet Union and the US, and asks for a total count of medals won by them. The question is context-independent as it does not rely on any specific document, table, or figure.
69. `type=none` `split=train`  
   Query: what was the number of games played against the buccaneers this season?  
   Note: 问题中的“the Buccaneers”和“this season”是具体的实体和时间，不依赖于特定文档，因此即使没有原始文档，问题本身仍然成立。
70. `type=none` `split=train`  
   Query: what is the most populated city in camarines sur?  
   Note: 问题询问特定地区的最人口城市，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
71. `type=none` `split=train`  
   Query: how many people have served as the bishop of iceland since 1801?  
   Note: 问题询问的是自1801年以来担任冰岛主教的人数，这是一个历史性问题，不依赖于任何特定文档或上下文。
72. `type=none` `split=validation`  
   Query: which language did the most people in the imperial census of 1897 speak in the p&#322;ock governorate?  
   Note: 问题中的时间（1897年）和地点（płock governorate）提供了足够的信息，使得问题独立于任何特定文档。虽然需要历史知识来回答，但问题本身不依赖于特定文档的上下文。
73. `type=none` `split=train`  
   Query: how many more points did jan hendrickx have than marco happich during the 2007 season?  
   Note: 问题明确比较了两位运动员在特定赛季的得分差异，不依赖于任何特定文档或上下文信息，因此可以独立成立。
74. `type=none` `split=test`  
   Query: what was the total number of goals scored in the game between haiti and south korea on september 6, 2013?  
   Note: 问题明确指出了比赛日期和参赛队伍，不依赖于特定文档或上下文信息，因此可以独立成立。
75. `type=none` `split=validation`  
   Query: what is the number of total bronze medals that germany has won?  
   Note: 问题明确询问德国获得的总数奖牌数量，不涉及任何特定文档或上下文，因此可以独立成立。
76. `type=none` `split=test`  
   Query: what is the combined score of year end rankings before 2009?  
   Note: 问题询问的是特定年份之前年终排名的合并得分，不涉及任何特定文档或上下文中的局部指代，因此问题本身独立成立。
77. `type=none` `split=validation`  
   Query: how many times was a mitsubishi lancer the winning car before the year 2004?  
   Note: 问题询问的是三菱 lancer 在 2004 年之前获得胜利的次数，这是一个具体的历史事件，不依赖于任何特定的文档或上下文。
78. `type=none` `split=validation`  
   Query: how many luxembourg cities had a date of law of feb 24, 1843?  
   Note: 问题明确询问特定日期的法律在卢森堡城市的数量，不涉及任何特定文档或上下文，因此可以独立成立。
79. `type=none` `split=train`  
   Query: how many points did the top team finish ahead of the bottom team?  
   Note: 问题询问的是两个团队之间的分数差距，这是一个独立于具体文档的问题，不依赖于文档中的具体数据或团队名称。
80. `type=none` `split=train`  
   Query: which year had the most matches, 1998 or 2002?  
   Note: 问题明确比较了两个年份的赛事数量，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
81. `type=none` `split=test`  
   Query: what other country, besides united states, is listed as having more than 2 wins for a single golfer?  
   Note: 问题询问除了美国之外，还有哪个国家在单名高尔夫球手上获得超过2次胜利，问题本身不依赖于特定文档，可以独立成立。
82. `type=none` `split=validation`  
   Query: how many nations won no silver medals at all?  
   Note: 问题询问的是没有获得任何银牌的国家数量，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
83. `type=none` `split=train`  
   Query: what year had the most candidates elected?  
   Note: 问题询问的是历史上哪一年选举的候选人最多，这是一个独立于具体文档的问题，不依赖于任何特定的上下文或文档内容。
84. `type=none` `split=validation`  
   Query: how many total forwards are on the team?  
   Note: 问题询问的是团队的总前场数，这是一个可以通过问题本身理解的问题，不依赖于任何特定的文档或上下文。
85. `type=none` `split=train`  
   Query: how many finalist were in season af3?  
   Note: 问题询问特定赛季的决赛选手数量，没有依赖具体的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
86. `type=none` `split=validation`  
   Query: which county has a higher population, alamance or alexander?  
   Note: The query is comparing two specific counties and asking for a population comparison, which does not depend on any specific document or local references. The question is context-independent as it can be understood without any additional i...
87. `type=none` `split=validation`  
   Query: which rural settlement has the most males in their population?  
   Note: 问题询问的是具有最多男性的农村定居点，不依赖于特定文档或上下文中的具体信息。这是一个独立成立的问题，不需要依赖原始文档中的局部指代。
88. `type=none` `split=train`  
   Query: how many times did scheider appear in the golden gloves event?  
   Note: 问题中的Scheider和Golden Gloves Event是具体明确的实体，不依赖于任何特定的文档或上下文。即使没有原始文档，这个问题仍然具有独立的意义。
89. `type=none` `split=test`  
   Query: how many locations show a date listed in the month of march?  
   Note: 问题询问的是在特定月份（三月）有日期记录的地点数量，不依赖于任何特定的文档或上下文信息，因此可以独立成立。
90. `type=none` `split=validation`  
   Query: what is the total number of laps performed by rider imre toth?  
   Note: 问题明确询问特定骑手Imre Toth完成的总圈数，不涉及任何特定文档或上下文信息，因此可以独立成立。
91. `type=none` `split=train`  
   Query: if the number of parishes were equal in each country, how many parishes would each country have?  
   Note: 问题明确提出了一个假设情景，即所有国家的教区数量相等，并询问每个国家会有多少教区。该问题不依赖于任何特定的文档或上下文，因此可以独立成立。
92. `type=none` `split=validation`  
   Query: how many times did brazil play west germany during the 1982 season?  
   Note: 问题明确询问巴西和西德在1982赛季的比赛次数，不涉及文档、表格或特定上下文，因此问题独立成立。
93. `type=none` `split=test`  
   Query: how many venues bear the name of its city?  
   Note: 问题询问的是城市名称与场馆名称之间的关系，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
94. `type=none` `split=validation`  
   Query: which country had the most roller coasters over 80 feet in height in 2008?  
   Note: 问题明确询问2008年哪个国家拥有超过80英尺高的最多过山车，不依赖于特定文档或上下文信息，因此可以独立成立。
95. `type=none` `split=validation`  
   Query: south korea has how many more medals that north korea?  
   Note: 问题涉及两个国家在某个事件中的奖牌数量比较，不依赖于特定文档或上下文信息，因此可以独立成立。
96. `type=none` `split=validation`  
   Query: how many times did internacional de madrid cf end the season at the top of their division?  
   Note: 问题明确询问国际马德里CF在联赛中结束赛季的次数，不依赖于特定文档或上下文信息，因此可以独立成立。
97. `type=none` `split=test`  
   Query: which team earned first place in "budweiser grand prix of cleveland"?  
   Note: 问题中的“budweiser grand prix of cleveland”是一个具体的赛事名称，不依赖于任何特定文档或上下文。问题询问的是该赛事的第一名，这是一个独立成立的问题，不依赖原始文档。
98. `type=none` `split=test`  
   Query: if you wanted to listen to country music how many choices to you have?  
   Note: 问题询问的是关于听乡村音乐的选择数量，这是一个独立的问题，不依赖于任何特定的文档或上下文。
99. `type=none` `split=train`  
   Query: name a city not listed in the top 10?  
   Note: 问题要求列举一个不在特定列表中的城市，但未明确指出该列表的来源。因此，问题本身不依赖于特定文档，但需要外部知识或上下文来确定‘top 10’的来源。
100. `type=none` `split=train`  
   Query: what is the only game that had an attendance over 80,000?  
   Note: 问题要求找出特定条件的唯一游戏，虽然需要具体数据支持，但问题本身不依赖于特定文档或上下文，因此可以独立成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=undefined_entity` `split=n/a`  
   Query: what is the total number of team ?  
   Note: 问题中的“team”指代不明，没有具体说明是哪个团队，因此无法判断其是否独立于上下文。
2. `type=table_column_reference` `split=n/a`  
   Query: which team has the most under the agg. column, fabril or celta?  
   Note: The query is context-dependent as it refers to 'the agg. column' which is specific to the document in question. Without the document, it is unclear what 'agg. column' refers to, and the comparison between 'fabril' and 'celta' is not mean...
3. `type=chart_reference` `split=n/a`  
   Query: what is the score of the last game on this chart?  
   Note: 问题中的“this chart”指代当前文档中的一个图表，脱离文档后无法确定所指对象，因此问题本身不独立成立。
4. `type=implicit_subject` `split=n/a`  
   Query: what is the number of attendance for millwall  
   Note: The query is specific and refers to a particular entity (Millwall), but it lacks context about the time period or event for which the attendance number is requested. Without this context, the query is not fully independent of the origina...
5. `type=deictic_reference` `split=n/a`  
   Query: in what year did they score the least amount of goals?  
   Note: 问题中的“they”没有独立指代对象，必须依赖前文或原始材料才能理解，因此脱离文档后问题本身不成立。
6. `type=deictic_reference` `split=n/a`  
   Query: in what season did they finish in first place?  
   Note: 问题中的“they”指代不明，没有提供足够的信息来确定是哪个团队或组织，因此需要依赖上下文才能理解。
7. `type=event_sequence` `split=n/a`  
   Query: how many games did michigan play before their first game that ended in a tie?  
   Note: The query is dependent on the specific sequence of Michigan's games and the definition of 'first game that ended in a tie', which requires knowledge of the team's game history. Without this context, the query cannot be answered independe...
8. `type=numeric_reference` `split=n/a`  
   Query: in the 197172 national hurling league, who is the only single player ranked in the top 10 from laois?  
   Note: 问题中包含具体的年份和地区，以及排名信息，这些问题都是具体且明确的，但问题中的“197172 national hurling league”和“from laois”可能需要依赖特定的文档或上下文来确认具体信息，因此问题可能不完全独立成立。
9. `type=geographical_reference` `split=n/a`  
   Query: how many were scrapped at immingham rft before the year 2002?  
   Note: 问题中的‘immingham rft’是一个特定地点的缩写，没有提供足够的信息来确定其全称或上下文，因此无法判断问题是否独立成立。
10. `type=undefined_reference` `split=n/a`  
   Query: what year what his busiest year with the most roles?  
   Note: 问题中的‘what’和‘his’指代不明确，缺乏具体上下文，无法判断所指人物，因此问题本身不成立。
11. `type=none` `split=n/a`  
   Query: which team had the same amount of total points as c.d. altetico balboa?  
   Note: 问题要求比较特定团队与C.D. Altetico Balboa的总积分，但未提供任何上下文信息，因此无法独立判断哪个团队与C.D. Altetico Balboa积分相同。
12. `type=score_and_team_reference` `split=n/a`  
   Query: what is the away team with the lowest score?  
   Note: 问题依赖于比赛结果和得分，没有提供具体的比赛或得分上下文，因此无法独立判断哪个是得分最低的客场球队。

</details>

## chartqa

- 源数据集名：`chartqa_qa_query_routing_v1`
- 边界说明：用于 query routing 的 chart reasoning 子集；当前 spec 直接消费 export 阶段生成的 visual-proxy records，使 filtering 与 boundary experiment 使用同一份 chart 代理视图
- 最终通过：`844`
- 未通过 judgments：`1025`
- 聚类数：`1000`
- `selected/cluster = 0.844`
- 失败类型 Top-5：`deictic_reference:297, chart_reference:71, graph_reference:63, implicit_subject:55, chart_element_reference:43`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: What's the total percentage of market share for revlon for 2004 and 2008?  
   Note: 问题明确要求提供特定年份的市场份额百分比，虽然需要具体数据支持，但问题本身不依赖于特定文档的上下文，因此可以独立成立。
2. `type=none` `split=test`  
   Query: what year has the lowest percentage?  
   Note: 问题询问的是最低百分比出现的年份，这是一个独立的问题，不依赖于任何特定的文档或上下文。
3. `type=none` `split=train`  
   Query: What was the net sales of Tiffany and Co. in 2019?  
   Note: 问题明确询问特定公司Tiffany and Co.在2019年的净销售额，不涉及文档、表格或编号等局部指代，因此问题独立成立。
4. `type=none` `split=train`  
   Query: What is the sum of 2017 and 2018?  
   Note: 问题中的数字和时间明确，不依赖任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
5. `type=none` `split=train`  
   Query: What was the number of people who had jobs or were seeking employment in 2020?  
   Note: 问题询问的是2020年就业或求职人数，这是一个具体的时间点，不依赖于特定文档或上下文，因此问题本身独立成立。
6. `type=none` `split=val`  
   Query: What is the average of 2017, 2018, 2019?  
   Note: 问题明确要求计算特定年份的平均值，不涉及任何特定文档或上下文，因此可以独立成立。
7. `type=none` `split=train`  
   Query: What percentage of U.S. households reported having some internet subscription as of 2019?  
   Note: 问题明确询问2019年美国有多少比例的家庭报告有互联网订阅，不依赖于特定文档或上下文信息，因此可以独立成立。
8. `type=none` `split=train`  
   Query: What was the average household size in the UK in 2020?  
   Note: 问题明确询问2020年英国的平均家庭规模，不涉及任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
9. `type=none` `split=train`  
   Query: What is the difference between the highest age and lowest age groups?  
   Note: 问题明确要求比较最高年龄组和最低年龄组的差异，不涉及特定文档或上下文中的具体数据，因此可以独立成立。
10. `type=none` `split=train`  
   Query: What was the total assets of Citigroup in 2019?  
   Note: 问题明确询问特定公司的特定年份的总资产，不涉及文档、表格或编号等局部指代，因此即使没有原始文档，问题本身仍然成立。
11. `type=none` `split=train`  
   Query: What was the total loan value in 2020?  
   Note: 问题询问的是2020年的总贷款价值，这是一个具体的时间点，问题本身不依赖于任何特定的文档或上下文，因此可以独立成立。
12. `type=none` `split=train`  
   Query: How many people were employed in the Netherlands in 2019?  
   Note: 问题明确询问2019年荷兰的就业人数，不涉及任何特定文档或上下文，因此可以独立成立。
13. `type=none` `split=train`  
   Query: Which the most popular digital brand over the years?  
   Note: 问题中的‘the most popular’需要依赖历史数据或流行趋势的上下文来回答，但问题本身不依赖于特定的文档、表格或编号，因此可以独立成立。
14. `type=none` `split=train`  
   Query: Is the sum of smallest two bar is greater then the value of largest bar?  
   Note: The query is context-independent as it does not refer to any specific document, table, or figure. It is a mathematical query that can be understood without any additional context.
15. `type=none` `split=train`  
   Query: What was the average ticket price for Washington Nationals games in 2019?  
   Note: 问题中的时间（2019年）和地点（Washington Nationals games）明确，不依赖特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
16. `type=none` `split=train`  
   Query: What was the value of U.S.-owned assets abroad by the end of 2020?  
   Note: 问题明确询问特定年份美国海外资产的价值，不涉及任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
17. `type=none` `split=train`  
   Query: What percentage of Italians trust political parties and parliament?  
   Note: 问题明确询问意大利人信任政治党和议会的百分比，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
18. `type=none` `split=train`  
   Query: When did the number of divorces increase again?  
   Note: 问题询问的是离婚数量再次增加的时间点，这是一个具体的时间问题，不依赖于任何特定的文档或上下文。
19. `type=none` `split=train`  
   Query: How many people lived in the Netherlands in 2020?  
   Note: 问题明确询问特定国家在特定年份的人口数量，不涉及任何文档或上下文特定的指代，因此可以独立成立。
20. `type=none` `split=train`  
   Query: What was the Italian region with the highest number of prisoners as of February 2021?  
   Note: 问题明确询问特定时间点（2021年2月）的意大利地区囚犯数量，不涉及任何特定文档或上下文，因此可以独立成立。
21. `type=none` `split=train`  
   Query: What was the retail sales value of yogurt and sour milk products in 2013?  
   Note: 问题明确询问2013年酸奶和酸牛奶产品的零售销售额，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
22. `type=none` `split=train`  
   Query: What's the ratio of second and third smallest segment?  
   Note: The query refers to a general concept of segment ratios, which does not depend on any specific document or context. It is a standalone question that can be understood without any additional information.
23. `type=none` `split=train`  
   Query: What is average of all the four bars ?  
   Note: The query refers to 'all the four bars', which is a clear and specific request. It does not depend on any document-local references or context-bound terms. The query is independent of any specific document and can be understood without a...
24. `type=none` `split=train`  
   Query: When did the total number of goods reach the peak?  
   Note: 问题中的“total number of goods”和“peak”是明确的概念，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
25. `type=none` `split=val`  
   Query: What is the difference in company sales and revenue streams between 2013 and 2020 in US dollars?  
   Note: 问题询问的是特定时间段内公司的销售和收入流量的差异，并要求以美元为单位，这些问题都是具体和明确的，不依赖于特定的文档或上下文。
26. `type=none` `split=train`  
   Query: What was the value of U.S. product shipments of frozen vegetables in 2016?  
   Note: 问题明确询问2016年美国冷冻蔬菜的出货价值，不涉及任何特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
27. `type=none` `split=train`  
   Query: How many age groups are shown in the bar graph?  
   Note: 问题明确要求统计条形图中展示的年龄组数量，不依赖于具体的文档内容或局部指代，因此即使没有原始文档，问题本身仍然成立。
28. `type=none` `split=train`  
   Query: What was the average number of items dispensed per month per pharmacy in 2018/19?  
   Note: 问题询问的是2018/19年度每家药店每月平均发放的项目数量，这是一个具体的时间段和统计指标，不依赖于特定文档或上下文。
29. `type=none` `split=train`  
   Query: What was the percentage of 11-15 year olds participating in dance activities in 2019/20?  
   Note: 问题中的时间（2019/20）和年龄段（11-15 year olds）明确，但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
30. `type=none` `split=train`  
   Query: What was the gross value added of the music, performing and visual arts industry in the UK in 2018?  
   Note: 问题明确询问2018年英国音乐、表演和视觉艺术行业的总增加值，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
31. `type=none` `split=test`  
   Query: What is the difference in value between Yes and No?  
   Note: The query is about the difference in value between two binary options, 'Yes' and 'No'. It does not depend on any specific document, table, or figure, and the question makes sense on its own.
32. `type=none` `split=train`  
   Query: Which country had the highest number of retail outlets in 2020?  
   Note: 问题明确询问2020年零售店铺数量最多的国家，不依赖于特定文档或上下文信息，因此可以独立成立。
33. `type=none` `split=val`  
   Query: What is the value of dark blue bar in 2015?  
   Note: 问题中提到的时间（2015年）和图表元素（dark blue bar）是具体且独立的，不依赖于特定文档或上下文。
34. `type=none` `split=test`  
   Query: How many colors are represented in the bar?  
   Note: 问题询问条形图中代表的颜色数量，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
35. `type=none` `split=train`  
   Query: How many people committed suicide in 2009?  
   Note: 问题询问的是特定年份的自杀人数，这是一个具体且明确的时间点，不依赖于任何特定的文档或上下文。
36. `type=none` `split=train`  
   Query: How many people were aged between 15 and 64 in 2020?  
   Note: 问题询问的是特定年龄段的全球或特定地区的人口数量，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
37. `type=none` `split=train`  
   Query: What was the number of hospital beds in the UK in 2018?  
   Note: 问题明确询问2018年英国医院床位数，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
38. `type=none` `split=train`  
   Query: What percentage of the GDP did B2C e-commerce account for in 2013?  
   Note: 问题明确询问2013年B2C电子商务占GDP的百分比，不涉及任何特定文档或上下文，因此可以独立成立。
39. `type=none` `split=test`  
   Query: What color bar has the most appearances?  
   Note: 问题询问的是颜色和条形图出现的次数，不涉及特定文档或上下文，因此可以独立成立。
40. `type=none` `split=train`  
   Query: when is the gap between two lines largest?  
   Note: 问题询问的是两个线条之间差距最大的时间点，这是一个独立于具体文档的物理或数学问题，不依赖于任何特定的上下文或文档内容。
41. `type=none` `split=train`  
   Query: What does blue color in the pie chart denote?  
   Note: 问题直接询问饼图中的蓝色代表的含义，没有提及具体的文档或图表编号，因此可以独立于上下文理解。
42. `type=none` `split=train`  
   Query: What's the percentage of Americans that think their govt does a good job?  
   Note: 问题询问的是美国人对政府工作满意度的一个普遍现象，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
43. `type=none` `split=train`  
   Query: What is the average of highest and lowest number in the chart ?  
   Note: 问题要求计算图表中最高和最低数值的平均值，不依赖于图表的具体内容或编号，因此即使没有原始图表，问题本身仍然成立。
44. `type=none` `split=test`  
   Query: What's the percentage of all adults who say the coronavirus outbreak is a major threat to personal financial situation?  
   Note: 问题明确询问关于成年人对新冠疫情对个人财务状况威胁看法的比例，不依赖于特定文档或上下文信息，因此可以独立成立。
45. `type=none` `split=test`  
   Query: What percentage of all oil spills were caused by fire and explosions aboard tankers?  
   Note: 问题询问的是油轮火灾和爆炸造成的所有溢油的比例，这是一个可以独立于具体文档回答的问题，因为它不依赖于特定的文档内容或上下文。
46. `type=none` `split=test`  
   Query: What was the number of unemployed men in May 2020?  
   Note: 问题中的时间（May 2020）和统计对象（unemployed men）明确，不依赖特定文档或上下文，但需要外部数据源来回答，因此问题本身独立成立。
47. `type=none` `split=train`  
   Query: What is the sum of Colombia and Bulgaria average monthly precipitation?  
   Note: 问题中的国家名称明确，不依赖当前文档、表格或文档编号；即使不给原始材料，这仍然是一个客观成立的问题。
48. `type=none` `split=train`  
   Query: Which year recorded the highest number of medical graduates in Portugal?  
   Note: 问题询问的是葡萄牙医疗毕业生数量最高的年份，这是一个具体的时间点，不依赖于任何特定的文档或上下文信息，因此可以独立成立。
49. `type=none` `split=test`  
   Query: How many colors are used in the graph?  
   Note: 问题直接询问图表中使用的颜色数量，不涉及图表的具体内容或上下文，因此即使没有原始图表，问题本身仍然成立。
50. `type=none` `split=train`  
   Query: How many countries are their in the bar graph?  
   Note: 问题中的‘the bar graph’指代图表，但未指定具体文档中的图表，因此问题本身独立成立，不依赖原始文档。
51. `type=none` `split=test`  
   Query: What is the difference between Bridgestone and continental revenue ?  
   Note: 问题明确比较了两个实体（Bridgestone 和 Continental）的营收差异，不依赖于特定文档或上下文信息，因此可以独立成立。
52. `type=none` `split=test`  
   Query: What percentage of Finland's GDP did education expenditure account for in 2019?  
   Note: 问题明确询问了芬兰2019年教育支出占GDP的百分比，不涉及任何特定文档或上下文，因此可以独立成立。
53. `type=none` `split=train`  
   Query: What accounted for 31 percent of global cellular IoT connections in the first half of 2018?  
   Note: 问题询问的是2018年上半年全球蜂窝物联网连接中31%的部分由什么构成，这个问题不依赖于任何特定的文档或上下文，因此可以独立成立。
54. `type=none` `split=test`  
   Query: What was the number of internet users in 2013?  
   Note: 问题询问的是一个具体的历史数据，该数据是客观存在的，不依赖于任何特定的文档或上下文。
55. `type=none` `split=train`  
   Query: What was the average price of Brent crude oil in dollars per barrel in 2021?  
   Note: 问题明确询问2021年布伦特原油的平均价格，不涉及任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
56. `type=none` `split=train`  
   Query: What is the difference of smallest two bars?  
   Note: The query refers to 'smallest two bars', which is a general concept and does not depend on any specific document or context. The query makes sense independently of any given document.
57. `type=none` `split=test`  
   Query: What is the difference between the highest and lowest poverty rates in California between 2000 and 2019?  
   Note: 问题明确询问了特定时间段内加利福尼亚州贫困率的差异，不依赖于任何特定文档或上下文信息，因此可以独立成立。
58. `type=none` `split=train`  
   Query: Which country registered the largest number of Venezuelans with recognized refugee status?  
   Note: 问题明确询问哪个国家注册了最多获得难民身份的委内瑞拉人，不依赖于特定文档或上下文信息，因此可以独立成立。
59. `type=none` `split=test`  
   Query: What is the percentage share of online sales of jewelry, watches, and accessories retail sector in Germany in 2018?  
   Note: 问题明确询问了特定年份和国家的特定零售部门的在线销售百分比，不依赖于任何特定文档或上下文信息，因此可以独立成立。
60. `type=none` `split=test`  
   Query: In what year did the number of reports for cannabis-related crimes peak?  
   Note: 问题询问的是关于大麻相关犯罪报告数量的峰值年份，这是一个具体的时间点，不依赖于任何特定的文档或上下文信息，因此可以独立成立。
61. `type=none` `split=train`  
   Query: What was the highest ranked show in the UK in the first quarter of 2021?  
   Note: 问题询问的是2021年第一季度英国最高排名的节目，不依赖于任何特定的文档或上下文信息，因此即使没有原始材料，问题本身仍然成立。
62. `type=none` `split=train`  
   Query: What was the number of Facebook users in South Africa in 2020?  
   Note: 问题询问的是特定地区和特定时间点的Facebook用户数量，这是一个具体且明确的问题，不依赖于任何特定的文档或上下文。
63. `type=none` `split=train`  
   Query: What is the value of male in 0-14 category?  
   Note: 问题中的“male”和“0-14 category”都是明确的分类，不依赖于特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
64. `type=none` `split=train`  
   Query: What was the most popular mobile messenger app in the U.S. as of September 2019?  
   Note: 问题询问的是2019年9月美国最受欢迎的移动即时通讯应用，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
65. `type=none` `split=train`  
   Query: What percentage of Colombia's GDP did government expenditure amount to in 2019?  
   Note: 问题明确询问2019年哥伦比亚政府支出占GDP的百分比，不涉及任何特定文档或上下文，因此可以独立成立。
66. `type=none` `split=train`  
   Query: What is the difference between the highest and the lowest gray bar?  
   Note: 问题明确指出了比较的对象（最高和最低灰条），但没有提供具体的上下文或文档信息，因此可以认为问题独立于具体文档。
67. `type=none` `split=train`  
   Query: What was the estimated percentage of Australians using a smartphone by 2025?  
   Note: 问题中的时间（2025年）和主体（澳大利亚人使用智能手机的比例）明确，不依赖特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
68. `type=none` `split=train`  
   Query: How many people visited the National Museum of Korea in 2014?  
   Note: 问题询问的是具体年份和特定地点的游客数量，不涉及任何特定文档或上下文，因此可以独立成立。
69. `type=none` `split=test`  
   Query: What was the total amount of investments in sea port infrastructure in 2010?  
   Note: 问题询问的是2010年海港基础设施的总投资额，这是一个具体的时间点和投资领域，不依赖于特定文档或上下文。
70. `type=none` `split=train`  
   Query: When did Denmark's number of households peak?  
   Note: 问题明确询问丹麦家庭数量达到峰值的时间，不涉及任何特定文档或上下文，因此可以独立成立。
71. `type=none` `split=train`  
   Query: Take sum of light and dark blue segment, multiply it by 2, is the result greater than largest segment?  
   Note: The query is context-independent as it does not refer to any specific document, table, or figure. It is a mathematical query that can be evaluated without any external context.
72. `type=none` `split=train`  
   Query: What is the value of Twitter.com?  
   Note: 问题询问的是Twitter.com的市值，这是一个具体的实体，其价值可以通过公开市场信息获得，不依赖于任何特定文档或上下文。
73. `type=none` `split=train`  
   Query: What is the percentage of people who say four months?  
   Note: 问题中的‘four months’可能指代不同的上下文，如时间、地点等，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
74. `type=none` `split=train`  
   Query: What is the second most popular instant messaging service in the UK?  
   Note: 问题明确询问了英国第二受欢迎的即时通讯服务，不涉及任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
75. `type=none` `split=train`  
   Query: What percentage of the facial skin care market did anti-ageing products account for in 2013?  
   Note: 问题询问的是2013年抗衰老产品在面部护肤市场中所占的百分比，这个问题不依赖于任何特定的文档或上下文，是一个独立成立的问题。
76. `type=none` `split=train`  
   Query: How many people lived in the sparsely populated highlands of Tibet in 2020?  
   Note: 问题明确询问2020年西藏高原的人口数量，不涉及任何特定文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
77. `type=none` `split=train`  
   Query: What is the difference between the two colors?  
   Note: 问题中的颜色没有具体指代，因此无法判断具体是哪两种颜色，但问题本身不依赖特定文档或上下文，可以独立成立。
78. `type=none` `split=train`  
   Query: What's the percentage of people thinking Greece is a better place to live?  
   Note: 问题涉及的是对希腊生活环境的普遍看法，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
79. `type=none` `split=train`  
   Query: Which year showed the smallest difference in opinion between the two groups?  
   Note: 问题询问的是两组意见差异最小的年份，不依赖于特定文档中的具体数据，因此即使没有原始文档，问题本身仍然成立。
80. `type=none` `split=train`  
   Query: How many people died in the Virginia Tech school shooting?  
   Note: 问题明确询问特定事件中的死亡人数，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
81. `type=none` `split=train`  
   Query: What percentage of guys play game weekly in person in the same room?  
   Note: 问题中的“guys”和“weekly in person in the same room”提供了足够的信息，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
82. `type=none` `split=train`  
   Query: What was the gross value added of the TV programming and broadcasting sector in 2015?  
   Note: 问题询问的是2015年电视节目制作和广播行业的总增加值，这是一个具体的时间段和行业，不依赖于特定文档或上下文。
83. `type=none` `split=train`  
   Query: What was the percentage of households reporting dog ownership in the UK in 2020/21?  
   Note: 问题明确询问特定年份和地区的宠物拥有率，不涉及文档、表格或特定上下文，因此可以独立成立。
84. `type=none` `split=train`  
   Query: What country had the second highest percentage of foreign prisoners?  
   Note: 问题明确询问关于外国囚犯比例第二高的国家，不涉及任何特定文档或上下文，因此可以独立成立。
85. `type=none` `split=train`  
   Query: What is the difference between the people who are very serious to others?  
   Note: 问题中的实体和关系明确，不依赖于特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
86. `type=none` `split=train`  
   Query: What was the value of the total claims of general insurance companies as of the fourth quarter of 2018?  
   Note: 问题询问的是特定时间点（2018年第四季度）的特定数据（一般保险公司的总索赔额），不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
87. `type=none` `split=train`  
   Query: What was the value of Pakistan's tea imports in US dollars in 2020?  
   Note: 问题明确询问特定国家在特定年份的茶叶进口价值，不涉及任何特定文档或上下文，因此可以独立成立。
88. `type=none` `split=train`  
   Query: Is the color of Favorable bars orange?  
   Note: 问题中的‘Favorable bars’可能指代某个特定文档中的图表或元素，但问题本身不依赖于文档的具体内容，只是询问颜色，因此可以独立成立。
89. `type=none` `split=val`  
   Query: What is the colour of Overall score in bar chart?  
   Note: 问题中明确提到了“Overall score”和“bar chart”，这两个术语在问题中已经足够明确，不需要依赖原始文档中的具体图表或数据。因此，即使没有原始文档，问题本身仍然成立。
90. `type=none` `split=train`  
   Query: What percentage of Hispanic households were two-person households in 2015?  
   Note: 问题明确询问2015年西班牙裔家庭的两人家庭比例，不涉及特定文档或上下文，因此可以独立成立。
91. `type=none` `split=train`  
   Query: What was the total revenue generated by BT in the fourth quarter of 2020/21?  
   Note: 问题明确询问特定公司（BT）在特定时间（2020/21第四季度）的总收入，不涉及文档、表格或编号等局部指代，因此问题本身独立成立。
92. `type=none` `split=train`  
   Query: What is the total percentage of people who favor legalizing marijuana?  
   Note: 问题询问的是关于大麻合法化的支持者百分比，这是一个普遍性的问题，不依赖于特定的文档或上下文。
93. `type=none` `split=test`  
   Query: In United states , what is the highest bar value?  
   Note: 问题中的“United states”和“highest bar value”都是明确的概念，不依赖于特定的文档或上下文。即使没有原始文档，这个问题仍然是有意义的。
94. `type=none` `split=train`  
   Query: What was the average number of gas grills used during the grilling season in 2011?  
   Note: 问题询问的是2011年烧烤季节的平均燃气烧烤架使用数量，这是一个具体的时间段和数量概念，不依赖于特定文档或上下文。
95. `type=none` `split=train`  
   Query: What percentage of the UK's capacity did the UK's maximum power demand represent in 2010?  
   Note: 问题明确询问2010年英国最大电力需求占英国总容量的百分比，不依赖于特定文档或上下文信息，因此可以独立成立。
96. `type=none` `split=train`  
   Query: What was the most popular food product that Russians stocked up on due to the coronavirus pandemic?  
   Note: 问题询问的是由于冠状病毒大流行而备受欢迎的食品产品，这是一个具体的历史事件和现象，不依赖于特定文档或上下文。
97. `type=none` `split=train`  
   Query: In what year did online sales make up 7.5 percent of sales of books, news and stationery?  
   Note: 问题明确询问特定年份的销售比例，不涉及任何特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
98. `type=none` `split=train`  
   Query: In what year did 88 percent of global mobile traffic originate from smart mobile devices?  
   Note: 问题明确询问全球移动流量中智能移动设备的比例达到88%的年份，不依赖于特定文档或上下文，因此可以独立成立。
99. `type=none` `split=train`  
   Query: What percentage of Norwegian production companies experienced a loss between 26 and 50 percent?  
   Note: 问题中的“Norwegian production companies”和“loss between 26 and 50 percent”是明确的概念，不依赖于特定文档或上下文。这是一个独立成立的问题，不需要依赖原始文档中的局部指代。
100. `type=none` `split=train`  
   Query: What was the most popular social networking service in South Korea as of December 2015?  
   Note: 问题询问的是特定时间点韩国最受欢迎的社交网络服务，不依赖于任何特定文档或上下文信息，因此即使没有原始材料，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=percentage_without_context` `split=n/a`  
   Query: Which company has a percentage of 16.4%?  
   Note: 问题中的百分比16.4%是具体的，但没有明确指出是哪个公司，因此需要依赖上下文来确定具体是哪个公司。
2. `type=chart_reference` `split=n/a`  
   Query: What is the highest value of the yellow bar?  
   Note: 问题依赖于文档中的具体图表和颜色描述，没有提供图表或颜色描述，问题本身无法成立。
3. `type=chart_reference` `split=n/a`  
   Query: Find the sum of the value between 50 to 60 in the chart.?  
   Note: The query explicitly depends on the chart, which is a local reference within the document. Without the chart, the question cannot be answered, indicating a clear context dependency.
4. `type=deictic_reference` `split=n/a`  
   Query: What is the diffrence between highest and lowest value of dark blue bar?  
   Note: 问题中的“dark blue bar”没有独立指代对象，必须依赖前文或原始材料才能理解，因此脱离文档后问题本身不成立。
5. `type=undefined_term` `split=n/a`  
   Query: What is the value of Middle bar?  
   Note: 问题中的'Middle bar'没有独立指代对象，必须依赖前文或原始材料才能理解，因此脱离文档后问题本身不成立。
6. `type=undefined_entity` `split=n/a`  
   Query: What's the value of the rightmost and the topmost bar?  
   Note: The query is specific about the position of the bars, but it lacks context about the bars' origin or the document they are from. Without additional information, it's unclear which bars are being referred to, making the query context-depe...
7. `type=graph_reference` `split=n/a`  
   Query: What's the longest bar color of the first graph bar?  
   Note: 问题中提到“第一图”和“最长条形色”，但没有具体说明是哪篇文档或数据集的图，因此问题依赖于上下文中的具体图。
8. `type=chart_element_reference` `split=n/a`  
   Query: What's the percentage value of green bar in Total category?  
   Note: 问题中的“绿色条形图”和“总类别”需要依赖原始文档中的具体图表和分类才能确定，因此脱离文档后问题本身不成立。
9. `type=color_and_chart_reference` `split=n/a`  
   Query: What's the median of all dark blue bar values?  
   Note: 问题依赖于对原始文档中具体颜色和图表的描述，无法在没有文档的情况下独立理解。
10. `type=deictic_reference` `split=n/a`  
   Query: What does largest bar represents?  
   Note: 问题中的“largest bar”没有独立指代对象，必须依赖前文或原始材料才能理解，因此脱离文档后问题本身不成立。
11. `type=graph_reference` `split=n/a`  
   Query: What is the rightmost value of red graph?  
   Note: 问题中的“red graph”没有独立指代对象，必须依赖前文或原始材料才能理解，因此脱离文档后问题本身不成立。
12. `type=chart_element` `split=n/a`  
   Query: In which year the difference between light blue bar and gray bar is highest?  
   Note: 问题依赖于图表中的颜色条差异，没有提供具体的图表或文档信息，因此无法独立判断。

</details>

## docvqa

- 源数据集名：`docvqa_qa_query_routing_v1`
- 边界说明：用于 query routing 的 document-centric OCR / form field extraction 子集；允许短 query，只要 query 本身已经明显指向文档字段抽取即可
- 最终通过：`767`
- 未通过 judgments：`1631`
- 聚类数：`1000`
- `selected/cluster = 0.767`
- 失败类型 Top-5：`implicit_subject:259, document_reference:180, document_specific:89, deictic_reference:83, specific_entity:75`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=test`  
   Query: What is the date given?  
   Note: 问题询问的是“给定的日期”，没有具体的上下文或文档依赖，因此问题本身独立成立。
2. `type=document_reference` `split=train`  
   Query: what is the name mentioned in the given page ?  
   Note: 问题中的“the given page”指代了原始文档，但问题本身询问的是文档中提到的名称，这是一个独立成立的问题，不依赖于文档的具体内容，只是需要知道文档中具体提到了什么名称。
3. `type=none` `split=test`  
   Query: What is the tax amount?  
   Note: 问题询问的是税收金额，这是一个通用的概念，不依赖于特定的文档或上下文。因此，即使没有具体的文档，问题本身仍然成立。
4. `type=none` `split=train`  
   Query: what is the FAX no for USA/CANADA ?  
   Note: 问题询问的是美国/加拿大的传真号码，这是一个具体的、独立的问题，不依赖于任何特定的文档或上下文。
5. `type=document_reference` `split=train`  
   Query: What is the number on the document?  
   Note: 问题中的“document”指代当前讨论的文档，但未指明具体是哪一份文档，因此问题本身在脱离上下文的情况下无法确定具体指代，但问题本身仍然成立，不依赖文档的具体内容。
6. `type=none` `split=train`  
   Query: When was the annual meeting held?  
   Note: 问题询问的是年度会议的举办时间，这是一个具体的时间信息，不依赖于任何特定的文档或上下文。
7. `type=none` `split=train`  
   Query: What is the total amount paid?  
   Note: 问题询问的是总支付金额，这是一个可以独立成立的问题，不依赖于任何特定的文档或上下文。
8. `type=none` `split=train`  
   Query: what is the total income ?  
   Note: 问题询问的是总收入，这是一个通用的经济指标，不依赖于特定的文档或上下文。因此，即使没有具体的文档，问题本身仍然成立。
9. `type=none` `split=train`  
   Query: what is the total amount due ?  
   Note: 问题询问的是总金额，这是一个通用的财务术语，不依赖于特定文档或上下文。因此，即使没有原始文档，问题本身仍然成立。
10. `type=none` `split=train`  
   Query: what is the amount of Present Value?  
   Note: 问题中的“Present Value”是一个明确的财务术语，不依赖于特定文档或上下文。因此，即使没有原始文档，问题本身仍然成立。
11. `type=none` `split=test`  
   Query: What is the Maximum Amount Due on 31.03.2000 for Baba Asia Limited?  
   Note: 问题中的日期和公司名称是具体明确的，不依赖于任何特定的文档或上下文。即使没有原始文档，这个问题仍然具有独立的意义。
12. `type=none` `split=train`  
   Query: What is the total amount mentioned in the document?  
   Note: 问题询问文档中提到的总金额，没有具体的上下文依赖，不涉及文档中的特定表格、图或特定实体，因此问题独立成立。
13. `type=none` `split=train`  
   Query: What is Total Brain Weight for > 2 Years gestation?  
   Note: 问题中的 gestation 是一个明确的科学术语，指代妊娠期，不依赖于特定文档或上下文。问题本身独立成立，不依赖原始文档。
14. `type=none` `split=train`  
   Query: What is the Total amounts claimed for current period billed Jan. 1966?  
   Note: 问题中的时间范围和金额类型明确，不依赖特定文档或上下文，可以独立成立。
15. `type=none` `split=test`  
   Query: What is the total expenses?  
   Note: 问题中的“total expenses”是一个通用的财务术语，没有特定的上下文依赖，因此即使没有原始文档，问题本身仍然成立。
16. `type=none` `split=test`  
   Query: What is the Deadline for Scientific Abstract Submission for ASRM - 59th Annual Meeting?  
   Note: 问题明确询问特定会议的科学摘要提交截止日期，不依赖于任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
17. `type=none` `split=train`  
   Query: What is the Total Depreciation/Amortisation for Year ended 31st March, 2011?  
   Note: 问题明确询问特定年份的总折旧/摊销金额，不依赖于特定文档或上下文中的局部指代，因此问题本身独立成立。
18. `type=none` `split=train`  
   Query: What is the total number of persons examined?  
   Note: 问题明确询问被检查人员的总数，不涉及任何特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
19. `type=none` `split=train`  
   Query: What is the date mentioned at the top of the document?  
   Note: 问题直接询问文档顶部的日期，明确指出了需要查找的位置，不依赖于文档中的其他内容或上下文。
20. `type=none` `split=train`  
   Query: which state is mentioned in the address  
   Note: The query is context-independent as it asks for a specific state mentioned in an address, which does not depend on any specific document or local references. The answer would be the same regardless of the context in which the address is ...
21. `type=none` `split=train`  
   Query: What is the Submission Deadline for NMA Meeting?  
   Note: 问题明确询问NMA会议的提交截止日期，不涉及任何特定文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
22. `type=none` `split=train`  
   Query: what is the total no. of cartons mentioned ?  
   Note: 问题询问的是提及的纸箱总数，这是一个可以独立于任何特定文档的问题，因为它不依赖于任何特定的上下文或文档内容。
23. `type=none` `split=train`  
   Query: what is the date of receipt ?  
   Note: 问题中的“date of receipt”是一个明确的术语，指代收到的日期，不依赖于特定文档或上下文。因此，即使没有原始文档，这个问题仍然有意义。
24. `type=none` `split=train`  
   Query: What is the date mentioned in the fax cover sheet?  
   Note: 问题明确指向文档中的特定部分（fax cover sheet），没有使用任何上下文依赖的词汇，如文档编号、表格或特定公司等。因此，即使没有原始文档，问题本身仍然成立。
25. `type=none` `split=train`  
   Query: what is the page no. at top-right corner of the page ?  
   Note: 问题直接询问页面右上角的页码位置，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
26. `type=none` `split=train`  
   Query: What is Budget for 2nd year?  
   Note: 问题中的“Budget for 2nd year”是一个具体的时间段和预算的指代，不依赖于任何特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
27. `type=none` `split=train`  
   Query: What is the total budget estimate for professional personnel in the year 1968-69?  
   Note: 问题明确询问特定年份的专业人员总预算估计，不涉及任何特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
28. `type=none` `split=train`  
   Query: what is the date and time mentioned ?  
   Note: 问题询问提到的日期和时间，但没有具体的上下文或文档信息，因此可以独立成立，不依赖原始文档。
29. `type=none` `split=train`  
   Query: What is the first column heading of the table ?  
   Note: 问题直接询问表格的第一列标题，没有使用任何文档或表格的局部指代，因此即使没有原始文档，问题本身仍然成立。
30. `type=none` `split=train`  
   Query: what are the expenses for meals (other than those at hotel )?  
   Note: 问题询问特定类型的费用，但没有依赖特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
31. `type=none` `split=train`  
   Query: what is the amount of potassium mg./100g. of chicken (R)?  
   Note: 问题明确询问了鸡（R）中每100克钾的含量，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
32. `type=none` `split=train`  
   Query: what is the date prepared ?  
   Note: 问题中的“date prepared”是一个明确的术语，指代某个日期的编制或准备，不依赖于特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
33. `type=none` `split=test`  
   Query: What is the date of communication?  
   Note: 问题询问的是通用的通信日期，没有特定的上下文依赖，不涉及任何文档或局部指代，因此可以独立成立。
34. `type=none` `split=train`  
   Query: what is the total milk cows on farms during 1952 in thousands in New Jersey ?  
   Note: 问题中的时间（1952年）、地点（新泽西州）和主题（农场奶牛总数）都明确，不依赖当前文档、表格或文档编号；即使不给原始材料，这仍然是一个客观成立的问题。
35. `type=none` `split=train`  
   Query: how many number of beds are there in Barnes Hospital?  
   Note: 问题中的Barnes Hospital是一个具体的实体，但问题本身不依赖于特定文档的上下文。即使没有原始文档，这个问题仍然有意义，因为它询问的是一个客观存在的数量。
36. `type=none` `split=train`  
   Query: When is the Expiration Date?  
   Note: 问题中的“Expiration Date”是一个明确的术语，通常指某个特定事件或物品的终止日期，不依赖于特定文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
37. `type=none` `split=train`  
   Query: What is the birth date of Mr. Robert E. Shank?  
   Note: 问题明确询问特定人物的出生日期，不依赖于任何特定文档或上下文信息，因此可以独立成立。
38. `type=none` `split=test`  
   Query: What is the date of the voucher?  
   Note: 问题中的“voucher”是一个通用的术语，没有特定的上下文指代，因此即使没有原始文档，问题本身仍然有意义。
39. `type=none` `split=validation`  
   Query: What is the year of the budget?  
   Note: 问题明确询问预算的年份，不涉及任何特定文档或上下文中的具体内容，因此可以独立成立。
40. `type=none` `split=test`  
   Query: What is the Account Name ?  
   Note: 问题中的“Account Name”是一个明确的实体，不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
41. `type=none` `split=train`  
   Query: what is the amount of 1974 grants authorized for National Medical Fellowships, Inc. ?  
   Note: 问题明确指出了年份和机构，不依赖于特定文档或上下文，因此可以独立成立。
42. `type=none` `split=test`  
   Query: What is the % of Gly, Nic and PG in the total gc volatiles present in NOW?  
   Note: 问题中的NOW是一个特定的物质名称，但该名称在问题中已经明确给出，不依赖于文档中的上下文。因此，即使没有原始文档，问题本身仍然成立。
43. `type=none` `split=test`  
   Query: What is the invoice no.?  
   Note: 问题直接询问发票编号，这是一个明确的实体，不依赖于任何特定的文档或上下文。
44. `type=none` `split=train`  
   Query: What is the Date and Time of the Appointment?  
   Note: 问题询问的是约会的时间，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
45. `type=none` `split=train`  
   Query: What are the Total Givings for Pesbyterian United?  
   Note: 问题中的“Pesbyterian United”是一个具体的组织名称，不依赖于特定文档。问题询问的是总捐赠金额，这是一个可以独立成立的问题，不依赖于上下文中的具体文档内容。
46. `type=none` `split=test`  
   Query: What is the 'aggregate amount of unquoted non-current Investments' for the year ending 31/03/2012??  
   Note: 问题中明确提到了具体的财务指标和年份，但没有提及任何特定的文档或表格，因此可以独立成立。
47. `type=none` `split=test`  
   Query: What is the period of the proposed budget?  
   Note: 问题询问的是预算的周期，没有具体的上下文依赖，不涉及文档中的特定表格、公司或项目，因此可以独立成立。
48. `type=none` `split=test`  
   Query: What is the total score of ratings?  
   Note: 问题询问的是总评分，没有具体的上下文依赖，不涉及文档、表格或编号等局部指代，因此可以独立成立。
49. `type=none` `split=train`  
   Query: What is the amount for total communications?  
   Note: 问题中的“total communications”是一个明确的术语，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
50. `type=none` `split=train`  
   Query: what is the actual total operating income for 1975?  
   Note: 问题明确询问1975年的实际总营业收入，不涉及任何特定文档或上下文，因此即使没有原始材料，问题本身仍然成立。
51. `type=none` `split=train`  
   Query: what is the total value of 24- hour metabolism ?  
   Note: 问题中的“24-hour metabolism”是一个明确的科学概念，不依赖于特定文档或上下文。因此，即使没有原始文档，这个问题仍然有意义。
52. `type=none` `split=train`  
   Query: What is the annual salary of a principal investigator?  
   Note: 问题询问的是一种职业的年度薪酬，不涉及特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
53. `type=none` `split=train`  
   Query: what are the expenses for R.T. Champaign to N.Chicago on March 26?  
   Note: 问题中提到了具体的日期和城市，但没有提及任何文档或上下文信息，因此可以独立成立。
54. `type=none` `split=train`  
   Query: what is the total cemented primary for 2004 YTD(months 1-11)  
   Note: 问题中包含具体年份和统计时间段，但没有明确指代具体文档或数据源，因此问题本身独立成立，不依赖原始文档。
55. `type=none` `split=train`  
   Query: what is the amount of Calcium, mg under Chemical Analyses?  
   Note: 问题明确指出了需要查询的化学成分（Calcium）和类别（Chemical Analyses），但没有指明具体的文档或上下文，因此可以认为问题独立成立，不依赖特定文档的上下文。
56. `type=none` `split=train`  
   Query: When was the meeting of the Public Communications Committee of The Sugar Association, Inc. held?  
   Note: 问题明确询问特定组织的特定会议时间，不涉及文档、表格或编号等局部指代，因此问题本身独立成立。
57. `type=none` `split=train`  
   Query: What is the total number of new hips?  
   Note: 问题询问的是新髋关节的总数，这是一个可以独立成立的问题，不依赖于任何特定的文档或上下文。
58. `type=none` `split=train`  
   Query: Whats the web site mentioned for quarries and further information?  
   Note: 问题中的“the web site”和“quarries and further information”是明确的概念，不依赖于特定的文档或上下文。即使没有原始文档，这个问题仍然有意义。
59. `type=none` `split=train`  
   Query: What is the check number?  
   Note: 问题中的“check number”是一个具体的、独立于上下文的术语，通常用于询问支票的编号，不依赖于特定文档或上下文。
60. `type=none` `split=train`  
   Query: What is the Date Of Birth?  
   Note: 问题询问的是日期，没有具体的上下文或文档依赖，因此即使没有原始文档，问题本身仍然成立。
61. `type=none` `split=train`  
   Query: What is the date specified in the document?  
   Note: 问题直接询问文档中指定的日期，没有使用任何依赖文档的局部指代，因此即使没有原始文档，问题本身仍然成立。
62. `type=none` `split=train`  
   Query: what is the total value of body volume by air displacement ?  
   Note: 问题询问的是通过空气置换法测量的总体积，这是一个科学测量方法，不依赖于特定文档或上下文，因此问题本身独立成立。
63. `type=none` `split=train`  
   Query: What is the amount of Budget requested?  
   Note: 问题明确询问预算请求的金额，没有依赖特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
64. `type=none` `split=train`  
   Query: Provide the first DISCLOSURE mentioned in the Balance Sheet?  
   Note: 问题明确要求提供资产负债表中的第一个披露信息，不依赖于具体的文档内容或编号，因此问题本身独立成立。
65. `type=none` `split=train`  
   Query: What is the sub-total in 1989 ?  
   Note: 问题中的年份1989是一个具体的时间点，不依赖于任何特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
66. `type=none` `split=test`  
   Query: What is the Filed Date ?  
   Note: 问题询问的是“Filed Date”，这是一个明确的日期概念，不依赖于任何特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
67. `type=none` `split=train`  
   Query: What are the Total Pages Confirmed?  
   Note: 问题询问的是总页数确认情况，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
68. `type=none` `split=train`  
   Query: What is the Quantity for Trade Date 04-04-77?  
   Note: 问题中的日期是具体的，但“Trade Date”和“Quantity”这样的术语可能需要特定领域的知识才能理解。然而，问题本身不依赖于任何特定的文档或上下文，因此可以独立成立。
69. `type=none` `split=train`  
   Query: what is the schedule at the time of 2:00 - 5:00 p.m. on day 1 ?  
   Note: 问题中的时间范围（2:00 - 5:00 p.m. on day 1）是具体且独立的，不依赖于任何特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
70. `type=none` `split=train`  
   Query: Where is Scientific Advisory Board Meeting held?  
   Note: 问题询问的是Scientific Advisory Board Meeting的举办地点，这是一个具体的地点信息，不依赖于任何特定的文档或上下文。问题本身独立成立，不依赖原始文档。
71. `type=none` `split=train`  
   Query: When was the meeting called to order?  
   Note: 问题询问会议何时开始，不涉及任何特定文档或上下文中的具体会议，因此是一个独立成立的问题。
72. `type=none` `split=train`  
   Query: what is the schedule at the time of 10:30 a.m. on april 20?  
   Note: 问题明确指出了具体的时间和日期，不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
73. `type=none` `split=train`  
   Query: What is the date in the RESPONSE CODE REQUEST CONFIRMATION ?  
   Note: 问题中的RESPONSE CODE REQUEST CONFIRMATION是一个特定术语，但该术语本身具有明确的含义，不依赖于特定文档。因此，即使没有原始文档，问题仍然有意义。
74. `type=none` `split=train`  
   Query: what is the expiration date mentioned ?  
   Note: 问题询问提到的过期日期，但没有具体指明是哪个文档或上下文中的日期，因此可以独立成立。
75. `type=none` `split=test`  
   Query: What is the budget for editorial services , data entry and analysis ?  
   Note: 问题询问的是编辑服务、数据录入和分析的预算，这些概念在脱离原始文档的情况下仍然具有明确的意义，因此问题本身独立成立，不依赖原始文档。
76. `type=none` `split=train`  
   Query: What is the Amount awarded?  
   Note: 问题询问的是“Amount awarded”，即授予的金额，这是一个明确的实体。问题不依赖于任何特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
77. `type=none` `split=test`  
   Query: How many share related complaints were received in total?  
   Note: 问题询问的是总的共享相关投诉数量，不依赖于任何特定的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
78. `type=none` `split=train`  
   Query: Who is the Investigator for the publication JAMA?  
   Note: 问题中的‘the Investigator’和‘publication JAMA’都是明确指代，不依赖于特定文档或上下文。即使没有原始文档，这个问题仍然有意义。
79. `type=none` `split=train`  
   Query: what is the amount of rice production in the year 1957 ?  
   Note: 问题明确询问1957年的稻米产量，没有依赖特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
80. `type=none` `split=train`  
   Query: Whats the POLICY NUMBER?  
   Note: 问题中的“POLICY NUMBER”是一个明确的实体，不依赖于任何特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
81. `type=none` `split=train`  
   Query: What is the account symbol mentioned in the document?  
   Note: 问题直接询问文档中提到的账户符号，没有使用任何上下文依赖的词汇，如文档编号、表格或特定公司名称等。因此，即使没有原始文档，问题本身仍然成立。
82. `type=none` `split=train`  
   Query: What is the amount of total liabilities (Rs. Million) in Annual financial statement 2012?  
   Note: 问题中明确指出了需要查询的财务数据类型和年度，不依赖于特定文档中的局部指代，因此问题本身独立成立。
83. `type=none` `split=train`  
   Query: What is the invoice amount as per the document?  
   Note: 问题中的“document”是一个泛指，没有具体指向某个特定的文档，因此不依赖于特定文档的内容。问题本身独立成立，不依赖原始文档。
84. `type=none` `split=train`  
   Query: What is the Fax number given?  
   Note: 问题询问具体的“Fax number”，没有依赖文档中的局部指代，即使没有原始文档，问题本身仍然成立。
85. `type=none` `split=test`  
   Query: What is the deadline given for ISGE?  
   Note: 问题询问ISGE的截止日期，ISGE是一个具体的组织或事件，问题本身不依赖于任何特定的文档或上下文，因此可以独立成立。
86. `type=none` `split=train`  
   Query: What is the total expenditure for the month of march?  
   Note: 问题询问的是特定月份的总支出，没有提及任何特定的文档、表格或编号，因此可以独立成立。
87. `type=none` `split=test`  
   Query: What is the first point in the agenda for the meeting?  
   Note: 问题询问会议议程的第一点，没有依赖具体的文档或上下文信息，因此即使没有原始文档，问题本身仍然成立。
88. `type=none` `split=train`  
   Query: What is the Total Prof. Attend. for ESRS?  
   Note: 问题中的ESRS是一个特定的会议或组织名称，不依赖于文档中的具体上下文。因此，即使没有原始文档，问题本身仍然成立。
89. `type=none` `split=train`  
   Query: What is the minimum amount of vitamin A in pregnant women?  
   Note: 问题明确询问孕妇维生素A的最小摄入量，不涉及特定文档或上下文，因此可以独立成立。
90. `type=none` `split=train`  
   Query: What is the Discount rate for meeting for Double - Ordinary?  
   Note: The query is specific and refers to a financial term, 'Discount rate for meeting,' and a type of meeting, 'Double - Ordinary.' It does not contain any context-bound references such as document or table numbers, and the terms are generall...
91. `type=none` `split=train`  
   Query: Who is the Investigator/Author for publication "Am J Psychiatry"?  
   Note: The query is specific and asks for the Investigator/Author of a publication, which is an identifiable entity. The query does not depend on any local references within a document and can be understood independently of any specific documen...
92. `type=none` `split=train`  
   Query: what is the customer account number?  
   Note: 问题中的“customer account number”是一个明确的实体，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
93. `type=none` `split=train`  
   Query: To whom is the invoice addressed?  
   Note: 问题询问发票的抬头，不涉及任何特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
94. `type=none` `split=validation`  
   Query: what is the amount for Task Force Meetings, International Travel?  
   Note: 问题明确指出了需要查询的两个项目，Task Force Meetings 和 International Travel，没有依赖具体的文档或上下文信息，因此可以独立成立。
95. `type=none` `split=train`  
   Query: What is the applicable travel authorization date given in the travel voucher?  
   Note: 问题明确询问旅行凭证中给出的适用旅行授权日期，不涉及任何特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
96. `type=none` `split=train`  
   Query: What is the Total Working Budget 1982?  
   Note: 问题明确询问1982年的总工作预算，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
97. `type=none` `split=train`  
   Query: What is Total Direct Costs?  
   Note: 问题询问的是一个经济学术语，其定义和概念是固定的，不依赖于任何特定的文档或上下文。
98. `type=none` `split=validation`  
   Query: By what% did the Union Budget 2010-11 increase excise duties on cigarettes?  
   Note: 问题明确指出了时间（2010-11）和预算类型（Union Budget），以及要查询的具体内容（cigarettes的excise duties），不依赖于任何特定文档或上下文。
99. `type=none` `split=train`  
   Query: what is the budget mentioned for books, publishing costs and travel ?  
   Note: 问题询问关于书籍、出版成本和旅行的预算，这些实体和关系在问题中明确，不依赖于特定文档或上下文。
100. `type=none` `split=validation`  
   Query: What is the Expenses for Rent for 1986?  
   Note: 问题中的“Expenses for Rent”和“1986”是具体的时间段和费用类型，不依赖于特定文档的上下文，因此即使没有原始文档，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=implicit_subject` `split=n/a`  
   Query: What is the value of "TOTAL" provided?  
   Note: 问题中的'TOTAL'没有独立指代对象，必须依赖前文或原始材料才能理解，因此脱离文档后问题本身不成立。
2. `type=specific_information` `split=n/a`  
   Query: What is the zip code mentioned in the from address?  
   Note: 问题依赖于“from address”这一特定信息，没有提供具体的上下文，因此无法判断具体的地址和相应的邮编，问题本身不独立成立。
3. `type=document_specific` `split=n/a`  
   Query: What is the Company Name in the Document?  
   Note: 问题直接询问文档中的公司名称，依赖于文档内容才能回答，因此问题本身不独立成立。
4. `type=table_reference` `split=n/a`  
   Query: What is the date on the table given?  
   Note: 问题中的“the table given”指代了文档中的一个具体表格，这是一个局部指代，脱离文档后无法确定所指对象，因此问题本身不独立成立。
5. `type=implicit_subject` `split=n/a`  
   Query: what is the amount for hotel mentioned in the given page ?  
   Note: 问题中的“hotel”指代不明确，需要依赖给定页面才能确定具体指的是哪个酒店，因此问题本身不独立成立。
6. `type=implicit_subject` `split=n/a`  
   Query: When is the meeting to be held?  
   Note: 问题中的“会议”没有具体指代，需要依赖上下文才能确定具体是哪个会议，因此问题本身不独立成立。
7. `type=document_specific_reference` `split=n/a`  
   Query: What is the wall type used for the Room 334 as per the room schedule?  
   Note: 问题中明确提到了Room 334和room schedule，这两个指代依赖于原始文档，因此问题本身在脱离文档后无法成立。
8. `type=document_reference` `split=n/a`  
   Query: No. of pages mentioned in the document?  
   Note: 问题中的“document”表明它依赖于原始文档，没有提供具体文档的情况下，无法确定问题所指的具体内容，因此问题本身不独立成立。
9. `type=statistical_data_reference` `split=n/a`  
   Query: What is the total service in actual FTE 1981?  
   Note: 问题中的“total service in actual FTE 1981”是一个具体的统计数据，但缺乏上下文信息，无法确定其具体指代哪个文档或数据集。因此，问题本身在缺乏具体上下文的情况下无法独立成立。
10. `type=specific_unit_reference` `split=n/a`  
   Query: what is the total platform unit growth for vs. 03 ?  
   Note: 问题中的 'vs. 03' 是一个具体的平台单位，但缺乏上下文信息，无法判断其是否为文档中的特定单位。如果 'vs. 03' 是文档中的一个特定单位，则问题依赖于文档内容。
11. `type=imprecise_reference` `split=n/a`  
   Query: IF FURTHER INFORMATION REQUIRED about Notice whom should be contacted?  
   Note: 问题中的‘Notice’和‘whom should be contacted’指代不明，缺乏具体上下文，无法独立理解问题本身。
12. `type=document_reference` `split=n/a`  
   Query: what is the amount of potassium present in candy, gum drop(O) as mentioned in the given page ?  
   Note: 问题中明确提到了“candy, gum drop(O)”和“given page”，这两个指代需要依赖原始文档才能确定具体内容，因此问题本身不独立成立。

</details>

## finragbench_v

- 源数据集名：`finragbench_v_dataset_repo_query_routing_v2`
- 边界说明：用于 query routing 的 finance report page/table/chart QA 子集；第二版补充了中英财报引用、排序比较、图表时序和更自然的数值推理 phrasing
- 最终通过：`117`
- 未通过 judgments：`605`
- 聚类数：`581`
- `selected/cluster = 0.201`
- 失败类型 Top-5：`document_reference:153, document_specific:118, document_specific_reference:87, document_specific_data:42, specific_entity:19`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=queries`  
   Query: 根据全球四大云厂商三年营收增速对比，阿里云2020年第一季度到2022年第四季度的营收增速大约变化了多少百分点？  
   Note: 问题中提到了具体的云厂商、时间范围和营收增速，但没有明确指出是依赖特定文档中的数据。虽然需要具体数据来回答，但问题本身独立成立，不依赖原始文档。
2. `type=none` `split=queries`  
   Query: Considering the Notes to the Consolidated Financial Statements of Timberland Bancorp, Inc., what is the difference between the total amounts of 'Total mortgage loans' reported for the years ending September 30, 2020, and September 30, 2019?  
   Note: 问题中明确提到了公司名称和财务报表的具体内容，但未直接引用文档编号或表格，因此问题本身独立成立，不依赖原始文档。
3. `type=none` `split=queries`  
   Query: 展望2025年全球保险行业情况，外包服务在保险公司所执行的核心职能中，哪一种职能比例最高？  
   Note: 问题中的“展望2025年全球保险行业情况”和“外包服务在保险公司所执行的核心职能中”提供了足够的信息，不依赖于具体的文档内容。虽然需要行业知识来回答，但问题本身独立成立，不依赖原始文档。
4. `type=none` `split=queries`  
   Query: In the AMBAC Financial Group's Notes to Consolidated Financial Statements, which year had higher gross unrealized gains for corporate obligations, 2019 or 2020?  
   Note: 问题明确指出了AMBAC Financial Group的财务报表注释，并比较了2019年和2020年的企业义务的未实现收益，不依赖于文档中的具体内容，因此问题本身独立成立。
5. `type=none` `split=queries`  
   Query: 分析大型技术公司及其风投部门在人工智能领域年度最大投资，从2018年至2023年，Google公司在人工智能投资中2020年投资额是2018年的多少倍？  
   Note: 问题中包含多个具体的时间点（2018年至2023年）和公司（Google公司），以及具体的领域（人工智能），但问题本身不依赖于特定的文档或上下文信息，因此可以独立成立。
6. `type=none` `split=queries`  
   Query: 根据中国2022年3月新发放贷款加权平均利率情况，一般贷款加权平均利率和企业贷款加权平均利率的同比变化情况有多大的差距？  
   Note: 问题中提到了具体的时间（2022年3月）和金融指标（新发放贷款加权平均利率、一般贷款加权平均利率和企业贷款加权平均利率），但未提及具体的文档或表格编号，因此问题本身独立成立，不依赖原始文档。
7. `type=none` `split=queries`  
   Query: According to climate finance flows in Africa, what is the percentage change in the total climate finance flows in Africa from 2019/20 to 2021/22?  
   Note: 问题明确询问了特定时间段内非洲气候金融流动的百分比变化，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
8. `type=none` `split=queries`  
   Query: Based on the changes in financial literacy in the US from 2012 to 2022, how has the financial literacy trend evolved in these countries?  
   Note: 问题询问的是美国从2012年到2022年金融素养的变化，并要求分析这些国家的金融素养趋势，问题本身不依赖于特定文档或表格，但需要一定的背景知识来回答。
9. `type=none` `split=queries`  
   Query: 在2024年港交所新股承销机构的统计，哪个承销商的募资金额最大，他们的具体金额是多少？  
   Note: 问题中提到了具体的年份（2024年）和地点（港交所），以及统计对象（新股承销机构），但未提及具体的文档或表格，因此问题本身独立成立，不依赖原始文档。
10. `type=none` `split=queries`  
   Query: 在主要跨国金融机构2023年投行业务收入中，摩根大通比美国银行投行业务收入高多少(百万美元)？  
   Note: 问题中提到了具体的金融机构（摩根大通和美国银行）和年份（2023年），以及比较的指标（投行业务收入），但没有提及具体的文档或表格，因此问题本身独立成立，不依赖原始文档。
11. `type=none` `split=queries`  
   Query: Based on the statistics of Q3 2024 FinTech Insights, how does the venture funding volume for Seed & Series A rounds in Q2 2022 compare to its volume in Q1 2022?  
   Note: 问题中明确提到了具体的统计时间段（Q3 2024 FinTech Insights）和比较的两个季度（Q2 2022 和 Q1 2022），但没有提及具体的文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
12. `type=none` `split=queries`  
   Query: 在2024年中国银行业调查报告有关流动覆盖性的分析中，有关农村商业银行流动性覆盖率的变化趋势是怎样的？  
   Note: 问题中包含具体年份和行业，但问题本身不依赖于特定文档或表格中的内容，因此可以独立成立。
13. `type=none` `split=queries`  
   Query: How does the total amount for Commercial Real Estate Loans Grades 1-6 in 2022 compare to the total amount in 2018, based on the SRCE 2022 Form 10-K data?  
   Note: 问题明确指出了比较的两个年份（2018和2022）和比较的类别（Commercial Real Estate Loans Grades 1-6），以及数据来源（SRCE 2022 Form 10-K）。尽管需要具体数据来回答，但问题本身不依赖于特定文档的上下文，因此可以独立成立。
14. `type=none` `split=queries`  
   Query: What are the average total assets of Northwest Bancshares, Inc. and Subsidiaries as of December 31, 2023, and 2022, according to the Consolidated Statements of Financial Condition?  
   Note: 问题明确要求提供特定公司的财务数据，时间范围和财务报表类型，这些问题都是独立于具体文档的，因此不依赖上下文。
15. `type=none` `split=queries`  
   Query: 对于2015年中资大型银行资产负债情况统计，总资产从第一季度到第四季度的增长率是多少？  
   Note: 问题中的“2015年中资大型银行”和“资产负债情况统计”提供了足够的信息，不依赖于文档中的具体表格或编号。虽然需要具体数据来回答，但问题本身独立成立。
16. `type=none` `split=queries`  
   Query: In the Mutual Evaluation Report of El Salvador, what is the total USD equity of trusts and securitisation entities as of November 2023?  
   Note: 问题明确指出了报告、国家、货币、时间范围和具体财务指标，不依赖于文档中的局部指代，因此问题本身独立成立。
17. `type=none` `split=queries`  
   Query: According to National sources via Haver Analytics, and Bank of Canada calculations and projections, with respect to projection for global economic growth, what are the average projected GDP growth rates for China from 2023 to 2026?  
   Note: 问题中提到了具体的数据来源和时间段，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
18. `type=none` `split=queries`  
   Query: 中国工商银行股份有限公司截至2022年12月31日的资产总计与负债总计相比，资产总计比负债总计多多少？  
   Note: 问题中明确提到了中国工商银行股份有限公司和具体的日期，但未提及文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
19. `type=none` `split=queries`  
   Query: 结合宏观深度报告/证券研究报告中，分析2023年美国养老金三支柱的资产规模及其占比。  
   Note: 问题中提到了宏观深度报告/证券研究报告和2023年美国养老金三支柱，但没有具体的文档、表格或编号等局部指代，因此问题本身独立成立，不依赖原始文档。
20. `type=none` `split=queries`  
   Query: 根据新科技投融资分析，2017年到2018年云计算领域分轮次融资的资金总额变化率是多少？  
   Note: 问题中提到了具体的时间范围（2017年到2018年）和领域（云计算领域），以及需要计算的资金总额变化率。这些信息都是具体且明确的，不依赖于特定的文档或上下文。因此，即使没有原始文档，这个问题仍然是有意义的。
21. `type=none` `split=queries`  
   Query: In the Q3 2024 FinTech Insights, what percentage of financing deals were under $10 million in 2022?  
   Note: 问题明确指出了时间（Q3 2024）、领域（FinTech Insights）和具体数据（$10 million以下的融资交易比例），不依赖于特定文档的局部内容，因此问题本身独立成立。
22. `type=none` `split=queries`  
   Query: 根据2000年以来美国主动股票基金规模及费率的分析，计算2008年与2017年之间总规模增长的百分比大约上涨多少？  
   Note: 问题中明确提到了时间范围（2008年至2017年）和对象（美国主动股票基金规模及费率），但没有具体指明依赖的文档或表格，因此可以认为问题本身独立成立，不依赖原始文档。
23. `type=none` `split=queries`  
   Query: 根据食品饮料行业，推断2009-2024年牛奶和酸奶销售价格同比变化趋势。  
   Note: 问题依赖于食品饮料行业这一大范围，但没有具体指代到文档中的局部内容，如特定文档、表格或编号。因此，问题本身独立成立，不依赖原始文档。
24. `type=none` `split=queries`  
   Query: According to Financial Times UK on October 9 2024, in the LG Energy section, what specific production strategy is mentioned that could address the slowing demand for electric vehicles?  
   Note: 问题中明确提到了日期、媒体、版块和主题，但未直接引用文档编号或具体内容，因此问题本身独立成立，不依赖原始文档。
25. `type=none` `split=queries`  
   Query: 建设银行浙江省分行2021年到2022年的企业碳排放量增长量是多少？  
   Note: 问题中包含具体机构名称和时间范围，但未提及文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
26. `type=none` `split=queries`  
   Query: 根据2024年12月以来分红公司派现金额排行，累计派息公司中宁德时代和长江电力的派息金额相差多少亿元？  
   Note: 问题中明确提到了时间范围（2024年12月以来）和具体的公司名称（宁德时代和长江电力），但没有提到具体的文档或表格，因此问题本身独立成立，不依赖原始文档。
27. `type=none` `split=queries`  
   Query: 根据财经2024年6期的报道，《全金融机构治理手册》提到金融机构治理中需要理解的主要视角和维度有哪些？  
   Note: 问题中明确提到了《全金融机构治理手册》和“主要视角和维度”，这些概念在问题中已经足够明确，不依赖于具体的文档内容或编号。因此，即使没有原始文档，这个问题仍然是有意义的。
28. `type=none` `split=queries`  
   Query: According to statistics of total planted UK vineyards, what is the projected trend for vineyards from 2018 to 2023?  
   Note: 问题明确询问了从2018年到2023年英国葡萄园的预测趋势，不依赖于特定文档中的局部指代，因此问题本身独立成立。
29. `type=none` `split=queries`  
   Query: How much has Economic Development and Growth sub-index scores increased from 2016 to 2017?  
   Note: 问题明确询问了经济发展和增长子指数从2016年到2017年的增长量，不依赖于特定文档中的局部指代，因此问题本身独立成立。
30. `type=none` `split=queries`  
   Query: According to the external debt data for all low- and middle-income countries, how much did the total external debt stocks increased from 2019 to 2023?  
   Note: 问题明确指出了数据来源（所有低收入和中等收入国家的对外债务数据）和时间范围（2019年至2023年），不依赖于特定文档或上下文中的局部指代。即使没有原始材料，这个问题仍然成立。
31. `type=none` `split=queries`  
   Query: Based on Infosys Knowledge Institute's survey, in the 399 respondents, how much of the cloud commitments are underutilized (in percentage)?  
   Note: 问题中明确提到了 Infosys Knowledge Institute 的调查和 399 名受访者，但未提及具体的文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
32. `type=none` `split=queries`  
   Query: 在2024年中国银行业调查报告中，根据国有大型商业银行的净稳定资金比例变化情况，描述该期间这些银行净稳定资金比例的变化趋势。  
   Note: 问题中明确提到了2024年中国银行业调查报告和国有大型商业银行，但未提及具体的文档或表格编号，因此问题本身独立成立，不依赖原始文档。
33. `type=none` `split=queries`  
   Query: Based on the statistics of percentage of different applications in digital twin city, by how much is the percentage of applications in the Public service/management category higher than that in the Food security category?  
   Note: 问题中涉及了数字孪生城市中不同应用类型的百分比统计数据，并要求比较公共服务/管理类别与食品安全类别的百分比差异。虽然问题中提到了具体的类别，但没有明确依赖文档中的具体表格或数据，因此可以独立理解。
34. `type=none` `split=queries`  
   Query: 根据相关手段在中小企业中东采纳情况来看，传统征信和现场尽调的采纳比例相对于区块链高了多少个百分点？  
   Note: 问题中提到了“相关手段”、“中小企业”、“传统征信”、“现场尽调”和“区块链”，但没有具体的文档、表格或编号等上下文依赖，因此问题本身独立成立。
35. `type=none` `split=queries`  
   Query: According to the proportion of assessed cities' contributions, what percentage of registered trademarks in 2023 are held by assessed cities?  
   Note: 问题明确询问了2023年注册商标中由评估城市持有的比例，不依赖于特定文档或表格中的局部指代，因此问题本身独立成立。
36. `type=none` `split=queries`  
   Query: In terms of gender diversity, how does Howdens' board compare to the FTSE 250 average according to the Nominations Committee report?  
   Note: 问题中涉及比较对象（Howdens' board 和 FTSE 250 average）和参考报告（Nominations Committee report），但没有具体的文档、表格或编号依赖。问题本身独立成立，不依赖原始文档。
37. `type=none` `split=queries`  
   Query: Based on the proportion of funding sources, calculate the combined share of government-related investments in digital twin city projects.  
   Note: 问题要求根据资金来源的比例计算政府相关投资在数字孪生城市项目中的总份额，问题本身不依赖于特定文档或上下文，因此可以独立成立。
38. `type=none` `split=queries`  
   Query: According to China's public and publicly guaranteed debt by creditor type in 2023, what percentage of the debt is held by bondholders, and what does this imply about China's reliance on bond financing?  
   Note: 问题明确指出了时间（2023年）、债务类型（公共和公共担保债务）以及债权人类型（债券持有人），并询问了债券持有人持有的债务比例及其对中国债券融资依赖性的含义。这些问题不依赖于特定文档的上下文，因此可以独立成立。
39. `type=none` `split=queries`  
   Query: According to the descriptive statistics of liquidity and trading volume measures, what is the difference between the 'quoted spread' in the 75th percentile and in the 95th percentile?  
   Note: 问题中提到了具体的统计指标和百分位数，但没有依赖特定的文档或表格中的局部指代，因此问题本身独立成立。
40. `type=none` `split=queries`  
   Query: 在2021上半年上市银行业绩分析中，2021年6月30日的资本充足率中最高值与最低值之间的差值是多少个百分点？  
   Note: 问题中包含具体日期和行业，但问题本身不依赖于特定文档的上下文，可以独立成立。
41. `type=none` `split=queries`  
   Query: What is the percentage increase in ICT Readiness scores from 2019 to 2021 for low-income groups, according to the statistics of ICT Readiness by economic income group from 2019 to 2021?  
   Note: 问题明确要求计算ICT Readiness分数的增长百分比，时间范围和群体已明确指定，不依赖于特定文档中的局部指代。
42. `type=none` `split=queries`  
   Query: Compare the Deal Value in Q2 2021 to Q2 2020 in terms of growth percentage in venture financing in Mexico.  
   Note: The query specifies a clear comparison between two quarters (Q2 2021 and Q2 2020) and asks for the growth percentage in venture financing in Mexico. The query does not depend on any specific document, table, or figure references, making ...
43. `type=none` `split=queries`  
   Query: 根据2021年12月70个大中城市住宅销售价格的同比涨幅分布，新建商品住宅销售价格指数同比下降城市占比最多的是哪个地区？  
   Note: 问题中包含具体时间（2021年12月）和统计数据（70个大中城市住宅销售价格的同比涨幅分布），但未提及具体文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
44. `type=none` `split=queries`  
   Query: 根据全球经济金融展望有关全球FDI流入规模及结构的分析，2014至2024年上半年制造业FDI流入规模的变化率是多少？  
   Note: 问题中包含时间范围和行业，但未明确指代具体文档或表格，因此问题本身独立成立，不依赖原始文档。
45. `type=none` `split=queries`  
   Query: According to the statistics of reconciliation of GAAP Net Income (Loss) to Non-GAAP Net income, calculate the average GAAP net income (loss) for the four quarters: Q2'24, Q1'24, Q4'23, Q3'23.  
   Note: 问题中明确提到了GAAP净收入（亏损）与Non-GAAP净收入的调整统计，并要求计算四个季度的平均GAAP净收入（亏损），这些信息不依赖于特定文档或上下文，因此问题本身独立成立。
46. `type=none` `split=queries`  
   Query: What is the relationship between sponsor competition and differentiation share based on the data from 1999q3 to 2007q3?  
   Note: 问题明确要求分析特定时间段内的赞助商竞争与差异化份额之间的关系，虽然需要具体数据支持，但问题本身不依赖于特定文档的上下文，因此可以独立成立。
47. `type=none` `split=queries`  
   Query: 根据货币市场日报12月23日对同业存单发行利率的分析，描述从2024年9月23日到2024年12月23日之间1M存单利息收率的变化趋势。  
   Note: 问题中包含日期和金融产品（1M存单），但未明确指出具体文档或表格，因此可以认为问题独立于特定文档。
48. `type=none` `split=queries`  
   Query: 请描述中国工商银行股份有限公司在2023年度的利息净收入和净利润情况。  
   Note: 问题中明确提到了“中国工商银行股份有限公司”和“2023年度的利息净收入和净利润情况”，这些信息都是具体和明确的，不依赖于文档中的局部指代。因此，即使没有原始文档，这个问题本身也是成立的。
49. `type=none` `split=queries`  
   Query: Based on the status of countires' net-zero targets in 2021, what is the percentage share of global total energy supply for countries with net-zero targets in law?  
   Note: 问题明确询问了具有净零目标的国家在全球总能源供应中的百分比份额，不依赖于特定文档中的局部指代，因此即使没有原始文档，问题本身仍然成立。
50. `type=none` `split=queries`  
   Query: 分析四川明星电力股份有限公司2020年年度报告中的合并财务报表的流动负债和非流动负债的变化。  
   Note: 问题中明确提到了四川明星电力股份有限公司和2020年年度报告中的合并财务报表，这些是具体的实体和文档，但问题本身并不依赖于文档中的局部指代，如表格或特定项。因此，即使没有原始文档，问题仍然成立。
51. `type=none` `split=queries`  
   Query: 在2024年中国银行业理财市场报告中，六大银行的净息差在2018到2023年期间有什么明显的趋势变化？  
   Note: 问题中明确提到了“2024年中国银行业理财市场报告”和“六大银行的净息差在2018到2023年期间”，这些信息都是具体和明确的，不依赖于文档中的局部指代。因此，即使没有原始文档，这个问题仍然是有意义的。
52. `type=none` `split=queries`  
   Query: According to GAFILAT's Mutual Evaluation Report on El Salvador, what is the percentage of Limited Liability Companies compared to the total number of registrations for the year 2023?  
   Note: 问题明确指出了GAFILAT的互评报告、国家、年份以及要比较的公司类型，不依赖于特定文档中的局部指代，因此问题本身独立成立。
53. `type=none` `split=queries`  
   Query: According to the statistics of long-term net transfers on external debt in low- and middle-income countries (excluding China) by debtor type from 2013 to 2023, describe the trend for long-term plus IMF net transfers over the years.  
   Note: 问题中提到了具体的统计数据和时间段，但没有依赖特定的文档、表格或编号，因此问题本身独立成立。
54. `type=none` `split=queries`  
   Query: Which region experienced the highest percentage increase in GDP due to mobile money in 2022?  
   Note: 问题询问的是2022年哪个地区由于移动货币而实现了最高的GDP百分比增长，这个问题不依赖于特定的文档或上下文，因为它询问的是一个普遍的事实。
55. `type=none` `split=queries`  
   Query: What was the highest quarterly venture financing deal value in India from Q1 2018 to Q3 2024, and in which quarter did it occur?  
   Note: 问题明确询问特定时间段内印度最高的季度风险投资交易额及其发生的季度，不依赖于任何特定文档或上下文信息，因此可以独立成立。
56. `type=none` `split=queries`  
   Query: 在全球数字经济新图景（2019年）中，根据2016-2021年全球零售及网络零售发展情况，2016年至2021年的平均网络零售额是多少万亿美元？  
   Note: 问题中提到了具体的报告名称和时间范围，但未明确指出依赖该报告中的具体数据。虽然问题需要具体数据支持，但问题本身不依赖于文档中的局部指代，因此可以独立成立。
57. `type=none` `split=queries`  
   Query: 在分析2024年城市吸引力指数体系中，哪些新经济城市在商业资源集聚度和城市枢纽性方面排名靠前？  
   Note: 问题中提到了具体的年份（2024年）和指数体系，但没有明确指出依赖特定的文档或表格。虽然需要相关数据来回答，但问题本身独立成立，不依赖原始文档的具体内容。
58. `type=document_reference` `split=queries`  
   Query: Based on the Consolidated Financial Statements of Timberland Bancorp, Inc. and Subsidiary as of September 30, 2022, what is the difference between the pre-modification and post-modification recorded investments for the home equity and second mortgage loans added during the year?  
   Note: 问题中明确提到了具体的公司名称和日期，以及需要比较的两个时间段（pre-modification 和 post-modification），但未提及具体的文档或表格编号。因此，虽然问题依赖于特定的财务报表，但并不依赖于文档编号或特定的表格或图表。
59. `type=none` `split=queries`  
   Query: 2020年到2023年间大型商业银行MBS持有量总体呈现出了怎样的变化趋势？  
   Note: 问题询问的是大型商业银行MBS持有量的变化趋势，这是一个可以独立于具体文档回答的问题，因为它不依赖于特定的文档内容或局部指代。
60. `type=document_reference` `split=queries`  
   Query: According to the SRCE 2021 Form 10-K, which year had the higher net carrying amount of other intangible assets: 2020 or 2021?  
   Note: 问题明确指出了SRCE 2021 Form 10-K，并询问了特定年份的净摊余价值，虽然依赖于特定的文档，但问题本身不依赖于文档中的局部指代，因此可以独立成立。
61. `type=none` `split=queries`  
   Query: Calculate the percentage decrease in the combined volume of IPOs and Private Company Financing from Q1 2022 to Q2 2022.  
   Note: The query specifies a clear time period and the types of financing to compare, which are IPOs and Private Company Financing. It does not refer to any specific document, table, or figure, making it context-independent.
62. `type=none` `split=queries`  
   Query: 在全球上市中国股票概览（2020）中，请综合信息描述2020年中国A股和B股市场的市值和上市公司数量变动。  
   Note: 问题中明确提到了“全球上市中国股票概览（2020）”和“2020年中国A股和B股市场的市值和上市公司数量变动”，这些信息都是具体和明确的，不依赖于文档中的局部指代。因此，即使没有原始文档，这个问题仍然是有意义的。
63. `type=none` `split=queries`  
   Query: Based on the Herfindahl-Hirschman Index data, what can be inferred about the market concentration trends in Costa Rica's financial system from 2016 to 2022?  
   Note: 问题明确提到了Herfindahl-Hirschman Index数据和哥斯达黎加金融体系的市场集中趋势，这些问题不依赖于特定文档或上下文，因此可以独立成立。
64. `type=none` `split=queries`  
   Query: Based on the CFTC Futures and Options Net Long Positioning data, what is the difference between the net long position of Copper for 6M Avg and 3M Avg?  
   Note: The query explicitly refers to the CFTC Futures and Options Net Long Positioning data, which is a specific dataset. It compares the net long position of Copper for two different time periods (6M Avg and 3M Avg). The query is context-inde...
65. `type=none` `split=queries`  
   Query: 根据香港股市的二级市场资金流分析，香港股市资金累计净流入额在2018到2022年期间的峰值大概是多少亿港元？  
   Note: 问题中提到了具体的年份范围（2018到2022年）和香港股市的二级市场资金流分析，但没有明确指出具体依赖的文档或表格，因此问题本身独立成立，不依赖原始文档。
66. `type=none` `split=queries`  
   Query: Calculate the percentage increase in capital raised in 2021 compared to 2020 according to the US venture fundraising data.  
   Note: 问题明确要求计算2021年与2020年相比的资本筹集百分比增长，且未提及任何特定文档或表格，因此问题本身独立成立，不依赖原始文档。
67. `type=none` `split=queries`  
   Query: 银行间市场存款类机构以利率债为抵押的7天期回购加权平均利率货币市场利率在2021年11月至2022年3月期间呈现什么样的变化趋势？  
   Note: 问题中提到了具体的日期范围和金融产品，但没有使用文档中的局部指代，因此问题本身独立成立，不依赖原始文档。
68. `type=none` `split=queries`  
   Query: 对比2018年至2022年各级别新能源汽车市场份额，2022年相较于2018年，A0级新能源汽车市场份额增长了多少个百分点？  
   Note: 问题中提到了具体的时间范围（2018年至2022年）和级别（各级别新能源汽车市场份额），以及比较的两个年份（2018年和2022年），但未提及具体的文档或表格。因此，问题本身独立成立，不依赖原始文档。
69. `type=none` `split=queries`  
   Query: 在全球银行业展望报告中，2020年到2024年社融规模增速的总体趋势是什么？  
   Note: 问题中包含具体的时间范围和行业，但未提及具体的文档或表格，因此问题本身独立成立，不依赖原始文档。
70. `type=none` `split=queries`  
   Query: 根据2023年1月外资持股市值与数量的统计，2023年1月31日SW计算机与通信行业的总持股数量是多少亿股？  
   Note: 问题中包含具体日期、行业和统计指标，但未明确指出依赖的文档或表格，因此问题本身独立成立，不依赖原始文档。
71. `type=none` `split=queries`  
   Query: 根据金融数字化发展联盟的调研中对于不同级别城市、区域卡量缺口情况的调查，推测三线及以下城市未满足需求的比例约为二线城市的多少倍？  
   Note: 问题中提到了“金融数字化发展联盟的调研”和“不同级别城市、区域卡量缺口情况的调查”，但没有具体的文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
72. `type=none` `split=queries`  
   Query: According to World Bank calculation based on Eurostat, how have nominal labor costs changed from 2019 Q3 to 2024 Q2?  
   Note: 问题中提到了World Bank和Eurostat，以及具体的时间范围，但没有依赖文档中的局部指代，因此问题本身独立成立。
73. `type=none` `split=queries`  
   Query: 全球银行行业展望报告中，2025年哪些国家经济增长潜力较大，对它们的GDP增长预期分别是多少？  
   Note: 问题中提到了“全球银行行业展望报告”和“2025年”，但没有具体的文档编号或表格名称，因此不依赖具体的文档内容。问题中的“哪些国家”和“GDP增长预期”是明确的概念，不依赖于上下文中的具体信息。
74. `type=none` `split=queries`  
   Query: 货币市场日报（12月16日）中，了解当日上海银行间同业拆放利率的变化趋势和隔夜回购加权平均利率的表现。  
   Note: 问题中包含具体的日期和金融术语，但未明确指出依赖特定的文档或表格内容。虽然需要具体日期的文档来回答，但问题本身不依赖于文档编号或局部指代，因此可以独立成立。
75. `type=none` `split=queries`  
   Query: 根据2022年车企市市场中，哪三个汽车品牌在华平均售价最高？  
   Note: 问题中明确提到了2022年车企市市场，但未指定具体文档或表格，因此问题本身独立成立，不依赖原始文档。
76. `type=table_reference` `split=queries`  
   Query: How has the total external debt stock of St. Vincent and the Grenadines changed from 2010 to 2023 according to the Summary External Debt Data table?  
   Note: 问题明确指出了国家、时间范围和表格名称，虽然需要依赖原始文档中的表格来获取具体数据，但问题本身独立成立，不依赖文档中的局部指代。
77. `type=none` `split=queries`  
   Query: 根据证券研究报告分析，中国磷矿石产量从2010年至2024年间有哪些变化趋势？  
   Note: 问题中提到了“证券研究报告分析”和“中国磷矿石产量”，但没有具体的文档、表格或编号等局部指代，因此问题本身独立成立，不依赖原始文档。
78. `type=none` `split=queries`  
   Query: 在长三角的区域经济金融展望报告中，2020年9月长三角地区生产总值的全国占比大约是多少？  
   Note: 问题中明确提到了“长三角的区域经济金融展望报告”和“2020年9月长三角地区生产总值的全国占比”，这些信息都是具体的，并且不依赖于文档中的局部指代。因此，即使没有原始文档，这个问题仍然是有意义的。
79. `type=none` `split=queries`  
   Query: What is the total size of the Green bond funds and Equity funds, expressed in USD, according to the report in the State of European Pension Funds’ Net-Zero Transition?  
   Note: 问题中明确提到了Green bond funds和Equity funds，以及报告的来源，但没有具体的文档编号或上下文依赖，因此问题本身独立成立，不依赖原始文档。
80. `type=none` `split=queries`  
   Query: 根据中国财富管理行业趋势报告，2024年上半年中国公募基金公司上榜数量有几家？  
   Note: 问题中明确提到了“中国财富管理行业趋势报告”和“2024年上半年中国公募基金公司上榜数量”，这些信息都是具体且明确的，不依赖于文档中的具体内容。因此，即使没有原始文档，问题本身仍然成立。
81. `type=none` `split=queries`  
   Query: 分析山西证券2023年1月至2024年8月租赁公司平均利差走势，整体呈现出什么样的变化趋势？  
   Note: 问题中包含时间范围和具体公司名称，但未提及文档、表格或编号等局部指代，因此问题本身独立成立，不依赖原始文档。
82. `type=none` `split=queries`  
   Query: 根据中国数字经济发展白皮书，针对2020年我国数字经济的表现，描述其在整体经济中占比增长的具体情况以及与前一年相比的变化。  
   Note: 问题中明确提到了‘中国数字经济发展白皮书’和‘2020年我国数字经济的表现’，但未提及具体的文档、表格或编号，因此问题本身独立成立，不依赖原始文档。
83. `type=none` `split=queries`  
   Query: 2024年1-11月创业板上市新股中，2024年第三季度上市的股票的募资总额合计是多少？  
   Note: 问题中包含时间范围和特定季度，但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
84. `type=none` `split=queries`  
   Query: 根据全球上市中国股票数量（2010-2020）数据，2010年至2020年间港股的数量呈现出怎样的趋势变化？  
   Note: 问题中提到了具体的年份范围（2010-2020）和股票类型（港股），但没有明确指出是依赖特定文档中的数据。因此，问题本身可以独立成立，不依赖原始文档。
85. `type=none` `split=queries`  
   Query: 在中国银行全球经济金融展望报告（2025年）中，IMF对2025年发达经济体、新兴和中等收入国家政府支出占GDP比重的预测如何变化？  
   Note: 问题中明确提到了‘中国银行全球经济金融展望报告（2025年）’和‘IMF对2025年发达经济体、新兴和中等收入国家政府支出占GDP比重的预测’，这些信息都是具体的，并且不依赖于文档中的局部指代。因此，即使没有原始文档，问题本身仍然成立。
86. `type=none` `split=queries`  
   Query: 有关全球中国指数收益情况，2020年6月哪个指数的收益率最高？  
   Note: 问题中包含具体时间（2020年6月）和特定内容（全球中国指数收益情况），但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
87. `type=none` `split=queries`  
   Query: What is the total amount spent on Financial Institutions and Transaction Advisory in 2024 according to the IFC's 2024 financial annual report?  
   Note: 问题中明确提到了具体的年份（2024）和报告发布机构（IFC），但没有提及具体的文档或表格编号，因此问题本身独立成立，不依赖原始文档。
88. `type=none` `split=queries`  
   Query: 根据2024年中国银行业调查报告分析，六大行的2023债券投资占其金融投资比重是多少？  
   Note: 问题中明确提到了2024年中国银行业调查报告和六大行的2023债券投资占金融投资的比重，这些信息都是具体和明确的，不依赖于文档中的具体内容。因此，即使没有原始文档，问题本身仍然是有意义的。
89. `type=none` `split=queries`  
   Query: 依据第一财经对2024年养老金融指数的报告，哪些保险公司集团的集合计划资产数额超过600亿元？  
   Note: 问题中明确提到了第一财经和2024年养老金融指数的报告，以及保险公司集团的集合计划资产数额超过600亿元的条件，这些信息都是具体的，并且不依赖于文档中的局部指代。因此，即使没有原始文档，这个问题仍然是有意义的。
90. `type=none` `split=queries`  
   Query: 在异常气候导致农产品价格飙涨背景下，农产品批发价格在2024年6月至8月，峰值与最低值的差值大约是多少？  
   Note: 问题中包含时间范围和特定事件（异常气候导致农产品价格飙涨），但未提及具体文档或表格，因此问题本身独立成立，不依赖原始文档。
91. `type=none` `split=queries`  
   Query: 关于亚马逊年营业收入与净利润，从2020年到2021年亚马逊净利润的增长量是多少亿美元？  
   Note: 问题明确要求计算2020年到2021年亚马逊净利润的增长量，虽然需要具体数据，但问题本身不依赖于特定文档或上下文，因此可以独立成立。
92. `type=none` `split=queries`  
   Query: 根据2022到2024的资本项目人民币跨境收付月度情况，2023年资本项目人民币跨境收付同比增速呈现什么变化趋势？指出明显的高峰或低谷  
   Note: 问题中包含时间范围和资本项目人民币跨境收付的增速变化，但未明确指出具体依赖的文档或表格，因此问题本身独立成立，不依赖原始文档。
93. `type=none` `split=queries`  
   Query: What was the share of GDP for general government gross debt for lower-middle-income countries in 2020?  
   Note: 问题明确询问特定年份和类别下的GDP占比，不涉及任何特定文档或上下文，因此可以独立成立。
94. `type=none` `split=queries`  
   Query: Based on World Bank calculations using data from the Social Assistance and Government-to-Person Survey, about digital access to social assistance bank account, what percentage of Kartu Prakerja beneficiaries have digital access to social assistance accounts?  
   Note: 问题中提到了World Bank的计算和Social Assistance and Government-to-Person Survey的数据，但没有具体的文档、表格或编号依赖，因此问题本身独立成立，不依赖原始文档。
95. `type=none` `split=queries`  
   Query: 根据A股的二级市场分板块资金流统计，描述从1997年至2022年，通信服务的资金净流入百分比的总体趋势变化。  
   Note: 问题中提到了具体的年份范围和行业板块，但没有明确指出依赖特定的文档或表格，因此问题本身独立成立。
96. `type=none` `split=queries`  
   Query: Which sector had the highest employment rate among Kartu Prakerja beneficiaries in the fourth quarter of 2021, and what percentage of them were working in that sector?  
   Note: The query is specific about the sector and the employment rate among Kartu Prakerja beneficiaries in a particular quarter. It does not refer to any document-local references such as document numbers, tables, or specific entities that wou...
97. `type=none` `split=queries`  
   Query: 根据全球上市中国股票概览（2020），A股在全球中国股票上市地区市值分布中占据多少百分比？  
   Note: 问题中明确提到了“全球上市中国股票概览（2020）”和“A股在全球中国股票上市地区市值分布”，虽然这些问题依赖于特定的报告，但问题本身不包含任何上下文依赖的词汇，因此可以独立成立。
98. `type=none` `split=queries`  
   Query: 根据《中国金融稳定报告2017》，解释2016年工业企业盈利的变化及其对经济的影响。  
   Note: 问题中明确提到了《中国金融稳定报告2017》和2016年工业企业盈利的变化及其对经济的影响，这些信息都是具体的，不依赖于文档中的局部指代。因此，即使没有原始文档，问题本身仍然成立。
99. `type=background_reference` `split=queries`  
   Query: 根据中国上市及新三板挂牌公司低空经济发展报告 2024，推测到2023年产品销售收入占比与技术服务收入占比比例变化的原因可能是什么？  
   Note: 问题中明确提到了‘中国上市及新三板挂牌公司低空经济发展报告 2024’作为背景，但问题本身并不依赖于文档中的具体内容，而是询问推测原因，因此问题在脱离文档后仍然成立。
100. `type=none` `split=queries`  
   Query: 根据2023年各地引导基金成立情况，2023年4月以前（含2023年4月）设立基金城市有哪些？  
   Note: 问题中明确提到了2023年各地引导基金成立情况和具体时间范围，但未指明具体文档或表格，因此问题本身独立成立，不依赖原始文档。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=document_and_date_reference` `split=n/a`  
   Query: According to Howden Joinery Group Plc's Annual Reports & Accounts 2023, which is higher between the cash at bank and in hand at 24 December 2022 and 30 December 2023?  
   Note: 问题中明确提到了Howden Joinery Group Plc的年度报告和账户，以及具体的日期，这表明问题依赖于特定的文档和日期，因此问题本身不独立成立。
2. `type=document_specific` `split=n/a`  
   Query: 在深圳信立泰药业股份有限公司首次公开发行股票招股说明书中有关2005年9月的增资统计中，2004年5月31日比2003年12月31日的净资产增资多少？  
   Note: 问题中包含具体的公司名称、时间点以及财务数据，这些信息都依赖于原始文档，无法独立成立。
3. `type=document_specific` `split=n/a`  
   Query: 在中国银行业2024年上半年发展趋势分析中，从2023年12月31日至2024年6月30日，哪个银行总资本净额的增长率最高？  
   Note: 问题中包含具体的时间范围和银行业发展趋势分析，但未明确指出具体银行，因此需要依赖原始文档才能确定具体问题。
4. `type=document_reference` `split=n/a`  
   Query: According to Ambac Financial Group, Inc. 2021 FORM 10-K, compare the total balance between the fiscal years 2019 and 2020.  
   Note: 问题中明确提到了 Ambac Financial Group, Inc. 2021 FORM 10-K 和需要比较的年份，但问题依赖于文档的具体内容，无法在没有文档的情况下独立成立。
5. `type=document_reference` `split=n/a`  
   Query: 在《2024年中国上市及新三板挂牌公司低空经济发展报告》中，2023年新三板公司低空业务收入TOP3的公司及其收入分别是多少？  
   Note: 问题中明确提到了《2024年中国上市及新三板挂牌公司低空经济发展报告》和2023年新三板公司低空业务收入TOP3的公司及其收入，这些信息都依赖于原始文档，因此问题本身不独立成立。
6. `type=dataset_reference` `split=n/a`  
   Query: Based on the Private Financing & IPO Volume statistics, calculate the total volume growth from 2011 to 2021.  
   Note: The query explicitly depends on the Private Financing & IPO Volume statistics, which is a specific dataset. Without the original document, the query cannot be answered accurately, indicating a dependency on the document's content.
7. `type=document_specific_reference` `split=n/a`  
   Query: According to Howdens' Annual Report and Accounts 2022, regarding the 'Revenues from external customers' under Segmental Reporting, what is the difference in revenue between the UK and France, Belgium, and Ireland for the 52 weeks ending 24 December 2022?  
   Note: 问题中明确提到了 'Howdens' Annual Report and Accounts 2022' 和具体的财务数据，如 'Revenues from external customers' 和地区，这些信息都依赖于原始文档，因此问题本身不独立成立。
8. `type=statistical_data` `split=n/a`  
   Query: 根据数据统计，18-21岁和43-49岁两个年龄段中，分别有多少比例的用户月支出在5000元及以下？  
   Note: 问题中的数据统计和年龄段范围明确，但缺乏具体的数据来源和统计对象，因此无法独立判断问题是否成立。需要依赖原始文档提供的数据和上下文信息。
9. `type=document_specific` `split=n/a`  
   Query: 根据四川明星电力股份有限公司2020年度报告的有关投资收益的记录，权益法核算的长期股权投资收益在本期和上期的数值差多少？  
   Note: 问题中明确提到了四川明星电力股份有限公司2020年度报告和权益法核算的长期股权投资收益，但问题依赖于具体的文档和核算方法，无法在没有原始文档的情况下独立成立。
10. `type=company_and_specific_data` `split=n/a`  
   Query: According to the 2022 financial data for AMBAC Financial Group, Inc., calculate the total assets for all listed segments.  
   Note: 问题依赖于特定的公司名称（AMBAC Financial Group, Inc.）和年份（2022），以及“listed segments”这一特定概念，因此无法在没有原始文档的情况下独立成立。
11. `type=implicit_subject` `split=n/a`  
   Query: 在恒大公司近年来的财务表现中，2016到2021年恒大的营收与负债趋势是怎样的，债务结构发生了什么调整？  
   Note: 问题中包含“恒大公司”“营收”“负债”“债务结构”等特定指代，这些问题都需要依赖原始文档中的具体数据才能回答，因此问题本身不独立成立。
12. `type=document_specific` `split=n/a`  
   Query: 根据新华500指数（989001）对于2024年12月25日股票指数的报道，12月25日9:30到15:00期间该指数的趋势如何发展？  
   Note: 问题中明确提到了新华500指数和具体日期，但依赖于“对于2024年12月25日股票指数的报道”这一上下文信息，因此问题本身在脱离原始文档后无法独立成立。

</details>

## mrag_bench

- 源数据集名：`mrag_bench_qa_and_corpus_query_routing_v1`
- 边界说明：用于 query routing 的 general visual retrieval / recognition 子集，要求 query 本身已表现出图像识别、定位或命名意图
- 最终通过：`11`
- 未通过 judgments：`57`
- 聚类数：`54`
- `selected/cluster = 0.204`
- 失败类型 Top-5：`anaphoric_reference:16, deictic_reference:13, image_reference:11, specific_entity:6, implicit_subject:4`
- 通过样本本次展示：`11/100`
- 通过样本空缺：`89`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 11 条）</summary>

1. `type=none` `split=data`  
   Query: Can you identify the exact make and model of this car?  
   Note: 问题中的“this car”指代当前讨论的汽车，但问题本身不依赖于文档中的具体信息，因此可以独立成立。
2. `type=none` `split=data`  
   Query: Could you identify the exact model of this vehicle?  
   Note: 问题中的“this vehicle”指代当前讨论的车辆，但问题本身不依赖于文档中的具体信息，因此可以独立成立。
3. `type=none` `split=data`  
   Query: Can you identify the particular model and type of this car?  
   Note: 问题中的“this car”指代当前讨论的车辆，但未明确指出是依赖文档中的具体车辆，因此可以认为问题在一般情况下是独立成立的，不依赖特定文档。
4. `type=none` `split=data`  
   Query: Can you identify the specific model of this vehicle?  
   Note: 问题中的“this vehicle”指代当前讨论的车辆，但问题本身不依赖于文档中的具体模型名称，因此可以独立成立。
5. `type=none` `split=data`  
   Query: Can you identify the precise model of this vehicle?  
   Note: 问题中的“this vehicle”指代当前讨论的车辆，但问题本身不依赖于文档中的具体信息，因此可以独立成立。
6. `type=none` `split=data`  
   Query: Which animal is white?  
   Note: 问题询问的是一种动物的颜色，没有具体的上下文或文档依赖，因此即使没有原始文档，问题本身仍然成立。
7. `type=none` `split=data`  
   Query: Can you identify the car model and year for this vehicle?  
   Note: 问题中的“this vehicle”指代当前讨论的车辆，但问题本身不依赖于具体的文档或表格，因此可以独立成立。
8. `type=none` `split=data`  
   Query: Can you identify the precise model of this car?  
   Note: 问题中的“this car”指代当前讨论的车辆，但问题本身不依赖于文档中的具体信息，因此可以独立成立。
9. `type=none` `split=data`  
   Query: Could you identify the exact model of this car?  
   Note: 问题中的“this car”指代当前讨论的车辆，但问题本身不依赖于文档中的具体信息，因此可以独立成立。
10. `type=none` `split=data`  
   Query: Can you identify the exact make and model of this vehicle?  
   Note: 问题中的“this vehicle”指代当前讨论的车辆，但问题本身不依赖于文档中的具体信息，因此可以独立成立。
11. `type=none` `split=data`  
   Query: Can you identify the exact model of this car?  
   Note: 问题中的“this car”指代当前讨论的车辆，但问题本身不依赖于文档中的具体信息，因此可以独立成立。

_本数据集可展示通过样本不足 100 条，剩余空缺 89 条。_

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=anaphoric_reference` `split=n/a`  
   Query: Which animal is depicted here?  
   Note: 问题中的“here”指代当前上下文，但未明确指出是文档、表格或图，因此无法确定其依赖的具体类型。
2. `type=specific_entity` `split=n/a`  
   Query: Could you identify the exact model and make of this car?  
   Note: 问题依赖于具体的汽车模型和制造商，这些信息无法仅通过问题本身确定，必须依赖原始文档或上下文。
3. `type=deictic_reference` `split=n/a`  
   Query: Can you tell me which animal this is?  
   Note: 问题中的“this”指代不明确，没有提供上下文，因此无法确定具体指的是哪个动物。这需要依赖原始文档中的具体内容才能回答，所以问题本身不独立成立。
4. `type=document_specific` `split=n/a`  
   Query: Can you identify the specific type of car this is?  
   Note: 问题依赖于识别具体的汽车类型，这需要依赖于原始文档中的具体信息，因此问题本身在脱离文档后不成立。
5. `type=deictic_reference` `split=n/a`  
   Query: Can you identify the exact model and type of this vehicle?  
   Note: 问题中的“this vehicle”指代不明确，需要依赖上下文中的具体车辆信息才能理解，因此脱离文档后问题本身不成立。
6. `type=deictic_reference` `split=n/a`  
   Query: Can you identify what type of flower this is?  
   Note: 问题中的“this”指代不明，没有提供足够的信息来确定具体是哪一朵花，因此问题本身不成立，依赖于上下文。
7. `type=image_reference` `split=n/a`  
   Query: In which city can the building shown in the image be found?  
   Note: 问题依赖于图像中的建筑，没有提供具体的图像或建筑信息，因此无法独立判断所在城市。
8. `type=anaphoric_reference` `split=n/a`  
   Query: Can you identify the name of this flower?  
   Note: 问题中的“this flower”指代不明，没有提供具体的花名，因此无法判断其是否独立于上下文。
9. `type=image_reference` `split=n/a`  
   Query: In which city is the building depicted in the image located?  
   Note: 问题依赖于图像中的建筑，没有提供具体的图像或建筑信息，因此无法独立判断所在城市。
10. `type=specific_entity` `split=n/a`  
   Query: Can you identify this animal for me?  
   Note: 问题依赖于提供具体的动物图像或描述，没有提供这些信息，问题本身无法成立。
11. `type=undefined_entity` `split=n/a`  
   Query: Can you identify the animal?  
   Note: 问题中的‘animal’指代不明确，没有提供具体上下文，无法确定是询问特定动物的名称还是询问动物的一般特征。因此，问题本身不独立成立，需要依赖上下文。
12. `type=document_specific` `split=n/a`  
   Query: Can you identify the exact type of this car?  
   Note: 问题依赖于对具体汽车类型的识别，这需要依赖原始文档中的具体信息。没有文档，无法确定所指的是哪种类型的汽车。

</details>

## scigraphqa

- 源数据集名：`scigraphqa_qa_query_routing_v2`
- 边界说明：用于 query routing 的 scientific figure QA 子集；第二版补充了 takeaways / implications / significance 等科学图解释问法，并收窄了误伤 scientific 语境的负向词
- 最终通过：`615`
- 未通过 judgments：`4319`
- 聚类数：`1000`
- `selected/cluster = 0.615`
- 失败类型 Top-5：`graph_reference:2279, figure_reference:1262, implicit_subject:212, deictic_reference:98, table_or_graph_reference:55`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train`  
   Query: What is the purpose of the nodes in the graph?  
   Note: 问题询问的是图中的节点目的，不依赖于具体的文档内容，因此即使没有原始文档，问题本身仍然成立。
2. `type=none` `split=train`  
   Query: What does the graph suggest about the relative performance of the two protocols?  
   Note: 问题询问的是图表所暗示的信息，图表和协议是明确指出的，不依赖于特定的文档内容。即使没有原始文档，问题本身仍然有意义。
3. `type=none` `split=train`  
   Query: What does the graph show about the performance of different models on inter-sentence pairs?  
   Note: 问题询问关于不同模型在句子对性能上的展示，没有具体指明是哪个文档或图表，因此问题本身独立成立，不依赖原始文档。
4. `type=none` `split=train`  
   Query: What does the graph tell us about the relationship between x and time?  
   Note: 问题询问的是图表中x和时间之间的关系，不依赖于具体的图表编号或文档内容，因此即使没有原始图表，问题本身仍然成立。
5. `type=none` `split=train`  
   Query: What is the significance of the values represented in the graph?  
   Note: 问题询问图表中数值的意义，虽然图表的具体内容未给出，但问题本身不依赖于特定文档或图表的局部内容，因此可以独立成立。
6. `type=none` `split=train`  
   Query: What does the graph show about the performance of the two codes in the Rayleigh fading scenario?  
   Note: 问题中明确提到了“graph”和“Rayleigh fading scenario”，这两个术语在问题中已经足够明确，不需要依赖原始文档中的具体内容。因此，即使没有原始文档，这个问题仍然是有意义的。
7. `type=none` `split=train`  
   Query: What is the relationship between the interval between image pairs and the performance of the different methods?  
   Note: 问题询问的是图像对间隔与不同方法性能之间的关系，这是一个可以独立于具体文档讨论的科学问题，不依赖于特定的图像或方法。
8. `type=none` `split=train`  
   Query: What can be concluded from the graph about the accuracy of the model?  
   Note: 问题中的“graph”指代图表，但未指定具体是哪个图表，因此需要依赖原始文档来确定所指图表。然而，问题本身询问的是从图表中可以得出关于模型准确性的结论，这是一个独立于具体图表的问题，因此可以认为问题在逻辑上是独立的。
9. `type=none` `split=train`  
   Query: What is the significance of the eigenvalues in the graph?  
   Note: 问题询问的是图中的特征值的意义，特征值是一个数学概念，其意义不依赖于特定的文档或上下文，因此问题本身独立成立。
10. `type=none` `split=train`  
   Query: What does the graph tell us about the distribution?  
   Note: 问题询问的是图表所传达的信息，图表和分布是明确的概念，不依赖于特定的文档或上下文。
11. `type=none` `split=train`  
   Query: What does the graph show about the relationship between electricity load profiles?  
   Note: 问题询问的是关于电负荷轮廓之间关系的图表内容，不依赖于特定的文档或图表编号，因此即使没有原始材料，问题本身仍然成立。
12. `type=none` `split=train`  
   Query: What does the graph tell us about the signal?  
   Note: 问题询问的是关于信号的信息，没有具体指明是哪个文档或图表中的信息，因此可以独立成立。
13. `type=none` `split=train`  
   Query: What is the significance of the number of nodes in the graph?  
   Note: 问题询问的是图中的节点数量的重要性，这是一个独立于具体文档的问题，不依赖于任何特定的上下文或局部指代。
14. `type=none` `split=train`  
   Query: What does the training curve in the graph represent?  
   Note: 问题直接询问图形中的训练曲线所代表的意义，没有依赖具体的文档或图形编号，因此即使没有原始材料，问题本身仍然成立。
15. `type=none` `split=train`  
   Query: What is the significance of the graph in terms of the privacy-utility trade-off?  
   Note: 问题询问的是图表在隐私-效用权衡中的意义，图表和权衡概念在问题中已经明确，不依赖于特定文档中的图表。
16. `type=none` `split=train`  
   Query: The graph shows the accuracy of different models against untargeted white-box attacks under the `2 norm. What can be inferred from the graph?  
   Note: 问题询问从图表中可以推断出什么，图表的准确性和攻击类型是明确的，不依赖于特定的文档内容或编号，因此问题本身独立成立。
17. `type=none` `split=train`  
   Query: What is the significance of the rate regions depicted in the graph?  
   Note: 问题询问图形中区域率的意义，虽然涉及图形，但没有具体指明是哪个图形，因此可以独立于具体文档成立。
18. `type=none` `split=train`  
   Query: What can be inferred about the performance of the policy gradient method based on the graph?  
   Note: 问题询问基于图表可以推断出关于策略梯度方法的表现，图表是问题的一部分，但问题本身不依赖于图表的具体内容或编号，因此可以独立成立。
19. `type=none` `split=train`  
   Query: What does the graph show in terms of the effects of memory load?  
   Note: 问题询问的是图表展示的内容，不依赖于图表的具体编号或文档，因此即使没有原始文档，问题本身仍然成立。
20. `type=none` `split=train`  
   Query: What are the implications of the graph for wireless communication system design?  
   Note: 问题询问的是图表对无线通信系统设计的影响，图表和通信系统设计是明确的概念，不依赖于特定文档中的局部指代，因此问题本身独立成立。
21. `type=none` `split=train`  
   Query: What are the implications of this graph for the understanding of neuron activity?  
   Note: 问题中的“this graph”指代当前讨论的图表，但问题本身并不依赖于图表的具体内容，而是询问图表对理解神经元活动的影响，因此问题在脱离图表后仍然成立。
22. `type=none` `split=train`  
   Query: What does the graph show about the performance of gradient descent?  
   Note: 问题询问关于梯度下降性能的图表内容，虽然涉及图表，但没有具体指向文档中的某个图表，因此可以独立理解。
23. `type=none` `split=train`  
   Query: What does the graph suggest about the robot's motion?  
   Note: 问题询问的是图形对机器人运动所暗示的内容，没有具体指明是哪个图形，因此问题本身独立成立，不依赖原始文档。
24. `type=none` `split=train`  
   Query: What are the implications of this graph for the study of political elections?  
   Note: 问题中的“this graph”指代当前讨论的图表，但问题本身并不依赖于图表的具体内容，而是询问图表对研究政治选举的影响，因此问题在脱离图表内容后仍然成立。
25. `type=none` `split=train`  
   Query: What is the difference between the two detection techniques presented in the graph?  
   Note: 问题明确要求比较图中的两种检测技术，不依赖于文档中的具体内容或编号，因此即使没有原始文档，问题本身仍然成立。
26. `type=none` `split=train`  
   Query: What are the implications of the graph for the design of future power systems?  
   Note: 问题询问的是图表对未来电力系统设计的影响，图表和电力系统设计都是明确的概念，不依赖于特定的文档或上下文。
27. `type=none` `split=train`  
   Query: What is the significance of the weight function shown in the graph?  
   Note: 问题中的“weight function”和“graph”是具体指代，但问题本身不依赖于特定的文档或上下文，因此可以独立成立。
28. `type=none` `split=train`  
   Query: What are the different learning approaches that are compared in the graph?  
   Note: 问题中的比较对象是图中的学习方法，没有依赖具体的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
29. `type=none` `split=train`  
   Query: What are the implications of the pagerank distributions of the different graphs?  
   Note: 问题涉及“pagerank distributions of the different graphs”，即不同图的PageRank分布的后果，这是一个具体的技术问题，不依赖于特定的文档或上下文。
30. `type=none` `split=train`  
   Query: What does the graph suggest about the stability and convergence of the estimators?  
   Note: 问题询问的是关于图表所暗示的估计量的稳定性和收敛性的信息，不依赖于具体的文档内容或局部指代，因此即使没有原始文档，问题本身仍然成立。
31. `type=none` `split=train`  
   Query: What is the significance of the path length distributions shown in the graph?  
   Note: 问题询问的是图表中路径长度分布的意义，不依赖于图表的具体内容或编号，因此即使没有原始图表，问题本身仍然成立。
32. `type=none` `split=train`  
   Query: What does the graph show about the relationship between sum rate and SNR?  
   Note: 问题询问的是图表所展示的内容，不依赖于图表的具体编号或文档，因此即使没有原始文档，问题本身仍然成立。
33. `type=table_or_graph_reference` `split=train`  
   Query: What can be inferred about the performance of the different relaying schemes from the graph?  
   Note: 问题中的‘the graph’指代图表，但未指定具体图表编号或标题，因此可能需要依赖上下文来确定具体指代哪个图表。然而，问题本身询问的是从图表中可以推断出的信息，这并不依赖于图表的具体内容，而是依赖于图表所展示的一般性信息。因此，问题在某种程度上是独立的。
34. `type=none` `split=train`  
   Query: What are the different metrics that are being evaluated in this graph?  
   Note: 问题询问的是图表中被评估的不同指标，没有具体指明是哪个图表，因此问题本身独立成立，不依赖原始文档。
35. `type=none` `split=train`  
   Query: What does the graph show about the relationship between training set size and performance of the resulting model?  
   Note: 问题直接询问图表所展示的内容，没有使用任何文档内的局部指代，如文档编号、表格或图编号等。因此，即使没有原始文档，问题本身仍然具有意义。
36. `type=none` `split=train`  
   Query: What does the graph suggest about the robustness of the face detector?  
   Note: 问题询问的是图形所暗示的内容，不依赖于具体的文档内容，但假设存在一个通用的图形和脸检测器这一概念，问题本身是独立成立的。
37. `type=none` `split=train`  
   Query: What is the significance of the standard deviations in the graph?  
   Note: 问题询问图表中标准差的意义，不依赖于图表的具体内容或编号，因此即使没有原始图表，问题本身仍然成立。
38. `type=none` `split=train`  
   Query: What are the different values represented in the graph?  
   Note: 问题询问图形中代表的不同值，没有具体指明是哪个图形，因此不依赖于特定文档中的图形。这是一个独立成立的问题。
39. `type=none` `split=train`  
   Query: What does the graph suggest about the overall accuracy of the neural network?  
   Note: 问题询问的是关于神经网络整体准确性的图形所暗示的内容，不依赖于特定的文档内容或局部指代，因此即使没有原始文档，问题本身仍然成立。
40. `type=none` `split=train`  
   Query: What is the significance of the precision recall curves in the graph?  
   Note: 问题中的“graph”指代图表，但未指定具体编号或描述，因此可以认为它是一个泛指，不依赖于特定文档中的图表。问题本身可以独立成立，不依赖原始文档内容。
41. `type=table_or_figure_reference` `split=train`  
   Query: What is the purpose of the Bode plot in the figure?  
   Note: 问题中的“figure”指代图表，但未指定具体编号，因此可能需要依赖上下文。然而，问题的核心在于询问Bode plot的目的，这是一个独立于图表内容的问题。
42. `type=none` `split=train`  
   Query: What is the significance of the blue and red lines in the graph?  
   Note: 问题中的“蓝色和红色线条”指代图形中的特定元素，但问题本身不依赖于图形的具体内容或上下文，因此可以独立成立。
43. `type=none` `split=train`  
   Query: How does the graph support the conclusions of Theorem 2?  
   Note: 问题询问的是图表如何支持定理2的结论，图表和定理都是明确的对象，不依赖于特定的文档或上下文。
44. `type=none` `split=train`  
   Query: What are the different types of models that are compared in this graph?  
   Note: 问题中的“this graph”指代当前讨论的图表，不依赖其他文档或上下文，因此问题本身独立成立。
45. `type=none` `split=train`  
   Query: What is the significance of the AUC values reported in the graph?  
   Note: 问题中的‘the graph’指代图表，但未指定具体图表编号或上下文，因此可以认为问题独立于特定文档。
46. `type=none` `split=train`  
   Query: What does the graph show in terms of the relationship between frame length and frame shift?  
   Note: 问题询问的是图表所展示的具体内容，即帧长度与帧移之间的关系，不依赖于任何特定的文档或图表编号，因此即使没有原始文档，问题本身仍然成立。
47. `type=none` `split=train`  
   Query: What is the significance of the update rate in the context of the graph?  
   Note: 问题中的“update rate”和“graph”是明确的概念，不依赖于特定的文档或上下文。虽然需要具体图表的上下文来回答，但问题本身独立成立，不依赖原始文档。
48. `type=none` `split=train`  
   Query: What is the significance of the γ value in the context of this graph?  
   Note: 问题中的“γ value”和“this graph”是具体指代，但问题本身不依赖于文档中的具体内容，因此可以独立成立。
49. `type=none` `split=train`  
   Query: What is the purpose of the scatter plots in the figure?  
   Note: 问题直接询问图表中散点图的目的，没有提及具体的图表编号或文档内容，因此不依赖于特定上下文。
50. `type=none` `split=train`  
   Query: What is the relationship between the probability of detection and the probability of false alarm in this graph?  
   Note: 问题明确要求解释图表中两个概率之间的关系，不依赖于图表以外的上下文信息，因此问题本身独立成立。
51. `type=none` `split=train`  
   Query: What are the implications of the graph for the design of distributed consensus algorithms?  
   Note: 问题询问的是图表对分布式一致性算法设计的影响，图表和算法设计都是明确的主题，不依赖于特定的文档内容。
52. `type=none` `split=train`  
   Query: What is the significance of the ROC curves in the graph?  
   Note: 问题中的“ROC curves”和“graph”是明确的术语，不依赖于特定的文档或上下文。即使没有原始图表，问题本身仍然有意义。
53. `type=none` `split=train`  
   Query: What is the difference between the three datasets used in the graph?  
   Note: 问题中的“the three datasets”和“used in the graph”提供了足够的信息来理解问题，不依赖于具体的文档或图表内容。因此，即使没有原始材料，这个问题仍然是有意义的。
54. `type=none` `split=train`  
   Query: What are the implications of these results for the stability of unstable systems?  
   Note: 问题询问结果对不稳定系统稳定性的影响，不依赖于特定文档或上下文中的具体内容，因此即使没有原始文档，问题本身仍然成立。
55. `type=none` `split=train`  
   Query: What are the key differences between the different methods shown in the figure?  
   Note: 问题中的“不同方法”和“图”没有具体的指代，但问题本身询问的是方法之间的差异，这是一个独立于具体文档的问题，不依赖于文档中的具体内容或局部指代。
56. `type=none` `split=train`  
   Query: What can we conclude from the Q-Q plot?  
   Note: 问题询问Q-Q图可以得出的结论，Q-Q图是一个统计学术语，不依赖于特定文档或上下文，因此问题本身独立成立。
57. `type=none` `split=train`  
   Query: What does the graph show in terms of the convergence of the estimation error?  
   Note: 问题询问的是图表所展示的内容，即估计误差的收敛情况，不依赖于具体的文档内容或编号，因此即使没有原始文档，问题本身仍然成立。
58. `type=none` `split=train`  
   Query: What is the significance of the red line in the plots?  
   Note: 问题中的“红线”和“图表”没有具体的上下文指代，但通常红线和图表在图表中具有普遍的指代意义，因此可以认为问题本身独立成立，不依赖原始文档。
59. `type=none` `split=train`  
   Query: What is the significance of the training processes shown in the graph?  
   Note: 问题中的“graph”指代图表，但未指定具体编号或描述，因此可能需要依赖上下文来明确指代。然而，问题本身询问图表中训练过程的显著性，这是一个独立的问题，不依赖于图表的具体内容。
60. `type=none` `split=train`  
   Query: What is the purpose of the proposed circuit in the figure?  
   Note: 问题直接询问图中电路的目的，没有使用任何文档或表格的局部指代，因此即使没有原始文档，问题本身仍然成立。
61. `type=none` `split=train`  
   Query: What are the differences between the activation functions shown in the graph?  
   Note: 问题明确要求比较图中的激活函数，不依赖于具体的文档内容或编号，因此即使没有原始文档，问题本身仍然成立。
62. `type=none` `split=train`  
   Query: What are the implications of the graph for the search process?  
   Note: 问题询问图表对搜索过程的影响，图表和搜索过程都是明确的概念，不依赖于特定的文档或上下文。
63. `type=none` `split=train`  
   Query: What is the purpose of the probability distribution in the graph?  
   Note: 问题中的“the graph”指代图表，但未指定具体图表，因此问题本身在缺乏具体上下文的情况下仍可理解。
64. `type=none` `split=train`  
   Query: What is the purpose of the learning curves in the graph?  
   Note: 问题询问图表中学习曲线的目的，没有依赖具体的图表编号或内容，因此可以独立成立。
65. `type=none` `split=train`  
   Query: What are the different workloads that are being compared in this graph?  
   Note: 问题中的“this graph”指代当前讨论的图表，不依赖其他文档或上下文，因此问题本身独立成立。
66. `type=none` `split=train`  
   Query: What results are shown in the graph?  
   Note: 问题直接询问图表显示的结果，没有提及具体的图表编号或文档，因此可以独立成立。
67. `type=none` `split=train`  
   Query: What is the significance of the intersection point in the graph?  
   Note: 问题询问的是图表中交点的意义，这是一个独立于具体图表的问题，不依赖于图表的具体内容或编号。
68. `type=none` `split=train`  
   Query: How does the graph relate to the rest of the paper?  
   Note: 问题询问的是图表与论文其他部分的关系，没有明确指出是哪篇论文或哪个图表，因此不依赖于特定的文档或图表。这是一个独立成立的问题。
69. `type=none` `split=train`  
   Query: What is the difference between the two scenarios depicted in the graph?  
   Note: 问题要求比较图中描绘的两个场景，虽然需要具体图形内容来回答，但问题本身不依赖于文档中的具体局部指代，因此可以独立成立。
70. `type=none` `split=train`  
   Query: What does the graph show in terms of the performance of different bandit algorithms?  
   Note: 问题询问的是图表展示的内容，不依赖于图表所属的文档或编号，因此即使没有原始文档，问题本身仍然成立。
71. `type=none` `split=train`  
   Query: What are some of the limitations of the graph? What additional information would be helpful?  
   Note: 问题询问图表的局限性以及需要哪些额外信息，这些问题不依赖于具体的图表内容或上下文，因此可以独立成立。
72. `type=none` `split=train`  
   Query: What are the different bounds that are compared in the graph?  
   Note: 问题询问的是图表中比较的不同边界，没有明确指出是哪个图表，但问题本身不依赖于特定文档中的图表，因此可以独立成立。
73. `type=none` `split=train`  
   Query: What are the implications of the graph for the design of autonomous vehicles?  
   Note: 问题询问图表对自动驾驶汽车设计的影响，图表和自动驾驶汽车是明确的概念，不依赖于特定文档的上下文。
74. `type=none` `split=train`  
   Query: What are the different tasks being performed in this graph?  
   Note: 问题询问图中正在执行的不同任务，不依赖于特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
75. `type=none` `split=train`  
   Query: What are the different values of η∗ that are observed in the graph, and what do these values indicate?  
   Note: 问题询问图表中观察到的η∗的不同值及其含义，虽然需要图表的具体信息来回答，但问题本身独立成立，不依赖原始文档内容。
76. `type=none` `split=train`  
   Query: What does the graph suggest about the importance of weight initialization?  
   Note: 问题询问的是图表所暗示的内容，不依赖于具体的图表编号或文档内容，因此即使没有原始文档，问题本身仍然成立。
77. `type=none` `split=train`  
   Query: What is the significance of the NMSE values in the two graphs?  
   Note: 问题中的“NMSE values”和“two graphs”是具体明确的，不依赖于特定的文档或上下文。虽然需要具体图表信息来回答，但问题本身在脱离原始文档的情况下仍然成立。
78. `type=none` `split=train`  
   Query: What does the graph suggest about the relationship between mean and standard deviation?  
   Note: 问题询问的是图表所暗示的均值与标准差之间的关系，不依赖于特定的文档内容，因此即使没有原始文档，问题本身仍然成立。
79. `type=none` `split=train`  
   Query: What are the different features that are shown in the graph?  
   Note: 问题询问的是图中展示的不同特征，没有具体指明是哪个图，因此不依赖于特定文档中的局部指代。这是一个独立成立的问题。
80. `type=none` `split=train`  
   Query: What can be inferred from the graph about the performance of the different reduced-order models?  
   Note: 问题询问从图表中可以推断出的不同降阶模型的表现，图表和降阶模型是问题中的明确对象，不依赖于特定文档中的图表。
81. `type=none` `split=train`  
   Query: What is the purpose of the dashed lines in the diagram?  
   Note: 问题直接询问图表中虚线的用途，没有提及具体的图表编号或文档，因此可以独立于原始文档进行判断。
82. `type=none` `split=train`  
   Query: What are the implications of the graph for the field of adversarial robustness?  
   Note: 问题询问的是图表对对抗鲁棒性领域的影响，图表和领域都是明确指代的，不依赖于特定文档的上下文。
83. `type=none` `split=train`  
   Query: What are the implications of the graph for the study of memristors?  
   Note: 问题询问的是图表对忆阻器研究的影响，图表和研究对象明确，不依赖于特定文档中的图表编号，因此即使没有原始文档，问题本身仍然成立。
84. `type=none` `split=train`  
   Query: What is the purpose of the vertical dotted line in the graph?  
   Note: 问题直接询问图表中垂直虚线的用途，没有提及具体的图表编号或文档，因此可以独立于原始文档进行判断。
85. `type=none` `split=train`  
   Query: What are the implications of the Nyquist plot for the system?  
   Note: 问题明确询问Nyquist图对系统的影响，不涉及任何特定文档或上下文中的局部指代，因此即使没有原始文档，问题本身仍然成立。
86. `type=none` `split=train`  
   Query: What are the different thresholds used in this graph?  
   Note: 问题中的“this graph”指代当前讨论的图表，不依赖其他文档或上下文，因此问题本身独立成立。
87. `type=none` `split=train`  
   Query: What are the main differences between the two methods of reconstruction shown in the graph?  
   Note: 问题中的“the two methods of reconstruction”和“graph”是明确的，不依赖于特定的文档或上下文。即使没有原始文档，问题本身仍然有意义。
88. `type=none` `split=train`  
   Query: What are the different hyperparameter settings being considered in the graph?  
   Note: 问题中的“graph”指代一个图表，但没有提供图表的具体信息或上下文，因此无法判断图表的具体内容。然而，问题询问的是图表中考虑的不同超参数设置，这是一个可以独立于图表内容的问题，因为它不依赖于图表中的具体数据或细节。
89. `type=none` `split=train`  
   Query: What are the implications of the graph for the design of federated learning algorithms?  
   Note: 问题询问的是图表对联邦学习算法设计的影响，图表和联邦学习算法都是明确的概念，不依赖于特定的文档或上下文。
90. `type=none` `split=train`  
   Query: What are the implications of the graph for the design of recommendation systems?  
   Note: 问题询问的是图表对推荐系统设计的影响，图表和推荐系统设计都是明确的概念，不依赖于特定的文档或上下文。
91. `type=none` `split=train`  
   Query: What are the implications of the graph for the softmax function?  
   Note: 问题询问的是图表对softmax函数的影响，没有明确依赖图表的具体内容或编号，因此可以独立成立。
92. `type=none` `split=train`  
   Query: What are the implications of the data in the graph for the accuracy of the mean-field approximation?  
   Note: 问题询问的是数据对平均场近似准确性的影响，不依赖于特定的文档或图表编号，因此即使没有原始材料，问题本身仍然成立。
93. `type=none` `split=train`  
   Query: What does the graph suggest about the relative effectiveness of different preprocessing methods?  
   Note: 问题询问的是图表所暗示的不同预处理方法的相对有效性，图表和预处理方法在问题中已经明确提及，不依赖于特定文档中的图表或内容，因此问题本身独立成立。
94. `type=table_or_graph_reference` `split=train`  
   Query: What are some of the limitations of the data in the graph?  
   Note: 问题中的“the graph”指代图表，但未指定具体图表编号或标题，因此可能需要依赖原始文档来确定具体指代。然而，问题本身询问图表数据的局限性，这是一个独立成立的问题，不依赖于图表的具体内容，只依赖于图表的存在。
95. `type=none` `split=train`  
   Query: What does the graph suggest about the relationship between interdisciplinarity and scientific impact?  
   Note: 问题询问的是图表所暗示的跨学科与科学影响之间的关系，不依赖于具体的图表编号或文档内容，因此即使没有原始图表，问题本身仍然成立。
96. `type=none` `split=train`  
   Query: What are the implications of the results in the graph for gaze estimation?  
   Note: 问题询问的是图表结果对注视估计的影响，图表和注视估计都是明确的概念，不依赖于特定的文档内容。
97. `type=none` `split=train`  
   Query: What is the significance of the inflection point in the graph?  
   Note: 问题中的“inflection point”和“graph”是明确的术语，不依赖于特定文档或上下文。即使没有原始文档，这个问题仍然有意义。
98. `type=none` `split=train`  
   Query: What is the main focus of the figure?  
   Note: 问题直接询问图的主要焦点，没有使用任何文档或表格的局部指代，因此即使没有原始文档，问题本身仍然成立。
99. `type=none` `split=train`  
   Query: What are some of the implications of the graph for the field of computer vision?  
   Note: 问题询问图表对计算机视觉领域的影响，图表和领域都是明确指代的，不依赖于特定文档的上下文。
100. `type=none` `split=train`  
   Query: What does the graph show about the relationship between minimum ergodic achievable rate and interference temperature?  
   Note: 问题询问的是图表所展示的内容，不依赖于图表的具体编号或文档，因此即使没有原始文档，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=graph_reference` `split=n/a`  
   Query: What does the graph show about the performance of the two modules?  
   Note: 问题中的“graph”和“performance of the two modules”都是具体指代，但缺乏具体文档信息，无法判断其是否独立成立。
2. `type=graph_reference` `split=n/a`  
   Query: What does the graph suggest about the robustness of the original model?  
   Note: 问题中的“graph”指代图表，但没有具体说明是哪个图表，这可能导致对上下文的依赖。如果图表是文档中特定的图表，那么问题将无法独立成立。
3. `type=graph_reference` `split=n/a`  
   Query: What does the graph show about the number of operations required by ISTA, FISTA, and the proposed algorithm?  
   Note: 问题中的“graph”指代一个图表，但没有具体说明是哪个图表，这可能导致对上下文的依赖。如果图表是文档中特定的图表，那么问题将无法独立成立。
4. `type=algorithm_reference` `split=n/a`  
   Query: How can the graph be used to improve the performance of the proposed algorithm?  
   Note: 问题中的“graph”和“proposed algorithm”是明确指代的，但“the proposed algorithm”可能需要依赖原始文档来具体确定是哪一个算法，因此问题可能不完全独立于文档。
5. `type=graph_reference` `split=n/a`  
   Query: What is the significance of the standard deviation in this graph?  
   Note: 问题中的“this graph”指代当前讨论的图表，不依赖特定文档中的图表编号，但需要具体图表内容才能回答，因此问题本身在缺乏图表信息的情况下不成立。
6. `type=graph_reference` `split=n/a`  
   Query: What does the graph show about the performance of the vanilla DDPG model?  
   Note: 问题中的“graph”指代图表，但没有具体说明是哪个图表，这依赖于原始文档中的具体内容。因此，问题本身在脱离文档后无法独立成立。
7. `type=figure_reference` `split=n/a`  
   Query: What does the graph in Figure 15 demonstrate?  
   Note: 问题直接指向文档中的 Figure 15，没有其他上下文依赖，因此脱离文档后问题本身不成立。
8. `type=figure_reference` `split=n/a`  
   Query: What is the purpose of the circuit in Figure 1?  
   Note: 问题直接指向文档中的 Figure 1，没有其他上下文依赖，因此脱离文档后问题本身不成立。
9. `type=figure_reference` `split=n/a`  
   Query: What are the key differences between the two graphs in Figure 3?  
   Note: 问题明确指出了需要比较的两个图形，但“Figure 3”是文档中的局部引用，脱离文档后无法确定所指对象，因此问题本身不独立成立。
10. `type=figure_reference` `split=n/a`  
   Query: What is the main purpose of the graph in Figure 7?  
   Note: 问题直接指向文档中的 Figure 7，没有其他上下文依赖，因此脱离文档后问题本身不成立。
11. `type=figure_reference` `split=n/a`  
   Query: What are the differences between the two graphs in Figure 6?  
   Note: 问题明确指出了“Figure 6”中的两个图表，但未提供具体图表内容，因此无法独立判断两个图表之间的差异。问题依赖于原始文档中的具体图表信息。
12. `type=figure_reference` `split=n/a`  
   Query: What are some of the limitations of the results in Figure 2?  
   Note: 问题显式依赖给定文档中的 Figure 2，脱离当前文档后无法确定所指对象，因此问题本身不独立成立。

</details>

## spiqa

- 源数据集名：`spiqa_dataset_repo_query_routing_v2`
- 边界说明：用于 query routing 的 scientific paper figure/table QA 子集；第二版补充了更广的 scientific explanation phrasing，并收窄了会误伤科学语境的负向词
- 最终通过：`925`
- 未通过 judgments：`912`
- 聚类数：`1000`
- `selected/cluster = 0.925`
- 失败类型 Top-5：`dataset_reference:228, figure_reference:147, implicit_subject:89, metric_reference:68, image_reference:58`
- 通过样本本次展示：`100/100`
- 通过样本空缺：`0`
- 未通过样本本次展示：`12`

<details>
<summary>通过样本（均匀抽样，展示 100 条）</summary>

1. `type=none` `split=train_val`  
   Query: Which model performs best on the sMNIST dataset?  
   Note: 问题询问的是在sMNIST数据集上表现最好的模型，这是一个具体的问题，不依赖于任何特定的文档或上下文。
2. `type=none` `split=train_val`  
   Query: Which algorithm performs the best overall?  
   Note: 问题询问的是算法的整体表现，没有具体的上下文依赖，如文档编号、表格或特定公司等。即使没有原始文档，这个问题仍然有意义，因为它可以针对任何一组算法进行比较。
3. `type=none` `split=train_val`  
   Query: What is the relationship between the number of examples and the processing time?  
   Note: 问题询问的是示例数量与处理时间之间的关系，这是一个普遍存在的概念，不依赖于特定的文档或上下文。
4. `type=none` `split=train_val`  
   Query: Which method has the highest F1 score on the CoNLL03 dataset?  
   Note: 问题询问的是在CoNLL03数据集上F1分数最高的方法，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
5. `type=none` `split=train_val`  
   Query: What are the differences between the original images and the edge-maps predictions?  
   Note: 问题明确比较了原始图像和边缘图预测之间的差异，不依赖于特定文档或上下文中的具体内容。
6. `type=none` `split=train_val`  
   Query: What is the relationship between the model's confidence and its accuracy?  
   Note: 问题明确询问模型置信度与准确度之间的关系，不涉及任何特定文档或上下文，因此可以独立成立。
7. `type=none` `split=train_val`  
   Query: Which network architecture has the highest accuracy?  
   Note: 问题询问最高准确率的网络架构，没有具体指明是哪个文档或数据集，因此可以独立成立，不依赖具体上下文。
8. `type=none` `split=train_val`  
   Query: Which method has the lowest HTER?  
   Note: 问题中的HTER是一个专业术语，但问题本身不依赖于特定文档或上下文，因为它询问的是具有最低HTER的方法，这是一个可以独立成立的问题。
9. `type=none` `split=train_val`  
   Query: What is the role of the learning component in the proposed model?  
   Note: 问题明确询问了模型中学习组件的作用，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
10. `type=none` `split=train_val`  
   Query: What is the purpose of the pretrained language model in the embedding model?  
   Note: 问题明确询问了预训练语言模型在嵌入模型中的目的，不涉及任何特定文档或上下文，因此可以独立成立。
11. `type=none` `split=train_val`  
   Query: Which method achieves the highest recall on average?  
   Note: 问题询问的是平均召回率最高的方法，这是一个独立的问题，不依赖于任何特定的文档或上下文。
12. `type=none` `split=train_val`  
   Query: How does the performance of the proposed methods compare in the presence of Gaussian noise?  
   Note: 问题明确比较了在存在高斯噪声的情况下所提出的方法的性能，不依赖于特定文档中的内容或局部指代，因此是一个独立成立的问题。
13. `type=none` `split=train_val`  
   Query: How does the number of input images affect the quality of the generated image?  
   Note: 问题明确询问输入图像数量对生成图像质量的影响，不涉及特定文档或上下文中的具体内容，因此即使没有原始文档，问题本身仍然成立。
14. `type=none` `split=train_val`  
   Query: Which model performs best on all metrics?  
   Note: 问题询问的是在所有指标上表现最好的模型，没有具体的上下文依赖，不涉及文档、表格或编号等局部指代，因此问题本身独立成立。
15. `type=none` `split=train_val`  
   Query: What is the relationship between the different curves in the figure?  
   Note: 问题询问的是图中的曲线之间的关系，没有具体指明是哪一幅图，因此不依赖于特定的文档或图。这是一个独立成立的问题。
16. `type=none` `split=train_val`  
   Query: How does the correlation between post-activation vectors in ReLU networks change with layer depth, according to the simulations?  
   Note: 问题明确指出了要讨论的主题（ReLU网络中的post-activation vectors与层深度的相关性）和来源（根据模拟），不依赖于特定文档或上下文中的局部指代。
17. `type=none` `split=train_val`  
   Query: How does the action penalty affect the performance of the different algorithms?  
   Note: 问题明确询问动作惩罚对不同算法性能的影响，不涉及特定文档或局部指代，因此即使没有原始文档，问题本身仍然成立。
18. `type=none` `split=train_val`  
   Query: Which method has the highest CER?  
   Note: 问题中的CER指的是什么方法的具体指标，没有明确指代具体文档或表格中的内容，因此可以独立成立。
19. `type=none` `split=train_val`  
   Query: Which model achieves the lowest WER on the Dev set?  
   Note: 问题询问的是在Dev集上达到最低Word Error Rate (WER)的模型，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
20. `type=none` `split=train_val`  
   Query: Which method achieves the highest PSNR on the real-world dataset?  
   Note: 问题询问的是在真实世界数据集上实现最高PSNR的方法，这是一个具体的技术问题，不依赖于任何特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
21. `type=none` `split=train_val`  
   Query: Which method has the highest correlation?  
   Note: The query is context-independent as it does not refer to any specific document, table, or figure. It asks for a method with the highest correlation, which can be determined without any additional context.
22. `type=none` `split=train_val`  
   Query: Which algorithm performs the best in terms of average reward?  
   Note: 问题询问的是关于算法性能的比较，不依赖于特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
23. `type=none` `split=train_val`  
   Query: How does the performance of the different similarity functions vary with the threshold value?  
   Note: 问题询问不同相似度函数的性能如何随阈值变化，不依赖于特定文档或表格中的内容，因此即使没有原始文档，问题本身仍然成立。
24. `type=none` `split=train_val`  
   Query: How does the performance of the different methods compare as the initialization size increases?  
   Note: 问题明确比较不同方法在初始化大小增加时的性能，不依赖于特定文档或上下文中的局部指代，因此可以独立成立。
25. `type=none` `split=train_val`  
   Query: Which model performs the best on the En-De translation task?  
   Note: 问题询问的是在En-De翻译任务上表现最好的模型，没有依赖特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
26. `type=none` `split=train_val`  
   Query: Which model performs best in terms of attack accuracy?  
   Note: 问题询问的是在攻击准确率方面的最佳模型，没有具体指明是哪个文档或上下文中的模型，因此问题本身独立成立，不依赖原始文档。
27. `type=none` `split=train_val`  
   Query: How does CR-GAN differ from the other three GANs in terms of its architecture?  
   Note: 问题明确指出了CR-GAN和其他三个GANs，并询问它们在架构上的区别，不依赖于特定文档或上下文中的具体内容。
28. `type=none` `split=train_val`  
   Query: Which model performs best on average for image-to-text retrieval?  
   Note: 问题询问的是图像到文本检索的平均最佳模型，不依赖于特定文档或上下文，因此即使没有原始文档，问题本身仍然成立。
29. `type=none` `split=train_val`  
   Query: Which model is the most robust against perturbations from other models?  
   Note: 问题询问的是模型对其他模型扰动的鲁棒性，没有具体指明是哪个文档或数据集中的模型，因此不依赖于特定上下文。
30. `type=none` `split=train_val`  
   Query: How does the visualization help to understand the relationship between the objects in the image?  
   Note: 问题询问的是可视化如何帮助理解图像中对象之间的关系，这是一个独立于具体图像的问题，不依赖于文档中的具体内容或局部指代。
31. `type=none` `split=train_val`  
   Query: What is the role of the Transformer encoder in this architecture?  
   Note: 问题询问Transformer encoder在特定架构中的作用，没有依赖具体的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
32. `type=none` `split=train_val`  
   Query: Which method has the lowest WER score?  
   Note: 问题询问具有最低WER（Word Error Rate）分数的方法，这是一个独立的问题，不依赖于任何特定的文档或上下文。
33. `type=none` `split=train_val`  
   Query: Which method has the highest BLEU score on the WMT14 En-De translation task?  
   Note: 问题明确指出了BLEU分数最高的方法，以及具体的翻译任务（WMT14 En-De），不依赖于任何特定文档或上下文信息。
34. `type=none` `split=train_val`  
   Query: Which method is better at predicting depth maps?  
   Note: 问题明确询问比较预测深度图的方法，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
35. `type=none` `split=train_val`  
   Query: What is the purpose of the Attention Module?  
   Note: 问题明确询问Attention Module的目的，不涉及任何特定文档或上下文，因此可以独立成立。
36. `type=none` `split=train_val`  
   Query: Which model performed the best on the Wiki dataset in terms of accuracy?  
   Note: 问题询问在Wiki数据集上表现最好的模型，这是一个具体且独立的问题，不依赖于任何特定的文档、表格或编号，因此可以独立成立。
37. `type=none` `split=train_val`  
   Query: Which domain adaptation method performs the best on average across all datasets?  
   Note: 问题询问的是平均表现最佳的域适应方法，不依赖于特定文档或数据集的局部信息，因此即使没有原始文档，问题本身仍然成立。
38. `type=none` `split=train_val`  
   Query: Which method appears to perform the best at clustering the data points?  
   Note: 问题询问的是数据点聚类的最佳方法，这是一个独立的问题，不依赖于任何特定的文档或上下文。
39. `type=none` `split=train_val`  
   Query: Which method performs the best at high SNRs?  
   Note: The query is specific and refers to a general concept ('high SNRs'), but it lacks context about the specific methods being compared. Without additional information, the query cannot be answered definitively. However, it does not explicit...
40. `type=none` `split=train_val`  
   Query: Which model performs best in terms of summarization?  
   Note: 问题询问的是在总结方面的最佳模型，没有具体指明依赖任何特定的文档或上下文，因此可以独立成立。
41. `type=none` `split=train_val`  
   Query: Which model has the highest accuracy?  
   Note: 问题询问最高准确率的模型，没有具体指明是哪个文档或数据集的模型，因此问题本身独立成立，不依赖原始文档。
42. `type=none` `split=train_val`  
   Query: Which model performs best on the MNLI task?  
   Note: 问题询问的是在MNLI任务上表现最好的模型，这是一个具体的问题，不依赖于特定的文档或上下文。
43. `type=none` `split=train_val`  
   Query: Which method produces the most accurate hand pose estimates?  
   Note: 问题询问的是关于手部姿态估计的准确性，这是一个具体的技术问题，不依赖于特定的文档或上下文。问题本身独立成立，不依赖原始文档中的局部指代。
44. `type=none` `split=train_val`  
   Query: Which method performs the best on average across all language pairs?  
   Note: 问题询问的是在所有语言对中平均表现最好的方法，没有依赖特定的文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
45. `type=none` `split=train_val`  
   Query: Which model and method combination achieves the best OOD detection performance on average across all OOD datasets?  
   Note: 问题询问的是模型和方法组合在所有OOD数据集上的平均OOD检测性能，不依赖于特定文档或数据集的局部信息，因此问题本身独立成立。
46. `type=none` `split=train_val`  
   Query: Which method has the highest log-likelihood?  
   Note: 问题询问最高对数似然的方法，没有提及任何特定的文档、表格或编号，因此可以独立于上下文理解。
47. `type=none` `split=train_val`  
   Query: Which model achieves the highest accuracy while using the least amount of FLOPs?  
   Note: 问题询问的是模型在特定条件下的性能比较，不依赖于特定文档或上下文中的具体模型，因此即使没有原始文档，问题本身仍然成立。
48. `type=none` `split=train_val`  
   Query: Which model performs best in terms of macro F1 score?  
   Note: 问题询问的是在宏观F1分数方面的最佳模型，这是一个独立的问题，不依赖于特定的文档或上下文。
49. `type=none` `split=train_val`  
   Query: Which knowledge distillation method performs the best for the ResNet-20 student model?  
   Note: 问题询问的是特定学生模型ResNet-20的最佳知识蒸馏方法，虽然需要特定知识背景，但问题本身不依赖于任何特定文档或上下文，因此可以独立成立。
50. `type=none` `split=train_val`  
   Query: Which method performs the best in terms of disentanglement quality on the MNIST dataset?  
   Note: 问题询问的是MNIST数据集上哪种方法在解耦质量方面表现最佳，不依赖于特定文档、表格或编号，因此即使没有原始材料，问题本身仍然成立。
51. `type=none` `split=train_val`  
   Query: Which method performs better when the dataset size is small?  
   Note: 问题询问的是在数据集较小的情况下哪种方法表现更好，这是一个独立于具体文档的问题，因为它不依赖于任何特定的文档内容或上下文。
52. `type=none` `split=train_val`  
   Query: What is the role of the segmentation network in the proposed method?  
   Note: 问题明确询问了“segmentation network”在“proposed method”中的作用，没有依赖具体的文档、表格或编号，因此可以独立成立。
53. `type=none` `split=train_val`  
   Query: What is the difference between the input images and the output images?  
   Note: The query is general and does not refer to any specific document, table, or figure. It is asking for a comparison between input and output images, which is a concept that can be understood independently of any particular context.
54. `type=none` `split=train_val`  
   Query: Which approach provides the most accurate trajectory predictions?  
   Note: 问题询问的是关于轨迹预测的准确性，没有提及任何特定的文档、表格或编号，因此可以独立于任何具体文档进行判断。
55. `type=none` `split=train_val`  
   Query: Which method has a higher attack success rate (ASR)?  
   Note: 问题询问的是攻击成功率的比较，没有具体的上下文依赖，如文档、表格或特定公司等，因此可以独立成立。
56. `type=none` `split=train_val`  
   Query: Which method performs best on the FLICKR30K dataset?  
   Note: 问题询问的是在FLICKR30K数据集上表现最好的方法，这是一个具体的问题，不依赖于任何特定的文档、表格或编号。即使没有原始文档，这个问题仍然有意义。
57. `type=none` `split=train_val`  
   Query: Which model performs the best on the CoNLL dataset?  
   Note: 问题询问的是在CoNLL数据集上表现最好的模型，这是一个独立的问题，不依赖于任何特定的文档或上下文。
58. `type=none` `split=train_val`  
   Query: Which model performs best on the FB15K-237 dataset?  
   Note: 问题询问的是在FB15K-237数据集上表现最好的模型，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
59. `type=none` `split=train_val`  
   Query: Which model performs best on the Synthetic dataset?  
   Note: 问题中的“Which model”和“Synthetic dataset”都是明确指代的，不依赖于特定文档的上下文。即使没有原始文档，这个问题仍然有意义，因为它询问的是在特定数据集上表现最好的模型，这是一个独立的问题。
60. `type=none` `split=train_val`  
   Query: Which method performed the best on the MUSIC dataset according to the AUC metric?  
   Note: 问题询问的是MUSIC数据集上根据AUC指标表现最好的方法，这个问题不依赖于具体的文档内容，因为它询问的是一个普遍的、可比较的指标。
61. `type=none` `split=train_val`  
   Query: Which method performs the best on the NYC-Taxi dataset in terms of RMSE?  
   Note: 问题询问的是在NYC-Taxi数据集上哪种方法在RMSE方面表现最佳，这是一个具体且独立的问题，不依赖于任何特定的文档或上下文。
62. `type=none` `split=train_val`  
   Query: Which method is the most accurate in predicting the ground truth?  
   Note: 问题询问的是预测真实值的最佳方法，这是一个独立于具体文档的问题，因为它不依赖于任何特定的文档内容或上下文。
63. `type=none` `split=train_val`  
   Query: What is the purpose of the convolutional layers in the CNN structure?  
   Note: 问题明确询问卷积层在CNN结构中的目的，不涉及任何特定文档或上下文，因此可以独立成立。
64. `type=none` `split=train_val`  
   Query: Which method performs the best on the YouTube-Objects dataset, and how much better is it than the second-best method?  
   Note: The query specifies a dataset and asks for the best-performing method and its relative performance compared to the second-best method. The question is context-independent as it does not rely on specific document-local references.
65. `type=none` `split=train_val`  
   Query: Which method has the lowest accuracy?  
   Note: 问题询问的是具有最低准确率的方法，这是一个独立的问题，不依赖于任何特定的文档或上下文。
66. `type=none` `split=train_val`  
   Query: Which method achieved the highest average accuracy on the PACS dataset?  
   Note: 问题询问的是在PACS数据集上平均准确率最高的方法，这是一个具体的问题，不依赖于任何特定的文档或上下文。
67. `type=none` `split=train_val`  
   Query: Which dataset and model combination resulted in the highest accuracy?  
   Note: The query is context-independent as it asks for a dataset and model combination that resulted in the highest accuracy, which does not depend on any specific document or local references. The question is universally applicable.
68. `type=none` `split=train_val`  
   Query: How do the images generated by Stable Diffusion and Structure Diffusion compare?  
   Note: 问题明确比较了两种图像生成技术，不依赖于特定文档或上下文中的具体图像，因此即使没有原始文档，问题本身仍然成立。
69. `type=none` `split=train_val`  
   Query: Which algorithm performs the best on the DBLP dataset?  
   Note: 问题询问的是在DBLP数据集上表现最好的算法，这是一个具体的问题，不依赖于任何特定的文档、表格或编号。即使没有原始文档，这个问题仍然有意义。
70. `type=none` `split=train_val`  
   Query: Which pruning method achieves the highest test accuracy for Wide ResNet-50 on ImageNet with the lowest number of parameters?  
   Note: 问题明确指出了比较的对象（pruning method）、评估标准（test accuracy）和约束条件（lowest number of parameters），不依赖于特定文档或上下文。
71. `type=none` `split=train_val`  
   Query: Which method performs the best on average across all tasks?  
   Note: The query is asking for an average performance across all tasks, which does not depend on any specific document or local references. It is a general question that can be answered without the context of a particular document.
72. `type=none` `split=train_val`  
   Query: Which algorithm performs the best on the double-pendulum task?  
   Note: 问题询问的是在双摆任务上表现最好的算法，这是一个具体的问题，不依赖于特定的文档或上下文。
73. `type=none` `split=train_val`  
   Query: What is the highest average precision (AP) achieved by the Faster R-CNN model with the ResNet-50 backbone on the MS COCO dataset at the 30% cycle?  
   Note: 问题中提到了具体的模型（Faster R-CNN）、骨干网络（ResNet-50）、数据集（MS COCO）和特定指标（30% cycle），但没有提到任何依赖文档的上下文信息。因此，即使没有原始文档，这个问题仍然可以成立。
74. `type=none` `split=train_val`  
   Query: Which prompt template has the highest mean accuracy?  
   Note: The query is asking for a comparison of prompt templates based on their mean accuracy. The question is independent of any specific document or context, as it is a general inquiry about performance metrics of prompt templates.
75. `type=none` `split=train_val`  
   Query: Which model performs the best on the Wikitext-2 dataset?  
   Note: 问题询问的是在Wikitext-2数据集上表现最好的模型，这是一个具体的问题，不依赖于特定的文档或上下文。
76. `type=none` `split=train_val`  
   Query: Which language has the highest average score across all tasks?  
   Note: 问题明确要求比较不同语言在所有任务中的平均分数，不依赖于特定文档或上下文信息，因此可以独立成立。
77. `type=none` `split=train_val`  
   Query: Which method achieved the highest mIoU on the ScanNet v2 test set?  
   Note: 问题询问的是在ScanNet v2测试集上实现最高mIoU的方法，这是一个具体的技术问题，不依赖于任何特定的文档或上下文。
78. `type=none` `split=train_val`  
   Query: Which method performed the best on the MSCOCO dataset?  
   Note: 问题询问在MSCOCO数据集上表现最好的方法，这是一个具体的问题，不依赖于任何特定的文档、表格或编号。即使没有原始文档，这个问题仍然有意义。
79. `type=none` `split=train_val`  
   Query: Which model performs best on the CoLA task?  
   Note: 问题询问的是在CoLA任务上表现最好的模型，这是一个具体的问题，不依赖于任何特定的文档或上下文。
80. `type=none` `split=train_val`  
   Query: Which attack has the highest success rate?  
   Note: 问题询问的是攻击的成功率，没有具体的上下文或文档依赖，因此可以独立成立。
81. `type=none` `split=train_val`  
   Query: Which optimization method performs best in terms of training loss?  
   Note: 问题询问的是关于优化方法在训练损失方面的性能比较，没有具体指向某个文档或表格中的内容，因此不依赖于特定上下文。
82. `type=none` `split=train_val`  
   Query: Which compression method has the highest PSNR?  
   Note: 问题询问的是压缩方法与PSNR之间的关系，这是一个普遍存在的科学问题，不依赖于特定的文档或上下文。
83. `type=none` `split=train_val`  
   Query: Which method performs the best on average across all three datasets?  
   Note: The query is context-independent as it asks for an average performance across multiple datasets without referencing any specific document, table, or figure. The question is clear and does not rely on local references within a document.
84. `type=none` `split=train_val`  
   Query: What is the task that is being illustrated in the figure?  
   Note: 问题直接询问图中展示的任务，不涉及任何文档或表格的局部指代，因此即使没有原始文档，问题本身仍然成立。
85. `type=none` `split=train_val`  
   Query: How do the results of our method compare to the results of other methods?  
   Note: 问题询问的是方法结果之间的比较，不依赖于特定的文档或上下文，因此即使没有原始文档，问题本身仍然成立。
86. `type=none` `split=train_val`  
   Query: What is the difference between a fully connected network and a convolutional network?  
   Note: 问题明确比较了两种网络类型，不依赖于任何特定文档或上下文信息，因此可以独立成立。
87. `type=none` `split=train_val`  
   Query: What is the purpose of the Attention Distribution?  
   Note: 问题明确询问了Attention Distribution的目的，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
88. `type=none` `split=train_val`  
   Query: What is the relationship between the head and tail entities in a knowledge graph?  
   Note: 问题明确询问知识图谱中头尾实体的关系，不涉及任何特定文档或上下文，因此可以独立成立。
89. `type=none` `split=train_val`  
   Query: Which algorithm performs the best on the Yahoo dataset for navigational queries?  
   Note: 问题询问的是在Yahoo数据集上对导航查询表现最好的算法，这是一个具体的问题，不依赖于特定的文档、表格或编号，因此可以独立成立。
90. `type=none` `split=train_val`  
   Query: Which metric or model has the highest correlation with GPT2tiny at the end of training?  
   Note: 问题询问与GPT2tiny在训练结束时的最高相关性的指标或模型，不依赖于特定文档中的内容，因此是一个独立成立的问题。
91. `type=none` `split=train_val`  
   Query: Which condition had the highest proportion correct for the 2AFC task?  
   Note: 问题询问的是2AFC任务中正确率最高的条件，这是一个具体的问题，不依赖于任何特定的文档或上下文。
92. `type=none` `split=train_val`  
   Query: How does the bidirectional training of FlowNet work?  
   Note: 问题明确询问了FlowNet的双向训练机制，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。
93. `type=none` `split=train_val`  
   Query: How does FedDF compare to the averaged model in terms of decision boundaries?  
   Note: 问题明确比较了两个模型（FedDF和averaged model）在决策边界方面的差异，不依赖于特定文档或上下文信息，因此可以独立成立。
94. `type=none` `split=train_val`  
   Query: Which method performs best in terms of mIoU when used with Aug-based frame selection?  
   Note: 问题询问的是关于Aug-based frame selection在不同方法中的mIoU表现，不依赖于特定文档或上下文中的具体方法或数据，因此即使没有原始文档，问题本身仍然成立。
95. `type=none` `split=train_val`  
   Query: What is the relationship between the number of faces in an image and the performance of the global contextual bandit and per-module contextual bandit algorithms?  
   Note: 问题涉及图像中面部数量与两种算法性能之间的关系，讨论对象明确，不依赖于特定文档或上下文。
96. `type=none` `split=train_val`  
   Query: Which network architecture has the lowest word error rate (WER)?  
   Note: 问题询问具有最低词错误率（WER）的网络架构，这是一个具体的技术问题，不依赖于特定文档或上下文。
97. `type=none` `split=train_val`  
   Query: What is the role of the discriminator in the Causal InfoGAN framework?  
   Note: 问题明确指出了Causal InfoGAN框架中的discriminator，没有依赖文档中的局部指代，因此问题本身独立成立。
98. `type=none` `split=train_val`  
   Query: What is the effect of using different types of triggers on the accuracy and attack success rate of a single-shot attack on CIFAR-10?  
   Note: 问题明确指出了要讨论的主题（不同类型的触发器对CIFAR-10单次攻击的准确性和攻击成功率的影响），不依赖于特定文档或上下文中的局部指代。这是一个独立成立的问题。
99. `type=none` `split=train_val`  
   Query: How does the performance of the textless node embedding vary with the dimension of Zu on the DBLP dataset?  
   Note: 问题明确指出了比较对象（textless node embedding）和变量（dimension of Zu），以及数据集（DBLP dataset），不依赖于特定文档或上下文信息。
100. `type=none` `split=train_val`  
   Query: Which method appears to be the most efficient in terms of converging to the true value of lnZ?  
   Note: 问题询问关于收敛到lnZ真实值的最有效方法，没有依赖特定的文档、表格或编号，因此即使没有原始文档，问题本身仍然成立。

</details>

<details>
<summary>未通过样本（均匀抽样，展示 12 条）</summary>

1. `type=specific_document_reference` `split=n/a`  
   Query: Which method has the best performance on the dataset of Hu et al. [6]?  
   Note: 问题中明确提到了Hu et al. [6]的dataset，这是一个具体的文献引用，因此问题依赖于原始文档中的特定内容，无法独立成立。
2. `type=abstract_concept` `split=n/a`  
   Query: Which model performs the best on the entire test set?  
   Note: 问题中的“model”和“test set”是明确的概念，但“the best”的判断依赖于具体的测试结果，这通常需要参考原始文档中的数据。因此，问题本身在缺乏具体数据的情况下不独立成立。
3. `type=dataset_reference` `split=n/a`  
   Query: Which method achieved the highest PSNR score on the benchmark dataset?  
   Note: 问题依赖于“benchmark dataset”这一特定数据集，没有提供具体数据集的上下文，因此问题本身不独立成立。
4. `type=dataset_reference` `split=n/a`  
   Query: Which method achieved the best performance on the KITTI 2015 dataset?  
   Note: 问题依赖于KITTI 2015数据集，这是一个具体的文档和年份，因此问题本身无法独立成立。
5. `type=implicit_subject` `split=n/a`  
   Query: Which model performs better in terms of KL divergence?  
   Note: 问题中的‘Which model’指代不明确，需要依赖上下文中的具体模型信息。‘KL divergence’是一个专业术语，但问题本身不依赖于文档中的具体内容，因此可以认为问题在理论上独立成立，但实际操作中无法回答，因为没有具体模型信息。
6. `type=table_reference` `split=n/a`  
   Query: Which method consistently performs the best according to the table?  
   Note: 问题中的‘the table’指代明确，但未指明具体是哪个文档中的表格，因此需要依赖原始文档才能确定所指对象。
7. `type=dataset_reference` `split=n/a`  
   Query: Which method achieved the best performance on the Office-Home dataset?  
   Note: 问题依赖于Office-Home数据集这一特定上下文，没有提供足够的信息来确定是哪个方法，因此问题本身不独立成立。
8. `type=figure_reference` `split=n/a`  
   Query: Which of the methods shown in the figure produces the most accurate results?  
   Note: 问题中的“figure”指代一个图表，但没有提供具体的图表编号或描述，因此无法确定问题所指的具体图表。这表明问题依赖于原始文档中的具体内容。
9. `type=metric_reference` `split=n/a`  
   Query: Which algorithm performed the best according to the F1 score?  
   Note: 问题依赖于“F1 score”这一指标，但没有明确指出是哪个文档或数据集的F1分数，因此问题本身不独立成立。
10. `type=dataset_reference` `split=n/a`  
   Query: Which model performed the best on the English OntoNotes 5.0 dataset?  
   Note: 问题依赖于“English OntoNotes 5.0 dataset”这一特定数据集，没有提供足够的信息来确定是哪个模型，因此问题本身不独立成立。
11. `type=dataset_and_parameters_reference` `split=n/a`  
   Query: Which model performs the best on the ETTm1 dataset with a forecast window of H = 1?  
   Note: 问题依赖于ETTm1数据集和预测窗口H = 1的具体信息，这些信息必须来自原始文档，因此问题本身不独立成立。
12. `type=figure_reference` `split=n/a`  
   Query: Which of the methods shown in the figure is the most effective at generating adversarial examples that are visually similar to the original image?  
   Note: 问题中明确提到了“figure”，这是一个局部指代，依赖于原始文档中的具体内容。没有这个图，问题本身无法成立。

</details>

