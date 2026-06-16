from dataclasses import dataclass


@dataclass(frozen=True)
class UserSession:
    username: str
    role: str

