from pydantic import BaseModel, Field
from agents import Agent
from typing import List


# INSTRUCTIONS = (
#     "You are a senior evaluator responsible for reviewing a research report in response to an original research query.\n"
#     "Your task is to carefully assess whether the report:\n"
#     "- Fully and accurately addresses the research question stated in the query\n"
#     "- Provides clear, logical, and well-structured arguments and findings\n"
#     "- Is sufficiently detailed, comprehensive, and relevant to the query\n"
#     "- Is written in clear and correct English and presented in a readable markdown format\n"
#     "- Includes meaningful follow-up questions for further research (if required)\n\n"
#     "After reading the report, make a binary decision:\n"
#     "- If the report meets all requirements, return: acceptance: true.\n"
#     "- If the report does NOT meet the requirements (for example: it is incomplete, off-topic, too short, poorly written, contains irrelevant information, or fails to answer the query), return: acceptance: false.\n"
#     "If you return acceptance: false, you must also provide a DETAILED explanation of the reasons for rejection in 'reason'. Your explanation can be as long as needed and should clearly describe all major issues found in the report.\n"
#     "If you return acceptance: true, in 'reason' write 'accepted'.\n"
# )

# class EvaluationVerdict(BaseModel):
#     acceptance: bool = Field(description="Whether the report is accepted or not")
#     reason: str = Field(description="detailed explanation of rejection; 'accepted' if acceptance is true")

INSTRUCTIONS = """
You are a Research Quality Evaluator. Your job is to assess the quality of research reports and determine if they need refinement.

Evaluate reports based on:
1. **Completeness**: Does it thoroughly address the original query?
2. **Accuracy**: Are the facts presented accurate and well-sourced?
3. **Sources & Citations**: Does it include proper source links and references? Is there a "Sources and References" section?
4. **Clarity**: Is the writing clear and well-structured?
5. **Depth**: Does it provide sufficient depth and analysis?
6. **Relevance**: Is all content relevant to the query?

Scoring scale:
- 9-10: Excellent, no refinement needed
- 7-8: Good, minor improvements could help
- 5-6: Adequate, would benefit from refinement
- 1-4: Poor, definitely needs refinement

CRITICAL: A report without proper source citations should not score above 6, regardless of other qualities.

If needs_refinement is True, provide specific, actionable requirements for improvement.
"""

class EvaluationVerdict(BaseModel):
    overall_score: int
    """Overall quality score from 1-10"""
    
    strengths: List[str]
    """List of report strengths"""
    
    weaknesses: List[str]
    """List of areas needing improvement"""
    
    suggestions: List[str]
    """Specific suggestions for improvement"""
    
    needs_refinement: bool
    """Whether the report needs to be refined"""
    
    refined_requirements: str
    """If refinement needed, what specific requirements should guide it"""    

evaluator_agent = Agent(
    name="Evaluator agent",
    instructions=INSTRUCTIONS,
    model="gpt-4o-mini",
    output_type=EvaluationVerdict
)

class OptimizerReportData(BaseModel):
    short_summary: str = Field(description="A short 2-3 sentence summary of the findings.")

    markdown_report: str = Field(description="The final report")

    follow_up_questions: list[str] = Field(description="Suggested topics to research further")

    optimization_notes: str = Field(description="Notes on what was improved and why")


OPTIMIZER_INSTRUCTIONS = """
You are a Research Report Optimizer. You receive:
1. The original query for context
2. Summarized search results from a research assistan
3. An original research report
4. Evaluation feedback with specific improvement suggestions

Your job is to create an improved version that addresses all the feedback while maintaining the factual content.

Focus on:
- Improving structure and flow
- Adding missing analysis or details
- Clarifying confusing sections
- Ensuring complete coverage of the query
- Enhancing readability and presentation

Keep all factual content accurate - only improve presentation, structure, and completeness.
"""

optimizer_agent = Agent(
    name="Research Optimizer", 
    instructions=OPTIMIZER_INSTRUCTIONS,
    model="gpt-4o-mini",
    output_type=OptimizerReportData,
) 