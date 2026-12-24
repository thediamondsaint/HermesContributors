"""Volatile timeline for the local integration preview; no model or tools."""
from collections import deque
from itertools import count
from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, StringConstraints

router = APIRouter()
_messages: deque[dict[str, int | str]] = deque(maxlen=100)
_ids = count(1)


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Annotated[str, StringConstraints(strict=True, strip_whitespace=True,
                                          min_length=1, max_length=2000)]


@router.get("/timeline")
async def timeline():
    return {"messages": list(_messages)}


@router.post("/timeline", status_code=201)
async def send(draft: Draft):
    message = {"id": next(_ids), "text": draft.text}
    _messages.append(message)
    return message
