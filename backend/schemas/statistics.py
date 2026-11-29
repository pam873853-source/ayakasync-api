from pydantic import BaseModel


class StatisticsOverview(BaseModel):
    total_requests: int
    requests_today: int
    total_users: int
    total_api_keys: int
    total_endpoints: int
    total_downloads: int
    successful_requests: int
    failed_requests: int
    active_users: int
    total_payments: int
    pending_payments: int
    approved_payments: int
    total_revenue: str
    active_subscriptions: int
    total_redeem_codes: int
