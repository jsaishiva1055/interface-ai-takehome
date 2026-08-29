from typing import List, Optional, Literal

from pydantic import BaseModel


class InputField(BaseModel):
    name: str
    type: str
    required: bool = True


class OutputField(BaseModel):
    name: str
    type: str


class TargetSpec(BaseModel):
    primary: str
    strategy: str = "css_id"
    fallback: Optional[str] = None


class ActionStep(BaseModel):
    action: str
    target: TargetSpec
    value: Optional[str] = None
    output: Optional[str] = None


class SuccessCondition(BaseModel):
    target: TargetSpec
    condition: str = "visible"


class Capability(BaseModel):
    name: str
    version: str
    inputs: List[InputField]
    outputs: List[OutputField]
    steps: List[ActionStep]
    success_condition: SuccessCondition


class AgentAction(BaseModel):
    action: Literal["fill", "click", "extract", "done"]
    target: Optional[str] = None
    value: Optional[str] = None
    output: Optional[str] = None
    reason: str