from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response

from ..services import get_storage
from ..services.storage_local import LocalStorage

router = APIRouter(prefix="/api/uploads", tags=["uploads"])


def _local() -> LocalStorage:
    s = get_storage()
    if not isinstance(s, LocalStorage):
        # Local-only endpoints; when STORAGE_BACKEND=s3 they don't exist.
        raise HTTPException(404, "not found")
    return s


@router.put("/{object_key:path}")
async def upload_put(
    object_key: str,
    request: Request,
    exp: int = Query(...),
    sig: str = Query(...),
    ct: str | None = Query(None),
):
    storage = _local()
    if not storage.verify("PUT", object_key, exp, sig):
        raise HTTPException(403, "invalid or expired signature")
    try:
        path = storage.path_for(object_key)
    except ValueError:
        raise HTTPException(400, "invalid object key")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        async for chunk in request.stream():
            f.write(chunk)
    return Response(status_code=200)


@router.get("/{object_key:path}")
def upload_get(
    object_key: str,
    exp: int = Query(...),
    sig: str = Query(...),
):
    storage = _local()
    if not storage.verify("GET", object_key, exp, sig):
        raise HTTPException(403, "invalid or expired signature")
    try:
        path = storage.path_for(object_key)
    except ValueError:
        raise HTTPException(400, "invalid object key")
    if not path.is_file():
        raise HTTPException(404, "not found")
    return FileResponse(path)
