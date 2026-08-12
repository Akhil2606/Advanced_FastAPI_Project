from cachetools import TTLCache


customer_cache = TTLCache(
    maxsize=1000,
    ttl=300
)


def get_cached_customer(
    customer_id: int,
    company_id: int
):
    key = f"{company_id}:{customer_id}"

    return customer_cache.get(key)


def set_cached_customer(
    customer_id: int,
    company_id: int,
    customer_data: dict
):
    key = f"{company_id}:{customer_id}"

    customer_cache[key] = customer_data


def invalidate_customer_cache(
    customer_id: int,
    company_id: int
):
    key = f"{company_id}:{customer_id}"

    customer_cache.pop(
        key,
        None
    )