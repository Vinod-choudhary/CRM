"""Shared IOFT CRM field validation contracts."""
from typing import Annotated
from pydantic import StringConstraints

# IOFT CRM stores Indian mobile/contact numbers as exactly ten ASCII digits.
Phone10 = Annotated[str, StringConstraints(strip_whitespace=False, min_length=10, max_length=10, pattern=r"^[0-9]{10}$")]

# Personal/contact names: 4–25 characters after trimming surrounding whitespace.
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=4, max_length=25)]
