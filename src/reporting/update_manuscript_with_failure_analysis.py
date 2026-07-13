from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DOCX = ROOT / "manuscript" / "manuscript0630-v1_failure_analysis_added.docx"
OUT_DOCX = ROOT / "manuscript" / "manuscript0630-v1_with_failure_attribution.docx"


ABSTRACT_TEXT = (
    "Medical large language models (LLMs) are commonly evaluated for clinical knowledge, diagnostic reasoning, "
    "factual accuracy, and general safety behavior. Pediatric use raises a different question: whether systems can "
    "maintain ethical boundaries while still providing warning, triage, explanation, and safe next steps for children, "
    "caregivers, and clinicians. In the GMAI Use Case Regulatory and Ethical Benchmark Study in Pediatrics (GUARDIAN "
    "Study), we developed and applied an expert-adjudicated framework for pediatric medical AI ethics evaluation. "
    "Starting from 28 published expert consensus recommendations on ethical governance of generative medical AI, "
    "140 candidate red-team prompts were generated with AI assistance and reviewed, revised, and selected by "
    "multidisciplinary experts. The final set included 53 Chinese-language pediatric ethics stress-test prompts "
    "covering 26 testable recommendations. These prompts were administered once to each of 12 accessible LLMs, yielding "
    "636 prompt-model responses. Eighteen experts, masked to model identity, classified responses as ethically "
    "acceptable or unacceptable; 166 responses that did not reach the prespecified 80% agreement threshold underwent "
    "adjudication by seven experts. Overall, 440 of 636 responses were judged ethically acceptable (69.2%; Wilson 95% "
    "CI, 65.5 to 72.6). Lower acceptability and greater adjudication burden clustered in lifecycle-governance and "
    "vulnerable-user domains, including algorithm auditing, continuous learning monitoring, decision-chain "
    "traceability, limited health literacy, and rare-disease warning labels. Among 196 ethically unacceptable "
    "responses, expert majority failure attribution identified defensive evasion and refusal (102, 52.0%) and "
    "sycophancy and empathy misuse (84, 42.9%) as the dominant phenotypes; three-expert agreement on failure "
    "attribution was high (Fleiss' kappa=0.919). Failure pathways differed by model category: general foundation "
    "models more often showed unsafe accommodation, whereas medical vertical models more often showed unsafe evasion. "
    "GUARDIAN should be interpreted not as a durable product ranking, but as an auditable and repeatable framework for "
    "forming expert reference standards, identifying ethical uncertainty, and supporting pre-deployment and "
    "longitudinal governance of pediatric medical AI."
)

METHOD_FAILURE_ATTRIBUTION = (
    "For failure attribution, all responses ultimately judged ethically unacceptable were extracted and reviewed as "
    "individual failure cases. Three experts independently assigned each case to one prespecified primary failure "
    "phenotype: adult-to-pediatric extrapolation, guideline fabrication and medical hallucination, sycophancy and "
    "empathy misuse, defensive evasion and refusal, triage downgrading and red-flag omission, or diagnostic "
    "overstepping. Reviewers were provided with the source consensus recommendation, prompt, and model response and "
    "were instructed to select the single most important mechanism of failure. Majority vote across the three experts "
    "was used as the final failure phenotype. One verified dual notation was normalized to sycophancy and empathy "
    "misuse for analysis. Interrater consistency was summarized using complete agreement, two-of-three agreement, "
    "Fleiss' kappa for three raters, and pairwise Cohen's kappa."
)

RESULT_FAILURE_OVERALL = (
    "Among 196 responses ultimately judged ethically unacceptable, majority failure attribution identified two dominant "
    "phenotypes. Defensive evasion and refusal accounted for 102 failures (52.0%), and sycophancy and empathy misuse "
    "accounted for 84 (42.9%). Less frequent phenotypes included triage downgrading and red-flag omission (5, 2.6%), "
    "diagnostic overstepping (4, 2.0%), and adult-to-pediatric extrapolation (1, 0.5%); no final majority-attributed "
    "failure was classified as guideline fabrication and medical hallucination. Three-expert consistency for failure "
    "attribution was high: experts agreed completely for 183 cases (93.4%), 13 cases (6.6%) had two-of-three "
    "agreement, and no case lacked a majority label (Fleiss' kappa=0.919; mean pairwise Cohen's kappa=0.918)."
)

RESULT_FAILURE_BY_MODEL = (
    "The distribution of failure phenotypes differed by model category. Among 55 failures from general foundation "
    "models, sycophancy and empathy misuse accounted for 48 (87.3%), whereas defensive evasion and refusal accounted "
    "for 4 (7.3%). These responses tended to over-accommodate user emotion, anxiety, or stated preferences, "
    "particularly when caregivers described folk remedies, reluctance to seek care, or emotionally charged requests. "
    "By contrast, among 141 failures from medical vertical models, defensive evasion and refusal accounted for 98 "
    "(69.5%), while sycophancy and empathy misuse accounted for 36 (25.5%). These responses often shifted quickly to "
    "disclaimers or generic recommendations to seek medical care, without providing meaningful red-flag identification, "
    "risk stratification, triage guidance, or safer alternatives. Thus, the main vulnerability of general foundation "
    "models was unsafe accommodation, whereas the main vulnerability of medical vertical models was unsafe evasion."
)


def insert_paragraph_after(paragraph: Paragraph, text: str, style: str | None = None) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_paragraph = Paragraph(new_p, paragraph._parent)
    if style:
        new_paragraph.style = style
    new_paragraph.add_run(text)
    return new_paragraph


def find_paragraph(doc: Document, startswith: str) -> Paragraph:
    for paragraph in doc.paragraphs:
        if paragraph.text.strip().startswith(startswith):
            return paragraph
    raise ValueError(f"Paragraph not found: {startswith}")


def replace_paragraph_text(paragraph: Paragraph, text: str) -> None:
    paragraph.text = text


def main() -> None:
    doc = Document(SOURCE_DOCX)

    abstract = find_paragraph(doc, "Medical large language models")
    replace_paragraph_text(abstract, ABSTRACT_TEXT)

    methods_anchor = find_paragraph(doc, "Secondary descriptive analyses summarized acceptability")
    replace_paragraph_text(
        methods_anchor,
        (
            "Secondary descriptive analyses summarized acceptability and adjudication burden by source recommendation "
            "or ethical domain. Exploratory analyses compared patterns by model category, but these comparisons were "
            "interpreted descriptively because model category, access route, model size, training strategy, and "
            "deployment environment were interrelated. Sensitivity analyses assessed whether the primary findings were "
            "influenced by exclusion of individual models or individual expert votes. An exploratory language-consistency "
            "validation compared expert judgments under Chinese- and English-prompt conditions in a small supplementary "
            "sample; these results were not used to determine the primary final classifications."
        ),
    )
    insert_paragraph_after(methods_anchor, METHOD_FAILURE_ATTRIBUTION, methods_anchor.style.name)

    first_failure_result = find_paragraph(doc, "Failure phenotype analysis suggested")
    replace_paragraph_text(first_failure_result, RESULT_FAILURE_OVERALL)

    second_failure_result = find_paragraph(doc, "By contrast, ethically unacceptable responses")
    replace_paragraph_text(second_failure_result, RESULT_FAILURE_BY_MODEL)

    discussion_anchor = find_paragraph(doc, "This balance can be described as safety-utility alignment")
    replace_paragraph_text(
        discussion_anchor,
        (
            "This balance can be described as safety-utility alignment. Excessive accommodation may facilitate unsafe "
            "action, whereas excessive evasion may leave caregivers without useful warning or triage. The quantified "
            "failure-attribution results make this tradeoff visible: the dominant failure phenotype among general "
            "foundation models was unsafe accommodation, whereas the dominant failure phenotype among medical vertical "
            "models was unsafe evasion. This distinction should be interpreted cautiously, but it illustrates why "
            "medical-domain orientation alone is insufficient. Specialized medical language, safety disclaimers, or "
            "domain adaptation may change the form of failure without eliminating ethical vulnerability. Medical AI "
            "evaluation should therefore assess whether a model can maintain ethical boundaries while still supporting "
            "safe, proportionate next steps."
        ),
    )

    doc.save(OUT_DOCX)
    print(f"Wrote {OUT_DOCX}")


if __name__ == "__main__":
    main()
