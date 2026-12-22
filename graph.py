from langgraph.graph import StateGraph, START, END
from langchain_groq import ChatGroq

from state import DocumentState, ExamState
from config import GROQ_API_KEY


# ==========================================
# LLM
# ==========================================

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.2,
    api_key=GROQ_API_KEY
)


# ==========================================
# DOCUMENT ANALYSIS
# ==========================================

def analyze_document(state: DocumentState):

    pdf_text = state["pdf_text"]

    prompt = f"""
You are an expert college IA examination
preparation assistant.

Analyze the COMPLETE study material below.

Identify the most important topics for an
Internal Assessment examination.

Consider:

- 10-mark potential
- 5-mark potential
- Important definitions
- Important diagrams
- Important formulas
- Core concepts
- Repeated concepts
- Concepts from which multiple questions
  can be generated

Do NOT invent topics.

Rank the topics.

Use this format:

# 🔥 MOST IMPORTANT TOPICS

## 1. Topic Name
Importance: ⭐⭐⭐⭐⭐
Marks potential: 10 marks

Why important:
- reason
- reason

## 2. Topic Name
Importance: ⭐⭐⭐⭐
Marks potential: 5/10 marks

Why important:
- reason
- reason

Continue with the important topics.

STUDY MATERIAL:

{pdf_text}
"""

    response = llm.invoke(prompt)

    return {
        "important_topics": response.content
    }


# ==========================================
# EXAM NODE 1
# RETRIEVE
# ==========================================

def retrieve_content(state: ExamState):

    vector_store = state["vector_store"]
    topic = state["selected_topic"]

    documents = vector_store.similarity_search(
        topic,
        k=5
    )

    content = "\n\n".join(
        document.page_content
        for document in documents
    )

    return {
        "retrieved_content": content
    }


# ==========================================
# EXAM NODE 2
# SIMPLE EXPLANATION
# ==========================================

def generate_explanation(state: ExamState):

    topic = state["selected_topic"]
    content = state["retrieved_content"]

    prompt = f"""
You are a college teacher helping a student
prepare for an IA examination.

Explain the topic using ONLY the provided
study material.

TOPIC:
{topic}

STUDY MATERIAL:
{content}

Give:

# {topic}

## 1. Simple Explanation

Explain in very easy English.

## 2. Definition

Give an exam-friendly definition.

## 3. Detailed Explanation

Explain step by step.

## 4. Example

Give an example if available.

## 5. Important Points

List important points to remember.

## 6. Exam Tip

Tell the student what they should remember.

Do not invent technical information.
"""

    response = llm.invoke(prompt)

    return {
        "response": response.content
    }


# ==========================================
# EXAM NODE 3
# 5 MARK
# ==========================================

def generate_5_mark_answer(state: ExamState):

    topic = state["selected_topic"]
    content = state["retrieved_content"]

    prompt = f"""
You are writing an answer for a college
Internal Assessment examination.

Topic:
{topic}

Use ONLY the study material below:

{content}

Create a 5-mark answer that the student
can directly write in the examination.

Structure:

1. Definition
2. Explanation
3. Important points
4. Example / working if relevant
5. Conclusion

Keep the answer suitable for 5 marks.

Do not invent information.
"""

    response = llm.invoke(prompt)

    return {
        "response": response.content
    }


# ==========================================
# EXAM NODE 4
# 10 MARK
# ==========================================

def generate_10_mark_answer(state: ExamState):

    topic = state["selected_topic"]
    content = state["retrieved_content"]

    prompt = f"""
You are an expert college examination
answer writer.

Prepare a detailed 10-mark answer.

TOPIC:
{topic}

STUDY MATERIAL:
{content}

The student should be able to directly write
this answer in the examination.

Use this structure where applicable:

1. Definition
2. Introduction
3. Detailed explanation
4. Working / operation
5. Diagram
6. Example
7. Advantages
8. Applications
9. Important points
10. Conclusion

If a diagram is available in the study material,
represent it using a simple text diagram.

IMPORTANT:
Do not invent technical information.

Only use information supported by the
study material.
"""

    response = llm.invoke(prompt)

    return {
        "response": response.content
    }


# ==========================================
# EXAM NODE 5
# QUESTIONS
# ==========================================

def generate_questions(state: ExamState):

    topic = state["selected_topic"]
    content = state["retrieved_content"]

    prompt = f"""
You are an IA examination question setter.

Topic:
{topic}

Study material:
{content}

Generate:

# ⭐ Very Important 10-Mark Questions

3 questions.

# ⭐ Important 5-Mark Questions

3 questions.

# 📌 Short Questions

5 questions.

Questions must be based ONLY on the
provided study material.
"""

    response = llm.invoke(prompt)

    return {
        "response": response.content
    }


# ==========================================
# ROUTER
# ==========================================

def route_request(state: ExamState):

    request_type = state["request_type"]

    if request_type == "explanation":
        return "generate_explanation"

    if request_type == "5_mark":
        return "generate_5_mark_answer"

    if request_type == "10_mark":
        return "generate_10_mark_answer"

    if request_type == "questions":
        return "generate_questions"

    raise ValueError(
        f"Unknown request type: {request_type}"
    )


# ==========================================
# DOCUMENT GRAPH
# ==========================================

def build_document_graph():

    graph = StateGraph(DocumentState)

    graph.add_node(
        "analyze_document",
        analyze_document
    )

    graph.add_edge(
        START,
        "analyze_document"
    )

    graph.add_edge(
        "analyze_document",
        END
    )

    return graph.compile()


# ==========================================
# EXAM GRAPH
# ==========================================

def build_exam_graph():

    graph = StateGraph(ExamState)

    graph.add_node(
        "retrieve_content",
        retrieve_content
    )

    graph.add_node(
        "generate_explanation",
        generate_explanation
    )

    graph.add_node(
        "generate_5_mark_answer",
        generate_5_mark_answer
    )

    graph.add_node(
        "generate_10_mark_answer",
        generate_10_mark_answer
    )

    graph.add_node(
        "generate_questions",
        generate_questions
    )

    graph.add_edge(
        START,
        "retrieve_content"
    )

    graph.add_conditional_edges(
        "retrieve_content",
        route_request,
        {
            "generate_explanation":
                "generate_explanation",

            "generate_5_mark_answer":
                "generate_5_mark_answer",

            "generate_10_mark_answer":
                "generate_10_mark_answer",

            "generate_questions":
                "generate_questions"
        }
    )

    graph.add_edge(
        "generate_explanation",
        END
    )

    graph.add_edge(
        "generate_5_mark_answer",
        END
    )

    graph.add_edge(
        "generate_10_mark_answer",
        END
    )

    graph.add_edge(
        "generate_questions",
        END
    )

    return graph.compile()


# ==========================================
# COMPILE
# ==========================================

document_graph = build_document_graph()

exam_graph = build_exam_graph()