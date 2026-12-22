from typing import TypedDict, Any


class DocumentState(TypedDict, total=False):
    pdf_path: str
    pdf_name: str
    documents: list[Any]
    chunks: list[Any]
    pdf_text: str
    important_topics: list[dict]


class ExamState(TypedDict, total=False):
    selected_topic: str
    request_type: str
    vector_store: Any
    retrieved_content: str
    response: str