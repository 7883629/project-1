from pydantic import BaseModel


class OrderOut(BaseModel):
    id: int
    product: str
    total_qty: int
    defect_qty: int
    defect_rate_pct: float


class ProductStats(BaseModel):
    product: str
    order_count: int
    defect_rate_pct: float


class InspectedOrder(BaseModel):
    id: int
    product: str
    check_count: int
    total_inspected_qty: int
    total_defect_qty: int
    defect_rate_pct: float | None
