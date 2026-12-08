# app/prompts/__init__.py
"""
Proofwright prompt modules — feature-namespaced prompt templates.

Split from ai_prompts.py to improve maintainability:
- cv_generation.py: CV generation and optimization prompts
- interview.py: Interview preparation prompts
- cover_letter.py: Cover letter generation prompts
- review.py: CV review prompts

Model settings (``MODEL_NAME``, ``TEMPERATURE``, ``MAX_TOKENS``) live in each
module and are imported explicitly by callers. They are deliberately *not*
re-exported here: all four modules define the same names, so ``app.prompts``
could only ever expose whichever import ran last.
"""

from app.prompts.cover_letter import build_prompt as cover_letter_build_prompt
from app.prompts.cv_generation import build_prompt as cv_generation_build_prompt
from app.prompts.interview import build_prompt as interview_build_prompt
from app.prompts.review import build_prompt as review_build_prompt

__all__ = [
    "cover_letter_build_prompt",
    "cv_generation_build_prompt",
    "interview_build_prompt",
    "review_build_prompt",
]
