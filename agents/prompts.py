SHORT_SUMMARY_PROMPT = """Read the slides below. Write 2 sentences that describe ONLY what is explicitly stated in the slides. Do not add details, numbers, names, or claims that are not in the slides.

Slides:
{slides_text}

2 sentences (slides content only):"""


SUMMARY_PROMPT = """Read the slides carefully and write a complete, well-organized summary of the lecture. The summary will go into a PDF document, so it must be thorough and self-contained.

Requirements:
- Use ONLY information explicitly present in the slides. Do not invent any details, numbers, names, or claims.
- Cover every major topic the slides discuss.
- Write in clear, flowing paragraphs (6-8 paragraphs total).
- Include: the main topic, the problem or research question, the methods or approach used, the key findings or concepts, examples mentioned, and the conclusions or takeaways.
- Do NOT use bullet points, asterisks, or markdown.
- Do NOT add headings inside the summary.
- Write in a formal academic tone suitable for a teaching plan document.

Slides:
{slides_text}

Complete detailed summary (plain text, no markdown):"""


CONCEPT_MAP_PROMPT = """List the main concepts and prerequisites that are explicitly mentioned in these slides. Do not invent anything.

Slides:
{slides_text}

Concept Map:"""


TEACHING_PLAN_PROMPT = """Create a teaching plan strictly based on the slides below. Do not invent details. Use only what is in the slides.

CRITICAL: The session is exactly {duration} minutes. Your TIMED PLAN must contain enough rows so the time slots add up to exactly {duration} minutes total. Do not stop before {duration} minutes.

Duration: {duration} minutes
Audience: {audience}

Slides:
{slides_text}

Format:

LEARNING OBJECTIVES
- objective from slides
- objective from slides
- objective from slides

TIMED PLAN
0-3 min | Activity: description from slides
3-6 min | Activity: description from slides
(continue every few minutes until you reach {duration} min total)
12-{duration} min | Activity: description from slides

EXERCISE
A hands-on exercise based on slide content.

RECAP
2-3 sentence summary of slide takeaways."""

RESEARCH_PROMPT = """Look at these lecture slides and extract 3 specific search queries to find useful supporting resources online (papers, tutorials, articles). Each query should be 4-7 words and reference actual concepts from the slides.

Slides:
{slides_text}

Return only a numbered list of 3 search queries, no commentary:"""


REVISION_PROMPT = """Rewrite the plan below. Keep only content grounded in the original plan. No invented details.

CRITICAL: The session is exactly {duration} minutes. The TIMED PLAN must have rows whose time intervals add up to exactly {duration} minutes. The last row must end at minute {duration}. Do not stop early.

Audience: {audience}
Duration: {duration} minutes

Original plan:
{plan_text}

Output the cleaned plan starting directly with LEARNING OBJECTIVES. Use the same structure (LEARNING OBJECTIVES, TIMED PLAN, EXERCISE, RECAP). No brackets, no commentary."""

EMAIL_DRAFT_PROMPT = """Write a short formal email body (4-5 sentences). Below is an example of the exact format to follow:

EXAMPLE:
Dear Dr. Smith,

I hope this message finds you well. I am sharing a teaching plan I developed on the topic of behavioral economics in classroom settings. The full plan is attached as a PDF for your review. Please let me know if you would like to discuss it further.

Best regards,
John Doe

NOW WRITE A SIMILAR EMAIL FOR:
Recipient: {recipient_name}
Sender: {sender_name}
Topic: {topic}

Output only the email body (starting with "Dear") with no headings, no rules, no commentary:"""