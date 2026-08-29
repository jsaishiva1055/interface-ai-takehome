from typing import List, Optional
from pydantic import BaseModel


class InputField(BaseModel):
    name: str
    type: str
    required: bool = True


class OutputField(BaseModel):
    name: str
    type: str


class ActionStep(BaseModel):
    action: str
    target: str
    value: Optional[str] = None
    output: Optional[str] = None


class Capability(BaseModel):
    name: str
    version: str

    inputs: List[InputField]
    outputs: List[OutputField]

    steps: List[ActionStep]

    success_target: str

from typing import Literal


class AgentAction(BaseModel):
    action: Literal["fill", "click", "extract", "done"]
    target: Optional[str] = None
    value: Optional[str] = None
    output: Optional[str] = None
    reason: str