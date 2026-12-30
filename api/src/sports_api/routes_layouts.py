"""The route that says how to read a list of results. Only a program may ask."""

from fastapi import APIRouter, Depends, Request

from sports_api.guard import SessionDep, limit_rate, program
from sports_api.layouts import layout_of
from sports_api.runtime import current_settings
from sports_api.schema_layouts import LayoutIn, LayoutOut
from sports_api.schemas import ErrorOut

layouts_router = APIRouter(
    dependencies=[Depends(program)],
    responses={code: {"model": ErrorOut} for code in (400, 401, 403, 409, 429, 502)},
)


@layouts_router.post("/api/v1/results/layout", response_model=LayoutOut, deprecated=True)
def results_layout(body: LayoutIn, session: SessionDep, request: Request) -> LayoutOut:
    """Say which column of a list of results holds the name, the time, and the rank.

    Deprecated since 2.8.0, and gone in version 2 of the API. Skadi asks its own model.

    Send titles and masked values only. A value with other letters than A and a, or other digits
    than 9, is refused.

    Args:
        body: The masked columns.
        session: Database session.
        request: Incoming HTTP request.

    Returns:
        The column of each thing.
    """
    limit_rate(request, "layouts", 30)
    return layout_of(session, body, current_settings())
