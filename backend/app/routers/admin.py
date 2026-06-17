from fastapi import APIRouter, Depends, Query

from ..auth import require_admin
from ..database import db_session
from ..services.recommendation import AdminService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
def stats(_=Depends(require_admin)):
    return AdminService.stats()


@router.get("/users")
def list_users(_=Depends(require_admin)):
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, username, email, nickname, is_admin, created_at FROM users ORDER BY id"
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("/pipeline")
def run_pipeline(
    count: int = Query(5000, ge=10, le=10000),
    use_spark: bool = Query(False, description="使用 Spark 离线分析（需服务器已安装 JDK+PySpark）"),
    _=Depends(require_admin),
):
    return AdminService.run_pipeline(count, use_spark=use_spark)
