"""API окна «Подключиться к серверу»: список серверов и выбор текущего.

Список задаётся окружением (см. app.core.server_state); произвольный адрес
принять нельзя. После переключения сессия удаляется: у каждого сервера свои
пользователи LV_Users, поэтому вход выполняется заново.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from app.core import server_state
from app.core.config import load_wms_web_db_settings
from app.core.db_wms_web import connect_wms_web
from app.deps import SESSION_COOKIE_NAME, get_current_usr_id
from app.repositories.sessions_repo import delete_session

router = APIRouter(tags=["server"])


class ServerOptionOut(BaseModel):
    id: str
    label: str
    host: str


class ServerStateOut(BaseModel):
    current: ServerOptionOut
    options: list[ServerOptionOut]
    database: str
    login: str


class ConnectRequest(BaseModel):
    id: str


def _to_out(state: server_state.ServerState) -> ServerStateOut:
    return ServerStateOut(
        current=ServerOptionOut(id=state.current.id, label=state.current.label, host=state.current.host),
        options=[
            ServerOptionOut(id=item.id, label=item.label, host=item.host)
            for item in state.options
        ],
        database=state.database,
        login=state.login,
    )


@router.get("/server", response_model=ServerStateOut)
def get_server(_: int = Depends(get_current_usr_id)) -> ServerStateOut:
    try:
        return _to_out(server_state.get_state())
    except RuntimeError:
        raise HTTPException(status_code=503, detail="сервис недоступен")


@router.post("/server/connect", response_model=ServerStateOut)
def connect_server(
    body: ConnectRequest,
    request: Request,
    response: Response,
    _: int = Depends(get_current_usr_id),
) -> ServerStateOut:
    try:
        state = server_state.connect_server(body.id)
    except server_state.ServerNotFoundError:
        raise HTTPException(status_code=404, detail="сервер не найден")
    except RuntimeError:
        raise HTTPException(status_code=503, detail="не удалось подключиться к серверу")

    # Пользователи у серверов разные: старую сессию закрываем.
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if session_id:
        try:
            web_conn = connect_wms_web(load_wms_web_db_settings())
        except RuntimeError:
            web_conn = None
        if web_conn is not None:
            try:
                delete_session(web_conn, session_id)
            finally:
                web_conn.close()
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return _to_out(state)
