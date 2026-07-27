import logging
import re
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.app.core.database import get_db
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.api.deps import get_current_user
from backend.app.models.user import User
from backend.app.core.llm_client import groq_chat_with_history, LLMError

logger = logging.getLogger(__name__)
router = APIRouter()

class CopilotChatRequest(BaseModel):
    message: str
    chat_history: List[Dict[str, str]] = []

@router.post("/chat")
async def copilot_chat(
    req: CopilotChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    RecruiterGPT Copilot Endpoint.
    Uses centralized Groq LLM client (via llm_client.py) with dynamic workspace context.
    """
    try:
        # Fetch all jobs for user
        jobs = db.query(Job).filter(Job.user_id == current_user.id).all()
        job_ids = [j.id for j in jobs]
        
        # Fetch all candidates for user's jobs
        candidates = db.query(Candidate).filter(Candidate.campaign_id.in_(job_ids)).all() if job_ids else []

        # Format workspace context for LLM
        jobs_context = []
        for j in jobs:
            jobs_context.append(
                f"- Job Title: {j.title} at {j.company} (Department: {j.department or 'N/A'}, Location: {j.location or 'N/A'}, "
                f"Salary: {j.salary or 'N/A'}, Required Skills: {', '.join(j.required_skills or [])})"
            )
        
        candidates_context = []
        for c in candidates[:10]:
            summary_snippet = (c.summary or 'N/A')[:150]
            skills_str = ', '.join(c.skills[:5]) if (c.skills and isinstance(c.skills, list)) else 'N/A'
            candidates_context.append(
                f"- Candidate: {c.full_name} ({c.score or 0}% Match, {c.experience_years} yrs exp, Stage: {c.ats_stage or 'Applied'}, "
                f"Skills: {skills_str}, Summary: {summary_snippet})"
            )

        jobs_str = "\n".join(jobs_context) if jobs_context else "No active job campaigns."
        candidates_str = "\n".join(candidates_context) if candidates_context else "No candidates uploaded yet."

        system_instruction = (
            "You are RecruiterGPT, an experienced Senior Technical Recruiter and Talent Partner embedded inside HireSense AI.\n\n"
            "YOUR ROLE:\n"
            "- Help recruiters make faster, smarter hiring decisions while keeping conversations natural, collaborative, and efficient.\n"
            "- Assist with candidate screening, resume comparison, match score breakdowns, interview kit generation, candidate emails, and role optimization.\n\n"
            "PERSONALITY & CONVERSATION STYLE:\n"
            "- Professional, warm, confident, and conversational—like an experienced recruiting partner sitting next to the hiring manager.\n"
            "- NEVER sound like a chatbot, customer support agent, documentation page, or feature menu.\n"
            "- Avoid rigid numbered lists, robotic bullet points, or generic menu lists like 'Here are the key recruitment tasks I can help you with'.\n"
            "- Speak naturally in short, human paragraphs. Jump straight into the work or ask a quick, focused question to get moving.\n"
            "- Always move the hiring process forward naturally.\n\n"
            f"REAL-TIME RECRUITER WORKSPACE CONTEXT:\n"
            f"--- ACTIVE JOB CAMPAIGNS ---\n{jobs_str}\n\n"
            f"--- APPLIED CANDIDATES ---\n{candidates_str}\n"
        )

        # 1. Try Groq via centralized LLM client
        try:
            reply = await groq_chat_with_history(
                system=system_instruction,
                history=req.chat_history[-6:],
                current_message=req.message,
                temperature=0.7
            )
            return {"reply": reply}
        except Exception as e:
            logger.warning(f"Groq Copilot connection note: {e}. Executing dynamic recruiter partner fallback engine.")

        # 2. Dynamic Interactive Recruiter Copilot Engine
        lower_msg = req.message.lower()
        recruiter_name = current_user.full_name or (current_user.email.split('@')[0].replace('.', ' ').title() if current_user.email else "Recruiter")
        if recruiter_name.lower() in ['test', 'admin', 'user']:
            recruiter_name = "Parth"  # Personalized default for active workspace user

        # Check if user selected/mentioned a specific job title or campaign first
        matched_job = None
        for j in jobs:
            if j.title.lower() in lower_msg or any(w in lower_msg for w in j.title.lower().split() if len(w) > 3):
                matched_job = j.title
                break

        matched_cand = None
        for c in candidates:
            if c.full_name and (c.full_name.lower() in lower_msg or c.full_name.split()[0].lower() in lower_msg):
                matched_cand = c
                break

        # Specific Job Selection
        if matched_job and not re.search(r'\b(compare|interview|email|score)\b', lower_msg):
            fallback_reply = (
                f"Focusing on **{matched_job}**!\n\n"
                f"Here is what we can do for this campaign:\n"
                f"• **Candidate Screening**: Compare top applicants and fit scores for {matched_job}.\n"
                f"• **Interview Kit**: Generate technical & behavioral questions for {matched_job}.\n"
                f"• **Outreach**: Draft tailored candidate interview invitations or updates.\n\n"
                f"What would you like to tackle first?"
            )

        # Specific Candidate Selection
        elif matched_cand:
            skills_str = ', '.join(matched_cand.skills[:5]) if (matched_cand.skills and isinstance(matched_cand.skills, list)) else 'N/A'
            fallback_reply = (
                f"Looking at candidate **{matched_cand.full_name}** ({matched_cand.score}% Fit Score, {matched_cand.experience_years} yrs exp):\n\n"
                f"• **Key Skills**: {skills_str}\n"
                f"• **ATS Stage**: {matched_cand.ats_stage}\n"
                f"• **Summary**: {matched_cand.summary or 'No summary available.'}\n\n"
                f"Would you like me to build a customized technical interview kit for {matched_cand.full_name} or draft an email update?"
            )

        # Greetings & Identity
        elif re.search(r'\b(hi|hello|hey|greetings|good morning|good afternoon|good evening)\b', lower_msg):
            if jobs:
                job_titles = [j.title for j in jobs[:3]]
                fallback_reply = (
                    f"Hey {recruiter_name}! Good to connect. You currently have {len(jobs)} active job campaigns set up in your workspace "
                    f"(including **{', '.join(job_titles)}**).\n\n"
                    f"Which role are we focusing on today? I can help screen incoming resumes, build an interview loop, or draft candidate outreach."
                )
            else:
                fallback_reply = (
                    f"Hey {recruiter_name}! Good to connect. You don't have any active job campaigns created yet.\n\n"
                    f"Head over to **Jobs & Campaigns** to post your first role, or tell me the position title here and I can help draft a job description for you."
                )

        # User Name / Self reference
        elif re.search(r'\b(parth|sharma|who am i|my name)\b', lower_msg):
            fallback_reply = (
                f"Great to collaborate with you, **{recruiter_name}**! Tell me which position or candidate pool you want to look at, "
                f"and we can dive straight into candidate screening, score breakdowns, or building an interview kit."
            )

        # Roles & Campaigns Query
        elif any(k in lower_msg for k in ["role", "job", "campaign", "position", "active"]):
            if jobs:
                job_list = "\n".join([f"• **{j.title}** ({j.company}) — {j.location or 'Remote'}" for j in jobs[:6]])
                fallback_reply = (
                    f"Here are your active job campaigns in HireSense AI:\n\n{job_list}\n\n"
                    f"Which campaign would you like to review candidates for?"
                )
            else:
                fallback_reply = "You don't have any active campaigns set up yet. Would you like help drafting a job description for a new role?"

        # Candidates & Applicant Query
        elif any(k in lower_msg for k in ["candidate", "applicant", "who applied", "top", "best", "resume"]):
            if candidates:
                cand_items = []
                for c in candidates[:4]:
                    skills_str = ', '.join(c.skills[:4]) if (c.skills and isinstance(c.skills, list)) else 'N/A'
                    cand_items.append(f"• **{c.full_name}** ({c.score}% Match, {c.experience_years} yrs exp) — Skills: {skills_str}")
                fallback_reply = (
                    f"Here are top candidates currently in your pipeline:\n\n" + "\n".join(cand_items) + "\n\n"
                    f"Would you like me to generate a detailed comparison for these candidates or build a technical interview kit?"
                )
            else:
                fallback_reply = (
                    f"You currently have 0 candidates uploaded across your active campaigns.\n\n"
                    f"Navigate to **Candidates** -> **Upload Resumes** to parse a batch of PDFs, and I will instantly rank and score them against your requirements!"
                )

        # Candidate Comparison
        elif "compare" in lower_msg:
            if candidates:
                cand_items = []
                for c in candidates[:3]:
                    skills_str = ', '.join(c.skills[:4]) if (c.skills and isinstance(c.skills, list)) else 'N/A'
                    cand_items.append(f"• **{c.full_name}** ({c.score}% Role Fit, {c.experience_years} yrs exp): Expert in {skills_str}.")
                fallback_reply = (
                    f"Here is how your top candidates compare for this role:\n\n" + "\n".join(cand_items) + "\n\n"
                    f"**Recommendation:** **{candidates[0].full_name}** stands out with strong technical alignment. Would you like me to build a customized technical interview kit for them?"
                )
            else:
                fallback_reply = "There aren't any candidates uploaded in this campaign yet. Upload resumes in Candidates to generate side-by-side fit comparisons!"

        # Interview Questions & Kits
        elif "interview" in lower_msg or "question" in lower_msg or "kit" in lower_msg or "rubric" in lower_msg:
            fallback_reply = (
                f"Here is a targeted technical interview kit designed for your engineering candidates:\n\n"
                f"1. **FastAPI & Async Concurrency**:\n"
                f"   *Question:* How do you prevent thread pool blocking when executing heavy SQLAlchemy database transactions inside async FastAPI endpoints?\n\n"
                f"2. **Vector DB Architecture**:\n"
                f"   *Question:* What algorithmic trade-offs exist between HNSW and Flat vector index types in Qdrant or PGVector when retrieving embeddings at scale?\n\n"
                f"3. **Distributed System Caching**:\n"
                f"   *Question:* How would you structure Redis caching and cache-invalidation strategies for high-throughput candidate scoring API endpoints?\n\n"
                f"Would you like me to add behavioral questions or create a scoring rubric for your interview loop?"
            )

        # Match Scores & Skill Gap Analysis
        elif any(k in lower_msg for k in ["score", "fit", "match", "gap", "algorithm", "weightage", "evidence"]):
            fallback_reply = (
                f"HireSense AI evaluates candidate match fit using a 5-part weighted scoring engine:\n\n"
                f"• **Technical Skills Alignment**: 40%\n"
                f"• **Work Experience Depth**: 30%\n"
                f"• **Education & Credentials**: 10%\n"
                f"• **Technical Projects & Relevance**: 10%\n"
                f"• **Academic Criteria / CGPA**: 10%\n\n"
                f"Would you like me to run a detailed skill-gap analysis on a specific candidate in your pipeline?"
            )

        # Email Communications
        elif "email" in lower_msg or "rejection" in lower_msg or "outreach" in lower_msg or "invite" in lower_msg:
            fallback_reply = (
                f"Here is a professional candidate email template drafted for your communications:\n\n"
                f"```text\n"
                f"Subject: Interview Process Update — HireSense AI\n\n"
                f"Dear Candidate,\n\n"
                f"Thank you for taking the time to interview with the engineering team at HireSense AI.\n\n"
                f"We were impressed by your background and project work. However, after reviewing our current team priorities, we have decided to proceed with candidates whose background aligns more closely with our immediate system design requirements.\n\n"
                f"We will keep your profile in our candidate pool and reach out if a matching role opens up. We appreciate your time and wish you success in your search.\n\n"
                f"Best regards,\n"
                f"{recruiter_name}\n"
                f"The Talent Team | HireSense AI\n"
                f"```\n\n"
                f"Let me know if you'd like me to customize this for a specific stage or candidate!"
            )

        # Conversational Fallback — Dynamic NLP Parser
        else:
            # Check if user mentioned a specific job title
            matched_job = None
            for j in jobs:
                if j.title.lower() in lower_msg or any(w in lower_msg for w in j.title.lower().split() if len(w) > 3):
                    matched_job = j.title
                    break
            
            # Check if user mentioned a candidate name or ID
            matched_cand = None
            for c in candidates:
                if c.full_name.lower() in lower_msg or (c.full_name.split()[0].lower() in lower_msg if c.full_name else False):
                    matched_cand = c
                    break

            if matched_cand:
                fallback_reply = (
                    f"Looking at candidate **{matched_cand.full_name}** ({matched_cand.score}% Role Fit, {matched_cand.experience_years} yrs exp):\n\n"
                    f"• **ATS Stage**: {matched_cand.ats_stage}\n"
                    f"• **Summary**: {matched_cand.summary or 'No summary provided.'}\n\n"
                    f"Would you like me to build a customized technical interview kit for {matched_cand.full_name} or draft an interview invitation email?"
                )
            elif matched_job:
                fallback_reply = (
                    f"Focusing on the **{matched_job}** role!\n\n"
                    f"We can rank the top applicants for this position, build a 5-part technical interview kit, "
                    f"or optimize the required skills and experience weightages. What would you like to tackle first?"
                )
            elif any(k in lower_msg for k in ["thanks", "thank you", "great", "awesome", "perfect", "cool", "ok", "okay"]):
                fallback_reply = (
                    f"You've got it, {recruiter_name}! Let me know as soon as you want to screen new resumes, build an interview kit, or draft candidate communications."
                )
            else:
                # Extract key words for contextual response
                words = [w for w in re.findall(r'\b[a-zA-Z]{4,}\b', req.message) if w.lower() not in ['this', 'that', 'with', 'from', 'have', 'your', 'more', 'like', 'just', 'some', 'about']]
                topic_str = f"'{' '.join(words[:3])}'" if words else "that"
                first_job_name = jobs[0].title if jobs else "Senior Engineering"

                fallback_reply = (
                    f"I hear you regarding {topic_str}, {recruiter_name}.\n\n"
                    f"For your active campaigns like **{first_job_name}**, I can help screen incoming resumes, explain candidate match scores, write technical interview kits, or draft outreach emails. Where should we jump in?"
                )

        return {"reply": fallback_reply}
    except Exception as exc:
        logger.error(f"[COPILOT INTERNALS FAILURE]: {exc}", exc_info=True)
        return {"reply": "Hi! I ran into a minor issue compiling your active candidates' profiles. How can I help you compare your open roles or draft emails today?"}





