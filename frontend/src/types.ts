export interface EventRecord {
  id: number
  event_code: string
  name: string
  venue: string
  category: string
  starts_at: string
  ticket_price: string
  seats_available: number
}
export interface BookingRecord {
  id: number
  event_id: number
  ticket_count: number
  total_price: string
  booked_at: string
  status: 'confirmed' | 'cancelled'
}
export interface BookingHistory extends BookingRecord {
  event: EventRecord
}
