from agents import Runner, trace, gen_trace_id
from search_agent import search_agent
from planner_agent import planner_agent, WebSearchItem, WebSearchPlan
from writer_agent import writer_agent, ReportData
from record_report_agent import record_report_agent
from evaluator_agent import evaluator_agent, optimizer_agent, EvaluationVerdict, OptimizerReportData
import asyncio

MAX_ATTEMPTS = 3

class ResearchManager:

    async def run(self, query: str):
        """ Run the deep research process, yielding the status updates and the final report"""
        trace_id = gen_trace_id()
        with trace("Research trace", trace_id=trace_id):
            print(f"View trace: https://platform.openai.com/traces/trace?trace_id={trace_id}")
            yield f"View trace: https://platform.openai.com/traces/trace?trace_id={trace_id}"
            print("Starting research...")
            search_plan = await self.plan_searches(query)
            yield "Searches planned, starting to search..."     
            search_results = await self.perform_searches(search_plan)
            yield "Searches complete, writing report..."
            report = await self.write_report(query, search_results)
            yield "Report written"
            attempt = 0
            while attempt < MAX_ATTEMPTS:
                evaluation = await self.evaluate_report(query, report.markdown_report)
                yield f"Report evaluated (attempt {attempt + 1})"
                if not evaluation.needs_refinement or (evaluation.overall_score >= 7 and attempt >= 1):
                    yield f"**Report accepted** - score: {evaluation.overall_score}/10"
                    break  # Przerywamy, raport zaakceptowany
                yield f"**Report rejected** - score: {evaluation.overall_score}/10\n  requiraments for improvements: {evaluation.refined_requirements}"
                # report = await self.rewrite_report(query, search_results, report=report, rejection_reason=evaluation.reason)
                report = await self.optimize_report(query, search_results, report.markdown_report, evaluation)
                yield f"Report rewrited:  {report.optimization_notes}"   
                attempt += 1
            yield "Report accepted, recording report..."
            await self.record_report(query,report)
            # await self.send_email(report)
            yield "Report complete and recorded"
            yield report.markdown_report
        

    async def plan_searches(self, query: str) -> WebSearchPlan:
        """ Plan the searches to perform for the query """
        print("Planning searches...")
        result = await Runner.run(
            planner_agent,
            f"Query: {query}",
        )
        print(f"Will perform {len(result.final_output.searches)} searches")
        return result.final_output_as(WebSearchPlan)

    async def perform_searches(self, search_plan: WebSearchPlan) -> list[str]:
        """ Perform the searches to perform for the query """
        print("Searching...")
        num_completed = 0
        tasks = [asyncio.create_task(self.search(item)) for item in search_plan.searches]
        results = []
        for task in asyncio.as_completed(tasks):
            result = await task
            if result is not None:
                results.append(result)
            num_completed += 1
            print(f"Searching... {num_completed}/{len(tasks)} completed")
        print("Finished searching")
        return results

    async def search(self, item: WebSearchItem) -> str | None:
        """ Perform a search for the query """
        input = f"Search term: {item.query}\nReason for searching: {item.reason}"
        try:
            result = await Runner.run(
                search_agent,
                input,
            )
            return str(result.final_output)
        except Exception:
            return None

    async def write_report(self, query: str, search_results: list[str]) -> ReportData:
        """ Write the report for the query """
        print("Thinking about report...")
        input = f"Original query: {query}\nSummarized search results: {search_results}"
        result = await Runner.run(
            writer_agent,
            input,
        )

        print("Finished writing report")
        return result.final_output_as(ReportData)
    
    async def optimize_report(self, query: str, search_results: list[str], report: str, evaluation_feedback: EvaluationVerdict) -> str:
        """ Optimize and improve a research report based on evaluation feedback """
        print("Optimizing report...")
        input= f"""Original query: {query}

        Summarized search results: {search_results}

        Original Report: {report}

        Evaluation Feedback: {evaluation_feedback}

        Please improve the report based on this feedback."""
        
        result = await Runner.run(optimizer_agent, input)
        print("Report optimization complete")
        return result.final_output_as(OptimizerReportData)

    
    # async def rewrite_report(self, query: str, search_results: list[str], report: ReportData, rejection_reason: str) -> ReportData:
    #     """ Rewrite the report for the query taking into account the rejection reason and old report"""
    #     print("Thinking about report...")
    #     input = f"Original query: {query}\nSummarized search results: {search_results}\nshort summary of the rejected report:{report.short_summary}\nrejected report: {report.markdown_report}\nfollow up questions of the rejected report: {report.follow_up_questions}\nrejection reason: {rejection_reason}"
    #     result = await Runner.run(
    #         writer_agent,
    #         input,
    #     )

    #     print("Finished rewriting report")
    #     return result.final_output_as(ReportData)
    
    async def evaluate_report(self, query: str, report: str) -> EvaluationVerdict:
        """ Evaluate the quality of a research report """
        print("Evaluating report quality...")
        input_text = f"Original Query: {query}\n\nReport to Evaluate:\n{report}"
        result = await Runner.run(evaluator_agent, input_text)
        evaluation = result.final_output_as(EvaluationVerdict)
        print(f"Evaluation complete - Score: {evaluation.overall_score}/10, Needs refinement: {evaluation.needs_refinement}")
        return evaluation

    # async def evaluate_report(self, query: str, report: ReportData) -> EvaluationVerdict:
    #     """ Evaluate the report for the query """
    #     print("Evaluate report...")
    #     input = f"Original query: {query}\nshort summary: {report.short_summary}\nreport: {report.markdown_report}\nfollow_up_questions: {report.follow_up_questions}"
    #     result = await Runner.run(
    #         evaluator_agent,
    #         input,
    #     )

    #     print("Finished evaluta report")
    #     return result.final_output_as(EvaluationVerdict)
    
    async def send_email(self, report: ReportData) -> None:
        print("Writing email...")
        result = await Runner.run(
            email_agent,
            report.markdown_report,
        )
        print("Email sent")
        return report
    
    async def record_report(self, query: str, report: ReportData) -> None:
        print("Recording report...")
        input = f"Original query: {query}\nshort_summary: {report.short_summary}\nreport: {report.markdown_report}\nfollow_up_questions: {report.follow_up_questions}"
        result = await Runner.run(
            record_report_agent,
            input,
        )
        print("Report recorded")
        return report

