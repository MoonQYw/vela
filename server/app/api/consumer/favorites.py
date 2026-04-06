"""Consumer Favorites API — CRUD for favorites.

MVP: store favorites as a JSON array on conversation messages.
"""

from app.api.consumer import router
from app.core.auth.deps import CurrentUser, DBSession


@router.get("/favorites")
async def list_favorites(user: CurrentUser, session: DBSession):
    # MVP: return empty list; full implementation in V1
    return {"items": [], "total": 0, "page": 1, "page_size": 20}
