import httpx

from fastapi import APIRouter

router = APIRouter()


@router.get("/external/users/{user_id}")
def get_external_user(
    user_id: int
):
    url = f"https://jsonplaceholder.typicode.com/users/{user_id}"

    response = httpx.get(
        url,
        timeout=10.0
    )

    if response.status_code != 200:
        return {
            "message": "External API request failed",
            "status_code": response.status_code
        }

    data = response.json()

    return {
        "id": data.get("id"),
        "name": data.get("name"),
        "email": data.get("email"),
        "company": data.get("company", {}).get("name"),
        "city": data.get("address", {}).get("city")
    }