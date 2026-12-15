import pytest
from fastapi import HTTPException

from app.deps import get_current_usr_id


class _StubRequest:
    def __init__(self, cookies):
        self.cookies = cookies


def test_missing_cookie_raises_401():
    with pytest.raises(HTTPException) as exc_info:
        get_current_usr_id(_StubRequest(cookies={}))
    assert exc_info.value.status_code == 401
