"""Results, trends, and statistical outlier endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.constants import DISCLAIMER, RoleName
from app.core.deps import get_db, require_roles
from app.db.models import User
from app.schemas.trends import AvailableTestsResponse, TrendResponse
from app.services.trends import compute_trend_for_test, get_available_tests_for_user

router = APIRouter(prefix="/results", tags=["Results & Trends"])


@router.get("/tests", response_model=AvailableTestsResponse)
def list_available_tests(
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> AvailableTestsResponse:
    """List canonical tests available across the user's confirmed reports."""
    tests = get_available_tests_for_user(db, current_user.id)
    return AvailableTestsResponse(tests=tests, disclaimer=DISCLAIMER)


@router.get("/trends", response_model=TrendResponse)
def get_trends(
    test: str = Query(..., min_length=1, description="Canonical test name, e.g., hemoglobin"),
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> TrendResponse:
    """Return confirmed trend history, printed reference bands, missing-data gaps,
    change direction, and statistical-only outlier flags for the given canonical test.
    """
    return compute_trend_for_test(db, current_user.id, test.strip().lower())
