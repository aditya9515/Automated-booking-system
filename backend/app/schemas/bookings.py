from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_serializer

class BookingRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    tickets:int=Field(strict=True,gt=0,le=2147483647)

class BookingResponse(BaseModel):
    id:int
    event_id:int
    ticket_count:int
    total_price:Decimal
    booked_at:datetime
    status:str
    @field_serializer("total_price")
    def price(self,value:Decimal)->str:
        return format(value,".2f")


from app.schemas.events import EventResponse
class BookingHistoryResponse(BookingResponse):
    event:EventResponse
