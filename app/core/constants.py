WEEK_PROJECT_TYPES: dict[int, str] = {
    1: "Streamlit Project",
    2: "GenAI Application",
    3: "AI Automation",
    4: "AI Agent",
    5: "Agentic AI",
    6: "MicroSaaS",
}

WEEK_RUBRIC_FOCUS: dict[int, list[str]] = {
    1: ["UI/UX design", "Data visualization", "Streamlit features", "Code quality"],
    2: ["GenAI integration", "Prompt engineering", "API usage", "Error handling"],
    3: ["Automation logic", "Workflow design", "Tool integration", "Reliability"],
    4: ["Agent architecture", "Tool usage", "Decision making", "Autonomy"],
    5: ["Multi-agent coordination", "Complex reasoning", "System design"],
    6: ["SaaS architecture", "Business logic", "Scalability", "Polish"],
}

MAX_GITHUB_FILE_SIZE_KB = 100
MAX_FILES_TO_REVIEW = 20
ROAST_MIN_WORDS = 200
