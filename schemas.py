from pydantic import BaseModel, Field


class Topic(BaseModel):
    name: str = Field(description="Name of the important topic")
    importance: int = Field(
        description="Importance from 1 to 5",
        ge=1,
        le=5
    )
    marks_potential: str = Field(
        description="Possible marks such as 5 marks, 10 marks, or 5/10 marks"
    )
    reason: str = Field(
        description="Why this topic is important for the IA examination"
    )


class TopicAnalysis(BaseModel):
    topics: list[Topic]