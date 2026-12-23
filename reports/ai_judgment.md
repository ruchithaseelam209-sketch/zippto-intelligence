# AI JUDGMENT AND VALIDATION REPORT

## 1. How AI Was Used

AI was used as an analytical assistant during the development of Zippto Intelligence. Its contributions included:

- Helping structure the analysis workflow and translate business requirements into measurable analytical tasks.
- Assisting with Python and Pandas implementation, debugging, and code-review reasoning.
- Explaining statistical methods used to evaluate the randomized free-delivery experiment.
- Helping interpret unit economics, customer behaviour, city-level performance, and experiment results.
- Supporting the development and refinement of business reports and dashboard presentation.
- Helping identify validation requirements and potential inconsistencies.

AI was used to support analytical work, not as an independent source of truth.

## 2. Independent Verification

Important outputs were checked against the underlying project data and generated analytical artifacts.

Verification included:

- Comparing raw and cleaned row counts and reconciling data-quality exclusions.
- Checking timestamp handling and the IST definition of the midnight-to-4 AM period.
- Recalculating contribution economics using documented revenue, rider, packaging, and fixed-cost assumptions.
- Checking experiment group sizes, assigned-user denominators, and zero-order user inclusion.
- Validating statistical results, confidence intervals, p-values, and multiple-testing corrections.
- Comparing dashboard figures with the generated business results.
- Running structural and numerical validation scripts before accepting report outputs.

Business conclusions were accepted only when supported by reproducible calculations and consistent evidence.

## 3. Actual AI Errors Identified and Corrected

### Example 1: Incorrect JSON key assumption

During statistical validation, AI initially assumed that the multiple-testing results were stored under a JSON key named `multiple_testing`.

Inspection of the actual generated JSON showed that the correct key was `holm_multiple_testing`.

The validation logic was corrected to use the real structure. The checks then confirmed eight tests in the Holm correction family, seven significant findings remaining significant, and conversion remaining statistically insignificant.

**Lesson:** AI-generated validation code must be checked against the actual data structure rather than relying on assumed field names.

### Example 2: Incorrect assumption about the business-answer structure

AI initially assumed that the 12 business answers were available under a top-level JSON key named `business_answers`.

Inspection showed that the consolidated 12-question answer table was in `reports/business_answers.md`, not under that assumed JSON key.

The validation approach was corrected to inspect the Markdown report directly. All 12 numbered questions and their answer rows were structurally verified.

**Lesson:** The actual report format and source of truth must be inspected before writing automated validation checks.

## 4. Analytical Judgment

The free-delivery experiment illustrates why business judgment matters beyond statistical significance.

Free delivery increased night orders per assigned user by 14.85%, but reduced variable contribution per assigned user by 30.96%. The increase in order frequency therefore did not establish that the intervention was economically beneficial.

The analysis also found no statistically significant difference in conversion or mean customer-level AOV among purchasers. The AOV comparison was treated as exploratory because it conditions on purchasing.

Weekly treatment effects changed over time. A novelty effect was considered a possible interpretation, not a proven cause.

Consequently, the recommendation was not to approve a broad night-time free-delivery rollout. The decision prioritised sustainable contribution rather than order volume alone.

## 5. Limitations and Responsible Use

- AI can make incorrect assumptions about file structures, field names, or analytical requirements.
- AI-generated code and explanations require execution, inspection, and independent validation.
- Statistical significance does not automatically establish commercial importance or causality.
- Observational patterns should not be presented as proven causal explanations.
- Business recommendations must reflect the actual cost model, experiment design, and limitations of the available data.

## 6. Final Assessment

AI improved development speed and supported analytical reasoning, debugging, documentation, and interpretation. However, its outputs were treated as proposals requiring verification.

The final reported results and business recommendations were retained only after checking the underlying calculations, source artifacts, and validation outputs.

**Principle followed: AI-assisted analysis, independently verified evidence, and human-reviewed business judgment.**


## 7. Ask Your Data: Implementation and AI Disclosure

The Ask Your Data feature uses deterministic, rule-based intent
classification. It does not send user questions to a live Large
Language Model (LLM) to generate answers.

The implementation identifies supported question patterns and maps
them to predefined analytical intents. Answers are retrieved from
validated business results and calculated analytical outputs rather
than being invented by a generative model.

This design provides several advantages:

- Predictable and reproducible responses for supported questions.
- Traceability to the underlying analytical metrics.
- Reduced risk of unsupported numerical claims.
- No dependence on live LLM availability for this feature.

The feature has been tested using a dedicated intent-validation suite.
Unsupported or ambiguous questions should not be treated as verified
business conclusions.

AI assistance during project development is distinct from the
runtime implementation of Ask Your Data. The project therefore
does not claim that this feature is a live generative-AI chatbot.
