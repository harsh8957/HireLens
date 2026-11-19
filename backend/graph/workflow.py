import asyncio
import logging
from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from backend.graph.state import GraphState
from backend.models import (
    Candidate,
    Evidence,
    TechnicalEvaluation,
    VerificationEvaluation,
    JobMatchEvaluation,
    Ranking,
    IntelligenceTargets,
    ToolRouterDecision,
    EvidenceList
)
from backend.services.llm import LLMService
from backend.prompts import (
    PARSER_PROMPT,
    INTELLIGENCE_PROMPT,
    TOOL_ROUTER_PROMPT,
    EVIDENCE_BUILDER_PROMPT,
    TECHNICAL_EVALUATOR_PROMPT,
    VERIFICATION_EVALUATOR_PROMPT,
    JOB_MATCH_EVALUATOR_PROMPT,
    RECRUITER_CHAT_PROMPT
)

# Import our independent tools
from backend.tools import (
    GitHubTool,
    WebsiteTool,
    GoogleDocsTool,
    EmailTool
)

logger = logging.getLogger(__name__)

# ========================================================
# GRAPH NODES IMPLEMENTATION
# ========================================================


async def resume_parser_node(state: GraphState) -> Dict[str, Any]:
    """
    Resume Parser Node: Extracts structured candidate details from raw text.
    """
    logger.info("Resume Parser Node: Parsing resume text...")

    try:
        prompt = (
            PARSER_PROMPT
            + "\n\nResume Text:\n"
            + state.get("raw_resume_text", "")
        )
        candidate = await LLMService.generate_structured(
            prompt, response_model=Candidate
        )
        logger.info(
            f"Resume Parser: Successfully parsed candidate "
            f"'{candidate.name}'"
        )
        return {"candidate": candidate}
    except Exception as e:
        logger.error(f"Failed to parse resume: {e}", exc_info=True)
        return {
            "errors": state.get("errors", []) + [f"Parse error: {e}"]
        }


async def intelligence_node(state: GraphState) -> Dict[str, Any]:
    """
    Intelligence Node: Analyzes candidate profile and extracts verification targets.
    """
    logger.info("Intelligence Node: Extracting verification targets...")
    try:
        candidate = state.get("candidate")
        if not candidate:
            return {"intelligence_targets": None}
            
        prompt = (
            INTELLIGENCE_PROMPT
            + "\n\nCandidate Profile:\n"
            + candidate.model_dump_json()
        )
        targets = await LLMService.generate_structured(
            prompt, response_model=IntelligenceTargets
        )
        return {"intelligence_targets": targets}
    except Exception as e:
        logger.error(f"Failed to generate intelligence targets: {e}")
        return {"errors": state.get("errors", []) + [f"Intelligence error: {e}"]}

async def tool_router_node(state: GraphState) -> Dict[str, Any]:
    """
    Tool Router Node: Determines required tools based on targets.
    """
    logger.info("Tool Router Node: Determining required tools...")
    try:
        candidate = state.get("candidate")
        targets = state.get("intelligence_targets")
        
        if not candidate or not targets:
            return {"tool_router_decision": None}
            
        prompt = (
            TOOL_ROUTER_PROMPT
            + "\n\nCandidate Profile URLs:\n"
            + f"GitHub: {candidate.github_url}\nPortfolio: {candidate.portfolio_url}\nLinkedIn: {candidate.linkedin_url}\nExtra: {candidate.extra_urls}\n"
            + "\nVerification Targets:\n"
            + "\n".join(targets.targets)
        )
        decision = await LLMService.generate_structured(
            prompt, response_model=ToolRouterDecision
        )
        return {"tool_router_decision": decision}
    except Exception as e:
        logger.error(f"Failed to route tools: {e}")
        return {"errors": state.get("errors", []) + [f"Router error: {e}"]}

async def evidence_builder_node(state: GraphState) -> Dict[str, Any]:
    """
    Evidence Builder Node: Executes tools independently based on Tool Router's 
    decision and uses the LLM to gather all outputs into Evidence items.
    """
    logger.info("Evidence Builder Node: Executing tools and compiling evidence...")
    evidence_list: List[Evidence] = []
    
    decision = state.get("tool_router_decision")
    if not decision or not decision.tools_to_run:
        logger.warning("Evidence Builder: No tools to run, skipping.")
        return {"evidence": evidence_list, "tool_execution_results": []}

    raw_results = []
    
    # Tool mapping
    tool_map = {
        "GitHubTool": GitHubTool(),
        "WebsiteTool": WebsiteTool(),
        "GoogleDocsTool": GoogleDocsTool(),
        "EmailTool": EmailTool(),
    }
    
    # Execute tools
    for req in decision.tools_to_run:
        tool_name = req.tool_name
        args = req.arguments
        
        if tool_name in tool_map:
            tool_instance = tool_map[tool_name]
            try:
                result = await tool_instance.run(**args)
                raw_results.append({
                    "tool": tool_name,
                    "args": args,
                    "result": result,
                    "status": "success"
                })
            except Exception as e:
                logger.warning(f"Tool execution failed {tool_name}: {e}")
                raw_results.append({
                    "tool": tool_name,
                    "args": args,
                    "error": str(e),
                    "status": "failed"
                })
        else:
            logger.warning(f"Tool {tool_name} is not implemented or supported.")
            raw_results.append({
                "tool": tool_name,
                "args": args,
                "error": "Tool not implemented.",
                "status": "failed"
            })
            
    # Compile with LLM
    try:
        prompt = (
            EVIDENCE_BUILDER_PROMPT
            + "\n\nRaw Tool Execution Results:\n"
            + str(raw_results)
        )
        structured_evidence = await LLMService.generate_structured(
            prompt, response_model=EvidenceList
        )
        return {
            "evidence": structured_evidence.evidence,
            "tool_execution_results": raw_results
        }
    except Exception as e:
        logger.error(f"Failed to build evidence: {e}")
        return {
            "evidence": evidence_list,
            "errors": state.get("errors", []) + [f"Evidence builder error: {e}"]
        }


# ========================================================
# PARALLEL EVALUATORS
# ========================================================


async def technical_evaluator_node(
    state: GraphState
) -> Dict[str, Any]:
    """
    Technical Evaluator Node (Runs in Parallel):
    Acts like a Senior Software Engineer evaluating technical skills,
    depth, coding profiles, and open source contributions.
    """
    logger.info(
        "Technical Evaluator Node: Commencing technical audit..."
    )

    try:
        candidate_data = (
            state.get("candidate").model_dump_json()
            if state.get("candidate")
            else "{}"
        )
        evidence_data = [
            e.model_dump_json() for e in (state.get("evidence") or [])
        ]

        prompt = (
            f"{TECHNICAL_EVALUATOR_PROMPT}\n\n"
            f"Candidate Profile:\n{candidate_data}\n\n"
            f"Evidence:\n{evidence_data}"
        )
        tech_eval = await LLMService.generate_structured(
            prompt, response_model=TechnicalEvaluation
        )
        logger.info("Technical Evaluator: completed successfully.")
        return {"technical_evaluation": tech_eval}
    except Exception as e:
        logger.error(
            f"Failed to generate technical evaluation: {e}",
            exc_info=True
        )
        return {
            "errors": (
                state.get("errors", []) + [f"Tech eval error: {e}"]
            )
        }


async def verification_evaluator_node(
    state: GraphState
) -> Dict[str, Any]:
    """
    Verification Evaluator Node (Runs in Parallel):
    Acts like an Auditor checking timeline consistency, authenticity,
    certificate checks, and broken links.
    """
    logger.info(
        "Verification Evaluator Node: Commencing compliance audit..."
    )

    try:
        candidate_data = (
            state.get("candidate").model_dump_json()
            if state.get("candidate")
            else "{}"
        )
        evidence_data = [
            e.model_dump_json() for e in (state.get("evidence") or [])
        ]

        prompt = (
            f"{VERIFICATION_EVALUATOR_PROMPT}\n\n"
            f"Candidate Profile:\n{candidate_data}\n\n"
            f"Evidence:\n{evidence_data}"
        )
        verif_eval = await LLMService.generate_structured(
            prompt, response_model=VerificationEvaluation
        )
        logger.info("Verification Evaluator: completed successfully.")
        return {"verification_evaluation": verif_eval}
    except Exception as e:
        logger.error(
            f"Failed to generate verification evaluation: {e}",
            exc_info=True
        )
        return {
            "errors": (
                state.get("errors", [])
                + [f"Verif eval error: {e}"]
            )
        }


async def job_matching_evaluator_node(
    state: GraphState
) -> Dict[str, Any]:
    """
    Job Matching Evaluator Node (Runs in Parallel):
    Acts like a Hiring Manager mapping candidate details against job
    requirements and identifying skill gaps.
    """
    logger.info(
        "Job Matching Evaluator Node: Commencing job alignment "
        "evaluation..."
    )

    try:
        candidate_data = (
            state.get("candidate").model_dump_json()
            if state.get("candidate")
            else "{}"
        )
        evidence_data = [
            e.model_dump_json() for e in (state.get("evidence") or [])
        ]
        job_description = state.get(
            "job_description", "No job description provided."
        )

        prompt = (
            f"{JOB_MATCH_EVALUATOR_PROMPT}\n\n"
            f"Candidate Profile:\n{candidate_data}\n\n"
            f"Evidence:\n{evidence_data}\n\n"
            f"Job Description:\n{job_description}"
        )
        match_eval = await LLMService.generate_structured(
            prompt, response_model=JobMatchEvaluation
        )
        logger.info("Job Matching Evaluator: completed successfully.")
        return {"job_match_evaluation": match_eval}
    except Exception as e:
        logger.error(
            f"Failed to generate job match evaluation: {e}",
            exc_info=True
        )
        return {
            "errors": (
                state.get("errors", [])
                + [f"Match eval error: {e}"]
            )
        }


async def evaluators_fan_out_node(
    state: GraphState
) -> Dict[str, Any]:
    """
    Fan-out node: Runs all three evaluator nodes concurrently using
    asyncio. Collects their results and merges them into a single
    state update.
    """
    logger.info(
        "Evaluators Fan-Out: Running all three evaluators concurrently..."
    )

    tech_task = technical_evaluator_node(state)
    verif_task = verification_evaluator_node(state)
    match_task = job_matching_evaluator_node(state)

    tech_result, verif_result, match_result = await asyncio.gather(
        tech_task, verif_task, match_task
    )

    # Merge all three results into one state update
    merged = {}
    merged.update(tech_result)
    merged.update(verif_result)
    merged.update(match_result)

    logger.info(
        "Evaluators Fan-Out: all three evaluators completed and merged."
    )
    return merged


# ========================================================
# DETERMINISTIC CONSENSUS NODE
# ========================================================


async def consensus_node(state: GraphState) -> Dict[str, Any]:
    """
    Consensus Ranking Node: Merges parallel evaluation outputs using
    pure Python deterministic logic. Does NOT call an LLM. Calculates
    Final Score, Rank Tier, Confidence, and Detailed Explanation.

    Falls back to a safe default ranking if evaluations failed, so the
    workflow always produces a result rather than silently returning None.
    """
    logger.info(
        "Consensus Node: Evaluating scores and tiering "
        "deterministically..."
    )

    tech = state.get("technical_evaluation")
    verif = state.get("verification_evaluation")
    match = state.get("job_match_evaluation")

    errors = state.get("errors", [])

    # --- FALLBACK: if any evaluator failed, create a safe fallback ---
    if not tech or not verif or not match:
        missing = []
        if not tech:
            missing.append("technical_evaluation")
        if not verif:
            missing.append("verification_evaluation")
        if not match:
            missing.append("job_match_evaluation")

        logger.warning(
            f"Consensus node: missing evaluations {missing}. "
            f"Errors so far: {errors}. "
            f"Computing best-effort ranking from available data."
        )

        # Produce a best-effort result rather than returning nothing
        error_reason = (
            f"One or more evaluation nodes failed to produce results "
            f"(missing: {', '.join(missing)}). "
            f"Errors encountered: {'; '.join(errors) if errors else 'none logged'}. "
            f"A fallback score has been assigned. "
            f"Please check the backend logs for details."
        )
        fallback_ranking = Ranking(
            final_score=0.0,
            rank_tier="Tier 3 - Not Recommended",
            confidence=0.0,
            reason=error_reason
        )
        return {"ranking": fallback_ranking}

    # --- DETERMINISTIC SCORING ALGORITHM ---

    # 1. Technical Capability Score (0-100)
    # Based on count of strengths and verified projects
    tech_base = len(tech.technical_strengths) * 20.0
    tech_project_bonus = len(tech.projects) * 10.0
    tech_score = min(tech_base + tech_project_bonus, 100.0)

    # 2. Verification Trust Score (0-100)
    # Calculated from auditor's confidence score, penalized by broken links
    verif_base = verif.confidence_score * 100.0
    broken_link_penalty = len(verif.broken_links) * 10.0
    verif_score = max(
        0.0, min(verif_base - broken_link_penalty, 100.0)
    )

    # 3. Job Match Alignment Score (0-100)
    # Percent of required skills matching the requirement
    total_req = len(match.required_skills_match)
    matched_req = sum(
        1 for item in match.required_skills_match
        if (
            item.get("matched", False)
            if isinstance(item, dict)
            else getattr(item, "matched", False)
        )
    )
    match_score = (
        (matched_req / total_req * 100.0) if total_req > 0 else 100.0
    )

    # 4. Final Weighted Scoring
    # Architecture weights: Tech (40%), Match (40%), Verification (20%)
    final_score = (
        (tech_score * 0.4) + (match_score * 0.4) + (verif_score * 0.2)
    )

    # Determine Rank Tier
    if final_score >= 85.0:
        tier = "Tier 1 - Strong Fit"
    elif final_score >= 65.0:
        tier = "Tier 2 - Good Fit"
    else:
        tier = "Tier 3 - Not Recommended"

    # Compute overall confidence (audited confidence)
    overall_confidence = verif.confidence_score

    skill_gap_summary = (
        f" Skill gaps identified: {', '.join(match.skill_gap)}."
        if match.skill_gap
        else ""
    )

    reason = (
        f"Consensus Score: {final_score:.1f}/100.0. "
        f"Calculated deterministically as: "
        f"Technical Score = {tech_score:.1f} (Weight 40%), "
        f"Job Match Score = {match_score:.1f} (Weight 40%), "
        f"Verification Trust = {verif_score:.1f} (Weight 20%). "
        f"Matched {matched_req}/{total_req} required skills."
        f"{skill_gap_summary} "
        f"Technical strengths: {', '.join(tech.technical_strengths)}."
    )

    ranking = Ranking(
        final_score=final_score,
        rank_tier=tier,
        confidence=overall_confidence,
        reason=reason
    )

    logger.info(
        f"Consensus Node: final_score={final_score:.1f}, "
        f"tier={tier}"
    )
    return {"ranking": ranking}


async def report_generator_node(state: GraphState) -> Dict[str, Any]:
    """
    Report Generator Node: Creates a formal Google Doc summarizing
    the evaluation. Non-critical — failure here does not block the result.
    """
    logger.info("Report Generator Node: Creating Google Doc...")

    candidate = state.get("candidate")
    ranking = state.get("ranking")

    if candidate and ranking:
        try:
            from backend.tools.google_docs import GoogleDocsWriterTool
            tool = GoogleDocsWriterTool()

            # Use 0 if verification_evaluation is missing
            verif_eval = state.get("verification_evaluation")
            trust = (
                verif_eval.confidence_score * 100
                if verif_eval
                else 0.0
            )

            result = await tool.run(
                candidate_name=candidate.name,
                score=ranking.final_score,
                tier=ranking.rank_tier,
                trust=trust
            )

            if result.get("success") and result.get("report_url"):
                logger.info(
                    f"Report Generator: doc created at "
                    f"{result.get('report_url')}"
                )
                return {"report_url": result.get("report_url")}
        except Exception as e:
            logger.error(
                f"Report generator failed (non-critical): {e}"
            )

    return {"report_url": None}


async def email_sender_node(state: GraphState) -> Dict[str, Any]:
    """
    Email Sender Node: Notifies recruiter of the evaluation consensus.
    Non-critical — failure here does not block the result.
    """
    logger.info(
        "Email Sender Node: Sending evaluation consensus report..."
    )

    candidate = state.get("candidate")
    ranking = state.get("ranking")
    report_url = state.get("report_url")

    if candidate and ranking:
        try:
            email_tool = EmailTool()
            subject = (
                f"Candidate Evaluation Report: "
                f"{candidate.name} - {ranking.rank_tier}"
            )

            body = (
                f"Evaluation Consensus Report\n"
                f"===========================\n"
                f"Candidate Name: {candidate.name}\n"
                f"Email: {candidate.email}\n"
                f"Experience: {candidate.experience_years} years\n\n"
                f"Consensus Score: {ranking.final_score:.1f}/100.0\n"
                f"Rank Tier: {ranking.rank_tier}\n"
                f"Confidence: {ranking.confidence * 100:.1f}%\n\n"
                f"Full Google Docs Report: "
                f"{report_url if report_url else 'Not available'}\n\n"
                f"Calculation Details:\n{ranking.reason}\n\n"
                f"This notification was automatically sent by the "
                f"AI Recruitment OS."
            )

            target_email = candidate.email
            await email_tool.run(
                to_email=target_email, subject=subject, body=body
            )
        except Exception as e:
            logger.error(
                f"Email sender failed (non-critical): {e}"
            )

    return {}


async def recruiter_chat_node(state: GraphState) -> Dict[str, Any]:
    """
    Recruiter Chat Node: Generates conversational answers to recruiter
    queries. Uses LLMService to construct responses using state facts.
    """
    logger.info(
        "Recruiter Chat Node: Answering recruiter questions..."
    )

    candidate = state.get("candidate")

    # Trim history to the last 10 messages to prevent token limits
    full_history = state.get("chat_history") or []
    trimmed_history = (
        full_history[-10:] if len(full_history) > 10 else full_history
    )

    context = (
        f"Candidate Profile: "
        f"{candidate.model_dump() if candidate else None}\n"
        f"Evaluations: Tech: {state.get('technical_evaluation')}, "
        f"Verification: {state.get('verification_evaluation')}, "
        f"Match: {state.get('job_match_evaluation')}\n"
        f"Consensus Ranking: {state.get('ranking')}\n"
        f"Chat History (Trimmed to last 10 messages): {trimmed_history}"
    )

    from backend.models import AgentAction

    prompt = f"""{RECRUITER_CHAT_PROMPT}

Context:
{context}

You have access to the following tools:
1. 'EmailTool': Use this to send an email to the candidate
   (e.g. to schedule an interview or ask for more info).
   Arguments required: "to_email", "subject", "body".
2. 'WebsiteTool': Use this to read a specific webpage or URL
   to gather extra context.
   Arguments required: "url".
3. 'GitHubTool': Use this to fetch repository statistics and details
   for a GitHub user.
   Arguments required: "username".

If the user asks you to take an action that requires a tool, output a
JSON with the corresponding tool_name and the required tool_args.
Otherwise, just output your conversational response in the 'reply' field.
"""

    updated_history = list(full_history)

    try:
        action = await LLMService.generate_structured(
            prompt, response_model=AgentAction
        )
        tool_args = action.tool_args or {}

        if action.tool_name == "EmailTool":
            tool = EmailTool()
            logger.info(
                f"Agent decided to use EmailTool with args: {tool_args}"
            )
            result = await tool.run(
                to_email=tool_args.get(
                    "to_email",
                    candidate.email if candidate else ""
                ),
                subject=tool_args.get(
                    "subject", "Follow up regarding your application"
                ),
                body=tool_args.get(
                    "body",
                    "Hello, we would like to schedule an interview."
                )
            )
            reply = (
                f"I have sent the email. "
                f"Status: {result.get('sent_status')}. "
                f"Message: {result.get('message')}"
            )

        elif action.tool_name == "WebsiteTool":
            tool = WebsiteTool()
            logger.info(
                f"Agent decided to use WebsiteTool "
                f"with args: {tool_args}"
            )
            result = await tool.run(url=tool_args.get("url", ""))
            reply = (
                f"I fetched the webpage content. "
                f"Title: {result.get('title')}. "
                f"Summary/Preview: {result.get('raw_text', '')[:300]}"
            )

        elif action.tool_name == "GitHubTool":
            tool = GitHubTool()
            logger.info(
                f"Agent decided to use GitHubTool "
                f"with args: {tool_args}"
            )
            result = await tool.run(
                username=tool_args.get("username", "")
            )
            reply = (
                f"I fetched the GitHub stats. "
                f"User: {result.get('username')}, "
                f"Repos: {result.get('public_repos')}, "
                f"Stars: {result.get('stars_count')}."
            )

        else:
            reply = (
                action.reply
                or "I couldn't process that request properly."
            )

    except Exception as e:
        logger.warning(
            f"Agent tool execution failed: {e}", exc_info=True
        )
        reply = (
            f"Sorry, I encountered an error while processing "
            f"your request: {e}"
        )

    updated_history.append({"role": "assistant", "content": reply})
    return {"chat_history": updated_history}


# ========================================================
# GRAPH COMPILATION - DETERMINISTIC SEQUENTIAL ROUTING
# ========================================================
#
# The workflow uses a DIRECT SEQUENTIAL graph (no LLM supervisor).
# This guarantees every node executes in order and the ranking is
# always produced. The LangGraph conditional routing is used only
# for the recruiter_chat branch which is invoked separately.
#
# Evaluation flow (ainvoke from /evaluate endpoint):
#   START
#   → resume_parser
#   → intelligence
#   → tool_router
#   → evidence_builder
#   → evaluators_fan_out  (parallel: tech + verif + match)
#   → consensus           (deterministic scoring)
#   → report_generator    (non-critical Google Doc)
#   → email_sender        (non-critical email)
#   → END
#
# Chat flow (called directly from /chat endpoint):
#   recruiter_chat_node(state)  ← called directly, not via graph
# ========================================================

workflow = StateGraph(GraphState)

# Add all nodes
workflow.add_node("resume_parser", resume_parser_node)
workflow.add_node("intelligence", intelligence_node)
workflow.add_node("tool_router", tool_router_node)
workflow.add_node("evidence_builder", evidence_builder_node)
workflow.add_node("evaluators_fan_out", evaluators_fan_out_node)
workflow.add_node("consensus", consensus_node)
workflow.add_node("report_generator", report_generator_node)
workflow.add_node("email_sender", email_sender_node)

# Set the entry point
workflow.set_entry_point("resume_parser")

# Wire sequential edges - evaluation always runs start-to-finish
workflow.add_edge("resume_parser", "intelligence")
workflow.add_edge("intelligence", "tool_router")
workflow.add_edge("tool_router", "evidence_builder")
workflow.add_edge("evidence_builder", "evaluators_fan_out")
workflow.add_edge("evaluators_fan_out", "consensus")
workflow.add_edge("consensus", "report_generator")
workflow.add_edge("report_generator", "email_sender")
workflow.add_edge("email_sender", END)

# Compile the graph into a runnable application
app_graph = workflow.compile()
